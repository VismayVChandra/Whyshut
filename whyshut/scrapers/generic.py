"""Reusable scrapers driven by options in sources.yaml.

generic_links options
  link_pattern: substring the href must contain (e.g. "/announcements/")
  follow:       open each matching link to look for a deadline and PDFs (default true)
  max_follow:   cap on detail pages opened per run (default 12)
  keywords_required: if false, keep every matching link, not just ones that look like openings
"""
from __future__ import annotations

import re
from datetime import date
from urllib.parse import urljoin

from ..http import Fetcher
from ..model import Item
from ..text import clean, find_deadline, is_opportunity, is_stale

_STRIP = ["script", "style", "nav", "header", "footer", "noscript", "form"]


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


def links(source: dict, fetch: Fetcher) -> list[Item]:
    opts = source.get("scraper_options", {})
    pattern = opts.get("link_pattern", "")
    need_kw = opts.get("keywords_required", True)
    soup = fetch.soup(source["url"])

    found: dict[str, str] = {}
    for a in soup.find_all("a", href=True):
        href = urljoin(source["url"], a["href"].strip())
        title = clean(a.get_text(" "))
        if pattern not in href or len(title) < 12 or href in found:
            continue
        if need_kw and not is_opportunity(title):
            continue
        if is_stale(title, date.today()):
            continue
        found[href] = title

    items = []
    max_follow = opts.get("max_follow", 12)
    for i, (href, title) in enumerate(found.items()):
        item = Item(title=title, source_url=href)
        if opts.get("follow", True) and i < max_follow and not href.lower().endswith(".pdf"):
            try:
                main = _main(fetch.soup(href))
                item.attachments = _pdfs(main, href)
                item.apply_url = _apply_link(main, href)
                item.deadline, item.deadline_text = find_deadline(clean(main.get_text(" ")))
            except Exception:
                pass  # the listing is still useful without detail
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
