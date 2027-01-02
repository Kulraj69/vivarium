# Rehoboam · exchange capture evidence

[Latest run](https://github.com/Kulraj69/vivarium/actions/runs/53267958770) · [Latest manifest](latest.json) · [Append-only run entries](entries/) · [Methods](https://github.com/Kulraj69/vivarium/blob/main/docs/EXECUTION_LAB.md)

Two bounded public-data rotations per venue on each run. Raw wire journals stay on the recorder; GitHub retains aggregate checks, counts, timestamps and hashes. Scheduled Actions samples are not a continuous feed archive.

| Venue | Attempts | Sealed & replay-verified | Book updates | Locally captured bytes |
|---|---:|---:|---:|---:|
| kraken | 28 | 28 | 38,813 | 11,683,245 |
| coinbase | 28 | 28 | 12,685 | 168,288,495 |

## Latest rotations

| Venue | Status | Updates | Seconds | SHA-256 prefix |
|---|---|---:|---:|---|
| kraken | sealed | 1353 | 25.1 | fb01276461ad |
| kraken | sealed | 707 | 25.1 | c694a1c90a30 |
| coinbase | sealed | 467 | 25.0 | fa2eae220ac9 |
| coinbase | sealed | 457 | 25.0 | 6bf10857ddc3 |

A sealed segment passes the live book integrity rules and an independent offline replay from the disk journal. Failed or interrupted sessions never become sealed. Capture duration is bounded, raw files on the ephemeral CI runner are discarded, and hashes document the capture without making it publicly replayable.
