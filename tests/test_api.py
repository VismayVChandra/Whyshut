import json
from datetime import date, datetime, timedelta, timezone

from whyshut import api
from whyshut.model import Item, to_listing

IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime(2026, 12, 14, 9, 0, tzinfo=IST)


def L(title, org, kind, deadline):
    return to_listing(Item(title=title, source_url=f"https://example.org/{title.replace(' ', '-')}", deadline=deadline, kind=kind),
                      {"id": "s", "org": org, "city": "Pune"}, NOW)


ROWS = [
    L("Summer internship", "IIT Demo", "internship", date(2027, 1, 20)),
    L("JRF walk-in", "Lab X", "fellowship", date(2027, 1, 5)),
    L("Old post", "Lab X", "job", date(2026, 12, 1)),  # closed
]
SOURCES = [{"id": "s", "org": "IIT Demo", "url": "https://example.org", "kind": "mixed", "scraper": "generic_links"}]
HEALTH = [{"source_id": "s", "status": "ok", "items": 3, "checked_at": NOW.isoformat()}]


def test_api_files(tmp_path):
    index = api.build(ROWS, SOURCES, HEALTH, tmp_path, NOW)
    doc = json.loads((tmp_path / "openings.json").read_text(encoding="utf-8"))
    assert doc["version"] == 1 and doc["count"] == 2  # closed one left out
    assert [o["title"] for o in doc["openings"]] == ["JRF walk-in", "Summer internship"]  # by deadline
    o = doc["openings"][0]
    for field in api.FIELDS + ("city", "deadline_from_pdf", "added_by_hand"):
        assert field in o, field
    assert o["city"] == "Pune"
    assert index["orgs"]["Lab X"] == {"file": "orgs/lab-x.json", "count": 1}
    assert json.loads((tmp_path / "kinds/internship.json").read_text())["count"] == 1
    src = json.loads((tmp_path / "sources.json").read_text())["sources"][0]
    assert src["automated"] and src["last_run"]["status"] == "ok"


def test_stale_org_files_are_removed(tmp_path):
    api.build(ROWS, SOURCES, HEALTH, tmp_path, NOW)
    api.build(ROWS[:1], SOURCES, HEALTH, tmp_path, NOW)
    assert not (tmp_path / "orgs/lab-x.json").exists()
