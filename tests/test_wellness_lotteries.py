from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PySide6 import QtCore, QtWidgets

import core_logic
import eye_protection_tab as eyes
import focus_blocker_qt as ui
import game_state
import gamification as game
import lottery_animation as animations
import styled_dialog


@pytest.fixture
def profile(monkeypatch, tmp_path):
    monkeypatch.setattr(core_logic, "APP_DIR", tmp_path)
    monkeypatch.setattr(ui, "GAMIFICATION_AVAILABLE", True)
    monkeypatch.setattr(ui, "CITY_AVAILABLE", False)
    monkeypatch.setattr(ui, "is_gamification_enabled", lambda _: True)
    monkeypatch.setattr(ui, "sync_hero_data", game.sync_hero_data)
    monkeypatch.setattr(ui, "generate_item", game.generate_item)
    monkeypatch.setattr(ui, "show_info", lambda *args: None)
    monkeypatch.setattr(QtCore.QTimer, "singleShot", lambda *args: None)
    monkeypatch.setattr(styled_dialog.ItemRewardDialog, "exec", lambda self: 1)
    monkeypatch.setattr(styled_dialog, "styled_info", lambda *args: None)
    return core_logic.BlockerCore("Wellness")


def test_weight_floor_is_the_item_revealed_and_saved(profile, monkeypatch, qtbot):
    reward = game.check_weight_entry_rewards(
        [{"weight": 89.1, "date": "2026-01-01"}], 89.0, "2026-01-02", height_cm=170,
        adhd_buster=profile.adhd_buster,
    )
    expected = reward["daily_reward"]
    assert expected["rarity"] in ("Rare", "Epic", "Legendary")
    tab = ui.WeightTab(profile)
    qtbot.addWidget(tab)
    tab.game_state = game_state.GameStateManager(profile)
    revealed = []
    monkeypatch.setattr(animations.WeightLotteryDialog, "exec", lambda dialog: revealed.append(dialog.item))
    monkeypatch.setattr(game, "roll_daily_weight_reward_outcome", Mock(side_effect=AssertionError("second roll")))
    tab._process_rewards(reward)
    assert revealed == [expected]
    saved = core_logic.BlockerCore("Wellness").adhd_buster["inventory"][-1]
    assert (saved["name"], saved["rarity"]) == (expected["name"], expected["rarity"])


def test_sleep_edit_and_relog_do_not_award_more_gear(profile, monkeypatch, qtbot):
    monkeypatch.setattr(ui, "SLEEP_QUALITY_FACTORS", game.SLEEP_QUALITY_FACTORS)
    monkeypatch.setattr(ui, "calculate_sleep_score", game.calculate_sleep_score)
    monkeypatch.setattr(ui, "check_all_sleep_rewards", game.check_all_sleep_rewards)
    monkeypatch.setattr(ui, "show_question", lambda *args: QtWidgets.QMessageBox.Yes)
    monkeypatch.setattr(animations.SleepLotteryDialog, "exec", lambda self: 1)
    tab = ui.SleepTab(profile)
    qtbot.addWidget(tab)
    tab.game_state = game_state.GameStateManager(profile)
    tab.bedtime_edit.setTime(QtCore.QTime(23, 0))
    tab.wake_edit.setTime(QtCore.QTime(7, 0))
    tab.quality_combo.setCurrentIndex(tab.quality_combo.findData("good"))
    tab._log_sleep()
    before = len(profile.adhd_buster["inventory"])
    assert before > 0
    tab._log_sleep()
    assert len(profile.sleep_entries) == 1
    tab._delete_entry(0)
    tab._log_sleep()
    assert len(profile.sleep_entries) == 1
    assert len(core_logic.BlockerCore("Wellness").adhd_buster["inventory"]) == before


def test_bedtime_claim_is_drawn_once_in_an_overnight_window(profile, monkeypatch, qtbot):
    class Clock(datetime):
        instant = datetime(2026, 1, 1, 23, 59)

        @classmethod
        def now(cls, tz=None):
            return cls.instant

    import random
    monkeypatch.setattr(ui, "datetime", Clock)
    tab = ui.SleepTab(profile)
    qtbot.addWidget(tab)
    tab.game_state = game_state.GameStateManager(profile)
    draw = Mock(return_value=["Rare"])
    monkeypatch.setattr(random, "choices", draw)
    monkeypatch.setattr(ui, "generate_item", lambda rarity, **kwargs: {"name": "Bedtime gear", "rarity": rarity, "slot": "Helmet", "power": 1})
    monkeypatch.setattr(ui, "show_question", lambda *args: QtWidgets.QMessageBox.No)
    tab._update_sleep_now_preview()
    tab._go_to_sleep_now()
    draw.assert_not_called()
    monkeypatch.setattr(ui, "show_question", lambda *args: QtWidgets.QMessageBox.Yes)
    warning = Mock()
    monkeypatch.setattr(ui, "show_warning", warning)
    with monkeypatch.context() as failed_disk:
        failed_disk.setattr(profile, "save_config", lambda *args, **kwargs: False)
        tab._go_to_sleep_now()
    warning.assert_called_once()
    assert not tab._sleep_now_claimed(Clock.instant)
    assert profile.adhd_buster["inventory"] == []
    draw.reset_mock()
    tab._go_to_sleep_now()
    Clock.instant = datetime(2026, 1, 2, 0, 1)
    tab._update_sleep_now_preview()
    assert not tab.sleep_now_btn.isEnabled()
    tab._go_to_sleep_now()
    draw.assert_called_once()
    assert core_logic.BlockerCore("Wellness").adhd_buster["last_sleep_now_window"] == "2026-01-01"
    assert len(profile.adhd_buster["inventory"]) == 1


