"""Openings added by hand in sources/manual.yaml.

For sites that block scripts (IAS-INSA-NASI, IIT Gandhinagar SRIP, NITI Aayog...) or notices
seen on a noticeboard. Every entry must say who added it and when they checked the official
page; the CI check rejects entries that don't (see scripts/validate.py).
"""
from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import yaml

from .model import Item, to_listing

REQUIRED = ("title", "org", "url", "kind", "added_by", "checked_on")
KINDS = {"internship", "fellowship", "project_position", "job", "apprenticeship", "competition", "other"}


def _as_date(v) -> date | None:
    if v in (None, ""):
        return None
    if isinstance(v, date):
        return v
    return date.fromisoformat(str(v))


def check_entry(e: dict, i: int) -> list[str]:
    where = f"entry {i + 1} ({e.get('title', '?')!r})"
    errs = [f"{where}: missing {k}" for k in REQUIRED if not e.get(k)]
    if e.get("kind") and e["kind"] not in KINDS:
        errs.append(f"{where}: kind must be one of {sorted(KINDS)}")
    for k in ("url", "apply_url"):
        if e.get(k) and not str(e[k]).startswith("https://"):
            errs.append(f"{where}: {k} must start with https://")
    for k in ("deadline", "opens_on", "checked_on"):
        try:
            _as_date(e.get(k))
        except ValueError:
            errs.append(f"{where}: {k} must be a date like 2027-01-31")
    return errs


def entries(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("openings") or []


def load(path: Path, now: datetime, validator=None) -> tuple[list[dict], list[str]]:
    out, errors = [], []
    for i, e in enumerate(entries(path)):
        errs = check_entry(e, i)
        if errs:
            errors += errs
            continue
        item = Item(
            title=e["title"],
            source_url=e["url"],
            kind=e["kind"],
            unit=e.get("unit"),
            programme=e.get("programme"),
            summary=e.get("summary"),
            deadline=_as_date(e.get("deadline")),
            deadline_text=e.get("deadline_text"),
            opens_on=_as_date(e.get("opens_on")),
            apply_url=e.get("apply_url"),
            city=e.get("city"),
            tags=list(e.get("tags") or []) + ["added-by-hand"],
            method="manual",
        )
        lst = to_listing(item, {"id": "manual", "org": e["org"]}, now)
        if validator:
            bad = list(validator.iter_errors(lst))
            if bad:
                errors.append(f"entry {i + 1}: {bad[0].message}")
                continue
        out.append(lst)
    return out, errors
