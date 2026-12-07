from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import focus_blocker_qt as ui
from game_state import GameStateManager


def gear(name, **fields):
    return {"name": name, "slot": "Helmet", "rarity": "Common", **fields}


@pytest.fixture
def state():
    blocker = SimpleNamespace(adhd_buster={"inventory": [], "equipped": {}, "coins": 100}, save_config=Mock())
    return GameStateManager(blocker)


@pytest.mark.parametrize("batch", [False, True])
def test_reward_overflow_preserves_equipped_and_order(state, monkeypatch, batch):
    monkeypatch.setattr(state, "get_max_inventory_size", lambda: 3)
    state.inventory.extend([gear("Worn"), gear("Old"), gear("Recent")])
    state.equipped["Helmet"] = deepcopy(state.inventory[0])
    if batch:
        state.award_items_batch([gear("Reward")])
    else:
        state.add_item(gear("Reward"))
    state.swap_equipped_item("Helmet", None)
    assert [item["name"] for item in state.inventory] == ["Worn", "Recent", "Reward"]


def test_unequip_recovers_gear_evicted_in_earlier_versions(state):
    state.equipped["Helmet"] = gear("Missing", item_id="missing")
    state.swap_equipped_item("Helmet", None)
    assert [item["item_id"] for item in state.inventory] == ["missing"]


@pytest.mark.parametrize("timestamp", [None, "2026-03-05T12:00:00"])
def test_sale_prices_distinct_legacy_copies_and_preserves_equipment(state, monkeypatch, timestamp):
    item = gear("Helm")
    if timestamp:
        item["obtained_at"] = timestamp
    state.inventory.extend(deepcopy(item) for _ in range(4))
    state.equipped["Helmet"] = deepcopy(item)
    dialog = SimpleNamespace(blocker=state._blocker, game_state=state, _calculate_coin_value=lambda *_: 10,
                             parent=lambda: None)
    monkeypatch.setattr(ui, "show_question", lambda *_: ui.QtWidgets.QMessageBox.Yes)
    monkeypatch.setattr(ui, "show_info", lambda *_: None)
    ui.SellItemsDialog._sell_by_tier(dialog, "Common")
    assert state.coins == 130
    assert [item["item_id"] for item in state.inventory] == [state.equipped["Helmet"]["item_id"]]
    assert state._blocker.save_config.call_count == 1


def test_changed_sale_is_rejected_without_credit(state):
    state.inventory.extend([gear("A"), gear("B")])
    selection = state.sellable_inventory()
    state.bulk_remove_items(selection[1:])
    assert not state.sell_inventory_items(selection, 20)
    assert state.coins == 100
    assert state.inventory == selection[:1]


@pytest.mark.parametrize("selected", [(1, 2), (0, 1)])
def test_merge_dialog_uses_owned_items_after_reward(state, monkeypatch, selected, qapp):
    import merge_dialog

    monkeypatch.setattr(state, "get_max_inventory_size", lambda: 4)
    state.inventory.extend([gear("Old"), gear("One"), gear("Two"), gear("Treasure", rarity="Legendary")])
    items = state.sellable_inventory()
    tab = SimpleNamespace(blocker=state._blocker, _game_state=state,
                          merge_selected=[items[i] for i in selected], _refresh_inventory=Mock())
    class MergeAfterReward(merge_dialog.LuckyMergeDialog):
        def __init__(self, *args, **kwargs):
            kwargs["parent"] = None
            super().__init__(*args, **kwargs)

        def exec(self):
            state.award_items_batch([gear("Reward")], auto_equip=False)
            self.execute_merge()
            return self.result()

        def _show_result(self):
            self.accept()

    monkeypatch.setattr(ui, "GAMIFICATION_AVAILABLE", True)
    monkeypatch.setattr(ui.QtWidgets.QMessageBox, "warning", Mock())
    monkeypatch.setattr(merge_dialog, "MergeTwoStageLotteryDialog",
                        Mock(return_value=Mock(success_roll=0.1, tier_roll=50, celestial_roll=None)))
    monkeypatch.setattr(merge_dialog, "perform_lucky_merge",
                        lambda *_, **kw: {"success": True, "result_item": gear("Merged")})
    monkeypatch.setattr(merge_dialog, "LuckyMergeDialog", MergeAfterReward)
    ui.ADHDBusterTab._do_merge(tab)
    if 0 in selected:
        assert state.coins == 100
        assert [i["name"] for i in state.inventory] == ["One", "Two", "Treasure", "Reward"]
    else:
        assert state.coins == 50
        assert [i["name"] for i in state.inventory] == ["Treasure", "Reward", "Merged"]


def test_salvaged_merge_commits_all_costs_together(state):
    state.inventory.extend([gear("A"), gear("B")])
    items = state.sellable_inventory()
    assert not state.perform_merge(items, None, False, cost=101, salvaged_item=items[0])
    assert state.coins == 100
    assert state.inventory == items
    assert state.perform_merge(items, None, False, cost=90, salvaged_item=items[0])
    assert state.coins == 10
    assert state.inventory == items[:1]
    assert state._blocker.save_config.call_count == 1


def test_daily_gear_losing_roll_persists_across_relaunch(state, monkeypatch):
    import random

    profile = state._blocker
    profile.adhd_buster["first_launch_complete"] = True
    snapshot = {}
    profile.save_config.side_effect = lambda: snapshot.update(deepcopy(profile.adhd_buster))
    clock = Mock(side_effect=["2026-12-07", "2026-12-07", "2026-12-08"])
    roll = Mock(side_effect=[0.99, 0.99])
    monkeypatch.setattr(ui, "get_work_day_date", clock)
    monkeypatch.setattr(ui, "GAMIFICATION_AVAILABLE", True)
    monkeypatch.setattr(ui, "is_gamification_enabled", lambda _: True)
    monkeypatch.setattr(random, "random", roll)
    window = SimpleNamespace(blocker=profile)
    ui.FocusBlockerWindow._check_daily_gear_reward(window)
    profile.adhd_buster = deepcopy(snapshot)
    ui.FocusBlockerWindow._check_daily_gear_reward(window)
    ui.FocusBlockerWindow._check_daily_gear_reward(window)
    assert roll.call_count == 2
    assert snapshot["last_daily_gear_roll"] == "2026-12-08"
