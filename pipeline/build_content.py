"""Pick a stock, value it with the Stocks FairScope engine, and write video/src/content.json.

    python pipeline/build_content.py <india|us> [SYMBOL]

APP_DIR must point at a checkout of the stocks-fairscope app (its engine does the valuation).
Writes drafts/<ID>-<lang>/content.json for each language in config (env ID; env LANGS=gu,hi limits them)
and prints each draft folder name. Without SYMBOL the stock moving most on high volume today is used (skipping ones made in the last 30 days).
"""
import csv
import json
import os
import random
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.environ.get("APP_DIR", str(ROOT.parent / "StockFairValueApp")))
from data_provider import fetch_stock  # noqa: E402  (app engine)
from valuation import value_stock  # noqa: E402

CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
IST = timezone(timedelta(hours=5, minutes=30))
MAX_PRICE_TO_FAIR = 3  # a bigger gap more likely means the model does not suit the company than a real finding

HI_MONTHS = "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()
GU_MONTHS = "જાન્યુઆરી ફેબ્રુઆરી માર્ચ એપ્રિલ મે જૂન જુલાઈ ઑગસ્ટ સપ્ટેમ્બર ઑક્ટોબર નવેમ્બર ડિસેમ્બર".split()
SUFFIXES = (" limited", " ltd.", " ltd", ", inc.", " inc.", " inc", " corporation", " corp.", " corp", " plc", " co.", " company", " (the)", " holdings")


def indian(n: float) -> str:
    """1234567 -> 12,34,567"""
    s = f"{round(n):d}"
    neg, s = s.startswith("-"), s.lstrip("-")
    head, tail = s[:-3], s[-3:]
    while len(head) > 2:
        tail = head[-2:] + "," + tail
        head = head[:-2]
    return ("-" if neg else "") + (head + "," + tail if head else tail)


def short_name(company: str) -> str:
    name = company.strip()
    if name.lower().startswith("the "):
        name = name[4:]
    changed = True
    while changed:
        changed = False
        for suf in SUFFIXES:
            if name.lower().endswith(suf):
                name, changed = name[: -len(suf)].rstrip(" ,"), True
    return name


class Fmt:
    """Money formatting and spoken numbers for one market."""

    def __init__(self, market: str, lang: str):
        self.india, self.lang = market == "india", lang
        self.cur = "₹" if self.india else "$"

    def money(self, x: float) -> str:
        if self.india:
            return self.cur + (indian(x) if x >= 100 else f"{x:.1f}")
        return self.cur + (f"{x:,.0f}" if x >= 100 else f"{x:.2f}")

    def spoken(self, x: float) -> str:  # digits without grouping read cleanly in every voice
        return f"{x:.0f}" if x >= 100 else (f"{x:.1f}" if self.india else f"{x:.2f}")

    def unit(self) -> str:
        return {"gu": "રૂપિયા", "hi": "रुपये", "en": "rupees" if self.india else "dollars"}[self.lang]

    def mcap(self, m: float | None) -> tuple[str, str]:
        if not m:
            return "—", ""
        if self.india:
            cr = m / 1e7
            lakh = {"gu": "લાખ", "hi": "लाख", "en": "lakh"}[self.lang]
            crore = {"gu": "કરોડ", "hi": "करोड़", "en": "crore"}[self.lang]
            if cr >= 1e5:
                return f"₹{cr / 1e5:.2f} {lakh} Cr", f"{cr / 1e5:.2f} {lakh} {crore} {self.unit()}"
            return f"₹{indian(cr)} Cr", f"{cr:.0f} {crore} {self.unit()}"
        if m >= 1e12:
            return f"${m / 1e12:.2f}T", f"{m / 1e12:.2f} trillion dollars"
        return f"${m / 1e9:.1f}B", f"{m / 1e9:.1f} billion dollars"


def load_list(market: str) -> list[dict]:
    with open(ROOT / CFG[market]["list"], encoding="utf-8") as f:
        return list(csv.DictReader(f))


