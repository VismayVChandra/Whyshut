from bs4 import BeautifulSoup

from whyshut import seasons
from whyshut.audience import classify
from whyshut.scrapers import generic


def test_seasons_records_first_seen_month_once(tmp_path):
    path = tmp_path / "seasons.json"
    srcs = {"airbus": {"id": "airbus", "scraper_options": {"fields": ["aero"]}},
            "iitb": {"id": "iitb", "scraper_options": {}}}
    first = [{"id": "airbus:1", "source_id": "airbus", "first_seen": "2026-12-20T09:00:00+05:30"},
             {"id": "iitb:1", "source_id": "iitb", "first_seen": "2026-12-20T09:00:00+05:30"}]
    assert seasons.update(path, first, srcs) == {"airbus": ["2026-12"]}
    later = [{"id": "airbus:1", "source_id": "airbus", "first_seen": "2027-02-01T09:00:00+05:30"},
             {"id": "airbus:2", "source_id": "airbus", "first_seen": "2027-02-03T09:00:00+05:30"}]
    assert seasons.update(path, later, srcs) == {"airbus": ["2026-12", "2027-02"]}


def test_pm_internship_scheme_is_not_for_current_students():
    a = classify({"title": "Notification for Engagement of Interns under The Prime Minister Internship Scheme (PMIS)",
                  "kind": "internship"})
    assert a["who"] == "graduates" and not a["final_year_ok"]


class FakeFetch:
    def __init__(self, html):
        self.html = html

    def soup(self, url):
        return BeautifulSoup(self.html, "lxml")


def test_title_from_row_names_read_more_links():
    html = """<table><tr><td>1</td><td>Engagement of Graduate Apprentices 2027</td><td>05-01-2099</td>
              <td>KOCHI</td><td><a href="/careerdetail/1">Read more</a></td></tr></table>"""
    src = {"url": "https://x.in/Careers", "scraper_options": {
        "link_pattern": "/careerdetail/", "title_from_row": True, "row_dates": ["deadline"], "title_must": ["apprentic"]}}
    items = generic.links(src, FakeFetch(html))
    assert [i.title for i in items] == ["Engagement of Graduate Apprentices 2027"]
    assert str(items[0].deadline) == "2099-01-05"


def test_competition_subjects_come_from_its_sector_tags():
    a = classify({"title": "Formula Bharat: India's Formula Student event (combustion, electric, driverless)",
                  "kind": "competition", "tags": ["next-cycle", "sector:auto", "sector:mech"]})
    assert a["who"] == "students" and a["fields"] == ["auto", "mech"]
