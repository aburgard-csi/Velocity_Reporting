<#
.SYNOPSIS
    Register (or remove) the "RPE ILS Analysis Landing Watchdog" task: outside detection and one retry
    for the 08:20 ILS analysis landing.

.DESCRIPTION
    Creates the task "RPE ILS Analysis Landing Watchdog", which runs

        powershell.exe -NoProfile -ExecutionPolicy Bypass -File <repo>\scripts\ils_landing_watchdog.ps1

    once a day (default 08:35, fifteen minutes after the landing's 08:20, so a healthy run has long
    written its report and a suspended one is old enough to judge). See ils_landing_watchdog.ps1 for
    what one fire does; in short: silent when today's fire wrote landing_latest.md, otherwise it kills a
    land_ils_analysis.py process Windows created suspended and starts the landing ONCE. Log:
    RPE_DATA_ROOT\Build Artifacts\ils_analysis\landing_watchdog.log.

    Why (2026-12-09): every 08:20 fire from 2026-12-05 to 12-09 was ended at the 50-minute limit having
    never reached main(), and nothing noticed for five days.

    Registering the task is Aaron's decision; nothing runs this script for him.

.PARAMETER Time
    Daily start time, HH:mm (24h). Default 08:35. One fire a day; a later check is a hand run.

.PARAMETER Repo
    Which checkout the task should run (C:\Projects\RPE-Tasks). Defaults to the one this script lives in,
    which is wrong in a worktree: the watchdog reads RPE_DATA_ROOT from that checkout's .env.

.PARAMETER Unregister
    Remove the task instead of creating it.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File C:\Projects\RPE-Tasks\scripts\register_ils_landing_watchdog_task.ps1 -Repo C:\Projects\RPE-Tasks
    powershell -ExecutionPolicy Bypass -File scripts\register_ils_landing_watchdog_task.ps1 -Unregister
#>
[CmdletBinding()]
param(
    [string]$Time = "08:35",
    [string]$Repo = "",
    [switch]$Unregister
)

$ErrorActionPreference = "Stop"
$TaskName = "RPE ILS Analysis Landing Watchdog"
if (-not $Repo) { $Repo = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path) }
if (-not (Test-Path $Repo)) { throw "No such checkout: $Repo" }

if ($Unregister) {
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
        Write-Host "Removed scheduled task '$TaskName'."
    } else {
        Write-Host "No scheduled task named '$TaskName'."
    }
    exit 0
}

$Script = Join-Path $Repo "scripts\ils_landing_watchdog.ps1"
if (-not (Test-Path $Script)) { throw "Missing $Script (is this checkout up to date?)" }
if (-not $env:RPE_DATA_ROOT -and -not (Test-Path (Join-Path $Repo ".env"))) {
    throw "No .env under ${Repo}: the watchdog could not find RPE_DATA_ROOT. Pass -Repo C:\Projects\RPE-Tasks."
}

# Windows PowerShell, not the venv's Python: this task's job is to notice a Python process that never ran.
$PowerShellExe = Join-Path $env:WINDIR "System32\WindowsPowerShell\v1.0\powershell.exe"
if (-not (Test-Path $PowerShellExe)) { throw "Windows PowerShell not found at $PowerShellExe" }

$parsed = [datetime]::ParseExact($Time, "HH:mm", $null)
$action = New-ScheduledTaskAction -Execute $PowerShellExe `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$Script`"" -WorkingDirectory $Repo
$trigger = New-ScheduledTaskTrigger -Daily -At $parsed
# The watchdog waits about four minutes after its one retry; 15 minutes is only a backstop.
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 15) -MultipleInstances IgnoreNew `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$user = "$env:USERDOMAIN\$env:USERNAME"
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger `
    -Settings $settings -Principal $principal -Force `
    -Description ("Detects an 'RPE ILS Analysis Landing' fire that never wrote its report, kills a suspended " +
                  "land_ils_analysis.py, and retries once. Log: RPE_DATA_ROOT\Build Artifacts\ils_analysis\landing_watchdog.log") | Out-Null

$t = Get-ScheduledTask -TaskName $TaskName
Write-Host ("Registered '{0}': daily at {1}, as {2}, state {3}" -f $TaskName, $Time, $user, $t.State)
Write-Host "  runs: $PowerShellExe -NoProfile -ExecutionPolicy Bypass -File `"$Script`""
Write-Host "  run now:  Start-ScheduledTask -TaskName '$TaskName'"
Write-Host "  remove:   powershell -ExecutionPolicy Bypass -File scripts\register_ils_landing_watchdog_task.ps1 -Unregister"
