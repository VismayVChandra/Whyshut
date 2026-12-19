"""Merge fresh scrape results into the saved listings file.

Rules
- New listing                     -> added, first_seen = now.
- Seen again                      -> fields refreshed, first_seen kept, last_seen = now.
- Missing, but its source ran OK  -> marked closed (it was taken down).
- Missing because its source FAILED -> left alone. A broken scraper must not close listings.
- Statuses are recomputed from deadlines every run, so "closing soon" and "closed" stay current.
- Closed listings are kept for 30 days after last_seen, then dropped.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from . import audience, work
from .model import derive_status

KEEP_CLOSED_DAYS = 30


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8")).get("listings", [])


def merge(old: list[dict], fresh: list[dict], ok_sources: set[str], now: datetime) -> list[dict]:
    by_id = {x["id"]: x for x in old}
    fresh_ids = set()

    for f in fresh:
        fresh_ids.add(f["id"])
        prev = by_id.get(f["id"])
        if prev:
            f["first_seen"] = prev["first_seen"]
            # Keep hand-made fixes: a manual entry isn't overwritten by a scraper
            # (but an edit to the manual entry itself does update it).
            if prev.get("extraction", {}).get("method") == "manual" and f.get("extraction", {}).get("method") != "manual":
                continue
        by_id[f["id"]] = f

    today = now.date()
    out = []
    for x in by_id.values():
        if x["id"] not in fresh_ids:
            # Manual entries come from source "manual": removing one from manual.yaml closes it.
            if x["source_id"] in ok_sources and (x.get("extraction", {}).get("method") != "manual" or x["source_id"] == "manual"):
                x["status"] = "closed"
            elif x.get("deadline"):
                x["status"] = derive_status(x["deadline"], None, today, x.get("opens_on"))
        if x["status"] == "closed":
            last = datetime.fromisoformat(x["last_seen"])
            if now - last > timedelta(days=KEEP_CLOSED_DAYS):
                continue
        out.append(x)

    audience.tag(out)  # who can apply + subjects, for "My Space" on the site
    work.tag(out)      # full-/part-time, on-site/remote, duration, paid
    order = {"closing_soon": 0, "open": 1, "upcoming": 2, "unknown": 3, "closed": 4}
    out.sort(key=lambda x: (order[x["status"]], x.get("deadline") or "9999", x["org"], x["title"]))
    return out


def save(path: Path, listings: list[dict], now: datetime) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = {"generated_at": now.isoformat(timespec="seconds"), "count": len(listings), "listings": listings}
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
