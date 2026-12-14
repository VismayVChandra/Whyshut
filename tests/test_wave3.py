from datetime import date, datetime, timedelta, timezone

from bs4 import BeautifulSoup

from whyshut import health, manual, store
from whyshut.scrapers.generic import _row_info, safe_url
from whyshut.text import all_dates, is_opportunity

IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime(2026, 12, 14, 9, 0, tzinfo=IST)


# --- broken-scraper detection ---------------------------------------------

def run(prev, status="ok", items=3, cadence="weekly"):
    cur = [{"source_id": "s", "org": "Org", "status": status, "items": items, "checked_at": "t"}
           | ({"error": "boom"} if status != "ok" else {})]
    entries, problems = health.update(prev, cur, {"s": {"url": "https://x", "cadence": cadence}})
    return {"sources": entries}, problems


def test_one_failure_is_not_a_problem_two_are():
    h, p = run(None, "ok")
    h, p = run(h, "error")
    assert p == []
    h, p = run(h, "error")
    assert p and p[0]["kind"] == "failing"
    h, p = run(h, "ok")
    assert p == [] and h["sources"][0]["fail_streak"] == 0


def test_empty_only_counts_after_source_found_things():
    h = None
    for _ in range(10):
        h, p = run(h, items=0)
    assert p == []  # never found anything: maybe just quiet
    h, _ = run(h, items=4)
    for _ in range(health.EMPTY_RUNS["weekly"] - 1):
        h, p = run(h, items=0)
    assert p == []
    h, p = run(h, items=0)
    assert p and p[0]["kind"] == "empty"


def test_seasonal_sources_may_go_quiet():
    h, _ = run(None, items=2, cadence="seasonal")
    for _ in range(100):
        h, p = run(h, items=0, cadence="seasonal")
    assert p == []


# --- manual entries --------------------------------------------------------

def write(tmp_path, body):
    p = tmp_path / "manual.yaml"
    p.write_text(body, encoding="utf-8")
    return p


GOOD = """
openings:
  - title: Summer Research Fellowship 2027
    org: Science Academies
    kind: fellowship
    url: https://example.org/srfp
    deadline: 2027-01-31
    added_by: tester
    checked_on: 2026-12-14
"""


def test_manual_entry_becomes_a_listing(tmp_path):
    listings, errors = manual.load(write(tmp_path, GOOD), NOW)
    assert errors == []
    (x,) = listings
    assert x["source_id"] == "manual" and x["org"] == "Science Academies"
    assert x["deadline"] == "2027-01-31" and x["status"] == "open"
    assert x["extraction"]["method"] == "manual" and "added-by-hand" in x["tags"]


def test_manual_entry_needs_who_and_when(tmp_path):
    bad = GOOD.replace("    added_by: tester\n", "").replace("https://example.org/srfp", "http://example.org/srfp")
    listings, errors = manual.load(write(tmp_path, bad), NOW)
    assert listings == []
    assert any("added_by" in e for e in errors) and any("https" in e for e in errors)


def test_removing_a_manual_entry_closes_it(tmp_path):
    listings, _ = manual.load(write(tmp_path, GOOD), NOW)
    saved = store.merge([], listings, {"manual"}, NOW)
    after = store.merge(saved, [], {"manual"}, NOW + timedelta(hours=12))
    assert after[0]["status"] == "closed"


def test_editing_a_manual_entry_updates_it(tmp_path):
    listings, _ = manual.load(write(tmp_path, GOOD), NOW)
    saved = store.merge([], listings, {"manual"}, NOW)
    edited, _ = manual.load(write(tmp_path, GOOD + "    summary: now with details\n"), NOW)
    after = store.merge(saved, edited, {"manual"}, NOW + timedelta(hours=1))
    assert after[0]["summary"] == "now with details"


# --- generic scraper helpers ----------------------------------------------

def test_row_dates_read_published_and_deadline():
    html = "<table><tr><td>11-12-2026</td><td><a href='a.pdf'>Advertisement for JRF</a></td><td>31-12-2026</td></tr></table>"
    a = BeautifulSoup(html, "lxml").find("a")
    info, rolling = _row_info(a, ["published", "deadline"])
    assert info == {"published": date(2026, 12, 11), "deadline": date(2026, 12, 31)} and not rolling


def test_rolling_rows():
    html = "<table><tr><td>14-04-2026</td><td><a href='a.pdf'>Project posts</a></td><td>Rolling</td></tr></table>"
    a = BeautifulSoup(html, "lxml").find("a")
    info, rolling = _row_info(a, ["published", "deadline"])
    assert info == {"published": date(2026, 4, 14)} and rolling


def test_all_dates_in_order():
    assert all_dates("posted 11-12-2026, closes December 31, 2026") == [date(2026, 12, 11), date(2026, 12, 31)]


def test_urls_with_spaces_are_encoded_once():
    assert safe_url("https://x.in/files/JRF Nov 2026.pdf") == "https://x.in/files/JRF%20Nov%202026.pdf"
    assert safe_url("https://x.in/a%20b.pdf") == "https://x.in/a%20b.pdf"


def test_not_openings():
    for t in ["Syllabus for the Position of Staff Nurse", "Notice for selection process for Graphic Designer",
              "Faculty Recruitment 2026", "List of eligible candidates for Apprenticeship Trainees"]:
        assert not is_opportunity(t), t
