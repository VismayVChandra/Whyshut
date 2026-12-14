"""Institute job portals built as JavaScript apps. Their pages are empty without JS, but they
load the openings from a public JSON endpoint, which we read directly. That's faster and much
more reliable than driving a browser.
"""
from __future__ import annotations

import re
from datetime import date, datetime

from ..http import Fetcher
from ..model import Item
from ..text import clean


def _title_from_announcement(t: str) -> str:
    # "Announcement for the Contractual Position of Project Associate" -> "Project Associate"
    m = re.search(r"position of (.+)$", t, re.I)
    return clean(m.group(1)) if m else clean(t)


def iitm_icsr(source: dict, fetch: Fetcher) -> list[Item]:
    """IIT Madras IC&SR careers portal: POST careers_api/getPublicAnnounceList {page, limit}."""
    api = "https://icandsr.iitm.ac.in/careers_api/getPublicAnnounceList"
    today = date.today()
    items, page, pages = [], 1, 1
    while page <= min(pages, 10):
        d = fetch.json(api, {"page": page, "limit": 100})
        pages = int(d.get("total_pages") or 1)
        for r in d.get("data") or []:
            end = datetime.strptime(r["announce_enddate"], "%d-%b-%Y").date() if r.get("announce_enddate") else None
            if end and end < today:
                continue
            role = r.get("positions") or _title_from_announcement(r.get("announce_title", ""))
            dept = clean(r.get("DepartmentName", "")).title() if r.get("DepartmentName", "").isupper() else clean(r.get("DepartmentName", ""))
            bits = [f"Advt. no. {r['announce_no']}" if r.get("announce_no") else None]
            if r.get("qualification_text"):
                bits.append(f"Qualifications: {clean(r['qualification_text'])}")
            if r.get("exp_required") not in (None, "", "0"):
                bits.append(f"Experience: {r['exp_required']} years")
            if r.get("no_of_vacancy"):
                bits.append(f"Vacancies: {r['no_of_vacancy']}")
            pdf = r.get("announce_file_url")
            items.append(Item(
                title=f"{role}{' (' + dept + ')' if dept else ''}",
                source_url=pdf or source["url"],
                unit=dept or None,
                summary=" · ".join(b for b in bits if b),
                opens_on=datetime.strptime(r["announce_startdate"], "%d-%b-%Y").date() if r.get("announce_startdate") else None,
                deadline=end,
                apply_url=source["url"],
                attachments=[{"url": pdf, "label": "Advertisement"}] if pdf else [],
                tags=["project"],
            ))
        page += 1
    return items


def iitd_ird(source: dict, fetch: Fetcher) -> list[Item]:
    """IIT Delhi IRD 'Current Openings': GET api/project-positions returns every position ever posted."""
    rows = fetch.json("https://ird.iitd.ac.in/api/project-positions")
    today = date.today()
    items = []
    for r in rows:
        last = r.get("LastDate")
        # Stored as midnight UTC of the IST date shown on the site, so the date part is the deadline.
        end = date.fromisoformat(last[:10]) if last else None
        if not end or end < today:
            continue
        pdf = f"https://ird.iitd.ac.in/api/{r['FilePath'].lstrip('/')}" if r.get("FilePath") else None
        walk_in = str(r.get("WalkIn", "")).upper() == "YES"
        project = re.sub(r"\s*\([A-Z0-9_]+\)\s*\.?$", "", clean(r.get("ProjectTitle", ""))).rstrip(".")
        items.append(Item(
            title=f"Project position: {project}",
            source_url=pdf or "https://ird.iitd.ac.in/current-openings",
            unit=clean(r.get("DeptCentre", "")) or None,
            summary=" · ".join(x for x in [
                f"Advt. no. {r['AdvtNo']}" if r.get("AdvtNo") else None,
                f"PI: {clean(r['PIName'])}" if r.get("PIName") else None,
                "Walk-in interview" if walk_in else None,
                "See the advertisement for the posts, eligibility and pay.",
            ] if x),
            kind="project_position",
            deadline=end,
            deadline_text="Walk-in date" if walk_in else None,
            attachments=[{"url": pdf, "label": "Advertisement"}] if pdf else [],
            tags=["project"] + (["walk-in"] if walk_in else []),
        ))
    return items
