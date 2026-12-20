from datetime import date, datetime, timedelta, timezone

from whyshut import store
from whyshut.model import Item, derive_status, to_listing
from whyshut.text import find_deadline, guess_kind, is_opportunity, is_stale, parse_date

IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime(2026, 12, 14, 9, 0, tzinfo=IST)
SRC = {"id": "demo", "org": "Demo Institute"}


def L(title, deadline=None, when=NOW):
    return to_listing(Item(title=title, source_url="https://example.org/" + title, deadline=deadline), SRC, when)


def test_dates_are_day_first():
    assert parse_date("11/12/2026") == date(2026, 12, 11)
    assert parse_date("31.12.2026") == date(2026, 12, 31)
    assert parse_date("October 24, 2026") == date(2026, 10, 24)
    assert parse_date("5th January 2027") == date(2027, 1, 5)
    assert parse_date("no date here") is None


def test_deadline_needs_a_cue():
    assert find_deadline("Last date for receipt of applications: 20.01.2027")[0] == date(2027, 1, 20)
    assert find_deadline("Published on 02/12/2026")[0] is None


def test_relevance_filter():
    assert is_opportunity("SAG, Delhi invites UG & PG Students for 6 Month Paid Internship")
    assert not is_opportunity("International Students Academic Programs")
    assert not is_opportunity("Engagement of retired officials as consultant")
    assert not is_opportunity("List of provisionally selected and waitlisted candidates for JRF")
    assert guess_kind("Award of Junior Research Fellow (JRF)") == "fellowship"
    assert guess_kind("Apprentice Trainees for FY 2026-27") == "apprenticeship"
    assert guess_kind("RECRUITMENT OF MANAGEMENT TRAINEES") == "job"
    assert guess_kind("ISRO Internship & Student Project Trainee Scheme") == "internship"


def test_stale_cycles():
    assert is_stale("Summer Fellowship 2026", date(2026, 12, 14))
    assert not is_stale("Applications for SRFP 2027 opened", date(2026, 12, 14))


def test_status():
    today = date(2026, 12, 14)
    assert derive_status("2026-12-13", None, today) == "closed"
    assert derive_status("2026-12-20", None, today) == "closing_soon"
    assert derive_status("2027-01-30", None, today) == "open"
    assert derive_status(None, None, today) == "unknown"
    assert derive_status("2027-01-30", "closed", today) == "closed"


def test_same_opening_keeps_first_seen():
    first = store.merge([], [L("A", date(2027, 1, 30))], {"demo"}, NOW)
    later = NOW + timedelta(hours=12)
    again = store.merge(first, [L("A", date(2027, 1, 30), when=later)], {"demo"}, later)
    assert len(again) == 1
    assert again[0]["first_seen"] == first[0]["first_seen"]
    assert again[0]["last_seen"] == later.isoformat(timespec="seconds")


def test_failed_source_never_closes_listings():
    old = store.merge([], [L("A", date(2027, 1, 30))], {"demo"}, NOW)
    after_failure = store.merge(old, [], ok_sources=set(), now=NOW + timedelta(hours=12))
    assert after_failure[0]["status"] == "open"


def test_removed_from_working_source_is_closed_then_dropped():
    old = store.merge([], [L("A", date(2027, 1, 30))], {"demo"}, NOW)
    gone = store.merge(old, [], {"demo"}, NOW + timedelta(hours=12))
    assert gone[0]["status"] == "closed"
    much_later = store.merge(gone, [], {"demo"}, NOW + timedelta(days=40))
    assert much_later == []


def test_manual_entries_are_not_overwritten():
    manual = L("A")
    manual["extraction"]["method"] = "manual"
    manual["summary"] = "hand-written"
    out = store.merge([manual], [L("A")], {"demo"}, NOW + timedelta(hours=1))
    assert out[0]["summary"] == "hand-written"
