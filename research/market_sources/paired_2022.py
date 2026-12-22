"""Private-use coverage check on 2022 ES & NQ. See repository for data terms.
A source-only reproducer. Do not distribute raw market files.
Depends on bars.py, Python 3.12, pandas 2.2.3.
"""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

import pandas as pd
from bars import BARS, COLUMNS, NY, digest, prior_session, quality
from network import fetch_public

COMMIT = "180fb127d0249827d415a3f5d298006a08ff7a31"
REPO = "yakki-minati/US.Index.Futures.Data"
OUT = Path("paired22")


def source(sym):
    path = f"{sym[:2]}/{sym}.csv"
    url = f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/{path}"
    raw = fetch_public(url, Path("recent_raw/paired22") / path).read_bytes()
    d = pd.read_csv(BytesIO(raw), sep="\t")
    d.columns = [n.strip("<>").lower() for n in d.columns]
    d.rename(columns={"vol": "volume"}, inplace=True)
    d["t"] = pd.to_datetime(d.date + " " + d.time, format="%Y.%m.%d %H:%M:%S", utc=True)
    d["symbol"] = sym
    if (
        d.t.duplicated().any()
        or (d.t.dt.floor("min") != d.t).any()
        or not d.t.is_monotonic_increasing
    ):
        raise ValueError(f"Invalid contract timestamps for {sym}")
    pos = d.volume > 0
    stats = {
        "path": path,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "raw_rows": len(d),
        "excluded_nonpositive_vol": int((~pos).sum()),
    }
    return d.loc[pos, ["symbol", "t", *BARS]], stats


def pair_one(root):
    with ThreadPoolExecutor(3) as w:
        files = list(
            w.map(
                source,
                [root + s for s in ["H2022", "M2022", "U2022", "Z2022", "H2023"]],
            )
        )
    d = pd.concat([d for d, _ in files], ignore_index=True).sort_values("t")
    d["time"] = d.t.astype("int64") // 10**9
    d["et"] = d.t.dt.tz_convert(NY).dt.tz_localize(None)
    d["session"] = (d.et + pd.Timedelta(hours=6)).dt.normalize()
    # Seed only with 2021-12-31, then determine all later selections at t-1.
    d = d[d.session.between("2021-12-31", "2022-12-31")]
    selected, roll = prior_session(d)
    if set(selected.session.dt.year) != {2022}:
        raise ValueError("wrong sessions")
    stats = quality(selected)
    p = OUT / (root.lower() + "_1m.csv")
    selected[COLUMNS].to_csv(p, index=False, lineterminator="\n")
    stats.update(
        path=str(p), sha256=digest(p), source_files=[s for _, s in files], rolls=roll
    )
    return selected, stats


def prepare_pair():
    OUT.mkdir(exist_ok=True)
    report = {
        "repository": f"https://github.com/{REPO}/tree/{COMMIT}",
        "timezone": "UTC bar-open inferred",
        "vendor": "Not documented. MetaTrader-style fields. VOL>0 required, TICKVOL not used.",
        "instrument": "ES and NQ outright quarterly identifiers, apparent CME. No exchange certification.",
        "selection": "Each root independently uses the highest summed positive VOL in the prior observed session. Session opens at 18:00 ET. No splice adjustment.",
        "caveat": "No explicit license found. No public redistribution. Dates from Nov 16 ET can overlap Kaggle MNQ holdout.",
    }
    es, report["es"] = pair_one("ES")
    nq, report["nq"] = pair_one("NQ")
    for name, last in [("all_2022", "2022-12-31"), ("pre_seal", "2022-11-15")]:
        a = es[es.session <= last].set_index("t")
        b = nq[nq.session <= last].set_index("t")
        common = a.index.intersection(b.index)
        rth = common.tz_convert(NY)
        rth = rth[rth.indexer_between_time("09:30", "16:00", include_end=False)]
        counts = pd.Series(rth.date).value_counts()
        report[name] = {
            "shared_minutes": len(common),
            "only_es": len(a) - len(common),
            "only_nq": len(b) - len(common),
            "rth_shared_minutes": len(rth),
            "rth_dates": len(counts),
            "rth_full_dates": int((counts == 390).sum()),
            "different_contract_month": int(
                (
                    a.loc[common, "symbol"].str[2:] != b.loc[common, "symbol"].str[2:]
                ).sum()
            ),
        }
        print(name, report[name], flush=True)
    (OUT / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
