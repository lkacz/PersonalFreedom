import json
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PySide6 import QtWidgets

import core_logic
import focus_blocker_qt as ui
import gamification as game
import lottery_animation
import styled_dialog
from game_state import GameStateManager


@pytest.fixture
def window(tmp_path, monkeypatch, qtbot):
    monkeypatch.setattr(core_logic, "APP_DIR", tmp_path)
    monkeypatch.setattr(ui, "GAMIFICATION_AVAILABLE", True)
    for name in ("is_gamification_enabled", "calculate_session_xp", "calculate_rarity_bonuses",
                 "calculate_total_lucky_bonuses"):
        monkeypatch.setattr(ui, name, getattr(game, name))
    owner = QtWidgets.QMainWindow()
    qtbot.addWidget(owner)
    owner.blocker = core_logic.BlockerCore("Lottery")
    owner.game_state = GameStateManager(owner.blocker, owner)
    return owner


@pytest.mark.parametrize("disabled,write_error,win", [
    (False, False, True), (False, False, False), (True, False, False), (False, True, True),
])
def test_priority_result_and_removal_survive_together(window, monkeypatch, disabled, write_error, win):
    blocker = window.blocker
    blocker.priorities = [{"title": "Finish report", "logged_hours": 20}]
    if disabled:
        game.set_story_mode(blocker.adhd_buster, game.STORY_MODE_DISABLED)
    assert blocker.save_config()
    before_coins = window.game_state.coins
    saved = Mock(wraps=blocker.save_config)
    monkeypatch.setattr(blocker, "save_config", saved)
    if write_error:
        monkeypatch.setattr(core_logic, "atomic_write_json", Mock(side_effect=OSError("disk full")))
    question = Mock(return_value=QtWidgets.QMessageBox.Yes)
    monkeypatch.setattr(ui, "show_question", question)
    warning = Mock()
    monkeypatch.setattr(ui, "show_warning", warning)
    lottery = Mock()
    monkeypatch.setattr(lottery_animation, "PriorityLotteryDialog", lottery)
    reward = Mock()
    monkeypatch.setattr(styled_dialog, "ItemRewardDialog", reward)
    equipped_before = dict(window.game_state.equipped)
    roll = game.roll_priority_completion_reward
    draw = Mock(side_effect=lambda *args: roll(*args, win_roll_override=0 if win else 1, rarity_roll_override=42))
    monkeypatch.setattr(game, "roll_priority_completion_reward", draw)
    seen = []
    def observe():
        seen.append(json.loads(blocker.config_path.read_text(encoding="utf-8")))
    lottery.return_value.exec.side_effect = observe
    container = QtWidgets.QWidget(window)
    dialog = ui.PrioritiesDialog(blocker, parent=container)
    dialog._complete_priority(0)
    restored = core_logic.BlockerCore("Lottery")
    assert saved.call_count == 1
    assert draw.call_count == int(not disabled)
    assert warning.call_count == int(write_error)
    assert len(seen) == int(not disabled and not write_error)
    assert ("Lucky Gift" in question.call_args.args[2]) == (not disabled)
    if write_error:
        assert restored.priorities == blocker.priorities == [{"title": "Finish report", "logged_hours": 20}]
        assert window.game_state.coins == before_coins
    else:
        assert restored.priorities == blocker.priorities == []
        assert restored.adhd_buster["coins"] == before_coins + (0 if disabled else 100)
        if seen:
            assert seen[0]["priorities"] == []
            assert seen[0]["adhd_buster"]["coins"] == before_coins + 100
            if win:
                item = lottery.call_args.kwargs["pre_rolled_result"]["item"]
                assert item in restored.adhd_buster["inventory"]
                payload = reward.call_args.kwargs
                assert payload["equipped"] == equipped_before
                assert payload["equipped_after"] == restored.adhd_buster["equipped"]
                assert payload["auto_equipped_slots"] == [item["slot"]]
                assert payload["items_earned"] == [item]
        dialog._complete_priority(0)
        assert saved.call_count == 1


