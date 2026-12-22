"""Public replay files at fixed Git revisions. Separate feeds, no fabricated bars."""

import concurrent.futures as cf
import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd
from bars import BARS, COLUMNS, NY, digest, quality
from network import fetch_public

try:
    import orjson as parser
except ImportError:
    parser = json
REPO = "chi2tseng/nq-replay-trainer"
COMMIT = "0bf6eb840f18aa467102b517a0945000b9b0ff1f"
BASE = "https://raw.githubusercontent.com/" + REPO + "/" + COMMIT + "/"
ROOT = Path("recent_raw")


def fetch(path):
    return fetch_public(BASE + path, ROOT / path)


def listing(root, kind):
    if kind == "ticks":
        paths = f"data/tick/index_{root}_nt.json.gz"
        dates = json.loads(gzip.decompress(fetch(paths).read_bytes()))
        return [
            f"data/tick/{root}_{day}.nt.json.gz"
            for day in dates
            if "2026-09-07" <= day <= "2026-12-21"
        ]
    if kind == "summer" and root == "NQ":
        dates = json.loads(
            gzip.decompress(fetch("data/tick/index.json.gz").read_bytes())
        )
        return [
            f"data/tick/NQ_{day}.json.gz"
            for day in dates
            if "2026-07-01" <= day <= "2026-08-21"
        ]
    if kind == "seconds":
        return [f"data/chunks/{root}/2026-{m:02}.json.gz" for m in range(1, 9)]
    raise ValueError(kind)


def attach_date(d):
    d["t"] = pd.to_datetime(d.time, unit="s", utc=True)
    d["et"] = d.t.dt.tz_convert(NY).dt.tz_localize(None)
    d["session"] = (d.et + pd.Timedelta(hours=6)).dt.normalize()
    return d


def validate(d, root, kind, hashes):
    d = attach_date(d)
    p = Path("replay26") / kind
    p.mkdir(parents=True, exist_ok=True)
    out = p / (root.lower() + "_1m.csv")
    stats = quality(d)
    d[COLUMNS].to_csv(out, index=False, lineterminator="\n")
    stats.update(
        path=str(out),
        sha256=digest(out),
        source_files=hashes,
        missing_weekdays=[
            str(x.date())
            for x in pd.bdate_range(d.session.min(), d.session.max()).difference(
                pd.DatetimeIndex(d.session.unique())
            )
        ],
        contract_changes={
            str(s.date()): v
            for s, v in d.groupby("session")
            .symbol.first()
            .loc[lambda x: x.ne(x.shift())]
            .items()
        },
    )
    print(kind, root, stats["rows"], "bars")
    out.with_suffix(".json").write_text(json.dumps(stats, indent=2) + "\n")
    return d


def monthly(root):
    paths = listing(root, "seconds")
    src = []
    bars = []
    for path in paths:
        p = fetch(path)
        d = pd.read_json(p)
        if (
            (d.volume <= 0).any()
            or (d.time % 15 != 0).any()
            or d.time.duplicated().any()
            or not d.time.is_monotonic_increasing
        ):
            raise ValueError(path)
        d["time"] = d.time // 60 * 60
        v = d.groupby("time").agg(
            open=("open", "first"),
            high=("high", "max"),
            low=("low", "min"),
            close=("close", "last"),
            volume=("volume", "sum"),
        )
        src.append(
            {
                "member": path,
                "sha256": digest(p),
                "rows": len(d),
                "minutes_lt4_subbars": int((d.groupby("time").size() < 4).sum()),
            }
        )
        bars.append(v.reset_index())
    out = pd.concat(bars, ignore_index=True)
    out["symbol"] = root + "_15s_continuous"
    return validate(out, root, "seconds", src)


def whole(root):
    name = f"data/{root}_db_1m.json"
    p = ROOT / (root + "_db_1m.json")
    fetch_public(BASE + name, p)
    d = pd.read_json(p)
    d = d[(d.time >= pd.Timestamp("2026-01-01", tz="UTC").timestamp())].copy()
    bad = (d.time % 60 != 0) | (d.volume <= 0) | d[BARS].isna().any(axis=1)
    src = [
        {
            "member": name,
            "sha256": digest(p),
            "rows_2026": len(d),
            "dropped_bad_minute_or_volume": int(bad.sum()),
        }
    ]
    d = d[~bad].copy()
    d["symbol"] = root + "_mixed_continuous"
    return validate(d, root, "minutes", src)


def topstep(root):
    commit = "60abd3fb6369c6ce0b6a4a65b0f2562fc96b1264"
    f = ROOT / (root + "_1min_20260120_20260415.csv")
    url = f"https://raw.githubusercontent.com/axb0306/cme-futures-ohlc/{commit}/{root}/{f.name}"
    fetch_public(url, f)
    d = pd.read_csv(f)
    d["time"] = pd.to_datetime(d.datetime, utc=True).astype("int64") // 10**9
    d["symbol"] = root + "_TopstepX"
    d = attach_date(d)
    ok = d.et.dt.hour != 17
    return validate(
        d[ok].copy(),
        root,
        "topstep",
        [
            {
                "url": url,
                "sha256": digest(f),
                "excluded_maintenance_minutes": d.loc[~ok, "datetime"].tolist(),
            }
        ],
    )


def compute(path):
    p = fetch(path)
    j = parser.loads(gzip.decompress(p.read_bytes()))
    dt = np.asarray(j["dt"], dtype=np.int64) + j["t0"]
    px = np.asarray(j["p"], dtype=np.float64)
    size = np.asarray(j["s"], dtype=np.int64)
    if (
        len(dt) != len(px)
        or len(px) != len(size)
        or j["tick"] != 0.25
        or (px * 4 % 1 != 0).any()
        or (px <= 0).any()
        or (size <= 0).any()
        or (np.diff(dt) < 0).any()
    ):
        raise ValueError(path)
    if not Path(path).name.startswith(j["sym"] + "_" + j["day"] + "."):
        raise ValueError("Wrong symbol or date in " + path)
    first = pd.to_datetime(int(dt[0]), unit="ms", utc=True)
    last = pd.to_datetime(int(dt[-1]), unit="ms", utc=True)
    for bound in [first, last]:
        session = bound.tz_convert(NY).tz_localize(None) + pd.Timedelta(hours=6)
        if str(session.date()) != j["day"]:
            raise ValueError("Out of session trade in " + path)
    minute = dt // 60000 * 60
    starts = np.r_[0, np.flatnonzero(np.diff(minute)) + 1]
    ends = np.r_[starts[1:] - 1, len(dt) - 1]
    bars = pd.DataFrame(
        {
            "time": minute[starts],
            "open": px[starts],
            "high": np.maximum.reduceat(px, starts),
            "low": np.minimum.reduceat(px, starts),
            "close": px[ends],
            "volume": np.add.reduceat(size, starts),
            "symbol": j["contract"],
        }
    )
    stats = {
        "member": path,
        "sha256": digest(p),
        "contract": j["contract"],
        "date": j["day"],
        "trades": len(px),
        "minutes": len(bars),
    }
    return bars, stats


def aggregate(root, kind):
    paths = listing(root, kind)
    with cf.ThreadPoolExecutor(4) as downloads:
        list(downloads.map(fetch, paths))
    with cf.ProcessPoolExecutor(2) as pool:
        items = list(pool.map(compute, paths))
    d = pd.concat([v for v, _ in items], ignore_index=True)
    stats = [s for _, s in items]
    print(root, len(d), sum(x["trades"] for x in stats), flush=True)
    return validate(d, root, kind, stats)
