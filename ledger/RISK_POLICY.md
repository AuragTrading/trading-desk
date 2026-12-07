# Risk policy v1 (2026-12-07)

Limits are set the way a multi-manager fund sets them for a new PM: tight, in percent of book, with automatic cuts on drawdown. Results are reported in R and percent, so they scale to any capital.

| Limit | Value | Why |
| --- | --- | --- |
| Paper book | $1,000,000 notional | A typical starting allocation scale for a new PM; makes position sizes realistic (tens of SPY spreads, not one) |
| Risk per idea | 0.50% of book at the stop | Common range is 0.25–1%; 0.5% means 20 straight full losses to reach the stop-out |
| Total risk to stops | 3% of book | Caps the damage if every open idea stops on the same day |
| Open ideas per underlying | 2, in different structures or expiries | Week 1: five long-SPY picks, three stops on one day |
| Adding to a loser | No new long-delta idea while an open one on the same underlying is losing | Same lesson |
| Drawdown from peak | 5%: per-idea risk halved. 10%: stop trading and review | Pod-style rule: capital is cut at about 5% and pulled at about 7.5–10% |
| Monthly loss | 3%: no new risk for the rest of the month | Standard monthly loss limit |
| Reward:risk floor | Options at least 4R vs the managed stop and 2.5:1 vs full premium; stocks at least 3R | Anurag's rule. Brief picks below it are labelled, not hidden |
| Stop | Every idea has one, set before entry | |
| Target | Annualised vol 8–10%, Sharpe above 1, correlation to SPY below 0.5 | What an allocator looks for; measured monthly once there are 3 months of data |

The drawdown and per-idea numbers are conventions drawn from how multi-manager funds are generally described, not from any one firm's rulebook. Anurag can change any of them; every change is a new dated version of this file.

The MCP account (real money, about $500) keeps its own agreed rules: at most 25% per position, a stop on every trade, check in at -20%.
