"""Use real timer controls and a disposable Light Mode profile."""

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PySide6 import QtGui, QtWidgets

import core_logic
import focus_blocker_qt as ui
from core_logic import BlockerCore, BlockMode, EnforcementMode


@pytest.fixture
def timer(qtbot, tmp_path, monkeypatch):
    monkeypatch.setattr(core_logic, "APP_DIR", tmp_path)
    monkeypatch.setattr(ui, "BlockMode", BlockMode)
    monkeypatch.setattr(ui, "EnforcementMode", EnforcementMode)
    monkeypatch.setattr(ui, "show_warning", Mock())
    monkeypatch.setattr(ui, "show_question", lambda *args: QtWidgets.QMessageBox.Yes)
    clock = Mock(return_value=100.0)
    monkeypatch.setattr(ui, "_session_clock", clock)
    profile = BlockerCore("Timer")
    profile.enforcement_mode = EnforcementMode.LIGHT
    profile.blacklist = ["example.org"]
    tab = ui.TimerTab(profile)
    qtbot.addWidget(tab)
    try:
        yield tab, clock
    finally:
        tab.qt_timer.stop()


def test_stalled_clock_completes_once_at_the_deadline(timer):
    tab, clock = timer
    tab._complete_focus_session = Mock(return_value=False)
    tab._start_session()
    clock.return_value += tab.session_total_seconds + 4000
    tab._on_tick()
    tab._on_tick()
    assert not tab.timer_running
    assert not tab.blocker.is_blocking
    tab._complete_focus_session.assert_called_once_with(1500)


def test_stalled_timer_records_focus_at_the_phase_deadline(timer):
    tab, clock = timer
    tab.notify_combo.setCurrentIndex(tab._notify_values.index("none"))
    tab._show_priority_time_log = Mock()
    tab._give_session_rewards = Mock()
    tab._start_session()
    tab._phase_started_at = datetime(2026, 12, 6, 23, 40).timestamp()
    clock.return_value += tab.session_total_seconds + 4000
    tab._on_tick()
    days = tab.blocker.stats["daily_stats"]
    assert days["2026-12-06"]["hourly"] == {"23": 1200}
    assert days["2026-12-07"]["hourly"] == {"0": 300}


@pytest.mark.parametrize("during_break", [False, True])
def test_stopping_pomodoro_credits_finished_work_and_caps_current_phase(timer, during_break):
    tab, clock = timer
    tab.mode_combo.setCurrentIndex(tab._mode_values.index(BlockMode.POMODORO))
    tab.blocker.pomodoro_work = 2.5
    tab._start_session()
    assert tab.timer_label.text() == "00:02:30"
    tab.pomodoro_total_work_time = 1800
    if during_break:
        assert tab.blocker.unblock_sites(force=True)[0]
        tab._start_pomodoro_break(0.5)
        assert tab.timer_label.text() == "00:00:30"
    clock.return_value += 300
    settled = []
    tab.session_complete.connect(settled.append)
    assert tab._stop_session()
    assert settled == [1800 if during_break else 1950]
    assert tab.blocker.stats["total_focus_time"] == (0 if during_break else 150)


def test_priority_checkin_restarts_each_work_phase(timer):
    tab, clock = timer
    tab.blocker.priority_checkin_enabled = True
    tab.blocker.priority_checkin_interval = 10
    tab._show_priority_checkin = Mock()
    for checks in (1, 2):
        tab._start_pomodoro_work()
        clock.return_value += 600
        tab._on_tick()
        tab._on_tick()
        assert tab._show_priority_checkin.call_count == checks
        assert tab.blocker.unblock_sites(force=True)[0]


def test_confirmed_checkins_leave_one_completion_reward(timer, monkeypatch):
    tab, clock = timer
    tab.duration_slider.setValue(60)
    tab.notify_combo.setCurrentIndex(tab._notify_values.index("none"))
    tab.blocker.priority_checkin_enabled = True
    tab.blocker.priority_checkin_interval = 10
    tab.blocker.ask_priority_on_session_start = False
    tab.blocker.priorities = [{"title": "Finish report"}]
    tab._show_priority_time_log = Mock()
    tab._give_session_rewards = Mock()
    checkin = Mock()
    checkin.return_value.result = True
    monkeypatch.setattr(ui, "PriorityCheckinDialog", checkin)
    tab._start_session()
    for _ in range(5):
        clock.return_value += 600
        tab._on_tick()
    assert checkin.call_count == 5
    tab._give_session_rewards.assert_not_called()
    clock.return_value += 600
    tab._on_tick()
    tab._on_tick()
    tab._give_session_rewards.assert_called_once_with(60, is_strategic=False)


