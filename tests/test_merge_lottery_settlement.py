import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PySide6 import QtCore, QtTest, QtWidgets

import gamification
import lottery_animation
import merge_dialog as merge
from game_state import GameStateManager


@pytest.fixture
def inventory(tmp_path, monkeypatch, qapp):
    profile_file = tmp_path / "profile.json"
    parts = [{"item_id": name, "name": name, "rarity": "Common", "slot": "Helmet"} for name in ("a", "b")]
    data = {"coins": 200, "inventory": list(parts), "equipped": {}}
    profile = SimpleNamespace(adhd_buster=data, save_config=lambda: profile_file.write_text(json.dumps(data)))
    state = GameStateManager(profile)
    monkeypatch.setattr(lottery_animation, "save_dialog_geometry", Mock())
    monkeypatch.setattr(merge, "calculate_merge_scrap", lambda *_, **kw: (0, ""))
    dialog = merge.LuckyMergeDialog(parts, 0, {}, player_coins=200, adhd_buster=data, game_state=state)
    monkeypatch.setattr(dialog, "_show_result", Mock())
    return dialog, state, profile_file


def reveal_roll(monkeypatch, success_roll, observe):
    class Reveal:
        def __init__(self, _roll, threshold, **kwargs):
            self.success_roll = success_roll
            self.tier_roll = 50
            self.celestial_roll = None
            self.threshold = threshold

        def exec_(self):
            observe(self.threshold)
            return QtWidgets.QDialog.Rejected

        def deleteLater(self):
            pass

    monkeypatch.setattr(merge, "MergeTwoStageLotteryDialog", Reveal)


@pytest.mark.parametrize("roll, won", [(0.23, True), (0.90, False)])
def test_closing_reveal_keeps_first_result_on_disk(inventory, monkeypatch, roll, won):
    dialog, state, path = inventory
    reads = []
    reveal_roll(monkeypatch, roll, lambda _: reads.append(json.loads(path.read_text())))
    dialog.execute_merge()
    dialog.execute_merge()
    assert len(reads) == 1
    assert reads[0]["coins"] == state.coins == 150
    assert len(reads[0]["inventory"]) == int(won)
    if won:
        assert reads[0]["inventory"][0]["item_id"] == dialog.merge_result["result_item"]["item_id"]
    assert dialog.merge_result["success"] is won


def test_failed_save_keeps_inputs_and_does_not_reveal(inventory, monkeypatch):
    dialog, state, path = inventory
    reveal = Mock()
    reveal_roll(monkeypatch, 0.1, reveal)
    monkeypatch.setattr(QtWidgets.QMessageBox, "warning", Mock())
    monkeypatch.setattr(state._blocker, "save_config", lambda: False)
    dialog.execute_merge()
    assert not reveal.called
    assert not path.exists()
    assert state.coins == 200 and [item["item_id"] for item in state.inventory] == ["a", "b"]


def test_real_escape_after_failed_reveal_preserves_loss(inventory, monkeypatch):
    dialog, state, path = inventory
    labels = []

    class EscapeAfterLoss(lottery_animation.MergeTwoStageLotteryDialog):
        def __init__(self, _roll, *args, **kwargs):
            super().__init__(0.99, *args, **kwargs)

        def exec_(self):
            def close_reveal():
                self._on_stage2_complete()
                labels.append(self.stage2_result.text())
                QtTest.QTest.keyClick(self, QtCore.Qt.Key_Escape)

            QtCore.QTimer.singleShot(0, close_reveal)
            return self.exec()

    monkeypatch.setattr(merge, "MergeTwoStageLotteryDialog", EscapeAfterLoss)
    monkeypatch.setattr(lottery_animation, "_play_lottery_result_sound", Mock())
    dialog.execute_merge()
    assert labels == ["FAILED"]
    assert not dialog.merge_result["success"] and state.inventory == []
    assert json.loads(path.read_text())["coins"] == 150


def test_legendary_preview_reports_conditional_odds(inventory, monkeypatch):
    import focus_blocker_qt as ui

    dialog, state, _path = inventory
    for item in dialog.items:
        item["rarity"] = "Legendary"
    tab = SimpleNamespace(blocker=state._blocker, _inv_model=SimpleNamespace(selected_items=lambda: dialog.items),
                          merge_btn=Mock(), merge_rate_lbl=QtWidgets.QLabel(), merge_warn_lbl=Mock(),
                          _session_active=False, _is_item_equipped=lambda *_: False)
    monkeypatch.setattr(ui, "GAMIFICATION_AVAILABLE", True)
    for name in ("is_merge_worthwhile", "get_merge_result_rarity", "calculate_merge_success_rate"):
        monkeypatch.setattr(ui, name, getattr(gamification, name))
    ui.ADHDBusterTab._update_merge_selection(tab)
    assert tab.merge_rate_lbl.text() == "25% merge success · Rare to Legendary"
    assert tab.merge_rate_lbl.toolTip() == "On success: Rare 5%, Epic 15%, Legendary 80%"


