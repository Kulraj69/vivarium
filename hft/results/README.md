# Rehoboam · Market microstructure results

[Reproduction run](https://github.com/Kulraj69/vivarium/actions/runs/52013581080) · [Source commit](https://github.com/Kulraj69/vivarium/commit/4ff91655dd680558fb58843ffed9261987f67f1a) · [Methods](https://github.com/Kulraj69/vivarium/blob/main/docs/MARKET_REPLAY.md)

**5/5 historical order books and 2/2 live feeds passed.** Raw market data is not redistributed.

## Source execution status

| Source | Status | Events / updates | Coverage |
|---|---|---:|---|
| AAPL | passed | 400,391 | 2012-06-21; 23,361 matched grid points; 37 excluded |
| AMZN | passed | 269,748 | 2012-06-21; 23,111 matched grid points; 287 excluded |
| GOOG | passed | 147,916 | 2012-06-21; 22,657 matched grid points; 741 excluded |
| MSFT | passed | 668,765 | 2012-06-21; 23,393 matched grid points; 5 excluded |
| INTC | passed | 624,040 | 2012-06-21; 23,393 matched grid points; 5 excluded |
| kraken | passed | 1,619 | 2026-12-26T21:48:51.587425+00:00; 45.1s; all CRC32 checks passed |
| coinbase | passed | 824 | 2026-12-26T21:48:53.760514+00:00; 45.1s; contiguous sequenced connection envelopes |

### Historical clock audit

| Symbol | Rounded sub-ns values | Delayed regressions | Max regression (ns) |
|---|---:|---:|---:|
| AAPL | 0 | 0 | 0 |
| AMZN | 2 | 0 | 0 |
| GOOG | 0 | 0 | 0 |
| MSFT | 3 | 0 | 0 |
| INTC | 5 | 0 | 0 |

Sub-ns timestamps are rounded upward; regressions of 1 ms or less are delayed to the prior watermark without reordering snapshots. Larger regressions are rejected.

## Historical latency sweep

NASDAQ LOBSTER depth-10 snapshots. All policies and delays use identical eligible decision points within each instrument. L1 uses quantity imbalance at the best quote; L10 sums the ten displayed levels. Both use fixed ±0.6 thresholds, 1-share hypothetical round trips, 100/1,000 ms holds and the five matched feed/order delays shown. Zero is the no-trade baseline.

Amounts are **basis points per completed round trip**, not an account return. Hypothetical 0.5 bps per side; no additional slippage in this run. Size insufficiency is reported; unresolved exits are not priced. All quotes at each cutoff are as-of snapshots, not guaranteed fills.

![100ms net markout heatmap](markout-100ms.svg)

![1 second net markout heatmap](markout-1000ms.svg)

### Execution quality at 100 ms hold / 10 ms per path

| Instrument | Policy | Signals | Completed | Entry rejected | Exit unresolved | Gross bps/fill | Net bps/fill |
|---|---|---:|---:|---:|---:|---:|---:|
| AAPL | L1 | 9,794 | 9,794 | 0 | 0 | -2.670 | -3.670 |
| AAPL | L10 | 1,806 | 1,806 | 0 | 0 | -2.589 | -3.589 |
| AMZN | L1 | 9,880 | 9,880 | 0 | 0 | -5.824 | -6.824 |
| AMZN | L10 | 767 | 767 | 0 | 0 | -6.067 | -7.067 |
| GOOG | L1 | 8,154 | 8,154 | 0 | 0 | -4.883 | -5.883 |
| GOOG | L10 | 931 | 931 | 0 | 0 | -5.922 | -6.922 |
| MSFT | L1 | 2,909 | 2,909 | 0 | 0 | -3.246 | -4.246 |
| MSFT | L10 | 0 | 0 | 0 | 0 | — | — |
| INTC | L1 | 2,585 | 2,585 | 0 | 0 | -3.679 | -4.679 |
| INTC | L10 | 72 | 72 | 0 | 0 | -3.942 | -4.942 |

## Live feed validation

![Live timestamp offset](capture-lag.svg)

| Venue | Timestamp samples | Negative offsets | p50 ms | p95 ms | p99 ms |
|---|---:|---:|---:|---:|---:|
| kraken | 1,619 | 0 | 54.725 | 126.614 | 218.073 |
| coinbase | 824 | 0 | 53.249 | 53.976 | 128.586 |

## Reproducibility and limitations

- [Machine-readable results](results.json) (includes archive/capture SHA-256, clock semantics, all hypotheses, and counts).
- [All historical scenarios CSV](results.csv), including zero-fee and separate feed-only/outbound-only stress cases.
- Same historical date across symbols; not an independent multi-day holdout. No fitted parameters and no claim of an edge.
- Conditional markouts omit unresolved exits; per-grid outcome is null if any are unresolved. Staleness screening uses future completion availability, so this is a matched retrospective diagnostic, not a deployable strategy.
- No queue simulation, resting orders, hidden liquidity, fees actually applicable to a user, short-locate assumptions, impact, colocation or real fills.
- Capture measurements include clock offset, software overhead and source timestamp differences; short cloud samples do not characterize exchange latency. Missing feeds are not replaced with synthetic results.
