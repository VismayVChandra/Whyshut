"""Find deadlines inside PDF advertisements.

Only for listings that have no deadline yet. Each PDF is downloaded once: results are cached
in state/pdf_cache.json by URL, so twice-daily runs don't keep re-downloading the same files.
A date found this way is marked needs_review, because a PDF can mention several dates.

Scanned PDFs (images, no text layer) are recorded as no_text; OCR is a later step.
"""
from __future__ import annotations

import io
import json
import logging
import re
from datetime import date, datetime
from pathlib import Path

import pdfplumber

logging.getLogger("pdfminer").setLevel(logging.ERROR)  # font warnings are noise for us
_PRIVATE_USE = re.compile("[\ue000-\uf8ff]")

from .http import Fetcher
from .model import Item
from .text import clean, find_deadline
from .work import duration_of

MAX_BYTES = 8 * 1024 * 1024
MAX_PAGES = 4
MAX_NEW_PER_RUN = 80  # stay polite: at most this many new PDF downloads per run (later runs use the cache)


class PdfReader:
    def __init__(self, cache_path: Path):
        self.path = cache_path
        self.cache: dict[str, dict] = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
        self.downloads = 0
        self.used: set[str] = set()

    def _read(self, fetch: Fetcher, url: str) -> dict:
        rec = self.cache.get(url)
        # Entries cached before durations were read have no "duration" key: read those PDFs once more.
        if rec is not None and ("duration" in rec or rec.get("error") or rec.get("no_text")):
            return rec
        if self.downloads >= MAX_NEW_PER_RUN:
            return {}
        self.downloads += 1
        rec: dict = {"checked": datetime.now().date().isoformat()}
        try:
            r = fetch.get(url)
            if len(r.content) > MAX_BYTES:
                rec["error"] = "too large"
            else:
                with pdfplumber.open(io.BytesIO(r.content)) as pdf:
                    text = clean(_PRIVATE_USE.sub("", " ".join((p.extract_text() or "") for p in pdf.pages[:MAX_PAGES])))
                if len(text) < 40:
                    rec["no_text"] = True
                else:
                    d, snippet = find_deadline(text)
                    rec["deadline"] = d.isoformat() if d else None
                    rec["snippet"] = snippet
                    rec["duration"] = duration_of(text)
        except Exception as e:
            rec["error"] = f"{type(e).__name__}"[:80]
        self.cache[url] = rec
        return rec

    def enrich(self, items: list[Item], fetch: Fetcher) -> int:
        """Fill missing deadlines and durations from PDFs. Returns how many items got a deadline."""
        filled = 0
        for it in items:
            if it.deadline and it.duration:
                continue
            urls = [a["url"] for a in it.attachments]
            if it.source_url.lower().split("?")[0].endswith(".pdf"):
                urls.insert(0, it.source_url)
            for url in urls[:2]:
                self.used.add(url)
                rec = self._read(fetch, url)
                if not it.duration and rec.get("duration"):
                    it.duration = rec["duration"]
                if it.deadline:
                    continue
                if rec.get("deadline"):
                    it.deadline = date.fromisoformat(rec["deadline"])
                    it.deadline_text = f"Read from the PDF: “{rec.get('snippet', '')}”"
                    it.needs_review = True
                    filled += 1
                    break
        return filled

    def save(self) -> None:
        # Keep the cache small: only PDFs still referenced by current listings.
        keep = {u: v for u, v in self.cache.items() if u in self.used}
        self.path.parent.mkdir(exist_ok=True)
        self.path.write_text(json.dumps(keep, indent=1, sort_keys=True) + "\n", encoding="utf-8")
