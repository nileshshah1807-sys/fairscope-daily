"""Pick a stock, value it with the Stocks FairScope engine, and write video/src/content.json.

    python pipeline/build_content.py <india|us> [SYMBOL]

APP_DIR must point at a checkout of the stocks-fairscope app (its engine does the valuation).
Without SYMBOL a random stock from the market's list is used (skipping ones in pipeline/history.csv).
"""
import csv
import json
import os
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, os.environ.get("APP_DIR", str(ROOT.parent / "StockFairValueApp")))
from data_provider import fetch_stock  # noqa: E402  (app engine)
from valuation import value_stock  # noqa: E402

CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
IST = timezone(timedelta(hours=5, minutes=30))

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
        return {"gu": "રૂપિયા", "en": "rupees" if self.india else "dollars"}[self.lang]

    def mcap(self, m: float | None) -> tuple[str, str]:
        if not m:
            return "—", ""
        if self.india:
            cr = m / 1e7
            lakh = {"gu": "લાખ", "en": "lakh"}[self.lang]
            crore = {"gu": "કરોડ", "en": "crore"}[self.lang]
            if cr >= 1e5:
                return f"₹{cr / 1e5:.2f} {lakh} Cr", f"{cr / 1e5:.2f} {lakh} {crore} {self.unit()}"
            return f"₹{indian(cr)} Cr", f"{cr:.0f} {crore} {self.unit()}"
        if m >= 1e12:
            return f"${m / 1e12:.2f}T", f"{m / 1e12:.2f} trillion dollars"
        return f"${m / 1e9:.1f}B", f"{m / 1e9:.1f} billion dollars"


def load_list(market: str) -> list[dict]:
    with open(ROOT / CFG[market]["list"], encoding="utf-8") as f:
        return list(csv.DictReader(f))


def used_symbols() -> set[str]:
    p = ROOT / "pipeline" / "history.csv"
    return {line.split(",")[1] for line in p.read_text(encoding="utf-8").splitlines()[1:] if line} if p.exists() else set()


def acceptable(r) -> str:
    """Empty string if the valuation is good enough for a public video, else the reason."""
    if r.fallback_valuation:
        return "fallback valuation"
    if r.confidence_score < CFG["min_confidence"]:
        return f"confidence {r.confidence_score}"
    if not r.fair_value or r.fair_value <= 0 or not r.monte_carlo_percentiles:
        return "no fair value / simulations"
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
        candidates = random.sample([r for r in rows if r["symbol"] not in used] or rows, 8)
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


