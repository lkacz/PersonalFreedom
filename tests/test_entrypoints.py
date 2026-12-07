"""Tests for executable entrypoint wiring."""

from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest
from unittest.mock import Mock

import focus_blocker_qt as app
from core_logic import BlockMode, EnforcementMode
from focus_blocker import main as legacy_main
from focus_blocker_qt import FocusBlockerWindow
from focus_blocker_qt import main as qt_main


def test_legacy_focus_blocker_shim_points_to_qt_main() -> None:
    """Legacy module entrypoint should resolve to the Qt app main function."""
    assert callable(legacy_main)
    assert legacy_main is qt_main


@pytest.fixture
def scheduled_window(monkeypatch):
    end = datetime.now() + timedelta(hours=1)
    blocker = Mock(is_blocking=False, mode=BlockMode.NORMAL, session_id=None,
                   enforcement_mode=EnforcementMode.LIGHT, active_enforcement_mode=None)
    blocker.get_scheduled_block_end.return_value = end

    def start(**kwargs):
        blocker.mode = kwargs["mode"]
        blocker.is_blocking = True
        blocker.active_enforcement_mode = blocker.enforcement_mode
        blocker.session_id = "scheduled"
        return True, ""

    def stop(**kwargs):
        blocker.is_blocking = False
        blocker.active_enforcement_mode = blocker.session_id = None
        return True, ""

    blocker.block_sites.side_effect = start
    blocker.unblock_sites.side_effect = stop
    window = SimpleNamespace(
        blocker=blocker, _checking_schedule=False, _active_schedule_end=None,
        _approved_schedule_end=None, _dismissed_schedule_end=None, _schedule_error="",
        _schedule_timer=Mock(), _is_session_busy=lambda: blocker.is_blocking,
        _start_browser_monitor=Mock(), _stop_browser_monitor=Mock(),
        _update_tray_icon=Mock(), timer_tab=Mock(), tray_icon=None,
    )
    window._finish_scheduled_block = lambda: FocusBlockerWindow._finish_scheduled_block(window)
    window._skip_current_schedule = lambda: FocusBlockerWindow._skip_current_schedule(window)
    monkeypatch.setattr(app, "BlockMode", BlockMode)
    monkeypatch.setattr(app, "EnforcementMode", EnforcementMode)
    return window


def test_scheduled_start_and_end_manage_the_browser_monitor(scheduled_window, monkeypatch):
    window = scheduled_window
    blocker = window.blocker
    question = Mock(side_effect=AssertionError("automatic schedules do not need a start confirmation"))
    monkeypatch.setattr(app, "show_question", question)
    FocusBlockerWindow._check_scheduled_blocking(window)
    FocusBlockerWindow._check_scheduled_blocking(window)
    blocker.block_sites.assert_called_once_with(duration_seconds=0, mode=BlockMode.SCHEDULED)
    window._start_browser_monitor.assert_called_once()
    window._update_tray_icon.assert_called_with(blocking=True)
    blocker.get_scheduled_block_end.return_value = None
    FocusBlockerWindow._check_scheduled_blocking(window)
    blocker.unblock_sites.assert_called_once_with(force=True)
    window._stop_browser_monitor.assert_called_once()
    window._update_tray_icon.assert_called_with(blocking=False)
    assert 0 < window._schedule_timer.start.call_args.args[0] <= 60000


def test_dismissed_full_permission_and_manual_stop_apply_only_to_current_window(scheduled_window, monkeypatch):
    window = scheduled_window
    window.blocker.enforcement_mode = EnforcementMode.FULL
    allow = Mock(side_effect=[False, True])
    monkeypatch.setattr(app, "request_system_permission", allow)
    FocusBlockerWindow._check_scheduled_blocking(window)
    FocusBlockerWindow._check_scheduled_blocking(window)
    window.blocker.block_sites.assert_not_called()
    allow.assert_called_once()
    window._dismissed_schedule_end = datetime.now() - timedelta(seconds=1)
    FocusBlockerWindow._check_scheduled_blocking(window)
    assert window.blocker.is_blocking
    monkeypatch.setattr(app, "show_question", lambda *args: app.QtWidgets.QMessageBox.Yes)
    FocusBlockerWindow._stop_scheduled_early(window)
    FocusBlockerWindow._check_scheduled_blocking(window)
    assert not window.blocker.is_blocking
    assert allow.call_count == 2


def test_failed_monitor_does_not_leave_a_scheduled_session_active(scheduled_window, monkeypatch):
    window = scheduled_window
    window._start_browser_monitor.side_effect = RuntimeError("unavailable")
    warning = Mock()
    monkeypatch.setattr(app, "show_warning", warning)
    FocusBlockerWindow._check_scheduled_blocking(window)
    FocusBlockerWindow._check_scheduled_blocking(window)
    assert not window.blocker.is_blocking
    warning.assert_called_once()
    window._start_browser_monitor.side_effect = None
    FocusBlockerWindow._check_scheduled_blocking(window)
    assert window.blocker.is_blocking


