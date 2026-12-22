# Give Rehoboam a case it gets wrong

The most useful contribution is a small, reproducible forecasting mistake. For a live forecast, include the source name, UTC target window, ledger commit and expected behavior. Test changes to the engine with local fixtures. Keep production history intact. For the scenario lab, use synthetic inputs only.

## First experiment

1. Run the [reference case](rehoboam_examples/scenario.json) using the CLI from the [README](README.md).
2. Copy the JSON and change just one field. Try changing shock_end from 45 to 18, keeping the start at 14.
3. Run both episodes with the same search draws, checks and forecast horizon. Compare the first alert, the chosen response and the no-aid replay. The early-recovery control should have the same warning but no shortage.
4. Find another case. Can you produce a late alert, a missed crisis, a reversal between the two rounds or an intervention that improves totals while harming one region?

[Report a counterexample](https://github.com/Kulraj69/vivarium/issues/new?template=counterexample.md) with the exact command and small input. Include the code revision and how you measured the error. Avoid sharing private datasets or credentials.

## Changes worth testing

- Vary the time to recovery independently from the severity of the shortage.
- Charge a delivery delay or route capacity and compare it with the instantaneous model.
- Add per-district outcomes and test whether an otherwise successful policy consistently harms one district.

For a pull request, include a regression test, the expected result and the trade-off. Keep the audit outside selection. Preserve equal information across policies, shared draw seeds, nonnegative balances and resource conservation. Avoid tuning thresholds on a case used to report performance.

Run `python -m unittest discover -s core_tests -v`. For forecasting changes, also run `python -m scripts.check_cases`. When the guide or demo changes, regenerate the standalone file as described in the [engineering notes](docs/ARCHITECTURE.md).
