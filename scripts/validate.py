"""Check that sources.yaml and the example listing are well-formed.

Usage:  python scripts/validate.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from whyshut import manual, tips  # noqa: E402
from whyshut.scrapers import SCRAPERS  # noqa: E402

REQUIRED = {"id", "org", "org_type", "kind", "url", "format", "cadence", "priority", "access", "last_checked"}
ENUMS = {
    "org_type": {"iit", "nit", "iiser", "research_institute", "space", "defence", "atomic_energy", "govt_body", "aggregator", "company"},
    "kind": {"internship", "fellowship", "project_position", "job", "competition", "mixed"},
    "format": {"html", "html+pdf", "pdf", "js_app"},
    "cadence": {"seasonal", "monthly", "weekly", "rolling"},
    "access": {"ok", "blocked_403", "timeout"},
    "priority": {1, 2, 3},
    "runs_on": {"india"},
}


def check_sources() -> list[str]:
    errors: list[str] = []
    data = yaml.safe_load((ROOT / "sources" / "sources.yaml").read_text(encoding="utf-8"))
    sources = data.get("sources", [])
    ids = Counter(s.get("id") for s in sources)
    for dup, n in ids.items():
        if n > 1:
            errors.append(f"duplicate source id: {dup}")
    for s in sources:
        sid = s.get("id", "?")
        missing = REQUIRED - s.keys()
        if missing:
            errors.append(f"{sid}: missing {sorted(missing)}")
        for field, allowed in ENUMS.items():
            if field in s and s[field] not in allowed:
                errors.append(f"{sid}: {field}={s[field]!r} not in {sorted(map(str, allowed))}")
        if not str(s.get("url", "")).startswith("https://"):
            errors.append(f"{sid}: url should be https")
        if s.get("scraper") and s["scraper"] not in SCRAPERS:
            errors.append(f"{sid}: unknown scraper {s['scraper']!r} (have {sorted(SCRAPERS)})")
    by_p = Counter(s.get("priority") for s in sources)
    by_a = Counter(s.get("access") for s in sources)
    print(f"sources: {len(sources)} | by priority {dict(sorted(by_p.items()))} | by access {dict(by_a)}")
    return errors


def check_schema() -> list[str]:
    schema = json.loads((ROOT / "schema" / "listing.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    example = json.loads((ROOT / "schema" / "example-listing.json").read_text(encoding="utf-8"))
    v = Draft202012Validator(schema, format_checker=FormatChecker())
    return [f"example-listing: {'/'.join(map(str, e.path)) or '<root>'}: {e.message}" for e in v.iter_errors(example)]


def check_manual() -> list[str]:
    path = ROOT / "sources" / "manual.yaml"
    errors = []
    for i, e in enumerate(manual.entries(path)):
        errors += [f"manual.yaml: {m}" for m in manual.check_entry(e, i)]
    print(f"manual entries: {len(manual.entries(path))}")
    return errors


def check_tips() -> list[str]:
    items = tips.entries()
    print(f"tips: {len(items)}")
    return [f"community/tips.yaml: {m}" for i, t in enumerate(items) for m in tips.check(t, i)]


def main() -> int:
    errors = check_sources() + check_schema() + check_manual() + check_tips()
    for e in errors:
        print("ERROR", e)
    print("OK" if not errors else f"{len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
