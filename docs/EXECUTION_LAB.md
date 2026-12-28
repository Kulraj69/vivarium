# Rehoboam · passive execution laboratory

[Published queue experiment](https://github.com/Kulraj69/vivarium/tree/execution-research/hft/execution-results) · [Capture evidence ledger](https://github.com/Kulraj69/vivarium/tree/execution-research/hft/capture-ledger) · [Workflow](https://github.com/Kulraj69/vivarium/actions/workflows/execution-research.yml) · [Prior taker study](MARKET_REPLAY.md)

This research tier is separate from the Forecast Atlas and its prospective macro ledger. No strategy submits orders, manages accounts or claims alpha. The new phase studies why a displayed quote or a predicted direction does not imply an executable passive fill.

## Architecture

```mermaid
flowchart TD
  K[Kraken L2 public] --> V[Exact decimal and CRC]
  C[Coinbase L2 public] --> V2[Sequence integrity]
  V --> W[Local wire journal]
  V2 --> W
  W --> O[Offline reconstruction and SHA-256]
  O --> S{Integrity and coverage}
  S -->|pass| M[Atomic sealed manifest]
  S -->|fail| Q[Rejected quarantine]
  M --> R[Aggregate capture ledger]
  L[LOBSTER paired depth-10 message and book files] --> T[Fixed-point event arrays]
  T --> A[Delayed post-only entry]
  A --> P[Visible execution queue proxy]
  P --> E[Partial fills and depth-walk unwind]
  E --> J[Scenario CSV and fill sensitivity chart]
```

## Recorder

`hft/recorder.py` runs as a local Linux/macOS process. Each rotation creates an exclusive timestamped staging directory, opens a new read-only public WebSocket connection and rebuilds from a fresh snapshot. Kraken verifies every book CRC and Coinbase checks sequenced envelopes. `hft/feeds.py` records original wire frames, local UTC and monotonic clocks, writes only within its byte budget, and requires minimum streaming coverage. After closing the connection, the recorder fsyncs the raw journal and independently reconstructs the book from disk, checks frame/update counts and SHA-256 against the live summary, fsyncs and atomically renames the manifest and session directory. A failed attempt is marked rejected; a crashed partial directory is quarantined at restart. The per-venue filesystem lock prevents simultaneous writers; no file is automatically deleted.

```bash
python -m pip install -r hft/requirements.txt
# Two local 60-second segments:
python hft/recorder.py kraken --root runs/capture --seconds 60 --segments 2 --quota-mib 1024
# Continuous local rotation with bounded disk use (Ctrl-C to stop):
python hft/recorder.py coinbase --root runs/capture --seconds 60 --segments 0 --quota-mib 1024
```

Continuous means repeated independent rotations with connection setup/resnapshot gaps. It is not gapless exchange coverage. A failure triggers bounded exponential retry; exhausting the byte quota stops the process. Forensic replay of a sealed journal:

```bash
PYTHONPATH=hft python -c 'import json,sys; from recorder import verify; from pathlib import Path; p=Path(sys.argv[1]); m=json.loads((p/"manifest.json").read_text()); print(verify(p/(m["venue"]+".jsonl"),m["venue"],m["capture"]))' runs/capture/kraken/SESSION.sealed
```

The public Actions schedule captures two 25-second segments per venue twice daily (01:17 and 13:17 UTC, subject to GitHub scheduling). It publishes immutable run/attempt entries and a cumulative summary on a separate branch. Raw journals on hosted runners are discarded. The GitHub ledger measures capture coverage and integrity; it is not a raw archive, and no user credentials or trading endpoints are used. Retain raw data locally only as allowed by provider terms.

## Passive order replay

Historical inputs are the five public LOBSTER Nasdaq TotalView samples (June 21 2012, ten book levels). Read the [data structure](https://php.lobsterdata.com/info/DataStructure.php) and [sample register](https://php.lobsterdata.com/info/DataSamples.php). Event types include visible executions, cancellations, deletions, hidden executions and crosses. Event and post-event book rows remain aligned and ordered. Decimal time artifacts are rounded upward to nanoseconds; bounded clock regressions delay availability (no reordering). Store compact signed integer arrays for event timestamps, messages, prices in USD × 10,000, and book sizes in shares. Quote integrity is checked by the shared depth importer.

The decision grid is one second. Test a fixed L1 imbalance threshold ±0.6, using the as-of book at t − delay. Choose the observed same-side best price for a virtual 100-share post-only order. If the imbalance is insufficient, stay flat. At t + delay, reject if the order crosses or the price is no longer displayed. All state lookups use the last message at or before the cutoff; equal-time events are processed before a virtual action.

```mermaid
sequenceDiagram
  participant B as Historical book
  participant H as Hypothesis
  participant Q as Virtual queue
  participant U as Unwind
  B->>H: t minus feed delay
  H->>Q: t plus outbound delay, join observed price
  Note over Q: displayed size ahead or zero (sensitivity)
  B->>Q: visible executions, exact price and resting side
  Note over Q: partial fills, no credit for cancel/hidden events
  H->>Q: effective cancel at t + delay + hold
  H->>U: unwind at t + 2*delay + hold
  B->>U: walk opposite side up to ten levels
```

Use 0/10/100 ms delay on **each** path and 250/750 ms resting periods. The maximum modeled lifecycle is 950 ms, less than the grid spacing. The same matched grid is used across all cases; stale states over five seconds and incomplete end windows are excluded, making this a retrospective diagnostic, not an online policy. There is no concurrent virtual position in each scenario.

Two independent sensitivity models:
- **Displayed queue ahead:** start behind all displayed quantity at the entry price. Only observed type-4 (visible resting limit order execution) shares on the same side and price consume ahead; residual execution shares fill the virtual order up to remaining quantity.
- **Zero ahead:** optimistic stylized sensitivity, same occurrences but no initial queue ahead. This is not a guaranteed upper bound on realized performance.

Cancellations and hidden executions receive no fill credit because exact queue attribution is unavailable. If the virtual limit drops beyond the visible book or the opposite quote crosses it before full fill, stop granting fills and mark visibility censored. This is deliberately cautious but cannot be an exact counterfactual: our virtual order did not exist in historical data. We do not simulate exchange priority rules, market impact, order acknowledgments, hidden queues, trade-through, borrowing, or other venue-specific rules. A cancellation is modeled as effective at the end of the hold. Any fills are unwound after another outbound delay by sweeping the opposing visible depth. Unclosed shares are explicitly reported; P&L for those shares remains unpriced.

Prices and notionals are fixed-point until fee arithmetic. Hypothetical maker fee 0.2 bps, taker fee 0.5 bps; not a user's actual venue rates. Net bps is the sum of closed-share net markouts divided by their entry notional; not a portfolio return. Fill fraction = filled shares / (100 × accepted orders). Report signal counts, post-only rejections, missing entry levels, full and partial fills, censored orders, closed and unresolved shares. Results are conditional on accepted orders and observable history, not a demonstration of trading edge.

## Reproduce

```bash
python -m unittest discover -s hft
mkdir -p runs/execution/aggregate
python hft/execution_study.py AAPL --directory runs/execution/raw --out runs/execution/aggregate/passive-AAPL.json
# Or use an authorized local paired ZIP.
python hft/passive.py /path/to/LOBSTER_sample.zip --symbol AAPL
# Repeat for AMZN, GOOG, MSFT and INTC.
```

The push/manual workflow runs five historical inputs and two live feed jobs, then renders charts, CSV and JSON with hashes and provenance from their aggregate inputs. Scheduled runs only refresh the capture ledger, leaving historical reports unchanged. Missing/failed inputs are visible; no synthetic data substitutes. The previous market-research branch remains independent.

## Remaining research steps

- Point-in-time multi-day evaluation using authorized raw equity/futures or locally retained crypto history.
- Independent order-level queue reconstruction with explicit cancellation attribution, trade/quote alignment and order acknowledgments.
- Recorder metrics, alerting, reconnect downtime, capture retention tooling and dedicated synchronized clocks.
- A proper controlled test of whether Rehoboam's slower forecast ledger adds predictive information beyond price/liquidity baselines.
