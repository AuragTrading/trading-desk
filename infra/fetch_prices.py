#!/usr/bin/env python3
"""Fetch daily OHLCV history for every symbol in the universe into data/prices/daily/.

Sources, tried in order per symbol: Yahoo chart API, then Stooq CSV. Both are free
and need no key. Each file is rewritten with the full history from the source that
answered; git keeps every earlier version. Stdlib only.
"""
import csv, datetime as dt, io, json, os, sys, time, urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from universe import PRICE_SYMBOLS

ROOT = os.path.join(os.path.dirname(__file__), "..", "data", "prices", "daily")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36"}
COLS = ["date", "open", "high", "low", "close", "adj_close", "volume", "source"]

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def from_yahoo(sym):
    j = json.loads(get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?range=5y&interval=1d&events=div%2Csplits"))
    res = j["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    adj = res["indicators"].get("adjclose", [{}])[0].get("adjclose") or q["close"]
    rows = []
    for i, ts in enumerate(res["timestamp"]):
        if q["close"][i] is None:
            continue
        d = dt.datetime.fromtimestamp(ts, dt.timezone.utc).date().isoformat()
        rows.append([d] + [round(x[i], 4) if x[i] is not None else "" for x in (q["open"], q["high"], q["low"], q["close"], adj)]
                    + [q["volume"][i] or 0, "yahoo"])
    return rows

def from_stooq(sym):
    text = get(f"https://stooq.com/q/d/l/?s={sym.lower()}.us&i=d")
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        if not r.get("Close"):
            continue
        rows.append([r["Date"], r["Open"], r["High"], r["Low"], r["Close"], r["Close"], r.get("Volume", "0") or 0, "stooq"])
    cutoff = (dt.date.today() - dt.timedelta(days=5 * 366)).isoformat()
    return [r for r in rows if r[0] >= cutoff]

def main():
    os.makedirs(ROOT, exist_ok=True)
    ok, failed = [], []
    for sym in PRICE_SYMBOLS:
        rows, errs = None, []
        for name, fn in (("yahoo", from_yahoo), ("stooq", from_stooq)):
            try:
                got = fn(sym)
                if len(got) >= 200:
                    rows = got
                    break
                errs.append(f"{name}: only {len(got)} rows")
            except Exception as e:  # one source failing must not stop the run
                errs.append(f"{name}: {type(e).__name__}: {e}")
        if rows is None:
            failed.append(sym)
            print(f"FAIL {sym}: " + " | ".join(errs))
            continue
        rows.sort(key=lambda r: r[0])
        with open(os.path.join(ROOT, f"{sym}.csv"), "w", newline="") as f:
            w = csv.writer(f); w.writerow(COLS); w.writerows(rows)
        ok.append(sym)
        print(f"ok   {sym}: {len(rows)} rows, {rows[0][0]} to {rows[-1][0]} ({rows[-1][-1]})")
        time.sleep(0.4)
    print(f"\nprices: {len(ok)} ok, {len(failed)} failed {failed if failed else ''}")
    return 1 if len(failed) > len(PRICE_SYMBOLS) // 2 else 0

if __name__ == "__main__":
    sys.exit(main())
