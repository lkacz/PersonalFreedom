import pytest
from PySide6 import QtCore, QtGui, QtWidgets

import lottery_animation
from styled_dialog import ScrollableDialog, StyledDialog, StyledInputDialog, StyledMessageBox


def test_tiny_dialog_grows_to_fit_its_controls(qtbot):
    dialog = ScrollableDialog()
    qtbot.addWidget(dialog)
    layout = QtWidgets.QVBoxLayout(dialog)
    layout.addWidget(QtWidgets.QLabel("Reward ready"))
    button = QtWidgets.QPushButton("Continue")
    layout.addWidget(button)
    dialog.resize(1, 1)

    dialog.show()

    assert dialog.height() >= layout.sizeHint().height()
    assert button.isVisible() and button.width() >= button.sizeHint().width()


def test_long_styled_dialog_can_scroll_to_its_action(qtbot):
    dialog = StyledMessageBox(title="Reward details", message="A long message about the reward. " * 500)
    qtbot.addWidget(dialog)
    dialog.show()
    body = dialog.findChild(QtWidgets.QScrollArea)
    assert dialog.screen().availableGeometry().contains(dialog.frameGeometry())
    assert body.verticalScrollBar().maximum() > 0

    body.verticalScrollBar().setValue(body.verticalScrollBar().maximum())
    button = next(button for button in body.findChildren(QtWidgets.QPushButton) if button.text() == "OK")
    button_rect = QtCore.QRect(button.mapTo(body.viewport(), QtCore.QPoint()), button.size())
    assert body.viewport().rect().contains(button_rect)


def test_styled_dialog_lets_a_wide_combo_box_keep_its_content_width(qtbot):
    class ChoiceDialog(StyledDialog):
        def _build_content(self, layout):
            self.combo = QtWidgets.QComboBox()
            self.combo.addItems(["Long choice " * 24, "Short choice"])
            layout.addWidget(self.combo)

    dialog = ChoiceDialog()
    qtbot.addWidget(dialog)
    dialog.show()
    assert dialog.combo.width() >= dialog.combo.minimumSizeHint().width()


def test_styled_input_keeps_the_input_focused(qtbot):
    dialog = StyledInputDialog(default_value="Selected text")
    qtbot.addWidget(dialog)
    dialog.show()
    field = dialog.findChild(QtWidgets.QLineEdit)

    assert dialog.focusWidget() is field
    assert field.selectedText() == "Selected text"


def test_corrupt_dialog_geometry_falls_back_to_saved_size(qtbot, monkeypatch, tmp_path):
    settings = QtCore.QSettings(str(tmp_path / "dialog.ini"), QtCore.QSettings.IniFormat)
    settings.setValue("Lottery/geometry", QtCore.QByteArray(b"invalid geometry"))
    settings.setValue("Lottery/size", QtCore.QSize(470, 380))
    monkeypatch.setattr(lottery_animation, "_get_dialog_settings", lambda: settings)
    dialog = QtWidgets.QDialog()
    qtbot.addWidget(dialog)

    lottery_animation.load_dialog_geometry(dialog, "Lottery", QtCore.QSize(500, 400))

    assert dialog.size() == QtCore.QSize(470, 380)


def test_saved_maximized_dialog_restores_to_its_normal_size(qtbot, monkeypatch, tmp_path):
    settings = QtCore.QSettings(str(tmp_path / "dialog.ini"), QtCore.QSettings.IniFormat)
    monkeypatch.setattr(lottery_animation, "_get_dialog_settings", lambda: settings)
    saved_dialog = QtWidgets.QDialog()
    dialog = QtWidgets.QDialog()
    qtbot.addWidget(saved_dialog)
    qtbot.addWidget(dialog)
    work_area = saved_dialog.screen().availableGeometry().size()
    normal_size = QtCore.QSize(470, 380).boundedTo(work_area - QtCore.QSize(30, 50))
    saved_dialog.resize(normal_size)
    saved_dialog.show()
    saved_dialog.showMaximized()
    assert saved_dialog.isMaximized()
    lottery_animation.save_dialog_geometry(saved_dialog, "Lottery")

    lottery_animation.load_dialog_geometry(dialog, "Lottery", QtCore.QSize(500, 400))

    assert dialog.windowState() == QtCore.Qt.WindowNoState
    assert dialog.size() == normal_size


@pytest.mark.parametrize("screen_height", [800, 420])
def test_focus_reward_reveal_fits_the_result_and_continue_button(qtbot, monkeypatch, tmp_path, screen_height):
    work_area = QtCore.QRect(0, 0, 800, screen_height)
    monkeypatch.setattr(QtGui.QScreen, "availableGeometry", lambda _: work_area)
    settings = QtCore.QSettings(str(tmp_path / "dialog.ini"), QtCore.QSettings.IniFormat)
    monkeypatch.setattr(lottery_animation, "_get_dialog_settings", lambda: settings)
    monkeypatch.setattr(lottery_animation, "_play_lottery_result_sound", lambda _: None)
    monkeypatch.setattr(lottery_animation.FocusTimerLotteryDialog, "_start_animation", lambda _: None)
    item = {
        "name": "Darkened Pathmaker's Incredibly Long Enchanted Cloak of the Endless Night",
        "rarity": "Legendary",
        "slot": "Cloak",
        "power": 173,
        "lucky_options": {"xp_bonus": 12, "coin_discount": 8, "merge_luck": 13},
    }
    dialog = lottery_animation.FocusTimerLotteryDialog(25, 2, item=item)
    qtbot.addWidget(dialog)
    dialog.show()
    initial_size = dialog.size()

    dialog._show_result()
    body = dialog.findChild(QtWidgets.QScrollArea)
    assert work_area.contains(dialog.frameGeometry())
    assert dialog.width() == initial_size.width()
    if screen_height == 800:
        qtbot.waitUntil(lambda: dialog.height() > initial_size.height() and body.verticalScrollBar().maximum() == 0)
    else:
        qtbot.waitUntil(lambda: body.verticalScrollBar().maximum() > 0)
        body.ensureWidgetVisible(dialog.continue_btn)

    button = dialog.continue_btn
    button_rect = QtCore.QRect(button.mapTo(body.viewport(), QtCore.QPoint()), button.size())
    assert body.viewport().rect().contains(button_rect)
