"""Download a raw file the first time it is needed, then reuse the saved copy."""
from pathlib import Path

import requests

RAW = Path(__file__).parent / "data"


def cached(url, name=None, folder=RAW):
    path = folder / (name or url.split("/")[-1])
    if not path.exists():
        folder.mkdir(exist_ok=True)
        partial = path.with_name(path.name + ".partial")
        with requests.get(url, stream=True, timeout=60) as response:
            response.raise_for_status()
            with open(partial, "wb") as file:
                for chunk in response.iter_content(1 << 20):
                    file.write(chunk)
        partial.replace(path)
    return path
