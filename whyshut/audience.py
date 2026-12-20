"""Who can apply, and which subjects an opening is about.

Every listing gets an `audience` block, read from its title, unit, programme and summary:

    {"who": "students",               # students | graduates | postgrads | experienced | unknown
     "levels": ["ug"],                # for students: ug / pg / phd; empty = any student
     "years": [3, "prefinal"],        # for students: which years of study; empty = any year
     "final_year_ok": false,          # for graduates: the text says final-years may apply
     "experience_years": null,        # years of work experience asked for
     "fields": ["mech", "aero"],      # subjects; empty = any subject or not stated
     "basis": "text"}                 # text = read from the post; role/kind = guessed from the post's type

The site uses it for "My Space": a student only sees what they can apply for. It is a
heuristic, so the site always says "check the official notice"; when the text says nothing,
`who` is "unknown" rather than a guess that would hide a real chance.
"""
from __future__ import annotations

import re

# id -> (label, pattern). Labels are repeated in site/app.js; keep the ids in step.
FIELDS: dict[str, tuple[str, str]] = {
    "cse": ("Computer Science / AI", r"computer science|computing|software|data science|artificial intelligence|machine learning"
            r"|deep learning|\bCSE\b|information technology|cyber|computer vision|programming|full[- ]?stack|web develop"),
    "ece": ("Electronics & Communication", r"electronics|communication engineering|wireless|\b[56]G\b|VLSI|signal processing"
            r"|embedded|semiconductor|\bECE\b|antenna|microwave|photonic chip"),
    "eee": ("Electrical", r"electrical|power system|power electronics|\bEEE\b|smart grid|battery|batteries|energy storage"),
    # Mechanical and its family. The site groups these under "Mechanical & related" (see FAMILY).
    "mech": ("Mechanical (core)", r"mechanical|applied mechanics|machine design|mechanics of|tribolog|pressure vessel"
             r"|kinematics|vibration|prototyp|\bmech\b"),
    "civil": ("Civil / Environmental", r"\bcivil\b|structural|geotechn|transportation engineering|environmental|water resources"
              r"|solid waste|sustainab|\bGIS\b|urban"),
    "chemeng": ("Chemical Engineering", r"chemical eng(?:ineering|g?\.?)?\b|process engineering"),
    "aero": ("Aerospace / Space", r"aerospace|aeronautic|aircraft|airframe|avionics|propulsion|rocket|satellite|space science"
             r"|space tech|\bflight\b|gas turbine|jet engine|helicopter|\bUAV\b|drone|aviation|\bMRO\b"),
    "auto": ("Automobile & EV", r"automobile|automotive|vehicle|\bEVs?\b|e-mobility|powertrain|drivetrain|chassis|\bengines?\b"
             r"|\btyres?\b|\btires?\b|two[- ]wheeler|motorcycle|\bcars?\b|\btrucks?\b|tractor|battery pack|braking|suspension"),
    "robotics": ("Robotics & Automation", r"robot|automation|mechatronic|\bPLC\b|\bSCADA\b|autonomous|motion control"
                 r"|control systems?|drives? and motors?|industrial iot"),
    "manufacturing": ("Manufacturing & Production", r"manufacturing|production engineer|machining|\bCNC\b|welding|casting|forging"
                      r"|assembly line|\blean\b|six sigma|quality engineer|additive|3d printing|tooling|shop floor|industrial engineering"
                      r"|plant engineer|process engineer|\bNPI\b"),
    "thermal": ("Thermal, Energy & HVAC", r"thermal|heat transfer|\bHVAC\b|refrigeration|air[- ]condition|chiller|\bCFD\b|fluid"
                r"|combustion|turbines?\b|boiler|energy systems?|power plant|heat pump"),
    "cad": ("Design & Simulation (CAD/CAE)", r"\bCAD\b|\bCAE\b|\bFEA\b|\bFEM\b|finite element|solidworks|catia|\bNX\b|creo"
            r"|ansys|abaqus|\bGD&T\b|structural analysis|stress analysis|product design|design engineer|simulation engineer"),
    "materials": ("Materials / Metallurgy", r"materials? science|materials engineering|metallurg|alloy|composite|ceramic|polymer|textile"
                  r"|nano|high temperature materials"),
    "bio": ("Biology / Biotech / Medical", r"biolog|biotech|biomedical|bio-?engineering|medical|medtech|clinical|microb|\bRNA\b|\bDNA\b"
            r"|genom|cellular|neuro|drug|life science|biochem|\bhealth"),
    "physics": ("Physics / Astronomy", r"physics|quantum|optic|photon|astronom|astrophys|plasma|condensed matter|\bLNOI\b"),
    "chem": ("Chemistry", r"chemistry|electrochemi|catalys|synthesis of|spectroscop"),
    "maths": ("Maths / Statistics", r"mathemati|statistic"),
    "earth": ("Earth, Climate & Ocean", r"climate|weather|atmospher|ocean|geolog|earth science|remote sensing|hydrolog|seism"),
    "design": ("Design", r"department of design|industrial design|product design|interaction design|\bUX\b"),
    "mgmt": ("Management / Humanities / Law", r"management studies|\bMBA\b|\blegal\b|\blaw\b|LLB|accounts|finance|humanities"
             r"|economics|public policy|academic communication|corporate relations|psychology|fundrais"),
}
_FIELD_RE = {k: re.compile(p, re.I) for k, (_, p) in FIELDS.items()}
# Abbreviations that are only meaningful in capitals.
_CASED = {"cse": re.compile(r"\bAI\b|\bML\b"), "ece": re.compile(r"\bRF\b")}

