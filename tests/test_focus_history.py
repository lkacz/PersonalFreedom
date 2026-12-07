"""Focus intervals, daily challenges, and per-profile distraction tracking."""

from datetime import datetime
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import core_logic
import focus_blocker_qt as ui
import productivity_ai
from core_logic import BlockerCore, BlockMode, EnforcementMode


@pytest.fixture
def profile(monkeypatch, tmp_path):
    monkeypatch.setattr(core_logic, "APP_DIR", tmp_path)
    return BlockerCore("History")


def test_overnight_focus_is_split_at_hour_and_day_boundaries(profile):
    end = datetime(2026, 12, 7, 0, 5).timestamp()
    profile.update_stats(3900, ended_at=end)
    days = BlockerCore("History").stats["daily_stats"]
    assert days["2026-12-06"]["hourly"] == {"23": 3600}
    assert days["2026-12-06"]["sessions"] == 0
    assert days["2026-12-07"]["hourly"] == {"0": 300}
    assert days["2026-12-07"]["longest_completed_session"] == 3900
    assert days["2026-12-07"]["sessions"] == 1
    assert sum(day["focus_time"] for day in days.values()) == 3900


@pytest.mark.parametrize(("day", "mode", "duration", "count", "expected"), [
    (1, BlockMode.NORMAL, 600, 3, 3),
    (2, BlockMode.POMODORO, 1500, 6, 6),
    (3, BlockMode.NORMAL, 5400, 1, 5400),
    (4, BlockMode.NORMAL, 1800, 2, 3600),
])
def test_daily_challenge_credits_the_correct_measure(profile, monkeypatch, day, mode, duration, count, expected):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 1, day, 16, tzinfo=tz)

    monkeypatch.setattr(productivity_ai, "datetime", Clock)
    end = Clock.now().timestamp()
    if day != 4:
        for _ in range(3):
            profile.update_stats(6000, completed=False, ended_at=end, mode=mode)
        assert productivity_ai.GamificationEngine(profile.stats_path).get_daily_challenge()["progress"]["current"] == 0
    for i in range(count):
        profile.update_stats(duration, completed=True, ended_at=end - i * duration, mode=mode)
    challenge = productivity_ai.GamificationEngine(profile.stats_path).get_daily_challenge()
    assert challenge["progress"]["current"] == expected
    assert challenge["completed"]


def test_perfect_session_uses_the_profile_monitor_even_after_cleanup(profile, monkeypatch):
    monkeypatch.setattr(ui, "EnforcementMode", EnforcementMode)
    timer = SimpleNamespace(blocker=profile, _phase_enforcement=EnforcementMode.FULL)
    logger = profile.bypass_logger
    # Use the normal start/stop paths without opening a socket or starting a thread.
    monkeypatch.setattr("bypass_logger.ReminderHTTPServer", Mock())
    monkeypatch.setattr("bypass_logger.threading.Thread", Mock())
    assert not ui.TimerTab._is_perfect_session(timer)
    assert logger.start_server()
    assert ui.TimerTab._is_perfect_session(timer)
    logger.log_attempt("sample.test")
    logger.stop_server()
    assert not ui.TimerTab._is_perfect_session(timer)
    assert logger.start_server()
    logger.stop_server()
    assert ui.TimerTab._is_perfect_session(timer)
    timer._phase_enforcement = EnforcementMode.LIGHT
    timer._light_distractions = None
    assert not ui.TimerTab._is_perfect_session(timer)
    timer._light_distractions = Event()
    assert ui.TimerTab._is_perfect_session(timer)
    timer._light_distractions.set()
    assert not ui.TimerTab._is_perfect_session(timer)


def test_failed_monitor_start_cannot_certify_a_clean_session(profile, monkeypatch):
    server = Mock()
    thread = Mock()
    thread.start.side_effect = RuntimeError("thread unavailable")
    monkeypatch.setattr("bypass_logger.ReminderHTTPServer", lambda *args: server)
    monkeypatch.setattr("bypass_logger.threading.Thread", lambda **kwargs: thread)
    assert not profile.bypass_logger.start_server()
    assert profile.bypass_logger.session_was_clean is None
    server.server_close.assert_called_once()
