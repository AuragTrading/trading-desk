# trading-desk

Anurag's AI analyst desk: research desks per asset class, a risk gate, execution, and a track-record ledger.

- `ledger/` — the append-only idea and trade ledger, the risk gate and the risk policy.
- `infra/` — the data store. `fetch_prices.py` (daily price history) and `fetch_chains.py` (option-chain snapshots) write into `data/`. `universe.py` lists the symbols.
- `desks/equities/` — the SPY/equity desk's analysts. `price_stats.py` is layer 2 (z-scores, trend, realised vol).
- `data/` — raw and derived data, written by the nightly job. `reports/latest/` — the analysts' current output.
- `.github/workflows/nightly-data.yml` — runs the fetchers and analysts every weekday after the close and commits the result.