_STUDENTS = re.compile(r"\bpursuing\b|\bstudents?\b|\bintern(?:s|ship|ships)?\b|vacation|summer (?:research )?(?:programme|program|school)"
                       r"|visiting students?|project trainee|\btrainee scheme|winter (?:programme|program|school)"
                       r"|\bS?SRFP\b|summer (?:research )?fellowship|research fellowship programme", re.I)
# Degree abbreviations are matched in capitals only, so "be" and "me" in a sentence don't count.
_UG = re.compile(r"\bUG\b|\bB\.?\s?Tech\b|\bB\.?E\b|\bB\.?\s?Sc\b|\bB\.?S\b|(?i:under-?graduate|bachelor|engineering students|b\.?tech)")
_PG = re.compile(r"\bPG\b|\bM\.?\s?Tech\b|\bM\.?\s?Sc\b|\bM\.?E\b|\bM\.?S\b|(?i:post-?graduate|master'?s|m\.?tech)")
_PHD = re.compile(r"\bPh\.?\s?D\b", re.I)

_EXPERIENCE = re.compile(r"experience\s*:?\s*(\d+)\s*\+?\s*years?|(\d+)\s*\+?\s*years?(?:'|’)?\s*(?:of\s+)?(?:relevant\s+|post[- ]qualification\s+)?experience", re.I)
_SENIOR = re.compile(r"\b(?:consultant|manager|officer|executive|director|registrar|chief|coo|ceo|head|accountant|librarian)\b", re.I)
_POSTGRAD_ROLE = re.compile(r"post-?doc|postdoctoral|research associate|\bRA\b|senior research fellow|\bSRF\b|project scientist"
                            r"|research scientist|\bscientist\b|young professional", re.I)
_GRAD_ROLE = re.compile(r"junior research fellow|\bJRF\b|project associate|project assistant|project engineer|research assistant"
                        r"|technical assistant|technician|\bSTA\b|apprentic|graduate engineers?|diploma|\bITI\b|project staff|trainee"
                        r"|technical staff|field investigator|non[- ]teaching", re.I)
_QUALS = re.compile(r"qualifications?\s*:\s*([^·|]+)", re.I)
_BACHELOR = re.compile(r"\bB\.?\s?(?:E|Tech|S|Sc|A|Com|Arch|Pharm)\b|\bBBA\b|\bBCA\b|(?i:diploma)")