@pytest.mark.parametrize("tray_exit", [False, True])
@pytest.mark.parametrize("mode", [BlockMode.STRICT, BlockMode.HARDCORE])
def test_rejected_protection_keeps_session_running_on_exit(timer, monkeypatch, mode, tray_exit):
    tab, _ = timer
    tab.mode_combo.setCurrentIndex(tab._mode_values.index(mode))
    if mode == BlockMode.STRICT:
        tab.blocker.set_password("protected")
        monkeypatch.setattr(QtWidgets.QInputDialog, "getText", lambda *args: ("wrong", True))
    else:
        challenge = Mock()
        challenge.exec.return_value = QtWidgets.QDialog.Rejected
        monkeypatch.setattr(ui, "HardcoreChallengeDialog", lambda *args: challenge)
    tab._start_session()
    window = SimpleNamespace(timer_tab=tab, blocker=tab.blocker, _force_quit=tray_exit,
                             minimize_to_tray=False, tray_icon=None)
    event = QtGui.QCloseEvent()
    ui.FocusBlockerWindow.closeEvent(window, event)
    assert not event.isAccepted()
    assert tab.timer_running and tab.blocker.is_blocking


def test_stop_confirmation_cannot_end_a_new_phase(timer, monkeypatch):
    tab, clock = timer
    tab._start_session()

    def replace_session(*args):
        assert tab.blocker.unblock_sites(force=True)[0]
        clock.return_value += 10
        tab._start_pomodoro_work()
        return QtWidgets.QMessageBox.Yes

    monkeypatch.setattr(ui, "show_question", replace_session)
    assert not tab._stop_session()
    assert tab.timer_running and tab.blocker.is_blocking


@pytest.mark.parametrize("mode", [BlockMode.STRICT, BlockMode.HARDCORE])
def test_approved_exit_stops_protected_session(timer, monkeypatch, mode):
    tab, _ = timer
    tab.mode_combo.setCurrentIndex(tab._mode_values.index(mode))
    if mode == BlockMode.STRICT:
        tab.blocker.set_password("protected")
        monkeypatch.setattr(QtWidgets.QInputDialog, "getText", lambda *args: ("protected", True))
    else:
        challenge = Mock()
        challenge.exec.return_value = QtWidgets.QDialog.Accepted
        monkeypatch.setattr(ui, "HardcoreChallengeDialog", lambda *args: challenge)
    tab._start_session()
    assert tab._stop_session(exiting=True, confirm=False)
    assert not tab.timer_running and not tab.blocker.is_blocking


def test_timer_settings_round_trip_together(timer):
    tab, _ = timer
    tab.mode_combo.setCurrentIndex(tab._mode_values.index(BlockMode.POMODORO))
    tab.duration_slider.setValue(45)
    tab.notify_combo.setCurrentIndex(tab._notify_values.index("none"))
    tab.blocker = BlockerCore("Other")
    tab._load_last_session_settings()
    assert tab.duration_slider.value() == 25
    tab.blocker = BlockerCore("Timer")
    tab._load_last_session_settings()
    assert (tab._current_mode(), tab.duration_slider.value(), tab._get_notify_mode()) == (
        BlockMode.POMODORO, 45, "none"
    )
    saved = BlockerCore("Timer")
    assert (saved.last_session_mode, saved.last_session_duration, saved.last_notify_mode) == (
        BlockMode.POMODORO, 45, "none"
    )


def test_running_timer_keeps_original_priority(timer, monkeypatch):
    tab, _ = timer
    monkeypatch.setattr(ui, "show_info", lambda *args: None)
    tab.blocker.ask_priority_on_session_start = False
    tab.blocker.priorities = [{"title": "Writing", "strategic": True}]
    window = SimpleNamespace(timer_tab=tab, blocker=tab.blocker, tabs=Mock())
    tab._start_session()
    ui.FocusBlockerWindow._start_priority_session(window, "Writing")
    assert not tab.session_is_strategic and tab.pending_priority is None
    assert tab._stop_session(confirm=False)
    ui.FocusBlockerWindow._start_priority_session(window, "Writing")
    tab._start_session()
    assert tab.session_is_strategic and tab.session_priority_title == "Writing"
    assert tab.pending_priority is None


def test_failed_light_monitor_keeps_timer_idle(timer, monkeypatch):
    tab, _ = timer
    error = Mock()
    monkeypatch.setattr(ui, "show_error", error)
    tab._start_browser_monitor = Mock(side_effect=RuntimeError("monitor unavailable"))
    tab._start_session()
    assert not tab.timer_running and not tab.blocker.is_blocking
    assert not tab.qt_timer.isActive()
    assert "monitor unavailable" in error.call_args.args[-1]


def test_permission_dialog_cannot_start_a_second_timer(timer, monkeypatch):
    tab, _ = timer
    tab.blocker.enforcement_mode = EnforcementMode.FULL
    tab.blocker.block_sites = Mock(return_value=(True, "started"))

    def approve(**kwargs):
        tab._start_session()
        return True

    monkeypatch.setattr(ui, "request_system_permission", approve)
    tab._start_session()
    tab.blocker.block_sites.assert_called_once()
    assert tab.timer_running


def test_declined_full_permission_does_not_restart_pomodoro_work(timer, monkeypatch):
    tab, _ = timer
    tab.blocker.enforcement_mode = EnforcementMode.FULL
    tab.blocker.block_sites = Mock()
    tab.pomodoro_total_work_time = 1500
    tab._show_priority_time_log = Mock()
    monkeypatch.setattr(ui, "request_system_permission", lambda **kwargs: False)
    tab._start_pomodoro_work()
    assert not tab.timer_running
    tab.blocker.block_sites.assert_not_called()
