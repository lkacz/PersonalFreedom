from copy import deepcopy
from types import SimpleNamespace

from PySide6 import QtCore, QtWidgets

from hero_reward_preview import HeroRewardPreview
from styled_dialog import ItemRewardDialog


def gear(slot, name, rarity, power):
    return {"slot": slot, "name": name, "rarity": rarity, "power": power, "item_id": name}


def test_preview_reaches_the_exact_new_loadout_after_a_replacement(qtbot):
    boots = gear("Boots", "Ranger Boots", "Rare", 24)
    old_sword = gear("Weapon", "Chipped Sword", "Common", 8)
    new_sword = gear("Weapon", "Dawn Watch Sword", "Epic", 58)
    before = {"Boots": boots, "Weapon": old_sword}
    after = {"Boots": boots, "Weapon": new_sword}
    animated = HeroRewardPreview("warrior", before, after)
    initial = HeroRewardPreview("warrior", before, before)
    final = HeroRewardPreview("warrior", after, after)
    # Compare equipment at the same frame of the hero's idle animation.
    initial._layers[0] = animated._layers[0]
    final._layers[0] = animated._layers[0]

    for preview in (animated, initial, final):
        qtbot.addWidget(preview)
        preview.resize(400, 232)
        preview.show()
    animated._animation.pause()

    def frame(elapsed):
        animated._animation.setCurrentTime(elapsed)
        return animated.grab().toImage()

    assert frame(0) == initial.grab().toImage()
    assert frame(270) != frame(0)
    assert frame(530) != final.grab().toImage()
    assert frame(animated._animation.duration()) == final.grab().toImage()


def test_reward_labels_only_the_actual_auto_equipped_item_and_keeps_continue_visible(qtbot):
    boots = gear("Boots", "Hydration Boots", "Common", 7)
    spare = gear("Boots", "Spare Boots", "Rare", 25)
    weapon = gear("Weapon", "Dull Wrench", "Common", 6)
    before = {"Weapon": weapon}
    after = {"Weapon": weapon, "Boots": boots}
    dialog = ItemRewardDialog(
        items_earned=[boots, spare],
        equipped=before,
        equipped_after=after,
        auto_equipped_slots=["Boots"],
        adhd_buster={"active_story": "robot"},
        show_celebration=False,
    )
    qtbot.addWidget(dialog)
    dialog._dialog_scroll_area.setMaximumHeight(220)
    dialog.show()

    cards = dialog.findChildren(QtWidgets.QFrame, "itemRewardCard")
    statuses = [[label.text() for label in card.findChildren(QtWidgets.QLabel)] for card in cards]
    assert "✓ Auto-equipped" in statuses[0]
    assert "✓ Auto-equipped" not in statuses[1]
    assert any("Currently equipped" in line for line in statuses[1])
    assert "Dull Wrench" in dialog._hero_preview.toolTip()
    assert dialog._hero_preview._animation.state() == QtCore.QAbstractAnimation.Running
    assert len(dialog.findChildren(QtWidgets.QScrollArea)) == 1
    continue_button = next(button for button in dialog.findChildren(QtWidgets.QPushButton) if "Continue" in button.text())
    assert continue_button.isVisible()
    assert not dialog._dialog_scroll_area.isAncestorOf(continue_button)


def test_equipping_a_reward_refreshes_the_hero_with_replacement_layers(qtbot):
    original = gear("Weapon", "Chipped Sword", "Common", 8)
    reward = gear("Weapon", "Dawn Watch Sword", "Epic", 58)
    profile = {"active_story": "warrior", "equipped": {"Weapon": original}}

    def equip_item(slot, item):
        profile["equipped"][slot] = deepcopy(item)
        return True

    dialog = ItemRewardDialog(
        items_earned=[reward], game_state=SimpleNamespace(adhd_buster=profile, equip_item=equip_item),
        show_celebration=False,
    )
    qtbot.addWidget(dialog)
    dialog.show()
    assert dialog._hero_preview._animation.state() == QtCore.QAbstractAnimation.Stopped
    button = next(button for button in dialog.findChildren(QtWidgets.QPushButton) if button.text() == "Equip This Item")
    qtbot.mouseClick(button, QtCore.Qt.LeftButton)

    assert profile["equipped"]["Weapon"] == reward
    preview = dialog._hero_preview
    assert preview._animation.state() == QtCore.QAbstractAnimation.Running
    transition, = (layer for layer in preview._layers if layer.start_ms is not None)
    assert transition.previous is not None and transition.current is not None
    assert reward["name"] in preview.toolTip()
