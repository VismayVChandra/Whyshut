"""Public read-only API: static JSON files under site/api/v1/, served free by GitHub Pages.

    /api/v1/openings.json         every live opening (not closed)
    /api/v1/orgs/<slug>.json      live openings for one organisation
    /api/v1/kinds/<kind>.json     live openings of one type
    /api/v1/sources.json          what we watch, and whether it worked in the last run
    /api/v1/index.json            list of the files above

The fields in v1 are a promise: they won't be renamed or removed. New fields may be added.
A breaking change gets /api/v2/. See docs/API.md.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .feeds import slug

VERSION = 1
FIELDS = (
    "id", "org", "unit", "title", "programme", "kind", "status", "deadline", "opens_on",
    "summary", "source_url", "apply_url", "tags", "audience", "work", "first_seen", "last_seen",
)


def opening(x: dict) -> dict:
    o = {k: x.get(k) for k in FIELDS}
    o["city"] = (x.get("location") or {}).get("city")
    o["deadline_from_pdf"] = bool((x.get("extraction") or {}).get("needs_review"))
    o["added_by_hand"] = (x.get("extraction") or {}).get("method") == "manual"
    return o


def _doc(items: list[dict], now: datetime, **extra) -> dict:
    return {"version": VERSION, "generated_at": now.isoformat(timespec="seconds"), **extra,
            "count": len(items), "openings": items,
            "notice": "Always check source_url before applying. Data from https://github.com/VismayVChandra/Whyshut"}


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def build(listings: list[dict], sources: list[dict], health: list[dict], out: Path, now: datetime) -> dict:
    live = [opening(x) for x in listings if x["status"] != "closed"]
    live.sort(key=lambda o: (o["deadline"] or "9999", o["org"], o["title"]))

    # start clean so files for orgs/kinds that disappeared don't linger
    for old in list(out.glob("orgs/*.json")) + list(out.glob("kinds/*.json")):
        old.unlink()

    _write(out / "openings.json", _doc(live, now))
    index = {"version": VERSION, "openings": "openings.json", "sources": "sources.json", "orgs": {}, "kinds": {}}
    for org in sorted({o["org"] for o in live}):
        rel = f"orgs/{slug(org)}.json"
        items = [o for o in live if o["org"] == org]
        _write(out / rel, _doc(items, now, org=org))
        index["orgs"][org] = {"file": rel, "count": len(items)}
    for kind in sorted({o["kind"] for o in live}):
        rel = f"kinds/{kind}.json"
        items = [o for o in live if o["kind"] == kind]
        _write(out / rel, _doc(items, now, kind=kind))
        index["kinds"][kind] = {"file": rel, "count": len(items)}

    h = {e["source_id"]: e for e in health}
    _write(out / "sources.json", {
        "version": VERSION,
        "generated_at": now.isoformat(timespec="seconds"),
        "sources": [
            {
                "id": s["id"], "org": s["org"], "url": s["url"], "kind": s["kind"],
                "automated": bool(s.get("scraper")),
                "last_run": ({"status": h[s["id"]]["status"], "items": h[s["id"]]["items"], "checked_at": h[s["id"]].get("checked_at")}
                             if s["id"] in h else None),
            }
            for s in sources
        ],
    })
    _write(out / "index.json", index)
    return index
