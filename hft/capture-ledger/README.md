# Rehoboam · exchange capture evidence

[Latest run](https://github.com/Kulraj69/vivarium/actions/runs/53034022859) · [Latest manifest](latest.json) · [Append-only run entries](entries/) · [Methods](https://github.com/Kulraj69/vivarium/blob/main/docs/EXECUTION_LAB.md)

Two bounded public-data rotations per venue on each run. Raw wire journals stay on the recorder; GitHub retains aggregate checks, counts, timestamps and hashes. Scheduled Actions samples are not a continuous feed archive.

| Venue | Attempts | Sealed & replay-verified | Book updates | Locally captured bytes |
|---|---:|---:|---:|---:|
| kraken | 22 | 22 | 27,884 | 8,397,033 |
| coinbase | 22 | 22 | 10,063 | 132,083,456 |

## Latest rotations

| Venue | Status | Updates | Seconds | SHA-256 prefix |
|---|---|---:|---:|---|
| kraken | sealed | 842 | 25.1 | 3942e7c93b69 |
| kraken | sealed | 596 | 25.1 | edfdb9aa6564 |
| coinbase | sealed | 450 | 25.1 | 868b05b3b833 |
| coinbase | sealed | 459 | 25.1 | fc739e6b6cc1 |

A sealed segment passes the live book integrity rules and an independent offline replay from the disk journal. Failed or interrupted sessions never become sealed. Capture duration is bounded, raw files on the ephemeral CI runner are discarded, and hashes document the capture without making it publicly replayable.
