"""Company careers sites, read through the public job feeds their own pages use.

Big engineering companies post internships on applicant-tracking systems:

  workday           https://<tenant>.wd<N>.myworkdayjobs.com/<site>  (Airbus, Boeing, Caterpillar, ABB, Thales...)
  smartrecruiters   https://jobs.smartrecruiters.com/<company>       (Bosch, Continental...)
  successfactors    https://careers.<company>.com/search/?q=...      (Tata Motors, Bajaj Auto, Mahindra, Hero...)
  oracle            https://<host>/hcmUI/CandidateExperience/...     (Honeywell, Emerson)
  peoplestrong      https://<company>careers.peoplestrong.com        (L&T)
  phenom            https://careers.<company>.com/<country>/<lang>   (Maruti Suzuki)

All of them serve their job lists to anyone who opens the careers page. We ask only for India, keep only internships,
apprenticeships and graduate-trainee roles (by title), open each one for its description, and link
back to the company's own posting. Options in sources.yaml:

  tenant, wd, site    Workday address parts (workday)
  company             SmartRecruiters company id (smartrecruiters)
  host, site          Oracle host and site number (oracle)
  terms               search words (default: intern, apprentice, trainee, graduate)
  max_jobs            cap on postings opened per run (default 40)
  fields              subjects to assume when a posting's title names none, e.g. [aero] for Airbus
"""
from __future__ import annotations

import re
from dataclasses import fields
from datetime import date
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..http import Fetcher
from ..model import Item
from ..text import clean
from ..work import duration_of

_ITEM_FIELDS = {f.name for f in fields(Item)}
_ITEM_DATES = {"deadline", "opens_on"}  # workday items carry no dates; keep them out of reuse
TERMS = ["intern", "apprentice", "trainee", "graduate"]
# Titles we keep: roles for students and fresh graduates, not "Internal Auditor" or "Senior Manager".
_STUDENT_ROLE = re.compile(r"\bintern(?:s|ship)?\b|\bapprentice(?:ship)?\b|\btrainee\b|\bworking student\b|\bco-?op\b"
                           r"|\bgraduate (?:engineer|trainee|program|programme|management trai)|\btrain[ie]{1,2}nee\b|\bfresher\b"
                           r"|\bsummer (?:intern|program)|development program", re.I)
_SENIOR = re.compile(r"\b(?:senior|sr\.?|lead|manager|principal|head|director|specialist|architect|experienced)\b", re.I)


def _kind(title: str) -> str:
    if re.search(r"\bintern|working student|co-?op|summer", title, re.I):
        return "internship"
    if re.search(r"apprentic", title, re.I):
        return "apprenticeship"
    return "job"  # graduate engineer trainee and similar entry roles


def _keep(title: str) -> bool:
    return bool(_STUDENT_ROLE.search(title)) and not _SENIOR.search(title)


# Where the part about the role itself starts, after the "About the company" paragraph.
_ROLE_START = re.compile(r"(?:job description|about the role|role overview|your role|the role|what you(?:'|’)ll do|"
                         r"responsibilities|key responsibilities|job purpose|position summary|in this role)\s*:?", re.I)


def _role_part(desc: str) -> str:
    m = _ROLE_START.search(desc)
    return desc[m.end():].strip() if m and m.start() < len(desc) - 80 else desc


def _text(html: str | None) -> str:
    return clean(BeautifulSoup(html or "", "lxml").get_text(" ")) if html else ""


def _summary(*parts: str) -> str:
    s = " · ".join(p for p in parts if p)
    return s if len(s) <= 590 else s[:589].rsplit(" ", 1)[0] + "…"


# For Workday sites without a country filter: postings whose location names an Indian city.
_INDIA = re.compile(r"\bindia\b|bengaluru|bangalore|pune|hyderabad|chennai|mumbai|delhi|gurugram|gurgaon|noida|kolkata"
                    r"|ahmedabad|vadodara|coimbatore|nashik|nagpur|kochi|thiruvananthapuram|mysuru|hosur|\bIND\b", re.I)


