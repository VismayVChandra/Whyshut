"""When each watched company posts student roles.

For every company source (one with `fields` in its scraper options), state/seasons.json keeps the
month each student opening was first seen: {source_id: {listing_id: "2026-12"}}. Over a year this
shows when a company usually posts, from our own records rather than guesses. The months go out in
health.json as `posted_months`, and the site's "Companies we watch" panel shows them.
"""
from __future__ import annotations

import json
from pathlib import Path


def watched(src: dict) -> bool:
    return bool((src.get("scraper_options") or {}).get("fields"))


def update(path: Path, listings: list[dict], sources: dict[str, dict]) -> dict[str, list[str]]:
    """Record new first-seen months; return {source_id: sorted unique months}."""
    data: dict[str, dict[str, str]] = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for x in listings:
        src = sources.get(x.get("source_id"))
        if src and watched(src) and x.get("first_seen"):
            data.setdefault(src["id"], {}).setdefault(x["id"], x["first_seen"][:7])
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return {sid: sorted(set(months.values())) for sid, months in data.items()}
