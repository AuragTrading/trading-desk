#!/usr/bin/env python3
"""Risk gate v1. Checks a proposed idea against the open book in ledger.csv.
Everything is in percent of book and in R, so results scale to any book size.

Usage:
  python3 risk_gate.py --book brief-paper --underlying SPY --direction "long delta" \
      --risk-pct 0.5 --reward-to-risk 0.58 --has-stop yes [--ledger ledger.csv]

--risk-pct        planned loss at the stop, as % of book, for the proposed size
--reward-to-risk  planned gain at the target divided by planned loss at the stop
Exit code 0 = PASS (may carry warnings), 1 = BLOCK. Prints the reasons and the
largest size allowed. Limits are documented in RISK_POLICY.md.
"""
import argparse, csv, sys

LIMITS = dict(
    risk_per_idea_pct=0.50,       # max loss at the stop per idea
    total_open_risk_pct=3.0,      # sum of risk to stops across open ideas
    max_open_per_underlying=2,
    dd_cut_pct=5.0,               # drawdown from peak: halve per-idea risk
    dd_stop_pct=10.0,             # drawdown from peak: stop trading, review
    month_loss_pct=3.0,           # loss in a calendar month: no new risk that month
    min_reward_to_risk=2.5,
)

def fnum(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0

def drawdown(mine):
    """Peak-to-current drawdown in % of book, rows taken in ledger order."""
    cum = peak = 0.0
    for r in mine:
        cum += fnum(r.get("pnl_pct_book")); peak = max(peak, cum)
    return peak - cum, cum

def check(rows, book, underlying, direction, risk_pct, rr, has_stop, month=None, enforce_floor=False):
    L = LIMITS; blocks, warns = [], []
    mine = [r for r in rows if r["book"] == book]
    opened = [r for r in mine if r["status"].strip().lower() == "open"]
    same = [r for r in opened if r["instrument"].split()[0].upper() == underlying.upper()]
    dd, cum = drawdown(mine)
    open_risk = sum(fnum(r.get("risk_pct_book")) for r in opened)
    cap = L["risk_per_idea_pct"]
    if dd >= L["dd_stop_pct"]:
        blocks.append(f"Drawdown {dd:.2f}% from peak is past the {L['dd_stop_pct']:.0f}% stop. No new trades; review with Anurag.")
    elif dd >= L["dd_cut_pct"]:
        cap /= 2; warns.append(f"Drawdown {dd:.2f}% from peak: per-idea risk is halved to {cap:.2f}%.")
    if month:
        m = sum(fnum(r.get("pnl_pct_book")) for r in mine if r["logged_at"].startswith(month))
        if m <= -L["month_loss_pct"]:
            blocks.append(f"Month {month} is down {-m:.2f}%, past the {L['month_loss_pct']:.0f}% monthly loss limit.")
    if not has_stop:
        blocks.append("No stop defined.")
    if len(same) >= L["max_open_per_underlying"]:
        blocks.append(f"{len(same)} ideas already open on {underlying} (limit {L['max_open_per_underlying']}): " + ", ".join(r["id"] for r in same))
    if direction.startswith("long"):
        losers = [r for r in same if r["direction"].startswith("long") and fnum(r["pnl_R"]) < 0]
        if losers:
            blocks.append("Open long-delta idea on the same underlying is losing: " + ", ".join(f"{r['id']} ({fnum(r['pnl_R']):+.2f}R)" for r in losers))
    room = min(cap, L["total_open_risk_pct"] - open_risk)
    if risk_pct > cap + 1e-9:
        blocks.append(f"Risk {risk_pct:.2f}% of book is above the {cap:.2f}% per-idea cap. Cut the size.")
    if open_risk + risk_pct > L["total_open_risk_pct"] + 1e-9:
        blocks.append(f"Total risk to stops would be {open_risk + risk_pct:.2f}%, above the {L['total_open_risk_pct']:.0f}% cap.")
    if rr < L["min_reward_to_risk"]:
        (blocks if enforce_floor else warns).append(f"Reward:risk {rr:.2f}:1 is below the {L['min_reward_to_risk']}:1 floor.")
    s = dict(cum_pct=cum, dd_pct=dd, open_ideas=len(opened), open_risk_pct=open_risk, max_risk_pct=max(room, 0.0))
    return blocks, warns, s

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--ledger", default="ledger.csv"); p.add_argument("--book", required=True)
    p.add_argument("--underlying", required=True); p.add_argument("--direction", required=True)
    p.add_argument("--risk-pct", type=float, required=True); p.add_argument("--reward-to-risk", type=float, required=True)
    p.add_argument("--has-stop", default="yes"); p.add_argument("--month", help="YYYY-MM, to apply the monthly loss limit")
    p.add_argument("--enforce-floor", action="store_true", help="block (not warn) below the R floor")
    a = p.parse_args()
    rows = list(csv.DictReader(open(a.ledger, newline="")))
    blocks, warns, s = check(rows, a.book, a.underlying, a.direction, a.risk_pct, a.reward_to_risk,
                             a.has_stop.lower() in ("yes", "y", "true", "1"), a.month, a.enforce_floor)
    print(f"Book {a.book}: {s['cum_pct']:+.2f}% since start, drawdown {s['dd_pct']:.2f}%, {s['open_ideas']} open, risk to stops {s['open_risk_pct']:.2f}%")
    print(f"Largest size allowed for this idea: {s['max_risk_pct']:.2f}% of book at risk")
    for w in warns: print("WARN:", w)
    for b in blocks: print("BLOCK:", b)
    print("RESULT:", "BLOCK" if blocks else "PASS")
    sys.exit(1 if blocks else 0)
