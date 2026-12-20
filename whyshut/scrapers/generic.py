"""Reusable scrapers driven by options in sources.yaml.

generic_links options
  link_pattern: substring the href must contain (e.g. "/announcements/")
  follow:       open each matching link to look for a deadline and PDFs (default true)
  max_follow:   cap on detail pages opened per run (default 12)
  keywords_required: if false, keep every matching link, not just ones that look like openings
  row_dates:    names for the dates printed in the link's table row, in order,
                e.g. [published, deadline]. Posts whose deadline has passed are skipped.
  max_age_days: skip posts older than this (by published date) that have no deadline
  url_date:     read the published date from a /YYYY/MM/DD/ part of the link
  title_must:   words of which the link text must contain one, e.g. [apprentic, intern] on a page that
                mostly lists senior hiring
  title_from_row: when links only say "Read more", name the post from the longest cell of its table row
"""
from __future__ import annotations

import re
from datetime import date
from urllib.parse import quote, urljoin

from ..http import Fetcher
from ..model import Item
from ..work import duration_of
from ..text import (NOT_RUNNING, all_dates, clean, find_deadline, find_deadlines, find_window, is_opportunity,
                    is_stale, parse_date)

_STRIP = ["script", "style", "nav", "header", "footer", "noscript", "form"]


_URL_DATE = re.compile(r"/(20\d\d)/(\d{1,2})/(\d{1,2})/")
_LEADING_DATE = re.compile(r"^(?:[A-Z][a-z]{2,8}\.?\s+\d{1,2},?\s+\d{4}|\d{1,2}[./-]\d{1,2}[./-]\d{4})\s+")
_APPLY_TEXT = re.compile(r"click here|apply|application (?:link|form|portal)|register|refer the link|read more", re.I)


def _main(soup):
    for t in soup(_STRIP):
        t.decompose()
    return soup.find("main") or soup.find(id="main-content") or soup.find("article") or soup.body or soup


def _main_text(soup) -> str:
    return clean(_main(soup).get_text(" "))


def _apply_link(main, base: str) -> str | None:
    for a in main.find_all("a", href=True):
        href = urljoin(base, a["href"].strip())
        if href.startswith("http") and _APPLY_TEXT.search(a.get_text(" ")) and not href.lower().endswith((".pdf", ".docx", ".doc")):
            return href
    return None


def _pdfs(soup, base: str, limit: int = 3) -> list[dict]:
    out, seen = [], set()
    for a in soup.find_all("a", href=True):
        href = urljoin(base, a["href"])
        if href.lower().split("?")[0].endswith(".pdf") and href not in seen:
            seen.add(href)
            out.append({"url": href, "label": clean(a.get_text(" "))[:80] or None})
        if len(out) >= limit:
            break
    return out


def safe_url(href: str) -> str:
    """Percent-encode spaces and other unsafe characters, without double-encoding %XX."""
    return quote(href, safe=":/?#[]@!$&'()*+,;=%~-._")


def _row_info(a, row_dates: list[str]) -> tuple[dict[str, date], bool]:
    """Dates printed in the link's table row / list item, e.g. 'posted 11-12-2026 ... last date 31-12-2026'.

    row_dates names the dates in the order they appear, e.g. ["published", "deadline"].
    Returns ({name: date}, rolling) where rolling means the row says 'Rolling'.
    """
    link_text = clean(a.get_text(" "))
    row = a.find_parent(["tr", "li"])
    if not row:
        # No table row / list item: use the smallest enclosing block that carries a date,
        # as long as it's small enough to be about this one link.
        p = a.parent
        for _ in range(3):
            if p is None:
                break
            t = clean(p.get_text(" "))
            if len(t) < 400 and all_dates(t.replace(link_text, " ")):
                row = p
                break
            p = p.parent
    if not row:
        return {}, False
    text = clean(row.get_text(" ")).replace(link_text, " ")
    dates = all_dates(text)
    return dict(zip(row_dates, dates)), bool(re.search(r"\brolling\b", text, re.I))


