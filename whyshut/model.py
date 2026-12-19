"""What a scraper returns (Item) and how it becomes a schema listing."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import date, datetime
from urllib.parse import urldefrag

from .text import clean, guess_kind


@dataclass
class Item:
    title: str
    source_url: str
    kind: str | None = None
    unit: str | None = None
    programme: str | None = None
    summary: str | None = None
    deadline: date | None = None
    deadline_text: str | None = None
    opens_on: date | None = None
    apply_url: str | None = None
    city: str | None = None
    duration: str | None = None  # how long the role lasts, if the page or its PDF says
    attachments: list[dict] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    # What the source itself says, when it says it (e.g. IISc's "Open"/"Closed" column).
    source_status: str | None = None
    # A field was filled by a heuristic that can be wrong (e.g. a date read from a PDF).
    needs_review: bool = False
    method: str = "parser"


def listing_id(source_id: str, source_url: str, title: str) -> str:
    key = urldefrag(source_url)[0].rstrip("/").lower() + "|" + clean(title).lower()
    return f"{source_id}:{hashlib.sha256(key.encode()).hexdigest()[:12]}"


def derive_status(deadline: str | None, source_status: str | None, today: date, opens_on: str | None = None) -> str:
    if source_status == "closed":
        return "closed"
    if deadline:
        d = date.fromisoformat(deadline)
        if d < today:
            return "closed"
        if opens_on and date.fromisoformat(opens_on) > today:
            return "upcoming"  # a known application window that hasn't opened yet
        if (d - today).days <= 7:
            return "closing_soon"
        return "open"
    return source_status or "unknown"


def to_listing(item: Item, source: dict, now: datetime) -> dict:
    title = clean(item.title)
    return {
        "id": listing_id(source["id"], item.source_url, title),
        "source_id": source["id"],
        "org": source["org"],
        "unit": item.unit,
        "title": title,
        "programme": item.programme or source.get("programme_short"),
        "kind": item.kind or guess_kind(title),
        "summary": item.summary,
        "location": {"city": item.city or source.get("city"), "mode": "onsite"} if (item.city or source.get("city")) else None,
        "opens_on": item.opens_on.isoformat() if item.opens_on else None,
        "deadline": item.deadline.isoformat() if item.deadline else None,
        "deadline_text": item.deadline_text,
        "duration": item.duration,
        "apply_url": item.apply_url,
        "source_url": item.source_url,
        "attachments": item.attachments,
        "tags": sorted(set(item.tags)),
        "first_seen": now.isoformat(timespec="seconds"),
        "last_seen": now.isoformat(timespec="seconds"),
        "status": derive_status(item.deadline.isoformat() if item.deadline else None, item.source_status, now.date(),
                                item.opens_on.isoformat() if item.opens_on else None),
        "extraction": {"method": item.method, "confidence": None, "needs_review": item.needs_review},
    }
