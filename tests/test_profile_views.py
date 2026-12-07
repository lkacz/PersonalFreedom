"""Profile switching and statistics across the Qt views that persist them."""

import json
from datetime import datetime
from types import SimpleNamespace

from PySide6 import QtCore, QtWidgets

import core_logic
import focus_blocker_qt as ui
from entitidex.celebration_audio import CelebrationAudioManager
from productivity_ai import GamificationEngine, ProductivityAnalyzer
from user_selection_dialog import UserSelectionDialog, StyledMessageBox


def test_switch_rebinds_settings_and_city_saves_without_a_tray(qtbot, tmp_path, monkeypatch):
    def fail_on_error(_parent, _title, message):
        raise AssertionError(message)

    class CityView(QtWidgets.QWidget):
        request_save = QtCore.Signal()

        def __init__(self, hero, parent):
            super().__init__(parent)
            self.adhd_buster = hero

        def _refresh_city(self):
            pass

    class Window(ui.FocusBlockerWindow):
        def _setup_system_tray(self):
            pass

        def _update_hotkey_registration(self):
            self.applied_hotkey = self.blocker.toggle_hotkey

        def closeEvent(self, event):
            event.accept()

    monkeypatch.setattr(core_logic, "APP_DIR", tmp_path)
    monkeypatch.setattr(ui, "BlockerCore", core_logic.BlockerCore)
    monkeypatch.setattr(ui, "BlockMode", core_logic.BlockMode)
    monkeypatch.setattr(ui, "EnforcementMode", core_logic.EnforcementMode)
    monkeypatch.setattr(ui, "CITY_AVAILABLE", True)
    monkeypatch.setattr(ui, "CityTab", CityView)
    monkeypatch.setattr(ui, "GAMIFICATION_AVAILABLE", False)
    monkeypatch.setattr(QtCore.QTimer, "singleShot", lambda *args: None)
    audio_settings = SimpleNamespace(_sound_volume=1, _voice_volume=1)
    monkeypatch.setattr(CelebrationAudioManager, "get_instance", lambda: audio_settings)
    monkeypatch.setattr(ui.SettingsTab, "_populate_voice_combo", lambda self: None)
    monkeypatch.setattr(ui, "show_info", lambda *args: None)
    monkeypatch.setattr(ui, "show_error", fail_on_error)

    second = core_logic.BlockerCore("Second")
    second.pomodoro_work = 53
    second.pomodoro_break = 9
    second.pomodoro_long_break = 21
    second.last_session_duration = 45
    second.last_session_mode = core_logic.BlockMode.POMODORO
    second.last_notify_mode = "none"
    second.enforcement_mode = core_logic.EnforcementMode.LIGHT
    second.minimize_to_tray = False
    second.toggle_hotkey = "Ctrl+Alt+J"
    second.save_config()

    window = Window("First", defer_tabs=True)
    qtbot.addWidget(window)
    assert window._ensure_deferred_tab_loaded("settings_tab")
    assert window._ensure_deferred_tab_loaded("city_tab")
    first_path = window.blocker.config_path
    first_data = first_path.read_bytes()

    window.blocker.priorities = [{"title": "Plan next week", "strategic": True}]
    window._start_priority_session("Plan next week")
    assert window.timer_tab.pending_priority == ("Plan next week", True)
    assert window._reload_user("Second")
    assert window.timer_tab.pending_priority is None
    assert window.timer_tab.session_priority_title is None
    assert not window.timer_tab.session_is_strategic
    settings = window.settings_tab
    assert "Second" in settings.user_label.text()
    assert settings.enforce_light_radio.isChecked()
    assert settings.hotkey_edit.keySequence().toString() == second.toggle_hotkey
    assert window.applied_hotkey == second.toggle_hotkey
    assert not window.minimize_to_tray
    assert settings.pomo_work_spin.value() == 53
    assert settings.pomo_break_spin.value() == 9
    assert settings.pomo_long_spin.value() == 21
    assert window.timer_tab.duration_slider.value() == 45
    assert window.timer_tab._current_mode() == core_logic.BlockMode.POMODORO
    assert window.timer_tab._get_notify_mode() == "none"
    settings._save_pomodoro()
    assert json.loads(second.config_path.read_text())["pomodoro_work"] == 53

    window.city_tab.adhd_buster["coins"] = 712
    window.city_tab.request_save.emit()
    assert json.loads(second.config_path.read_text())["adhd_buster"]["coins"] == 712
    assert first_path.read_bytes() == first_data

    window.blocker.restore_profile_backup({
        "backup_version": "6.0.43", "config": {"pomodoro_work": 17, "last_session_duration": 30},
    })
    settings._refresh_restored_profile()
    assert settings.pomo_work_spin.value() == 17
    assert window.timer_tab.duration_slider.value() == 30


def test_focus_and_achievements_use_the_active_profiles_stats(qtbot, tmp_path, monkeypatch):
    monkeypatch.setattr(core_logic, "APP_DIR", tmp_path)
    monkeypatch.setattr(ui, "AI_AVAILABLE", True)
    monkeypatch.setattr(ui, "GamificationEngine", GamificationEngine)
    monkeypatch.setattr(ui, "ProductivityAnalyzer", ProductivityAnalyzer)
    blocker = core_logic.BlockerCore("Focus")
    # Keep the entire fixture session on the calendar day shown by the widget,
    # including when the suite runs in the first 25 minutes after midnight.
    finished = datetime.now().replace(hour=12, minute=0, second=0, microsecond=0)
    blocker.update_stats(25 * 60, completed=True, ended_at=finished.timestamp())

    summary = SimpleNamespace(
        blocker=blocker, today_focus_lbl=QtWidgets.QLabel(),
        sessions_today_lbl=QtWidgets.QLabel(), streak_display_lbl=QtWidgets.QLabel(),
    )
    ui.TimerTab._refresh_quick_stats(summary)
    assert summary.today_focus_lbl.text() == "25m"
    assert summary.sessions_today_lbl.text() == "1"
    assert summary.streak_display_lbl.text() == "1 day"

    tab = ui.AITab(blocker)
    qtbot.addWidget(tab)
    assert "first_session" in blocker.stats["achievements_unlocked"]
    blocker.save_stats()
    assert "first_session" in json.loads(blocker.stats_path.read_text())["achievements_unlocked"]

    for _ in range(10):
        blocker.update_stats(60)
    tab._refresh_data()
    tab._get_insights()
    assert "45 min" in tab.ai_stats_text.toPlainText()
    assert "45-minute" in tab.insights_text.toPlainText()


def test_switch_picker_only_deletes_inactive_profiles(qtbot, tmp_path, monkeypatch):
    monkeypatch.setattr(core_logic, "APP_DIR", tmp_path)
    profile = core_logic.BlockerCore("Active")
    profile.goals_path.write_text('[{"title": "Saved goal"}]')
    manager = profile.user_manager
    manager.create_user("Other")
    picker = UserSelectionDialog(manager, active_user="Active!")
    qtbot.addWidget(picker)
    monkeypatch.setattr(StyledMessageBox, "question", lambda *args: "Delete")
    assert not picker.delete_btn.isEnabled()
    picker.delete_user()
    assert profile.goals_path.is_file()
    picker.user_list.setCurrentRow(1)
    assert picker.delete_btn.isEnabled()
    picker.delete_user()
    picker.reject()
    profile.save_config()
    assert manager.get_users() == ["Active"]
    assert profile.goals_path.is_file()
