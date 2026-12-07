import json
from datetime import datetime
from unittest.mock import Mock

import pytest
from PySide6 import QtCore, QtWidgets

import core_logic
import focus_blocker_qt as ui
import gamification
import styled_dialog


@pytest.fixture
def profile(monkeypatch, tmp_path):
    monkeypatch.setattr(core_logic, "APP_DIR", tmp_path)
    return core_logic.BlockerCore("Health")


def test_delete_weight_button_removes_only_the_selected_row(profile, monkeypatch, qtbot):
    entries = [
        {"date": "2026-03-01", "weight": 78},
        {"date": "2026-03-02", "weight": 77, "note": "morning"},
        {"date": "2026-03-02", "weight": 78, "note": "evening"},
    ]
    profile.weight_entries = entries.copy()
    tab = ui.WeightTab(profile)
    qtbot.addWidget(tab)
    monkeypatch.setattr(ui, "show_question", lambda *args: QtWidgets.QMessageBox.Yes)
    tab.entries_table.cellWidget(0, 4).click()
    assert profile.weight_entries == [entries[0], entries[2]]
    assert core_logic.BlockerCore("Health").weight_entries == profile.weight_entries


def test_weight_reminder_fires_once_and_skips_logged_days(profile, monkeypatch, qtbot):
    tab = ui.WeightTab(profile)
    qtbot.addWidget(tab)
    notify = Mock()
    monkeypatch.setattr(tab, "_show_reminder_notification", notify)
    profile.weight_reminder_enabled = True
    profile.weight_reminder_time = "00:00"
    tab._check_reminder()
    tab._check_reminder()
    notify.assert_called_once()
    today = datetime.now().date().isoformat()
    assert core_logic.BlockerCore("Health").weight_last_reminder_date == today
    profile.weight_last_reminder_date = None
    profile.weight_entries = [{"date": today, "weight": 78}]
    tab._check_reminder()
    notify.assert_called_once()


def test_sleep_log_scores_with_rewards_disabled(profile, monkeypatch, qtbot):
    monkeypatch.setattr(ui, "SLEEP_QUALITY_FACTORS", gamification.SLEEP_QUALITY_FACTORS)
    monkeypatch.setattr(ui, "calculate_sleep_score", gamification.calculate_sleep_score)
    monkeypatch.setattr(ui, "GAMIFICATION_AVAILABLE", True)
    monkeypatch.setattr(ui, "is_gamification_enabled", lambda _: False)
    rewards = Mock(side_effect=AssertionError("unexpected reward"))
    monkeypatch.setattr(ui, "check_all_sleep_rewards", rewards)
    monkeypatch.setattr(styled_dialog, "styled_info", lambda *args: None)
    tab = ui.SleepTab(profile)
    qtbot.addWidget(tab)
    tab.bedtime_edit.setTime(QtCore.QTime(23, 0))
    tab.wake_edit.setTime(QtCore.QTime(7, 0))
    tab.quality_combo.setCurrentIndex(tab.quality_combo.findData("good"))
    tab._log_sleep()
    assert json.loads(profile.config_path.read_text(encoding="utf-8"))["sleep_entries"][0]["score"] == 88
    rewards.assert_not_called()


def test_loading_legacy_sleep_history_recovers_only_reconstructible_zero_scores(profile):
    entry = {"date": "2025-11-01", "bedtime": "23:00", "sleep_hours": 8,
             "quality": "good", "disruptions": ["none"], "score": 0}
    profile.sleep_entries = [entry, dict(entry, score=75), dict(entry, sleep_hours=2), dict(entry, quality=None)]
    profile.save_config()
    recovered = core_logic.BlockerCore("Health")
    assert [row["score"] for row in recovered.sleep_entries] == [88, 75, 0, 0]
    recovered.save_config()
    assert json.loads(profile.config_path.read_text(encoding="utf-8"))["sleep_entries"] == recovered.sleep_entries


@pytest.mark.parametrize(("logged_times", "now", "remaining", "glasses"), [
    (["23:45", "00:30"], "2026-03-03 00:31", 119, 2),
    (["00:30", "23:45"], "2026-03-03 02:30", 0, 2),
    (["04:59"], "2026-03-03 05:00", 119, 0),
    (["12:00"], "2026-03-02 12:01", 119, 1),
])
def test_water_cooldown_uses_wall_time_across_midnight_and_daily_reset(logged_times, now, remaining, glasses):
    entries = [{"date": "2026-03-02", "time": t, "glasses": 1} for t in logged_times]
    result = gamification.can_log_water(entries, current_time=now)
    assert result["can_log"] is (remaining == 0)
    assert result["minutes_remaining"] == remaining
    assert result["glasses_today"] == glasses
