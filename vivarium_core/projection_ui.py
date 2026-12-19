"""Render the local app and portable reports from the same audited data."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def render(result, standalone=False):
    raw = json.dumps(result, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    return (ROOT / "projection.html").read_text(encoding="utf-8").replace(
        "__STANDALONE__", "true" if standalone else "false"
    ).replace("__PROJECTION__", raw)


def home_page():
    reference = ROOT.parent / "rehoboam_examples" / "comparison.json"
    return render(json.loads(reference.read_text(encoding="utf-8")))
