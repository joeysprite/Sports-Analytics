"""Refresh the website's NHL data and push it to GitHub. Made to run on a schedule.

Does nothing unless NHL/data/all_teams.csv has been replaced since the last run. That file has to be downloaded by
hand, because MoneyPuck requires permission for automated downloads.

It runs the calculation cells of "pythagorean expectation.ipynb", up to the one that saves output/pythagorean.json.
It never changes the notebook, and only commits the files in PATHS.

    python NHL/update_site_data.py            update if there is new data
    python NHL/update_site_data.py --force    update even if there isn't
"""
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

NHL = Path(__file__).resolve().parent
REPO = NHL.parent
NOTEBOOK = NHL / "pythagorean expectation.ipynb"
DATA_FILE = NHL / "data" / "all_teams.csv"
STATE = NHL / "data" / "site_update.json"  # the download last pushed
LOG = NHL / "data" / "site_update.log"
GIT = shutil.which("git") or "C:/Program Files/Git/cmd/git.exe"  # scheduled runs may not have git on their path
PATHS = ["NHL/output/pythagorean.json", "NHL/admin/shootout_winners.csv"]


def log(message):
    line = f"{time.strftime('%Y-%m-%d %H:%M')}  {message}"
    if sys.stdout:  # there is no console on a scheduled run
        print(line)
    with LOG.open("a", encoding="utf-8") as file:
        file.write(line + "\n")


def git(*arguments):
    """Run git without ever stopping to ask for a password."""
    result = subprocess.run(
        [GIT, *arguments], cwd=REPO, capture_output=True, text=True, encoding="utf-8", timeout=180,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"},
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode:
        raise RuntimeError(f"git {arguments[0]} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def build():
    """Run the notebook's code cells through the one that saves the website file."""
    import matplotlib
    matplotlib.use("Agg")
    os.chdir(NHL)
    names = {"__name__": "site_update"}
    for cell in json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]:
        if cell["cell_type"] == "code":
            source = "".join(cell["source"])
            exec(compile(source, NOTEBOOK.name, "exec"), names)
            if "SITE_FILE.write_text" in source:
                return names["site_data"]["games_through"]
    raise RuntimeError("The notebook no longer has the cell that saves the website file")


def check_branch():
    """Stop if pushing would also publish someone's other unpushed work."""
    git("fetch", "--quiet", "origin", "main")
    if git("branch", "--show-current") != "main":
        raise RuntimeError("Not on the main branch, so nothing was pushed. Will try again next time.")
    if git("rev-list", "HEAD..origin/main"):
        git("merge", "--ff-only", "--quiet", "origin/main")
    unpushed = set(git("log", "--format=", "--name-only", "origin/main..HEAD").splitlines()) - {""}
    if unpushed - set(PATHS):
        raise RuntimeError("There are other commits waiting to be pushed. Push those first. Will try again next time.")


def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"{DATA_FILE} is missing. Download it from https://moneypuck.com/data.htm")
    details = DATA_FILE.stat()
    if time.time() - details.st_mtime < 120:
        return  # it may still be downloading
    current = {"size": details.st_size, "modified": details.st_mtime}
    if "--force" not in sys.argv and STATE.exists() and json.loads(STATE.read_text()) == current:
        return

    check_branch()
    through = build()
    git("add", "--", *PATHS)
    if git("status", "--porcelain", "--", *PATHS):
        git("commit", "--quiet", "-m", f"Update NHL website data through {through}", "--", *PATHS)
    if git("rev-list", "origin/main..HEAD"):
        git("push", "--quiet", "origin", "main")
        log(f"Pushed data through {through}")
    else:
        log(f"No change: the website already has data through {through}")
    STATE.write_text(json.dumps(current))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        log(f"FAILED: {error}")
        if sys.stdout:
            traceback.print_exc()
        sys.exit(1)
