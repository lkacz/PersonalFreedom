"""Verify Windows cleanup on disposable files and the installer's event ordering."""

import codecs
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re
import shutil
import subprocess
from uuid import uuid4

import pytest


ROOT = Path(__file__).resolve().parents[1]
POWERSHELL = shutil.which("powershell.exe")
START = b"# === Personal Liberty BLOCK START ==="
END = b"# === Personal Liberty BLOCK END ==="
BLOCK = START + b"\r\n127.0.0.1 example.org\n" + END + b"\r"


def test_setup_preserves_profiles_until_uninstall_is_confirmed():
    script = (ROOT / "installer.iss").read_text(encoding="utf-8")
    assert "AppMutex=PersonalLiberty_SingleInstance_Mutex" in script
    assert "taskkill.exe" not in script.lower()
    assert "function InitializeSetup" not in script
    assert "function InitializeUninstall" not in script
    assert r"users\Default" not in script
    assert r"{app}\installer_defaults.json" in script
    uninstall = script.split("procedure CurUninstallStepChanged", 1)[1]
    assert uninstall.index("CurUninstallStep = usUninstall") < uninstall.index("if not Exec(")
    assert uninstall.index("if ResultCode <> 0") < uninstall.index("RemoveProfileData := MsgBox")
    assert uninstall.index("usPostUninstall) and RemoveProfileData") < uninstall.index("DelTree(")


def test_autostart_retirement_only_runs_after_installation():
    script = (ROOT / "installer.iss").read_text(encoding="utf-8")
    postinstall = script.split("procedure CurStepChanged", 1)[1].split("procedure CurUninstallStepChanged", 1)[0]
    choice = "(SelectedEnforcementMode = 'full') and WizardIsTaskSelected('autostart')"
    assert postinstall.index("if CurStep <> ssPostInstall then\n    Exit;") < postinstall.index(choice)
    assert "else\n    RemoveInstallerAutostart();" in postinstall.split(choice)[1]
    assert script.count("RemoveInstallerAutostart();") == 2  # declaration and committed call


@pytest.mark.skipif(not POWERSHELL, reason="requires Windows PowerShell")
@pytest.mark.parametrize("kind", ["current", "legacy", "other-install", "manual", "other-trigger"])
def test_autostart_retirement_matches_the_installer_task(tmp_path, kind):
    # Exercise the PowerShell embedded in Inno against an in-memory scheduler.
    script = (ROOT / "installer.iss").read_text(encoding="utf-8")
    body = script.split("procedure RemoveInstallerAutostart();")[1].split("PSCommand := ", 1)[1]
    body = body.split("\n  if not (Exec(", 1)[0]
    path_expression = r"QuotePowerShellString(ExpandConstant('{app}\{#MyAppExeName}'))"
    assert path_expression in body
    body = body.replace(path_expression, "'$env:PL_TEST_EXE'")
    assembled = "".join(s.replace("''", "'") for s in re.findall(r"'((?:''|[^'])*)'", body))
    command = assembled.split('-Command "', 1)[1].removesuffix('"')
    recorder = tmp_path / "removed"
    mocks = """
$exe = $env:PL_TEST_EXE
$kind = $env:PL_TEST_KIND
$action = @{ Execute = $exe; Arguments = '--minimized'; WorkingDirectory = '' }
$trigger = @{ CimClass = @{ CimClassName = 'MSFT_TaskLogonTrigger' } }
$task = [pscustomobject]@{ TaskName = 'PersonalLibertyAutostart'; Description = 'Personal Liberty installer';
    Actions = @($action); Triggers = @($trigger); Settings = @{ StartWhenAvailable = $true } }
if ($kind -eq 'legacy') { $task.Description = ''; $action.Execute = [char]34 + $exe + [char]34 }
if ($kind -eq 'other-install') { $action.Execute = 'C:\\another\\PersonalLiberty.exe' }
if ($kind -eq 'manual') { $task.Description = 'Personal Liberty Focus Blocker - Autostart' }
if ($kind -eq 'other-trigger') { $trigger.CimClass.CimClassName = 'MSFT_TaskTimeTrigger' }
function Get-ScheduledTask { param($TaskPath); if ($TaskPath -ne '\\') { throw 'Wrong task folder' }; $task }
function Unregister-ScheduledTask { param($InputObject, $Confirm); [IO.File]::WriteAllText($env:PL_TEST_RECORD, 'removed') }
"""
    run = subprocess.run(
        [POWERSHELL, "-NoProfile", "-NonInteractive", "-Command", mocks + command],
        env={**os.environ, "PL_TEST_KIND": kind, "PL_TEST_EXE": str(tmp_path / "PersonalLiberty.exe"),
             "PL_TEST_RECORD": str(recorder)},
        capture_output=True,
        check=False,
        timeout=30,
    )
    assert run.returncode == 0, run.stderr
    assert recorder.exists() == (kind in ("current", "legacy"))


