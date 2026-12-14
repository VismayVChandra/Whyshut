# Contributing to Whyshut

Whyshut is run by students, for students. There are four ways to help. None of them needs coding except the last.

## 1. Suggest an opening we missed (2 minutes)
**Issues → New issue → Suggest an opening.** Link the official notice. A volunteer checks it and adds it.

## 2. Share a tip from your internship (3 minutes)
**Issues → New issue → Share a tip.** A few sentences about what helped, what to prepare, and how selection went.
No contact details and nothing about named people. A volunteer reviews it before it appears on the site.

## 3. Be a campus ambassador (about 15 minutes a week)
**Issues → New issue → Become a campus ambassador.** Ambassadors:
- **look after a few sources**, usually their own institute and nearby labs. Your GitHub handle goes in the
  `owner:` field of those sources in `sources/sources.yaml`, so "scraper broken" issues can be assigned to you;
- **add openings our scrapers can't reach** to [`sources/manual.yaml`](sources/manual.yaml), always from the official page;
- **review** pull requests that add openings or tips.

### Adding an opening or a tip (in the browser, no setup)
1. Open [`sources/manual.yaml`](sources/manual.yaml) or [`community/tips.yaml`](community/tips.yaml) on GitHub
   and click the ✏️ pencil.
2. Copy the example at the top of the file and fill it in.
3. Choose **Create a new branch and start a pull request**.
4. Wait for the **Check changes** tick ✅. If it fails, the log says exactly what to fix.
5. Another member reviews it and merges it. The site updates within a few minutes.

### Reviewing a pull request: the checklist
- [ ] The link is the **official** page (an institute or government site), not a forwarded image or a social post.
- [ ] Every fact (deadline, eligibility, stipend) is on that page. Anything not stated is left out.
- [ ] Tips: no contact details, no claims about named people, no "guaranteed selection" or paid-service promotion.
  Light editing for length and clarity is fine.
- [ ] `added_by` and `checked_on` are filled in.

## 4. Fix or add a scraper (Python)
See [README.md](README.md) → "Adding a source". The short version:
```powershell
python -m venv .venv; .venv\Scripts\Activate.ps1; pip install -r requirements-dev.txt
python -m whyshut --only <source-id> --dry-run
python scripts/validate.py; python -m pytest -q tests
```
Most new sources need **no new code**: a `generic_links` entry in `sources/sources.yaml` with the right options.

## Ground rules
- **Official sources only.** Whyshut links to the official notice and never replaces it.
- **Never invent details.** A missing deadline stays missing.
- **Be polite to websites.** Don't scrape more often than twice a day, and never try to get around a site that blocks scripts.
  Add its openings by hand instead.
- **Privacy.** Whyshut stores nothing about visitors. Personal lists and notes stay in each visitor's browser.
  Don't add personal data to the repository.
