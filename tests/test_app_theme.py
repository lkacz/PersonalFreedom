import sys
from pathlib import Path

import pytest
from PySide6 import QtCore, QtGui, QtWidgets

from app_theme import DEFAULT_THEME_ID, THEMES, ThemeController


@pytest.fixture
def restore_appearance(qapp):
    style = qapp.style().name()
    palette = QtGui.QPalette(qapp.palette())
    stylesheet = qapp.styleSheet()
    controllers = qapp.findChildren(ThemeController)
    yield
    for controller in qapp.findChildren(ThemeController):
        if controller not in controllers:
            controller.setParent(None)
    qapp.setStyle(style)
    qapp.setPalette(palette)
    qapp.setStyleSheet(stylesheet)


def test_palette_switch_repaints_existing_widget_and_persists(qapp, qtbot, tmp_path, restore_appearance):
    path = tmp_path / "appearance.ini"
    controller = ThemeController(qapp, path)
    assert controller.current.id == DEFAULT_THEME_ID

    panel = QtWidgets.QLabel("Preview")
    qtbot.addWidget(panel)
    panel.setStyleSheet("background: palette(alternate-base); color: palette(window-text);")
    panel.resize(110, 30)
    panel.show()
    changes = []
    controller.changed.connect(lambda: changes.append(controller.current.id))

    for theme in THEMES.values():
        assert controller.select(theme.id)
        assert qapp.palette().windowText().color() == QtGui.QColor(theme.text)
        assert panel.grab().toImage().pixelColor(2, 2) == QtGui.QColor(theme.raised)

    assert changes == ["plum", "spruce", "porcelain"]
    assert "theme=porcelain" in path.read_text(encoding="utf-8")
    reloaded = ThemeController(qapp, path)
    assert reloaded.current.id == "porcelain"


def test_invalid_saved_theme_falls_back_to_default(qapp, tmp_path, restore_appearance):
    path = tmp_path / "appearance.ini"
    settings = QtCore.QSettings(str(path), QtCore.QSettings.Format.IniFormat)
    settings.setValue("theme", "unknown")
    settings.sync()
    controller = ThemeController(qapp, path)

    assert controller.current.id == DEFAULT_THEME_ID
    assert controller.select("unknown") is False
    assert controller.current.id == DEFAULT_THEME_ID


def test_failed_settings_write_keeps_current_palette(qapp, tmp_path, restore_appearance):
    settings_file = tmp_path / "appearance.ini"
    settings_file.mkdir()
    controller = ThemeController(qapp, settings_file)
    changes = []
    controller.changed.connect(lambda: changes.append(controller.current.id))

    assert controller.select("porcelain") is False
    assert controller.current.id == DEFAULT_THEME_ID
    assert changes == []

    settings_file.rmdir()
    assert controller.select("porcelain")
    assert changes == ["porcelain"]


@pytest.mark.parametrize("configured_appdata", [True, False])
def test_frozen_appearance_uses_account_data_directory(
    qapp, tmp_path, monkeypatch, restore_appearance, configured_appdata
):
    from app_utils import get_app_dir

    extracted = tmp_path / "bundle"
    account_data = tmp_path / "account"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(extracted), raising=False)
    monkeypatch.setenv("APPDATA", str(account_data) if configured_appdata else "")

    def home():
        if configured_appdata:
            raise RuntimeError("The user's home is unavailable")
        return account_data

    monkeypatch.setattr(Path, "home", home)
    assert get_app_dir() == extracted
    controller = ThemeController(qapp)
    assert controller.select("spruce")
    assert (account_data / "PersonalLiberty" / "appearance.ini").is_file()
    assert ThemeController(qapp).current.id == "spruce"
    assert not (extracted / "appearance.ini").exists()


