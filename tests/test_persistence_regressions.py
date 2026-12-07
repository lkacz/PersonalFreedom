"""Regression tests for persistence and save-ordering fixes."""

import json
from types import SimpleNamespace
from unittest.mock import Mock, patch
from zipfile import ZipFile

import pytest

import core_logic
import focus_blocker_qt
from core_logic import BlockerCore, EnforcementMode, atomic_write_json
from focus_blocker_qt import FocusBlockerWindow, SettingsTab
from game_state import GameStateManager
from gamification import get_bookmark_entity_status
from productivity_ai import FocusGoals


@pytest.fixture
def temporary_profile(tmp_path, monkeypatch):
    monkeypatch.setattr(core_logic, "APP_DIR", tmp_path)
    return BlockerCore("Audit Profile")


def test_atomic_write_leaves_the_existing_file_when_replace_fails(tmp_path, monkeypatch):
    target = tmp_path / "profile.json"
    target.write_text('{"saved": true}', encoding="utf-8")
    monkeypatch.setattr(core_logic.os, "replace", Mock(side_effect=PermissionError("File locked")))

    with pytest.raises(PermissionError):
        atomic_write_json(target, {"saved": False})

    assert json.loads(target.read_text(encoding="utf-8")) == {"saved": True}
    assert list(tmp_path.iterdir()) == [target]


def test_export_sanitizes_config_snapshots(temporary_profile, tmp_path):
    blocker = temporary_profile
    blocker.blacklist = ["example.test"]
    blocker.password_hash = "synthetic-password-hash"
    blocker.save_config()
    blocker.save_config(create_backup=True)
    archive_path = tmp_path / "export.zip"

    result = blocker.export_all_data(archive_path)

    assert result["success"]
    with ZipFile(archive_path) as archive:
        configs = [name for name in archive.namelist() if name == "config.json" or name.startswith("backups/")]
        assert len(configs) == 2
        for name in configs:
            config = json.loads(archive.read(name))
            assert "password_hash" not in config
            assert config["blacklist"] == ["example.test"]
    assert json.loads(blocker.config_path.read_text(encoding="utf-8"))["password_hash"] == "synthetic-password-hash"


def test_profile_backup_round_trip_reloads_health_settings_and_goals(temporary_profile, tmp_path):
    blocker = temporary_profile
    history = {
        "weight_entries": [{"date": "2026-01-01", "weight": 71.2}],
        "activity_entries": [{"date": "2026-01-02", "duration": 30}],
        "sleep_entries": [{"date": "2026-01-03", "sleep_hours": 7.5}],
        "water_entries": [{"date": "2026-01-04", "glasses": 2}],
    }
    for field, values in history.items():
        setattr(blocker, field, values)
    blocker.enforcement_mode = EnforcementMode.LIGHT
    blocker.stats["sessions_completed"] = 4
    blocker.password_hash = "original-password"
    goals = FocusGoals(blocker.goals_path)
    goal_id = goals.add_goal("Backed up goal", "daily", 3600)
    backup_path = tmp_path / "profile-backup.json"
    blocker.create_profile_backup(backup_path, "6.0.43")
    backup = json.loads(backup_path.read_text(encoding="utf-8"))
    assert "password_hash" not in backup["config"]

    for field in history:
        setattr(blocker, field, [])
    blocker.enforcement_mode = EnforcementMode.FULL
    blocker.stats["sessions_completed"] = 0
    blocker.password_hash = "current-password"
    hero_data = blocker.adhd_buster
    atomic_write_json(blocker.goals_path, [])

    blocker.restore_profile_backup(backup)

    for field, values in history.items():
        assert getattr(blocker, field) == values
    assert blocker.enforcement_mode == EnforcementMode.LIGHT
    assert blocker.stats["sessions_completed"] == 4
    assert blocker.password_hash == "current-password"
    assert blocker.adhd_buster is hero_data
    assert FocusGoals(blocker.goals_path).goals[0]["id"] == goal_id


def test_legacy_backup_preserves_fields_it_did_not_save(temporary_profile):
    blocker = temporary_profile
    blocker.water_entries = [{"date": "2026-01-04", "glasses": 2}]
    goals = FocusGoals(blocker.goals_path)
    goal_id = goals.add_goal("Current goal", "daily", 3600)

    blocker.restore_profile_backup({
        "backup_version": "6.0.42",
        "config": {"pomodoro_work": 55},
        "stats": {"sessions_completed": 3},
    })

    assert blocker.pomodoro_work == 55
    assert blocker.stats["sessions_completed"] == 3
    assert blocker.water_entries == [{"date": "2026-01-04", "glasses": 2}]
    assert FocusGoals(blocker.goals_path).goals[0]["id"] == goal_id


