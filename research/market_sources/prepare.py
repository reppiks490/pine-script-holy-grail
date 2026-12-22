"""Build selected historical futures samples and verify their expected file hashes."""

import argparse
import json
import os
from pathlib import Path

from bars import digest, prepare_kaggle
from network import fetch_public
from replay import aggregate, monthly, topstep, whole

from paired_2022 import prepare_pair

HERE = Path(__file__).resolve().parent
EXPECTED = json.loads((HERE / "outputs.json").read_text(encoding="utf8"))


def run(which):
    if which == "kaggle":
        for slug, name in [
            ("tgtanalytics/nq-futures-1min-bar-2022-2025", "tgtanalytics.zip"),
            ("brandenmorris/mnq-1m-q4-2022-q4-2025-ts-ohlcv-sym", "brandenmorris.zip"),
        ]:
            fetch_public(
                "https://www.kaggle.com/api/v1/datasets/download/" + slug, Path(name)
            )
        prepare_kaggle()
    elif which == "paired22":
        prepare_pair()
    elif which == "mbo":
        from mbo import prepare_mbo

        prepare_mbo()
    elif which == "summer":
        aggregate("NQ", "summer")
    elif which == "ticks":
        for root in ("NQ", "ES"):
            aggregate(root, "ticks")
    elif which == "topstep":
        for root in ("NQ", "ES", "MNQ"):
            topstep(root)
    elif which in ("seconds", "minutes"):
        for root in ("NQ", "ES"):
            (monthly if which == "seconds" else whole)(root)
    else:
        raise ValueError(which)


def verify(which):
    for path, expected in EXPECTED[which].items():
        if digest(path) != expected["sha256"]:
            raise ValueError("Output hash mismatch for " + path)
        print("Verified", path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("datasets", nargs="+", choices=sorted(EXPECTED))
    cli.add_argument(
        "--data-dir",
        type=Path,
        required=True,
        help="A private directory outside this repository",
    )
    cli.add_argument(
        "--verify-only",
        action="store_true",
        help="Read only the requested output files. No downloads or rebuild.",
    )
    args = cli.parse_args()
    dest = args.data_dir.resolve()
    if dest.is_relative_to(HERE.parents[1]) and (HERE.parents[1] / ".git").exists():
        cli.error("Use a data directory outside the repository.")
    if dest.is_relative_to(HERE):
        cli.error("Keep data outside the scripts folder.")
    if not args.verify_only:
        dest.mkdir(exist_ok=True, parents=True)
    os.chdir(dest)
    for name in args.datasets:
        if not args.verify_only:
            run(name)
        verify(name)


if __name__ == "__main__":
    main()
