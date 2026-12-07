"""Long YouTube video (3-5 min, English, 16:9): company profile for the first minute, then the fair value story and disclaimer.

    python pipeline/build_long.py india|us [SYMBOL]      -> drafts/<ID>-long/content.json
Reuses build_content.build() for every valuation number, then adds the profile slides and a longer narration.
"""
import json
import os
import re
import sys

import yfinance as yf

from build_content import CFG, ROOT, Fmt, build, indian, value


def amount(f: Fmt, x: float | None) -> tuple[str, str]:
    """Big money amount -> (on screen, spoken)."""
    if x is None:
        return "—", ""
    neg, x = x < 0, abs(x)
    if f.india:
        cr = x / 1e7
        txt, sp = (f"₹{cr / 1e5:.2f} lakh Cr", f"{cr / 1e5:.2f} lakh crore rupees") if cr >= 1e5 else (f"₹{indian(cr)} Cr", f"{cr:.0f} crore rupees")
    else:
        txt, sp = (f"${x / 1e9:.1f}B", f"{x / 1e9:.1f} billion dollars") if x >= 1e9 else (f"${x / 1e6:.0f}M", f"{x / 1e6:.0f} million dollars")
    return ("-" + txt, "minus " + sp) if neg else (txt, sp)


def summary(text: str, words: int = 85) -> str:
    """First sentences of the business description, up to about `words` words."""
    out = []
    for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text.strip()):
        if out and len(" ".join(out + [s]).split()) > words:
            break
        out.append(s)
    return " ".join(out)


def pct(x: float | None) -> str:
    return f"{x * 100:.0f}%" if x is not None else "—"