def test_backup_rejects_malformed_scalar_before_replacing_profile(temporary_profile):
    blocker = temporary_profile
    before = blocker.config_path.read_bytes()

    with pytest.raises(ValueError, match="toggle_hotkey"):
        blocker.restore_profile_backup({
            "backup_version": "6.0.43",
            "config": {"toggle_hotkey": {"invalid": True}},
        })

    assert blocker.config_path.read_bytes() == before


def test_restore_rolls_back_earlier_writes_if_one_file_is_locked(temporary_profile, monkeypatch):
    blocker = temporary_profile
    blocker.save_stats()
    original_config = blocker.config_path.read_bytes()
    original_stats = blocker.stats_path.read_bytes()
    hero_data = blocker.adhd_buster

    def write_json(path, data):
        if path == blocker.stats_path:
            raise PermissionError("Statistics file locked")
        atomic_write_json(path, data)

    monkeypatch.setattr(core_logic, "atomic_write_json", write_json)
    with pytest.raises(PermissionError):
        blocker.restore_profile_backup({
            "backup_version": "6.0.43",
            "config": {"pomodoro_work": 55},
            "stats": {"sessions_completed": 3},
        })

    assert blocker.config_path.read_bytes() == original_config
    assert blocker.stats_path.read_bytes() == original_stats
    assert blocker.adhd_buster is hero_data


def test_restore_rolls_back_when_the_saved_config_cannot_be_reloaded(temporary_profile, monkeypatch):
    blocker = temporary_profile
    original_config = blocker.config_path.read_bytes()
    real_load = blocker.load_config

    def load_config(*, strict=False):
        if strict:
            raise PermissionError("Could not read the restored configuration")
        real_load()

    monkeypatch.setattr(blocker, "load_config", load_config)
    with pytest.raises(PermissionError):
        blocker.restore_profile_backup({
            "backup_version": "6.0.43",
            "config": {"pomodoro_work": 55},
        })

    assert blocker.config_path.read_bytes() == original_config
    assert blocker.pomodoro_work == 25


def test_restore_refresh_loads_goals_before_updating_progress(temporary_profile, monkeypatch):
    blocker = temporary_profile
    old_manager = FocusGoals(blocker.goals_path, blocker.stats_path)
    old_manager.add_goal("Old goal", "daily", 3600)
    current_manager = FocusGoals(blocker.goals_path, blocker.stats_path)
    restored_id = current_manager.add_goal("Restored goal", "daily", 3600)
    atomic_write_json(blocker.goals_path, [current_manager.goals[-1]])
    ai_tab = SimpleNamespace(goals=old_manager)
    ai_tab.reload_components = lambda blocker: setattr(ai_tab, "goals", FocusGoals(blocker.goals_path, blocker.stats_path))
    ai_tab._refresh_data = lambda: ai_tab.goals.update_progress()
    settings_tab = SimpleNamespace(
        blocker=blocker, window=lambda: SimpleNamespace(ai_tab=ai_tab), _refresh_profile_controls=Mock(),
    )
    monkeypatch.setattr(focus_blocker_qt, "AI_AVAILABLE", True)

    SettingsTab._refresh_restored_profile(settings_tab)

    assert [goal["id"] for goal in FocusGoals(blocker.goals_path).goals] == [restored_id]


def test_factory_reset_removes_only_current_profile_data(temporary_profile, tmp_path, monkeypatch):
    blocker = temporary_profile
    blocker.save_config(create_backup=True)
    blocker.save_stats()
    atomic_write_json(blocker.goals_path, [])
    log_path = blocker.config_path.parent / "bypass_attempts.json"
    atomic_write_json(log_path, {})
    other_profile = BlockerCore("Different Profile")
    root_config = tmp_path / "config.json"
    atomic_write_json(root_config, {"unrelated": True})
    monkeypatch.setattr(blocker, "_has_active_blocks", lambda: False)

    blocker.reset_profile_data()

    assert list(blocker.config_path.parent.iterdir()) == []
    assert other_profile.config_path.exists()
    assert root_config.exists()


