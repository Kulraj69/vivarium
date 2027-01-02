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
    from rehoboam.calibration import summary
    payload = {"case": json.loads(case.read_text(encoding="utf-8")),
               "stress": json.loads(case.with_name("stress.json").read_text(encoding="utf-8")),
               "oil": json.loads(case.with_name("energy-ledger.json").read_text(encoding="utf-8")),
               "coasts": json.loads((ROOT / "coasts.json").read_text(encoding="ascii")),
               "snapshot": json.loads(case.with_name("first-live.json").read_text(encoding="utf-8")),
               "pulse": json.loads(case.with_name("pulse.json").read_text(encoding="utf-8")),
               "guide": docs.read_text(encoding="utf-8"),
               "calibration": summary(), "offline": offline}
    raw = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    template = (ROOT / "watch.html").read_text(encoding="utf-8")
    for module in ("monitor", "oil", "pulse", "freight"):
        for ext in ("css", "html", "js"):
            part = (ROOT / f"{module}.{ext}").read_text(encoding="utf-8")
            template = template.replace(f"__{module.upper()}_{ext.upper()}__", part)
    for face in ("book", "book-Italic", "OFL"):
        filename = face + (".txt" if face == "OFL" else ".b64")
        template = template.replace(f"__{face}__", (ROOT / "fonts" / filename).read_text().strip())
    from .interface import apply_interface
    return apply_interface(template, "atlas").replace("__WATCH__", raw)