def test_schedule_does_not_interrupt_manual_timer_or_reuse_expired_approval(scheduled_window, monkeypatch):
    window = scheduled_window
    window._is_session_busy = lambda: True
    FocusBlockerWindow._check_scheduled_blocking(window)
    window.blocker.block_sites.assert_not_called()
    window.blocker.enforcement_mode = EnforcementMode.FULL
    window._is_session_busy = lambda: window.blocker.is_blocking
    monkeypatch.setattr(app, "request_system_permission", lambda **kwargs: True)
    FocusBlockerWindow._check_scheduled_blocking(window)
    assert window.blocker.is_blocking
    window._active_schedule_end = datetime.now() - timedelta(minutes=5)
    window._approved_schedule_end = window._active_schedule_end
    refused = Mock(return_value=False)
    monkeypatch.setattr(app, "request_system_permission", refused)
    FocusBlockerWindow._check_scheduled_blocking(window)
    assert not window.blocker.is_blocking
    refused.assert_called_once()


def test_profile_switch_guard_includes_scheduled_enforcement(monkeypatch) -> None:
    window = SimpleNamespace(
        blocker=SimpleNamespace(is_blocking=True),
        timer_tab=SimpleNamespace(timer_running=False, _settling_session=False),
        game_state=None,
    )
    window._is_session_busy = lambda: FocusBlockerWindow._is_session_busy(window)
    warning = Mock()
    monkeypatch.setattr(app, "show_warning", warning)

    assert not FocusBlockerWindow._can_switch_profile(window)
    warning.assert_called_once()

    window.blocker.is_blocking = False
    assert FocusBlockerWindow._can_switch_profile(window)


def test_light_reminder_without_system_tray_uses_window_status(monkeypatch):
    monkeypatch.setattr(app, "EnforcementMode", EnforcementMode)
    window = SimpleNamespace(blocker=SimpleNamespace(session_id="live", active_enforcement_mode=EnforcementMode.LIGHT),
                             tray_icon=None, statusBar=Mock())
    FocusBlockerWindow._on_browser_violation(window, "old", "example.org")
    window.statusBar.assert_not_called()
    FocusBlockerWindow._on_browser_violation(window, "live", "example.org")
    assert "example.org" in window.statusBar.return_value.showMessage.call_args.args[0]


@pytest.mark.parametrize("remove", [False, True])
def test_settings_does_not_confirm_a_failed_password_write(monkeypatch, remove):
    blocker = Mock(password_hash="present")
    blocker.verify_password.return_value = True
    blocker.set_password.return_value = False
    settings = SimpleNamespace(blocker=blocker, _profile_data_change_allowed=lambda: True, _update_pwd_status=Mock())
    settings._authorize_password_change = lambda: app.SettingsTab._authorize_password_change(settings)
    monkeypatch.setattr(app.QtWidgets.QInputDialog, "getText", lambda *args: ("secret", True))
    error, info = Mock(), Mock()
    monkeypatch.setattr(app, "show_error", error)
    monkeypatch.setattr(app, "show_info", info)
    (app.SettingsTab._remove_password if remove else app.SettingsTab._set_password)(settings)
    blocker.verify_password.assert_called_once_with("secret")
    error.assert_called_once()
    info.assert_not_called()
    settings._update_pwd_status.assert_not_called()


@pytest.mark.parametrize("cleanup_succeeded", [True, False])
def test_confirmed_shutdown_releases_owned_block_and_records_time_once(cleanup_succeeded):
    blocker = Mock(is_blocking=True)
    blocker.unblock_sites.return_value = (cleanup_succeeded, "shutdown")
    timer = Mock(timer_running=True, pomodoro_is_break=False)
    timer._elapsed_phase_seconds.return_value = 120
    window = SimpleNamespace(_shutdown_recorded=False, blocker=blocker, timer_tab=timer,
                             _schedule_timer=Mock(), _stop_browser_monitor=Mock())
    FocusBlockerWindow._on_system_shutdown(window)
    FocusBlockerWindow._on_system_shutdown(window)
    blocker.unblock_sites.assert_called_once_with(force=True)
    blocker.record_shutdown_time.assert_called_once_with("shutdown")
    timer._record_phase_stats.assert_called_once_with(120, completed=False)
    window._stop_browser_monitor.assert_called_once()


def test_unsaved_first_run_mode_is_not_reported_as_configured(monkeypatch):
    blocker = Mock(enforcement_mode=EnforcementMode.FULL, adhd_buster={})
    blocker.save_config.return_value = False
    dialog = SimpleNamespace(blocker=blocker, is_first_run=True, light_radio=Mock(), accept=Mock())
    dialog.light_radio.isChecked.return_value = True
    monkeypatch.setattr(app, "EnforcementMode", EnforcementMode)
    error = Mock()
    monkeypatch.setattr(app, "show_error", error)
    app.EnforcementModeDialog._save_and_accept(dialog)
    assert blocker.enforcement_mode == EnforcementMode.FULL
    assert not blocker.adhd_buster.get("enforcement_mode_configured")
    dialog.accept.assert_not_called()
    error.assert_called_once()

