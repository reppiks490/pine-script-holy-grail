"""One-shot Stage A diagnostic for the frozen 60m IB-midpoint hypothesis.

This measures whether the 10:30 ET close's side of the 09:30-10:30 IB
midpoint matches the direction of the first post-IB close beyond either IB
boundary. It does not tune parameters and does not run the HTF-gated trade
model. The long MNQ file is explicitly a 5m proxy; it is not 1m evidence.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, time, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import zipfile


ET = ZoneInfo("America/New_York")
ROOT = Path(__file__).resolve().parents[2]
NQ_1M = ROOT / "user_nq_chart_exports/NQ1!_1_3.csv"
MNQ_5M = ROOT / "mnq_5m_standard_raw_2024-09-20_to_2026-09-18.csv"
MULTI_ARCHIVE = ROOT / "user_multi_chart_exports.zip"
OUTPUT = Path(__file__).with_name("ib_midpoint_stage_a_2026-12-22.json")
HANDOFF = Path(__file__).resolve().parents[1] / "handoffs/2026-12-22_ib_midpoint_stage_a.md"
TUNE_END = date(2025, 10, 1)
FORWARD_START = date(2026, 10, 5)


@dataclass(frozen=True)
class Bar:
    ts: int
    o: float
    h: float
    l: float
    c: float


def parse_ts(value: str) -> int:
    try:
        return int(float(value))
    except ValueError:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            raise ValueError(f"timestamp lacks timezone: {value}")
        return int(dt.timestamp())


def read_bars(path: Path, member: str | None = None) -> tuple[list[Bar], dict[str, object]]:
    bars: list[Bar] = []
    archive_sha = None
    if member is None:
        data = path.read_bytes()
    else:
        with zipfile.ZipFile(path) as archive:
            data = archive.read(member)
        archive_sha = hashlib.sha256(path.read_bytes()).hexdigest()
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    fields = set(reader.fieldnames or [])
    ts_key = "time" if "time" in fields else "ts" if "ts" in fields else None
    if ts_key is None or not {"open", "high", "low", "close"}.issubset(fields):
        raise ValueError(f"unsupported columns in {path}::{member}: {sorted(fields)}")
    for row in reader:
        bars.append(Bar(parse_ts(row[ts_key]), float(row["open"]),
                        float(row["high"]), float(row["low"]), float(row["close"])))
    if not bars:
        raise ValueError(f"empty CSV: {path}")
    duplicates = len(bars) - len({b.ts for b in bars})
    nonmonotone = sum(bars[i].ts <= bars[i - 1].ts for i in range(1, len(bars)))
    violations = sum(b.l > min(b.o, b.c) or b.h < max(b.o, b.c) or b.l > b.h for b in bars)
    if duplicates or nonmonotone or violations:
        raise ValueError(f"invalid source {path}: duplicates={duplicates}, nonmonotone={nonmonotone}, OHLC={violations}")
    first = datetime.fromtimestamp(bars[0].ts, timezone.utc)
    last = datetime.fromtimestamp(bars[-1].ts, timezone.utc)
    return bars, {
        "path": str(path.resolve()),
        "sha256": hashlib.sha256(data).hexdigest(),
        "archive_member": member,
        "archive_sha256": archive_sha,
        "rows": len(bars),
        "first_utc": first.isoformat(),
        "last_utc": last.isoformat(),
        "duplicate_timestamps": duplicates,
        "nonmonotone_timestamps": nonmonotone,
        "ohlc_violations": violations,
    }


def day_split(d: date) -> str:
    if d < TUNE_END:
        return "TUNE"
    if d < FORWARD_START:
        return "HOLD"
    return "FORWARD"


def wilson(k: int, n: int) -> list[float] | None:
    if n == 0:
        return None
    z = 1.959963984540054
    p = k / n
    z2 = z * z
    den = 1 + z2 / n
    center = (p + z2 / (2 * n)) / den
    half = z * math.sqrt((p * (1 - p) + z2 / (4 * n)) / n) / den
    return [round(100 * (center - half), 2), round(100 * (center + half), 2)]


def analyze(path: Path, interval: int, label: str, proxy: bool,
            member: str | None = None) -> dict[str, object]:
    bars, source = read_bars(path, member)
    by_day: dict[date, list[Bar]] = {}
    for b in bars:
        dt = datetime.fromtimestamp(b.ts, timezone.utc).astimezone(ET)
        by_day.setdefault(dt.date(), []).append(b)

    sessions: list[dict[str, object]] = []
    incomplete: list[dict[str, object]] = []
    for d in sorted(by_day):
        daybars = by_day[d]
        if d.weekday() >= 5:
            continue
        start = int(datetime.combine(d, time(9, 30), ET).timestamp())
        end = int(datetime.combine(d, time(15, 30), ET).timestamp())
        observed = [b for b in daybars if start <= b.ts < end]
        expected = list(range(start, end, interval))
        observed_ts = [b.ts for b in observed]
        missing_count = len(expected) - sum(ts in set(observed_ts) for ts in expected)
        if observed_ts != expected:
            incomplete.append({
                "date_et": d.isoformat(),
                "observed_bars_0930_to_1530": len(observed),
                "expected_bars_0930_to_1530": len(expected),
                "missing_expected_bars": missing_count,
                "reason": "missing, extra, or off-grid bars in the required 09:30-15:30 window",
            })
            continue
        ib_cut = int(datetime.combine(d, time(10, 30), ET).timestamp())
        ib = [b for b in observed if b.ts < ib_cut]
        after = [b for b in observed if b.ts >= ib_cut]
        if len(ib) != 3600 // interval:
            raise AssertionError(f"unexpected IB row count {len(ib)} for {d} / {label}")
        ib_high = max(b.h for b in ib)
        ib_low = min(b.l for b in ib)
        ib_mid = (ib_high + ib_low) / 2
        close_1030 = ib[-1].c
        bias = 1 if close_1030 > ib_mid else -1 if close_1030 < ib_mid else 0
        first_break = None
        for b in after:
            if b.c > ib_high:
                first_break = {"ts": b.ts, "direction": 1, "close": b.c}
                break
            if b.c < ib_low:
                first_break = {"ts": b.ts, "direction": -1, "close": b.c}
                break
        outcome = ("no_bias" if bias == 0 else "no_break" if first_break is None
                   else "match" if first_break["direction"] == bias else "opposite")
        sessions.append({
            "date_et": d.isoformat(),
            "split": day_split(d),
            "ib_high": ib_high,
            "ib_low": ib_low,
            "ib_mid": ib_mid,
            "close_at_1030": close_1030,
            "bias": bias,
            "first_break": first_break,
            "outcome": outcome,
        })

    def summarize(rows: list[dict[str, object]]) -> dict[str, object]:
        outcome = Counter(str(x["outcome"]) for x in rows)
        defined = [x for x in rows if x["outcome"] != "no_bias"]
        breaks = [x for x in defined if x["first_break"] is not None]
        matches = sum(x["outcome"] == "match" for x in breaks)
        opposed = sum(x["outcome"] == "opposite" for x in breaks)
        ci = wilson(matches, len(breaks))
        return {
            "complete_sessions": len(rows),
            "bias_defined_sessions": len(defined),
            "first_break_sessions": len(breaks),
            "matches": matches,
            "opposite": opposed,
            "no_break_with_bias": sum(x["outcome"] == "no_break" for x in defined),
            "bias_ties": outcome.get("no_bias", 0),
            "conditional_match_rate_pct": round(100 * matches / len(breaks), 2) if breaks else None,
            "conditional_wilson_95_pct": ci,
            "stage_a_criterion_lower_bound_gt_50": bool(ci and ci[0] > 50),
            "break_coverage_pct_of_complete_sessions": round(100 * len(breaks) / len(rows), 2) if rows else None,
            "unconditional_matches_per_complete_session_pct": round(100 * matches / len(rows), 2) if rows else None,
            "outcome_counts": dict(sorted(outcome.items())),
        }

    split_summaries: dict[str, object] = {"all": summarize(sessions)}
    for split in ("TUNE", "HOLD", "FORWARD"):
        split_summaries[split] = summarize([x for x in sessions if x["split"] == split])
    return {
        "label": label,
        "interval_seconds": interval,
        "is_coarse_5m_proxy": proxy,
        "source": source,
        "summaries": split_summaries,
        "incomplete_observed_weekdays": incomplete,
        "date_ledger": sessions,
        "interpretation": (
            "This 5m feed tests only a coarse boundary-close proxy and cannot establish the specified 1m event or fill order."
            if proxy else
            "This is the specified 1m Stage A event on a 16-session previously screened development tape, not final holdout evidence."
        ),
    }


def main() -> None:
    result = {
        "rule_id": "IB60-midpoint-first-boundary-close-break-v1",
        "status": "single preregistered Stage A diagnostic; no tuning; Stage B trade replay is reported separately",
        "rule": {
            "timezone": "America/New_York",
            "initial_balance": "bars opening 09:30 through 10:29 for 1m, or 09:30 through 10:25 for 5m; final bar closes at 10:30",
            "bias": "sign of the 10:30 close relative to the frozen IB high/low midpoint; strict equality is no bias",
            "event": "first close after 10:30 and before 15:30 that is strictly outside either frozen IB boundary; wick-only breaks ignored",
            "success": "first break direction equals bias",
            "data_completeness": "require every expected bar from 09:30 through 15:29 (1m) or 15:25 (5m), inclusive; missing/incomplete sessions are excluded and counted",
            "uncertainty": "two-sided 95% Wilson interval on matching first-break sessions; separately report break coverage and matches per all complete sessions",
        },
        "datasets": [
            analyze(NQ_1M, 60, "User NQ1! 1m standard OHLC", False),
            analyze(MULTI_ARCHIVE, 60, "User ES1! 1m standard OHLC", False,
                    "Csv files for different chart types/CME_MINI_DL_ES1!, 1 3.csv"),
            analyze(MULTI_ARCHIVE, 60, "User YM1! 1m standard OHLC", False,
                    "Csv files for different chart types/CBOT_MINI_DL_YM1!, 1 3.csv"),
            analyze(MNQ_5M, 300, "MNQ-labelled 5m standard OHLC coarse proxy", True),
        ],
        "limitations": [
            "Both archives have already been used in extensive research; neither is a fresh untouched final holdout.",
            "The 5m MNQ-labelled proxy cannot validate 1m first-close timing or execution and is not the NQ1! feed.",
            "Stage A isolates direction only. It does not include 10m/20m HA gates, a trade bracket, fees, or live fills.",
            "The standard Wilson interval does not adjust for session/regime clustering or research selection; treat this as a falsification diagnostic only.",
        ],
    }
    OUTPUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    lines = [
        "# IB midpoint Stage A directional diagnostic",
        "",
        "**Rule frozen before this diagnostic:** the 10:30 ET close's side of the 09:30–10:30 Initial Balance midpoint predicts the direction of the first post-10:30 close beyond the frozen IB high/low. This is Stage A only: no 10m/20m HA gate, entry, stop/target, or parameter scan was run.",
        "",
        "The 1m NQ/ES/YM archives are the specified event but only span the same 16-session window and have already been screened. Their results are cross-asset development diagnostics, not independent replications. The two-year MNQ-labelled 5m archive is a coarse proxy and also reused development data; it cannot establish 1m execution or independent forward performance.",
        "",
        "| Dataset / split | Complete sessions | First breaks | Matches / opposite | Conditional match | Wilson 95% | Break coverage | Stage A lower >50%? |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for ds in result["datasets"]:
        for split in ("all", "TUNE", "HOLD", "FORWARD"):
            s = ds["summaries"][split]
            ci = s["conditional_wilson_95_pct"]
            ci_text = f"{ci[0]:.2f}–{ci[1]:.2f}%" if ci else "n/a"
            lines.append(
                f"| {ds['label']} / {split} | {s['complete_sessions']} | {s['first_break_sessions']} | {s['matches']} / {s['opposite']} | {s['conditional_match_rate_pct'] if s['conditional_match_rate_pct'] is not None else 'n/a'}% | {ci_text} | {s['break_coverage_pct_of_complete_sessions'] if s['break_coverage_pct_of_complete_sessions'] is not None else 'n/a'}% | {s['stage_a_criterion_lower_bound_gt_50']} |"
            )
    lines += [
        "",
        "A no-break session is reported separately, not silently dropped from coverage. The conditional interval answers direction among sessions with a defined bias and a first break; the unconditional match-per-complete-session metric is retained in the JSON so coverage cannot be hidden.",
        "",
        "**No candidate was promoted by this result.** The JSON includes full date-by-date outcomes, incomplete weekdays, source and archive hashes, all split summaries, and exact rule wording. A pass on the 5m proxy would not substitute for a 1m replication. The separate Stage B replay is exploratory and cannot meet the clean final-holdout gate.",
        "",
        f"Machine-readable output: `{OUTPUT}`.",
        "",
    ]
    HANDOFF.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT),
        "handoff": str(HANDOFF),
        "datasets": [{"label": ds["label"], "source": ds["source"], "summaries": ds["summaries"]} for ds in result["datasets"]],
    }, indent=2))


if __name__ == "__main__":
    main()
