"""A polite HTTP client: one shared session, a clear user agent, timeouts, one retry."""
from __future__ import annotations

import time

import httpx
from bs4 import BeautifulSoup

USER_AGENT = (
    "Mozilla/5.0 (compatible; WhyshutBot/0.1; student project that lists public "
    "internship notices and links back to the source)"
)


class Fetcher:
    def __init__(self, delay: float = 1.0, timeout: float = 30.0):
        self.delay = delay
        self.client = httpx.Client(
            headers={"User-Agent": USER_AGENT, "Accept-Language": "en"},
            timeout=timeout,
            follow_redirects=True,
        )
        self._last = 0.0

    def get(self, url: str) -> httpx.Response:
        last_error: Exception | None = None
        for attempt in range(2):
            wait = self.delay - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            try:
                r = self.client.get(url)
                r.raise_for_status()
                return r
            except (httpx.TransportError, httpx.HTTPStatusError) as e:
                last_error = e
                if isinstance(e, httpx.HTTPStatusError) and e.response.status_code < 500:
                    break  # 4xx won't fix itself on retry
                time.sleep(3)
        assert last_error is not None
        raise last_error

    def json(self, url: str, payload: dict | None = None):
        """GET (or POST, when a payload is given) a public JSON endpoint."""
        wait = self.delay - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()
        r = self.client.post(url, json=payload) if payload is not None else self.client.get(url)
        if r.status_code == 429:
            # "Too many requests": do as asked and wait (Retry-After, at most 90 s), then try once more.
            try:
                pause = min(float(r.headers.get("Retry-After", 45)), 90)
            except ValueError:
                pause = 45
            time.sleep(pause)
            self._last = time.monotonic()
            r = self.client.post(url, json=payload) if payload is not None else self.client.get(url)
        r.raise_for_status()
        return r.json()

    def soup(self, url: str) -> BeautifulSoup:
        return BeautifulSoup(self.get(url).text, "lxml")

    def close(self) -> None:
        self.client.close()
