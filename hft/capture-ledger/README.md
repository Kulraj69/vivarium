# Rehoboam · exchange capture evidence

[Latest run](https://github.com/Kulraj69/vivarium/actions/runs/52253747840) · [Latest manifest](latest.json) · [Append-only run entries](entries/) · [Methods](https://github.com/Kulraj69/vivarium/blob/main/docs/EXECUTION_LAB.md)

Two bounded public-data rotations per venue on each run. Raw wire journals stay on the recorder; GitHub retains aggregate checks, counts, timestamps and hashes. Scheduled Actions samples are not a continuous feed archive.

| Venue | Attempts | Sealed & replay-verified | Book updates | Locally captured bytes |
|---|---:|---:|---:|---:|
| kraken | 8 | 8 | 8,786 | 2,646,597 |
| coinbase | 8 | 8 | 3,711 | 47,463,226 |

## Latest rotations

| Venue | Status | Updates | Seconds | SHA-256 prefix |
|---|---|---:|---:|---|
| kraken | sealed | 1209 | 27.0 | 6d177a542dda |
| kraken | sealed | 1392 | 25.1 | 119af2f830ad |
| coinbase | sealed | 478 | 25.0 | ad48be8bca2b |
| coinbase | sealed | 483 | 25.0 | 31b9c1d1889d |

A sealed segment passes the live book integrity rules and an independent offline replay from the disk journal. Failed or interrupted sessions never become sealed. Capture duration is bounded, raw files on the ephemeral CI runner are discarded, and hashes document the capture without making it publicly replayable.