@pytest.mark.parametrize("styled", [True, False])
def test_primary_action_has_keyboard_focus_indicator(qapp, qtbot, tmp_path, restore_appearance, styled):
    from styled_dialog import StyledDialog

    controller = ThemeController(qapp, tmp_path / "appearance.ini")
    button = QtWidgets.QPushButton("Start")
    if styled:
        window = StyledDialog(modal=False)
        layout = window._content_layout
        button.setObjectName("primaryButton")
    else:
        window = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(window)
        button.setProperty("themeRole", "primary")
    field = QtWidgets.QLineEdit()
    layout.addWidget(button)
    layout.addWidget(field)
    qtbot.addWidget(window)
    window.show()
    window.activateWindow()
    qapp.processEvents()

    for theme in THEMES.values():
        assert controller.select(theme.id)
        field.setFocus(QtCore.Qt.FocusReason.TabFocusReason)
        unselected = button.grab().toImage()
        assert unselected.pixelColor(unselected.width() // 2, 0) == QtGui.QColor(theme.primary)
        button.setFocus(QtCore.Qt.FocusReason.TabFocusReason)
        focused = button.grab().toImage()
        assert button.hasFocus()
        assert focused.pixelColor(focused.width() // 2, 0) == QtGui.QColor(theme.on_primary)


def test_settings_palette_updates_existing_focus_view_without_saving_profile(
    qapp, qtbot, tmp_path, monkeypatch, restore_appearance
):
    from types import SimpleNamespace

    import core_logic
    import focus_blocker_qt as ui
    from entitidex.celebration_audio import CelebrationAudioManager

    controller = ThemeController(qapp, tmp_path / "appearance.ini")
    monkeypatch.setattr(ui, "theme_controller", lambda: controller)
    monkeypatch.setattr(ui, "current_theme", lambda: controller.current)
    monkeypatch.setattr(core_logic, "APP_DIR", tmp_path)
    monkeypatch.setattr(ui, "BlockMode", core_logic.BlockMode)
    monkeypatch.setattr(ui, "EnforcementMode", core_logic.EnforcementMode)
    monkeypatch.setattr(ui, "GAMIFICATION_AVAILABLE", False)
    monkeypatch.setattr(ui.SettingsTab, "_populate_voice_combo", lambda self: None)
    elapsed = 100.0
    monkeypatch.setattr(ui, "_session_clock", lambda: elapsed)
    audio = SimpleNamespace(_sound_volume=1, _voice_volume=1)
    monkeypatch.setattr(CelebrationAudioManager, "get_instance", lambda: audio)
    blocker = core_logic.BlockerCore("Appearance Test")
    blocker.enforcement_mode = core_logic.EnforcementMode.LIGHT
    blocker.blacklist = ["example.org"]
    blocker.save_config()
    profile_before = blocker.config_path.read_bytes()

    focus = ui.TimerTab(blocker)
    settings = ui.SettingsTab(blocker)
    qtbot.addWidget(focus)
    qtbot.addWidget(settings)
    focus.resize(800, 700)
    focus.show()
    qapp.processEvents()
    assert settings.theme_combo.count() == len(THEMES)

    for theme in THEMES.values():
        settings.theme_combo.setCurrentIndex(settings.theme_combo.findData(theme.id))
        qapp.processEvents()
        assert controller.current is theme
        assert focus.action_btn.grab().toImage().pixelColor(20, 25) == QtGui.QColor(theme.primary)
        assert focus.timer_label.palette().windowText().color() == QtGui.QColor(theme.primary)
        assert focus.focus_chart.grab().toImage().pixelColor(5, 5) == QtGui.QColor(theme.background)
    assert blocker.config_path.read_bytes() == profile_before

    focus._start_session()
    try:
        active_profile = blocker.config_path.read_bytes()
        assert focus.qt_timer.isActive()
        assert controller.select("spruce")
        qapp.processEvents()
        elapsed += 12.0
        focus._on_tick()

        assert settings.theme_combo.currentData() == "spruce"
        assert focus.action_btn.grab().toImage().pixelColor(20, 25) == QtGui.QColor(THEMES["spruce"].danger)
        assert focus.timer_running and blocker.is_blocking and focus.qt_timer.isActive()
        assert focus.timer_label.text() == "00:24:48"
        assert not focus.duration_slider.isEnabled()
        assert blocker.config_path.read_bytes() == active_profile
    finally:
        focus.qt_timer.stop()
        blocker.unblock_sites(force=True)
