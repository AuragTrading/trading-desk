#!/usr/bin/env python3
"""Price/stats analyst (layer 2) for the equities desk.

Reads data/prices/daily/*.csv and answers one question per symbol: where is price
inside its own distribution? Writes
  data/derived/price_stats/<date>.csv   one row per symbol, kept forever
  reports/latest/price_stats.md         the table a person reads
Stdlib only.
"""
import csv, glob, math, os, statistics as st, sys

BASE = os.path.join(os.path.dirname(__file__), "..", "..")
PRICES = os.path.join(BASE, "data", "prices", "daily")

def load(path):
    rows = list(csv.DictReader(open(path, newline="")))
    return [r["date"] for r in rows], [float(r["adj_close"] or r["close"]) for r in rows]

def sma(x, n): return sum(x[-n:]) / n if len(x) >= n else None
def ret(x, n): return x[-1] / x[-1 - n] - 1 if len(x) > n else None

def zscore(x, n):
    if len(x) < n: return None
    w = x[-n:]; sd = st.pstdev(w)
    return (x[-1] - sum(w) / n) / sd if sd > 0 else 0.0

def rv(x, n):
    """Annualised close-to-close realised vol over n days, in %."""
    if len(x) <= n: return None
    lr = [math.log(x[i] / x[i - 1]) for i in range(len(x) - n, len(x))]
    return st.pstdev(lr) * math.sqrt(252) * 100

def rv_rank(x, n=20, look=252):
    """Where today's RV20 sits in its own 1-year range, 0 to 100."""
    if len(x) < look + n + 1: return None
    hist = []
    for end in range(len(x) - look, len(x) + 1):
        lr = [math.log(x[i] / x[i - 1]) for i in range(end - n, end)]
        hist.append(st.pstdev(lr))
    lo, hi = min(hist), max(hist)
    return 100 * (hist[-1] - lo) / (hi - lo) if hi > lo else 50.0

def trend(x):
    m50, m150, m200 = sma(x, 50), sma(x, 150), sma(x, 200)
    if None in (m50, m150, m200): return "n/a"
    p = x[-1]
    if p > m50 > m200 and p > m150: return "uptrend"
    if p < m50 < m200 and p < m150: return "downtrend"
    if p > m150: return "above 30w, mixed"
    return "below 30w, mixed"

def analyse(sym, dates, x):
    hi252 = max(x[-252:]) if len(x) >= 252 else max(x)
    m150 = sma(x, 150)
    return dict(
        date=dates[-1], symbol=sym, close=round(x[-1], 2),
        ret_1d=ret(x, 1), ret_5d=ret(x, 5), ret_20d=ret(x, 20), ret_60d=ret(x, 60),
        z20=zscore(x, 20), z60=zscore(x, 60), z250=zscore(x, 250),
        rv10=rv(x, 10), rv20=rv(x, 20), rv60=rv(x, 60), rv20_rank_1y=rv_rank(x),
        vs_30w_ma=(x[-1] / m150 - 1) if m150 else None,
        from_52w_high=x[-1] / hi252 - 1, trend=trend(x),
    )

def fmt(v, kind):
    if v is None: return ""
    if kind == "pct": return f"{100 * v:+.1f}%"
    if kind == "z": return f"{v:+.1f}"
    if kind == "vol": return f"{v:.0f}"
    return str(v)

def main():
    out = []
    for path in sorted(glob.glob(os.path.join(PRICES, "*.csv"))):
        sym = os.path.basename(path)[:-4]
        dates, x = load(path)
        if len(x) < 30:
            print(f"skip {sym}: only {len(x)} rows"); continue
        out.append(analyse(sym, dates, x))
    if not out:
        print("no price files found"); return 1
    asof = max(r["date"] for r in out)
    ddir = os.path.join(BASE, "data", "derived", "price_stats"); os.makedirs(ddir, exist_ok=True)
    with open(os.path.join(ddir, f"{asof}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader()
        for r in out:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
    rdir = os.path.join(BASE, "reports", "latest"); os.makedirs(rdir, exist_ok=True)
    order = sorted(out, key=lambda r: (r["z20"] if r["z20"] is not None else 0))
    lines = [f"# Price/stats analyst: equities desk", "", f"Data as of the {asof} close. Sorted from most stretched low to most stretched high on the 20-day z-score.", "",
             "| Symbol | Close | 1d | 5d | 20d | z20 | z60 | z250 | RV20 | RV60 | RV20 rank 1y | vs 30w MA | From 52w high | Trend |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in order:
        lines.append("| " + " | ".join([r["symbol"], f"{r['close']:.2f}", fmt(r["ret_1d"], "pct"), fmt(r["ret_5d"], "pct"), fmt(r["ret_20d"], "pct"),
            fmt(r["z20"], "z"), fmt(r["z60"], "z"), fmt(r["z250"], "z"), fmt(r["rv20"], "vol"), fmt(r["rv60"], "vol"),
            fmt(r["rv20_rank_1y"], "vol"), fmt(r["vs_30w_ma"], "pct"), fmt(r["from_52w_high"], "pct"), r["trend"]]) + " |")
    low = [r["symbol"] for r in order if r["z20"] is not None and r["z20"] <= -1.5 and r["trend"] in ("uptrend", "above 30w, mixed")]
    high = [r["symbol"] for r in order if r["z20"] is not None and r["z20"] >= 1.5 and r["trend"] in ("downtrend", "below 30w, mixed")]
    stale = [r["symbol"] for r in out if r["date"] != asof]
    lines += ["", "## Flags", "",
              f"- Stretched low inside an uptrend (z20 at or below -1.5, above the 30-week MA): {', '.join(low) or 'none'}",
              f"- Stretched high inside a downtrend (z20 at or above +1.5, below the 30-week MA): {', '.join(high) or 'none'}",
              f"- Stale data (last bar older than {asof}): {', '.join(stale) or 'none'}", "",
              "z = (close - n-day mean) / n-day standard deviation. RV = annualised close-to-close realised vol, in %. "
              "RV20 rank = where today's RV20 sits in its 1-year range (0 lowest, 100 highest). Prices are dividend-adjusted."]
    open(os.path.join(rdir, "price_stats.md"), "w").write("\n".join(lines) + "\n")
    print(f"price_stats: {len(out)} symbols as of {asof}; low flags {low}; high flags {high}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
