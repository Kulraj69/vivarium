# Rehoboam · Market microstructure results

[Reproduction run](https://github.com/Kulraj69/vivarium/actions/runs/51756833644) · [Source commit](https://github.com/Kulraj69/vivarium/commit/05a20c9930b0655206538b6d73a0c06fdd6ef876) · [Methods](https://github.com/Kulraj69/vivarium/blob/main/docs/MARKET_REPLAY.md)

**2/5 historical order books and 1/2 live feeds passed.** Raw market data is not redistributed.

## Source execution status

| Source | Status | Events / updates | Coverage |
|---|---|---:|---|
| AAPL | passed | 400,391 | 2012-06-21; 23,361 matched grid points; 37 excluded |
| AMZN | unavailable | — | ValueError: Invalid time at 29332 |
| GOOG | passed | 147,916 | 2012-06-21; 22,657 matched grid points; 741 excluded |
| MSFT | unavailable | — | ValueError: Invalid time at 7815 |
| INTC | unavailable | — | ValueError: Invalid time at 178417 |
| kraken | passed | 2,704 | 2026-12-25T08:40:10.627495+00:00; 45.1s; all CRC32 checks passed |
| coinbase | unavailable | — | ValueError: Coinbase sequence gap; discard session |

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
| GOOG | L1 | 8,154 | 8,154 | 0 | 0 | -4.883 | -5.883 |
| GOOG | L10 | 931 | 931 | 0 | 0 | -5.922 | -6.922 |

## Live feed validation

![Live timestamp offset](capture-lag.svg)

| Venue | Timestamp samples | Negative offsets | p50 ms | p95 ms | p99 ms |
|---|---:|---:|---:|---:|---:|
| kraken | 2,704 | 0 | 65.939 | 218.584 | 273.147 |

## Reproducibility and limitations

- [Machine-readable results](results.json) (includes archive/capture SHA-256, clock semantics, all hypotheses, and counts).
- [All historical scenarios CSV](results.csv), including zero-fee and separate feed-only/outbound-only stress cases.
- Same historical date across symbols; not an independent multi-day holdout. No fitted parameters and no claim of an edge.
- Conditional markouts omit unresolved exits; per-grid outcome is null if any are unresolved. Staleness screening uses future completion availability, so this is a matched retrospective diagnostic, not a deployable strategy.
- No queue simulation, resting orders, hidden liquidity, fees actually applicable to a user, short-locate assumptions, impact, colocation or real fills.
- Capture measurements include clock offset, software overhead and source timestamp differences; short cloud samples do not characterize exchange latency. Missing feeds are not replaced with synthetic results.
