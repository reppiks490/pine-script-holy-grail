"""Rebuild offline from dated, attributed schedule extracts. No economic values."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import re
from collections import defaultdict
from datetime import UTC, date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / "evidence.csv"
EVENTS = ROOT / "events.csv"
SNAPSHOT = date(2026, 12, 22)
FIELDS = (
    "event",
    "date_et",
    "time_et",
    "datetime_utc",
    "reference",
    "status",
    "known_by_et",
    "withdrawn_by_et",
    "gate",
    "sensitivity",
    "source",
    "change_source",
)
TIMES = {
    "CPI": {"08:30"},
    "PPI": {"08:30"},
    "NFP": {"08:30"},
    "GDP": {"08:30"},
    "PCE": {"08:30", "10:00"},
    "FOMC": {"14:00"},
}


def local_time(row):
    return datetime.combine(
        date.fromisoformat(row["date_et"]), time.fromisoformat(row["time_et"]), ET
    )


def eligible(row, as_of_et=None):
    """Use only notices provably public before the earlier ET day began."""
    cutoff = date.fromisoformat(row["date_et"])
    if as_of_et is not None:
        cutoff = min(cutoff, as_of_et)
    known, withdrawn = row["known_by_et"], row["withdrawn_by_et"]
    return bool(
        known
        and row["time_et"]
        and date.fromisoformat(known) < cutoff
        and (not withdrawn or date.fromisoformat(withdrawn) >= cutoff)
    )


def build_rows(path=EVIDENCE):
    slots = defaultdict(dict)
    digests = {}
    with path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            event, action = row["event"], row["action"]
            key = (event, row["date_et"], row["reference"])
            day = date.fromisoformat(row["date_et"])
            if event not in TIMES or not 2022 <= day.year <= 2026 or day.weekday() > 4:
                raise ValueError(f"Unexpected event or day {key}")
            url, digest = row["source"], row["sha256"]
            if (
                not re.fullmatch("[0-9a-f]{64}", digest)
                or digests.setdefault(url, digest) != digest
            ):
                raise ValueError(f"Invalid or inconsistent digest for {url}")
            if row["known_by_et"] and date.fromisoformat(row["known_by_et"]) > SNAPSHOT:
                raise ValueError(f"Notice after snapshot {key}")
            if action in ("withdraw", "cancel"):
                kind = "change"
                if not row["known_by_et"] or row["time_et"]:
                    raise ValueError(f"Malformed withdrawal {key}")
            elif action in ("schedule", "revised", "ex_post", "date_only"):
                kind = "plan"
                if bool(row["known_by_et"]) != (action in ("schedule", "revised")):
                    raise ValueError(f"Invalid availability {key}")
                if row["time_et"] not in (
                    {""} if action == "date_only" else TIMES[event]
                ):
                    raise ValueError(f"Unexpected time {key}")
            else:
                raise ValueError(f"Unknown action {action}")
            if kind in slots[key]:
                raise ValueError(f"Duplicate {kind} for {key}")
            slots[key][kind] = row

    rows = []
    for key, entries in slots.items():
        plan, change = entries.get("plan"), entries.get("change", {})
        if not plan or (plan["action"] == "date_only" and not change):
            raise ValueError(f"Incomplete slot {key}")
        status = {"withdraw": "superseded", "cancel": "canceled"}.get(
            change.get("action"), plan["action"]
        )
        if status == "schedule":
            status = "scheduled"
        row = {
            field: plan[field]
            for field in (
                "event",
                "date_et",
                "time_et",
                "reference",
                "known_by_et",
                "source",
            )
        }
        row.update(
            status=status,
            withdrawn_by_et=change.get("known_by_et", ""),
            change_source=change.get("source", ""),
            sensitivity=int(not change),
            datetime_utc=local_time(row).astimezone(UTC).isoformat()
            if row["time_et"]
            else "",
        )
        row["gate"] = int(eligible(row))
        rows.append(row)
    return sorted(
        rows, key=lambda r: (r["date_et"], r["time_et"], r["event"], r["reference"])
    )


def release_times(mode="gate", *, as_of_et: date | None = None):
    """Return (event, aware ET datetime) pairs. Pass the signal date for advance queries."""
    if mode not in ("gate", "sensitivity"):
        raise ValueError("Expected gate or sensitivity")
    if as_of_et is not None:
        if type(as_of_et) is not date:
            raise TypeError("as_of_et must be a local calendar date")
        if mode != "gate":
            raise ValueError("Sensitivity dates have no point-in-time guarantee")
    with EVENTS.open(newline="", encoding="utf-8") as stream:
        return [
            (row["event"], local_time(row))
            for row in csv.DictReader(stream)
            if (
                eligible(row, as_of_et) if mode == "gate" else row["sensitivity"] == "1"
            )
        ]


def render():
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(build_rows())
    return buffer.getvalue().encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Compare without rewriting"
    )
    args = parser.parse_args()
    data = render()
    if args.check:
        if data != EVENTS.read_bytes():
            raise SystemExit("events.csv differs from the offline build")
    else:
        EVENTS.write_bytes(data)
    for path in (EVIDENCE, EVENTS):
        print(hashlib.sha256(path.read_bytes()).hexdigest(), path.name)
    for view in ("gate", "sensitivity"):
        print(view, len(release_times(view)))
