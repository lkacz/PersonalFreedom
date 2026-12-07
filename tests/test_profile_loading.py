import json
from pathlib import Path
from unittest.mock import Mock

import pytest

import core_logic
import focus_blocker_qt as ui
from core_logic import BlockerCore, SITE_CATEGORIES
from user_manager import UserManager


@pytest.fixture
def profile(tmp_path, monkeypatch):
    monkeypatch.setattr(core_logic, "APP_DIR", tmp_path / "data")
    return BlockerCore("Alex")


def test_category_checkboxes_control_the_next_session(profile, monkeypatch, qtbot):
    monkeypatch.setattr(ui, "SITE_CATEGORIES", SITE_CATEGORIES)
    tab = ui.CategoriesTab(profile)
    qtbot.addWidget(tab)
    for checkbox in tab.category_checks.values():
        checkbox.setChecked(False)
    assert profile.get_effective_blacklist() == []
    tab.category_checks["Gaming"].setChecked(True)
    assert set(BlockerCore("Alex").get_effective_blacklist()) == set(SITE_CATEGORIES["Gaming"])
    monkeypatch.setattr(profile, "save_config", Mock())
    profile.categories_enabled["Gaming"] = False
    tab.refresh()
    profile.save_config.assert_not_called()


def test_migrate_seeded_custom_sites_on_load_and_restore(profile):
    stock = [site for sites in SITE_CATEGORIES.values() for site in sites]
    legacy = {"blacklist": [*stock, "example.test"], "_schema_version": 1,
              "categories_enabled": dict.fromkeys(SITE_CATEGORIES, False)}
    profile.config_path.write_text(json.dumps(legacy), encoding="utf-8")
    profile.load_config()
    assert profile.get_effective_blacklist() == ["example.test"]
    profile.restore_profile_backup({"backup_version": "legacy", "config": legacy})
    assert profile.blacklist == ["example.test"]

    profile.blacklist = stock
    profile.save_config()
    assert BlockerCore("Alex").blacklist == stock
    legacy["blacklist"] = [stock[0], "example.test"]
    profile.restore_profile_backup({"backup_version": "legacy", "config": legacy})
    assert profile.blacklist == legacy["blacklist"]


@pytest.mark.parametrize("stats", [
    {"total_focus_time": "1500"}, {"best_streak": True}, {"sessions_completed": -1},
    {"last_session_date": 17}, {"daily_stats": {"2026-01-03": {"focus_time": None}}},
    {"daily_stats": {"2026-01-03": {"hourly": {"12": "60"}}}},
    {"total_focus_time": float("inf")}, {"achievements_unlocked": {}},
])
def test_invalid_backup_preserves_profile_files(profile, stats):
    profile.save_stats()
    before = [p.read_bytes() for p in (profile.config_path, profile.stats_path)]
    with pytest.raises(ValueError):
        profile.restore_profile_backup({"backup_version": "legacy", "config": {"pomodoro_work": 42}, "stats": stats})
    assert [p.read_bytes() for p in (profile.config_path, profile.stats_path)] == before
    assert profile.pomodoro_work == 25


def test_daily_stats_in_an_older_backup_can_still_record_sessions(profile):
    finished = core_logic.datetime(2026, 12, 7, 12, 0)
    day = finished.date().isoformat()
    profile.restore_profile_backup({"backup_version": "legacy", "config": {},
                                    "stats": {"daily_stats": {day: {"focus_time": 30}}}})
    profile.update_stats(60, ended_at=finished.timestamp())
    assert profile.stats["daily_stats"][day]["sessions"] == 1
    assert profile.stats["daily_stats"][day]["focus_time"] == 90


def test_counts_from_previously_restored_legacy_stats_are_recoverable(profile):
    profile.stats_path.write_text('{"total_focus_time":"1500","sessions_completed":"1"}', encoding="utf-8")
    reopened = BlockerCore("Alex")
    reopened.update_stats(60)
    persisted = json.loads(reopened.stats_path.read_text(encoding="utf-8"))
    assert persisted["total_focus_time"] == 1560
    assert persisted["sessions_completed"] == 2


def test_installed_profile_uses_setup_choice_once(tmp_path, monkeypatch):
    monkeypatch.setattr(core_logic, "APP_DIR", tmp_path / "data")
    monkeypatch.setattr(core_logic.sys, "frozen", True, raising=False)
    monkeypatch.setattr(core_logic.sys, "executable", str(tmp_path / "PersonalLiberty.exe"))
    seed = tmp_path / "installer_defaults.json"
    seed.write_text('{"enforcement_mode":"light"}', encoding="utf-8-sig")
    profile = BlockerCore("First profile")
    assert profile.enforcement_mode == "light"
    assert profile.adhd_buster["enforcement_mode_configured"]
    seed.write_text('{"enforcement_mode":"full"}', encoding="utf-8")
    assert BlockerCore("First profile").enforcement_mode == "light"
    assert BlockerCore("Second profile").enforcement_mode == "full"
    seed.unlink()
    assert not BlockerCore("Portable").adhd_buster.get("enforcement_mode_configured")


def test_old_installer_seed_allows_migration_and_retry(tmp_path, monkeypatch):
    um = UserManager(tmp_path)
    dst = um.get_user_dir("Default")
    dst.mkdir(parents=True)
    (dst / "config.json").write_text('{"enforcement_mode":"light","enforcement_mode_set_by_installer":true}')
    (tmp_path / "config.json").write_text('{"pomodoro_work":53}')
    (tmp_path / "stats.json").write_text('{"sessions_completed":17}')
    (tmp_path / "goals.json").write_text("[]")
    normal_replace = Path.replace

    def interrupt_on_stats(path, target):
        if path.name == "stats.json":
            raise PermissionError("locked")
        return normal_replace(path, target)

    with monkeypatch.context() as m:
        m.setattr(Path, "replace", interrupt_on_stats)
        with pytest.raises(PermissionError):
            um.migrate_if_needed()
    um.migrate_if_needed()
    um.migrate_if_needed()
    assert um.get_users() == ["Default"]
    assert json.loads((dst / "config.json").read_text()) == {"pomodoro_work": 53}
    assert json.loads((dst / "stats.json").read_text()) == {"sessions_completed": 17}
    assert (dst / "goals.json").exists()
    assert not (tmp_path / "stats.json").exists()


def test_upgrade_keeps_both_histories_if_default_profile_has_been_used(tmp_path):
    um = UserManager(tmp_path)
    dst = um.get_user_dir("Default")
    dst.mkdir(parents=True)
    (dst / "stats.json").write_text('{"sessions_completed":5}')
    (tmp_path / "stats.json").write_text('{"sessions_completed":17}')
    um.migrate_if_needed()
    um.migrate_if_needed()
    assert json.loads((dst / "stats.json").read_text())["sessions_completed"] == 5
    recovered = um.get_user_dir("Recovered Legacy Profile")
    assert json.loads((recovered / "stats.json").read_text())["sessions_completed"] == 17
    assert len(um.get_users()) == 2