def test_preview_shows_gated_odds_and_bonus_without_drawing(window, monkeypatch):
    blocker = window.blocker
    monkeypatch.setattr(game.random, "random", Mock(side_effect=AssertionError("preview rolled")))
    preview = ui.LogPastSessionDialog(blocker, window)
    preview._set_duration(240)
    assert "Rare 100%" in preview.preview_label.text()
    assert "Legendary" not in preview.preview_label.text()
    for minutes, chance in [(420, 20), (480, 50)]:
        preview._set_duration(minutes)
        assert f"Bonus gear chance: {chance}%" in preview.preview_label.text()
    game.set_story_mode(blocker.adhd_buster, game.STORY_MODE_DISABLED)
    preview._set_duration(60)
    assert "60 minutes" in preview.preview_label.text() and "gear" not in preview.preview_label.text().lower()


def test_stale_priority_editor_cannot_restore_or_claim_a_completed_task(window, monkeypatch):
    profile = window.blocker
    profile.priorities = [{"title": "Finish report", "logged_hours": "10"}]
    stale = ui.PrioritiesDialog(profile, parent=window)
    current = ui.PrioritiesDialog(profile, parent=window)
    monkeypatch.setattr(ui, "show_question", Mock(return_value=QtWidgets.QMessageBox.Yes))
    monkeypatch.setattr(ui, "show_warning", Mock())
    monkeypatch.setattr(lottery_animation, "PriorityLotteryDialog", Mock())
    monkeypatch.setattr(styled_dialog, "ItemRewardDialog", Mock())
    coins = window.game_state.coins
    current._complete_priority(0)
    stale._complete_priority(0)
    assert not stale._save_priorities(show_feedback=False)
    restored = core_logic.BlockerCore("Lottery")
    assert restored.priorities == []
    assert restored.adhd_buster["coins"] == coins + 100


@pytest.mark.parametrize("minutes,draw,drops", [(419, 1, 1), (420, 20, 2), (420, 21, 1),
                                                   (480, 50, 2), (480, 51, 1)])
def test_focus_pays_the_revealed_primary_and_independent_bonus(window, monkeypatch, minutes, draw, drops):
    blocker = window.blocker
    blocker.adhd_buster["diary"] = [{"date": datetime.now().date().isoformat()}]
    primary = game.generate_item(rarity="Rare", story_id="warrior")
    focus = Mock()
    focus.return_value.get_results.return_value = ("Rare", primary)
    monkeypatch.setattr(lottery_animation, "FocusTimerLotteryDialog", focus)
    monkeypatch.setattr(game.random, "randint", lambda first, last: min(last, max(first, draw)))
    reward = Mock()
    monkeypatch.setattr(styled_dialog, "ItemRewardDialog", reward)
    monkeypatch.setattr(ui, "EnhancedLevelUpDialog", Mock())
    tab = SimpleNamespace(blocker=blocker, window=lambda: window, _show_stats_dialog=Mock(),
                          _check_entitidex_encounter=Mock())
    tab._session_dialog_parent = lambda: ui.TimerTab._session_dialog_parent(tab)
    equipped_before = dict(window.game_state.equipped)
    ui.TimerTab._give_session_rewards(tab, minutes, is_strategic=False, is_perfect=False)
    payload = reward.call_args.kwargs
    shown = payload["items_earned"]
    assert focus.call_count == 1
    assert len(shown) == drops and shown[0] == primary
    if drops == 2:
        assert shown[1]["is_bonus"] and shown[1]["rarity"] == "Rare"
        assert shown[1]["item_id"] != primary["item_id"]
    restored = core_logic.BlockerCore("Lottery")
    assert restored.adhd_buster["inventory"] == shown
    assert payload["equipped"] == equipped_before
    assert payload["equipped_after"] == restored.adhd_buster["equipped"]
    assert set(payload["auto_equipped_slots"]) == {item["slot"] for item in shown}
