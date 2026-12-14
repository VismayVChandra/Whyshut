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
"""
from __future__ import annotations

import re
from datetime import date
from urllib.parse import quote, urljoin

from ..http import Fetcher
from ..model import Item
from ..text import all_dates, clean, find_deadline, is_opportunity, is_stale

_STRIP = ["script", "style", "nav", "header", "footer", "noscript", "form"]


_URL_DATE = re.compile(r"/(20\d\d)/(\d{1,2})/(\d{1,2})/")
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
    row = a.find_parent(["tr", "li"])
    if not row:
        return {}, False
    text = clean(row.get_text(" ")).replace(clean(a.get_text(" ")), " ")
    dates = all_dates(text)
    return dict(zip(row_dates, dates)), bool(re.search(r"\brolling\b", text, re.I))


def links(source: dict, fetch: Fetcher) -> list[Item]:
    opts = source.get("scraper_options", {})
    pattern = opts.get("link_pattern", "")
    need_kw = opts.get("keywords_required", True)
    row_dates = opts.get("row_dates") or []
    max_age = opts.get("max_age_days")
    today = date.today()
    soup = fetch.soup(source["url"])

    found: dict[str, Item] = {}
    for a in soup.find_all("a", href=True):
        href = safe_url(urljoin(source["url"], a["href"].strip()))
        title = clean(a.get_text(" "))
        if pattern not in href or len(title) < 12 or href in found:
            continue
        if need_kw and not is_opportunity(title):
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
                d, snippet = find_deadline(clean(main.get_text(" ")))
                if d:
                    item.deadline, item.deadline_text = d, snippet
            except Exception:
                pass  # the listing is still useful without detail
        if item.deadline and item.deadline < today:
            continue
        items.append(item)
    return items


def programme_page(source: dict, fetch: Fetcher) -> list[Item]:
    """A page describing a standing programme (e.g. ISRO's internship scheme).

    Yields one listing. Status is 'unknown' unless a deadline is printed on the page:
    a rolling scheme isn't "open" in any way we can verify.
    """
    opts = source.get("scraper_options", {})
    soup = fetch.soup(source["url"])
    text = _main_text(soup)
    deadline, snippet = find_deadline(text)
    return [Item(
        title=opts.get("title") or source.get("programme") or source["org"],
        source_url=source["url"],
        programme=source.get("programme"),
        summary=opts.get("summary"),
        deadline=deadline,
        deadline_text=snippet,
        tags=opts.get("tags", []),
    )]
