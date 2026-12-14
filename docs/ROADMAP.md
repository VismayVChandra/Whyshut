# Whyshut: vision and roadmap

## Vision

**No student should miss an opportunity just because it was posted somewhere nobody looks.**

Whyshut is one place that finds internships, research fellowships and jobs that never reach the
big job platforms: openings at IITs, ISRO, DRDO, IISc and other institutes and labs. It turns their
scattered notices and PDFs into one clean feed you can search, and sends you an alert before the deadline passes.

**Principles:** coverage over polish · trust (always link the official source, never invent) ·
deadlines first · light-touch scraping · student-built, free core feed.

## Waves

### Wave 0: Foundations ✅ (in progress)
- [x] Source catalogue with reachability check: `sources/sources.yaml`
- [x] Listing schema: `schema/listing.schema.json`
- [x] Tech stack proposal: `docs/decisions/0001-tech-stack.md`
- [x] Repo skeleton and validation script
- [ ] Team agrees on the schema and stack
- [ ] Assign source owners
- [ ] Find the missing URLs: TIFR VSRP, IIT Bombay research internships, IISER TVM, RRI

**Done when:** the source list and schema are agreed by the team.

### Wave 1: The first feed (2–3 weeks)
Scrapers for the priority-1 sources, running on a schedule (twice a day), with de-duplication. A website sorted by deadline, with search and filters and "new" / "closing soon" labels.
**Done when:** friends use it instead of checking the sites themselves.

### Wave 2: Never miss a deadline (about 2 weeks)
A Telegram channel and bot, a weekly email digest, personal filters, and reminders 7 days and 1 day before a deadline.
**Done when:** people subscribe and stay subscribed.

### Wave 3: Smarter and wider (3–4 weeks)
Text extraction from PDFs (with OCR where needed), AI extraction into the schema, 50+ sources, alerts when a scraper breaks, and an admin review queue.
**Done when:** adding a new source takes minutes and listing details are accurate.

### Wave 4: Community (ongoing)
Openings submitted by users and checked by moderators, saved listings and an application tracker, tips from past interns, campus ambassadors.

### Wave 5: Jobs and growth (later)
Off-platform jobs, an app for mobile, a public API for placement cells, and a sustainable model.
