"""Frozen expansion replay of a 1m Supertrend / confirmed 20m HA gate.

Data are official Binance Vision USDⓈ-M futures 1m kline archives. The only
scored instruments are BNBUSDT, XRPUSDT, ADAUSDT, DOGEUSDT, LINKUSDT,
LTCUSDT, BCHUSDT, AVAXUSDT, DOTUSDT, and TRXUSDT. Archive checksums are
verified before use. This is a crypto cross-asset screen, not an NQ holdout
or evidence of a guaranteed edge.

Frozen rules: standard 1m Supertrend(14, 3.5) direction flip; a matching,
previous-completed 20m Heikin Ashi Supertrend(14, 3.5) gate; next-open entry;
initial stop at the signal-bar 1m Supertrend line, capped at 8 signal-bar ATRs;
target at 4 signal-bar ATRs; 360-minute entry cooldown. Same-bar stop/target
ambiguity is resolved stop-first. Fees and slippage are fixed research
assumptions, not a statement of the trader's Binance fee tier.
"""
from __future__ import annotations

import argparse
import bisect
import concurrent.futures
import csv
import hashlib
import io
import json
import math
import re
import urllib.request
import zipfile
from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np


SYMBOLS = ("BNBUSDT", "XRPUSDT", "ADAUSDT", "DOGEUSDT", "LINKUSDT",
           "LTCUSDT", "BCHUSDT", "AVAXUSDT", "DOTUSDT", "TRXUSDT")
ROOT_URL = "https://data.binance.vision/data/futures/um"
BAR_MS = 60_000
HTF_MS = 20 * BAR_MS
ST_LENGTH = 14
ST_FACTOR = 3.5
GATE_MINUTES = 20
TARGET_ATR = 4.0
MAX_RISK_ATR = 8.0
COOLDOWN_MINUTES = 360
TAKER_FEE_BPS_SIDE = 5.0
MARKET_SLIPPAGE_BPS_SIDE = 2.0
SCORE_START = datetime(2024, 1, 1, tzinfo=timezone.utc)
TRAIN_END = datetime(2025, 10, 1, tzinfo=timezone.utc)
SCORE_END = datetime(2026, 12, 22, tzinfo=timezone.utc)  # exclusive; final scored day is Dec 21 UTC
WARMUP_START = datetime(2023, 12, 1, tzinfo=timezone.utc)


@dataclass(frozen=True, slots=True)
class Bar:
    ts_ms: int
    o: float
    h: float
    l: float
    c: float
    volume: float = 0.0


@dataclass(frozen=True, slots=True)
class Signal:
    ts_ms: int
    direction: int
    st_line: float
    atr: float
    gate_direction: int


@dataclass(frozen=True, slots=True)
class Trade:
    side: int
    entry_ts_ms: int
    exit_ts_ms: int
    entry_px: float
    exit_px: float
    gross_bps: float
    fee_bps: float
    net_bps: float
    exit_reason: str
    hold_minutes: float


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _periods() -> list[tuple[str, str, str]]:
    """Return (kind, period, YYYY-MM or YYYY-MM-DD) archive periods."""
    out: list[tuple[str, str, str]] = []
    month = date(2023, 12, 1)
    last_month = date(2026, 11, 1)
    while month <= last_month:
        out.append(("monthly", month.strftime("%Y-%m"), month.strftime("%Y-%m")))
        month = (month.replace(day=28) + timedelta(days=4)).replace(day=1)
    for day in range(1, 22):
        d = date(2026, 12, day)
        out.append(("daily", d.strftime("%Y-%m-%d"), d.strftime("%Y-%m-%d")))
    return out


def _archive_urls(symbol: str, kind: str, period: str, filename_period: str) -> tuple[str, str]:
    stem = f"{symbol}-1m-{filename_period}.zip"
    base = f"{ROOT_URL}/{kind}/klines/{symbol}/1m/{stem}"
    return base, base + ".CHECKSUM"


