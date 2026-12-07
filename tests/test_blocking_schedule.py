import json
from datetime import datetime

import pytest

import core_logic
from core_logic import BlockerCore


@pytest.fixture
def blocker(tmp_path, monkeypatch):
    monkeypatch.setattr(core_logic, "APP_DIR", tmp_path)
    return BlockerCore("Schedule")


def test_overnight_and_overlapping_rules_are_one_window(blocker):
    blocker.add_schedule([6], "22:30", "1:15")
    blocker.add_schedule([0], "1:00", "2:30")
    blocker.add_schedule([0], "2:30", "3:45")
    blocker.add_schedule([0], "3:46", "4:00")
    end = datetime(2026, 12, 7, 3, 45)
    for now in (datetime(2026, 12, 6, 22, 30), datetime(2026, 12, 7, 0, 0),
                datetime(2026, 12, 7, 2, 30), datetime(2026, 12, 7, 3, 44, 59)):
        assert blocker.get_scheduled_block_end(now) == end
    assert blocker.get_scheduled_block_end(datetime(2026, 12, 6, 22, 29, 59)) is None
    assert blocker.get_scheduled_block_end(end) is None
    assert blocker.get_scheduled_block_end(datetime(2026, 12, 7, 3, 46)) == datetime(2026, 12, 7, 4)


def test_full_week_and_paused_rule(blocker):
    blocker.add_schedule(list(range(7)), "00:00", "12:00")
    afternoon = blocker.add_schedule(list(range(7)), "12:00", "00:00")
    assert blocker.get_scheduled_block_end(datetime(2026, 12, 6, 15, 5)) == datetime.max
    assert blocker.toggle_schedule(afternoon) is False
    assert blocker.get_scheduled_block_end(datetime(2026, 12, 6, 15, 5)) is None
    assert blocker.get_scheduled_block_end(datetime(2026, 12, 6, 9)) == datetime(2026, 12, 6, 12)


def test_load_keeps_valid_legacy_rules_and_rejects_bad_backup(blocker):
    legacy = {"days": [6, 6], "start_time": "23:59", "end_time": "23:59"}
    blocker.config_path.write_text(json.dumps({"schedules": [None, legacy]}), encoding="utf-8")
    blocker.load_config()
    assert len(blocker.schedules) == 1
    assert blocker.schedules[0]["id"]
    assert blocker.schedules[0]["days"] == [6]
    assert blocker.get_scheduled_block_end(datetime(2026, 12, 6, 23, 59)) == datetime(2026, 12, 7)
    assert blocker.get_scheduled_block_end(datetime(2026, 12, 7)) is None
    with pytest.raises(ValueError):
        blocker.load_config(strict=True)


def test_schedule_edits_persist_or_roll_back(blocker, monkeypatch):
    assert blocker.add_schedule([True], "8:00", "09:00") is None
    assert blocker.add_schedule([0], "8:00", "08:00") is None
    identifier = blocker.add_schedule([0], "8:00", "09:00")
    previous = json.loads(blocker.config_path.read_text(encoding="utf-8"))["schedules"]
    assert previous[0]["id"] == identifier
    monkeypatch.setattr(blocker, "save_config", lambda: False)
    assert blocker.remove_schedule(identifier) is False
    assert blocker.toggle_schedule(identifier) is None
    assert blocker.add_schedule([6], "14:00", "15:00") is None
    assert blocker.schedules == previous
