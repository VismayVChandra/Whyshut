# Whyshut

**Internships and jobs that never reach the job platforms: IITs, ISRO, DRDO, IISc and more, all in one feed.**

Many of the best opportunities for students are posted only on institute websites, often as a notice
or a PDF. Whyshut watches those pages, turns the notices into clean listings, and alerts you before the deadline.

> Live at **https://vismayvchandra.github.io/Whyshut/** · Status: **Wave 4 (community)**. See [docs/ROADMAP.md](docs/ROADMAP.md).
> Want to help? See [CONTRIBUTING.md](CONTRIBUTING.md). Building something? Use the free [open data API](docs/API.md)
> or embed the widget on your college site. Install it on your phone with **📲 Install app** on the site.

**Deadline reminders, free:** the site offers calendar feeds (`site/feeds/*.ics`). Students subscribe once in
Google, Apple or Outlook calendar and every deadline shows up with reminders. Saved openings, "new since your last
visit" and filters are stored in the student's own browser. Whyshut collects no personal data.

**My Space, for students:** on the first visit the site asks three questions (bachelor's/master's, course and
year, subjects of interest) and then shows only the openings that student can apply for. A 3rd-year B.Tech
student doesn't see posts that need a degree or a master's; a final-year does, marked "check the notice".
**Explore all** shows everything, with a subject filter and a "can I apply?" badge on each card. Who can apply
and the subjects are read from each notice by [whyshut/audience.py](whyshut/audience.py); the profile stays in the
student's browser.

**Sharing:** every opening has a **Share on WhatsApp** button. The message includes a link that opens the site
on that exact opening. **📣 Weekly digest** builds a ready-to-paste message for a class group, with this week's
new openings and the ones closing soon. Each card also says what kind of role it is (full-/part-time, on-site or
remote, duration, paid), read by [whyshut/work.py](whyshut/work.py). "Usually" marks parts the notice doesn't state.

## How it works

```
sources/sources.yaml ──► python -m whyshut ──► site/data/listings.json ──► site/ (static page)
   what to watch          scrapers + merge    └► site/feeds/*.ics          search, filters, saved
                                                  calendar feeds           reminders panel
```

GitHub Actions runs the scrapers at about 06:47 and 18:47 IST (GitHub can start scheduled runs late), commits the updated data, and publishes `site/` to GitHub Pages.
It also runs on every push to `main`: a **full scrape** if scrapers or `sources/sources.yaml` changed (new sources go live
within minutes), otherwise a **quick publish** (site, tips, manual entries) without scraping. You never need to run it by hand.
DRDO blocks connections from abroad, so it is scraped by a small machine in India that pushes its results
(`python -m whyshut.remote --push`, setup in [docs/INDIA_RUNNER.md](docs/INDIA_RUNNER.md)). Each of its pushes
also starts a full scrape, so it is a backup clock for the days GitHub skips a scheduled run.

## Run it locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python -m whyshut              # scrape all automated priority-1 sources
python -m http.server 8765 --directory site   # then open http://localhost:8765
```

Useful flags: `python -m whyshut --dry-run` (print results, write nothing) and `--only <source-id>`.
Before committing, run `python scripts/validate.py` and `python -m pytest -q tests`.

## Adding a source

1. Add an entry to `sources/sources.yaml`.
2. If the page is a list of announcement links, use `scraper: generic_links` with a `link_pattern`. You don't need any new code.
   Useful options: `row_dates: [published, deadline]` (dates printed in the same table row), `max_age_days`
   (skip old posts with no deadline) and `url_date: true` (the posting date is in the link). See `whyshut/scrapers/generic.py`.
3. If the page is a JavaScript app, open it in a browser's developer tools (Network tab). There is usually a public
   JSON endpoint behind it; read that (see `whyshut/scrapers/portals.py`).
4. Otherwise, write a small scraper in `whyshut/scrapers/` and register it in `whyshut/scrapers/__init__.py`.
5. Run `python -m whyshut --only <id> --dry-run` and check the output by eye.

Never try to get around a site that blocks scripts (403 or a bot check). Add its openings by hand instead.

## Adding an opening by hand

Edit [`sources/manual.yaml`](sources/manual.yaml) on GitHub and open a pull request. The instructions are at the top of the file.
The "Check changes" workflow validates it, and another member reviews it before merging. Anyone can also suggest an opening
through **Issues → New issue → Suggest an opening**.

## When a scraper breaks

The scheduled job opens a GitHub issue labelled `scraper-broken` (GitHub emails the repo's watchers), and closes it once the source works again.
Listings from a broken source are kept as they are in the meantime, never closed.

## Repo layout

```
sources/sources.yaml        every page we watch, with priority, reachability and scraper
schema/listing.schema.json  the shape of one listing; every listing is validated against it
whyshut/                    the pipeline: http, text helpers, model, store (merge), scrapers/
site/                       the website (plain HTML/CSS/JS) and site/data/*.json
tests/                      unit tests for dates, relevance, status and merge rules
docs/                       roadmap, source notes, decisions
.github/workflows/          the twice-daily scrape and publish job
```

## Rules we follow
- Always link the official source, and never invent details. A deadline we can't find stays empty.
- Scrape politely: at most twice a day, with a 1-second gap between requests and a timeout.
- A scraper that fails never closes listings. Only a source that loads fine and no longer shows a post can close it.
- If a site blocks us, track it manually instead of fighting the block.
