"""The ILS analysis landing watchdog (scripts/ils_landing_watchdog.ps1).

Every 08:20 fire of "RPE ILS Analysis Landing" from 2026-12-05 to 12-09 was ended at the task's 50-minute
limit (result 267014) without ever reaching main(): landing_latest.md, which --apply truncates first thing,
stayed dated 2026-12-04, and nothing noticed for five days. The watchdog checks from outside, kills a
suspended land_ils_analysis.py and starts the task at most ONCE.

These tests run the script's real functions in Windows PowerShell with the scheduler, process and
sleep calls stubbed, and a real temporary file as the report.
"""
import os
import re
import shutil
import subprocess

import pytest

POWERSHELL = shutil.which("powershell") or shutil.which("powershell.exe")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "ils_landing_watchdog.ps1")
REGISTER = os.path.join(ROOT, "scripts", "register_ils_landing_watchdog_task.ps1")

needs_ps = pytest.mark.skipif(not POWERSHELL, reason="Windows PowerShell is not available")


def _source():
    return open(SCRIPT, encoding="utf-8").read()


def _function_text(name):
    m = re.search(r"function %s[ (].*?\n\}\n" % re.escape(name), _source(), re.S)
    assert m, "%s not found in the watchdog" % name
    return m.group(0)


def _powershell(prog):
    out = subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-Command", prog],
                         capture_output=True, text=True, timeout=90)
    assert out.returncode == 0, out.stderr
    return out.stdout.strip()


def _ps_proc(pid, cpu, handles, parent=1, minutes_old=10):
    return (f"[pscustomobject]@{{ ProcessId = {pid}; ParentProcessId = {parent}; "
            f"CreationDate = (Get-Date).AddMinutes(-{minutes_old}); Cpu = {cpu}; Handles = {handles}; "
            f"CommandLine = 'pythonw.exe C:\\x\\scripts\\land_ils_analysis.py --apply --current-only' }}")


def _scenario(report_minutes_before_fire, procs=(), task_state="Ready", fired_today=True,
              on_start_report=True, on_start_procs=(), result=267014):
    """Run Invoke-LandingWatchdog against the stubs; return (exit, starts, stops, log lines)."""
    procs_ps = ", ".join(_ps_proc(*p) for p in procs)
    start_procs_ps = ", ".join(_ps_proc(*p) for p in on_start_procs)
    fire = ("(Get-Date).AddMinutes(-15)" if fired_today else "(Get-Date).AddDays(-1)")
    report_set = ("$null" if report_minutes_before_fire is None else
                  f"(Get-Item $ReportPath).LastWriteTime = $script:fire.AddMinutes(-({report_minutes_before_fire}))")
    prog = f"""
$ErrorActionPreference = 'Stop'
$MainTaskName = 'RPE ILS Analysis Landing'
$MinAgeSecondsToJudge = 240; $ClockSlackSeconds = 120; $WaitAfterRetrySeconds = 200; $StateWaitSeconds = 60
$ProcessMatch = '*land_ils_analysis.py*'
$dir = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $dir | Out-Null
$ReportPath = Join-Path $dir 'landing_latest.md'
$script:fire = {fire}
if ($script:fire.Date -ne (Get-Date).Date -and {'$true' if fired_today else '$false'}) {{ $script:fire = (Get-Date).Date.AddSeconds(1) }}
Set-Content -Path $ReportPath -Value '# ILS analysis landing'
{report_set}
$script:procs = @({procs_ps})
$script:starts = 0; $script:stops = 0; $script:lines = @()
function Write-Log([string]$msg) {{ $script:lines += $msg }}
function Kill-ProcessTree([int]$rootPid) {{
    $script:lines += "kill " + $rootPid
    $script:procs = @($script:procs | Where-Object {{ $_.ProcessId -ne $rootPid }})
}}
function Get-ScheduledTaskInfo {{ [pscustomobject]@{{ LastRunTime = $script:fire; LastTaskResult = {result} }} }}
function Get-ScheduledTask {{ [pscustomobject]@{{ State = '{task_state}' }} }}
function Stop-ScheduledTask {{ $script:stops++ }}
function Start-ScheduledTask {{
    $script:starts++
    {'(Get-Item $ReportPath).LastWriteTime = (Get-Date).AddSeconds(5)' if on_start_report else ''}
    $script:procs = @($script:procs) + @({start_procs_ps})
}}
function Start-Sleep {{ }}
function Get-CimInstance {{ $script:procs }}
function Get-Process {{
    param($Id, $ErrorAction)
    $p = $script:procs | Where-Object {{ $_.ProcessId -eq $Id }}
    [pscustomobject]@{{ CPU = $p.Cpu; HandleCount = $p.Handles }}
}}
{_function_text("Test-ReportWrittenSince")}
{_function_text("Find-LandingProcesses")}
{_function_text("Kill-StuckRoots")}
{_function_text("Invoke-LandingWatchdog")}
$rc = Invoke-LandingWatchdog
"rc=" + $rc + " starts=" + $script:starts + " stops=" + $script:stops
$script:lines -join "`n"
Remove-Item -Recurse -Force $dir
"""
    out = _powershell(prog).splitlines()
    m = re.match(r"rc=(\d+) starts=(\d+) stops=(\d+)", out[0])
    assert m, out
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), "\n".join(out[1:])