def _read_url(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "research-replay/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read()


def download_one(data_dir: Path, symbol: str, kind: str,
                 period: str, filename_period: str) -> dict[str, Any]:
    archive_url, checksum_url = _archive_urls(symbol, kind, period, filename_period)
    checksum_text = _read_url(checksum_url).decode("ascii", "replace").strip()
    match = re.search(r"\b([0-9a-fA-F]{64})\b", checksum_text)
    if not match:
        raise ValueError(f"official checksum did not contain SHA-256: {checksum_url}")
    official_hash = match.group(1).lower()
    destination = data_dir / "archives" / symbol / kind / f"{symbol}-1m-{filename_period}.zip"
    destination.parent.mkdir(parents=True, exist_ok=True)
    downloaded = False
    if destination.exists() and _sha256(destination) == official_hash:
        actual_hash = official_hash
    else:
        payload = _read_url(archive_url, timeout=120)
        actual_hash = hashlib.sha256(payload).hexdigest()
        if actual_hash != official_hash:
            raise ValueError(f"SHA-256 mismatch for {archive_url}: {actual_hash} != {official_hash}")
        temp = destination.with_suffix(destination.suffix + ".part")
        temp.write_bytes(payload)
        temp.replace(destination)
        downloaded = True
    return {
        "symbol": symbol,
        "archive_type": kind,
        "period": period,
        "archive_url": archive_url,
        "checksum_url": checksum_url,
        "official_sha256": official_hash,
        "actual_sha256": actual_hash,
        "bytes": destination.stat().st_size,
        "local_archive": str(destination),
        "downloaded_in_this_run": downloaded,
    }


def download_archives(data_dir: Path, *, workers: int = 6) -> list[dict[str, Any]]:
    jobs = [(symbol, kind, period, filename_period)
            for symbol in SYMBOLS
            for kind, period, filename_period in _periods()]
    manifest: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(download_one, data_dir, *job) for job in jobs]
        for future in concurrent.futures.as_completed(futures):
            manifest.append(future.result())
    manifest.sort(key=lambda x: (x["symbol"], x["archive_type"], x["period"]))
    return manifest


def _expected_period_paths(data_dir: Path, symbol: str) -> list[tuple[str, str, Path]]:
    out = []
    for kind, period, filename_period in _periods():
        path = data_dir / "archives" / symbol / kind / f"{symbol}-1m-{filename_period}.zip"
        out.append((kind, period, path))
    return out


def load_symbol_bars(data_dir: Path, symbol: str) -> tuple[list[Bar], dict[str, Any]]:
    bars: list[Bar] = []
    file_rows: list[dict[str, Any]] = []
    for kind, period, path in _expected_period_paths(data_dir, symbol):
        if not path.exists():
            raise FileNotFoundError(f"missing verified archive {path}; run with --download")
        try:
            with zipfile.ZipFile(path) as zf:
                names = [name for name in zf.namelist() if name.lower().endswith(".csv")]
                if len(names) != 1:
                    raise ValueError(f"expected one CSV in {path}, found {names}")
                with zf.open(names[0]) as raw:
                    text = io.TextIOWrapper(raw, encoding="utf-8", newline="")
                    reader = csv.DictReader(text)
                    required = {"open_time", "open", "high", "low", "close", "volume"}
                    if not required.issubset(reader.fieldnames or []):
                        raise ValueError(f"unexpected Binance kline header in {path}: {reader.fieldnames}")
                    n = 0
                    for row in reader:
                        bars.append(Bar(int(row["open_time"]), float(row["open"]),
                                        float(row["high"]), float(row["low"]),
                                        float(row["close"]), float(row["volume"])))
                        n += 1
            file_rows.append({"archive_type": kind, "period": period,
                              "rows": n, "bytes": path.stat().st_size,
                              "sha256": _sha256(path)})
        except zipfile.BadZipFile as exc:
            raise ValueError(f"invalid archive {path}") from exc
    bars.sort(key=lambda b: b.ts_ms)
    if not bars:
        raise ValueError(f"no Binance bars loaded for {symbol}")
    duplicate_count = sum(bars[i].ts_ms == bars[i - 1].ts_ms for i in range(1, len(bars)))
    backwards_count = sum(bars[i].ts_ms < bars[i - 1].ts_ms for i in range(1, len(bars)))
    bad_ohlc = sum(b.l > min(b.o, b.c) or b.h < max(b.o, b.c) or b.h < b.l for b in bars)
    off_minute = sum(b.ts_ms % BAR_MS != 0 for b in bars)
    if duplicate_count or backwards_count or bad_ohlc or off_minute:
        raise ValueError(f"invalid {symbol} bars: duplicates={duplicate_count}, backwards={backwards_count}, "
                         f"ohlc={bad_ohlc}, off_minute={off_minute}")
    gaps = [bars[i].ts_ms - bars[i - 1].ts_ms for i in range(1, len(bars))]
    start_ms = int(WARMUP_START.timestamp() * 1000)
    end_ms = int(SCORE_END.timestamp() * 1000)
    scored = [b for b in bars if int(SCORE_START.timestamp() * 1000) <= b.ts_ms < end_ms]
    first_scored = scored[0].ts_ms if scored else None
    last_scored = scored[-1].ts_ms if scored else None
    return bars, {
        "symbol": symbol,
        "warmup_start_utc": WARMUP_START.isoformat(),
        "score_start_utc": SCORE_START.isoformat(),
        "train_end_exclusive_utc": TRAIN_END.isoformat(),
        "score_end_exclusive_utc": SCORE_END.isoformat(),
        "first_bar_utc": datetime.fromtimestamp(bars[0].ts_ms / 1000, timezone.utc).isoformat(),
        "last_bar_utc": datetime.fromtimestamp(bars[-1].ts_ms / 1000, timezone.utc).isoformat(),
        "first_scored_bar_utc": datetime.fromtimestamp(first_scored / 1000, timezone.utc).isoformat() if first_scored else None,
        "last_scored_bar_utc": datetime.fromtimestamp(last_scored / 1000, timezone.utc).isoformat() if last_scored else None,
        "rows_including_warmup": len(bars),
        "rows_scored_period": len(scored),
        "missing_minute_intervals": sum(g != BAR_MS for g in gaps),
        "largest_gap_minutes": max(gaps, default=BAR_MS) / BAR_MS,
        "duplicate_timestamps": duplicate_count,
        "backwards_timestamps": backwards_count,
        "ohlc_violations": bad_ohlc,
        "off_minute_timestamps": off_minute,
        "source_archives": file_rows,
        "outside_requested_scored_period": (bars[0].ts_ms < start_ms or bars[-1].ts_ms >= end_ms),
    }


