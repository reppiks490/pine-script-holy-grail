"""Optional audit of pinned documents. Only --fetch accesses public URLs."""

import argparse
import csv
import hashlib
import html
import re
import time
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

EVIDENCE = Path(__file__).with_name("evidence.csv")
AGENCIES = {
    "www.bls.gov",
    "www.bea.gov",
    "www.federalreserve.gov",
    "bidenwhitehouse.archives.gov",
}


def next_release(document, agency):
    """Read only the next scheduled date and clock time from a prior report."""
    text = html.unescape(re.sub(r"<[^>]*>", " ", document.decode("utf-8", "replace")))
    text = " ".join(text.replace("|", " ").split())
    text = re.sub(r",(?! )", ", ", text).replace(": :", ":")
    prefix = (
        r"is scheduled (?:to be (?:published|released) on|for) \w+, "
        if agency == "www.bls.gov"
        else r"Next release[:,]? "
    )
    match = re.search(
        prefix + r"(\w+ \d+, 20\d\d),? at (8:30|10:00)", text, re.IGNORECASE
    )
    if not match:
        raise ValueError("Next release date missing")
    return datetime.strptime(match[1], "%B %d, %Y").date().isoformat(), match[2].zfill(
        5
    )


def meeting_days(document, year):
    """Extract second days from one of the two Fed annual announcement formats."""
    text = document.decode("utf-8")
    if year < 2025:
        pairs = re.findall(r"<p>(\w+) \d+-(?:(\w+) )?(\d+) \(", text)
        days = [f"{end or start} {day}" for start, end, day in pairs]
    else:
        section = text.split(f"For {year}:</p>", 1)[1].split("</ul>", 1)[0]
        days = re.findall(r"and Wednesday, (\w+ \d+)</li>", section)
    return {datetime.strptime(f"{day} {year}", "%B %d %Y").date() for day in days}


def audit(cache, fetch=False):
    by_source = defaultdict(list)
    with EVIDENCE.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            by_source[row["source"]].append(row)
    reports = meetings = 0
    for url, entries in by_source.items():
        digest = entries[0]["sha256"]
        agency = urlparse(url).hostname
        if (
            agency not in AGENCIES
            or not url.startswith("https://")
            or not re.fullmatch("[0-9a-f]{64}", digest)
        ):
            raise ValueError(f"Unexpected source {url}")
        path = cache / digest
        if not path.exists() and fetch:
            time.sleep(0.5)
            request = Request(url, headers={"User-Agent": "NQ-research/1.0"})
            with urlopen(request, timeout=30) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"Source changed. Review manually: {url}")
            path.write_bytes(data)
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Cached bytes differ for {url}")
        if "/news.release/archives/" in url or re.search(r"bea.gov/news/20\d\d/", url):
            expected = [(r["date_et"], r["time_et"]) for r in entries]
            if [next_release(data, agency)] != expected:
                raise ValueError(f"Prior announcement mismatch for {url}")
            reports += 1
        elif agency == "www.federalreserve.gov":
            dates = {date.fromisoformat(r["date_et"]) for r in entries}
            for year in {d.year for d in dates}:
                if meeting_days(data, year) != {d for d in dates if d.year == year}:
                    raise ValueError(f"Fed announcement mismatch for {url} ({year})")
            meetings += len(dates)
    print(
        f"Verified {len(by_source)} document hashes, {reports} next releases and {meetings} Fed dates"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "cache", type=Path, help="External cache keyed by document SHA-256"
    )
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Fetch missing sources, about 244 MB in total",
    )
    args = parser.parse_args()
    if args.fetch:
        args.cache.mkdir(parents=True, exist_ok=True)
    audit(args.cache, args.fetch)
