"""Build the shared navigation and portable snapshots, or verify they are current."""
import sys
import argparse
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from vivarium_core.interface import apply_interface, DEMO, PAGES
from vivarium_core.projection_ui import render_watch

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true")
check = parser.parse_args().check
outdated = []

def sync(path, text):
    if text != path.read_text(encoding="utf-8"):
        if check:
            outdated.append(path.name)
        else:
            path.write_text(text, encoding="utf-8")

for name, page in PAGES.items():
    path = DEMO / (name + ".html")
    sync(path, apply_interface(path.read_text(encoding="utf-8"), page))
sync(DEMO / "Rehoboam.html", render_watch(True))
if check:
    # Portable handbook contains the generated research charts. No pandoc needed for CI.
    book = (DEMO / "handbook.html").read_text(encoding="utf-8")
    for part in ("__DESK_HEAD__", "__DESK_HEADER__"):
        if apply_interface(part, "handbook") not in book:
            outdated.append("handbook.html")
            break
else:
    subprocess.run([sys.executable, str(root / "scripts/handbook.py")], check=True)
if outdated:
    raise SystemExit("Run python scripts/sync_interface.py to rebuild " + ", ".join(outdated))
