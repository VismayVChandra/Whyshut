# Keeping Whyshut running

## What it costs today: ₹0
| Part | Service | Cost | Limit that matters |
|---|---|---|---|
| Scrapers (twice a day) | GitHub Actions, public repo | Free | Unlimited minutes for public repos |
| Website, calendar, API, widget | GitHub Pages | Free | About 100 GB of traffic a month (soft limit). The site plus the data is a few hundred KB, so that's roughly 100,000+ visits a month |
| Alerts | Calendar subscriptions | Free | Google refreshes subscribed calendars every 12–24h |
| Personal lists, notes | The visitor's own browser | Free | Each device separately; export/import moves a list |
| Community content | GitHub issues and pull requests | Free | Needs volunteer reviewers |

**Rule: the core feed stays free for students, always.** Nothing on this list needs money until Whyshut is very large.

## What actually keeps it alive: people, not money
1. **Two maintainers minimum.** If one graduates, the other keeps it going. Both need admin rights on the repo.
2. **Campus ambassadors** own sources (`owner:` in `sources/sources.yaml`). Broken-scraper issues go to them automatically.
3. **A handover each semester.** At the club's first meeting of the semester, check the list of `scraper-broken` issues,
   the ambassadors, and who has repo access.
4. **The repo is the documentation.** README, CONTRIBUTING, ROADMAP, this file, and `docs/decisions/`.

## Growth, in order of cost
1. **Free, now:** share the site on college groups; offer the **embed widget** to placement cells and department pages
   (see [API.md](API.md)); the "📲 Install app" button turns the site into a phone app.
2. **Free, needs people:** more ambassadors means more sources and more tips.
3. **Free, later:** a Telegram channel (draft on the `telegram-alerts` branch).
4. **Paid, only if clearly worth it:**
   - AI extraction of eligibility and stipend from messy notices (Claude API, a small cost per notice; check pricing first).
   - Push notifications without a calendar (needs a small backend to store subscriptions).
   - A custom domain (about ₹800–1,000 a year), purely cosmetic.

## If money is ever needed
In order of preference, keeping the student feed free and ad-free:
- **College sponsorship:** a placement cell or the club's institute covers a specific cost (for example, the AI step).
- **Grants:** open-source or student-innovation grants for running costs.
- **Never:** paid listings that rank above others, selling visitor data, or charging students.
