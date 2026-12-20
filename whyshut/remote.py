"""Scrapers that run from a machine in India.

Some sites (DRDO, and the Workday company job feeds) refuse connections from GitHub's servers, which are abroad. Those sources
are marked `runs_on: india` in sources/sources.yaml. A small always-on machine in India runs

    python -m whyshut.remote --push

twice a day. It scrapes only those sources, saves what it found in state/remote/<id>.json and
pushes that file. The normal GitHub run then reads the file instead of visiting the site, so
the rest of the pipeline (merge, feeds, health alerts, API) works exactly as for other sources.

If the India machine stops reporting, the file goes stale and the source is treated as failing,
so the usual "Scraper broken" issue opens. Setup steps: docs/INDIA_RUNNER.md.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import traceback
from dataclasses import asdict, fields
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import yaml

from .http import Fetcher
from .model import Item
from .pdf import PdfReader
from .scrapers import SCRAPERS

ROOT = Path(__file__).resolve().parent.parent
REMOTE_DIR = ROOT / "state" / "remote"
IST = timezone(timedelta(hours=5, minutes=30))
# Two missed runs (12 h apart) plus slack: after this, results count as a failure.
MAX_AGE = timedelta(hours=36)
PAUSE = 15  # seconds between sources
_DATES = {"deadline", "opens_on"}


def encode(item: Item) -> dict:
    d = asdict(item)
    for k in _DATES:
        if d[k]:
            d[k] = d[k].isoformat()
    return d


def decode(d: dict) -> Item:
    known = {f.name for f in fields(Item)}
    d = {k: v for k, v in d.items() if k in known}
    for k in _DATES:
        if d.get(k):
            d[k] = date.fromisoformat(d[k])
    return Item(**d)


def path_for(source_id: str, folder: Path = REMOTE_DIR) -> Path:
    return folder / f"{source_id}.json"


def read(src: dict, now: datetime, folder: Path = REMOTE_DIR) -> list[Item]:
    """Items the India machine found. Raises if they are missing, stale or a failed run."""
    p = path_for(src["id"], folder)
    if not p.exists():
        raise RuntimeError("no results from the India runner yet (see docs/INDIA_RUNNER.md)")
    data = json.loads(p.read_text(encoding="utf-8"))
    fetched = datetime.fromisoformat(data["fetched_at"])
    if now - fetched > MAX_AGE:
        raise RuntimeError(f"the India runner last reported at {data['fetched_at']}; is it still on?")
    if data.get("status") != "ok":
        raise RuntimeError(f"failed on the India runner: {data.get('error', 'unknown error')}")
    return [decode(x) for x in data.get("items", [])]


def known_items(source_id: str, folder: Path = REMOTE_DIR) -> dict[str, dict]:
    """Postings found by the last good run, by link, so scrapers needn't open them again."""
    p = path_for(source_id, folder)
    if not p.exists():
        return {}
    data = json.loads(p.read_text(encoding="utf-8"))
    return {x["source_url"]: x for x in data.get("items", [])} if data.get("status") == "ok" else {}


def run(src: dict, fetch: Fetcher, pdfs: PdfReader, now: datetime) -> dict:
    out = {"source_id": src["id"], "fetched_at": now.isoformat()}
    try:
        src = {**src, "_known": known_items(src["id"])}
        items = SCRAPERS[src["scraper"]](src, fetch)
        pdfs.enrich(items, fetch)  # the PDFs are on the same blocked site, so read them here too
        out.update(status="ok", items=[encode(it) for it in items])
    except Exception as e:
        traceback.print_exc(limit=1)
        out.update(status="error", error=f"{type(e).__name__}: {e}"[:300], items=[])
    return out


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, text=True, capture_output=True)


def _must(*args: str) -> None:
    r = _git(*args)
    if r.returncode:
        sys.exit(f"git {' '.join(args)} failed:\n{r.stdout}{r.stderr}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("ids", nargs="*", help="source ids (default: every source with runs_on: india)")
    ap.add_argument("--push", action="store_true", help="pull first, then commit and push the results")
    args = ap.parse_args()

    if args.push:
        _must("pull", "--rebase", "--autostash", "-q")  # also picks up scraper fixes

    sources = yaml.safe_load((ROOT / "sources" / "sources.yaml").read_text(encoding="utf-8"))["sources"]
    chosen = [s for s in sources if (s["id"] in args.ids if args.ids else s.get("runs_on") == "india")]
    if not chosen:
        print("No sources to run.")
        return 0

    now = datetime.now(IST).replace(microsecond=0)
    REMOTE_DIR.mkdir(parents=True, exist_ok=True)
    fetch = Fetcher()
    pdfs = PdfReader(REMOTE_DIR / "pdf_cache.json")
    failed = 0
    for i, src in enumerate(chosen):
        if i:
            time.sleep(PAUSE)  # several sources share one host (Workday): don't hit it back to back
        res = run(src, fetch, pdfs, now)
        path_for(src["id"]).write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        failed += res["status"] != "ok"
        print(f"[{'ok ' if res['status'] == 'ok' else 'ERR'}] {src['id']:<26} {len(res['items']):>3} items  {res.get('error', '')}")
    fetch.close()
    pdfs.save()

    if args.push:
        _must("add", "state/remote")
        if _git("diff", "--cached", "--quiet").returncode:
            _must("commit", "-q", "-m", f"data: India runner results {now:%Y-%m-%dT%H:%M}")
            if _git("push", "-q").returncode:  # the bot pushed meanwhile: replay on top and retry
                _must("pull", "--rebase", "-q")
                _must("push", "-q")
            print("Pushed.")
    return 1 if failed == len(chosen) else 0


if __name__ == "__main__":
    sys.exit(main())