def test_factory_reset_exits_without_saving_deleted_profile_data(temporary_profile, monkeypatch):
    blocker = temporary_profile
    settings_tab = SimpleNamespace(blocker=blocker, _profile_data_change_allowed=lambda: True)
    monkeypatch.setattr(blocker, "_has_active_blocks", lambda: False)
    monkeypatch.setattr(focus_blocker_qt, "show_question", lambda *args: focus_blocker_qt.QtWidgets.QMessageBox.Yes)
    monkeypatch.setattr(focus_blocker_qt.QtWidgets.QInputDialog, "getText", lambda *args: ("DELETE", True))
    exit_app = Mock()
    monkeypatch.setattr(focus_blocker_qt.QtWidgets.QApplication, "exit", exit_app)

    SettingsTab._factory_reset(settings_tab)

    assert not blocker.config_path.exists()
    exit_app.assert_called_once_with(0)


class _FakeProgress:
    def __init__(self, *, has_normal: bool, has_exceptional: bool, saved_count: int):
        self._has_normal = has_normal
        self._has_exceptional = has_exceptional
        self._saved_count = saved_count

    def is_collected(self, _entity_id: str) -> bool:
        return self._has_normal

    def is_exceptional(self, _entity_id: str) -> bool:
        return self._has_exceptional

    def get_saved_encounter_count(self) -> int:
        return self._saved_count


class _FakeManager:
    def __init__(self, progress: _FakeProgress):
        self.progress = progress


def test_bookmark_status_includes_current_saved_count():
    """Bookmark status should expose current saved encounter count for UI/cost logic."""
    fake_manager = _FakeManager(
        _FakeProgress(has_normal=True, has_exceptional=False, saved_count=7)
    )

    with patch("gamification.get_entitidex_manager", return_value=fake_manager):
        status = get_bookmark_entity_status({})

    assert status["current_saved"] == 7
    assert status["has_normal"] is True
    assert status["has_exceptional"] is False


def test_force_save_syncs_hero_data_before_saving():
    """force_save should run hero sync then persist config."""
    blocker = Mock()
    blocker.adhd_buster = {"coins": 10, "inventory": [], "equipped": {}}
    blocker.save_config = Mock()

    state = GameStateManager(blocker)

    with patch("gamification.sync_hero_data") as sync_hero_data:
        state.force_save()

    sync_hero_data.assert_called_once_with(blocker.adhd_buster)
    blocker.save_config.assert_called_once()


def test_force_save_still_saves_if_sync_raises():
    """force_save should not skip persistence if hero sync fails."""
    blocker = Mock()
    blocker.adhd_buster = {"coins": 10, "inventory": [], "equipped": {}}
    blocker.save_config = Mock()

    state = GameStateManager(blocker)

    with patch("gamification.sync_hero_data", side_effect=RuntimeError("boom")):
        state.force_save()

    blocker.save_config.assert_called_once()


def test_flush_persistent_state_prefers_game_state_force_save():
    """Window flush should use GameState force_save when available and not batched."""
    blocker = Mock()
    game_state = Mock()
    game_state._batch_depth = 0
    target = SimpleNamespace(blocker=blocker, game_state=game_state)

    FocusBlockerWindow._flush_persistent_state(target)

    game_state.force_save.assert_called_once()
    blocker.save_config.assert_not_called()
    blocker.save_stats.assert_called_once()


def test_flush_persistent_state_falls_back_to_config_during_batch():
    """Window flush should avoid force_save mid-batch and fallback to save_config."""
    blocker = Mock()
    game_state = Mock()
    game_state._batch_depth = 1
    target = SimpleNamespace(blocker=blocker, game_state=game_state)

    FocusBlockerWindow._flush_persistent_state(target)

    game_state.force_save.assert_not_called()
    blocker.save_config.assert_called_once()
    blocker.save_stats.assert_called_once()


def test_flush_persistent_state_without_game_state_uses_config_fallback():
    """Window flush should persist config/stats even when GameState is missing."""
    blocker = Mock()
    target = SimpleNamespace(blocker=blocker, game_state=None)

    FocusBlockerWindow._flush_persistent_state(target)

    blocker.save_config.assert_called_once()
    blocker.save_stats.assert_called_once()


def test_flush_persistent_state_fallbacks_when_force_save_fails():
    """Window flush should still save config/stats if GameState force_save fails."""
    blocker = Mock()
    game_state = Mock()
    game_state._batch_depth = 0
    game_state.force_save.side_effect = RuntimeError("boom")
    target = SimpleNamespace(blocker=blocker, game_state=game_state)

    FocusBlockerWindow._flush_persistent_state(target)

    game_state.force_save.assert_called_once()
    blocker.save_config.assert_called_once()
    blocker.save_stats.assert_called_once()
