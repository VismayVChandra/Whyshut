"""Run the scrapers and update the listings file.

    python -m whyshut                 # all sources up to priority 1
    python -m whyshut --priority 2    # include priority-2 sources
    python -m whyshut --only jncasr-announcements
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

from . import feeds, store
from .http import Fetcher
from .model import to_listing
from .scrapers import SCRAPERS

ROOT = Path(__file__).resolve().parent.parent
IST = timezone(timedelta(hours=5, minutes=30))
LISTINGS = ROOT / "site" / "data" / "listings.json"
HEALTH = ROOT / "site" / "data" / "health.json"
FEEDS = ROOT / "site" / "feeds"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--priority", type=int, default=1)
    ap.add_argument("--only", action="append", help="source id (repeatable)")
    ap.add_argument("--dry-run", action="store_true", help="print results, don't write files")
    args = ap.parse_args()

    sources = yaml.safe_load((ROOT / "sources" / "sources.yaml").read_text(encoding="utf-8"))["sources"]
    schema = json.loads((ROOT / "schema" / "listing.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, format_checker=FormatChecker())

    if args.only:
        chosen = [s for s in sources if s["id"] in args.only]
    else:
        chosen = [s for s in sources if s.get("scraper") and s["priority"] <= args.priority]

    now = datetime.now(IST).replace(microsecond=0)
    fetch = Fetcher()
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
            items = SCRAPERS[name](src, fetch)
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

    if args.dry_run:
        for x in fresh:
            print(f"- [{x['status']:<12}] {x['org']}: {x['title'][:80]}  (deadline {x['deadline']})")
        return 0

    merged = store.merge(store.load(LISTINGS), fresh, ok, now)
    store.save(LISTINGS, merged, now)
    feeds.build(merged, FEEDS, now)
    HEALTH.write_text(json.dumps({"checked_at": now.isoformat(), "sources": health}, indent=1) + "\n", encoding="utf-8")
    open_n = sum(1 for x in merged if x["status"] != "closed")
    print(f"\nSaved {len(merged)} listings ({open_n} not closed). {len(ok)}/{len(chosen)} sources OK.")
    return 0 if ok or not chosen else 1


if __name__ == "__main__":
    sys.exit(main())
