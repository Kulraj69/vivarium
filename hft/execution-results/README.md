# Rehoboam · passive execution experiments

[Reproduction run](https://github.com/Kulraj69/vivarium/actions/runs/52013581094) · [Source commit](https://github.com/Kulraj69/vivarium/commit/4ff91655dd680558fb58843ffed9261987f67f1a) · [Method](https://github.com/Kulraj69/vivarium/blob/main/docs/EXECUTION_LAB.md)

**5/5 historical sources passed.** These are hypothetical quote/trade-replay outcomes, not real executions.

| Symbol | Status | Book events | Matched decisions |
|---|---|---:|---:|
| AAPL | passed | 400,391 | 23,361 |
| AMZN | passed | 269,748 | 23,119 |
| GOOG | passed | 147,916 | 22,659 |
| MSFT | passed | 668,765 | 23,394 |
| INTC | passed | 624,040 | 23,392 |

![Passive share fill sensitivity](fills.svg)

### 750 ms resting period, 10 ms delay per path

| Symbol | Queue assumption | Accepted | Partially filled orders | Filled shares | Fill % | Closed-share net bps | Unresolved shares | Censored orders |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| AAPL | displayed | 9,742 | 22 | 9,142 | 0.94 | -1.60 | 0 | 115 |
| AAPL | zero | 9,742 | 148 | 71,316 | 7.32 | -1.72 | 0 | 13 |
| AMZN | displayed | 9,857 | 6 | 2,622 | 0.27 | -3.17 | 0 | 29 |
| AMZN | zero | 9,857 | 78 | 27,875 | 2.83 | -2.90 | 0 | 0 |
| GOOG | displayed | 8,142 | 5 | 1,688 | 0.21 | -2.44 | 0 | 18 |
| GOOG | zero | 8,142 | 35 | 19,383 | 2.38 | -2.89 | 0 | 4 |
| MSFT | displayed | 2,909 | 0 | 100 | 0.03 | -3.92 | 0 | 14 |
| MSFT | zero | 2,909 | 3 | 8,224 | 2.83 | -0.89 | 0 | 0 |
| INTC | displayed | 2,585 | 0 | 600 | 0.23 | -4.34 | 0 | 9 |
| INTC | zero | 2,585 | 5 | 6,213 | 2.40 | -0.80 | 0 | 0 |

[All scenarios CSV](results.csv) · [JSON and input hashes](results.json)

**Scope.** One day (2012-06-21), same sample date across assets. A virtual post-only order joins the displayed queue at the lagged best quote; the zero-ahead alternative is optimistic. Executions of visible orders at the same resting side and exact price advance its queue. Hidden executions and cancellations never grant fill credit. If the price moves outside observable depth or the opposite side crosses the limit, further fill credit is censored. Liquidation sweeps up to ten displayed levels; unresolved shares have no invented exit price. Net bps is weighted by closed share entry notional, conditional on closure. Fees are hypothetical 0.2 bps maker and 0.5 bps taker. Stale cutoffs are excluded retrospectively; orders and fills are not guaranteed. No impact, hidden queue priority, borrowing or real order routing.
