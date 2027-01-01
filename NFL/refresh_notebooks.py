"""Re-run the five NFL drive notebooks so their numbers and charts are current. Made to run on a schedule.

Each notebook downloads any new games itself. They run one at a time to go easy on memory. A notebook is only
saved if every cell worked, so a failed run leaves last week's results in place. Nothing is sent to GitHub.

    python NFL/refresh_notebooks.py            run all five
    python NFL/refresh_notebooks.py sacks      run only notebooks with "sacks" in the name
"""
import json
import os
import sys
import time
import traceback
from pathlib import Path

import nbformat
from nbclient import NotebookClient

NFL = Path(__file__).resolve().parent
LOG = NFL / "data" / "refresh.log"
NOTEBOOKS = [
    "sacks and scoring.ipynb",
    "penalties on the offense.ipynb",
    "penalties on the defense.ipynb",
    "best and worst drive events.ipynb",
    "when sacks and penalties happen.ipynb",
]


def log(message):
    line = f"{time.strftime('%Y-%m-%d %H:%M')}  {message}"
    if sys.stdout:  # there is no console on a scheduled run
        print(line, flush=True)
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as file:
        file.write(line + "\n")


def refresh(path):
    """Run one notebook and save its new results. Only outputs change, never the text or code."""
    started = time.time()
    original = path.read_bytes()
    notebook = nbformat.reads(original.decode("utf-8"), as_version=4)
    client = NotebookClient(notebook, timeout=600, record_timing=False, resources={"metadata": {"path": str(NFL)}})
    client.create_kernel_manager()
    # Scheduled runs use pythonw.exe so no window appears, but notebooks can't start under it
    client.km.kernel_spec.argv[0] = str(Path(sys.executable).with_name("python.exe"))
    client.execute()

    saved = json.loads(original)
    for old, new in zip(saved["cells"], notebook.cells):
        if old["cell_type"] == "code":
            old["outputs"] = new["outputs"]
            old["execution_count"] = new["execution_count"]
    text = json.dumps(saved, indent=1, ensure_ascii=False) + "\n"

    if path.read_bytes() != original:
        raise RuntimeError("the notebook was edited while it was running, so the new results weren't saved")
    partial = path.with_suffix(".partial")
    partial.write_bytes(text.encode("utf-8"))
    os.replace(partial, path)
    offline = "Couldn't check for new data" in text.split('"outputs"', 1)[-1]
    note = " (couldn't check for new games, so it used the saved data)" if offline else ""
    log(f"Refreshed {path.name} in {time.time() - started:.0f} seconds{note}")


def main():
    wanted = " ".join(sys.argv[1:]).lower()
    failed = 0
    for name in NOTEBOOKS:
        if wanted in name.lower():
            try:
                refresh(NFL / name)
            except Exception as error:
                failed += 1
                reason = str(error).strip().splitlines() or [type(error).__name__]
                log(f"FAILED {name}: {reason[-1]}")
                if sys.stdout:
                    traceback.print_exc()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
