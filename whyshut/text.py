"""Text helpers: cleaning, Indian-style date parsing, deadline spotting, kind guessing."""
from __future__ import annotations

import re
from datetime import date

from dateutil import parser as dparser


def clean(s: str | None) -> str:
    return " ".join((s or "").split())


# --- dates ---------------------------------------------------------------

_NUMERIC = re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b")
# Also tolerates the spacing seen on real pages: "September 29 th , 2026", "15th March, 2027".
_WORDY = re.compile(
    r"\b(\d{1,2}\s?(?:st|nd|rd|th)?\s+(?:of\s+)?[A-Za-z]{3,9}\.?\s?,?\s+\d{4}"
    r"|[A-Za-z]{3,9}\.?\s+\d{1,2}\s?(?:st|nd|rd|th)?\s?,?\s+\d{4})\b"
)
_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}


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
        raw = re.sub(r"(?<=\d)\s?(st|nd|rd|th)\b", "", m.group(1)).replace(" of ", " ")
        words = re.findall(r"[a-z]+", raw.lower())
        if not any(w[:3] in _MONTHS for w in words):
            return None  # e.g. "12 Nos 2026" isn't a date
        try:
            return dparser.parse(raw, dayfirst=True).date()
        except (ValueError, OverflowError):
            return None
    return None


_WINDOW = re.compile(
    r"(?:available|open|opens|accepted|invited|received)\s+(?:from|between)\s+"
    r"(?P<start>\d{1,2}\s?(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}\.?(?:,?\s+\d{4})?)\s*"
    r"(?:-|–|—|to|and|till|until)\s*"
    r"(?P<end>\d{1,2}\s?(?:st|nd|rd|th)?\s+[A-Za-z]{3,9}\.?,?\s+\d{4})",
    re.I,
)


def find_window(text: str) -> tuple[date | None, date | None]:
    """An application window like 'available from 16th February - 15th March, 2027'.

    Returns (opens, closes). A start date without a year takes the end date's year.
    """
    best = (None, None)
    for m in _WINDOW.finditer(text):
        end = parse_date(m.group("end"))
        if not end:
            continue
        start_txt = m.group("start")
        start = parse_date(start_txt) or parse_date(f"{start_txt} {end.year}")
        if start and start > end:
            start = start.replace(year=end.year - 1)
        if not best[1] or end > best[1]:
            best = (start, end)
    return best


def find_deadlines(text: str) -> list[tuple[date, str]]:
    """Every (date, snippet) that follows a deadline cue, in page order."""
    out = []
    for m in _DEADLINE_CUES.finditer(text):
        snippet = text[m.start(): m.end() + 80]
        d = parse_date(snippet[len(m.group(0)):])
        if d:
            out.append((d, clean(snippet)[:120]))
    return out


# A programme page saying it isn't running this cycle.
NOT_RUNNING = re.compile(
    r"will\s+not\s+be\s+(?:conducted|held|offered|organi[sz]ed)|"
    r"(?:is|has been|stands)\s+(?:suspended|discontinued)|suspended\s+until\s+further\s+notice|"
    r"not\s+being\s+(?:conducted|offered)\s+this\s+year",
    re.I,
)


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
    r"applications?\s+(?:will\s+)?close|on\s+or\s+before|due\s+date|extended\s+(?:till|until|up\s*to))",
    re.I,
)


def find_deadline(text: str) -> tuple[date | None, str | None]:
    """The first date that follows a deadline cue. Returns (date, the raw snippet)."""
    found = find_deadlines(text)
    return found[0] if found else (None, None)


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
    r"live\s+stream|convocation|tender|interview\s+schedule|written\s+test|call\s+letter|selected\s+candidates|"
    r"merit\s+list|admit\s+card|cancell|waitlist|provisionally\s+selected|list\s+of\s+(?:selected|candidates)|"
    r"eligible\s+(?:candidates|list)|\bfaculty\b|professor|director\b|registrar|medical\s+officer|"
    r"syllabus|selection\s+process|call\s+letter|exam(?:ination)?\s+(?:schedule|date)|question\s+paper|"
    r"selection\s+list|\badmissions?\b|(?<!non-)(?<!non\s)\bteaching\s+positions|"
    r"\b(?:ug|pg|ph\.?\s?d|m\.?\s?tech(?:\s*\(r\))?|b\.?\s?tech|m\.?\s?sc)\s+(?:research\s+)?programmes?\b",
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
    # "Recruitment of Management Trainees" is a job; "Student Project Trainee" is not
    if re.search(r"trainee", t) and not re.search(r"\bintern|student", t) and \
            re.search(r"recruit|management|graduate|engineer|officer|office|post of|posts of|vacanc", t):
        return "job"
    if re.search(r"\bintern(?:s|ship|ships)?\b|summer|winter|vsrp|surge|student|trainee", t):
        return "internship"
    if re.search(r"fellowship|srfp|\bjrf\b|\bsrf\b|post[- ]?doc|research fellow", t):
        return "fellowship"
    if re.search(r"project|research associate|research assistant", t):
        return "project_position"
    if re.search(r"recruit|post of|posts of|vacanc|technician|assistant|officer|engineer|scientist", t):
        return "job"
    return "other"
