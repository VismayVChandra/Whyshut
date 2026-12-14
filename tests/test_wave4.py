import json

from whyshut import tips


def write(tmp_path, body):
    p = tmp_path / "tips.yaml"
    p.write_text(body, encoding="utf-8")
    return p


GOOD = """
tips:
  - match: {programme: SURGE, org: IIT Kanpur}
    text: "Email two or three faculty whose projects you like before applying, and say which project and why."
    by: Anonymous
    year: 2026
    added_by: reviewer
    checked_on: 2026-12-14
"""


def test_good_tip_is_published(tmp_path):
    out = tmp_path / "tips.json"
    n, errors = tips.build(write(tmp_path, GOOD), out)
    assert (n, errors) == (1, [])
    (t,) = json.loads(out.read_text(encoding="utf-8"))
    assert t["match"] == {"programme": "SURGE", "org": "IIT Kanpur"}
    assert "added_by" not in t and "checked_on" not in t  # review metadata stays out of the public file


def test_contact_details_and_links_are_rejected(tmp_path):
    for bad in ["write to someone@example.com for help, it worked for me",
                "call 98765 43210 and ask the office about it, they are helpful",
                "see https://example.com for the full story of my selection"]:
        body = GOOD.replace("Email two or three faculty whose projects you like before applying, and say which project and why.", bad)
        n, errors = tips.build(write(tmp_path, body), tmp_path / "o.json")
        assert n == 0 and errors, bad


def test_tip_needs_review_fields_and_a_match(tmp_path):
    body = GOOD.replace("    added_by: reviewer\n", "").replace("match: {programme: SURGE, org: IIT Kanpur}", "match: {}")
    n, errors = tips.build(write(tmp_path, body), tmp_path / "o.json")
    assert n == 0
    assert any("added_by" in e for e in errors) and any("match" in e for e in errors)


def test_no_tips_file_is_fine(tmp_path):
    n, errors = tips.build(tmp_path / "missing.yaml", tmp_path / "o.json")
    assert (n, errors) == (0, [])
    assert json.loads((tmp_path / "o.json").read_text()) == []
