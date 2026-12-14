# 0001: Tech stack for Waves 1–2

- **Status:** Proposed (needs team agreement)
- **Date:** 2026-12-14

## Context

- Small student team, no budget, and we need to ship the Wave 1 feed in 2–3 weeks.
- The work is mostly scheduled scraping, plus a read-only website and alerts.
- Reachability check on 2026-12-14: of the 26 sources catalogued, 18 respond to a plain
  scripted request, 4 return **403** (IAS-INSA-NASI, IIT Gandhinagar SRIP, NITI Aayog, IIRS) and 4 **time out**
  (IIT Bombay, IIT Roorkee SPARK, IISER Pune, IUCAA). The IIT Madras SFP portal also timed out. Several of the
  blocked ones are among the most valuable sources.
- Many notices are PDFs.

## Decision

**A pipeline with no servers: GitHub Actions runs the scrapers, the data lives as JSON in the repo, and a static site reads it.**

| Part | Choice | Why |
|---|---|---|
| Scrapers | **Python 3.12+** with `httpx`, `selectolax`/`BeautifulSoup`, `pdfplumber` | Best scraping and PDF libraries; easy for beginners |
| Blocked or JS sites | **Playwright** (headless Chromium), only where needed | Handles 403s and JS apps; use it only per source because it's slow |
| Scheduling | **GitHub Actions cron**, twice a day | Free, nothing to host, logs for every run |
| Storage (Wave 1) | `data/listings.json` committed by the workflow | Zero cost and every change is a reviewable diff |
| Storage (Wave 3+) | Move to **Supabase Postgres** or SQLite once we have user accounts | Not needed until alerts are personalised |
| Website | **Astro** static site (or plain HTML + JS), deployed on **Vercel** or **GitHub Pages** | Fast, free, reads the JSON at build time |
| Alerts (Wave 2) | **Telegram bot** (`python-telegram-bot`) posting from the same workflow | Students already use Telegram; no app store |
| AI extraction (Wave 3) | Claude API to turn notice text and PDFs into the schema | Only for messy sources; output marked `extraction.method = "llm"` |

## Ground rules for scrapers

1. Request each source at most twice a day, with a clear user agent and a timeout.
2. Respect `robots.txt`. If a site blocks us, don't try to get around it aggressively; switch to manual tracking.
3. Always store and show `source_url`. Whyshut points people to the source and never replaces it.
4. Never invent a value. A field we can't find is `null`.

## Alternatives considered

- **Node/TypeScript scrapers:** fine, but Python's PDF tools are stronger.
- **A hosted backend from day one (Firebase/Supabase):** more to set up, and Wave 1 doesn't need it.
- **A mobile app first:** slower to ship, and Telegram already covers notifications.

## Open questions for the team

- Astro or plain HTML for the site? It depends on who builds the frontend.
- Who owns which sources? Each person takes 3–5 for Wave 1.
