"""Scraper registry.

Each source in sources/sources.yaml names a scraper with `scraper:`. A scraper is a
function (source: dict, fetch: Fetcher) -> list[Item]. Most sources use the reusable
`generic_links` scraper with options in the YAML, so adding a source rarely needs new code.
"""
from __future__ import annotations

from collections.abc import Callable

from ..http import Fetcher
from ..model import Item
from . import ats, drdo, generic, iisc, isro, iitk, portals

Scraper = Callable[[dict, Fetcher], list[Item]]

SCRAPERS: dict[str, Scraper] = {
    "generic_links": generic.links,
    "programme_page": generic.programme_page,
    "isro_table": isro.opportunities_table,
    "drdo_cards": drdo.vacancy_cards,
    "iisc_table": iisc.project_staff_table,
    "iitk_surge": iitk.surge,
    "iitm_icsr": portals.iitm_icsr,
    "iitd_ird": portals.iitd_ird,
    "workday": ats.workday,
    "smartrecruiters": ats.smartrecruiters,
    "successfactors": ats.successfactors,
    "oracle": ats.oracle,
    "peoplestrong": ats.peoplestrong,
    "phenom": ats.phenom,
}
