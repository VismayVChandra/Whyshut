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

## Still to find
- TIFR VSRP page (vsrp.tifr.res.in timed out)
- IIT Bombay research internship page
- IISER TVM, RRI and IUCAA student programme pages
- NIT and CSIR lab pages (backlog for Wave 3)
