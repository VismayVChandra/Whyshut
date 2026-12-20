from datetime import date

from whyshut.audience import fields_of
from whyshut.scrapers import ats


class FakeFetch:
    """Answers fetch.json by the first matching URL fragment."""

    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def json(self, url, payload=None):
        self.calls.append(url)
        for part, answer in self.routes:
            if part in url:
                return answer(url) if callable(answer) else answer
        raise AssertionError(f"unexpected url {url}")


def test_peoplestrong_reads_every_page_and_keeps_student_roles():
    jobs = [{"jobTitle": "Graduate Engineer Trainee - Mechanical", "jobDetailUrl": "https://x/job/detail/1",
             "locationHierarchy": "Chennai, Tamil Nadu", "organizationUnit": "HE-Heavy Engineering",
             "jobClosureDate": "2027-01-15", "expRange": "0-1 years"}] + \
           [{"jobTitle": f"Manager {i}", "jobDetailUrl": f"https://x/{i}"} for i in range(150)]

    def page(url):
        off = int(url.split("offset=")[1].split("&")[0])
        return {"totalRecords": len(jobs), "response": jobs[off:off + 100]}

    f = FakeFetch([("/jobs/v1", page)])
    items = ats.peoplestrong({"url": "https://x", "org": "L&T", "scraper_options": {"fields": ["mech"]}}, f)
    assert len(f.calls) == 2
    assert [i.title for i in items] == ["Graduate Engineer Trainee - Mechanical"]
    it = items[0]
    assert it.kind == "job" and it.city == "Chennai" and it.deadline == date(2027, 1, 15)
    assert it.unit == "Heavy Engineering" and "company" in it.tags and "sector:mech" in it.tags


def test_oracle_filters_to_india_and_student_roles():
    reqs = {"items": [{"locationsFacet": [{"Id": 42, "Name": "India"}],
                       "requisitionList": [{"Id": "7", "Title": "Intern (Bachelor's)", "PrimaryLocation": "Bengaluru, Karnataka, India"},
                                           {"Id": "8", "Title": "Senior Manager", "PrimaryLocation": "Pune, India"}]}]}
    detail = {"items": [{"ExternalDescriptionStr": "<p>Responsibilities: a six-month internship in controls.</p>"}]}
    f = FakeFetch([("recruitingCEJobRequisitionDetails", detail), ("recruitingCEJobRequisitions", reqs)])
    src = {"org": "Honeywell", "scraper_options": {"host": "h.example", "site": "S", "terms": ["intern"]}}
    items = ats.oracle(src, f)
    assert any("locationId=42" in u for u in f.calls)
    assert [i.title for i in items] == ["Intern (Bachelor's)"]
    assert items[0].city == "Bengaluru" and items[0].kind == "internship"
    assert items[0].source_url == "https://h.example/hcmUI/CandidateExperience/en/sites/S/job/7"


def test_chemical_eng_abbreviation():
    assert fields_of("Intern Bachelors Chemical Eng") == ["chemeng"]


def test_workday_reuses_postings_seen_last_run():
    host = "https://co.wd3.myworkdayjobs.com"
    search = {"facets": [], "jobPostings": [{"title": "Mechanical Intern", "externalPath": "/job/Pune/Mech-Intern_1",
                                            "locationsText": "Pune, India"}]}
    known = {f"{host}/en-US/Site/job/Pune/Mech-Intern_1": {
        "title": "Mechanical Intern", "source_url": f"{host}/en-US/Site/job/Pune/Mech-Intern_1", "kind": "internship",
        "summary": "Six months in Pune", "duration": "6 months", "city": "Pune", "tags": ["company"]}}
    f = FakeFetch([("/jobs", search)])  # a detail request would raise: no route for it
    src = {"org": "Co", "_known": known, "scraper_options": {"tenant": "co", "wd": 3, "site": "Site", "terms": ["intern"]}}
    items = ats.workday(src, f)
    assert [i.duration for i in items] == ["6 months"]
    assert not any("/job/Pune" in u and "/jobs" not in u for u in f.calls)


def test_phenom_reads_jobs_from_the_page_data():
    import json

    page = {"eagerLoadRefineSearch": {"totalHits": 2, "data": {"jobs": [
        {"title": "Graduate Engineer Trainee - Production", "jobSeqNo": "MSI1", "multi_location": ["Manesar, India"],
         "descriptionTeaser": "A one-year trainee programme on the shop floor.", "type": "Full-time"},
        {"title": "Deputy Manager - Paint Shop", "jobSeqNo": "MSI2"}]}}}

    class Resp:
        text = "<script>phApp.ddo = " + json.dumps(page) + "; phApp.other = 1;</script>"

    class F:
        def get(self, url):
            return Resp()

    src = {"org": "Maruti Suzuki", "url": "https://careers.x.com/in/en", "scraper_options": {"terms": ["trainee"]}}
    items = ats.phenom(src, F())
    assert [i.title for i in items] == ["Graduate Engineer Trainee - Production"]
    assert items[0].source_url == "https://careers.x.com/in/en/job/MSI1" and items[0].city == "Manesar"
    assert items[0].kind == "job"
