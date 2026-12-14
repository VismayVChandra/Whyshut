"""DRDO vacancies: paginated cards with Advertisement No / Published / Start / End dates."""
from __future__ import annotations

import re
from datetime import date
from urllib.parse import urljoin

from ..http import Fetcher
from ..model import Item
from ..text import clean, is_opportunity, parse_date


def _field(text: str, label: str) -> str | None:
    m = re.search(label + r"\s*[:\-]?\s*(\S+(?:\s\S+)?)", text, re.I)
    return m.group(1) if m else None


def vacancy_cards(source: dict, fetch: Fetcher) -> list[Item]:
    pages = source.get("scraper_options", {}).get("pages", 2)
    today = date.today()
    items, seen = [], set()
    for page in range(pages):
        soup = fetch.soup(f"{source['url']}?page={page}")
        for box in soup.select("div.vacanciess-box"):
            t = box.select_one(".vacanciess-title")
            a = box.find("a", href=re.compile(r"/offerings/vacancies/(?!know-more)"))
            if not t or not a:
                continue
            title = clean(t.get_text(" "))
            href = urljoin(source["url"], a["href"]).replace("http://", "https://", 1)
            if href in seen or not is_opportunity(title):
                continue
            seen.add(href)
            text = clean(box.get_text(" "))
            end = parse_date(_field(text, "End Date"))
            if end and end < today:
                continue
            adv = re.search(r"Advertisement No\s*(.+?)\s*Published Date", text)
            lab = re.match(r"^([A-Z][A-Za-z&()\-]+(?:\s*,\s*[A-Za-z ]+)?)\s*,?\s*(?:DRDO\s+)?invites?", title)
            items.append(Item(
                title=title,
                source_url=href,
                unit=lab.group(1).strip(" ,") if lab else None,
                summary=f"Advertisement no. {adv.group(1)}" if adv else None,
                opens_on=parse_date(_field(text, "Start Date")),
                deadline=end,
                tags=["govt", "defence"],
            ))
    return items
