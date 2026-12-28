# Rehoboam · Market research handbook

[Live oil research](https://kulraj69.github.io/vivarium/#oil) · [Code and tests](https://github.com/Kulraj69/vivarium/tree/main/hft) · [Source register](https://github.com/Kulraj69/vivarium/blob/main/docs/ENERGY.md) · [System design](https://github.com/Kulraj69/vivarium/blob/main/docs/ARCHITECTURE.md)

**How much does stale information hurt a short-horizon estimate?** This project gives researchers a reproducible way to answer that question on quote data. A separate experiment asks whether inventories or flows improve a weekly Brent forecast. Both record what information was available when an estimate was made.

The code runs offline with a generated fixture. The oil dashboard and the historical quote experiment are available now. The order-book workbench pictured below is a proposed interface. There is no exchange connection, order gateway, broker integration, trading recommendation or claim of live trading performance.

## 1. Evaluate the evidence first

### Weekly oil events

![104 weeks of reconstructed Brent probabilities, with realized events and Brier scores](figures/brent.svg)

The event is a weekly average move of at least 10% in either direction from the original Brent reading three weeks earlier. The 104-week launch replay used revised data through 18 December 2026. This is a frozen reference, while the website’s 104-week window moves forward.

| Target weeks | Count | Events | Original loss | Storage loss | Flow loss |
|---|---:|---:|---:|---:|---:|
| All | 104 | 24 | 0.176798 | 0.176627 | 0.175362 |
| 2025 | 52 | 2 | 0.041667 | 0.040995 | 0.040613 |
| 2026 through 18 Dec | 51 | 22 | 0.317903 | 0.318238 | 0.316095 |

One target in December 2024 completes the 104 weeks. Loss is the mean of (probability − outcome)². Lower values are better. Storage helped slightly over the full sample and hurt in the 2026 subset. In 2025 a constant zero estimate would have scored 2/52, about 0.03846, lower than all three models that year. This is a useful warning about rare events. Look at calibration, frequency, uncertainty and matched live results before deciding whether any extra complexity earns its keep.

### Quote replay

Three questions guide the experiment. Does the quoted size tell us anything about the next midpoint? Does the answer change with a delayed feed? How much time does local parsing and arithmetic cost?

The example uses the public LOBSTER AAPL one-level sample for 21 June 2012. We processed 118,497 updates. A one-second grid yielded **22,454 matched decisions**. Another 944 failed the common freshness test. For every retained decision, all delays and horizons have a valid quote.

![Midpoint and microprice errors under simulated delays](figures/delay.svg)

| Feed delay | Midpoint, 100 ms | Microprice, 100 ms | Midpoint, 1 s | Microprice, 1 s |
|---|---:|---:|---:|---:|
| 0 ms | 0.2670 | 3.7558 | 1.6790 | 4.3888 |
| 1 ms | 0.2706 | 3.7553 | 1.6786 | 4.3875 |
| 10 ms | 0.2878 | 3.7582 | 1.6881 | 4.3934 |
| 50 ms | 0.3745 | 3.7860 | 1.7448 | 4.4213 |
| 100 ms | 0.4808 | 3.8313 | 1.8110 | 4.4588 |

Each entry is mean absolute error in US cents per share. The midpoint won across this grid. With 100 ms of simulated delay, its 100 ms forecast error rose by about 0.214 cents. On this sample, a large size imbalance often moves the microprice away from a midpoint that barely changes over the next 100 ms.

This is one historical day, one stock and best quotes on one venue. Delay is simulated, not measured network latency. There are no fees, queue positions, fills or realized returns in the experiment. The oil data played no role in this replay. Combining a 2026 forecast with 2012 events would introduce future information.

[Full-precision results](https://github.com/Kulraj69/vivarium/blob/main/hft/example.json) · [Recorded run](https://github.com/Kulraj69/vivarium/actions/runs/51655054318) · [Evaluation code](https://github.com/Kulraj69/vivarium/blob/main/hft/evaluate.py)

## 2. Architecture and responsibility

![Separate quote-replay and weekly-publication pipelines](figures/clocks.svg)

| Component | Reads | Produces | Failure behavior |
|---|---|---|---|
| Python importer | Paired LOBSTER messages and books | Six integer columns | Reject ambiguous files, halts, missing rows and invalid times |
| C++17 replay | Normalized snapshots | Spread, midpoint, imbalance, microprice | Stop on gap, duplicate, invalid sizes, nonmonotonic time or crossed book |
| Python evaluation | Feature rows from a completed replay | Matched errors by delay and horizon | Reject invalid sequence, skip stale grid points |
| Public oil workers | EIA, FRED and the original issue | Separate estimates and outcomes | Isolate a missing dependency to its own model |
| Local context process | Public comparison ledger | Atomically replaced JSON file | Expire or mark unavailable on failed refresh |

**Where this fits at a trading firm.** A market-data engineer can reproduce feed anomalies with a minimal fixture. A quant can measure how quickly an estimate loses accuracy. A research infrastructure team can compare parser builds using exactly the same input. A risk team can review an expiring weekly context file outside the execution process. The current dashboard relies on scheduled GitHub Actions and cached public downloads. It is not a real-time exchange or economic-release feed.

### What the clocks mean

Quote time is the source’s session-relative timestamp. It has no associated receive timestamp in the sample. Publication time is the instant an estimate is recorded. Local first-seen time is the earliest instant this installation observed a particular state. Keep all three distinct.

For a future joint study, record venue, instrument, session date, time zone and the exchange and receiver clocks. Convert to UTC with an exchange calendar, preserving daylight-saving transitions. Attach a context row only if its first-seen time is no later than the event and the event precedes expiry. Archive the original states before replay. A download made today cannot prove that a signal was available in the past.

## 3. Build and run

Use a Linux shell with Python 3.11 or newer and a C++17 compiler. All commands run in the repository root. The market-data tools use the standard libraries.

```sh
git clone https://github.com/Kulraj69/vivarium.git
cd vivarium
mkdir -p runs
g++ -O3 -std=c++17 -Wall -Wextra -Werror hft/replay.cpp -o runs/replay
python3 -m unittest discover -s hft
python3 hft/normalize.py --fixture 200000 > runs/fixture.csv
runs/replay --bench < runs/fixture.csv
```

The fixture uses seed 2026, 50 μs between records and randomly varied sizes. Its 200,000 rows cover only ten seconds. Use it for correctness and timing, never as financial evidence.

### Reproduce the AAPL experiment

Download the AAPL level-one ZIP from [LOBSTER sample files](https://php.lobsterdata.com/info/DataSamples.php). The direct command below uses the same file as the recorded run. Keep data under runs, which Git ignores. Respect source terms for any additional use or redistribution.

```sh
set -e
curl -fLsS --max-time 60 --max-filesize 60000000 \
  https://php.lobsterdata.com/info/sample/LOBSTER_SampleFile_AAPL_2012-06-21_1.zip \
  -o runs/aapl.zip
python3 hft/normalize.py --lobster runs/aapl.zip > runs/aapl.csv
runs/replay < runs/aapl.csv > runs/features.tmp
mv runs/features.tmp runs/features.csv
python3 hft/evaluate.py < runs/features.csv > runs/results.json
python3 -m json.tool runs/results.json
runs/replay --bench < runs/aapl.csv
```

Check the event count and matched grid size against the published results. If the provider changes the sample, retain a file digest, the retrieval time and the source version before comparing numbers. CI runs the synthetic tests independently. The public download is optional and can fail without breaking those tests. Inspect the actual sample step in Actions before reporting a successful replay.

### Data contract

The normalized file is headerless and contains exactly six integers per line. Keep one instrument and session per file.

| Position | Field | Rule |
|---:|---|---|
| 1 | seq | Local ordinal starting at one, incrementing by one |
| 2 | ns | Nanoseconds since midnight in the sample’s session clock |
| 3 | bid | Best bid in 1/10,000 USD |
| 4 | bid_qty | Positive displayed bid size |
| 5 | ask | Best ask in 1/10,000 USD, strictly above bid |
| 6 | ask_qty | Positive displayed ask size |

The ordinal is assigned during import. It catches records dropped downstream. It cannot detect an event the source omitted before normalization. The parser uses the first four order-book columns even when more levels are present. It does not reconstruct individual order queues. Reject partial output if any command exits with an error. The benchmark expects more than 1,000 valid records.

### Worked quote

Take a bid of $100.00 for 300 shares and an ask of $100.02 for 100 shares. In normalized units the row is as follows.

```text
1,34200000000001,1000000,300,1000200,100
```

| Feature | Formula | Result |
|---|---|---:|
| Spread | ask − bid | $0.02 |
| Midpoint | (ask + bid) / 2 | $100.01 |
| Imbalance | (bid size − ask size) / total size | 0.50 |
| Microprice | midpoint + spread × imbalance / 2 | $100.015 |

The microprice weights the ask by bid quantity and the bid by ask quantity. It is a descriptive size-weighted estimate. The table above tests whether it actually improves future midpoint estimates. The engine emits price fields in the input scale, with fractional units retained where needed.

### Evaluation algorithm

1. Pick each whole second t for which the maximum delay and future horizon fit within the session.
2. For delay d, use the last snapshot at or before t − d. For horizon h, use the last midpoint at or before t + h. Resolve equal timestamps in file order.
3. Exclude a grid time from every cell if any required quote is over five seconds old relative to its cutoff. This holds the sample constant across experiments.
4. Accumulate the absolute difference between each estimate and the future midpoint. Divide by 100 to convert price units to cents. Divide by the retained count.
5. Separate the simulated feed delay from processing costs. The replay streams quotes. The evaluator holds arrays in memory and uses binary search, so it belongs outside a latency-sensitive process.

### Benchmark interpretation

For a local run on an AMD EPYC 9V74 virtualized environment with g++ 14.2 and the synthetic fixture, the measured times were 80 ns at p50, 91 ns at p95, 110 ns at p99 and 140 ns at p99.9. The maximum was 96,553 ns. The first 1,000 records were excluded from the timing distribution.

These are one-run measurements of CSV field parsing, validation, feature arithmetic and checksum updates, with clock overhead. Line reads, result formatting, network, exchange processing, feed decoding, order handling and disk waits are outside that timer. The benchmark stores samples in memory. For a fair comparison record CPU model, compiler flags, load, affinity and input digest. Repeat runs and inspect outliers before making a performance claim.

## 4. Local weekly risk context

```sh
python3 -m unittest core_tests.test_context core_tests.test_energy
python3 -m rehoboam.context runs/risk.json
python3 -m json.tool runs/risk.json
```

The command performs one refresh. Run it from a separate process on your own research schedule. The public worker checks new releases four times a day. Refreshing this file more often cannot create newer exchange data. Read the snapshot from disk outside the quote-processing loop.

| Field | Meaning |
|---|---|
| version | Schema identifier risk-context-v1 |
| status | ready for both arms, partial for one, unavailable for none |
| event_id | Content digest of the status and eligible issues, stable across identical checks |
| checked | Public collector check in UTC epoch seconds |
| observed | Local retrieval time in UTC epoch seconds |
| first_seen | Start of the current uninterrupted state when available |
| expires | Earlier of twelve hours after the collector check or the target week’s start |
| arms | Eligible model probabilities, dates, issue times and input fingerprints |

**Consumer rule.** Check expiry on every read, even if the producer has stopped. Fail closed for a missing file, unknown schema, clock mismatch or invalid state. Treat partial coverage explicitly. A context change can trigger a research notification. There is no order-generation logic.

```python
import json
import time
from pathlib import Path

def read_context(path):
    try:
        state = json.loads(Path(path).read_text())
        now = time.time()
        if (state["version"] == "risk-context-v1" and state["status"] == "ready"
                and state["checked"] <= state["observed"] <= now < state["expires"]
                and set(state["arms"]) == {"storage", "flows"}):
            return state["arms"]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {}
```

The producer replaces one local file. If you need a time series, append each distinct observed state to a separate dated archive. The last file alone cannot reconstruct the first time a past state was visible.

## 5. Interface and wireframes

![Wireframes for the implemented oil dashboard and the proposed market replay UI](figures/wireframes.svg)

To use the live screen, select **Oil research** in the Atlas. Read the target week and issue timestamps. Switch between storage and oil flows. Choose 2025, export the replay and compare each target against the realized weekly price. Filter the source register to see the relevant series and their observation dates. The original issue link opens the exact threshold record.

The proposed replay screen would accept a local session, expose integrity failures before evaluation and show two horizons over matched decisions. The current CLI already generates the aggregate values for the chart. A future frontend should load aggregate results by default, leaving raw market data local.

## 6. Projects to build next

| Project | Engineering work | Completion test |
|---|---|---|
| Market-data integrity | Record native sequence IDs, reset boundaries and trade halts for a single documented feed | Inject dropped, duplicate and reordered messages. Verify the book stays invalid until a trusted snapshot restores it. |
| Multi-session evaluation | Run many days, freeze parameters on training dates, reserve later sessions and report confidence intervals by day | No overlap between training and held-out sessions. Publish the worst session and exclusion counts. |
| Processing benchmarks | Compare CSV with a fixed-width binary decoder against the same reference features | Match outputs event by event, then compare median and tail costs across repeated runs. |
| Latency-aware simulator | Add measured receive timestamps and test a simulator’s queue assumptions offline | Reconcile a small hand-worked session including partial fills, fees and cancellations. |
| Forecast research | Archive public releases at first receipt and compare the same future windows across models | Report counts, calibration, losses and missing releases on an untouched prospective set. |

## 7. Resources and checks

| Resource | What to use it for |
|---|---|
| [LOBSTER file specification](https://php.lobsterdata.com/info/DataStructure.php) | Verify message types, price scale, snapshot ordering and halt records |
| [LOBSTER sample archive](https://php.lobsterdata.com/info/DataSamples.php) | Repeat the AAPL analysis or test another instrument |
| [HftBacktest](https://github.com/nkaz001/hftbacktest) | Study feed latency, queue models and fill assumptions before extending replay |
| [Nasdaq TotalView ITCH](https://www.nasdaqtrader.com/content/technicalsupport/specifications/dataproducts/NQTVITCHSpecification.pdf) | Study native messages before implementing a venue adapter |
| [Rehoboam source adapters](https://github.com/Kulraj69/vivarium/blob/main/rehoboam/energy_sources.py) | Inspect public URLs, measurement units and validation |
| [Petroleum experiment](https://github.com/Kulraj69/vivarium/blob/main/docs/ENERGY.md) | Trace feature alignment, model weights and outcome scoring |

**Troubleshooting.** If the ZIP importer rejects a session, check that it contains one matching message and order-book pair. A halt requires explicit session segmentation. Never remove a bad line and silently renumber the remaining data. If an input source is unavailable, inspect the public register and the workflow logs. If the web replay differs from a saved chart, compare the last observation date and Git commit. Historical revisions and rolling windows are expected.

Rebuild the four figures with `python3 scripts/research_charts.py`. The script reads the frozen public launch ledger and aggregate quote results. It makes no network requests.


## Next-phase exchange research

See [Market replay architecture and execution study](MARKET_REPLAY.md) and the [measured results branch](https://github.com/Kulraj69/vivarium/tree/market-research/hft/results). The research layer adds real L2 adapters, depth-10 historical snapshots and separate feed/order delay with spread and hypothetical costs. The first-stage C++ benchmark remains a separate measurement.
