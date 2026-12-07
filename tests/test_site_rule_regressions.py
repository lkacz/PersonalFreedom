import json
import threading
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import browser_monitor as monitor
import core_logic as core


def test_site_export_import_preserves_exact_rules_categories_and_local_sites(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "APP_DIR", tmp_path)
    source = core.BlockerCore("Source")
    destination = core.BlockerCore("Destination")
    source.add_site("blocked.test")
    source.add_site("only-www.test")
    source.remove_site("only-www.test")
    source.add_to_whitelist("youtube.com")
    source.categories_enabled["Shopping"] = False
    destination.add_site("local.test")

    path = tmp_path / "sites.json"
    assert source.export_config(path)
    assert destination.import_config(path)
    saved = core.BlockerCore("Destination")
    assert set(saved.blacklist) == {*source.blacklist, "local.test", "www.local.test"}
    assert saved.whitelist == source.whitelist
    assert saved.categories_enabled == source.categories_enabled
    assert set(saved.get_effective_blacklist()) == {*source.get_effective_blacklist(), "local.test", "www.local.test"}


@pytest.mark.parametrize("data", [
    {"backup_version": "1.0", "config": {"blacklist": ["sample.test"]}},
    {"blacklist": [], "whitelist": []}, {"blacklist": ["invalid host"]},
    {"blacklist": ["new.test"], "categories_enabled": {"Shopping": "false"}}, [],
])
def test_unusable_site_file_is_rejected_without_changing_the_profile(tmp_path, monkeypatch, data):
    monkeypatch.setattr(core, "APP_DIR", tmp_path)
    profile = core.BlockerCore("Test")
    profile.add_site("existing.test")
    before = profile.config_path.read_bytes()
    path = tmp_path / "other.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert not profile.import_config(path)
    assert profile.config_path.read_bytes() == before
    assert profile.blacklist == ["existing.test", "www.existing.test"]


def test_failed_site_import_can_be_retried_without_partial_updates(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "APP_DIR", tmp_path)
    profile = core.BlockerCore("Test")
    path = tmp_path / "sites.json"
    path.write_text(json.dumps({"whitelist": ["allowed.test"], "categories_enabled": {"Shopping": False}}))
    with monkeypatch.context() as failed:
        failed.setattr(core, "atomic_write_json", Mock(side_effect=OSError("disk full")))
        assert not profile.import_config(path)
    assert profile.whitelist == []
    assert profile.categories_enabled["Shopping"]
    assert profile.import_config(path)
    assert profile.whitelist == ["allowed.test"]
    assert not profile.categories_enabled["Shopping"]
    assert profile.add_to_whitelist("allowed.test")
    assert profile.whitelist == ["allowed.test", "www.allowed.test"]


@pytest.mark.parametrize(("filename", "expected"), [("msedge.exe", "edge"), ("notepad.exe", None)])
def test_foreground_browser_lookup_uses_the_process_image_and_closes_the_handle(monkeypatch, filename, expected):
    def query_image(handle, flags, buffer, size):
        buffer.value = "C:/Program Files/Fake/" + filename
        return True

    kernel = SimpleNamespace(OpenProcess=Mock(return_value=4), QueryFullProcessImageNameW=query_image,
                             CloseHandle=Mock())
    monkeypatch.setattr(monitor, "WINDOWS_API_AVAILABLE", True)
    monkeypatch.setattr(monitor, "user32", SimpleNamespace(GetWindowThreadProcessId=lambda *_: 1))
    monkeypatch.setattr(monitor, "kernel32", kernel)
    assert monitor.get_window_browser(1) == expected
    kernel.CloseHandle.assert_called_once_with(4)


def test_light_mode_applies_the_nearest_rule_and_never_matches_an_ancestor(monkeypatch):
    alerts = []
    watcher = monitor.BrowserMonitor(
        ["example.test", "games.other.test", "news.work.example.test"], alerts.append,
        allowed_sites=["work.example.test"],
    )
    monkeypatch.setattr(monitor, "get_active_window_info", lambda: (1, "Browser"))
    monkeypatch.setattr(monitor, "get_window_browser", lambda hwnd: "chrome")
    for domain in ("other.test", "work.example.test", "sub.work.example.test", "play.example.test",
                   "news.work.example.test", "games.other.test"):
        monkeypatch.setattr(monitor, "get_browser_url_from_address_bar", lambda *_: f"https://{domain}:443/path")
        watcher._check_active_window()
    assert alerts == ["example.test", "news.work.example.test", "games.other.test"]


