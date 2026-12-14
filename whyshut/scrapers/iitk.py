"""IIT Kanpur SURGE: one programme page. Its own script holds `APPLICATIONS_OPEN = true|false`."""
from __future__ import annotations

import re
from urllib.parse import urljoin

from ..http import Fetcher
from ..model import Item
from ..text import find_deadline


def surge(source: dict, fetch: Fetcher) -> list[Item]:
    soup = fetch.soup(source["url"])
    state = None
    try:
        js = fetch.get(urljoin(source["url"], "js/main.js")).text
        m = re.search(r"APPLICATIONS_OPEN\s*=\s*(true|false)", js)
        if m:
            state = "open" if m.group(1) == "true" else "closed"
    except Exception:
        pass  # unknown is better than a guess

    cta = soup.find("a", attrs={"data-cta": True})
    deadline, snippet = find_deadline(" ".join(soup.get_text(" ").split()))
    return [Item(
        title="SURGE: Summer Undergraduate Research Programme at IIT Kanpur",
        source_url=source["url"],
        programme="SURGE",
        kind="internship",
        summary="Summer research programme for undergraduates at IIT Kanpur. Projects run in May-July; see the official page for topics and fees.",
        apply_url=cta["href"] if cta and state == "open" else None,
        deadline=deadline,
        deadline_text=snippet,
        source_status=state,
        tags=["summer", "research", "ug"],
    )]
