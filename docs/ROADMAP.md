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

### Wave 1: The first feed 🚧 (started 2026-12-14)
- [x] Pipeline: polite fetcher, listing model, merge rules (first/last seen, safe closing), schema validation
- [x] 7 automated sources: ISRO scheme + opportunities table, DRDO vacancies, IIT Kanpur SURGE, IIT Madras announcements, IISc project staff, JNCASR announcements
- [x] Website: feed sorted by deadline, search, type and organisation filters, "closing soon" / "new" labels, filters you can share in the URL
- [x] GitHub Actions: scrape twice a day, commit the data, deploy to Pages
- [ ] Push to GitHub and turn on Pages
- [ ] Playwright for JS portals: IIT Madras IC&SR careers, IIT Delhi IRD, IIT Hyderabad
- [ ] Manual entries for blocked sources (IAS-INSA-NASI SRFP, IIT Gandhinagar SRIP, NITI Aayog)
- [ ] Read deadlines from PDFs (DRDO, IISc advertisements)

First run: 23 listings, 21 still live, 7/7 sources OK.
**Done when:** friends use it instead of checking the sites themselves.

### Wave 2: Never miss a deadline 🚧 (started 2026-12-14)
Decision: start with the web app and calendar. They cost nothing, need no sign-up and collect no personal data.
Other platforms come later (see the comparison below).
- [x] Calendar subscription: `site/feeds/*.ics` for all deadlines, each type and each organisation.
  Works with Google, Apple and Outlook, refreshes by itself, and has reminders 3 days before and on the last day (Apple/Outlook)
- [x] "Get deadline reminders" panel: Google Calendar link, Apple/Outlook link, copy the link, a one-time download, and a how-to for Google notifications
- [x] "Closing in the next 7 days" strip
- [x] "New since your last visit" (stored in the browser only)
- [x] Save openings with ☆, a Saved view, and the saved deadlines as a one-time .ics download
- [x] Filters remembered between visits
- [ ] Put the site online (calendar subscriptions only work on a public URL)
- [ ] Later: Telegram channel (draft on the `telegram-alerts` branch), weekly email digest, WhatsApp digest forwarded by hand to club groups

**Done when:** people subscribe to the calendar and come back.

#### Alert channels compared (decided 2026-12-14)
| Channel | Cost | Reaches people unprompted | Notes |
|---|---|---|---|
| Web app + calendar | Free | Yes, through calendar reminders | Chosen for now. Google refreshes every 12–24h; users switch on notifications once |
| Telegram | Free | Yes, instantly | Next. Not every student uses it |
| Email | Free tier | Yes, but often ignored | Good for a weekly digest; needs a sending service and a subscriber list |
| WhatsApp | Paid (Business API) | Yes, highly visible | Needs Meta approval; use digests forwarded by hand for now |

### Wave 3: Smarter and wider 🚧 (free parts started 2026-12-14)
- [x] Alerts when a scraper breaks: a source failing 2 runs in a row, or finding nothing for 7 days (weekly sources) /
  35 days (monthly) after finding openings before, opens a GitHub issue labelled `scraper-broken`. The issue closes by itself once the source recovers.
- [x] Deadlines read from PDF advertisements (cached, so each PDF is downloaded once), marked "please double-check" on the site
- [x] Public JSON feeds instead of a browser for JavaScript portals: IIT Madras IC&SR (11 openings), IIT Delhi IRD (16)
- [x] Manual entries: `sources/manual.yaml`, edited through a pull request, checked by `check.yml`, reviewed by a member;
  plus a "Suggest an opening" GitHub issue form
- [x] 6 new sources with no new code (IIT Hyderabad, IIT Guwahati, NIT Trichy, IISER TVM, PRL notices, PRL summer
  internship), thanks to new reusable options: `row_dates`, `max_age_days`, `url_date`
- [ ] Get to 50 sources (currently 17 automated)
- [ ] OCR for scanned PDFs
- [ ] AI extraction of eligibility/stipend (paid, optional: decide later)

Not doing: getting around sites that block scripts (IAS-INSA-NASI, IIT Gandhinagar, NITI Aayog, VSSC).
Those go in `manual.yaml` instead.

First run with the Wave 3 sources: 64 live openings from 12 organisations, 15/15 sources OK.
**Done when:** adding a new source takes minutes and listing details are accurate.

### Wave 4: Community (ongoing)
Openings submitted by users and checked by moderators, saved listings and an application tracker, tips from past interns, campus ambassadors.

### Wave 5: Jobs and growth (later)
Off-platform jobs, an app for mobile, a public API for placement cells, and a sustainable model.
