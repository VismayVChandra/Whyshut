# Whyshut

**Internships and jobs that never reach the job platforms: IITs, ISRO, DRDO, IISc and more, all in one feed.**

Many of the best opportunities for students are posted only on institute websites, often as a notice
or a PDF. Whyshut watches those pages, turns the notices into clean listings, and alerts you before the deadline.

> Status: **Wave 0 (foundations)**. See [docs/ROADMAP.md](docs/ROADMAP.md).

## Repo layout

```
sources/sources.yaml          every page we watch, with priority and reachability
schema/listing.schema.json    the shape of one listing (JSON Schema 2020-12)
schema/example-listing.json   an example that validates against the schema
docs/ROADMAP.md               vision and waves
docs/sources.md               source research notes and findings
docs/decisions/               architecture decisions (0001: tech stack)
scripts/validate.py           checks sources.yaml and the schema
scripts/check_sources.py      reruns the reachability check
```

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/validate.py
```

## Rules we follow
- Always link the official source, and never invent details.
- Scrape politely: at most twice a day, with a timeout, respecting `robots.txt`.
- If a site blocks us, track it manually instead of fighting the block.