# ------------------------------------------------------------------ healthy
@needs_ps
def test_a_fire_that_wrote_its_report_is_silent():
    rc, starts, stops, log = _scenario(report_minutes_before_fire=-1)     # written a minute after the fire
    assert (rc, starts, stops, log) == (0, 0, 0, "")


@needs_ps
def test_the_shares_clock_a_minute_behind_still_counts():
    rc, starts, _, log = _scenario(report_minutes_before_fire=1)          # inside the 120 s slack
    assert (rc, starts, log) == (0, 0, "")


# ------------------------------------------------------------------ the 2026-12-05..09 case
@needs_ps
def test_a_suspended_fire_is_killed_and_retried_once():
    rc, starts, _, log = _scenario(report_minutes_before_fire=60 * 24, procs=[(1001, "$null", 0)])
    assert starts == 1
    assert rc == 0
    assert re.search(r"PID 1001 \(parent 1\): age \d+s, CPU 0, handles 0 -- created suspended", log), log
    assert "kill 1001" in log
    assert "recovered" in log


@needs_ps
def test_a_hand_run_earlier_today_does_not_hide_a_fire_that_never_ran():
    """1607 was landed by hand on 2026-12-09: a report written before the fire is not the fire's."""
    rc, starts, _, log = _scenario(report_minutes_before_fire=60)
    assert (rc, starts) == (0, 1)
    assert "ended without writing its report" in log


@needs_ps
def test_a_suspended_parent_and_child_are_killed_from_the_root():
    rc, starts, _, log = _scenario(60, procs=[(1001, "$null", 0, 1), (1002, "$null", 0, 1001)])
    kills = [l for l in log.splitlines() if l.startswith("kill ")]
    assert kills == ["kill 1001"]
    assert starts == 1


@needs_ps
def test_a_retry_that_is_suspended_too_is_killed_and_never_started_again():
    rc, starts, _, log = _scenario(60, procs=[(1001, "$null", 0)], on_start_report=False,
                                   on_start_procs=[(2001, "$null", 0)])
    assert starts == 1
    assert rc == 1
    assert "kill 2001" in log and "gave up" in log


@needs_ps
def test_a_live_retry_that_has_not_written_yet_is_left_to_run():
    rc, starts, _, log = _scenario(60, procs=[(1001, "$null", 0)], on_start_report=False,
                                   on_start_procs=[(2001, 2.5, 180)])
    assert (rc, starts) == (1, 1)
    assert "kill 2001" not in log and "left to run" in log


@needs_ps
def test_a_task_still_running_after_the_kill_is_ended_before_the_one_start():
    """IgnoreNew drops a start while the task reads Running."""
    rc, starts, stops, _ = _scenario(60, procs=[(1001, "$null", 0)], task_state="Running")
    assert (starts, stops) == (1, 1)


# ------------------------------------------------------------------ never start
@needs_ps
def test_a_live_landing_process_is_never_killed_or_doubled():
    rc, starts, _, log = _scenario(60, procs=[(1001, 3.2, 210)], task_state="Running")
    assert (rc, starts) == (1, 0)
    assert "kill 1001" not in log and "human look" in log


@needs_ps
def test_a_task_that_has_not_fired_today_is_left_for_a_human():
    rc, starts, _, log = _scenario(60, fired_today=False)
    assert (rc, starts) == (1, 0)
    assert "has not fired today" in log


@needs_ps
def test_a_suspended_leftover_from_an_earlier_day_is_still_cleared():
    """The scheduler's limit left suspended source-watch processes alive for days."""
    rc, starts, _, log = _scenario(60, procs=[(1001, "$null", 0, 1, 60 * 30)], fired_today=False)
    assert "kill 1001" in log and starts == 1


@needs_ps
def test_a_young_process_is_not_judged():
    rc, starts, _, log = _scenario(60, procs=[(1001, "$null", 0, 1, 1)], task_state="Running")
    assert starts == 0 and "kill 1001" not in log


# ------------------------------------------------------------------ shape
def test_the_watchdog_starts_the_task_in_one_place_only():
    assert _source().count("Start-ScheduledTask -TaskName") == 1


def test_the_find_function_emits_objects_and_never_returns_a_collection():
    fn = _function_text("Find-LandingProcesses")
    assert "return" not in fn and "+=" not in fn
    assert "@(Find-LandingProcesses)" in _source()


def test_the_script_is_ascii():
    """Windows PowerShell 5.1 reads a BOM-less script as ANSI."""
    for path in (SCRIPT, REGISTER):
        open(path, encoding="ascii").read()


def test_the_registered_task_runs_the_watchdog_after_the_landing():
    reg = open(REGISTER, encoding="utf-8").read()
    assert '$TaskName = "RPE ILS Analysis Landing Watchdog"' in reg
    assert '[string]$Time = "08:35"' in reg
    assert "scripts\\ils_landing_watchdog.ps1" in reg
    assert "-MultipleInstances IgnoreNew" in reg