def _find_india(facets: list[dict]) -> tuple[str, str] | None:
    """Workday facet for the country India (its id differs between facet types)."""
    for f in facets:
        stack = [(f.get("facetParameter"), v) for v in f.get("values") or []]
        while stack:
            param, v = stack.pop()
            if (v.get("descriptor") or "").strip().lower() == "india" and param and v.get("id"):
                return param, v["id"]
            stack += [(v.get("facetParameter") or param, w) for w in v.get("values") or []]
    return None


def workday(source: dict, fetch: Fetcher) -> list[Item]:
    o = source.get("scraper_options", {})
    t, n, site = o["tenant"], o.get("wd", 1), o["site"]
    host = f"https://{t}.wd{n}.myworkdayjobs.com"
    api = f"{host}/wday/cxs/{t}/{site}"
    first = fetch.json(f"{api}/jobs", {"limit": 1, "offset": 0, "searchText": "", "appliedFacets": {}})
    india = _find_india(first.get("facets") or [])
    facets = {india[0]: [india[1]]} if india else {}  # no country filter: match Indian cities instead

    found: dict[str, dict] = {}
    for term in o.get("terms", TERMS):
        for offset in range(0, 60, 20):
            d = fetch.json(f"{api}/jobs", {"limit": 20, "offset": offset, "searchText": term, "appliedFacets": facets})
            posts = d.get("jobPostings") or []
            for p in posts:
                if not india and not _INDIA.search(p.get("locationsText") or ""):
                    continue
                if p.get("externalPath") and _keep(p.get("title", "")):
                    found.setdefault(p["externalPath"], p)
            if len(posts) < 20 or (not india and offset >= 40):
                break

    known = source.get("_known") or {}  # what the last run found (India runner), by link
    items = []
    for path, p in list(found.items())[: o.get("max_jobs", 40)]:
        link = f"{host}/en-US/{site}{path}"
        if link in known:
            items.append(Item(**{k: v for k, v in known[link].items() if k in _ITEM_FIELDS and k not in _ITEM_DATES}))
            continue
        title = clean(p["title"])
        desc, place, time_type = "", p.get("locationsText") or "", ""
        try:
            info = fetch.json(f"{api}{path}").get("jobPostingInfo") or {}
            desc = _text(info.get("jobDescription"))
            place = info.get("location") or place
            time_type = info.get("timeType") or ""
        except Exception:
            pass  # the posting is still worth listing from its title
        city = re.split(r"[,(]", str(place).replace("IND - ", ""))[0].strip() or None
        items.append(Item(
            title=title,
            source_url=link,
            kind=_kind(title),
            unit=city and f"{source['org']} India",
            summary=_summary(time_type, place, _role_part(desc)),
            city=None if (not city or "location" in city.lower()) else city,
            duration=duration_of(desc),
            tags=["company", *(f"sector:{f}" for f in o.get("fields", []))],
        ))
    return items


def smartrecruiters(source: dict, fetch: Fetcher) -> list[Item]:
    o = source.get("scraper_options", {})
    co = o["company"]
    api = f"https://api.smartrecruiters.com/v1/companies/{co}/postings"
    found: dict[str, dict] = {}
    for term in o.get("terms", TERMS):
        d = fetch.json(f"{api}?country=in&limit=100&q={term}")
        for p in d.get("content") or []:
            if _keep(p.get("name", "")):
                found.setdefault(p["id"], p)
    items = []
    for pid, p in list(found.items())[: o.get("max_jobs", 40)]:
        title = clean(p["name"])
        loc = p.get("location") or {}
        desc = ""
        try:
            ad = (fetch.json(f"{api}/{pid}").get("jobAd") or {}).get("sections") or {}
            desc = " ".join(_text((ad.get(k) or {}).get("text")) for k in ("jobDescription", "qualifications"))
        except Exception:
            pass
        items.append(Item(
            title=title,
            source_url=f"https://jobs.smartrecruiters.com/{co}/{pid}",
            kind=_kind(title),
            unit=f"{source['org']} India",
            summary=_summary((p.get("typeOfEmployment") or {}).get("label", ""), loc.get("city", ""), _role_part(desc)),
            city=loc.get("city") or None,
            duration=duration_of(desc),
            tags=["company", *(f"sector:{f}" for f in o.get("fields", []))],
        ))
    return items


