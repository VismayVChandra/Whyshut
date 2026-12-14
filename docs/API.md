# Whyshut open data API (v1)

Free, read-only JSON, updated twice a day (around 06:47 and 18:47 IST). No key, no sign-up, and CORS is enabled
(GitHub Pages sends `Access-Control-Allow-Origin: *`), so you can call it from any website or app.

Base URL: `https://vismayvchandra.github.io/Whyshut/api/v1/`

| File | What it holds |
|---|---|
| `openings.json` | Every live opening (not closed), sorted by deadline |
| `orgs/<org-slug>.json` | Live openings for one organisation, e.g. `orgs/iit-delhi.json` |
| `kinds/<kind>.json` | One type: `internship`, `fellowship`, `project_position`, `apprenticeship`, `job`, `other` |
| `sources.json` | Every source we watch, whether it's automated, and its last run's result |
| `index.json` | The available org and kind files, with counts |

## An opening

```json
{
  "id": "iitd-jobs:e1ffc605e3e1",
  "org": "IIT Delhi",
  "unit": "Department of Chemistry",
  "title": "Project position: Electrochemical ammonia synthesis ...",
  "programme": null,
  "kind": "project_position",
  "status": "open",
  "deadline": "2026-12-24",
  "opens_on": null,
  "summary": "Advt. no. IITD-IRD-339-2026 · PI: ...",
  "source_url": "https://ird.iitd.ac.in/api/uploadsProjectPositions/....pdf",
  "apply_url": null,
  "tags": ["project"],
  "first_seen": "2026-12-14T09:44:25+05:30",
  "last_seen": "2026-12-14T18:30:12+05:30",
  "city": "New Delhi",
  "deadline_from_pdf": false,
  "added_by_hand": false
}
```

- `status`: `open`, `closing_soon` (deadline within 7 days) or `unknown` (no deadline published).
- `deadline`: an ISO date, or `null` when the source doesn't state one. **We never guess.**
- `deadline_from_pdf: true`: the date was read from a PDF automatically. Show it with a "check the notice" hint.
- `id`: stable for the same opening across updates, so it's safe to use as a key.

## Promise
v1 fields won't be renamed or removed; new fields may appear. A breaking change will be published as `/api/v2/`, with v1 kept running for at least 3 months.

## Please
- **Always link `source_url`.** Whyshut points people to the official notice; it doesn't replace it.
- **Credit "Whyshut"** with a link to the site.
- **Cache responses.** The data only changes twice a day, so fetching every few minutes isn't needed.

## Embed it on a website (no code)

For placement cells, department pages and club sites:

```html
<iframe src="https://vismayvchandra.github.io/Whyshut/embed.html?kind=internship&limit=5"
        width="100%" height="420" style="border:0" title="Openings from Whyshut"></iframe>
```

Options (all optional): `org=IIT%20Delhi`, `kind=internship`, `q=bengaluru`, `limit=1..20` (default 5),
`theme=light|dark` (default: follows the visitor's device).

## Quick examples

```js
// JavaScript: internships closing within 14 days
const d = await fetch("https://vismayvchandra.github.io/Whyshut/api/v1/kinds/internship.json").then(r => r.json());
const soon = d.openings.filter(o => o.deadline && (new Date(o.deadline) - Date.now()) / 864e5 <= 14);
```

```python
# Python: count open JRF posts by organisation
import collections, json, urllib.request
d = json.load(urllib.request.urlopen("https://vismayvchandra.github.io/Whyshut/api/v1/openings.json"))
print(collections.Counter(o["org"] for o in d["openings"] if "JRF" in o["title"] or "Junior Research" in o["title"]))
```
