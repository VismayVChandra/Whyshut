from datetime import date, timedelta

from bs4 import BeautifulSoup

from whyshut.model import derive_status
from whyshut.scrapers import generic
from whyshut.text import NOT_RUNNING, find_deadline, find_window, is_opportunity, parse_date

TODAY = date.today()
NEXT = TODAY.year + 1


class FakeFetch:
    def __init__(self, html):
        self.html = html

    def soup(self, url):
        return BeautifulSoup(self.html, "lxml")


SRC = {"id": "p", "org": "Org", "url": "https://example.org/intern", "season": ["Mar"],
       "scraper_options": {"title": "Summer Internship", "kind": "internship"}}


def run(text):
    return generic.programme_page(SRC, FakeFetch(f"<html><body><main>{text}</main></body></html>"))


def test_real_page_date_formats():
    assert parse_date("Extended till 5.30 PM, September 29 th , 2026") == date(2026, 9, 29)
    assert parse_date("15th March, 2027") == date(2027, 3, 15)
    assert parse_date("1st of May 2027") == date(2027, 5, 1)
    assert parse_date("12 Nos 2026") is None
    assert find_deadline("Last Date for submission Extended till 5.30 PM, September 29 th , 2026")[0] == date(2026, 9, 29)


def test_application_window():
    t = "the application will be made available from 16th February - 15th March, 2027"
    assert find_window(t) == (date(2027, 2, 16), date(2027, 3, 15))


def test_not_running():
    assert NOT_RUNNING.search("Summer Research Program will NOT be conducted in Summer 2026")
    assert NOT_RUNNING.search("The VSRP is suspended until further notice.")
    assert not NOT_RUNNING.search("Applications are invited for the summer programme")


def test_programme_not_running_lists_nothing():
    assert run("The programme will not be conducted this year.") == []


def test_programme_future_window_is_upcoming():
    (it,) = run(f"Applications will be available from 16th February - 15th March, {NEXT}.")
    assert it.opens_on == date(NEXT, 2, 16) and it.deadline == date(NEXT, 3, 15)
    assert derive_status(it.deadline.isoformat(), None, TODAY, it.opens_on.isoformat()) in ("upcoming", "open", "closing_soon")


def test_programme_open_deadline():
    d = TODAY + timedelta(days=20)
    (it,) = run(f"Last date for applying is {d.strftime('%d %B %Y')}.")
    assert it.deadline == d


def test_programme_last_cycle_is_kept_without_deadline():
    (it,) = run("The last date for applying is April 06, 2025. The last date for referee letters is April 08, 2025.")
    assert it.deadline is None
    assert "06 Apr 2025" in it.deadline_text and "next-cycle" in it.tags  # the application date, not the referee date


def test_programme_without_dates_is_listed_as_is():
    (it,) = run("We offer internships all year round. Write to the coordinator with your CV.")
    assert it.deadline is None and "next-cycle" not in it.tags


def test_upcoming_status():
    assert derive_status(f"{NEXT}-03-15", None, TODAY, f"{NEXT}-02-16") == "upcoming"


def test_degree_programmes_and_lists_are_not_openings():
    for t in ["PG Programmes", "PhD Research Programmes", "Admission to M.Tech(R) & PhD- Winter Session",
              "Selection List- Recruitment of Project Technical Staff", "Teaching Positions"]:
        assert not is_opportunity(t), t
    assert is_opportunity("Non-Teaching Positions")
    assert is_opportunity("Advertisement for student Internship")


def test_leading_date_in_link_text_becomes_published_date():
    html = """<ul><li><a href="https://x.org/jrf">Dec 10, 2026 Advertisement for the post of JRF</a></li></ul>"""

    class F(FakeFetch):
        pass

    items = generic.links({"id": "s", "url": "https://x.org/", "scraper_options": {"link_pattern": "x.org/", "follow": False}}, F(html))
    (it,) = items
    assert it.title == "Advertisement for the post of JRF" and it.opens_on == date(2026, 12, 10)
