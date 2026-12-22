"""Reproduce minute files from public Kaggle archives already downloaded to this directory.

Use prepare.py from a private data directory. No trading rules or model.
NQ  https://www.kaggle.com/datasets/tgtanalytics/nq-futures-1min-bar-2022-2025
MNQ https://www.kaggle.com/datasets/brandenmorris/mnq-1m-q4-2022-q4-2025-ts-ohlcv-sym
The listed licenses are CC0 and CC BY 4.0 (Branden Morris), respectively.
These are uploader labels. Verify underlying data rights before use or redistribution.
"""

import hashlib
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

NY = "America/New_York"
SPLIT = pd.Timestamp("2024-09-16")
BARS = ["open", "high", "low", "close", "volume"]
COLUMNS = ["time", *BARS, "symbol"]
SOURCES = {
    "nq": (
        "tgtanalytics.zip",
        "Dataset_NQ_1min_2022_2025.csv",
        "8d3f157a422636e5b8dda51cc3a3d9209c50cb53f9b279d3e14b627ce59370dc",
    ),
    "mnq": (
        "brandenmorris.zip",
        "mnq-1m/mnq-ohlcv-1m.csv",
        "633eb4338a3aa60aedb542b12085acca29ff237c7cadff65442a638466f37667",
    ),
}


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def load(root):
    path, member, expected = SOURCES[root]
    if digest(path) != expected:
        raise ValueError(f"Archive hash mismatch for {path}")
    with zipfile.ZipFile(path) as z:
        with z.open(member) as f:
            hashes = {
                "archive": path,
                "archive_sha256": expected,
                "member": member,
                "member_sha256": hashlib.file_digest(f, "sha256").hexdigest(),
            }
        with z.open(member) as f:
            raw = pd.read_csv(f)
    hashes["raw_rows"] = len(raw)
    if root == "nq":
        # 18:01 through 17:00 Eastern and validated on overlapping MNQ and NQ data.
        et = pd.to_datetime(
            raw["timestamp ET"], format="%m/%d/%Y %H:%M"
        ).dt.tz_localize(NY)
        raw["t"] = et.dt.tz_convert("UTC") - pd.Timedelta(minutes=1)
        raw["symbol"] = "NQ_continuous_adjusted"
    else:
        if set(raw.rtype) != {33} or set(raw.publisher_id) != {1}:
            raise ValueError("Unexpected record or publisher type")
        raw["t"] = pd.to_datetime(raw.timestamp, format="ISO8601", utc=True)
        raw = raw[raw.symbol.str.fullmatch(r"MNQ[HMUZ]\d")].copy()
        hashes["outrights"] = len(raw)
    d = raw[["t", *BARS, "symbol"]].copy()
    if d.duplicated(["symbol", "t"]).any() or not d.t.is_monotonic_increasing:
        raise ValueError("Duplicate contract minutes or unsorted source")
    d["time"] = d.t.astype("int64") // 10**9
    if (d.t.dt.floor("min") != d.t).any():
        raise ValueError("Non-minute timestamps")
    d["et"] = d.t.dt.tz_convert(NY).dt.tz_localize(None)
    # Assign the 18:00 local open and following RTH date to the same session.
    d["session"] = (d.et + pd.Timedelta(hours=6)).dt.normalize()
    if root == "mnq":
        d, roll = prior_session(d)
        hashes["rolls"] = roll
    return d, hashes


def prior_session(d):
    # Session t selection is wholly determined by observed volume at t-1.
    # No same-session fallback if a selected contract does not trade.
    vols = (
        d.groupby(["session", "symbol"]).volume.sum().unstack(fill_value=0).sort_index()
    )
    picks = vols.idxmax(axis=1).shift(1)
    last = d.groupby("session").t.max().shift(1)
    first = d.groupby("session").t.min()
    if not ((last.iloc[1:] + pd.Timedelta(minutes=1)) <= first.iloc[1:]).all():
        raise ValueError("Previous session incomplete at roll choice")
    sel = d[d.symbol.eq(d.session.map(picks))].copy()
    if set(sel.session) != set(vols.index[1:]):
        raise ValueError("Selected contract missing an entire session")
    changed = picks[picks.notna() & picks.ne(picks.shift())]
    return sel, [
        {
            "session": str(s.date()),
            "contract": c,
            "selection_data_through_utc": str(last[s] + pd.Timedelta(minutes=1)),
            "session_first_utc": str(first[s]),
        }
        for s, c in changed.items()
    ]


def quality(d):
    if d.time.duplicated().any() or not d.time.is_monotonic_increasing:
        raise ValueError("Duplicate or unsorted minutes")
    px = d[BARS[:4]]
    minute = d.et.dt.hour * 60 + d.et.dt.minute
    rth = d[minute.between(570, 959) & (d.et.dt.dayofweek < 5)]
    n = rth.groupby("session").size()
    holes = d.groupby("session").time.diff().div(60).sub(1)
    rholes = rth.groupby("session").time.diff().div(60).sub(1)
    out = {
        "rows": len(d),
        "first_utc": str(d.t.iloc[0]),
        "last_utc": str(d.t.iloc[-1]),
        "first_session": str(d.session.iloc[0].date()),
        "last_session": str(d.session.iloc[-1].date()),
        "sessions": int(d.session.nunique()),
        "rth_dates": len(n),
        "rth_minutes": len(rth),
        "complete_390min_rth_dates": int((n == 390).sum()),
        "off_tick_rows": int(((px * 4) % 1 != 0).any(axis=1).sum()),
        "ohlc_order_errors": int(
            (d.high.ne(px.max(axis=1)) | d.low.ne(px.min(axis=1))).sum()
        ),
        "invalid_prices": int((~np.isfinite(px) | (px <= 0)).any(axis=1).sum()),
        "invalid_volumes": int(
            ((~np.isfinite(d.volume)) | (d.volume <= 0) | (d.volume % 1 != 0)).sum()
        ),
        "session_internal_missing_minutes": int(holes.sum()),
        "rth_internal_missing_minutes": int(rholes.sum()),
        "maintenance_minutes": int(minute.between(1020, 1079).sum()),
        "weekend_sessions": int(
            d.loc[d.session.dt.dayofweek >= 5, "session"].nunique()
        ),
    }
    if any(
        out[k]
        for k in [
            "off_tick_rows",
            "ohlc_order_errors",
            "invalid_prices",
            "invalid_volumes",
            "maintenance_minutes",
            "weekend_sessions",
        ]
    ):
        raise ValueError(out)
    return out


def prepare_kaggle():
    output = {}
    for root in SOURCES:
        d, src = load(root)
        print(root, "loaded", flush=True)
        output[root] = {"source": src}
        for label, use in [
            ("development", d.session >= SPLIT),
            ("sealed", d.session < SPLIT),
        ]:
            s = d[use]
            stats = quality(s)
            Path(label).mkdir(exist_ok=True)
            p = Path(label, f"{root}_1m.csv")
            s[COLUMNS].to_csv(p, index=False, lineterminator="\n")
            stats.update(path=str(p), sha256=digest(p))
            print(root, label, stats["rows"], "bars")
            output[root][label] = stats
    Path("manifest.json").write_text(json.dumps(output, indent=2) + "\n")
