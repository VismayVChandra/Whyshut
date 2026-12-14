# Source research notes (Wave 0)

Checked on **2026-12-14** with a plain scripted HTTP GET from this machine. Full details are in
[`sources/sources.yaml`](../sources/sources.yaml). Rerun the check with `python scripts/check_sources.py`.

## Summary

| Priority | Count | Meaning |
|---|---|---|
| 1 | 11 | Wave 1 pilot. All reachable. |
| 2 | 7 | Add in Wave 1 if time allows. Includes some blocked but high-value sources. |
| 3 | 8 | Backlog: need a better URL, or currently unreachable. |

## Pilot sources (priority 1)

| Source | What it gives | Format |
|---|---|---|
| ISRO internship schemes | Scheme rules (UG/PG/PhD, ≤45 days, min 60%) | HTML |
| ISRO internship page | Application entry point | HTML |
| ISRO careers | Centre-wise recruitment links | HTML |
| DRDO vacancies | Lab-wise JRF, apprentice and walk-in posts | HTML + PDF |
| BARC student corner | Student programmes | HTML + PDF |
| IIT Kanpur SURGE | Summer UG research | HTML (has an open/closed marker) |
| IIT Madras summer fellowship | Summer fellowship announcement | HTML |
| IIT Madras project positions | Project / JRF roles | HTML |
| IIT Delhi Jobs@IITD | Project and staff roles | HTML + PDF |
| IISc contract/project staff | High volume of project roles | HTML + PDF |
| JNCASR announcements | SRFP and NE-SRFP 2027 (open as of 2026-12-14), project roles | HTML |

## What we learned

1. **Several of the most valuable sources block scripts.** IAS-INSA-NASI SRFP, IIT Gandhinagar SRIP and
   NITI Aayog return 403. Plan: try Playwright, and fall back to manual tracking (a person checks weekly and
   adds entries with `extraction.method = "manual"`).
2. **Some sites time out**: IIT Bombay, the IIT Madras SFP portal, IIT Roorkee SPARK, IISER Pune and IUCAA.
   This could be a temporary or network problem, so recheck from another network before giving up.
3. **URLs change every year** for seasonal programmes (e.g. `summer-fellowship-2026`). Scrapers should
   start from a stable listing page and find the current year's link, not hard-code it.
4. **PDFs are common** (DRDO, BARC, IISc, IIT Delhi), so PDF text extraction is needed earlier than we planned. Pull it into Wave 1 for these sources.
5. **Seasonality matters.** Many summer programmes open from Nov to Feb, and JNCASR's is open right now.
   Launching Wave 1 by mid-January catches the peak season.

## Wave 1 update (2026-12-14)

Building the scrapers changed the pilot:
- **Automated now (7):** ISRO internship scheme, ISRO opportunities table (`ViewAllOpportunities.html`),
  DRDO vacancies, IIT Kanpur SURGE, IIT Madras announcements, IISc project staff, JNCASR announcements.
- **Moved to priority 2:** IIT Madras project positions and IIT Delhi project positions are JavaScript apps
  (IC&SR portal, IRD portal), so they need Playwright. The ISRO internship page is only a directory of centre pages.
  BARC's student corner currently lists no openings.
- Many announcement pages have **no deadline** and just link to an application portal. The feed says
  "Deadline not listed" instead of guessing.

## Internship sources (added 2026-12-14)

Internships went from 3 to 16 live listings. New automated sources:
- **Programme pages** (`programme_page` scraper): LPSC (ISRO), IIST, IIT Bombay Research Internship, IIT Bhubaneswar
  summer and winter, IUCAA Vacation Students' Programme, IIA Visiting Students, TIFR-CAM summer programme,
  IISER Kolkata summer research. PRL's summer internship page now uses the same rules.
- **Announcement list**: NIT Karnataka (Surathkal) homepage, which includes student internships and project interns.

How a programme page is read:
| The page says | Whyshut shows |
|---|---|
| "will not be conducted" / "suspended" | nothing (IISER Kolkata 2026, TIFR-Mumbai VSRP) |
| a future window, "available from 16 Feb – 15 Mar 2027" | **Opens 16 Feb**, plus a calendar reminder on the opening day (LPSC) |
| a deadline still ahead | normal "Apply by" listing |
| only last cycle's dates | **Next cycle**: "Last cycle closed on 6 Apr 2026. Watch for the next call." (IUCAA, IIT Bombay…) |
| no dates (year-round) | listed with "Deadline not listed" (IIST, IIA) |

Tried but not usable on 2026-12-14: NRSC (internship page 404), SAC (no internship page found), URSC/ISAC and SDSC
(DNS failures), VSSC and IIRS (403), IIT Roorkee SPARK (expired SSL certificate), IISER Bhopal (content not in the HTML),
ICTS (JavaScript only), TIFR-Hyderabad and NCRA (404), IMSc (403), HRI and ARIES (SSL errors).
**Next to try:** IISER Pune/Mohali/Berhampur/Tirupati, IIT Indore/Patna/Ropar/Mandi, NIT Warangal/Calicut, CSIR labs, NCBS,
and the IAS-INSA-NASI fellowship via `manual.yaml` when its call opens (usually Nov–Dec).

## Still to find
- TIFR VSRP page (vsrp.tifr.res.in timed out)
- IIT Bombay research internship page
- IISER TVM, RRI and IUCAA student programme pages
- NIT and CSIR lab pages (backlog for Wave 3)
