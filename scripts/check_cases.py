"""Reproduce watch.json and its counterexamples from the same base configuration."""
from dataclasses import replace
import json
from pathlib import Path
from vivarium_core.rehoboam import RehoboamConfig
from vivarium_core.watch import watch

EXAMPLES = Path(__file__).resolve().parent.parent / "rehoboam_examples"
CASES = {"brief": {"shock_end":18}, "quiet": {"shock":"none"}, "trade": {"shock":"trade"}}


def summarize(reference, results):
    return {k: {"changes": CASES[k], "status": v["status"], "through": v["through"],
                "same_observations": v["history"] == reference["history"],
                "same_trials": v["scans"] == reference["scans"],
                "audit": v["audit"]} for k,v in results.items()}


if __name__ == "__main__":
    base = RehoboamConfig(**json.loads((EXAMPLES/"scenario.json").read_text()))
    control = watch(base)
    if control != json.loads((EXAMPLES/"watch.json").read_text()):
        raise SystemExit("Reference changed")
    others = {k: watch(replace(base, **changes)) for k,changes in CASES.items()}
    report = summarize(control, others)
    if report != json.loads((EXAMPLES/"controls.json").read_text()):
        raise SystemExit("A control changed")
    print(json.dumps(report, indent=2))
