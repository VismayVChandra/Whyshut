"""Calendar feeds of deadlines, built from the listings file. Free: just static files on the site.

- site/feeds/all.ics           every live deadline
- site/feeds/kind-<kind>.ics   one type (internships, fellowships, ...)
- site/feeds/org-<org>.ics     one organisation
- site/feeds/index.json        list of feeds, read by the website

People subscribe once in Google/Apple/Outlook calendar; their app re-downloads the file
by itself, so new deadlines appear without them doing anything.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

KIND_LABELS = {
    "internship": "Internships",
    "fellowship": "Fellowships / JRF",
    "project_position": "Project roles",
    "apprenticeship": "Apprenticeships",
    "job": "Jobs",
    "competition": "Competitions",
    "other": "Other",
}


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def feed_specs(listings: list[dict]) -> list[dict]:
    """'all' + one feed per type and per organisation present in the data."""
    specs = [{"slug": "all", "title": "All deadlines", "match": lambda x: True}]
    for k in sorted({x["kind"] for x in listings}):
        specs.append({"slug": f"kind-{k}", "title": KIND_LABELS.get(k, k), "kind": k, "match": lambda x, k=k: x["kind"] == k})
    for o in sorted({x["org"] for x in listings}):
        specs.append({"slug": f"org-{slug(o)}", "title": o, "org": o, "match": lambda x, o=o: x["org"] == o})
    return specs


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line: str) -> list[str]:
    """RFC 5545: lines over 75 octets continue on the next line, starting with a space."""
    out, cur = [], ""
    for ch in line:
        if len((cur + ch).encode("utf-8")) > 75:
            out.append(cur)
            cur = " " + ch
        else:
            cur += ch
    out.append(cur)
    return out


def ics(listings: list[dict], name: str, now: datetime) -> str:
    stamp = now.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Whyshut//Deadlines//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_esc('Whyshut: ' + name)}",
        "X-WR-CALDESC:Deadlines for internships and fellowships from institute websites.",
        "X-WR-TIMEZONE:Asia/Kolkata",
        "REFRESH-INTERVAL;VALUE=DURATION:PT12H",
        "X-PUBLISHED-TTL:PT12H",
    ]
    for x in listings:
        if not x.get("deadline") or x["status"] == "closed":
            continue
        d = date.fromisoformat(x["deadline"])
        desc = f"{x['org']}{' · ' + x['unit'] if x.get('unit') else ''}\nOfficial notice: {x['source_url']}"
        if x.get("apply_url"):
            desc += f"\nApply: {x['apply_url']}"
        desc += "\nAlways check the official notice before applying."
        lines += [
            "BEGIN:VEVENT",
            f"UID:{x['id'].replace(':', '-')}@whyshut",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{d.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{(d + timedelta(days=1)).strftime('%Y%m%d')}",
            f"SUMMARY:{_esc('Deadline: ' + x['title'][:120])}",
            f"DESCRIPTION:{_esc(desc)}",
            f"URL:{x['source_url']}",
            "TRANSP:TRANSPARENT",
            # Apple/Outlook honour these. Google ignores alarms in subscribed calendars:
            # users turn on notifications for the calendar once (the site explains how).
            "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-P3D",
            f"DESCRIPTION:{_esc('3 days left: ' + x['title'][:80])}", "END:VALARM",
            "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-PT15H",
            f"DESCRIPTION:{_esc('Last day: ' + x['title'][:80])}", "END:VALARM",
            "END:VEVENT",
        ]
        # A known window that hasn't opened yet: also remind people on the opening day.
        if x["status"] == "upcoming" and x.get("opens_on"):
            o = date.fromisoformat(x["opens_on"])
            lines += [
                "BEGIN:VEVENT",
                f"UID:{x['id'].replace(':', '-')}-opens@whyshut",
                f"DTSTAMP:{stamp}",
                f"DTSTART;VALUE=DATE:{o.strftime('%Y%m%d')}",
                f"DTEND;VALUE=DATE:{(o + timedelta(days=1)).strftime('%Y%m%d')}",
                f"SUMMARY:{_esc('Applications open: ' + x['title'][:110])}",
                f"DESCRIPTION:{_esc(desc)}",
                f"URL:{x['source_url']}",
                "TRANSP:TRANSPARENT",
                "BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:PT9H",
                f"DESCRIPTION:{_esc('Applications open today: ' + x['title'][:80])}", "END:VALARM",
                "END:VEVENT",
            ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(part for line in lines for part in _fold(line)) + "\r\n"


def build(listings: list[dict], out_dir: Path, now: datetime) -> list[dict]:
    """Write every calendar feed plus an index the website reads."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.ics"):
        old.unlink()  # drop feeds for types/orgs that no longer exist
    index = []
    for spec in feed_specs(listings):
        subset = [x for x in listings if spec["match"](x)]
        (out_dir / f"{spec['slug']}.ics").write_bytes(ics(subset, spec["title"], now).encode("utf-8"))
        entry = {k: spec[k] for k in ("slug", "title", "kind", "org") if k in spec}
        entry["deadlines"] = sum(1 for x in subset if x.get("deadline") and x["status"] != "closed")
        index.append(entry)
    (out_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return index
