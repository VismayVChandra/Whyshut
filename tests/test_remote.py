import json
from datetime import date, datetime, timedelta, timezone

import pytest

from whyshut import remote
from whyshut.model import Item

IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime(2026, 12, 14, 18, 0, tzinfo=IST)
SRC = {"id": "drdo-vacancies", "runs_on": "india"}


def save(tmp_path, **data):
    remote.path_for(SRC["id"], tmp_path).write_text(json.dumps(data), encoding="utf-8")


def test_items_survive_the_round_trip(tmp_path):
    it = Item(title="JRF at DRDO lab", source_url="https://www.drdo.gov.in/x", deadline=date(2027, 1, 5),
              attachments=[{"url": "https://www.drdo.gov.in/a.pdf", "label": "Advt"}], needs_review=True)
    save(tmp_path, fetched_at=NOW.isoformat(), status="ok", items=[remote.encode(it)])
    assert remote.read(SRC, NOW + timedelta(hours=2), tmp_path) == [it]


def test_missing_results_count_as_a_failure(tmp_path):
    with pytest.raises(RuntimeError, match="no results"):
        remote.read(SRC, NOW, tmp_path)


def test_stale_results_count_as_a_failure(tmp_path):
    save(tmp_path, fetched_at=(NOW - timedelta(hours=40)).isoformat(), status="ok", items=[])
    with pytest.raises(RuntimeError, match="still on"):
        remote.read(SRC, NOW, tmp_path)


def test_a_failed_india_run_is_reported(tmp_path):
    save(tmp_path, fetched_at=NOW.isoformat(), status="error", error="ReadTimeout: x", items=[])
    with pytest.raises(RuntimeError, match="ReadTimeout"):
        remote.read(SRC, NOW, tmp_path)
