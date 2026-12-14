"""ISRO 'View All Opportunities' table: Location | Post | Adv No | Opening | Last date | More details."""
from __future__ import annotations

import re
from datetime import date, timedelta
from urllib.parse import urljoin

from ..http import Fetcher
from ..model import Item
from ..text import clean, is_opportunity, parse_date

# The table keeps years of history. Skip rows that are clearly finished.
MAX_AGE_WITHOUT_DEADLINE = timedelta(days=60)


def opportunities_table(source: dict, fetch: Fetcher) -> list[Item]:
    soup = fetch.soup(source["url"])
    today = date.today()
    items = []
    for row in soup.select("table tr"):
        cell = {c: row.select_one(f"td.{c}") for c in ("location", "post", "advNo", "openDate", "closeDate", "moreDetails")}
        if not cell["post"]:
            continue
        title = clean(cell["post"].get_text(" "))
        if not title or not is_opportunity(title + " recruitment"):
            continue
        opens = parse_date(cell["openDate"].get_text(" ")) if cell["openDate"] else None
        closes = parse_date(cell["closeDate"].get_text(" ")) if cell["closeDate"] else None
        if closes and closes < today:
            continue
        if not closes and (not opens or today - opens > MAX_AGE_WITHOUT_DEADLINE):
            continue

        detail = source["url"]
        btn = cell["moreDetails"].find(["button", "a"]) if cell["moreDetails"] else None
        if btn:
            m = re.search(r"href\s*=\s*'([^']+)'", btn.get("onclick", "")) or (
                re.match(r"(.+)", btn.get("href", "")) if btn.get("href") else None)
            if m:
                detail = urljoin(source["url"], m.group(1))

        adv = clean(cell["advNo"].get_text(" ")) if cell["advNo"] else ""
        items.append(Item(
            title=title,
            source_url=detail,
            unit=clean(cell["location"].get_text(" ")) if cell["location"] else None,
            summary=f"Advertisement no. {adv}" if adv else None,
            opens_on=opens,
            deadline=closes,
            tags=["govt"],
        ))
    return items
