"""Run the scrapers and update the listings file.

    python -m whyshut                 # all sources up to priority 1
    python -m whyshut --priority 2    # include priority-2 sources
    python -m whyshut --only jncasr-announcements
    python -m whyshut --only manual --with-remote   # quick publish: hand-added + India-runner results
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker

from . import api, feeds, manual, remote, seasons, store, tips
from . import health as health_mod
from .pdf import PdfReader
from .http import Fetcher
from .model import to_listing
from .scrapers import SCRAPERS

ROOT = Path(__file__).resolve().parent.parent
IST = timezone(timedelta(hours=5, minutes=30))
LISTINGS = ROOT / "site" / "data" / "listings.json"
HEALTH = ROOT / "site" / "data" / "health.json"
FEEDS = ROOT / "site" / "feeds"
PROBLEMS = ROOT / "state" / "problems.json"
API = ROOT / "site" / "api" / "v1"
PDF_CACHE = ROOT / "state" / "pdf_cache.json"
SEASONS = ROOT / "state" / "seasons.json"
MANUAL = ROOT / "sources" / "manual.yaml"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--priority", type=int, default=1)
    ap.add_argument("--only", action="append", help="source id (repeatable)")
    ap.add_argument("--with-remote", action="store_true", help="also read results of runs_on sources")
    ap.add_argument("--dry-run", action="store_true", help="print results, don't write files")
    args = ap.parse_args()

    sources = yaml.safe_load((ROOT / "sources" / "sources.yaml").read_text(encoding="utf-8"))["sources"]
    schema = json.loads((ROOT / "schema" / "listing.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())

    if args.only:
        chosen = [s for s in sources if s["id"] in args.only or (args.with_remote and s.get("runs_on"))]
    else:
        chosen = [s for s in sources if s.get("scraper") and s["priority"] <= args.priority]

    now = datetime.now(IST).replace(microsecond=0)
    fetch = Fetcher()
    pdfs = PdfReader(PDF_CACHE)
    fresh: list[dict] = []
    ok: set[str] = set()
    health = []

    for src in chosen:
        name = src.get("scraper")
        t0 = time.monotonic()
        entry = {"source_id": src["id"], "org": src["org"], "scraper": name}
        try:
            if name not in SCRAPERS:
                raise RuntimeError(f"no scraper named {name!r}")
            if src.get("runs_on"):
                # scraped by a machine in India (the site blocks GitHub); see whyshut/remote.py
                items = remote.read(src, now)
                entry["runs_on"] = src["runs_on"]
                from_pdf = 0
            else:
                items = SCRAPERS[name](src, fetch)
                from_pdf = pdfs.enrich(items, fetch)
            if from_pdf:
                entry["deadlines_from_pdf"] = from_pdf
            # A post whose deadline has already passed isn't worth listing at all.
            items = [it for it in items if not (it.deadline and it.deadline < now.date())]
            listings, bad = [], 0
            for it in items:
                lst = to_listing(it, src, now)
                errs = list(validator.iter_errors(lst))
                if errs:
                    bad += 1
                    print(f"  ! invalid listing from {src['id']}: {errs[0].message}", file=sys.stderr)
                    continue
                listings.append(lst)
            # Two items that resolve to the same id: keep the first.
            uniq = {x["id"]: x for x in reversed(listings)}
            fresh.extend(uniq.values())
            ok.add(src["id"])
            entry.update(status="ok", items=len(uniq), invalid=bad)
        except Exception as e:
            entry.update(status="error", items=0, error=f"{type(e).__name__}: {e}"[:300])
            traceback.print_exc(limit=1)
        entry["seconds"] = round(time.monotonic() - t0, 1)
        health.append(entry)
        mark = "ok " if entry["status"] == "ok" else "ERR"
        print(f"[{mark}] {src['id']:<26} {entry['items']:>3} items  {entry['seconds']:>5}s  {entry.get('error', '')}")
    fetch.close()

    # Openings added by hand (sources/manual.yaml), e.g. from sites that block scripts.
    if not args.only or "manual" in args.only:
        man_listings, man_errors = manual.load(MANUAL, now, validator)
        for err in man_errors:
            print(f"  ! manual.yaml: {err}", file=sys.stderr)
        fresh.extend(man_listings)
        if not man_errors:
            ok.add("manual")  # only a clean file may close manual entries that were removed
        print(f"[ok ] {'manual':<26} {len(man_listings):>3} items")

    if args.dry_run:
        for x in fresh:
            print(f"- [{x['status']:<12}] {x['org']}: {x['title'][:80]}  (deadline {x['deadline']})")
        return 0

    pdfs.save()
    n_tips, tip_errors = tips.build()
    for err in tip_errors:
        print(f"  ! tips.yaml: {err}", file=sys.stderr)
    merged = store.merge(store.load(LISTINGS), fresh, ok, now)
    store.save(LISTINGS, merged, now)
    feeds.build(merged, FEEDS, now)
    prev = json.loads(HEALTH.read_text(encoding="utf-8")) if HEALTH.exists() else None
    for h in health:
        h["checked_at"] = now.isoformat()
    health, problems = health_mod.update(prev, health, {s["id"]: s for s in sources})
    if args.only and prev:
        # a partial run: keep the other sources' entries exactly as they were
        ran = {h["source_id"] for h in health}
        health = [e for e in prev.get("sources", []) if e["source_id"] not in ran] + health
    # Companies we watch: their subjects and the months they have posted student roles (site panel).
    by_id = {s["id"]: s for s in sources}
    months = seasons.update(SEASONS, merged, by_id)
    for h in health:
        src = by_id.get(h["source_id"])
        if src and seasons.watched(src):
            h.update(org_type=src.get("org_type"), fields=src["scraper_options"]["fields"],
                     posted_months=months.get(src["id"], []))
    PROBLEMS.parent.mkdir(exist_ok=True)
    HEALTH.write_text(json.dumps({"checked_at": now.isoformat(), "sources": health}, indent=1) + "\n", encoding="utf-8")
    PROBLEMS.write_text(json.dumps(problems, indent=1) + "\n", encoding="utf-8")
    for p in problems:
        print(f"PROBLEM {p['source_id']}: {p['detail']}")
    api.build(merged, sources, health, API, now)
    open_n =sum(1 for x in merged if x["status"] != "closed")
    print(f"\nSaved {len(merged)} listings ({open_n} not closed). {len(ok - {'manual'})}/{len(chosen)} sources OK.")
    return 0 if ok or not chosen else 1


if __name__ == "__main__":
    sys.exit(main())