def used_symbols(days: int = 30) -> set[str]:
    """Stocks made in the last `days` days (a stock in the news again later may come back)."""
    p = ROOT / "pipeline" / "history.csv"
    cutoff = (datetime.now(IST) - timedelta(days=days)).strftime("%Y-%m-%d")
    rows = [line.split(",") for line in p.read_text(encoding="utf-8").splitlines()[1:] if line] if p.exists() else []
    return {r[1] for r in rows if r[0] >= cutoff}


def trending(market: str, pool: list[dict]) -> list[dict]:
    """Pool ordered by how much it is in the news: last day's price move x volume against its 1-month average."""
    import yfinance as yf
    yahoo = {(r["symbol"] + ".NS" if market == "india" else r["symbol"].replace(".", "-")): r for r in pool}
    df = yf.download(list(yahoo), period="1mo", progress=False, auto_adjust=True, threads=True)
    full = df["Close"].notna().mean(axis=1) > 0.5  # Yahoo sometimes returns a last day with almost no prices: drop it
    close, vol = df["Close"][full].ffill(), df["Volume"][full]
    score = ((close.iloc[-1] / close.iloc[-2] - 1).abs() * (vol.iloc[-1] / vol.iloc[:-1].mean())).dropna()
    return [yahoo[s] for s in score.sort_values(ascending=False).index]


def acceptable(r) -> str:
    """Empty string if the valuation is good enough for a public video, else the reason."""
    if r.fallback_valuation:
        return "fallback valuation"
    if r.confidence_score < CFG["min_confidence"]:
        return f"confidence {r.confidence_score}"
    if not r.fair_value or r.fair_value <= 0 or not r.monte_carlo_percentiles:
        return "no fair value / simulations"
    if r.data.price > MAX_PRICE_TO_FAIR * r.fair_value:
        return f"price is {r.data.price / r.fair_value:.1f} times fair value"
    base = r.scenarios.get("Base")
    if not base or sum(v is not None for v in (base.dcf, base.graham, base.relative)) < 2:
        return "fewer than 2 methods"
    return ""


def value(market: str, symbol: str | None):
    rows = load_list(market)
    by_symbol = {r["symbol"]: r for r in rows}
    if symbol:
        candidates = [by_symbol.get(symbol, {"symbol": symbol, "name": symbol, "industry": ""})]
    else:
        used = used_symbols()
        pool = [r for r in rows if r["symbol"] not in used] or rows
        try:
            hot = trending(market, pool)[:8]  # stocks people are searching for today
            print("trending: " + ", ".join(r["symbol"] for r in hot), file=sys.stderr)
        except Exception as exc:  # no price data: fall back to random picks
            print(f"trending failed: {exc}", file=sys.stderr)
            hot = []
        candidates = hot + random.sample(pool, min(8, len(pool)))  # random ones only if no trending stock passes the checks
    engine_market = "NSE" if market == "india" else "US"
    for row in candidates:
        try:
            r = value_stock(fetch_stock(row["symbol"].replace(".", "-") if market == "us" else row["symbol"], engine_market))
        except Exception as exc:  # bad ticker / data source hiccup: try the next stock
            print(f"skip {row['symbol']}: {exc}", file=sys.stderr)
            continue
        why = acceptable(r)
        if not why:
            return row, r
        print(f"skip {row['symbol']}: {why}", file=sys.stderr)
        if symbol:  # explicitly requested: use it anyway, the user asked for it
            return row, r
    raise SystemExit("No stock passed the checks; try again.")