def successfactors(source: dict, fetch: Fetcher) -> list[Item]:
    """SAP SuccessFactors career sites (careers.<company>.com/search/?q=...), e.g. Tata Motors, Bajaj Auto.

    The search page lists jobs as `a.jobTitle-link`; each job page has the description.
    """
    o = source.get("scraper_options", {})
    base = source["url"].rstrip("/")
    found: dict[str, tuple[str, str]] = {}
    for term in o.get("terms", TERMS):
        for start in range(0, 75, 25):
            soup = fetch.soup(f"{base}/search/?q={term}&startrow={start}")
            rows = soup.select("tr.data-row") or [a.find_parent("tr") or a for a in soup.select("a.jobTitle-link")]
            for row in rows:
                a = row.select_one("a.jobTitle-link") if hasattr(row, "select_one") else None
                if not a:
                    continue
                title = clean(a.get_text(" "))
                href = urljoin(base + "/", a.get("href", ""))
                loc = row.select_one(".jobLocation")
                if _keep(title):
                    found.setdefault(href, (title, clean(loc.get_text(" ")) if loc else ""))
            if len(rows) < 25:
                break
    items = []
    for href, (title, place) in list(found.items())[: o.get("max_jobs", 40)]:
        desc = ""
        try:
            page = fetch.soup(href)
            box = page.select_one(".jobdescription") or page.select_one("[itemprop=description]")
            desc = clean(box.get_text(" ")) if box else ""
        except Exception:
            pass
        city = re.split(r"[,(]", place)[0].strip() or None
        items.append(Item(
            title=title,
            source_url=href,
            kind=_kind(title),
            unit=f"{source['org']}",
            summary=_summary(place, _role_part(desc)),
            city=city,
            duration=duration_of(desc),
            tags=["company", *(f"sector:{f}" for f in o.get("fields", []))],
        ))
    return items


def oracle(source: dict, fetch: Fetcher) -> list[Item]:
    """Oracle Recruiting Cloud career sites (<host>/hcmUI/CandidateExperience/en/sites/<site>), e.g. Honeywell.

    Options: host (e.g. ibqbjb.fa.ocs.oraclecloud.com), site (the site number, e.g. CX_1).
    """
    o = source.get("scraper_options", {})
    host, site = o["host"], o["site"]
    api = f"https://{host}/hcmRestApi/resources/latest"

    def search(term: str, loc: str = "") -> dict:
        d = fetch.json(f"{api}/recruitingCEJobRequisitions?onlyData=true&expand=requisitionList"
                       f"&finder=findReqs;siteNumber={site},facetsList=LOCATIONS,limit=50,"
                       f"keyword=\"{term}\",locationId={loc}")
        return (d.get("items") or [{}])[0]

    found: dict[str, dict] = {}
    india = ""
    for term in o.get("terms", TERMS):
        first = search(term, india)
        if not india:  # the India location id, from the first search's location facet
            india = next((str(f["Id"]) for f in first.get("locationsFacet") or [] if f.get("Name") == "India"), "")
            if india:
                first = search(term, india)
        for r in first.get("requisitionList") or []:
            where = f"{r.get('PrimaryLocation', '')} {r.get('PrimaryLocationCountry', '')}"
            if _keep(r.get("Title", "")) and (india or _INDIA.search(where)):
                found.setdefault(str(r["Id"]), r)

    items = []
    for rid, r in list(found.items())[: o.get("max_jobs", 40)]:
        title = clean(r["Title"])
        desc = ""
        try:
            d = fetch.json(f"{api}/recruitingCEJobRequisitionDetails?expand=all&onlyData=true"
                           f"&finder=ById;Id=\"{rid}\",siteNumber={site}")
            info = (d.get("items") or [{}])[0]
            desc = " ".join(_text(info.get(k)) for k in ("ExternalDescriptionStr", "ExternalQualificationsStr",
                                                         "ExternalResponsibilitiesStr"))
        except Exception:
            pass
        place = r.get("PrimaryLocation") or ""
        items.append(Item(
            title=title,
            source_url=f"https://{host}/hcmUI/CandidateExperience/en/sites/{site}/job/{rid}",
            kind=_kind(title),
            unit=f"{source['org']} India",
            summary=_summary(place, _role_part(desc) or clean(r.get("ShortDescriptionStr") or "")),
            city=re.split(r",", place)[0].strip() or None,
            duration=duration_of(desc),
            tags=["company", *(f"sector:{f}" for f in o.get("fields", []))],
        ))
    return items


