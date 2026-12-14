"""Tips from past applicants: community/tips.yaml -> site/data/tips.json.

A tip is attached to listings by `match` (any of source_id / org / programme). Tips arrive through
the "Share a tip" issue form, a volunteer copies them here in a pull request, and the CI check
(scripts/validate.py) rejects tips with personal contact details or missing review fields.

    python -m whyshut.tips      # rebuild site/data/tips.json without scraping
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TIPS = ROOT / "community" / "tips.yaml"
OUT = ROOT / "site" / "data" / "tips.json"

MAX_LEN = 600
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_PHONE = re.compile(r"(?:\+?91[\s-]?)?\b[6-9]\d{4}[\s-]?\d{5}\b")
_URL = re.compile(r"https?://", re.I)


def entries(path: Path = TIPS) -> list[dict]:
    if not path.exists():
        return []
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("tips") or []


def check(t: dict, i: int) -> list[str]:
    where = f"tip {i + 1}"
    errs = []
    m = t.get("match") or {}
    if not isinstance(m, dict) or not any(m.get(k) for k in ("source_id", "org", "programme")):
        errs.append(f"{where}: match needs at least one of source_id, org, programme")
    text = str(t.get("text") or "").strip()
    if len(text) < 20:
        errs.append(f"{where}: text is missing or too short")
    if len(text) > MAX_LEN:
        errs.append(f"{where}: text is longer than {MAX_LEN} characters; shorten it")
    if _EMAIL.search(text) or _PHONE.search(text):
        errs.append(f"{where}: remove email addresses / phone numbers (no personal contact details)")
    if _URL.search(text):
        errs.append(f"{where}: no links in tips (the listing already links the official page)")
    for k in ("added_by", "checked_on"):
        if not t.get(k):
            errs.append(f"{where}: missing {k} (the volunteer who reviewed it, and when)")
    if t.get("checked_on"):
        try:
            date.fromisoformat(str(t["checked_on"]))
        except ValueError:
            errs.append(f"{where}: checked_on must be a date like 2026-12-14")
    if t.get("year") is not None and not (2000 <= int(t["year"]) <= date.today().year):
        errs.append(f"{where}: year looks wrong")
    return errs


def build(path: Path = TIPS, out: Path = OUT) -> tuple[int, list[str]]:
    """Write the public tips file. Invalid tips are left out (and reported)."""
    public, errors = [], []
    for i, t in enumerate(entries(path)):
        errs = check(t, i)
        if errs:
            errors += errs
            continue
        public.append({
            "match": {k: v for k, v in (t.get("match") or {}).items() if k in ("source_id", "org", "programme") and v},
            "text": str(t["text"]).strip(),
            "by": str(t.get("by") or "Anonymous").strip()[:40],
            "year": t.get("year"),
        })
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(public, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return len(public), errors


if __name__ == "__main__":
    n, errs = build()
    for e in errs:
        print("ERROR", e, file=sys.stderr)
    print(f"Published {n} tip(s).")
    sys.exit(1 if errs else 0)
