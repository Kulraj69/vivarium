# Contributing to Rehoboam

Thanks for looking. There are three ways in, from quickest to deepest. Each one has a test that tells you when you're done.

| If you have | Do this | Time |
| --- | --- | --- |
| A data feed you trust | [Add a live source](docs/ADD_A_SOURCE.md). Most are one line in `rehoboam/catalog.py` | 15 minutes |
| An idea for the data | Build something with the [open data API](docs/API.md) (a notebook, bot, dashboard or badge) and [share it](https://github.com/Kulraj69/vivarium/issues/new?template=built-with.yml) | An evening |
| A forecasting instinct | [Give Rehoboam a case it gets wrong](#give-rehoboam-a-case-it-gets-wrong) | A few hours |

**Set up:** open [Codespaces](https://codespaces.new/Kulraj69/vivarium), which installs everything and runs the tests, or clone, install the test dependencies with `python -m pip install -r requirements-mesa.txt -r requirements-evaluation.txt` and run `python -m unittest discover -s core_tests`. Issues labelled [`good first issue`](https://github.com/Kulraj69/vivarium/issues?q=is%3Aopen+label%3A%22good+first+issue%22) are scoped to one file and say how to check the result.

**Pull requests:** keep them small and focused, with a test. Say how you checked the change (the [template](.github/pull_request_template.md) asks). For page changes, include a screenshot and run the matching `scripts/check_*_ui.cjs`. Every published number must trace back to a source. A failure shows as a failure, never as a filled-in value. Personal data (post text, names, accounts) is never stored.

## Give Rehoboam a case it gets wrong

The most useful contribution is a small, reproducible forecasting mistake. For a live forecast, include the source name, UTC target window, ledger commit and expected behavior. Test changes to the engine with local fixtures. Keep production history intact. For the scenario lab, use synthetic inputs only.

### First experiment

1. Run the [reference case](rehoboam_examples/scenario.json) using the CLI from the [README](README.md).
2. Copy the JSON and change just one field. Try changing shock_end from 45 to 18, keeping the start at 14.
3. Run both episodes with the same search draws, checks and forecast horizon. Compare the first alert, the chosen response and the no-aid replay. The early-recovery control should have the same warning but no shortage.
4. Find another case. Can you produce a late alert, a missed crisis, a reversal between the two rounds or an intervention that improves totals while harming one region?

[Report a counterexample](https://github.com/Kulraj69/vivarium/issues/new?template=counterexample.md) with the exact command and small input. Include the code revision and how you measured the error. Avoid sharing private datasets or credentials.

### Changes worth testing

- Vary the time to recovery independently from the severity of the shortage.
- Charge a delivery delay or route capacity and compare it with the instantaneous model.
- Add per-district outcomes and test whether an otherwise successful policy consistently harms one district.

For a pull request, include a regression test, the expected result and the trade-off. Keep the audit outside selection. Preserve equal information across policies, shared draw seeds, nonnegative balances and resource conservation. Avoid tuning thresholds on a case used to report performance.

Run `python -m unittest discover -s core_tests -v`. For forecasting changes, also run `python -m scripts.check_cases`. When the guide or demo changes, regenerate the standalone file as described in the [engineering notes](docs/ARCHITECTURE.md).
