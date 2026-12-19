from whyshut.work import classify, duration_of


def w(title, kind="internship", summary=None):
    return classify({"title": title, "kind": kind, "summary": summary})


def test_stated_facts_are_read():
    a = w("IIT Bombay Research Internship Award (4–6 months)", summary="Full-time research internships with a monthly stipend.")
    assert (a["time"], a["duration"], a["paid"]) == ("full_time", "4–6 months", True)
    assert "time" not in a["usual"] and "paid" not in a["usual"]


def test_project_posts_are_usually_full_time_on_site():
    a = w("Project Associate (Civil Engineering)", "project_position")
    assert (a["time"], a["mode"]) == ("full_time", "onsite")
    assert set(a["usual"]) >= {"time", "mode"}


def test_remote_but_not_online_applications():
    assert w("Online internship (remote) on data science")["mode"] == "remote"
    assert w("ARDE invites online applications for apprentices", "apprenticeship")["mode"] == "onsite"


def test_project_code_is_not_hybrid_mode():
    assert w("Project position (MATHPDRxDST_TSA(Hybrid)_4305)", "project_position")["mode"] == "onsite"


def test_unpaid():
    assert w("Summer internship, no stipend will be paid")["paid"] is False


def test_durations():
    assert duration_of("Internships of up to 45 days for UG students") == "up to 45 days"
    assert duration_of("The duration of the internship shall be between 3-4 weeks") == "3–4 weeks"
    assert duration_of("6 Month Paid Internship") == "6 months"
    assert duration_of("for 4 to 6 months") == "4–6 months"
    assert duration_of("apply within 30 days of this notice") is None


def test_durations_in_words_and_tenures():
    assert duration_of("Tenure: Not below three weeks and not exceeding four weeks") == "3–4 weeks"
    assert duration_of("a two-month internship") == "2 months"
    assert duration_of("6-8 weeks summer internship") == "6–8 weeks"
    assert duration_of("initially for one year, extendable") == "1 year"
    assert duration_of("tenure of the project is 2 years") == "2 years"
    assert duration_of("2 years of experience") is None
    assert duration_of("age 28 years") is None


def test_duration_found_by_the_scraper_is_used():
    a = classify({"title": "IIT Bhubaneswar Winter Internship", "kind": "internship", "duration": "3–4 weeks"})
    assert a["duration"] == "3–4 weeks"
