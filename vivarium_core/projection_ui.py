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


def watch_page():
    return render_watch(False)


def render_watch(offline):
    docs = ROOT.parent / "docs" / "KNOWLEDGE.md"
    case = ROOT.parent / "rehoboam_examples" / "watch.json"
    controls = case.with_name("controls.json")
    contracts = [json.loads(case.with_name(f"challenge-{name}.json").read_text(encoding="utf-8"))
                 for name in ("trade", "dry")]
    payload = {"contracts": contracts, "controls": json.loads(controls.read_text(encoding="utf-8")), "case": json.loads(case.read_text(encoding="utf-8")),
               "guide": docs.read_text(encoding="utf-8"), "offline": offline}
    raw = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    js = (ROOT / "challenge.js").read_text(encoding="utf-8")
    return (ROOT / "watch.html").read_text(encoding="utf-8").replace(
        "__SESSION_LOGIC__", js).replace("__WATCH__", raw)
