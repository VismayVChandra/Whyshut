"""What kind of role an opening is: full- or part-time, on-site or remote, how long, paid or not.

Every listing gets a `work` block:

    {"time": "full_time",    # full_time | part_time | null
     "mode": "onsite",       # onsite | remote | hybrid | null
     "duration": "4–6 months",
     "paid": true,           # true | false | null (not stated)
     "usual": ["time", "mode"]}  # parts not stated in the notice, filled with what is usual for the post

Institute notices rarely spell these out in the title. Project posts, JRFs, jobs and apprenticeships
are almost always full-time and on campus, so when the text is silent we fill that in and list the
part in `usual`; the site then says "usually full-time". Nothing in `usual` is shown as a fact.
"""
from __future__ import annotations

import re

_FULL = re.compile(r"\bfull[- ]?time\b", re.I)
_PART = re.compile(r"\bpart[- ]?time\b", re.I)
_REMOTE = re.compile(r"\b(?:remote(?:ly)?|work from home|wfh|virtual internship|online internship|online mode(?! of application))\b", re.I)
_HYBRID = re.compile(r"\bhybrid (?:mode|work|model|internship)\b", re.I)
_ONSITE = re.compile(r"\b(?:on[- ]?site|in[- ]person|on campus|offline mode|physically present|physical mode)\b", re.I)
_UNPAID = re.compile(r"\b(?:unpaid|no stipend|without stipend|not paid|no remuneration|no honorarium)\b", re.I)
_PAID = re.compile(r"\b(?:paid|stipend|fellowship of|emoluments?|honorarium|consolidated (?:pay|salary)|salary|remuneration|pay level|₹|rs\.?\s?\d)", re.I)
_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
          "ten": 10, "eleven": 11, "twelve": 12, "a": 1, "an": 1}
_NUM = r"(?:\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
_UNIT = r"(days?|weeks?|months?|years?)"
# "not below three weeks and not exceeding four weeks", "minimum 4 weeks and maximum 8 weeks"
_MINMAX = re.compile(rf"(?:not (?:below|less than)|minimum(?: of)?|at least)\s+({_NUM})\s*{_UNIT}\s*(?:and|,|to)?\s*"
                     rf"(?:not (?:exceeding|more than)|maximum(?: of)?|up ?to)\s+({_NUM})\s*{_UNIT}", re.I)
# "4 to 6 months", "6-8 weeks", "three to four weeks"
_RANGE = re.compile(rf"\b({_NUM})\s*(?:(?:days?|weeks?|months?|years?)\s*)?(?:[–-]|to)\s*({_NUM})[\s-]*{_UNIT}\b", re.I)
_ONE = re.compile(rf"\b({_NUM}|an?)[\s-]*{_UNIT}\b", re.I)
# A length is only taken with a cue around it, so "apply within 30 days" or "age 28 years" don't count.
_CUE_BEFORE = re.compile(r"(?:duration|tenure|period|lasting|span|for|of|up ?to|upto|not exceeding|maximum|minimum|about|\()"
                         r"[\s:,(]*(?:of\s+|about\s+|up ?to\s+|upto\s+|maximum\s+|a period of\s+|initially\s+)?$", re.I)
_CUE_AFTER = re.compile(r"[\s)]*(?:paid\s+|long\s+|full[- ]time\s+|summer\s+|winter\s+|research\s+)?"
                        r"(?:internships?|programmes?|programs?|projects?|course|training|fellowships?|duration|tenure)", re.I)
_NOT_LENGTH = re.compile(r"\s*(?:of\s+)?(?:experience|old|of age|age|before|after|from|prior|ago|notice)", re.I)


def _n(word: str) -> str:
    w = word.lower()
    return str(_WORDS[w]) if w in _WORDS else word


def _fmt(a: str, b: str | None, unit: str) -> str:
    unit = unit.lower().rstrip("s")
    a, b = _n(a), _n(b) if b else None
    plural = b is not None or a != "1"
    return f"{a}–{b} {unit}s" if b else f"{a} {unit}{'s' if plural else ''}"


def duration_of(text: str) -> str | None:
    """How long a role lasts, as stated in the text ("3–4 weeks", "45 days", "1 year")."""
    if m := _MINMAX.search(text):
        if m.group(2).rstrip("s").lower() == m.group(4).rstrip("s").lower():
            return _fmt(m.group(1), m.group(3), m.group(2))
    for rx, rng in ((_RANGE, True), (_ONE, False)):
        for m in rx.finditer(text):
            after = text[m.end():m.end() + 30]
            if _NOT_LENGTH.match(after):
                continue
            before = text[max(0, m.start() - 30):m.start()]
            near = text[max(0, m.start() - 60):m.start()]
            unit = m.group(3) if rng else m.group(2)
            # years only with a strong cue: "tenure of 2 years", "for a period of one year"
            if unit.lower().startswith("year"):
                if not re.search(r"(?:tenure|duration|period|initially|for)\W*(?:\w+\W+){0,4}$", before, re.I):
                    continue
            elif not (_CUE_BEFORE.search(before) or _CUE_AFTER.match(after) or re.search(r"\b(?:duration|tenure)\b", near, re.I)):
                continue
            # keep "up to" when the text gives a limit: "up to 45 days" is not "45 days"
            upto = "up to " if re.search(r"(?:up ?to|upto|maximum(?: of)?|not exceeding|max\.?)\s*$", before, re.I) and not rng else ""
            return upto + (_fmt(m.group(1), m.group(2), unit) if rng else _fmt(m.group(1), None, unit))
    return None


# What is usual for each kind of post when the notice doesn't say.
_USUAL = {
    "project_position": ("full_time", "onsite", True),
    "fellowship": ("full_time", "onsite", True),
    "job": ("full_time", "onsite", True),
    "apprenticeship": ("full_time", "onsite", True),
    "internship": (None, "onsite", None),
}


def classify(x: dict) -> dict:
    text = " · ".join(str(v) for v in (x.get("title"), x.get("programme"), x.get("summary"), x.get("deadline_text")) if v)
    time = "full_time" if _FULL.search(text) else "part_time" if _PART.search(text) else None
    mode = "hybrid" if _HYBRID.search(text) else "remote" if _REMOTE.search(text) else "onsite" if _ONSITE.search(text) else None
    paid = False if _UNPAID.search(text) else True if _PAID.search(text) else None
    # the scraper may have found the length on the detail page or in the PDF
    out = {"time": time, "mode": mode, "duration": duration_of(text) or x.get("duration"), "paid": paid, "usual": []}
    u_time, u_mode, u_paid = _USUAL.get(x.get("kind"), (None, None, None))
    for key, val in (("time", u_time), ("mode", u_mode), ("paid", u_paid)):
        if out[key] is None and val is not None:
            out[key] = val
            out["usual"].append(key)
    return out


def tag(listings: list[dict]) -> None:
    for x in listings:
        x["work"] = classify(x)
