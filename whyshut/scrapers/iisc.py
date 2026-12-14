"""IISc contract/project staff table: Post | Department | Advertisement | Closing date | Status."""
from __future__ import annotations

from urllib.parse import urljoin

from ..http import Fetcher
from ..model import Item
from ..text import clean, parse_date


def project_staff_table(source: dict, fetch: Fetcher) -> list[Item]:
    soup = fetch.soup(source["url"])
    items = []
    for row in soup.select("table tr"):
        cells = row.find_all("td")
        if len(cells) < 5:
            continue
        post, dept, adv, closing, status = (clean(c.get_text(" ")) for c in cells[:5])
        if not post or status.lower() == "closed":
            continue  # don't flood the feed with history; the site says it's closed
        links = [urljoin(source["url"], a["href"]) for a in cells[2].find_all("a", href=True)]
        pdfs = [u for u in links if u.lower().endswith(".pdf")]
        apply = next((u for u in links if not u.lower().endswith(".pdf")), None)
        items.append(Item(
            title=post,
            source_url=pdfs[0] if pdfs else source["url"],
            unit=dept or None,
            deadline=parse_date(closing),
            deadline_text=closing or None,
            apply_url=apply,
            attachments=[{"url": u, "label": "Advertisement"} for u in pdfs],
            source_status="open" if status.lower() == "open" else None,
        ))
    return items
