"""Notice when a scraper breaks, so a human can fix it.

Each run's per-source result is compared with the previous run's health.json:
- fail_streak:  consecutive runs that errored
- empty_streak: consecutive runs that found nothing, counted only after the source has found
                something at least once (a seasonal source being empty isn't a breakage)

A source is reported as a problem when
- it has failed FAIL_RUNS runs in a row (one bad run is often just a slow site), or
- a non-seasonal source has been empty for EMPTY_RUNS[cadence] runs after finding things before
  (usually means the site's layout changed and the scraper now matches nothing).

The workflow turns problems.json into GitHub issues (and closes them when fixed).
"""
from __future__ import annotations

FAIL_RUNS = 2      # = 1 day at two runs a day
# How long a source may find nothing before we suspect breakage, by how often it posts
# (two runs a day). Seasonal sources are never flagged for being empty.
EMPTY_RUNS = {"rolling": 14, "weekly": 14, "monthly": 70}


def update(prev: dict | None, current: list[dict], sources: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    """Return (health entries with streaks, problems)."""
    before = {e["source_id"]: e for e in (prev or {}).get("sources", [])}
    out, problems = [], []
    for e in current:
        p = before.get(e["source_id"], {})
        e = dict(e)
        failed = e["status"] != "ok"
        e["fail_streak"] = p.get("fail_streak", 0) + 1 if failed else 0
        ever = p.get("ever_found", False) or (not failed and e["items"] > 0)
        e["ever_found"] = ever
        if failed:
            e["empty_streak"] = p.get("empty_streak", 0)
        else:
            e["empty_streak"] = p.get("empty_streak", 0) + 1 if (e["items"] == 0 and ever) else 0
        e["last_ok"] = e.get("checked_at") if not failed else p.get("last_ok")
        out.append(e)

        src = sources.get(e["source_id"], {})
        if e["fail_streak"] >= FAIL_RUNS:
            problems.append({
                "source_id": e["source_id"], "org": e["org"], "url": src.get("url"), "owner": src.get("owner"),
                "kind": "failing",
                "detail": f"Failed {e['fail_streak']} runs in a row. Last error: {e.get('error', 'unknown')}",
                "last_ok": e["last_ok"],
            })
        elif src.get("cadence") in EMPTY_RUNS and e["empty_streak"] >= EMPTY_RUNS[src["cadence"]]:
            problems.append({
                "source_id": e["source_id"], "org": e["org"], "url": src.get("url"), "owner": src.get("owner"),
                "kind": "empty",
                "detail": f"Found nothing for {e['empty_streak']} runs, but used to find openings. "
                          "The page layout may have changed.",
                "last_ok": e["last_ok"],
            })
    return out, problems