def links(source: dict, fetch: Fetcher) -> list[Item]:
    opts = source.get("scraper_options", {})
    pattern = opts.get("link_pattern", "")
    need_kw = opts.get("keywords_required", True)
    row_dates = opts.get("row_dates") or []
    max_age = opts.get("max_age_days")
    must = re.compile("|".join(map(re.escape, opts["title_must"])), re.I) if opts.get("title_must") else None
    today = date.today()
    soup = fetch.soup(source["url"])

    found: dict[str, Item] = {}
    for a in soup.find_all("a", href=True):
        href = safe_url(urljoin(source["url"], a["href"].strip()))
        title = clean(a.get_text(" "))
        if opts.get("title_from_row") and (tr := a.find_parent("tr")):
            cells = [clean(td.get_text(" ")) for td in tr.find_all("td", recursive=False)]
            title = max(cells, key=len, default=title) if cells else title
        # Some lists put the posting date inside the link: "Dec 10, 2026 Post-Doctoral Fellowship ..."
        lead = _LEADING_DATE.match(title)
        lead_date = parse_date(lead.group(0)) if lead else None
        if lead:
            title = title[lead.end():].strip()
        if pattern not in href or len(title) < 12 or href in found:
            continue
        if need_kw and not is_opportunity(title):
            continue
        if must and not must.search(title):
            continue
        if is_stale(title, today):
            continue
        item = Item(title=title, source_url=href)
        if row_dates:
            info, rolling = _row_info(a, row_dates)
            item.deadline = info.get("deadline")
            item.opens_on = info.get("published")
            if rolling and not item.deadline:
                item.deadline_text = "Rolling: open until filled"
            if item.deadline and item.deadline < today:
                continue  # the row itself says it's over
        if lead_date and not item.opens_on:
            item.opens_on = lead_date
        if opts.get("url_date") and not item.opens_on:
            m = _URL_DATE.search(href)
            if m:
                try:
                    item.opens_on = date(*map(int, m.groups()))
                except ValueError:
                    pass
        if max_age and not item.deadline and item.opens_on and (today - item.opens_on).days > max_age:
            continue  # old post with no deadline: almost certainly finished
        found[href] = item

    items = []
    max_follow = opts.get("max_follow", 12)
    for i, (href, item) in enumerate(found.items()):
        if item.deadline:
            items.append(item)
            continue
        if opts.get("follow", True) and i < max_follow and not href.lower().endswith(".pdf"):
            try:
                main = _main(fetch.soup(href))
                item.attachments = _pdfs(main, href)
                item.apply_url = _apply_link(main, href)
                page = clean(main.get_text(" "))
                item.duration = duration_of(page)
                d, snippet = find_deadline(page)
                if d:
                    item.deadline, item.deadline_text = d, snippet
            except Exception:
                pass  # the listing is still useful without detail
        if item.deadline and item.deadline < today:
            continue
        items.append(item)
    return items


_SEASON_NAMES = {"Jan": "January", "Feb": "February", "Mar": "March", "Apr": "April", "May": "May", "Jun": "June",
                 "Jul": "July", "Aug": "August", "Sep": "September", "Oct": "October", "Nov": "November", "Dec": "December"}


def programme_page(source: dict, fetch: Fetcher) -> list[Item]:
    """A page describing a recurring programme (summer internship, visiting students...).

    Yields at most one listing, depending on what the page says:
    - "will not be conducted" / "suspended"        -> nothing
    - a future application window ("from X - Y")    -> upcoming, with opens_on and deadline
    - a deadline that hasn't passed                 -> open / closing soon
    - only past deadlines (last cycle's page)       -> listed without a deadline, saying when the
                                                       last cycle closed, so students know to watch it
    - no dates at all (rolling / year-round)        -> listed with status unknown
    """
    opts = source.get("scraper_options", {})
    soup = fetch.soup(source["url"])
    text = _main_text(soup)
    if NOT_RUNNING.search(text):
        return []
    today = date.today()
    item = Item(
        title=opts.get("title") or source.get("programme") or source["org"],
        source_url=source["url"],
        programme=source.get("programme"),
        summary=opts.get("summary"),
        kind=opts.get("kind"),
        tags=list(opts.get("tags", [])),
    )
    item.duration = duration_of(text)
    opens, closes = find_window(text)
    deadlines = find_deadlines(text)
    future = sorted((d, s) for d, s in deadlines if d >= today)
    if closes and closes >= today:
        item.opens_on, item.deadline = opens, closes
        item.deadline_text = "Application window published on the official page"
    elif future:
        item.deadline, item.deadline_text = future[0]
    elif deadlines or closes:
        # Last cycle: the first deadline the page gives for its latest year (later ones are
        # usually secondary, e.g. "referee letters by ...").
        dates = [d for d, _ in deadlines] + ([closes] if closes else [])
        latest_year = max(d.year for d in dates)
        last = next(d for d in dates if d.year == latest_year)
        season = source.get("season") or []
        when = (f" The call usually comes out around {_SEASON_NAMES.get(season[0], season[0])}." if season else "")
        item.deadline_text = f"Last cycle closed on {last.strftime('%d %b %Y')}. Watch for the next call.{when}"
        item.tags.append("next-cycle")
    return [item]
