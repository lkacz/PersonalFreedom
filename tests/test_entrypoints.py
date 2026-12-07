"""Tests for executable entrypoint wiring."""

from types import SimpleNamespace
from unittest.mock import Mock

import focus_blocker_qt as app
from core_logic import BlockMode
from focus_blocker import main as legacy_main
from focus_blocker_qt import FocusBlockerWindow
from focus_blocker_qt import main as qt_main


def test_legacy_focus_blocker_shim_points_to_qt_main() -> None:
    """Legacy module entrypoint should resolve to the Qt app main function."""
    assert callable(legacy_main)
    assert legacy_main is qt_main


def test_scheduled_start_and_end_manage_the_browser_monitor(monkeypatch) -> None:
    blocker = Mock(is_blocking=False, mode=BlockMode.NORMAL)
    blocker.is_scheduled_block_time.return_value = True
    blocker.block_sites.return_value = (True, "")
    blocker.unblock_sites.return_value = (True, "")
    window = SimpleNamespace(
        blocker=blocker,
        _is_session_busy=lambda: blocker.is_blocking,
        _start_browser_monitor=Mock(),
        _stop_browser_monitor=Mock(),
        _update_tray_icon=Mock(),
        _check_scheduled_blocking=Mock(),
        timer_tab=Mock(),
        tray_icon=None,
    )
    window._finish_scheduled_block = lambda: FocusBlockerWindow._finish_scheduled_block(window)
    monkeypatch.setattr(app, "BlockMode", BlockMode)
    monkeypatch.setattr(app, "show_question", lambda *args: app.QtWidgets.QMessageBox.Yes)
    next_check = Mock()
    monkeypatch.setattr(app.QtCore.QTimer, "singleShot", next_check)

    FocusBlockerWindow._check_scheduled_blocking(window)
    blocker.block_sites.assert_called_once_with(mode=BlockMode.SCHEDULED)
    window._start_browser_monitor.assert_called_once_with()
    window._update_tray_icon.assert_called_with(blocking=True)

    blocker.is_blocking = True
    blocker.mode = BlockMode.SCHEDULED
    blocker.is_scheduled_block_time.return_value = False

    FocusBlockerWindow._check_scheduled_blocking(window)
    blocker.unblock_sites.assert_called_once_with(force=True)
    window._stop_browser_monitor.assert_called_once_with()
    window._update_tray_icon.assert_called_with(blocking=False)
    assert next_check.call_count == 2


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

