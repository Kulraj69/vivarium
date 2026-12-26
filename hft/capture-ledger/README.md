# Rehoboam · exchange capture evidence

[Latest run](https://github.com/Kulraj69/vivarium/actions/runs/52013581094) · [Latest manifest](latest.json) · [Append-only run entries](entries/) · [Methods](https://github.com/Kulraj69/vivarium/blob/main/docs/EXECUTION_LAB.md)

Two bounded public-data rotations per venue on each run. Raw wire journals stay on the recorder; GitHub retains aggregate checks, counts, timestamps and hashes. Scheduled Actions samples are not a continuous feed archive.

| Venue | Attempts | Sealed & replay-verified | Book updates | Locally captured bytes |
|---|---:|---:|---:|---:|
| kraken | 2 | 2 | 1,510 | 455,023 |
| coinbase | 2 | 2 | 908 | 11,539,509 |

## Latest rotations

| Venue | Status | Updates | Seconds | SHA-256 prefix |
|---|---|---:|---:|---|
| kraken | sealed | 793 | 25.2 | 930a5de6b68d |
| kraken | sealed | 717 | 25.2 | 18c2db7bfd64 |
| coinbase | sealed | 453 | 25.1 | 469d605eb6f3 |
| coinbase | sealed | 455 | 25.1 | 900f741d2695 |

A sealed segment passes the live book integrity rules and an independent offline replay from the disk journal. Failed or interrupted sessions never become sealed. Capture duration is bounded, raw files on the ephemeral CI runner are discarded, and hashes document the capture without making it publicly replayable.
