"""One-day ticksstart NQU6 MBO sample. For research and learning only.
Never republish the sample. Use action T only to avoid double counting resting fills.
"""

import json
import shutil
import zipfile
from pathlib import Path

import pandas as pd
from bars import COLUMNS, NY, digest, quality
from network import fetch_public

slug = "fqdavv36xw6738/cme-nq-futures-order-book-mbo-1-day"
fn = "nq-mbo-2026-08-24.parquet"
expected = "7be328128862cc511b33fcf4afd350c89964eff5a37012824d5405d855c73f8b"


def prepare_mbo():
    import duckdb

    if not Path(fn).exists():
        zpath = fetch_public(
            "https://www.kaggle.com/api/v1/datasets/download/" + slug,
            Path("ticksstart.zip"),
        )
        with zipfile.ZipFile(zpath) as z:
            if z.getinfo(fn).file_size != 387095856:
                raise ValueError("MBO sample changed")
            with z.open(fn) as r, open(fn, "wb") as f:
                shutil.copyfileobj(r, f, 2**20)
    if digest(fn) != expected:
        raise ValueError("Input changed")
    db = duckdb.connect(config={"threads": 2})
    trades = db.sql(f"""
    SELECT ts_event,ts_recv,sequence,price/1e9 AS price,size,side,symbol,file_row_number
    FROM read_parquet('{fn}',file_row_number=true)
    WHERE symbol='NQU6' AND action='T'
    ORDER BY ts_event, file_row_number
    """).df()
    if not (
        (trades.price > 0) & (trades.price * 4 % 1 == 0) & (trades["size"] > 0)
    ).all():
        raise ValueError("Nontrade prices")
    trades["time"] = (trades.ts_event // 60_000_000_000 * 60).astype("int64")
    d = (
        trades.groupby("time")
        .agg(
            open=("price", "first"),
            high=("price", "max"),
            low=("price", "min"),
            close=("price", "last"),
            volume=("size", "sum"),
            symbol=("symbol", "first"),
        )
        .reset_index()
    )
    d["t"] = pd.to_datetime(d.time, unit="s", utc=True)
    d["et"] = d.t.dt.tz_convert(NY).dt.tz_localize(None)
    d["session"] = (d.et + pd.Timedelta(hours=6)).dt.normalize()
    stats = quality(d)
    dest = Path("mbo_0824")
    dest.mkdir(exist_ok=True)
    output = dest / "nq_1m.csv"
    d[COLUMNS].to_csv(output, index=False, lineterminator="\n")
    tpath = dest / "nq_trades.csv"
    trades.drop(columns="time").to_csv(tpath, index=False, lineterminator="\n")
    stats.update(
        source="https://www.kaggle.com/datasets/" + slug,
        parquet_hash=expected,
        terms="ticksstart, free for research and learning, no re-upload or resale.",
        trades=len(trades),
        exchange_time="ts_event, UTC ns, original source ordinal for ties",
        seconds_active=int((trades.ts_event // 1_000_000_000).nunique()),
        trade_hash=digest(tpath),
        minute_hash=digest(output),
    )
    (dest / "manifest.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(stats)
