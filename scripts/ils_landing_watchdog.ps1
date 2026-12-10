<#
.SYNOPSIS
    Detect and recover an "RPE ILS Analysis Landing" fire that never reached the landing's own code.

.DESCRIPTION
    Every 08:20 fire of "RPE ILS Analysis Landing" from 2026-12-05 to 2026-12-09 ended with result
    267014 (0x41306: Task Scheduler ended it at its 50-minute limit) and never reached main():
    land_ils_analysis.py --apply truncates Build Artifacts\ils_analysis\landing_latest.md as its
    first act, and that file and Inputs\ILS Analysis\_schedule\pulls.json both stayed dated
    2026-12-04. The same script by hand did a full dry run in 30 s and a one-client --apply in under
    two minutes. CSM Sheila read the stale pulls.json and showed client 1607's ILS Review card as
    "waiting for ILS data" while the analysts' 2026-12-02 pull sat on their share; 1191, 1587 and
    1832 had current pulls unlanded too.

    It is the same class as the 08:00 source watch's suspended fires (watch_task_watchdog.ps1, and
    docs/OPERATIONS-source-watch.md): a process that never runs our code cannot time itself out,
    so health is checked from OUTSIDE, by this second task.

    What one fire does (Invoke-LandingWatchdog):
      * Today's fire wrote landing_latest.md after it started: healthy, exit 0, says nothing.
        "After it started" is measured against the task's own LastRunTime, not "today": a hand
        --apply earlier in the day (1607's, 2026-12-09) must not hide a fire that never ran.
      * A land_ils_analysis.py process that is LIVE (CPU or handles) while the report has not moved
        is logged for a human look and left alone: a second copier is never started beside it.
      * Otherwise, any land_ils_analysis.py process with the suspended signature (near-zero CPU and
        handles, at least MinAgeSecondsToJudge old, any age above that: the scheduler's limit left
        suspended source-watch processes alive for days) is killed from its roots, and the task is
        started ONCE. The same single retry is made when today's fire has already ended without
        writing its report and no process is left.
      * The retry is checked once, WaitAfterRetrySeconds later. If it wrote its report: recovered.
        If it is suspended too, it is killed and the watchdog gives up for a human; there is never a
        second start. A live retry that has not written yet is left to run.
      * The data root unreachable (off the VPN): exit 2, nothing touched.
    Every line goes to Build Artifacts\ils_analysis\landing_watchdog.log.

.PARAMETER MainTaskName
    The task to watch. Default "RPE ILS Analysis Landing".

.PARAMETER MinAgeSecondsToJudge
    A process younger than this is not judged. Default 240.

.PARAMETER ClockSlackSeconds
    The report's time comes from the share's clock and the fire's from this PC's; a report this many
    seconds before the fire still counts as written by it. Default 120.

.PARAMETER WaitAfterRetrySeconds
    How long after the retry to look at the report. A healthy run writes it within seconds. Default 200.

.PARAMETER StateWaitSeconds
    After the kill, how long to wait for the task to leave Running before ending the instance with
    Stop-ScheduledTask (the task is MultipleInstances IgnoreNew: a start while it reads Running is
    silently dropped). Default 60.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\ils_landing_watchdog.ps1
    (scheduled by register_ils_landing_watchdog_task.ps1; a hand run on a healthy day is a silent no-op,
    but on a stale day it retries the landing, which is a copy run: not beside one already going)
#>
[CmdletBinding()]
param(
    [string]$MainTaskName = "RPE ILS Analysis Landing",
    [int]$MinAgeSecondsToJudge = 240,
    [int]$ClockSlackSeconds = 120,
    [int]$WaitAfterRetrySeconds = 200,
    [int]$StateWaitSeconds = 60
)

$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$ProcessMatch = "*land_ils_analysis.py*"

# Same resolution rule as rpe_env.py and watch_task_watchdog.ps1: RPE_DATA_ROOT, else .env.
function Get-DataRoot {
    if ($env:RPE_DATA_ROOT) { return $env:RPE_DATA_ROOT }
    $envFile = Join-Path $Repo ".env"
    if (Test-Path $envFile) {
        foreach ($line in Get-Content $envFile) {
            if ($line -match '^\s*RPE_DATA_ROOT\s*=\s*(.+?)\s*$') { return $Matches[1] }
        }
    }
    throw "RPE_DATA_ROOT not found in the environment or $envFile"
}

function Write-Log([string]$msg) {
    $line = "{0}  {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $msg
    Write-Host $line
    Add-Content -Path $WatchdogLog -Value $line
}

# Did a landing run write its report at or after $since? The --apply run truncates landing_latest.md
# first thing in main() and writes a line per step, so any write after the fire proves the fire ran.
function Test-ReportWrittenSince([datetime]$since) {
    if (-not (Test-Path $ReportPath)) { return $false }
    $written = (Get-Item $ReportPath).LastWriteTime
    return $written -ge $since.AddSeconds(-$ClockSlackSeconds)
}

# The landing processes, one object per process written to the pipeline: callers wrap the call in
# @(). That is the one shape Windows PowerShell 5.1 counts right for 0, 1 and n (see
# watch_task_watchdog.ps1 and tests/test_watchdog_single_process.py for the two counting bugs the
# other shapes made). Do not return a collection from this function.
function Find-LandingProcesses {
    $procs = Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" |
        Where-Object { $_.CommandLine -and $_.CommandLine -like $ProcessMatch }
    foreach ($p in $procs) {
        $ageSec = ((Get-Date) - $p.CreationDate).TotalSeconds
        try {
            $live = Get-Process -Id $p.ProcessId -ErrorAction Stop
            $cpu = if ($live.CPU) { $live.CPU } else { 0 }
            $handles = $live.HandleCount
        } catch {
            continue   # gone between the CIM query and now
        }
        $state = "running"
        if ($cpu -lt 0.05 -and $handles -lt 10) {
            $state = if ($ageSec -ge $MinAgeSecondsToJudge) { "created suspended" } else { "too young to judge" }
        }
        [pscustomobject]@{
            ProcessId = $p.ProcessId; ParentProcessId = $p.ParentProcessId
            AgeSeconds = [int]$ageSec; CPU = $cpu; Handles = $handles
            Reason = $state; CommandLine = $p.CommandLine
        }
    }
}

function Kill-ProcessTree([int]$rootPid) {
    $all = Get-CimInstance Win32_Process
    $children = $all | Where-Object { $_.ParentProcessId -eq $rootPid }
    foreach ($c in $children) { Kill-ProcessTree -rootPid $c.ProcessId }
    try { Stop-Process -Id $rootPid -Force -ErrorAction Stop; Write-Log "  killed PID $rootPid" }
    catch { Write-Log "  PID $rootPid already gone" }
}

function Kill-StuckRoots($stuck) {
    foreach ($s in $stuck) {
        Write-Log ("  PID {0} (parent {1}): age {2}s, CPU {3}, handles {4} -- {5}" -f `
            $s.ProcessId, $s.ParentProcessId, $s.AgeSeconds, $s.CPU, $s.Handles, $s.Reason)
    }
    $pidSet = @($stuck | ForEach-Object { $_.ProcessId })
    $roots = @($stuck | Where-Object { $pidSet -notcontains $_.ParentProcessId })
    foreach ($r in $roots) { Kill-ProcessTree -rootPid $r.ProcessId }
}

# Returns the exit code. Starts the task at most ONCE.
function Invoke-LandingWatchdog {
    $info = Get-ScheduledTaskInfo -TaskName $MainTaskName
    $fire = $info.LastRunTime
    $firedToday = $fire -and ($fire.Date -eq (Get-Date).Date)
    if ($firedToday -and (Test-ReportWrittenSince $fire)) { return 0 }      # every healthy morning

    $procs = @(Find-LandingProcesses)
    $live = @($procs | Where-Object { $_.Reason -eq "running" })
    $stuck = @($procs | Where-Object { $_.Reason -eq "created suspended" })
    $resultHex = "0x{0:x}" -f $info.LastTaskResult
    Write-Log ("=== watchdog: no landing run has written its report since the last fire ({0}, result {1} ({2})) ===" -f `
        $fire, $info.LastTaskResult, $resultHex)

    if ($live.Count -gt 0) {
        foreach ($s in $live) {
            Write-Log ("  PID {0} (parent {1}): age {2}s, CPU {3}, handles {4} -- running, report not written" -f `
                $s.ProcessId, $s.ParentProcessId, $s.AgeSeconds, $s.CPU, $s.Handles)
        }
        Write-Log "a land_ils_analysis.py process is live: not killed, no retry beside it. Needs a human look."
        return 1
    }

    if ($stuck.Count -gt 0) {
        Write-Log ("found {0} suspended land_ils_analysis.py process(es):" -f $stuck.Count)
        Kill-StuckRoots $stuck
    } elseif (-not $firedToday) {
        Write-Log ("'{0}' has not fired today (last run {1}) and no process is stuck. Nothing to retry -- needs a human look." -f `
            $MainTaskName, $fire)
        return 1
    } elseif ((Get-ScheduledTask -TaskName $MainTaskName).State -eq "Running") {
        Write-Log "the task reads Running but no land_ils_analysis.py process exists. Needs a human look."
        return 1
    } else {
        Write-Log "today's fire ended without writing its report and left no process."
    }

    # IgnoreNew drops a start while the task still reads Running: let the kill land, then end the instance.
    $waited = 0
    while ((Get-ScheduledTask -TaskName $MainTaskName).State -eq "Running" -and $waited -lt $StateWaitSeconds) {
        Start-Sleep -Seconds 5
        $waited += 5
    }
    if ((Get-ScheduledTask -TaskName $MainTaskName).State -eq "Running") {
        Write-Log "  the task still reads Running: ending that instance"
        Stop-ScheduledTask -TaskName $MainTaskName
    }

    $retryAt = Get-Date
    Write-Log "retrying '$MainTaskName' now (the one retry)"
    Start-ScheduledTask -TaskName $MainTaskName
    Start-Sleep -Seconds $WaitAfterRetrySeconds

    if (Test-ReportWrittenSince $retryAt) {
        Write-Log "recovered -- the retry wrote its report"
        return 0
    }
    $again = @(Find-LandingProcesses | Where-Object { $_.Reason -eq "created suspended" })
    if ($again.Count -gt 0) {
        Write-Log ("the retry is suspended too ({0} process(es)):" -f $again.Count)
        Kill-StuckRoots $again
        Write-Log "gave up after the one retry. Needs a human look."
        return 1
    }
    Write-Log ("the retry has not written its report after {0} s and is not suspended: left to run. Check landing_latest.md." -f `
        $WaitAfterRetrySeconds)
    return 1
}

# ---------------------------------------------------------------- main
$DataRoot = Get-DataRoot
$Artifacts = Join-Path $DataRoot "Build Artifacts\ils_analysis"
if (-not (Test-Path (Join-Path $DataRoot "Build Artifacts"))) {
    Write-Host "the data root is not reachable ($DataRoot): off the VPN? Nothing checked."
    exit 2
}
if (-not (Test-Path $Artifacts)) { New-Item -ItemType Directory -Path $Artifacts -Force | Out-Null }
$ReportPath = Join-Path $Artifacts "landing_latest.md"
$WatchdogLog = Join-Path $Artifacts "landing_watchdog.log"
exit (Invoke-LandingWatchdog)
