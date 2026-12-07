# Track-record ledger

`ledger.csv` holds one row per idea or trade.

- Append-only. A row is written before the open (ideas) or at the fill (trades). Corrections are new rows that reference the old id, never edits to entry fields. Only status, last_mark, mark_date, pnl_usd, pnl_R and pnl_pct_book are updated. Git history is the audit trail.
- `book` separates paper results (`brief-paper`, $1,000,000 notional) from real money (`MCP-6944`). They are never blended.
- `pnl_R` = P&L divided by the planned loss at the stop. `risk_pct_book` = that planned loss as % of book. `pnl_pct_book` = `pnl_R` x `risk_pct_book`.
- `taken_by_anurag` records whether Anurag took a brief pick in his own account, with his fill, once he says so.
- `evidence` names the timestamped file that shows the idea existed before the outcome.
- Every new idea must pass `risk_gate.py` (limits in `RISK_POLICY.md`) before it is published.

Rows dated 2026-11-30 to 2026-12-07 were backfilled on 2026-12-07 from the trade-of-the-day PDFs and the MCP account journal, after the fact, and normalised to 0.50% risk per idea. Rows from 2026-12-08 on are logged before the open.
