#!/usr/bin/env python3
"""Snapshot option chains into data/options/<SYMBOL>/<YYYY-MM-DD>.csv.gz.

Source: Cboe delayed quotes (free, no key, 15 minutes delayed): bid, ask, IV,
greeks, volume and open interest for every listed contract. Run after the close,
so each file is that day's closing surface. Over time these files are our own IV
history (IV rank, skew, term structure) with no paid feed. Stdlib only.
"""
import csv, datetime as dt, gzip, io, json, os, re, sys, time, urllib.request

sys.path.insert(0, os.path.dirname(__file__))
from universe import CHAIN_SYMBOLS, MAX_DTE, STRIKE_BAND

ROOT = os.path.join(os.path.dirname(__file__), "..", "data", "options")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36"}
OCC = re.compile(r"^([A-Z]+W?)(\d{6})([CP])(\d{8})$")
COLS = ["snapshot_date", "underlying", "spot", "root", "expiry", "dte", "type", "strike", "bid", "ask", "mid",
        "last", "iv", "delta", "gamma", "theta", "vega", "rho", "volume", "open_interest", "theo"]

def fetch(sym):
    url = f"https://cdn.cboe.com/api/global/delayed_quotes/options/{sym}.json"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))

def snapshot(sym):
    j = fetch(sym)
    data = j["data"]
    spot = float(data.get("current_price") or data.get("close") or 0)
    snap = (j.get("timestamp") or dt.datetime.utcnow().isoformat())[:10]
    snap_d = dt.date.fromisoformat(snap)
    rows = []
    for o in data.get("options", []):
        m = OCC.match(o.get("option", ""))
        if not m:
            continue
        root, ymd, cp, k = m.groups()
        expiry = dt.date(2000 + int(ymd[:2]), int(ymd[2:4]), int(ymd[4:6]))
        strike = int(k) / 1000.0
        dte = (expiry - snap_d).days
        if dte < 0 or dte > MAX_DTE:
            continue
        if spot and abs(strike / spot - 1) > STRIKE_BAND:
            continue
        bid, ask = o.get("bid") or 0, o.get("ask") or 0
        rows.append([snap, sym.lstrip("_"), spot, root, expiry.isoformat(), dte, cp, strike, bid, ask,
                     round((bid + ask) / 2, 4), o.get("last_trade_price"), o.get("iv"), o.get("delta"), o.get("gamma"),
                     o.get("theta"), o.get("vega"), o.get("rho"), o.get("volume"), o.get("open_interest"), o.get("theo")])
    rows.sort(key=lambda r: (r[4], r[7], r[6]))
    out_dir = os.path.join(ROOT, sym.lstrip("_"))
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{snap}.csv.gz")
    buf = io.StringIO(); w = csv.writer(buf); w.writerow(COLS); w.writerows(rows)
    with gzip.open(path, "wt", newline="") as f:
        f.write(buf.getvalue())
    return snap, spot, len(rows), os.path.getsize(path)

def main():
    ok, failed = 0, []
    for sym in CHAIN_SYMBOLS:
        try:
            snap, spot, n, size = snapshot(sym)
            if n == 0:
                raise ValueError("no contracts after filtering")
            ok += 1
            print(f"ok   {sym}: {snap}, spot {spot}, {n} contracts, {size/1024:.0f} KB")
        except Exception as e:
            failed.append(sym)
            print(f"FAIL {sym}: {type(e).__name__}: {e}")
        time.sleep(0.5)
    print(f"\nchains: {ok} ok, {len(failed)} failed {failed if failed else ''}")
    return 1 if ok == 0 else 0

if __name__ == "__main__":
    sys.exit(main())