def test_paid_retry_uses_the_quoted_threshold_and_single_charge(inventory, monkeypatch):
    dialog, state, path = inventory
    reveal_roll(monkeypatch, 0.27, lambda _: None)
    dialog.execute_merge()
    assert state.coins == 150 and not dialog.merge_result["success"]

    def choose_retry(message):
        button = next(b for b in message.findChildren(QtWidgets.QPushButton) if "Retry" in b.text())
        assert "50" in button.text() and "30%" in button.text()
        button.click()
        return message.result()

    monkeypatch.setattr(QtWidgets.QDialog, "exec_", choose_retry)
    dialog._show_failure_dialog()
    thresholds = []
    reveal_roll(monkeypatch, 0.28, thresholds.append)
    dialog.execute_merge()
    assert thresholds == [pytest.approx(0.30)]
    assert dialog.merge_result["success"]
    assert json.loads(path.read_text())["coins"] == state.coins == 100
    assert len(state.inventory) == 1


def test_paid_retry_keeps_existing_success_ceiling(inventory, monkeypatch):
    dialog, state, _path = inventory
    dialog.items_merge_luck = 64
    reveal_roll(monkeypatch, 0.91, lambda _: None)
    dialog.execute_merge()
    assert dialog.success_rate == pytest.approx(0.89)

    def choose_retry(message):
        button = next(b for b in message.findChildren(QtWidgets.QPushButton) if "Retry" in b.text())
        assert "90%" in button.text()
        button.click()
        return message.result()

    monkeypatch.setattr(QtWidgets.QDialog, "exec_", choose_retry)
    dialog._show_failure_dialog()
    quoted = []
    reveal_roll(monkeypatch, 0.91, quoted.append)
    dialog.execute_merge()
    assert quoted == [pytest.approx(0.90)] and not dialog.merge_result["success"]
    assert state.coins == 100


@pytest.mark.parametrize("recovery, expected_coins", [("Save Random Item", 100), ("Claim", 50)])
def test_paid_recovery_grants_one_item(inventory, monkeypatch, recovery, expected_coins):
    dialog, state, path = inventory
    reveal_roll(monkeypatch, 0.27, lambda _: None)
    dialog.execute_merge()
    monkeypatch.setattr(dialog, "_show_success_dialog", Mock())

    def choose(message):
        button = next(b for b in message.findChildren(QtWidgets.QPushButton) if recovery in b.text())
        button.click()
        return message.result()

    monkeypatch.setattr(QtWidgets.QDialog, "exec_", choose)
    monkeypatch.setattr(QtWidgets.QDialog, "exec", lambda self: QtWidgets.QDialog.Accepted)
    dialog._show_failure_dialog()
    saved = json.loads(path.read_text())
    assert saved["coins"] == state.coins == expected_coins
    assert len(saved["inventory"]) == 1
    if recovery == "Save Random Item":
        assert saved["inventory"][0]["item_id"] in {"a", "b"}


def test_entity_merge_success_counted_once(inventory, monkeypatch):
    dlg, state, _path = inventory
    state.adhd_buster["entitidex"] = {"collected_entity_ids": ["scientist_002"]}
    perks = gamification.get_entity_merge_perk_contributors(state.adhd_buster)
    dialog = merge.LuckyMergeDialog(dlg.items, 0, {}, player_coins=200,
                                    entity_perks=perks, adhd_buster=state.adhd_buster, game_state=state)
    assert dialog.base_success_rate == pytest.approx(0.26)
    assert dialog.city_merge_bonus == 0
    monkeypatch.setattr(dialog, "_show_result", Mock())
    thresholds = []
    reveal_roll(monkeypatch, 0.265, thresholds.append)
    dialog.execute_merge()
    assert thresholds == [pytest.approx(0.26)] and not dialog.merge_result["success"]


@pytest.mark.parametrize("roll, recovery, expected", [(0.28, 1, "Rare"), (0.99, 0.10, "Uncommon"), (0.99, 0.3, None)])
def test_exceptional_only_push_perks_and_persisted_prize(inventory, monkeypatch, roll, recovery, expected):
    dlg, state, path = inventory
    reveal_roll(monkeypatch, 0.1, lambda _: None)
    dlg.execute_merge()
    assert state.inventory[0]["rarity"] == "Uncommon"
    state.adhd_buster["entitidex"] = {"exceptional_entities": {"scientist_007": {}, "scholar_009": {}}}
    monkeypatch.setattr(dlg, "_show_success_dialog", Mock())
    monkeypatch.setattr(dlg, "_show_item_saved_dialog", Mock())
    monkeypatch.setattr(dlg, "_show_push_luck_failure_dialog", Mock())

    def outcome(**terms):
        assert terms == {"success_threshold": pytest.approx(0.30), "item_save_threshold": 0.20}
        return gamification.roll_push_your_luck_outcome(**terms, success_roll=roll, item_save_roll=recovery)

    monkeypatch.setattr(merge, "roll_push_your_luck_outcome", outcome)
    saved_prizes = []
    animation = Mock(exec_=lambda: saved_prizes.extend(json.loads(path.read_text())["inventory"]))
    monkeypatch.setattr(merge, "MergeRollAnimationDialog", Mock(return_value=animation))
    dlg._execute_push_your_luck()
    assert [item["rarity"] for item in saved_prizes] == ([expected] if expected else [])
    assert state.coins == 150