def build(market: str, row: dict, r) -> dict:
    cfg = CFG[market]
    lang = cfg["lang"]
    gu = lang == "gu"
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
        "dcf": (base.dcf, a.dcf_weight, "DCF (કેશ ફ્લો)" if gu else "DCF (cash flow)", "ડીસીએફ" if gu else "D C F",
                ("ભવિષ્યના કેશ ફ્લો" if gu else "future cash flows") + (f", WACC {wacc * 100:.1f}%" if wacc else "")),
        "graham": (base.graham, a.graham_weight, "અર્નિંગ પાવર" if gu else "Earnings power", "અર્નિંગ પાવર" if gu else "earnings power",
                   "ગ્રોથ વગરની વેલ્યુ" if gu else "value with no growth"),
        "relative": (base.relative, a.relative_weight, "પીઅર મલ્ટિપલ" if gu else "Peer multiples", "પીઅર સરખામણી" if gu else "peer comparison",
                     "સમાન કંપનીઓ સાથે સરખામણી" if gu else "compared with similar companies"),
    }
    methods = sorted([m for m in M.values() if m[0] is not None and m[1]], key=lambda m: -m[1])
    wsum = sum(m[1] for m in methods)
    items = [{"name": m[2], "value": f.money(m[0]), "weight": round(m[1] / wsum, 3),
              "why": f"{'વજન' if gu else 'Weight'} {m[1] / wsum * 100:.0f}% • {m[4]}"} for m in methods]

    sc = [r.scenarios.get(k) for k in ("Conservative", "Base", "Optimistic")]
    sv = [s.fair_value or 0 for s in sc]
    top = max(sv) or 1
    case_names = ["🐻 મંદી", "⚖️ સામાન્ય", "🐂 તેજી"] if gu else ["🐻 Bear", "⚖️ Base", "🐂 Bull"]
    decimals = 0 if fv >= 100 else (1 if f.india else 2)

    mc = r.monte_carlo_percentiles
    prob = round((r.monte_carlo_probability_above_price or 0) * 100)
    n = r.monte_carlo_iterations or 2000
    rdcf = r.reverse_dcf_growth

    if price <= mp:
        case = "below_buffer"
        box = ["ભાવ સેફ્ટી બફર ભાવથી પણ નીચે ✓"] if gu else ["Price is below even the safety-buffer price ✓"]
    elif price <= fv:
        case = "below_fv"
        box = ["ભાવ ફેર વેલ્યુથી નીચે ✓", "પણ સેફ્ટી બફર ભાવ હજી નથી ⚠️"] if gu else ["Price is below fair value ✓", "but not yet at the safety-buffer price ⚠️"]
    else:
        case = "above_fv"
        box = ["ભાવ ફેર વેલ્યુથી ઉપર છે ⚠️"] if gu else ["Price is above the estimated fair value ⚠️"]

    U, P = f.unit(), f.spoken
    if gu:
        verdict_line = {
            "below_buffer": f"એટલે ફેર વેલ્યુ ભાવ કરતાં લગભગ {up:.0f} ટકા ઉપર છે, અને ભાવ સેફ્ટી બફર ભાવ {P(mp)} રૂપિયાથી પણ નીચે છે.",
            "below_fv": f"એટલે ફેર વેલ્યુ ભાવ કરતાં લગભગ {up:.0f} ટકા ઉપર છે. પણ સેફ્ટી બફર સાથેનો ભાવ, {P(mp)} રૂપિયા, હજી આવ્યો નથી.",
            "above_fv": f"એટલે આજનો ભાવ ફેર વેલ્યુ કરતાં લગભગ {(price / fv - 1) * 100:.0f} ટકા ઉપર છે. સેફ્ટી બફર ભાવ {P(mp)} રૂપિયા છે.",
        }[case]
        narration = [
            f"નમસ્તે! સ્ટોક્સ ફેરસ્કોપમાં આજનો શેર છે, {name}.",
            f"આજનો ભાવ {P(price)} રૂપિયા છે" + (f", અને માર્કેટ કેપ આશરે {mcap_sp}." if mcap_sp else "."),
            f"ફેરસ્કોપ {len(items)} પદ્ધતિથી વેલ્યુ કાઢે છે, અને {methods[0][3]}ને સૌથી વધુ વજન આપે છે.",
            f"મંદી, સામાન્ય અને તેજીના ત્રણ દૃશ્યોને જોડીને, ફેર વેલ્યુ આશરે {P(fv)} રૂપિયા આવે છે.",
            verdict_line,
            f"{n} સિમ્યુલેશનમાંથી, {prob} ટકામાં વેલ્યુ આજના ભાવથી ઉપર આવી.",
            "આ રોકાણની સલાહ નથી. તમારા શેરના વિગતવાર પીડીએફ રિપોર્ટ માટે, મને મેસેજ કરો.",
        ]
    else:
        verdict_line = {
            "below_buffer": f"So the fair value is about {up:.0f} percent above the price, and the price is even below the safety-buffer price of {P(mp)} {U}.",
            "below_fv": f"So the fair value is about {up:.0f} percent above the price. But the safety-buffer price, {P(mp)} {U}, has not come yet.",
            "above_fv": f"So today's price is about {(price / fv - 1) * 100:.0f} percent above the fair value. The safety-buffer price is {P(mp)} {U}.",
        }[case]
        narration = [
            f"Hello! Today's stock on Stocks FairScope is {name}.",
            f"The price today is {P(price)} {U}" + (f", and the market cap is about {mcap_sp}." if mcap_sp else "."),
            f"FairScope values it with {len(items)} methods, and gives {methods[0][3]} the most weight.",
            f"Combining bear, base and bull scenarios, the fair value comes to about {P(fv)} {U}.",
            verdict_line,
            f"Out of {n} simulations, {prob} percent put the value above today's price.",
            "This is not investment advice. For a detailed PDF report on your stock, message me.",
        ]

    date_txt = f"{today.day} {GU_MONTHS[today.month - 1]} {today.year}ના ડેટા મુજબ" if gu else f"Data as of {today.day} {today:%B %Y}"
    stats = [
        ["બજાર ભાવ" if gu else "Price", f.money(price)],
        ["માર્કેટ કેપ" if gu else "Market cap", mcap_txt],
        ["P/E રેશિયો" if gu else "P/E ratio", f"{d.trailing_pe:.1f}×" if d.trailing_pe else "—"],
        ["ROE", f"{d.return_on_equity * 100:.0f}%" if d.return_on_equity is not None else "—"],
    ]
    fcf = d.free_cash_flow
    fcf_note = ""
    if fcf and fcf > 0:
        fcf_txt = f"₹{indian(fcf / 1e7)} Cr" if f.india else (f"${fcf / 1e9:.1f}B" if fcf >= 1e9 else f"${fcf / 1e6:.0f}M")
        fcf_note = f"💰 સરેરાશ ફ્રી કેશ ફ્લો આશરે {fcf_txt} / વર્ષ" if gu else f"💰 Normalised free cash flow ≈ {fcf_txt} / year"

    exch = cfg["exchange"]
    title = (f"{name} ની ફેર વેલ્યુ કેટલી? | Stocks FairScope #shorts" if gu else f"{name}: what is its fair value? | Stocks FairScope #shorts")[:100]
    credits = (ROOT / "video" / "public" / "bg" / market / "CREDITS.txt").read_text(encoding="utf-8").strip()
    if gu:
        desc = (f"શેરની સાચી કિંમત જાણો! 📊\nઆજનો શેર: {name} ({exch}: {ticker})\n{date_txt}\n\n"
                f"• બજાર ભાવ: {f.money(price)}\n• ફેર વેલ્યુ (અંદાજ): {f.money(fv)}\n• સેફ્ટી બફર ભાવ: {f.money(mp)}\n\n"
                "તમારા શેરનો વિગતવાર PDF રિપોર્ટ જોઈએ છે? મને મેસેજ કરો 📩\n\n"
                "⚠️ આ રોકાણની સલાહ નથી. ફક્ત શૈક્ષણિક હેતુ માટે. રોકાણ પહેલા તમારા નાણાકીય સલાહકારનો સંપર્ક કરો.\n\n"
                f"#{ticker.replace('-', '').replace('&', '')} #StockMarket #FairValue #ShareMarketGujarati #Investing #NSE #StocksFairScope")
    else:
        desc = (f"What is a stock really worth? 📊\nToday's stock: {name} ({ticker})\n{date_txt}\n\n"
                f"• Price: {f.money(price)}\n• Fair value (estimate): {f.money(fv)}\n• Safety-buffer price: {f.money(mp)}\n\n"
                "Want a detailed PDF fair-value report on your stock? Message me 📩\n\n"
                "⚠️ Not investment advice. For educational purposes only. Consult your financial advisor before investing.\n\n"
                f"#{ticker.replace('.', '').replace('-', '')} #StockMarket #FairValue #USStocks #Investing #StocksFairScope")
    desc += "\n\n" + credits

    return {
        "market": market, "lang": lang, "theme": cfg["theme"], "voice": cfg["voice"],
        "digits": lang if lang in ("gu", "hi") else "", "locale": "en-IN" if f.india else "en-US",
        "symbol": ticker, "company": name, "date": today.strftime("%Y-%m-%d"),
        "numbers": {"price": price, "fair_value": fv, "margin_price": mp, "upside_pct": up, "confidence": r.confidence_score, "case": case},
        "scenes": {
            "title": {"pill": "આજનો શેર • ફેર વેલ્યુ વિશ્લેષણ" if gu else "Stock of the day • Fair value",
                      "name1": name1, "name2": name2, "size": size, "sub": f"{exch}: {ticker} • {industry}", "date": date_txt},
            "snapshot": {"heading": ["કંપનીની ", "ઝલક"] if gu else ["Company ", "snapshot"], "stats": stats, "note": fcf_note, "chips": []},
            "methods": {"pill": "મૂલ્યાંકન" if gu else "Valuation", "heading": [f"{len(items)} પદ્ધતિઓ", " + વજન"] if gu else [f"{len(items)} methods", " + weights"], "items": items},
            "scenarios": {"heading": ["ત્રણ ", "દૃશ્યો"] if gu else ["Three ", "scenarios"],
                          "cases": [{"name": case_names[i], "value": f.money(sv[i]), "h": round(max(sv[i], 0) / top, 3)} for i in range(3)],
                          "fvLabel": "વેઇટેડ ફેર વેલ્યુ" if gu else "Weighted fair value", "fv": round(fv, decimals), "decimals": decimals, "prefix": f.cur},
            "verdict": {"heading": "પરિણામ" if gu else "The verdict", "box": box, "rows": [
                ["બજાર ભાવ" if gu else "Price", f.money(price), "orange"],
                ["ફેર વેલ્યુ" if gu else "Fair value", f.money(fv), "teal"],
                ["અપસાઇડ" if gu else "Upside", f"{up:+.0f}%", "num2"],
                [(f"સેફ્ટી બફર ભાવ ({r.dynamic_margin * 100:.0f}%)" if gu else f"Safety-buffer price ({r.dynamic_margin * 100:.0f}%)"), f.money(mp), "coral"],
                ["કોન્ફિડન્સ" if gu else "Confidence", f"{r.confidence_score}/100", "num2"]]},
            "range": {"heading": ["", f"{n:,}", " સિમ્યુલેશન" if gu else " simulations"],
                      "price": price, "p10": mc["P10"], "p50": mc["P50"], "p90": mc["P90"],
                      "labels": [f.money(mc["P10"]), f.money(mc["P50"]), f.money(mc["P90"])],
                      "priceLabel": f"{'ભાવ' if gu else 'Price'} {f.money(price)}",
                      "axis": "નીચું 10% • મધ્યમ • ઊંચું 10%" if gu else "Low 10% • Middle • High 10%",
                      "prob": f"{prob}%",
                      "note": [" સિમ્યુલેશનમાં વેલ્યુ ભાવથી ઉપર" if gu else " of simulations put value above the price",
                               (f"ભાવ {rdcf * 100:.1f}% વાર્ષિક ગ્રોથ માની રહ્યો છે" if gu else f"Today's price implies {rdcf * 100:.1f}% yearly growth") if rdcf is not None else ""]},
            "closing": {"title": "ડિસ્ક્લેમર" if gu else "Disclaimer",
                        "lines": ["આ રોકાણની સલાહ નથી.", "રોકાણ કરતા પહેલા તમારા નાણાકીય સલાહકારનો સંપર્ક કરો."] if gu else ["This is not investment advice.", "Consult your financial advisor before investing."],
                        "bold": "ફક્ત શૈક્ષણિક હેતુ માટે." if gu else "For educational purposes only.",
                        "cta1": "તમારા શેરની ફેર વેલ્યુનો વિગતવાર PDF રિપોર્ટ જોઈએ છે?" if gu else "Want a detailed PDF fair-value report on your stock?",
                        "cta2": "મને મેસેજ કરો 📩" if gu else "Message me 📩"},
        },
        "narration": narration,
        "youtube": {"title": title, "description": desc, "tags": ["Stocks FairScope", "fair value", "stock market", ticker, name]},
    }


if __name__ == "__main__":
    assert indian(1234567) == "12,34,567" and indian(999) == "999" and short_name("Apple Inc.") == "Apple"
    market = sys.argv[1]
    row, result = value(market, sys.argv[2] if len(sys.argv) > 2 else None)
    content = build(market, row, result)
    out = ROOT / "video" / "src" / "content.json"
    out.write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{content['symbol']} {content['company']}: price {content['numbers']['price']:.2f} fv {content['numbers']['fair_value']:.2f} ({content['numbers']['case']})")