_ORD = {"1st": 1, "first": 1, "2nd": 2, "second": 2, "3rd": 3, "third": 3, "4th": 4, "fourth": 4, "5th": 5, "fifth": 5}
_ORD_WORD = r"(?:1st|2nd|3rd|4th|5th|first|second|third|fourth|fifth)"
_YEARS = re.compile(rf"(completed\s+|after\s+|finished\s+)?((?:{_ORD_WORD}\s*(?:,|/|&|and|or|to|-)?\s*)+)\s*-?\s*years?\b", re.I)
_PREFINAL = re.compile(r"pre-?\s?final[- ]year", re.I)
_FINAL = re.compile(r"(?<!pre-)(?<!pre)\bfinal[- ]year", re.I)


# Subjects that belong together: a student who picks Mechanical sees the whole family.
FAMILY = {"mech": ["mech", "aero", "auto", "robotics", "manufacturing", "thermal", "cad"]}


def fields_of(text: str) -> list[str]:
    out = [k for k, rx in _FIELD_RE.items() if rx.search(text)]
    out += [k for k, rx in _CASED.items() if k not in out and rx.search(text)]
    return sorted(out)


def years_of(text: str) -> list:
    years: set = set()
    for m in _YEARS.finditer(text):
        nums = [_ORD[w.lower()] for w in re.findall(_ORD_WORD, m.group(2), re.I)]
        if not nums:
            continue
        if m.group(1):  # "completed 2nd year" -> 3rd year onwards
            years.update(range(max(nums) + 1, 6))
        elif re.search(r"\bto\b|-", m.group(2)) and len(nums) == 2:
            years.update(range(min(nums), max(nums) + 1))
        else:
            years.update(nums)
    if _PREFINAL.search(text):
        years.add("prefinal")
    if _FINAL.search(text):
        years.add("final")
    return sorted(years, key=lambda y: (isinstance(y, str), y))


_PMIS = re.compile(r"prime\s+minister(?:'s)?\s+internship\s+scheme|\bPMIS\b", re.I)


def classify(x: dict) -> dict:
    title = x.get("title") or ""
    text = " · ".join(str(v) for v in (title, x.get("unit"), x.get("programme"), x.get("summary")) if v)
    exp = None
    if m := _EXPERIENCE.search(text):
        exp = int(m.group(1) or m.group(2))
    fields = fields_of(text)
    sector = sorted(t.split(":", 1)[1] for t in x.get("tags") or [] if t.startswith("sector:"))
    if "company" in (x.get("tags") or []) or sector:
        # Company posts carry a long "About us" text that mentions everything they do, so the
        # subject comes from the job title, else from what the company or event is about (sector:...).
        fields = (fields_of(title) or sector or fields) if "company" in (x.get("tags") or []) else sector
    out = {"who": "unknown", "levels": [], "years": [], "final_year_ok": False,
           "experience_years": exp, "fields": fields, "basis": "text"}

    if exp and exp >= 1:
        out["who"] = "experienced"
    elif _PMIS.search(text):
        # PM Internship Scheme: for 21-24-year-olds who are NOT in full-time education or a job.
        out.update(who="graduates", basis="role")
    elif x.get("kind") in ("internship", "competition") or _STUDENTS.search(text):
        out["who"] = "students"
        out["basis"] = "text" if _STUDENTS.search(text) else "kind"
        out["levels"] = [lv for lv, rx in (("ug", _UG), ("pg", _PG), ("phd", _PHD)) if rx.search(text)]
        out["years"] = years_of(text)
    elif _SENIOR.search(title):
        out.update(who="experienced", basis="role")
    elif _POSTGRAD_ROLE.search(title):
        out.update(who="postgrads", basis="role")
    elif q := _QUALS.search(text):
        out["who"] = "graduates" if _BACHELOR.search(q.group(1)) else "postgrads"
    elif x.get("kind") == "apprenticeship" or _GRAD_ROLE.search(text):
        out.update(who="graduates", basis="role")

    if out["who"] == "graduates":
        out["final_year_ok"] = bool(_FINAL.search(text) or re.search(r"appearing", text, re.I))
    return out


def tag(listings: list[dict]) -> None:
    """Add or refresh `audience` on every listing (rules improve, so recompute each run)."""
    for x in listings:
        x["audience"] = classify(x)
