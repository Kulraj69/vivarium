# Rehoboam · exchange capture evidence

[Latest run](https://github.com/Kulraj69/vivarium/actions/runs/52927374456) · [Latest manifest](latest.json) · [Append-only run entries](entries/) · [Methods](https://github.com/Kulraj69/vivarium/blob/main/docs/EXECUTION_LAB.md)

Two bounded public-data rotations per venue on each run. Raw wire journals stay on the recorder; GitHub retains aggregate checks, counts, timestamps and hashes. Scheduled Actions samples are not a continuous feed archive.

| Venue | Attempts | Sealed & replay-verified | Book updates | Locally captured bytes |
|---|---:|---:|---:|---:|
| kraken | 20 | 20 | 26,446 | 7,959,930 |
| coinbase | 20 | 20 | 9,154 | 120,371,303 |

## Latest rotations

| Venue | Status | Updates | Seconds | SHA-256 prefix |
|---|---|---:|---:|---|
| kraken | sealed | 1410 | 25.1 | ad6fcce048f1 |
| kraken | sealed | 877 | 25.1 | aca1e6e12d5c |
| coinbase | sealed | 436 | 25.1 | 42dd8ab32eb6 |
| coinbase | sealed | 435 | 25.1 | a2a73333c552 |

A sealed segment passes the live book integrity rules and an independent offline replay from the disk journal. Failed or interrupted sessions never become sealed. Capture duration is bounded, raw files on the ephemeral CI runner are discarded, and hashes document the capture without making it publicly replayable.
