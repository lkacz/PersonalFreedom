"""Focus completion awards once and settles before starting the next timer."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PySide6 import QtCore, QtWidgets

import focus_blocker_qt
import session_complete_dialog
from core_logic import BlockMode
from focus_blocker_qt import FocusBlockerWindow, TimerTab


@pytest.fixture
def timer(qtbot, monkeypatch):
    monkeypatch.setattr(focus_blocker_qt, "BlockMode", BlockMode)
    monkeypatch.setattr(TimerTab, "_build_ui", lambda self: None)
    monkeypatch.setattr(TimerTab, "_connect_signals", lambda self: None)
    monkeypatch.setattr(TimerTab, "_load_last_session_settings", lambda self: None)

    window = QtWidgets.QWidget()
    qtbot.addWidget(window)
    blocker = Mock(mode=BlockMode.NORMAL, is_blocking=True)
    tab = TimerTab(blocker, parent=window)
    tab.timer_running = True
    tab.session_total_seconds = 1800
    tab.session_start = focus_blocker_qt._session_clock() - 1900
    tab.status_label = QtWidgets.QLabel(tab)
    tab.timer_label = QtWidgets.QLabel(tab)
    try:
        yield tab
    finally:
        tab.qt_timer.stop()


@pytest.mark.parametrize("cleanup_results", [(True,), (False, True)])
def test_start_another_waits_until_previous_session_is_settled(timer, monkeypatch, cleanup_results):
    events = []

    class StartAnotherDialog(QtWidgets.QDialog):
        start_another_session = QtCore.Signal()
        view_stats = QtCore.Signal()
        view_priorities = QtCore.Signal()

        def __init__(self, elapsed, rewards, parent):
            super().__init__(parent)

        def exec(self):
            self.start_another_session.emit()
            return QtWidgets.QDialog.Accepted

    monkeypatch.setattr(session_complete_dialog, "SessionCompleteDialog", StartAnotherDialog)
    blocker = timer.blocker
    remaining_results = iter(cleanup_results)

    def unblock_sites(*, force):
        success = next(remaining_results)
        blocker.is_blocking = not success
        return success, "Sites unblocked" if success else "Cleanup failed"

    blocker.unblock_sites.side_effect = unblock_sites
    timer.session_is_strategic = True
    timer._get_notify_mode = Mock(return_value="dialog")
    timer._set_action_btn_start_style = Mock()
    timer._show_desktop_notification = Mock()
    timer._collect_session_rewards = Mock(return_value={})
    timer._show_priority_time_log = Mock()
    timer._refresh_quick_stats = Mock()
    timer._give_session_rewards = Mock(side_effect=lambda *args, **kwargs: events.append("rewards"))
    timer._start_session = Mock(side_effect=lambda: events.append("start"))
    timer.session_complete.connect(lambda elapsed: events.append("complete"))

    if not cleanup_results[0]:
        timer._handle_session_complete()
        assert timer.timer_running
        assert blocker.is_blocking
        assert not events
        blocker.update_stats.assert_not_called()

    timer._handle_session_complete()

    assert events == ["complete", "rewards", "start"]
    assert blocker.unblock_sites.call_count == len(cleanup_results)
    blocker.unblock_sites.assert_called_with(force=True)
    blocker.update_stats.assert_called_once_with(1800, completed=True, ended_at=None)
    timer._give_session_rewards.assert_called_once_with(30, is_strategic=True)
    assert not timer._settling_session


def test_pomodoro_stops_its_monitor_before_transition(timer):
    events = []
    timer.blocker.mode = BlockMode.POMODORO
    timer.blocker.unblock_sites.return_value = (True, "Sites unblocked")
    timer.window()._stop_browser_monitor = lambda: events.append("monitor stopped")
    timer._handle_pomodoro_complete = lambda elapsed: events.append("next phase")

    timer._handle_session_complete()

    assert events == ["monitor stopped", "next phase"]


def test_teardown_without_focus_time_does_not_award_city_resources(monkeypatch):
    monkeypatch.setattr(focus_blocker_qt, "CITY_AVAILABLE", True)
    monkeypatch.setattr(focus_blocker_qt, "GAMIFICATION_AVAILABLE", False)
    window = SimpleNamespace(
        blocker=Mock(adhd_buster={}),
        _stop_browser_monitor=Mock(),
        _award_city_resources_for_session=Mock(),
        _set_tabs_enabled=Mock(),
    )

    FocusBlockerWindow._on_session_complete(window, 0)

    window._stop_browser_monitor.assert_called_once()
    window._award_city_resources_for_session.assert_not_called()
    window._set_tabs_enabled.assert_called_once_with(True)