def build(market: str, row: dict, r, lang: str) -> dict:
    cfg = CFG[market]
    t = lambda g, e, h: {"gu": g, "en": e, "hi": h}[lang]  # noqa: E731  (Gujarati, English, Hindi text)
    f = Fmt(market, lang)
    d = r.data
    today = datetime.now(IST)
    name = short_name(d.company or row["name"])
    words = name.split()
    half = (len(words) + 1) // 2
    name1, name2 = (" ".join(words[:half]), " ".join(words[half:])) if len(words) > 1 else (name, "")
    longest = max(len(name1), len(name2))
    size = 150 if longest <= 8 else 124 if longest <= 11 else 100 if longest <= 15 else 82
    ticker = row["symbol"]
    industry = row.get("industry") or d.industry

    price, fv, mp = d.price, r.fair_value, r.margin_price
    up = (fv / price - 1) * 100
    mcap_txt, mcap_sp = f.mcap(d.market_cap)
    a = r.base_assumptions
    base = r.scenarios["Base"]
    wacc = (r.cost_of_capital or {}).get("wacc")
    M = {
        "dcf": (base.dcf, a.dcf_weight, t("DCF (કેશ ફ્લો)", "DCF (cash flow)", "DCF (कैश फ्लो)"), t("ડીસીએફ", "D C F", "डीसीएफ"),
                t("ભવિષ્યના કેશ ફ્લો", "future cash flows", "भविष्य के कैश फ्लो") + (f", WACC {wacc * 100:.1f}%" if wacc else "")),
        "graham": (base.graham, a.graham_weight, t("અર્નિંગ પાવર", "Earnings power", "अर्निंग पावर"), t("અર્નિંગ પાવર", "earnings power", "अर्निंग पावर"),
                   t("ગ્રોથ વગરની વેલ્યુ", "value with no growth", "बिना ग्रोथ की वैल्यू")),
        "relative": (base.relative, a.relative_weight, t("પીઅર મલ્ટિપલ", "Peer multiples", "पीयर मल्टीपल"), t("પીઅર સરખામણી", "peer comparison", "पीयर तुलना"),
                     t("સમાન કંપનીઓ સાથે સરખામણી", "compared with similar companies", "मिलती-जुलती कंपनियों से तुलना")),
    }
    methods = sorted([m for m in M.values() if m[0] is not None and m[1]], key=lambda m: -m[1])
    wsum = sum(m[1] for m in methods)
    items = [{"name": m[2], "value": f.money(m[0]), "weight": round(m[1] / wsum, 3),
              "why": f"{t('વજન', 'Weight', 'वज़न')} {m[1] / wsum * 100:.0f}% • {m[4]}"} for m in methods]

    sc = [r.scenarios.get(k) for k in ("Conservative", "Base", "Optimistic")]
    sv = [s.fair_value or 0 for s in sc]
    top = max(sv) or 1
    case_names = t(["🐻 મંદી", "⚖️ સામાન્ય", "🐂 તેજી"], ["🐻 Bear", "⚖️ Base", "🐂 Bull"], ["🐻 मंदी", "⚖️ सामान्य", "🐂 तेजी"])
    decimals = 0 if fv >= 100 else (1 if f.india else 2)

    mc = r.monte_carlo_percentiles
    prob = round((r.monte_carlo_probability_above_price or 0) * 100)
    n = r.monte_carlo_iterations or 2000
    rdcf = r.reverse_dcf_growth

    if price <= mp:
        case = "below_buffer"
        box = t(["ભાવ સેફ્ટી બફર ભાવથી પણ નીચે ✓"], ["Price is below even the safety-buffer price ✓"], ["भाव सेफ्टी बफर भाव से भी नीचे ✓"])
    elif price <= fv:
        case = "below_fv"
        box = t(["ભાવ ફેર વેલ્યુથી નીચે ✓", "પણ સેફ્ટી બફર ભાવ હજી નથી ⚠️"], ["Price is below fair value ✓", "but not yet at the safety-buffer price ⚠️"],
                ["भाव फेयर वैल्यू से नीचे ✓", "पर सेफ्टी बफर भाव अभी नहीं ⚠️"])
    else:
        case = "above_fv"
        box = t(["ભાવ ફેર વેલ્યુથી ઉપર છે ⚠️"], ["Price is above the estimated fair value ⚠️"], ["भाव फेयर वैल्यू से ऊपर है ⚠️"])

    U, P = f.unit(), f.spoken
    over = (price / fv - 1) * 100
    above = case == "above_fv"
    # hook: a question with the number, shown and spoken in the first 2 seconds (same numbers as the verdict)
    hook = t(f"ભાવ ફેર વેલ્યુથી {over:.0f}% વધુ?" if above else f"ફેર વેલ્યુ ભાવથી {up:.0f}% વધુ?",
             f"Price {over:.0f}% above fair value?" if above else f"Fair value {up:.0f}% above price?",
             f"भाव फेयर वैल्यू से {over:.0f}% ज़्यादा?" if above else f"फेयर वैल्यू भाव से {up:.0f}% ज़्यादा?")
    hook_sp = t(f"શું {name}નો ભાવ ફેર વેલ્યુથી {over:.0f} ટકા વધુ છે? ચાલો જોઈએ." if above else f"શું {name}ની ફેર વેલ્યુ ભાવથી {up:.0f} ટકા વધુ છે? ચાલો જોઈએ.",
                f"Is {name} trading {over:.0f} percent above its fair value? Let's find out." if above else f"Is the fair value of {name} {up:.0f} percent above its price? Let's find out.",
                f"क्या {name} का भाव फेयर वैल्यू से {over:.0f} प्रतिशत ज़्यादा है? आइए देखें।" if above else f"क्या {name} की फेयर वैल्यू भाव से {up:.0f} प्रतिशत ज़्यादा है? आइए देखें।")
    ask = t("હવે કયા શેરની ફેર વેલ્યુ જોઈએ? કોમેન્ટમાં લખો.", "Which stock should I value next? Tell me in the comments.", "अगले किस शेयर की फेयर वैल्यू देखें? कमेंट में बताएं।")
    if lang == "gu":
        verdict_line = {
            "below_buffer": f"એટલે ફેર વેલ્યુ ભાવથી {up:.0f} ટકા ઉપર, અને ભાવ સેફ્ટી બફર ભાવ {P(mp)} રૂપિયાથી પણ નીચે છે.",
            "below_fv": f"એટલે ફેર વેલ્યુ ભાવથી {up:.0f} ટકા ઉપર. પણ સેફ્ટી બફર ભાવ, {P(mp)} રૂપિયા, હજી નથી આવ્યો.",
            "above_fv": f"એટલે ભાવ ફેર વેલ્યુથી {over:.0f} ટકા ઉપર છે. સેફ્ટી બફર ભાવ {P(mp)} રૂપિયા છે.",
        }[case]
        stats_sp = [f"માર્કેટ કેપ {mcap_sp}" if mcap_sp else "", f"P/E {d.trailing_pe:.0f}" if d.trailing_pe else "",
                    f"ROE {d.return_on_equity * 100:.0f} ટકા" if d.return_on_equity is not None else ""]
        narration = [
            hook_sp,
            ", ".join([f"ભાવ {P(price)} રૂપિયા"] + [x for x in stats_sp if x]) + ".",
            f"ફેરસ્કોપ {len(items)} પદ્ધતિથી વેલ્યુ કાઢે છે, અને {methods[0][3]}ને સૌથી વધુ, {methods[0][1] / wsum * 100:.0f} ટકા વજન આપે છે.",
            f"મંદીમાં વેલ્યુ {P(sv[0])}, તેજીમાં {P(sv[2])}, અને વેઇટેડ ફેર વેલ્યુ {P(fv)} રૂપિયા.",
            verdict_line,
            f"{n} સિમ્યુલેશનમાંથી {prob} ટકામાં વેલ્યુ ભાવથી ઉપર." + (f" ભાવ {rdcf * 100:.1f} ટકા વાર્ષિક ગ્રોથ માની રહ્યો છે." if rdcf is not None else ""),
            "આ ફક્ત શૈક્ષણિક હેતુ માટે છે, રોકાણની સલાહ નથી. " + ask,
        ]
    elif lang == "hi":
        verdict_line = {
            "below_buffer": f"यानी फेयर वैल्यू भाव से {up:.0f} प्रतिशत ऊपर, और भाव सेफ्टी बफर भाव {P(mp)} रुपये से भी नीचे है।",
            "below_fv": f"यानी फेयर वैल्यू भाव से {up:.0f} प्रतिशत ऊपर। पर सेफ्टी बफर भाव, {P(mp)} रुपये, अभी नहीं आया।",
            "above_fv": f"यानी भाव फेयर वैल्यू से {over:.0f} प्रतिशत ऊपर है। सेफ्टी बफर भाव {P(mp)} रुपये है।",
        }[case]
        stats_sp = [f"मार्केट कैप {mcap_sp}" if mcap_sp else "", f"P/E {d.trailing_pe:.0f}" if d.trailing_pe else "",
                    f"ROE {d.return_on_equity * 100:.0f} प्रतिशत" if d.return_on_equity is not None else ""]
        narration = [
            hook_sp,
            ", ".join([f"भाव {P(price)} रुपये"] + [x for x in stats_sp if x]) + "।",
            f"फेयरस्कोप {len(items)} तरीकों से वैल्यू निकालता है, और {methods[0][3]} को सबसे ज़्यादा, {methods[0][1] / wsum * 100:.0f} प्रतिशत वज़न देता है।",
            f"मंदी में वैल्यू {P(sv[0])}, तेजी में {P(sv[2])}, और वेटेड फेयर वैल्यू {P(fv)} रुपये।",
            verdict_line,
            f"{n} सिमुलेशन में से {prob} प्रतिशत में वैल्यू भाव से ऊपर।" + (f" भाव {rdcf * 100:.1f} प्रतिशत सालाना ग्रोथ मान रहा है।" if rdcf is not None else ""),
            "यह केवल शिक्षा के लिए है, निवेश सलाह नहीं। " + ask,
        ]
    else:
        verdict_line = {
            "below_buffer": f"So fair value is {up:.0f} percent above the price, and the price is even below the safety-buffer price of {P(mp)} {U}.",
            "below_fv": f"So fair value is {up:.0f} percent above the price. But the safety-buffer price, {P(mp)} {U}, has not come yet.",
            "above_fv": f"So the price is {over:.0f} percent above fair value. The safety-buffer price is {P(mp)} {U}.",
        }[case]
        stats_sp = [f"market cap {mcap_sp}" if mcap_sp else "", f"P E ratio {d.trailing_pe:.0f}" if d.trailing_pe else "",
                    f"R O E {d.return_on_equity * 100:.0f} percent" if d.return_on_equity is not None else ""]
        narration = [
            hook_sp,
            ", ".join([f"Price {P(price)} {U}"] + [x for x in stats_sp if x]) + ".",
            f"FairScope uses {len(items)} valuation methods, and gives {methods[0][3]} the most weight, {methods[0][1] / wsum * 100:.0f} percent.",
            f"Bear case value {P(sv[0])}, bull case {P(sv[2])}, and the weighted fair value is {P(fv)} {U}.",
            verdict_line,
            f"Out of {n} simulations, {prob} percent put the value above the price." + (f" Today's price implies {rdcf * 100:.1f} percent yearly growth." if rdcf is not None else ""),
            "This is for education only, not investment advice. " + ask,
        ]

    date_txt = t(f"{today.day} {GU_MONTHS[today.month - 1]} {today.year}ના ડેટા મુજબ", f"Data as of {today.day} {today:%B %Y}",
                 f"{today.day} {HI_MONTHS[today.month - 1]} {today.year} के डेटा के अनुसार")
    price_word = t("બજાર ભાવ", "Price", "बाज़ार भाव")
    stats = [
        [price_word, f.money(price)],
        [t("માર્કેટ કેપ", "Market cap", "मार्केट कैप"), mcap_txt],
        [t("P/E રેશિયો", "P/E ratio", "P/E रेशियो"), f"{d.trailing_pe:.1f}×" if d.trailing_pe else "—"],
        ["ROE", f"{d.return_on_equity * 100:.0f}%" if d.return_on_equity is not None else "—"],
    ]
    fcf = d.free_cash_flow
    fcf_note = ""
    if fcf and fcf > 0:
        fcf_txt = f"₹{indian(fcf / 1e7)} Cr" if f.india else (f"${fcf / 1e9:.1f}B" if fcf >= 1e9 else f"${fcf / 1e6:.0f}M")
        fcf_note = t(f"💰 સરેરાશ ફ્રી કેશ ફ્લો આશરે {fcf_txt} / વર્ષ", f"💰 Normalised free cash flow ≈ {fcf_txt} / year", f"💰 औसत फ्री कैश फ्लो लगभग {fcf_txt} / वर्ष")

    exch = cfg["exchange"]
    credits = (ROOT / "video" / "public" / "bg" / market / "CREDITS.txt").read_text(encoding="utf-8").strip()
    tag = "#" + ticker.replace(".", "").replace("-", "").replace("&", "")
    name_tag = "#" + re.sub(r"[^0-9A-Za-z]", "", name)  # #CocaCola: people search the name more than the ticker
    if name_tag.lower() != tag.lower() and len(name_tag) > 1:
        tag += " " + name_tag
    title = yt_title(f"{name}: {hook} | Stocks FairScope", f"{tag.split()[0]} #FairValue #shorts")
    # disclaimer: card lines + bold last line, and the description's ⚠️ line (SEBI only means something in India)
    gu_disc = ["ફક્ત શૈક્ષણિક હેતુ માટે. રોકાણની સલાહ કે ખરીદ/વેચાણની ભલામણ નથી.",
               "ફેર વેલ્યુ જાહેર ડેટા પરથી મોડેલનો અંદાજ છે અને ખોટો પણ હોઈ શકે.",
               "રોકાણ પહેલાં SEBI-રજિસ્ટર્ડ સલાહકારની સલાહ લો."]
    hi_disc = ["केवल शिक्षा के लिए। निवेश सलाह या खरीद/बिक्री की सिफारिश नहीं।",
               "फेयर वैल्यू सार्वजनिक डेटा पर आधारित मॉडल का अनुमान है और गलत हो सकता है।",
               "निवेश से पहले SEBI-रजिस्टर्ड सलाहकार से सलाह लें।"]
    en_disc = ["For education only. Not investment advice or a buy/sell recommendation.",
               "Fair values are model estimates from public data and can be wrong.",
               f"Consult a {'SEBI-registered' if f.india else 'registered financial'} adviser before investing."]
    if lang == "gu":
        desc = (f"શેરની સાચી કિંમત જાણો! 📊\nઆજનો શેર: {name} ({exch}: {ticker})\n{date_txt}\n\n"
                f"• બજાર ભાવ: {f.money(price)}\n• ફેર વેલ્યુ (અંદાજ): {f.money(fv)}\n• સેફ્ટી બફર ભાવ: {f.money(mp)}\n\n"
                "તમારા શેરનો વિગતવાર PDF રિપોર્ટ જોઈએ છે? મને મેસેજ કરો 📩\n\n"
                "⚠️ " + " ".join(gu_disc) + "\n\n"
                f"{tag} #StockMarket #FairValue #ShareMarketGujarati #Investing #NSE #StocksFairScope")
    elif lang == "hi":
        desc = (f"शेयर की सही कीमत जानें! 📊\nआज का शेयर: {name} ({exch}: {ticker})\n{date_txt}\n\n"
                f"• बाज़ार भाव: {f.money(price)}\n• फेयर वैल्यू (अनुमान): {f.money(fv)}\n• सेफ्टी बफर भाव: {f.money(mp)}\n\n"
                "अपने शेयर की विस्तृत PDF रिपोर्ट चाहिए? मुझे मैसेज करें 📩\n\n"
                "⚠️ " + " ".join(hi_disc) + "\n\n"
                f"{tag} #StockMarket #FairValue #ShareMarketHindi #Investing #NSE #StocksFairScope")
    else:
        desc = (f"What is a stock really worth? 📊\nToday's stock: {name} ({exch + ': ' if f.india else ''}{ticker})\n{date_txt}\n\n"
                f"• Price: {f.money(price)}\n• Fair value (estimate): {f.money(fv)}\n• Safety-buffer price: {f.money(mp)}\n\n"
                "Want a detailed PDF fair-value report on your stock? Message me 📩\n\n"
                "⚠️ " + " ".join(en_disc) + "\n\n"
                f"{tag} #StockMarket #FairValue {'#IndianStocks #NSE' if f.india else '#USStocks'} #Investing #StocksFairScope")
    body, hashtags = desc.rsplit("\n\n", 1)
    desc = hashtags + "\n\n💬 " + ask + " 👇\n\n" + body + "\n\n" + credits  # hashtags on top, where viewers see them

    return {
        "market": market, "lang": lang, "theme": cfg["theme"], "voice": cfg["voices"][lang],
        "digits": lang if lang in ("gu", "hi") else "", "locale": "en-IN" if f.india else "en-US",
        "symbol": ticker, "company": name, "date": today.strftime("%Y-%m-%d"),
        "numbers": {"price": price, "fair_value": fv, "margin_price": mp, "upside_pct": up, "confidence": r.confidence_score, "case": case},
        "scenes": {
            "title": {"pill": hook,
                      "name1": name1, "name2": name2, "size": size, "sub": f"{exch}: {ticker} • {industry}", "date": date_txt},
            "snapshot": {"heading": t(["કંપનીની ", "ઝલક"], ["Company ", "snapshot"], ["कंपनी की ", "झलक"]), "stats": stats, "note": fcf_note, "chips": []},
            "methods": {"pill": t("મૂલ્યાંકન", "Valuation", "मूल्यांकन"),
                        "heading": t([f"{len(items)} પદ્ધતિઓ", " + વજન"], [f"{len(items)} methods", " + weights"], [f"{len(items)} तरीके", " + वज़न"]), "items": items},
            "scenarios": {"heading": t(["ત્રણ ", "દૃશ્યો"], ["Three ", "scenarios"], ["तीन ", "परिदृश्य"]),
                          "cases": [{"name": case_names[i], "value": f.money(sv[i]), "h": round(max(sv[i], 0) / top, 3)} for i in range(3)],
                          "fvLabel": t("વેઇટેડ ફેર વેલ્યુ", "Weighted fair value", "वेटेड फेयर वैल्यू"), "fv": round(fv, decimals), "decimals": decimals, "prefix": f.cur},
            "verdict": {"heading": t("પરિણામ", "The verdict", "नतीजा"), "box": box, "rows": [
                [price_word, f.money(price), "orange"],
                [t("ફેર વેલ્યુ", "Fair value", "फेयर वैल्यू"), f.money(fv), "teal"],
                [t("અપસાઇડ", "Upside", "अपसाइड"), f"{up:+.0f}%", "num2"],
                [t("સેફ્ટી બફર ભાવ", "Safety-buffer price", "सेफ्टी बफर भाव") + f" ({r.dynamic_margin * 100:.0f}%)", f.money(mp), "coral"],
                [t("કોન્ફિડન્સ", "Confidence", "कॉन्फिडेंस"), f"{r.confidence_score}/100", "num2"]]},
            "range": {"heading": ["", f"{n:,}", t(" સિમ્યુલેશન", " simulations", " सिमुलेशन")],
                      "price": price, "p10": mc["P10"], "p50": mc["P50"], "p90": mc["P90"],
                      "labels": [f.money(mc["P10"]), f.money(mc["P50"]), f.money(mc["P90"])],
                      "priceLabel": f"{t('ભાવ', 'Price', 'भाव')} {f.money(price)}",
                      "axis": t("નીચું 10% • મધ્યમ • ઊંચું 10%", "Low 10% • Middle • High 10%", "निचला 10% • मध्य • ऊपरी 10%"),
                      "prob": f"{prob}%",
                      "note": [t(" સિમ્યુલેશનમાં વેલ્યુ ભાવથી ઉપર", " of simulations put value above the price", " सिमुलेशन में वैल्यू भाव से ऊपर"),
                               t(f"ભાવ {rdcf * 100:.1f}% વાર્ષિક ગ્રોથ માની રહ્યો છે", f"Today's price implies {rdcf * 100:.1f}% yearly growth",
                                 f"भाव {rdcf * 100:.1f}% सालाना ग्रोथ मान रहा है") if rdcf is not None else ""]},
            "closing": {"title": t("ડિસ્ક્લેમર", "Disclaimer", "डिस्क्लेमर"),
                        "lines": t(gu_disc[:2], en_disc[:2], hi_disc[:2]),
                        "bold": t(gu_disc[2], en_disc[2], hi_disc[2]),
                        "cta1": t("હવે કયા શેરની ફેર વેલ્યુ જોઈએ?", "Which stock should I value next?", "अगले किस शेयर की फेयर वैल्यू देखें?"),
                        "cta2": t("કોમેન્ટમાં લખો 👇", "Comment below 👇", "कमेंट में बताएं 👇")},
        },
        "narration": narration,
        "youtube": {"title": title, "description": desc, "tags": ["Stocks FairScope", "fair value", "stock market", ticker, name]},
    }