@pytest.mark.skipif(not POWERSHELL, reason="requires Windows PowerShell")
@pytest.mark.parametrize(
    ("original", "expected"),
    [
        (b"\x80 comment\r\n\n\n" + BLOCK + BLOCK + b"tail  ", b"\x80 comment\r\n\n\n" + b"tail  "),
        (codecs.BOM_UTF8 + BLOCK + b"tail", codecs.BOM_UTF8 + b"tail"),
        ((BLOCK.decode("ascii") + "tail").encode("utf-16"), "tail".encode("utf-16")),
        (b"comment " + START + b"\r\n" + END.lower(), b"comment " + START + b"\r\n" + END.lower()),
        (b"", b""),
        (START + b"\r\n127.0.0.1 example.org", None),
        (END, None),
        (START + b"\n" + BLOCK, None),
    ],
    ids=["mixed-bytes", "utf8-bom", "utf16", "unrelated-comments", "empty", "missing-end", "stray-end", "nested"],
)
def test_cleanup_preserves_unmanaged_bytes_and_rejects_bad_markers(tmp_path, original, expected):
    hosts = tmp_path / "hosts"
    hosts.write_bytes(original)
    code = (
        ". $env:PL_TEST_SCRIPT; "
        "if (Remove-PersonalLibertyBlocks $env:PL_TEST_HOSTS) { exit 0 }; exit 1"
    )
    run = subprocess.run(
        [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", code],
        env={**os.environ, "PL_TEST_SCRIPT": str(ROOT / "cleanup_hosts.ps1"), "PL_TEST_HOSTS": str(hosts)},
        capture_output=True,
        check=False,
        timeout=30,
    )
    assert run.returncode == (1 if expected is None else 0), run.stdout + run.stderr
    assert hosts.read_bytes() == (original if expected is None else expected)
    backups = list(tmp_path.glob("hosts.pf_backup_*"))
    if expected is not None and expected != original:
        assert [path.read_bytes() for path in backups] == [original]
    else:
        assert not backups


@pytest.mark.skipif(not POWERSHELL, reason="requires Windows PowerShell")
@pytest.mark.parametrize("live", [True, False], ids=["live-owner", "reused-pid"])
def test_cleanup_respects_owner_across_profiles(tmp_path, live):
    hosts = tmp_path / "hosts"
    # Use this test process as the owner. A 1970 timestamp simulates a reused PID.
    started = datetime.now(timezone.utc) + timedelta(seconds=1) if live else datetime(1970, 1, 1, tzinfo=timezone.utc)
    owner = f"# Personal Liberty owner: {os.getpid()} {started.isoformat()}".encode("ascii")
    original = b"# keep\r\n" + START + b"\r\n" + owner + b"\r\n" + END + b"\r\n"
    hosts.write_bytes(original)
    run = subprocess.run(
        [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command",
         ". $env:PL_TEST_SCRIPT; if (Remove-PersonalLibertyBlocks $env:PL_TEST_HOSTS) { exit 0 }; exit 1"],
        env={**os.environ, "PL_TEST_SCRIPT": str(ROOT / "cleanup_hosts.ps1"), "PL_TEST_HOSTS": str(hosts)},
        capture_output=True, timeout=30,
    )
    assert run.returncode == (1 if live else 0), run.stdout + run.stderr
    assert hosts.read_bytes() == (original if live else b"# keep\r\n")


@pytest.mark.skipif(not POWERSHELL, reason="requires Windows PowerShell")
def test_python_and_powershell_serialize_hosts_edits(tmp_path, monkeypatch):
    import core_logic

    mutex = rf"Local\PL-test-{uuid4().hex}"
    monkeypatch.setattr(core_logic, "HOSTS_MUTEX_NAME", mutex)
    hosts = tmp_path / "hosts"
    hosts.write_bytes(BLOCK)
    env = {**os.environ, "PL_TEST_SCRIPT": str(ROOT / "cleanup_hosts.ps1"), "PL_TEST_HOSTS": str(hosts),
           "PL_TEST_MUTEX": mutex}
    command = [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command",
               ". $env:PL_TEST_SCRIPT; $hostsMutexName = $env:PL_TEST_MUTEX; "
               "if (Remove-PersonalLibertyBlocks $env:PL_TEST_HOSTS) { exit 0 }; exit 1"]
    with core_logic._hosts_transaction():
        busy = subprocess.run(command, env=env, capture_output=True, timeout=15)
        assert busy.returncode == 1, busy.stdout + busy.stderr
        assert hosts.read_bytes() == BLOCK
    subprocess.run(command, env=env, check=True, capture_output=True, timeout=15)
    assert hosts.read_bytes() == b""


@pytest.mark.skipif(not POWERSHELL, reason="requires Windows PowerShell")
@pytest.mark.parametrize("failure", ["running-app", "locked-file", "incomplete-block"])
def test_uninstall_returns_failure_and_retains_hosts(tmp_path, failure):
    hosts = tmp_path / "System32" / "drivers" / "etc" / "hosts"
    hosts.parent.mkdir(parents=True)
    original = START if failure == "incomplete-block" else BLOCK
    hosts.write_bytes(original)
    # Configure the child shell before running the production entry point.
    # All paths and the process inventory belong to this fixture.
    code = (
        "$env:SystemRoot = $env:PL_TEST_WINDOWS; "
        "function Get-Process { if ($env:PL_TEST_FAILURE -eq 'running-app') { 'busy' } }; "
        "if ($env:PL_TEST_FAILURE -eq 'locked-file') { "
        "$lock = [IO.File]::Open($env:PL_TEST_HOSTS, 'Open', 'ReadWrite', 'None') }; "
        "& $env:PL_TEST_SCRIPT -Silent -Uninstall; exit $LASTEXITCODE"
    )
    run = subprocess.run(
        [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", code],
        env={
            **os.environ,
            "PL_TEST_SCRIPT": str(ROOT / "cleanup_hosts.ps1"),
            "PL_TEST_HOSTS": str(hosts),
            "PL_TEST_WINDOWS": str(tmp_path),
            "PL_TEST_FAILURE": failure,
        },
        capture_output=True,
        check=False,
        timeout=30,
    )
    assert run.returncode == 1, run.stdout + run.stderr
    assert list(hosts.parent.iterdir()) == [hosts]
    assert hosts.read_bytes() == original