def test_same_day_workouts_pay_total_minutes_milestone(profile, monkeypatch, qtbot):
    monkeypatch.setattr(ui, "ACTIVITY_TYPES", game.ACTIVITY_TYPES)
    monkeypatch.setattr(ui, "INTENSITY_LEVELS", game.INTENSITY_LEVELS)
    monkeypatch.setattr(ui, "check_all_activity_rewards", game.check_all_activity_rewards)
    monkeypatch.setattr(animations.ActivityLotteryDialog, "exec", lambda self: 1)
    tab = ui.ActivityTab(profile)
    qtbot.addWidget(tab)
    tab.game_state = game_state.GameStateManager(profile)
    tab.duration_spin.setValue(30)
    tab._log_activity()
    tab._log_activity()
    assert core_logic.BlockerCore("Wellness").activity_milestones.count("total_1hr") == 1


def test_hydration_perk_extends_the_last_reward_band(monkeypatch):
    monkeypatch.setattr(game, "get_hydration_daily_cap", lambda _: 6)
    fifth = game.roll_water_reward_outcome(5, success_roll=0.1, tier_roll=50, adhd_buster={})
    sixth = game.roll_water_reward_outcome(6, success_roll=0.1, tier_roll=50, adhd_buster={})
    assert sixth["won"] and sixth["success_rate"] == fifth["success_rate"] == 0.2
    assert sixth["weights"] == fifth["weights"]
    assert game.get_water_reward_rarity(7, adhd_buster={}) == (None, 0.0, None)


def test_overnight_hydration_streak_is_paid_once_and_opt_out_skips_lottery(profile, monkeypatch, qtbot):
    import datetime as datetime_module

    class Clock(datetime):
        instant = datetime(2026, 1, 4, 0, 5)

        @classmethod
        def now(cls, tz=None):
            return cls.instant

    monkeypatch.setattr(datetime_module, "datetime", Clock)
    monkeypatch.setattr("app_utils.datetime", Clock)
    monkeypatch.setattr(ui, "get_hydration_streak_bonus_rarity", game.get_hydration_streak_bonus_rarity)
    monkeypatch.setattr(ui, "can_log_water", game.can_log_water)
    monkeypatch.setattr(game, "get_hydration_daily_cap", lambda _: 6)
    tab = QtWidgets.QWidget()
    qtbot.addWidget(tab)
    tab.blocker = profile
    tab.game_state = game_state.GameStateManager(profile)
    tab._refresh_display = Mock()
    profile.water_entries = [{"date": "2026-01-01", "glasses": 5}, {"date": "2026-01-02", "glasses": 5},
                             {"date": "2026-01-03", "time": "21:00", "glasses": 4}]
    rolls = Mock()
    # PySide inspects QDialog subclasses while registering slots. Keep exec a method.
    monkeypatch.setattr(animations.WaterLotteryDialog, "exec", lambda _: rolls())
    monkeypatch.setattr(animations.WaterLotteryDialog, "get_results", lambda _: (False, None, None, 0))
    ui.HydrationTab._log_water(tab)
    Clock.instant = datetime(2026, 1, 4, 2, 10)
    ui.HydrationTab._log_water(tab)
    assert rolls.call_count == 2
    saved = core_logic.BlockerCore("Wellness")
    assert [item["source"] for item in saved.adhd_buster["inventory"]] == ["hydration_streak"]
    assert game.get_hydration_stats(saved.water_entries)["current_streak"] == 3
    monkeypatch.setattr(ui, "is_gamification_enabled", lambda _: False)
    Clock.instant = datetime(2026, 1, 4, 5, 0)
    ui.HydrationTab._log_water(tab)
    assert rolls.call_count == 2
    assert core_logic.BlockerCore("Wellness").water_entries[-1]["date"] == "2026-01-04"


def test_eye_cap_and_opt_out_record_routines_without_extra_awards(profile, monkeypatch):
    tab = SimpleNamespace(blocker=profile, is_running=True, main_action_btn=Mock(), guidance=Mock(),
                          _roll_routine_reward=Mock(return_value=None), _refresh_chart=Mock(),
                          _update_cooldown_display=Mock(), update_stats_display=Mock(), routine_completed=Mock(),
                          get_daily_cap=lambda: 21, get_daily_count=lambda: profile.stats.get("eye_protection", {}).get("daily_count", 20))
    monkeypatch.setattr(eyes, "is_gamification_enabled", lambda _: False)
    monkeypatch.setattr(game_state, "get_game_state", lambda *args: None)
    eyes.EyeProtectionTab.complete_routine(tab)
    assert profile.stats["eye_protection"]["daily_count"] == 21
    tab.is_running = True
    eyes.EyeProtectionTab.complete_routine(tab)
    tab._roll_routine_reward.assert_not_called()
    assert len(profile.stats["eye_protection"]["history"]) == 1
    assert profile.stats["eye_protection"]["history"][0]["count"] == 21
