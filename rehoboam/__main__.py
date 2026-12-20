"""Run the local observatory, watch an episode or package a static case."""
import sys
from pathlib import Path


def main():
    command = sys.argv[1:]
    if command in ([], ["serve"]):
        import uvicorn
        uvicorn.run("rehoboam.app:app", host="127.0.0.1", port=8790)
    elif command and command[0] in {"watch", "compare"}:
        from vivarium_core.rehoboam_cli import main as cli
        cli()
    elif len(command) == 2 and command[0] == "demo":
        from vivarium_core.projection_ui import render_watch
        with Path(command[1]).open("x", encoding="utf-8") as f:
            f.write(render_watch(offline=True))
    else:
        print("python -m rehoboam [serve | watch CONFIG | compare CONFIG | demo FILE.html]")
        if command not in (["--help"], ["-h"]):
            raise SystemExit(2)


if __name__ == "__main__":
    main()