def aggregate_20m(bars: list[Bar]) -> list[Bar]:
    """Aggregate only complete, UTC-aligned buckets of 20 contiguous 1m bars."""
    out: list[Bar] = []
    i = 0
    n = len(bars)
    while i < n:
        bucket_start = (bars[i].ts_ms // HTF_MS) * HTF_MS
        j = i
        while j < n and (bars[j].ts_ms // HTF_MS) * HTF_MS == bucket_start:
            j += 1
        group = bars[i:j]
        if (len(group) == 20 and group[0].ts_ms == bucket_start
                and all(group[k].ts_ms == bucket_start + k * BAR_MS for k in range(20))):
            out.append(Bar(bucket_start, group[0].o,
                           max(b.h for b in group), min(b.l for b in group),
                           group[-1].c, sum(b.volume for b in group)))
        i = j
    return out


def heikin_ashi(bars: list[Bar]) -> list[Bar]:
    out: list[Bar] = []
    prev_o: float | None = None
    prev_c: float | None = None
    for b in bars:
        ha_c = (b.o + b.h + b.l + b.c) / 4.0
        ha_o = (b.o + b.c) / 2.0 if prev_o is None else (prev_o + float(prev_c)) / 2.0
        out.append(Bar(b.ts_ms, ha_o, max(b.h, ha_o, ha_c), min(b.l, ha_o, ha_c), ha_c, b.volume))
        prev_o, prev_c = ha_o, ha_c
    return out


def confirmed_htf_direction(ends_ms: list[int], directions: list[int],
                            signal_open_ms: int) -> int:
    idx = bisect.bisect_right(ends_ms, signal_open_ms) - 1
    return int(directions[idx]) if idx >= 0 else 0


def _supertrend_contiguous_segment(bars: list[Bar], start: int, end: int,
                                   length: int, factor: float,
                                   bar_interval_ms: int,
                                   directions: np.ndarray, lines: np.ndarray,
                                   atrs: np.ndarray) -> None:
    n = end - start
    if n < length:
        return
    tr = np.empty(n, dtype=np.float64)
    prev_close: float | None = None
    for idx in range(start, end):
        j = idx - start
        b = bars[idx]
        tr[j] = b.h - b.l if prev_close is None else max(
            b.h - b.l, abs(b.h - prev_close), abs(b.l - prev_close))
        prev_close = b.c
    atr = float(np.mean(tr[:length]))
    atrs[start + length - 1] = atr
    upper = np.full(n, np.nan, dtype=np.float64)
    lower = np.full(n, np.nan, dtype=np.float64)
    prev_dir = -1
    for j in range(length - 1, n):
        idx = start + j
        if j >= length:
            atr = (atr * (length - 1) + float(tr[j])) / length
            atrs[idx] = atr
        b = bars[idx]
        mid = (b.h + b.l) / 2.0
        basic_up = mid + factor * atr
        basic_dn = mid - factor * atr
        if j == length - 1:
            final_up, final_dn = basic_up, basic_dn
        else:
            prior_close = bars[idx - 1].c
            prev_up, prev_dn = float(upper[j - 1]), float(lower[j - 1])
            final_up = basic_up if basic_up < prev_up or prior_close > prev_up else prev_up
            final_dn = basic_dn if basic_dn > prev_dn or prior_close < prev_dn else prev_dn
        upper[j], lower[j] = final_up, final_dn
        if j == length - 1:
            direction = -1
        elif prev_dir > 0:
            direction = -1 if b.c < final_dn else 1
        else:
            direction = 1 if b.c > final_up else -1
        directions[idx] = direction
        lines[idx] = final_dn if direction > 0 else final_up
        prev_dir = direction


def supertrend(bars: list[Bar], length: int = ST_LENGTH,
               factor: float = ST_FACTOR,
               bar_interval_ms: int = BAR_MS) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Causal Wilder Supertrend; direction is +1 bullish, -1 bearish, 0 unready."""
    if length <= 0 or factor <= 0 or bar_interval_ms <= 0:
        raise ValueError("Supertrend length, factor, and bar interval must be positive")
    n = len(bars)
    directions = np.zeros(n, dtype=np.int8)
    lines = np.full(n, np.nan, dtype=np.float64)
    atrs = np.full(n, np.nan, dtype=np.float64)
    start = 0
    while start < n:
        end = start + 1
        while end < n and bars[end].ts_ms == bars[end - 1].ts_ms + bar_interval_ms:
            end += 1
        _supertrend_contiguous_segment(bars, start, end, length, factor, bar_interval_ms,
                                       directions, lines, atrs)
        start = end
    return directions, lines, atrs


def make_signals(bars: list[Bar]) -> tuple[dict[int, Signal], dict[str, int]]:
    dirs, lines, atrs = supertrend(bars)
    htf = heikin_ashi(aggregate_20m(bars))
    htf_dirs, _, _ = supertrend(htf, bar_interval_ms=HTF_MS)
    htf_ends = [b.ts_ms + HTF_MS for b in htf]
    htf_ready_dirs = [int(d) for d in htf_dirs]
    signals: dict[int, Signal] = {}
    for i in range(1, len(bars)):
        if bars[i].ts_ms != bars[i - 1].ts_ms + BAR_MS:
            continue
        if dirs[i] == 0 or dirs[i - 1] == 0 or dirs[i] == dirs[i - 1]:
            continue
        gate = confirmed_htf_direction(htf_ends, htf_ready_dirs, bars[i].ts_ms)
        if not math.isfinite(float(lines[i])) or not math.isfinite(float(atrs[i])):
            continue
        signals[bars[i].ts_ms] = Signal(bars[i].ts_ms, int(dirs[i]),
                                       float(lines[i]), float(atrs[i]), gate)
    return signals, {
        "one_minute_supertrend_ready_bars": int(np.count_nonzero(dirs)),
        "one_minute_flip_count": len(signals),
        "complete_20m_bars": len(htf),
        "20m_ha_supertrend_ready_bars": int(np.count_nonzero(htf_dirs)),
        "20m_gate_matching_flip_count": sum(s.gate_direction == s.direction for s in signals.values()),
        "20m_gate_opposing_flip_count": sum(s.gate_direction == -s.direction for s in signals.values()),
        "20m_gate_unready_flip_count": sum(s.gate_direction == 0 for s in signals.values()),
    }


def _entry_fill(raw_open: float, side: int, slip_bps: float) -> float:
    return raw_open * (1.0 + side * slip_bps / 10_000.0)


def _exit_fill(raw_px: float, side: int, slip_bps: float) -> float:
    return raw_px * (1.0 - side * slip_bps / 10_000.0)


def _make_position(signal: Signal, bar: Bar, *, target_atr: float,
                   max_risk_atr: float, slip_bps: float) -> dict[str, float | int]:
    side = signal.direction
    entry = _entry_fill(bar.o, side, slip_bps)
    max_risk = max_risk_atr * signal.atr
    from_st = side * (entry - signal.st_line)
    risk = min(max_risk, from_st) if from_st > 0 else max_risk
    stop = entry - side * risk
    target = entry + side * target_atr * signal.atr
    return {"side": side, "entry_ts_ms": bar.ts_ms, "entry": entry,
            "stop": stop, "target": target, "signal_atr": signal.atr}


def _trade(position: dict[str, float | int], ts_ms: int, raw_exit_px: float,
           reason: str, *, fee_bps_side: float, slip_bps: float,
           market_exit: bool) -> Trade:
    side = int(position["side"])
    entry = float(position["entry"])
    exit_px = _exit_fill(raw_exit_px, side, slip_bps) if market_exit else raw_exit_px
    gross_bps = side * (exit_px - entry) / entry * 10_000.0
    fee_bps = fee_bps_side * (1.0 + exit_px / entry)
    return Trade(side, int(position["entry_ts_ms"]), ts_ms, entry, exit_px,
                 gross_bps, fee_bps, gross_bps - fee_bps, reason,
                 (ts_ms - int(position["entry_ts_ms"])) / 60_000.0)


def _entry_allowed(fill_ts_ms: int, last_entry_ts_ms: int | None,
                   cooldown_minutes: int) -> bool:
    return last_entry_ts_ms is None or fill_ts_ms - last_entry_ts_ms >= cooldown_minutes * BAR_MS


def simulate(bars: list[Bar], signals: dict[int, Signal], *,
             cooldown_minutes: int = COOLDOWN_MINUTES,
             target_atr: float = TARGET_ATR,
             max_risk_atr: float = MAX_RISK_ATR,
             fee_bps_per_side: float = TAKER_FEE_BPS_SIDE,
             slippage_bps_per_side: float = MARKET_SLIPPAGE_BPS_SIDE,
             entry_start_ms: int | None = None) -> list[Trade]:
    if cooldown_minutes < 0 or target_atr <= 0 or max_risk_atr <= 0:
        raise ValueError("cooldown must be nonnegative and ATR brackets positive")
    trades: list[Trade] = []
    position: dict[str, float | int] | None = None
    pending_entry: Signal | None = None
    pending_flip: Signal | None = None
    last_entry_ts_ms: int | None = None
    previous_bar: Bar | None = None

    for bar in bars:
        closed_this_bar = False
        if previous_bar is not None and bar.ts_ms != previous_bar.ts_ms + BAR_MS:
            if position is not None:
                trades.append(_trade(position, previous_bar.ts_ms + BAR_MS,
                                     previous_bar.c, "data_gap",
                                     fee_bps_side=fee_bps_per_side,
                                     slip_bps=slippage_bps_per_side,
                                     market_exit=True))
                position = None
                closed_this_bar = True
            pending_entry = None
            pending_flip = None

        if pending_flip is not None and position is not None:
            side = int(position["side"])
            stop = float(position["stop"])
            target = float(position["target"])
            if ((side > 0 and bar.o <= stop) or (side < 0 and bar.o >= stop)):
                raw_exit, reason, market = bar.o, "stop", True
            elif ((side > 0 and bar.o >= target) or (side < 0 and bar.o <= target)):
                raw_exit, reason, market = target, "target", False
            else:
                raw_exit, reason, market = bar.o, "supertrend_flip", True
            trades.append(_trade(position, bar.ts_ms, raw_exit, reason,
                                 fee_bps_side=fee_bps_per_side,
                                 slip_bps=slippage_bps_per_side,
                                 market_exit=market))
            position = None
            closed_this_bar = True
            if (reason == "supertrend_flip"
                    and pending_flip.gate_direction == pending_flip.direction
                    and _entry_allowed(bar.ts_ms, last_entry_ts_ms, cooldown_minutes)):
                position = _make_position(pending_flip, bar,
                                          target_atr=target_atr,
                                          max_risk_atr=max_risk_atr,
                                          slip_bps=slippage_bps_per_side)
                last_entry_ts_ms = bar.ts_ms
            pending_flip = None
            pending_entry = None
        elif pending_entry is not None and position is None:
            if (pending_entry.gate_direction == pending_entry.direction
                    and _entry_allowed(bar.ts_ms, last_entry_ts_ms, cooldown_minutes)):
                position = _make_position(pending_entry, bar,
                                          target_atr=target_atr,
                                          max_risk_atr=max_risk_atr,
                                          slip_bps=slippage_bps_per_side)
                last_entry_ts_ms = bar.ts_ms
            pending_entry = None

        if position is not None:
            side = int(position["side"])
            stop = float(position["stop"])
            target = float(position["target"])
            stop_hit = bar.l <= stop if side > 0 else bar.h >= stop
            target_hit = bar.h >= target if side > 0 else bar.l <= target
            if stop_hit:
                raw_exit = min(bar.o, stop) if side > 0 else max(bar.o, stop)
                trades.append(_trade(position, bar.ts_ms, raw_exit, "stop",
                                     fee_bps_side=fee_bps_per_side,
                                     slip_bps=slippage_bps_per_side,
                                     market_exit=True))
                position = None
                closed_this_bar = True
            elif target_hit:
                trades.append(_trade(position, bar.ts_ms, target, "target",
                                     fee_bps_side=fee_bps_per_side,
                                     slip_bps=slippage_bps_per_side,
                                     market_exit=False))
                position = None
                closed_this_bar = True

        current_signal = signals.get(bar.ts_ms)
        if current_signal is not None:
            if position is not None and current_signal.direction != int(position["side"]):
                pending_flip = current_signal
            elif (position is None and not closed_this_bar
                  and (entry_start_ms is None or bar.ts_ms >= entry_start_ms)):
                fill_time = bar.ts_ms + BAR_MS
                if (current_signal.gate_direction == current_signal.direction
                        and _entry_allowed(fill_time, last_entry_ts_ms, cooldown_minutes)):
                    pending_entry = current_signal

        previous_bar = bar

    if position is not None and previous_bar is not None:
        trades.append(_trade(position, previous_bar.ts_ms + BAR_MS,
                             previous_bar.c, "sample_end",
                             fee_bps_side=fee_bps_per_side,
                             slip_bps=slippage_bps_per_side,
                             market_exit=True))
    return trades


def wilson95(wins: int, n: int) -> list[float] | None:
    if n <= 0:
        return None
    z = 1.959963984540054
    p = wins / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return [100 * (centre - half), 100 * (centre + half)]


def _split_trades(trades: list[Trade], start_ms: int, end_ms: int) -> list[Trade]:
    return [t for t in trades if start_ms <= t.entry_ts_ms < end_ms]


def metrics(trades: list[Trade]) -> dict[str, Any]:
    pnls = [t.net_bps for t in trades]
    wins = [x for x in pnls if x > 0]
    losses = [x for x in pnls if x < 0]
    equity = peak = max_dd = 0.0
    for pnl in pnls:
        equity += pnl
        peak = max(peak, equity)
        max_dd = max(max_dd, peak - equity)
    exit_reasons: dict[str, int] = {}
    for t in trades:
        exit_reasons[t.exit_reason] = exit_reasons.get(t.exit_reason, 0) + 1
    return {
        "trades": len(trades),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate_pct": 100 * len(wins) / len(trades) if trades else 0.0,
        "win_rate_wilson95_pct": wilson95(len(wins), len(trades)),
        "net_bps_per_entry_notional": sum(pnls),
        "expectancy_bps_per_trade": sum(pnls) / len(pnls) if pnls else 0.0,
        "mean_gross_bps_per_trade": sum(t.gross_bps for t in trades) / len(trades) if trades else 0.0,
        "mean_fee_bps_per_trade": sum(t.fee_bps for t in trades) / len(trades) if trades else 0.0,
        "profit_factor": sum(wins) / abs(sum(losses)) if losses else None,
        "max_trade_close_drawdown_bps": max_dd,
        "mean_hold_minutes": sum(t.hold_minutes for t in trades) / len(trades) if trades else 0.0,
        "exit_reasons": exit_reasons,
    }


def _utc_week(ts_ms: int) -> date:
    d = datetime.fromtimestamp(ts_ms / 1000, timezone.utc).date()
    return d - timedelta(days=d.weekday())


def weekly_activity(trades: list[Trade], start_ms: int, end_ms: int) -> dict[str, Any]:
    start = datetime.fromtimestamp(start_ms / 1000, timezone.utc).date()
    end = datetime.fromtimestamp((end_ms - 1) / 1000, timezone.utc).date()
    first_week = start - timedelta(days=start.weekday())
    last_week = end - timedelta(days=end.weekday())
    counts: dict[str, int] = {}
    d = first_week
    while d <= last_week:
        counts[d.isoformat()] = 0
        d += timedelta(days=7)
    for trade in trades:
        if start_ms <= trade.entry_ts_ms < end_ms:
            key = _utc_week(trade.entry_ts_ms).isoformat()
            counts[key] += 1
    values = list(counts.values())
    return {"utc_weeks_including_partial_boundaries": len(values),
            "min_trades_in_week": min(values, default=0),
            "median_trades_in_week": float(np.median(values)) if values else 0.0,
            "weeks_with_zero_trades": sum(x == 0 for x in values),
            "weeks_below_3_trades": sum(x < 3 for x in values)}


def replay_symbol(data_dir: Path, symbol: str) -> tuple[dict[str, Any], dict[str, Any], list[Trade]]:
    bars, source = load_symbol_bars(data_dir, symbol)
    signals, diagnostics = make_signals(bars)
    trades = simulate(bars, signals,
                      entry_start_ms=int(SCORE_START.timestamp() * 1000))
    score_start_ms = int(SCORE_START.timestamp() * 1000)
    train_end_ms = int(TRAIN_END.timestamp() * 1000)
    score_end_ms = int(SCORE_END.timestamp() * 1000)
    periods = {
        "train": (score_start_ms, train_end_ms),
        "holdout": (train_end_ms, score_end_ms),
        "all_scored": (score_start_ms, score_end_ms),
    }
    stats = {}
    for name, (start_ms, end_ms) in periods.items():
        split = _split_trades(trades, start_ms, end_ms)
        stats[name] = {**metrics(split), "activity": weekly_activity(split, start_ms, end_ms)}
    result = {
        "symbol": symbol,
        "data_quality": source,
        "signal_diagnostics": diagnostics,
        "metrics_by_entry_time": stats,
        "trade_count_all_simulated": len(trades),
    }
    trades_out = [asdict(t) for t in trades if score_start_ms <= t.entry_ts_ms < score_end_ms]
    return result, source, trades_out


def run(data_dir: Path, *, download: bool = False) -> dict[str, Any]:
    archive_manifest = download_archives(data_dir) if download else None
    if archive_manifest is None:
        archive_manifest = []
        for symbol in SYMBOLS:
            for kind, period, filename_period in _periods():
                _, checksum_url = _archive_urls(symbol, kind, period, filename_period)
                path = data_dir / "archives" / symbol / kind / f"{symbol}-1m-{filename_period}.zip"
                if not path.exists():
                    raise FileNotFoundError(f"missing {path}; rerun with --download")
                checksum_text = _read_url(checksum_url).decode("ascii", "replace").strip()
                match = re.search(r"\b([0-9a-fA-F]{64})\b", checksum_text)
                if not match:
                    raise ValueError(f"official checksum unavailable at {checksum_url}")
                actual = _sha256(path)
                official = match.group(1).lower()
                if actual != official:
                    raise ValueError(f"SHA-256 mismatch for {path}: {actual} != {official}")
                archive_url, _ = _archive_urls(symbol, kind, period, filename_period)
                archive_manifest.append({
                    "symbol": symbol, "archive_type": kind, "period": period,
                    "archive_url": archive_url, "checksum_url": checksum_url,
                    "official_sha256": official, "actual_sha256": actual,
                    "bytes": path.stat().st_size, "local_archive": str(path),
                    "downloaded_in_this_run": False,
                })
    symbol_results: list[dict[str, Any]] = []
    trade_ledgers: dict[str, list[dict[str, Any]]] = {}
    for symbol in SYMBOLS:
        result, _, ledger = replay_symbol(data_dir, symbol)
        symbol_results.append(result)
        trade_ledgers[symbol] = ledger
    return {
        "status": "descriptive_cross_asset_crypto_replay_not_NQ_validation",
        "data_source": "Official Binance Vision USD-M futures 1m kline archives; checksums verified against each official .CHECKSUM file.",
        "source_manifest": archive_manifest,
        "split": {
            "score_start_utc": SCORE_START.isoformat(),
            "train_end_exclusive_utc": TRAIN_END.isoformat(),
            "holdout_start_utc": TRAIN_END.isoformat(),
            "score_end_exclusive_utc": SCORE_END.isoformat(),
            "train_assignment": "Trades are assigned by entry timestamp in [2024-01-01, 2025-10-01) UTC.",
            "holdout_assignment": "Trades are assigned by entry timestamp in [2025-10-01, 2026-12-22) UTC; the last scored full UTC day is 2026-12-21.",
            "indicators_continuous_across_split": True,
            "boundary_trade_rule": "A trade opened before the split is assigned wholly to train even if it closes after the split.",
        },
        "frozen_candidate": {
            "one_minute_signal": f"Standard OHLC Supertrend ATR {ST_LENGTH}, factor {ST_FACTOR}; direction flip only after the 1m candle closes.",
            "higher_timeframe_gate": f"Completed UTC-aligned {GATE_MINUTES}m Heikin Ashi Supertrend ATR {ST_LENGTH}, factor {ST_FACTOR}; direction must match the 1m flip.",
            "htf_availability": "For each 1m signal bar open, use only a complete 20m bar whose close timestamp is <= that 1m open. No incomplete 20m bucket is used.",
            "entry": "Market at next contiguous 1m open, with adverse slippage.",
            "initial_stop": f"Entry-side 1m Supertrend line from the signal close, capped at {MAX_RISK_ATR} times signal-bar 1m Wilder ATR; if the line is through entry, use the cap.",
            "target": f"Resting limit at {TARGET_ATR} times signal-bar 1m Wilder ATR from fill.",
            "cooldown": f"{COOLDOWN_MINUTES} minutes from prior entry fill; exits remain active while new entries/reversals are blocked.",
            "intrabar_collision": "When one 1m candle touches both bracket sides, stop first. A stop gap fills at the worse of the bar open and stop price, then pays adverse slippage. Target fills at the requested limit price with no price improvement.",
            "fees_and_slippage": {
                "taker_fee_bps_per_side_assumption": TAKER_FEE_BPS_SIDE,
                "market_slippage_bps_per_side_assumption": MARKET_SLIPPAGE_BPS_SIDE,
                "note": "Fixed assumptions for this research replay, not a claim about every user's Binance tier. Fees are charged on entry and exit notional; target limit exits are also charged the taker-fee assumption as a conservative simplification. Market slippage applies to entries and market/stop exits, not target limits.",
            },
            "position_basis": "One-unit linear USDT notional; results are basis points per entry notional with no leverage or compounding.",
            "gap_handling": "No bars are fabricated. If an open position encounters a missing 1m timestamp, close at the prior available close with market slippage; reset indicators at the data gap.",
        },
        "symbols": symbol_results,
        "limitations": [
            "This is a cross-asset crypto experiment, not an NQ holdout and not transferable proof of NQ performance.",
            "Binance OHLC does not reveal intrabar path, queue priority, or executable fills. Stop-first collision handling is conservative, but 1m candles cannot establish exact stop/target ordering.",
            "The fixed fee/slippage inputs are assumptions. Actual taker rates, rebates, spread, and market impact vary by account, contract, market regime, and order size.",
            "The candidate uses ATR-scaled target and risk cap as a cross-asset normalization. It is a frozen research analogue, not the NQ point-based candidate unchanged.",
            "The single frozen rule is descriptive and does not establish a robust or guaranteed edge; no tuning is performed on the 2025-10-01 onward holdout.",
        ],
        "trade_ledgers": trade_ledgers,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path,
                        default=Path("/tmp/binance_um_1m_crypto_expansion_20261222"),
                        help="Raw archive cache outside the repository")
    parser.add_argument("--download", action="store_true",
                        help="Fetch official archives/checksums and verify each archive")
    parser.add_argument("--output", type=Path,
                        default=Path("research/binance_um_crypto_st_gate_expansion_20261222.json"))
    parser.add_argument("--manifest-output", type=Path,
                        default=Path("research/binance_um_crypto_expansion_archive_manifest_20261222.json"))
    args = parser.parse_args()
    result = run(args.data_dir, download=args.download)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    args.manifest_output.parent.mkdir(parents=True, exist_ok=True)
    manifest = {"source": result["data_source"], "archives": result["source_manifest"]}
    args.manifest_output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    summary = {
        "output": str(args.output.resolve()),
        "manifest_output": str(args.manifest_output.resolve()),
        "source_archive_count": len(result["source_manifest"]),
        "symbols": {
            s["symbol"]: {
                "rows": s["data_quality"]["rows_scored_period"],
                "missing_minute_intervals": s["data_quality"]["missing_minute_intervals"],
                "train": s["metrics_by_entry_time"]["train"],
                "holdout": s["metrics_by_entry_time"]["holdout"],
            } for s in result["symbols"]
        },
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
