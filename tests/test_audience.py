from whyshut.audience import classify, years_of


def who(title, kind="project_position", summary=None, unit=None):
    return classify({"title": title, "kind": kind, "summary": summary, "unit": unit})


def test_internship_for_ug_and_pg_students():
    a = who("HEMRL, Pune invites application for paid internships from pursuing Engineering/ Science UG/PG students", "internship")
    assert a["who"] == "students" and a["levels"] == ["ug", "pg"]


def test_jrf_needs_a_degree():
    assert who("Advertisement for Junior Research Fellow (JRF) in CSE dept.")["who"] == "graduates"


def test_postdoc_and_ra_are_for_postgrads():
    assert who("Advertisement for the Post-doc position in RAL Project")["who"] == "postgrads"
    assert who("Research Associate-I")["who"] == "postgrads"


def test_experience_wins_over_role():
    a = who("Project Associate (Civil Engineering)", summary="Qualifications: B.E, B.Tech · Experience: 2 years")
    assert a["who"] == "experienced" and a["experience_years"] == 2


def test_qualification_list_decides_graduate_or_postgrad():
    assert who("Project Engineer (Aerospace)", summary="Qualifications: B.E, B.Tech, M.E")["who"] == "graduates"
    assert who("Project Engineer (Aerospace)", summary="Qualifications: M.Sc, Ph.D")["who"] == "postgrads"


def test_unknown_when_the_post_says_nothing():
    assert who("Project position: Municipal Solid Waste Management")["who"] == "unknown"


def test_plain_words_are_not_degrees():
    # "be" and "me" in a sentence must not read as B.E / M.E
    a = who("Students who want to be part of me project", "internship")
    assert a["levels"] == []


def test_fields():
    assert who("Project Associate (Chemical Engineering)")["fields"] == ["chemeng"]
    assert "cse" in who("JRF in Data Science and AI")["fields"]
    assert who("Summer internship", "internship")["fields"] == []


def test_years():
    assert years_of("open to 2nd and 3rd year students") == [2, 3]
    assert years_of("students who have completed 2nd year") == [3, 4, 5]
    assert years_of("pre-final year B.Tech students") == ["prefinal"]
    assert years_of("final year students may apply") == ["final"]
    assert years_of("2nd to 4th year") == [2, 3, 4]


def test_isro_is_not_only_aerospace():
    assert who("ISRO Internship & Student Project Trainee Scheme", "internship")["fields"] == []
    # propulsion is aerospace, which is in the Mechanical family on the site
    assert "aero" in who("LPSC (ISRO) Internship", "internship", unit="Liquid Propulsion Systems Centre")["fields"]


def test_mechanical_sub_fields():
    assert who("Graduate Engineer Trainee - EV Powertrain")["fields"] == ["auto"]
    assert who("Intern - HVAC Chiller Design")["fields"] == ["thermal"]
    assert "robotics" in who("Robotics & Automation Intern")["fields"]
    assert "cad" in who("CAE Intern (FEA, Ansys)")["fields"]
    assert who("Software engineer")["fields"] == ["cse"]  # "engineer" is not "engine"


def test_company_subject_comes_from_title_then_sector():
    boiler = "Thales is a global leader in aerospace, defence, space, digital identity, software and electronics."
    x = {"title": "Mechanical Intern", "kind": "internship", "summary": boiler, "tags": ["company", "sector:aero"]}
    assert classify(x)["fields"] == ["mech"]
    x["title"] = "TechPub Intern"
    assert classify(x)["fields"] == ["aero"]
