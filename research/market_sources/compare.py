"""Optional comparison of existing development samples. Reads no reserved prices."""

import argparse
import os
from pathlib import Path

import pandas as pd
from bars import BARS, NY
from prepare import verify


def rth(path):
    d = pd.read_csv(path, index_col="time")
    d.index = pd.to_datetime(d.index, unit="s", utc=True).tz_convert(NY)
    return d.between_time("09:30", "16:00", inclusive="left")


def compare_feeds(a, b):
    shared = a.index.intersection(b.index)
    delta = a.loc[shared, BARS[:4]] - b.loc[shared, BARS[:4]]
    return {
        "rth_minutes": len(shared),
        "all_ohlc_exact": float(delta.eq(0).all(axis=1).mean()),
        "median_abs_close_delta": float(delta.close.abs().median()),
    }


def offset(n, m, k):
    delta = (n.close - m.close.shift(freq=pd.Timedelta(minutes=k))).dropna()
    median = delta.groupby(delta.index.date).transform("median")
    return {
        "shared": len(delta),
        "dates": len(delta.index.normalize().unique()),
        "median_abs_residual": float((delta - median).abs().median()),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data-dir", type=Path, required=True)
    cli.add_argument("--check-kaggle", action="store_true")
    args = cli.parse_args()
    os.chdir(args.data_dir)
    if args.check_kaggle:
        n, m = (rth(f"development/{root}_1m.csv") for root in ("nq", "mnq"))
        for k in [-1, 0, 1]:
            print("MNQ shifted by", k, "minutes", offset(n, m, k))
    for left, right in [
        ("summer", "seconds"),
        ("seconds", "minutes"),
        ("seconds", "topstep"),
        ("ticks", "minutes"),
    ]:
        paths = [Path("replay26", name, "nq_1m.csv") for name in (left, right)]
        if all(p.exists() for p in paths):
            verify(left)
            verify(right)
            print(left, right, compare_feeds(*map(rth, paths)))
