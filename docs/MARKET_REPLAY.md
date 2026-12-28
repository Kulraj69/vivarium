# Rehoboam market research · exchange ingestion and latency-aware replay

[Latest measured report and charts](https://github.com/Kulraj69/vivarium/tree/market-research/hft/results) · [Workflow](https://github.com/Kulraj69/vivarium/actions/workflows/market-research.yml) · [Earlier C++ replay](HFT.md)

Rehoboam's forecasting ledger remains the core system. This is an optional, isolated research layer for market-making and execution researchers; it neither sends orders nor predicts tradable returns. The weekly macro context and market replay clocks must not be conflated.

## Architecture

```mermaid
flowchart LR
  K[Kraken public L2]
  C[Coinbase public L2]
  L[LOBSTER historical depth 10]
  K --> CRC[Decimal book + CRC32]
  C --> SEQ[Full decimal book + sequence checks]
  CRC --> CAP[Local timestamped capture]
  SEQ --> CAP
  L --> ZIP[Paired timestamped snapshots]
  ZIP --> Q[Normalized top 10 / L1 quote]
  CAP -. received-time diagnostic .-> Q
  Q --> A[As-of signal and delayed arrival]
  A --> X[Cross spread + size and fee checks]
  X --> M[Matched metrics and CSV]
  M --> R[Aggregate SVG report]
  R --> G[market-research branch]
  F[Rehoboam macro risk context] -. separately timestamped .-> M
```

The dotted macro connection is an architectural extension point, **not used** by this backtest. The public exchange captures measure book integrity and timestamp offsets; the historical experiment is the independently reproducible execution study.

| Component | File | Responsibility |
|---|---|---|
| Historical importer | `hft/depth.py` | Verify ZIP pair, preserve event order, enforce depth and quote validity |
| Feed adapters | `hft/feeds.py` | Snapshot + absolute quantity updates; fail closed on invalid session |
| Backtest | `hft/backtest.py` | Fixed causal signals, matched execution scenarios, explicit trade costs |
| Input runner | `hft/study.py` | Bounded acquisition and explicit source status |
| Report | `hft/report.py` | Publish JSON/CSV, two horizon heatmaps and capture-offset chart |
| CI | `.github/workflows/market-research.yml` | Independent source jobs; aggregate-only publication |

## Sources and scope

- [Kraken spot WebSocket v2 book](https://docs.kraken.com/exchange/api-reference/spot-websocket-v2/book), public BTC/USD, ten levels. Validate [CRC32](https://docs.kraken.com/exchange/guides/websockets/book-checksum-v2) after every snapshot/update; preserve decimal wire scale and truncate to subscribed depth. Zero quantity removes a level. Connection loss, crossed/empty book or checksum error invalidates the session.
- [Coinbase Advanced Trade WebSocket overview](https://docs.cdp.coinbase.com/coinbase-app/advanced-trade-apis/websocket/websocket-overview) and [public-channel guide](https://docs.cdp.coinbase.com/coinbase-app/advanced-trade-apis/guides/websocket), BTC-USD. One product and channel, check sequence values across every sequenced envelope before filtering the L2 channel; hold complete book locally before extracting best ten. No exchange credentials required. No reconnect stitching; rerun from a new directory.
- [LOBSTER public sample archive](https://php.lobsterdata.com/info/DataSamples.php), AAPL, AMZN, GOOG, MSFT and INTC, depth ten, June 21, 2012. Event and post-event book CSVs must correspond. Invalid/halt records fail the input rather than bridging that interruption. Nanosecond timestamps with extra fractional precision are rounded up; backward timestamps of at most 1 ms are delayed to the prior watermark in original file order. Larger regressions invalidate the session. Counts and maximum regression are published. This is a conservative availability correction, not an assertion of exact exchange sequencing. Inputs are historical samples, not a current Nasdaq feed. Raw data is downloaded for local evaluation; published output contains aggregate counts, metrics, source URLs and archive hashes only. Review data-provider terms before collecting or sharing market data.

All captures are bounded, normally 45 seconds. Local raw JSONL records original message text plus monotonic receive clock and UTC wall timestamp. A book must have at least ten updates and two seconds of coverage to pass. A Coinbase sequence discontinuity or Kraken checksum mismatch discards that session. The aggregate has explicit status, source name and error if any; no fake substitute. Coinbase uses message-envelope timestamps; Kraken uses event timestamps. Wall minus source time includes clock error, software scheduling and exchange aggregation. Negative offsets are counted, not discarded. Do not infer physical network delay from this measurement.

## Replay contract

Every eligible decision uses one-second grid time t. The market observation is the last quote at or before t − feed delay. Arrival price is the last book at or before t + outbound delay. Exit price is the last book at or before t + outbound delay + holding horizon. Tied time observations preserve file order. Including all observations sharing a timestamp is an explicit optimistic tie assumption. Historical timestamps lack actual receipt/acknowledgment times; delays are simulated, not measured. Local capture replay (optional) uses local received time, not exchange time.

```mermaid
sequenceDiagram
  participant B as Book
  participant S as Signal
  participant E as Execution simulator
  B->>S: As-of t minus feed delay
  Note over S: Fixed imbalance threshold at t
  S->>E: Hypothetical marketable 1-share order
  B->>E: As-of t plus outbound delay
  Note over E: Cross spread; check visible size
  B->>E: As-of arrival plus holding horizon
  Note over E: Cross spread to close; charge both legs
```

A shared grid requires all scenario cutoffs to have a book no more than five seconds old. This creates retrospectively matched opportunities and can introduce completion-selection bias; counts are published. No signal uses a future quote. Exit time is set before outcomes are inspected; all diagnostics are conditional on coverage.

Two fixed hypotheses use L1 and summed L10 quantity imbalance (bid size minus ask size divided by their sum). Buy above/equal to +0.6, sell below/equal to −0.6, flat otherwise. Thresholds were chosen for teaching, not optimized. We test 100 and 1,000 ms holds, equal feed/order delays of 0/1/10/50/100 ms plus 100/0 and 0/100 ms. Non-overlapping one-second decision grid per scenario. No-trade reference has zero P&L and no costs.

### Executable-price approximation

A hypothetical marketable buy uses the displayed ask; a sell uses the bid. The opposite side closes the trade. One share is required at both legs; insufficient entry size is rejected; insufficient exit size is unresolved (no free liquidation or fabricated P&L). Direction, entry and exit quantity checks use only their respective timestamps. Cost equals gross crossing markout minus fee and extra adverse slippage in bps of each leg's notional, normalized to initial midpoint. Report tests zero and 0.5 bps per side (hypothetical, not venue-specific rates) with zero additional slippage. Research function accepts additional slippage. Short legs are conceptual, not borrow/locate modeling.

For each policy/scenario, results include:
- number of signals, completed round trips, rejected entries and unresolved exits;
- gross and net basis points per completed round trip;
- positive net fraction;
- net bps per eligible grid point (null if any unresolved exit; not a compounded portfolio return).

This is a taker-style quote markout stress test. It is **not** a matching engine, actual execution or financial advice. No passive queue position, hidden liquidity, market impact, cancel/replace, exchange ack, short constraints or real commissions. Same day across symbols, no independent held-out sessions or statistical edge claim.

## Reproduce locally

```bash
python -m pip install -r hft/requirements.txt
python -m unittest discover -s hft
mkdir -p runs/market/aggregate
python hft/study.py AAPL --directory runs/market/raw --out runs/market/aggregate/AAPL.json
python hft/study.py kraken --directory runs/market/raw --out runs/market/aggregate/kraken.json
python hft/study.py coinbase --directory runs/market/raw --out runs/market/aggregate/coinbase.json
# Use a fresh output folder for each raw capture. For a local received-clock diagnostic:
python hft/feeds.py kraken --seconds 45 --directory runs/local-kraken
# Local output (missing sources appear explicitly):
python hft/report.py runs/market/aggregate runs/market/report --run-url local --commit "$(git rev-parse HEAD)"
```

For an authorized locally downloaded historical ZIP:
```bash
python hft/backtest.py path/to/sample.zip --symbol AAPL
```

The matrix workflow downloads the five listed ten-level ZIPs independently and tests both public exchange streams. No raw file is uploaded to Actions artifacts or committed. A separate publication job writes an aggregate-only report to `market-research/hft/results/`. That branch is a publication target, not the code's development branch. Each report links to its run and exact source commit, and the branch history preserves prior reports. Run it manually from Actions for a new capture; it is not a continuously running feed collector.

## Next stages

1. Long-lived capture process with reconnect/resnapshot, persisted session metadata, book checkpointing, measured receiver lag and backpressure tests.
2. Multi-day authorized equity/futures archives and chronological out-of-sample experiments. Capture arrival timestamps and exchange sequence gaps.
3. True execution simulation: L3/order lifecycle, passive queue model, partial fills, trade-through, outages, acknowledgments and market impact, with venue-specific charges.
4. C++/Rust exchange decoders and deterministic binary storage, benchmark end-to-end on dedicated hardware.
5. Point-in-time macro context conditioning from Rehoboam's prospective forecast ledger, with expiry and independent evaluation; never block the market data loop.


## Next phase: passive execution and durable captures

See [Execution lab](EXECUTION_LAB.md) for the shipped rotation/replay recorder, scheduled aggregate capture ledger, and visible-execution queue sensitivity experiment. The original taker markout study remains separate.
