"""Read authorized bar-open minute files. Intraday times are New York wall clock."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from engine import context

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT.parent / "nq-public-research"
EPOCH = date(1970, 1, 1)
WINDOWS = {
    "discovery": ("development/nq_1m.csv", "2024-09-23", "2025-09-30"),
    "development": ("development/nq_1m.csv", "2025-10-01", "2025-12-05"),
    "transfer": ("replay26/seconds/nq_1m.csv", "2026-01-12", "2026-08-07"),
    "micro": ("development/mnq_1m.csv", "2024-09-23", "2025-09-30"),
    "later": ("replay26/ticks/nq_1m.csv", "2026-09-14", "2026-12-18"),
    "summer": ("replay26/summer/nq_1m.csv", "2026-07-06", "2026-08-21"),
}


def day_number(s):
    return (date.fromisoformat(s) - EPOCH).days


# Explicit date exclusions known before the session. They change entry eligibility
# without deleting bars or calendar weeks. No data-dependent closing-bar search.
CLOSED_DATES = tuple(
    day_number(s)
    for s in (
        "2024-12-25",
        "2025-01-01",
        "2025-01-09",
        "2025-04-18",
        "2025-12-25",
        "2026-01-01",
        "2026-04-03",
        "2026-12-25",
    )
)


def read(path, last):
    df = pd.read_csv(path, usecols=["time", "open", "high", "low", "close", "volume"])
    if len(df) == 0 or not np.isfinite(df.to_numpy()).all():
        raise ValueError("empty or nonfinite")
    raw = df.time.to_numpy()
    if np.any(raw % 60) or np.any(np.diff(raw) <= 0):
        raise ValueError("need ordered, unique minute starts")
    # Truncate before any indicator is initialized.
    end = int((pd.Timestamp(last, tz="America/New_York") + pd.DateOffset(days=1)).timestamp())
    df = df.iloc[: np.searchsorted(raw, end)].copy()
    tick_px = 4 * df[["open", "high", "low", "close"]].to_numpy(np.float64)
    if not np.allclose(tick_px, tick_px.round(), rtol=0, atol=1e-5):
        raise ValueError("non-0.25 price")
    q = np.ascontiguousarray(tick_px.round(), np.int32)
    o, h, l, c = q.T
    if np.any(l > np.minimum(o, c)) or np.any(h < np.maximum(o, c)) or np.any(df.volume < 0):
        raise ValueError("invalid OHLCV")
    local = pd.DatetimeIndex(pd.to_datetime(df.time, unit="s", utc=True)).tz_convert(
        "America/New_York"
    )
    dates = local.tz_localize(None).to_numpy(dtype="datetime64[D]").astype(np.int32)
    minute = (local.hour * 60 + local.minute).to_numpy(np.int32)
    return (
        np.array(df.time, dtype=np.int64) // 60,
        q,
        np.array(df.volume, dtype=np.float64),
        dates,
        minute,
    )


@dataclass
class Sample:
    name: str
    path: Path
    first: int
    last: int
    t: np.ndarray
    q: np.ndarray
    volume: np.ndarray
    day: np.ndarray
    minute: np.ndarray

    def __post_init__(self):
        # Periods are based on bar opens. Last eligible signals lead the forced exits.
        d, m = self.day, self.minute
        valid = (d >= self.first) & (d <= self.last) & ((d + 3) % 7 < 5) & ~np.isin(d, CLOSED_DATES)
        overnight = (m >= 120) & (m < 470)
        morning = (m >= 510) & (m < 750)
        afternoon = (m >= 810) & (m < 930)
        self.idx = np.flatnonzero(
            valid & (overnight | morning | afternoon) & (np.arange(len(m)) + 1 < len(m))
        ).astype(np.int32)
        s = self.idx
        self.slot = np.select([overnight[s], morning[s]], [1, 2], default=3).astype(np.int8)
        self.cut = self.t[s] + np.select([overnight[s], morning[s]], [500, 770], default=950) - m[s]
        self.days = d[s]
        self.mins = m[s]
        self.first_mon = self.first + (-(self.first + 3)) % 7
        self.nweek = (self.last - self.first_mon + 3) // 7
        # Ignore leading and trailing partial weeks in minima, retain them in total return.
        wk = (self.days - self.first_mon) // 7
        self.wk = np.where((wk >= 0) & (wk < self.nweek), wk, -1).astype(np.int32)
        self.tf = {}
        # Align every context to the 18:00 New York futures open. In winter
        # a two-hour UTC floor otherwise shifts the real session by one hour.
        self.exchange_clock = d.astype(np.int64) * 1440 + m + 360
        self.core = np.ascontiguousarray(
            np.column_stack([self.higher(i, 10, 3.0, True)[0] for i in (10, 20)]), np.int8
        )

    def higher(self, tf, length, factor, ha):
        key = (tf, length, factor, ha)
        if key not in self.tf:
            self.tf[key] = context(self.exchange_clock, self.q, tf, length, factor, ha)
        return self.tf[key]

    def info(self):
        return dict(
            name=self.name,
            filename=self.path.parent.name + "/" + self.path.name,
            sha256=hashlib.sha256(self.path.read_bytes()).hexdigest(),
            first=str(EPOCH + pd.Timedelta(days=self.first)),
            last=str(EPOCH + pd.Timedelta(days=self.last)),
            bars_with_warmup=len(self.t),
            candidate_minutes=len(self.idx),
            observed_session_dates=int(np.unique(self.days).size),
            calendar_full_weeks=int(self.nweek),
            delayed_next_opens=int(np.sum(np.diff(self.t)[self.idx] > 1)),
        )


def sample(name, base=BASE):
    rel, first, last = WINDOWS[name]
    return Sample(
        name, Path(base) / rel, day_number(first), day_number(last), *read(Path(base) / rel, last)
    )