def _iso(s: str | None) -> date | None:
    try:
        return date.fromisoformat(s[:10]) if s else None
    except ValueError:
        return None


def peoplestrong(source: dict, fetch: Fetcher) -> list[Item]:
    """PeopleStrong candidate portals (<company>careers.peoplestrong.com), e.g. L&T.

    The public job list ignores search words, so we page through all of it (100 a page) and keep
    student roles by title.
    """
    o = source.get("scraper_options", {})
    base = source["url"].rstrip("/")
    jobs, offset, total = [], 0, 1
    while offset < total and offset < o.get("max_list", 6000):
        d = fetch.json(f"{base}/api/cp/rest/altone/cp/jobs/v1?offset={offset}&limit=100", {})
        page = d.get("response") or []
        total = d.get("totalRecords") or 0
        jobs += page
        if not page:
            break
        offset += len(page)
    items = []
    for j in jobs:
        title = clean(j.get("jobTitle") or "")
        if not _keep(title):
            continue
        place = j.get("locationHierarchy") or ""
        items.append(Item(
            title=title,
            source_url=j.get("jobDetailUrl") or f"{base}/job/joblist",
            kind=_kind(title),
            unit=clean((j.get("organizationUnit") or "").split("-", 1)[-1]) or None,
            summary=_summary(place, f"Experience: {j['expRange']}" if j.get("expRange") else ""),
            city=re.split(r"[,(]", place)[0].strip() or None,
            deadline=_iso(j.get("jobClosureDate")),
            tags=["company", *(f"sector:{f}" for f in o.get("fields", []))],
        ))
    return items[: o.get("max_jobs", 40)]


_PH_DDO = re.compile(r"phApp\.ddo\s*=\s*(\{.*?\});\s*phApp\.", re.S)


def phenom(source: dict, fetch: Fetcher) -> list[Item]:
    """Phenom career sites (careers.<company>.com/<country>/<lang>), e.g. Maruti Suzuki.

    The search page carries its first results as JSON (phApp.ddo.eagerLoadRefineSearch).
    """
    import json
    o = source.get("scraper_options", {})
    base = source["url"].rstrip("/")
    found: dict[str, dict] = {}
    for term in o.get("terms", TERMS):
        html = fetch.get(f"{base}/search-results?keywords={term}").text
        m = _PH_DDO.search(html)
        data = json.loads(m.group(1)) if m else {}
        for j in ((data.get("eagerLoadRefineSearch") or {}).get("data") or {}).get("jobs") or []:
            if _keep(j.get("title") or "") and j.get("jobSeqNo"):
                found.setdefault(j["jobSeqNo"], j)
    items = []
    for seq, j in list(found.items())[: o.get("max_jobs", 40)]:
        title = clean(j["title"])
        place = j.get("city") or ""
        if not place and isinstance(j.get("multi_location"), list) and j["multi_location"]:
            place = str(j["multi_location"][0])
        teaser = clean(j.get("descriptionTeaser") or "")
        items.append(Item(
            title=title,
            source_url=f"{base}/job/{seq}",
            kind=_kind(title),
            unit=f"{source['org']}",
            summary=_summary(j.get("type") or "", place, teaser),
            city=re.split(r",", place)[0].strip() or None,
            duration=duration_of(teaser),
            tags=["company", *(f"sector:{f}" for f in o.get("fields", []))],
        ))
    return items