def build_long(market: str, row: dict, r) -> dict:
    c = build(market, row, r, "en")  # all valuation slides, theme, disclaimer, YouTube text
    f, d, cfg = Fmt(market, "en"), r.data, CFG[market]
    U, P = f.unit(), f.spoken
    name, ticker, exch = c["company"], c["symbol"], cfg["exchange"]
    yticker = ticker + ".NS" if market == "india" and "." not in ticker else ticker.replace(".", "-")
    try:
        info = yf.Ticker(yticker).info or {}
    except Exception:  # profile is a bonus: the video still works without it
        info = {}
    about = summary(info.get("longBusinessSummary") or f"{name} is a company in the {d.industry} industry.")
    city = ", ".join(x for x in [info.get("city"), info.get("country")] if x)
    emp = info.get("fullTimeEmployees")
    mcap_txt, mcap_sp = amount(f, d.market_cap)
    sector = d.sector if d.sector != "Not available" else info.get("sector", "—")
    industry = row.get("industry") or d.industry

    # revenue / profit trend, oldest first (engine lists latest first)
    n = min(len(d.revenue_history), len(d.net_income_history), len(d.fiscal_years) or 99, 5)
    years = [str(y)[:4] for y in (d.fiscal_years[:n] if d.fiscal_years else range(n))][::-1]
    rev, net = d.revenue_history[:n][::-1], d.net_income_history[:n][::-1]
    top = max(rev + [1])
    trend = [{"year": y, "rev": amount(f, a)[0], "net": amount(f, b)[0], "hr": round(max(a, 0) / top, 3), "hn": round(max(b, 0) / top, 3)}
             for y, a, b in zip(years, rev, net)]
    cagr = (rev[-1] / rev[0]) ** (1 / (n - 1)) - 1 if n >= 2 and rev[0] > 0 and rev[-1] > 0 else None

    debt_txt, debt_sp = amount(f, d.total_debt)
    cash_txt, cash_sp = amount(f, d.cash)
    sc = c["scenes"]
    items = sc["methods"]["items"]
    case = c["numbers"]["case"]
    fv, mp, price, up = c["numbers"]["fair_value"], c["numbers"]["margin_price"], c["numbers"]["price"], c["numbers"]["upside_pct"]
    rng = sc["range"]
    rdcf = r.reverse_dcf_growth
    wacc = (r.cost_of_capital or {}).get("wacc")
    method_sp = {
        "DCF (cash flow)": f"The discounted cash flow method, or D C F, projects future free cash flows and discounts them back to today"
                           + (f" at a cost of capital of {wacc * 100:.1f} percent" if wacc else "") + ".",
        "Earnings power": "The earnings power method values today's normalised earnings, assuming no growth at all.",
        "Peer multiples": "Peer multiples compare the company's P E and price to book ratios with similar listed companies.",
    }
    sv = [r.scenarios.get(k).fair_value or 0 for k in ("Conservative", "Base", "Optimistic")]
    verdict_sp = {
        "below_buffer": f"So fair value is about {up:.0f} percent above the market price. The price is even below the safety-buffer price of {P(mp)} {U}, "
                        "which leaves a margin of safety in case the estimates are too optimistic.",
        "below_fv": f"So fair value is about {up:.0f} percent above the market price. But the safety-buffer price, {P(mp)} {U}, has not come yet. "
                    "The safety buffer is a margin of safety, a discount to fair value that protects against errors in the estimates.",
        "above_fv": f"So the market price is about {(price / fv - 1) * 100:.0f} percent above our fair value estimate. The safety-buffer price, "
                    f"which includes a margin of safety, is {P(mp)} {U}.",
    }[case]

    slides = [
        {"type": "title"},
        {"type": "about", "pill": "Business profile", "heading": f"What does {name} do?", "text": about},
        {"type": "facts", "pill": "Company information", "heading": "Key facts", "stats": [
            ["Sector", sector], ["Industry", industry], ["Headquarters", city or "—"],
            ["Employees", f"{emp:,}" if emp else "—"], ["Market cap", mcap_txt], [exch, ticker]]},
        {"type": "trend", "pill": "Business growth", "heading": "Revenue & net profit", "bars": trend,
         "note": f"Revenue growth: {cagr * 100:.1f}% a year" if cagr is not None else ""},
        {"type": "facts", "pill": "Financial health", "heading": "Ratios & balance sheet", "stats": [
            ["Price", f.money(price)], ["P/E ratio", f"{d.trailing_pe:.1f}×" if d.trailing_pe else "—"],
            ["Price / book", f"{d.price_to_book:.1f}×" if d.price_to_book else "—"], ["ROE", pct(d.return_on_equity)],
            ["Operating margin", pct(d.operating_margins)], ["Net margin", pct(d.profit_margins)],
            ["Total debt", debt_txt], ["Cash", cash_txt]]},
        {"type": "methods"}, {"type": "scenarios"}, {"type": "verdict"}, {"type": "range"},
        {"type": "summary", "pill": "Summary", "heading": "To sum up", "stats": [
            ["Market price", f.money(price)], ["Fair value", f.money(fv)], ["Upside", f"{up:+.0f}%"], ["Safety-buffer price", f.money(mp)]],
         "box": sc["verdict"]["box"]},
        {"type": "closing"},
    ]
    lo52, hi52 = d.fifty_two_week_low, d.fifty_two_week_high
    narration = [
        f"Hello and welcome to Stocks FairScope. Today we take a detailed look at {name}, listed on the {exch} as {ticker}. "
        "First, let's understand the business, and then we'll work out its fair value.",
        about,
        (f"{name} is in the {sector} sector, in the {industry} industry." if industry.lower() != sector.lower() else f"{name} is in the {sector} sector.")
        + (f" It is headquartered in {city}" + (f", and employs about {emp:,} people." if emp else ".") if city else "")
        + (f" Its market capitalisation is about {mcap_sp}." if mcap_sp else ""),
        (f"Over the last {n} years, revenue moved from {amount(f, rev[0])[1]} to {amount(f, rev[-1])[1]}"
         + (f", a compound growth of about {cagr * 100:.1f} percent a year." if cagr is not None else ".")
         + f" Net profit moved from {amount(f, net[0])[1]} to {amount(f, net[-1])[1]}.") if n >= 2 else "Here is the recent revenue and profit.",
        f"The share trades at {P(price)} {U}" + (f", between a 52 week low of {P(lo52)} and a high of {P(hi52)}" if lo52 and hi52 else "") + "."
        + (f" The P E ratio is {d.trailing_pe:.1f}" if d.trailing_pe else "") + (f", and price to book is {d.price_to_book:.1f}." if d.price_to_book else ".")
        + (f" Return on equity is {d.return_on_equity * 100:.0f} percent" if d.return_on_equity is not None else "")
        + (f", with an operating margin of {d.operating_margins * 100:.0f} percent and a net margin of {d.profit_margins * 100:.0f} percent." if d.operating_margins is not None and d.profit_margins is not None else ".")
        + (f" Total debt is {debt_sp}, against cash of {cash_sp}." if debt_sp and cash_sp else ""),
        f"Now, the fair value. FairScope uses {len(items)} valuation methods. "
        + " ".join(f"{method_sp.get(m['name'], m['name'] + '.')} It gives {m['value'].replace('₹', '').replace('$', '')} {U}, with a weight of {m['weight'] * 100:.0f} percent." for m in items),
        f"Next, we run three scenarios. In the bear case, with weaker growth and margins, value is {P(sv[0])} {U}. "
        f"The base case gives {P(sv[1])}, and the bull case {P(sv[2])}. Weighting all three, the fair value comes to about {P(fv)} {U}.",
        verdict_sp + f" The confidence score of this valuation is {r.confidence_score} out of 100.",
        f"To test the estimate, a Monte Carlo simulation runs {r.monte_carlo_iterations or 2000} combinations of growth, margins and discount rates. "
        f"The middle value is {P(rng['p50'])} {U}, with most results between {P(rng['p10'])} and {P(rng['p90'])}. "
        f"In {rng['prob']} of the runs, value came out above today's price."
        + (f" And a reverse D C F shows that today's price implies about {rdcf * 100:.1f} percent yearly growth." if rdcf is not None else ""),
        f"To sum up: {name} trades at {P(price)} {U}, against a fair value estimate of about {P(fv)} {U}, and a safety-buffer price of {P(mp)} {U}. "
        "Remember, fair value is a range, not a single exact number.",
        "This video is for education only. It is not investment advice or a buy or sell recommendation. "
        "Fair values are model estimates from public data and can be wrong, so please consult a registered financial adviser before investing. "
        "For a detailed PDF report on your stock, message me. And if you found this useful, like and subscribe to Stocks FairScope.",
    ]
    if market == "india":
        narration[-1] = narration[-1].replace("a registered financial adviser", "a SEBI registered adviser")
    c["format"] = "long"
    c["slides"] = slides
    c["narration"] = narration
    c["target_seconds"] = None  # natural length
    c["youtube"]["title"] = f"{name} ({ticker}) fair value: business, financials & valuation explained | Stocks FairScope"[:100]
    c["youtube"]["description"] = c["youtube"]["description"].replace(" #shorts", "")
    return c


if __name__ == "__main__":
    market = sys.argv[1]
    row, result = value(market, sys.argv[2] if len(sys.argv) > 2 else None)
    content = build_long(market, row, result)
    out = ROOT / "drafts" / f"{os.environ.get('ID', 'local')}-long" / "content.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")
    print(out.parent.name)
    print(f"{content['symbol']} {content['company']}: {len(content['narration'])} slides", file=sys.stderr)
