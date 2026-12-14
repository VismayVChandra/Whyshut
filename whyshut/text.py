"""Text helpers: cleaning, Indian-style date parsing, deadline spotting, kind guessing."""
from __future__ import annotations

import re
from datetime import date

from dateutil import parser as dparser


def clean(s: str | None) -> str:
    return " ".join((s or "").split())


# --- dates ---------------------------------------------------------------

_NUMERIC = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b")
_WORDY = re.compile(
    r"\b(\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}\.?,?\s+\d{4}"
    r"|[A-Za-z]{3,9}\.?\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4})\b"
)


def parse_date(text: str | None) -> date | None:
    """Parse the first date in text. Numeric dates are read day-first (Indian style)."""
    if not text:
        return None
    m = _NUMERIC.search(text)
    if m:
        d, mth, y = map(int, m.groups())
        try:
            return date(y, mth, d)
        except ValueError:
            return None
    m = _WORDY.search(text)
    if m:
        try:
            return dparser.parse(re.sub(r"(st|nd|rd|th)\b", "", m.group(1)), dayfirst=True).date()
        except (ValueError, OverflowError):
            return None
    return None


def all_dates(text: str | None) -> list[date]:
    """Every date in text, in the order they appear (day-first for numeric dates)."""
    if not text:
        return []
    found: list[tuple[int, date]] = []
    for rx in (_NUMERIC, _WORDY):
        for m in rx.finditer(text):
            d = parse_date(m.group(0))
            if d:
                found.append((m.start(), d))
    return [d for _, d in sorted(found)]


_DEADLINE_CUES = re.compile(
    r"(last\s+date|closing\s+date|deadline|apply\s+(?:by|before)|end\s+date|"
    r"applications?\s+(?:will\s+)?close|on\s+or\s+before|due\s+date)",
    re.I,
)


def find_deadline(text: str) -> tuple[date | None, str | None]:
    """Look for a date right after a deadline cue. Returns (date, the raw snippet)."""
    for m in _DEADLINE_CUES.finditer(text):
        snippet = text[m.start(): m.end() + 80]
        d = parse_date(snippet[len(m.group(0)):])
        if d:
            return d, clean(snippet)[:120]
    return None, None


# --- relevance and kind --------------------------------------------------

OPPORTUNITY = re.compile(
    r"\bintern(?:s|ship|ships)?\b|fellowship|srfp|summer|winter|trainee|apprentice|project\s+(?:associate|assistant|"
    r"engineer|scientist|staff|position|fellow)|research\s+(?:associate|fellow|assistant)|\bjrf\b|"
    r"\bsrf\b|post[- ]?doc|recruit|vacanc|position|walk[- ]in|applications?\s+(?:for|invited|open)|"
    r"invites?\s+applications?|engagement\s+of|advertisement|opening|programme|program\b",
    re.I,
)

# Posts that aren't openings students can use.
NOT_FOR_STUDENTS = re.compile(
    r"retired|superannuat|deputation|result|shortlist|answer\s+key|corrigendum|"
    r"live\s+stream|convocation|tender|interview\s+schedule|selected\s+candidates|"
    r"merit\s+list|admit\s+card|cancell|waitlist|provisionally\s+selected|list\s+of\s+(?:selected|candidates)|"
    r"eligible\s+(?:candidates|list)|\bfaculty\b|professor|director\b|registrar|medical\s+officer|"
    r"syllabus|selection\s+process|call\s+letter|exam(?:ination)?\s+(?:schedule|date)|question\s+paper",
    re.I,
)


def is_stale(title: str, today: date) -> bool:
    """True for announcements about a past cycle, e.g. 'Summer Fellowship 2026' seen in Dec 2026."""
    years = [int(y) for y in re.findall(r"\b(20\d\d)\b", title)]
    if not years:
        return False
    y = max(years)
    if y < today.year:
        return True
    return y == today.year and bool(re.search(r"summer", title, re.I)) and today.month > 7


def is_opportunity(title: str) -> bool:
    return bool(OPPORTUNITY.search(title)) and not NOT_FOR_STUDENTS.search(title)


def guess_kind(title: str) -> str:
    t = title.lower()
    if re.search(r"apprentic", t):
        return "apprenticeship"
    if re.search(r"\bintern(?:s|ship|ships)?\b|summer|winter|vsrp|surge|student|trainee", t):
        return "internship"
    if re.search(r"fellowship|srfp|\bjrf\b|\bsrf\b|post[- ]?doc|research fellow", t):
        return "fellowship"
    if re.search(r"project|research associate|research assistant", t):
        return "project_position"
    if re.search(r"recruit|post of|posts of|vacanc|technician|assistant|officer|engineer|scientist", t):
        return "job"
    return "other"
