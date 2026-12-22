"""Public GETs only. Verify raw file bytes before parsing."""

import json
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

from bars import digest

HASHES = json.loads(
    Path(__file__).with_name("sources.json").read_text(encoding="utf-8")
)


def fetch_public(url, dest):
    expected = HASHES[dest.as_posix()]
    if not dest.is_file():
        dest.parent.mkdir(exist_ok=True, parents=True)
        request = Request(url, headers={"User-Agent": "NQ-research/1.0"})
        tmp = None
        try:
            with (
                urlopen(request, timeout=120) as r,
                NamedTemporaryFile(dir=dest.parent, delete=False) as f,
            ):
                tmp = Path(f.name)
                shutil.copyfileobj(r, f, 2**20)
            if digest(tmp) != expected:
                raise ValueError(f"Download changed for {dest}")
            tmp.replace(dest)
        finally:
            if tmp:
                tmp.unlink(missing_ok=True)
    elif digest(dest) != expected:
        raise ValueError(f"Raw data changed for {dest}")
    return dest