def yt_title(base, hashtags):
    """YouTube title within 100 characters, with the hashtags always kept at the end."""
    room = 100 - len(hashtags) - 1
    if len(base) > room:
        base = base[:room].rsplit(" ", 1)[0].rstrip(" |:,&")
    return f"{base} {hashtags}"


def add_photos(content, photos):
    """Company photos go behind the first scenes; their credits join the market photo credits."""
    content["photos"] = photos
    if photos:
        head = "Photo credits (Wikimedia Commons):\n"
        yt = content["youtube"]
        yt["description"] = yt["description"].replace(head, head + "".join(p["credit"] + "\n" for p in photos), 1)


if __name__ == "__main__":
    assert indian(1234567) == "12,34,567" and indian(999) == "999" and short_name("Apple Inc.") == "Apple" and short_name("The Sherwin-Williams Company") == "Sherwin-Williams"
    assert yt_title("A " * 60, "#X #shorts").endswith(" #X #shorts") and len(yt_title("A " * 60, "#X #shorts")) <= 100
    market = sys.argv[1]
    draft_id = os.environ.get("ID", "local")
    langs = [x for x in os.environ.get("LANGS", "").split(",") if x] or CFG[market]["langs"]
    row, result = value(market, sys.argv[2] if len(sys.argv) > 2 else None)
    photos = None
    for lang in langs:
        if lang == "long":  # 3-5 min English video, see build_long.py
            from build_long import build_long
            content = build_long(market, row, result)
        else:
            content = build(market, row, result, lang)
        if photos is None:  # looked up once per stock, shared by every language
            from company_photos import find
            photos = find(content["company"])
        add_photos(content, photos)
        out = ROOT / "drafts" / f"{draft_id}-{lang}" / "content.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")
        print(out.parent.name)  # the workflow renders each printed draft
    print(f"{content['symbol']} {content['company']}: price {content['numbers']['price']:.2f} fv {content['numbers']['fair_value']:.2f} ({content['numbers']['case']})", file=sys.stderr)
