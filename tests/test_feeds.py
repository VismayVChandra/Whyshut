import json
from datetime import date, datetime, timedelta, timezone

from whyshut import feeds
from whyshut.model import Item, to_listing

IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime(2026, 12, 14, 9, 0, tzinfo=IST)


def L(title, deadline=None, org="Demo Institute", kind=None, sid="demo"):
    return to_listing(Item(title=title, source_url="https://example.org/" + title.replace(" ", "-"), deadline=deadline, kind=kind),
                      {"id": sid, "org": org}, NOW)


def test_ics_has_only_live_deadlines():
    rows = [L("Open one", date(2027, 1, 20)), L("No deadline"), L("Past one", date(2026, 12, 1))]
    out = feeds.ics(rows, "Test", NOW)
    assert out.count("BEGIN:VEVENT") == 1
    assert "DTSTART;VALUE=DATE:20270120" in out
    assert "DTEND;VALUE=DATE:20270121" in out


def test_ics_is_rfc5545_shaped():
    long_title = "A very long title, with commas; and semicolons " * 4
    out = feeds.ics([L(long_title, date(2027, 1, 20))], "Test", NOW)
    assert out.startswith("BEGIN:VCALENDAR\r\n") and out.endswith("END:VCALENDAR\r\n")
    for line in out.split("\r\n"):
        assert len(line.encode("utf-8")) <= 75
    assert "\\," in out and "\\;" in out
    assert "DTSTAMP:20261214T033000Z" in out  # UTC


def test_uid_is_stable():
    a = feeds.ics([L("Same", date(2027, 1, 20))], "T", NOW)
    b = feeds.ics([L("Same", date(2027, 1, 20))], "T", NOW + timedelta(hours=12))
    uid = lambda s: [ln for ln in s.split("\r\n") if ln.startswith("UID:")]
    assert uid(a) == uid(b)


def test_build_writes_feed_per_kind_and_org(tmp_path):
    rows = [
        L("Summer internship", date(2027, 1, 20), org="IIT Kanpur", kind="internship", sid="a"),
        L("JRF walk-in", date(2027, 1, 25), org="DRDO", kind="fellowship", sid="b"),
    ]
    index = feeds.build(rows, tmp_path, NOW)
    slugs = {f["slug"] for f in index}
    assert slugs == {"all", "kind-internship", "kind-fellowship", "org-drdo", "org-iit-kanpur"}
    assert (tmp_path / "org-iit-kanpur.ics").read_bytes().count(b"BEGIN:VEVENT") == 1
    assert json.loads((tmp_path / "index.json").read_text())[0]["deadlines"] == 2
    # a feed for an org that disappears is removed on the next build
    feeds.build(rows[:1], tmp_path, NOW)
    assert not (tmp_path / "org-drdo.ics").exists()