@pytest.mark.parametrize(("browser", "title", "expected"), [
    (None, "Chrome YouTube notes.txt - Notepad", []),
    ("chrome", "YouTube classroom tutorial - Google Search - Google Chrome", []),
    ("chrome", "youtube.com - Google Search - Google Chrome", []),
    ("chrome", "A tutorial about youtube.com - Google Chrome", []),
    ("chrome", "An actual video - YouTube - Google Chrome", ["youtube.com"]),
    ("firefox", "A story | news.example.test — Mozilla Firefox", ["news.example.test"]),
])
def test_title_fallback_requires_a_verified_browser_and_terminal_site_label(monkeypatch, browser, title, expected):
    alerts = []
    watcher = monitor.BrowserMonitor(["youtube.com", "news.example.test"], alerts.append)
    monkeypatch.setattr(monitor, "get_active_window_info", lambda: (1, title))
    monkeypatch.setattr(monitor, "get_window_browser", lambda hwnd: browser)
    monkeypatch.setattr(monitor, "get_browser_url_from_address_bar", lambda *_: None)
    watcher._check_active_window()
    assert alerts == expected


def test_explicit_allow_is_respected_when_brand_cannot_identify_a_subdomain(monkeypatch):
    alerts = []
    watcher = monitor.BrowserMonitor(["youtube.com"], alerts.append, allowed_sites=["work.youtube.com"])
    monkeypatch.setattr(monitor, "get_active_window_info", lambda: (1, "An actual video - YouTube - Google Chrome"))
    monkeypatch.setattr(monitor, "get_window_browser", lambda hwnd: "chrome")
    monkeypatch.setattr(monitor, "get_browser_url_from_address_bar", lambda *_: None)
    watcher._check_active_window()
    assert not alerts


def test_monitor_matches_international_hosts_in_address_and_title(monkeypatch):
    domain = "żaba.test"
    rule = domain.encode("idna").decode("ascii")
    assert monitor.extract_domain_from_title(domain + " - Firefox") == rule
    alerts = []
    watcher = monitor.BrowserMonitor([rule], alerts.append)
    monkeypatch.setattr(monitor, "get_active_window_info", lambda: (1, ""))
    monkeypatch.setattr(monitor, "get_window_browser", lambda _: "firefox")
    monkeypatch.setattr(monitor, "get_browser_url_from_address_bar", lambda *_: "https://" + domain)
    watcher._check_active_window()
    assert alerts == [rule]


def test_delayed_address_read_is_discarded_after_restart(monkeypatch):
    first_read = threading.Event()
    release = threading.Event()
    second_alert = threading.Event()
    alerts = []

    def read_address(*args):
        if not first_read.is_set():
            first_read.set()
            release.wait(5)
        return "example.test"

    def receive(site):
        alerts.append(site)
        second_alert.set()

    monkeypatch.setattr(monitor, "WINDOWS_API_AVAILABLE", True)
    monkeypatch.setattr(monitor, "_automation_backends", lambda: (None, None))
    monkeypatch.setattr(monitor, "get_active_window_info", lambda: (1, "Browser"))
    monkeypatch.setattr(monitor, "get_window_browser", lambda _: "chrome")
    monkeypatch.setattr(monitor, "get_browser_url_from_address_bar", read_address)
    watcher = monitor.BrowserMonitor(["example.test"], receive, check_interval=60, cooldown_seconds=0)
    watcher.start()
    original = watcher._thread
    try:
        assert first_read.wait(2)
        watcher.stop()
        watcher.start()
        assert second_alert.wait(2)
    finally:
        release.set()
        original.join(2)
        watcher.stop()
    assert not original.is_alive()
    assert alerts == ["example.test"]


def test_unavailable_platform_cannot_claim_light_monitoring(monkeypatch):
    monkeypatch.setattr(monitor, "WINDOWS_API_AVAILABLE", False)
    with pytest.raises(RuntimeError, match="Windows"):
        monitor.BrowserMonitor(["example.test"], Mock()).start()


def test_session_owns_its_light_monitor_distraction_flag(monkeypatch):
    import focus_blocker_qt as ui

    monkeypatch.setattr(ui, "EnforcementMode", core.EnforcementMode)
    factory = Mock(side_effect=lambda *args, **kwargs: Mock())
    monkeypatch.setattr(monitor, "create_browser_monitor", factory)
    window = SimpleNamespace(
        browser_monitor=None, timer_tab=SimpleNamespace(), browser_violation_detected=Mock(),
        blocker=SimpleNamespace(session_id="first", active_enforcement_mode=core.EnforcementMode.LIGHT,
                                get_effective_blacklist=lambda: ["example.test"], whitelist=["work.example.test"]),
    )
    ui.FocusBlockerWindow._start_browser_monitor(window)
    first_flag = window.timer_tab._light_distractions
    first_callback = factory.call_args.args[1]
    assert factory.call_args.kwargs["allowed_sites"] == ["work.example.test"]
    ui.FocusBlockerWindow._stop_browser_monitor(window)
    window.blocker.session_id = "second"
    ui.FocusBlockerWindow._start_browser_monitor(window)
    first_callback("example.test")
    assert first_flag.is_set()
    assert not window.timer_tab._light_distractions.is_set()
    factory.call_args.args[1]("example.test")
    assert window.timer_tab._light_distractions.is_set()
    window.browser_violation_detected.emit.assert_called_with("second", "example.test")
