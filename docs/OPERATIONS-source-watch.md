# Operations: the daily source watch

**Newer text at the end (2026-11-25).** The section below the rule is the one CLAUDE.md carried until 2026-11-25, moved here verbatim when CLAUDE.md was shortened. It is newer than the 2026-10-06 account that follows this note (the Drop Folder and the ILS analysis pulls came later); where the two differ, the section at the end is current.

The full account behind the **Daily source watch** section of CLAUDE.md: the incidents behind each rule, the registration history and the watchdog's record. CLAUDE.md carries the rules that matter when editing this code; this file keeps the history. Moved here verbatim on 2026-10-06 (prompt audit, finding 12); the heading below is the original one.

### Daily source watch

```
python scripts/watch_sources.py [--notify] [--dry-run] [--period 2026.09 ...]
python scripts/watch_sources.py --check-stale     # has the daily watch been running?
powershell -ExecutionPolicy Bypass -File scripts\register_watch_task.ps1 \
        [-Time 08:00] [-Repo <checkout>] [-RetryHours 0] [-Unregister]
```

`deck_status.py` answers "is it there now"; `watch_sources.py` answers "what
landed since I last looked" (Aaron, 2026-09-08). It scans this month's and last
month's folders on the CSI shares — ODD extracts in all five CSMs' folders on
`Velocity_company` (see the 2026-09-14 paragraph below), DCOs / ARS workbooks / MRPCPM
analyses on `Velocity_clientreports` — diffs the
inventory against the one it saved last run, and reports files that are new,
re-landed (same name, new bytes) or gone, roster clients first, each with whether
the copy the builders read is already current. Nothing is copied
automatically. It reuses `deck_status`'s share roots (and their `RPE_SRC_*`
overrides) and the `clients.md` roster.

State is bookkeeping, so it lives in `Build Artifacts/`:
`source_watch.json` (the last inventory), `source_watch.log` (appended per run),
`source_watch_latest.md` (the latest report), `source_watch_runs.json` (the run
record — see below). The first run is a baseline and reports counts, not news.
**The scan's report, log block and inventory are saved BEFORE the copy and the steps
after it (Aaron, 2026-09-21)** — `save_report` is called twice, and the report is
rewritten whole when the steps finish. A run killed part way (the 08:00 runs of
2026-09-18 through -20 were, on a slow share, under the old 30-minute execution
limit) leaves its scan rather than nothing at all, which is what the watchdog reads.
**The execution limit is 50 minutes** (`register_watch_task.ps1`, Aaron, 2026-09-21) —
this file said "2 hours" until 2026-10-05, and the script was right. The copy runs
after `record_finish`, **small files first: every DCO, workbook and analysis before any
ODD extract, and the extracts smallest first** (`watch_sources._copy_order`, Aaron,
2026-10-05). It went by kind until then — DCOs, ODD extracts, workbooks — and at what the
share gave that morning (~0.3 MB/s beside a launcher build; ~3 MB/s quiet) a month's
extracts (~2 GB) put the limit inside the third extract with the seven 1 MB workbooks
still to copy, and the next fire would have started the same list in the same order. An
extract a cut-short run does not reach is copied the next morning; a workbook no longer
waits behind it. **Off VPN it exits 2 and leaves the saved inventory alone** — saving an empty
one would make every file "new" the next morning.

**A run that never happened writes nothing, so the check for it lives OUTSIDE the
watch (2026-09-11).** On 09-09, -10 and -11 the 08:00 task was created by the
scheduler and left SUSPENDED — zero CPU, no modules loaded, the interpreter never
initialized — then killed at the execution limit. No log line, no report, no
toast, and nothing in the pipeline knew for three days. A heartbeat inside the
script could not have caught it; only something else asking could. So:

- `watch_sources.run_health()` reads `source_watch_runs.json` and answers
  `ok` / `stale` / `never`, measuring age from the last FINISH — a killed run
  leaves a start with no finish, a run that never starts leaves neither.
  **Outcome is ignored**: a run that found the shares down still RAN.
- **`refresh_performance_dashboard.py` prints it every morning at 08:30**, on a
  different scheduler, which is the point. The delivery dashboard banners it too.
- `--check-stale` asks from anywhere and **scans nothing**, so it answers off VPN.
- **The trigger fires ONCE, at 08:00, with `-WakeToRun` (Aaron, 2026-09-25).** It
  used to repeat hourly for four hours, with `--once-daily` making a repeat that
  followed a run which **reached the shares** exit at once. `-RetryHours 4` puts
  that window back. Know what one fire gives up: the watchdog still recovers a
  fire Windows created suspended, but a morning off the VPN now gets no copy at
  all — the run goes, reports the shares unreachable and finishes, so there is
  nothing stuck to recover and no later fire to go and look. Run it by hand once
  the VPN is up. `--once-daily` is still passed, so a hand-run after a successful
  one exits at once.

Do not "simplify" this by having the watch check its own health. That is the one
thing it cannot do.

`register_watch_task.ps1` schedules it as the Windows task **"RPE Source Watch"**,
daily at 08:00 as the logged-on user (the share needs those credentials and the
toast needs a desktop), catching up a missed run when the laptop wakes.
Registered on this machine 2026-09-08, re-registered 2026-09-11 with the retry
window, `-WakeToRun` and a 20-minute limit (short enough that a stuck fire is
cleared before the next is due, or `MultipleInstances IgnoreNew` drops it),
re-registered 2026-09-21 with the 50-minute limit, and re-registered 2026-09-25 with
**no retry window at all** — one fire a morning. **The file-get runs ONCE a day, at
08:00, and no more (Aaron, 2026-10-05: "if it's running more than that it's too
much").** Do not start a hand-run beside it: two copiers writing the same `Inputs/`
folder was how the 2026-10-05 duplicate came about. The one sanctioned second fire
is the watchdog's retry, and only on a morning the 08:00 fire never executed.
**`-Repo` points it at a checkout other than the one the script lives in** — a
worktree has no `.venv` and no `.env` and cannot host the task. The script omits
`--once-daily` when the target checkout does not know the flag, because it is
routinely newer than the code it registers and an unrecognised argument would
make every fire exit without checking anything. `--notify` raises a Windows toast only when
there is news or the shares were unreachable; a quiet day is silent.

**The daily run also files CSM Sheila's issue reports (Aaron, 2026-10-05).** With `--issues`,
which the scheduled task passes, `issue_reports.sync()` files every report queued on the share
and refreshes the issue list Sheila's **Feedback** tab reads. It runs with the MAIL step, after
the share results are saved, for the same reason: it reaches off the machine. gh lives on this
machine only — which is why the sync is here and not in Sheila, where a token would sit on the
share — and a morning with no gh or no internet leaves the reports queued for tomorrow.

**The daily run also reads the MAILBOX (Aaron, 2026-09-09).** Some inputs never land on a
share: **MRPC and CashPlease reports from Bradford Sanders**, **the per-client CashPlease
marketing emails from him** (`<id>_<Client>_Loan_Marketing_Emails.xlsx`, their own kind since
2026-09-21 — eight of them had been reported and left where they were, because a name with no
period reads as unclassifiable), and **ICS workbooks from Matt Milliman**. `--mail`, which the
scheduled task passes, takes them from Outlook via `scripts/mail_sources.py` and files them by
kind alongside everything else.

- **Outlook COM, not Graph** — the task already runs as the logged-on user, so the desktop
  profile is signed in and there is no app registration, secret or consent to own. An
  unreachable mailbox is REPORTED and skipped, never fatal — the share check runs every day
  regardless.
- **The mail step cannot hang the run (2026-09-10).** A COM call into an Outlook that is
  still starting up, syncing, or showing a dialog blocks with no timeout and no way to
  interrupt it from a thread: the 08:00 runs of 2026-09-09 and 2026-09-10 sat in it for the
  full 30 minutes, the scheduler killed them, and the share check — finished in under a
  minute — died unwritten with them. So: the share results (log, report, inventory) are
  written BEFORE the mail step; the mail step runs as its own process
  (`watch_sources.mail_step`, `MAIL_TIMEOUT` = 10 min) with its output in FILES, not
  pipes, and a timeout kills the whole process tree under it (`_kill_tree`; 2026-10-07,
  after the relaunch left under the child held the pipe and the run hung for hours) and
  is reported as "TIMED OUT", not fatal; and `mail_sources._outlook()` attaches to the running Outlook
  with `GetActiveObject` first — which fails at once while Outlook is starting, instead of
  blocking — and only launches a windowless instance with `Dispatch` when none is running
  (it exits with the process). Outlook does NOT have to be open for the task; it merely
  goes faster when it is.
- **Read-only.** Nothing is marked read, moved, deleted or replied to.
- **Senders are matched on the resolved SMTP address**, never the display name, and each
  sender may only supply their own kinds — an ICS workbook from the MRPC sender is reported
  and skipped. An Exchange sender's `SenderEmailAddress` is an X500 path, so the address is
  resolved through the Exchange user first.
- **Inbox AND Archive**, plus subfolders. A rule files both senders straight into Archive:
  an Inbox-only scan read 35 messages and 123 attachments and found neither of them.
- **Only the newest of each thing**, the same rule the share copier uses. A mailbox holds
  every weekly ever sent — a 120-day scan turned up twenty, of which the pipeline reads one
  — and it holds ICS workbooks four months older than the ones already in `Inputs/`.
- An attachment whose filename does not match `<id>-<period>-<kind>` is **parked in the
  legacy folder and reported**, never guessed at.

**The daily run also keeps the ICS referrals query current (Aaron, 2026-09-17).** With
`--ics-referrals`, which the scheduled task passes, `scripts/ics_referrals_pull.py` merges any
result of the all-clients ICS referrals query saved in `Inputs/ICS Referrals/` into
`ics_referrals.csv` and rewrites the query there to pull only referrals issued since the newest
one merged. The start is that referral's DAY, so the window overlaps the last pull on purpose;
the merge replaces a referral's rows (client + account + issue date) with the newer pull's, so
nothing counts twice. A morning nobody ran the query leaves the start where it was — a skipped
day widens the next window, never leaves a gap. Older referrals keep the account, spend and
balance columns of the pull that brought them in; a full pull (`@since = null`) refreshes them.
With `--branch-names` (also in the task) it then adds any new branch name from the Charts
workbooks and that pull to `Inputs/Branch Names/branch_names.csv`; a Charts file whose name does
not identify one client is listed in the report for a row in `charts_files.csv`.

**The daily run also copies (Aaron, 2026-09-08).** With `--copy`, which the scheduled
task passes, every file on the shares for **every client except a stopped one** (see the
2026-09-14 paragraph below) that `Inputs/`
lacks, or holds a different landing of, is copied into `Inputs/` — DCOs, ARS
workbooks, MRPCPM analyses and ICS workbooks each to their own folder, the ODD extract
to `ODDD/<id>_ODDD.zip`.

**The same `--copy` sweeps the Drop Folder (Aaron, 2026-11-16).** Aaron made
`<root>/Drop Folder` on 2026-11-10 for input files dropped by hand ("You can move, sort,
and rename them"). For a week it was swept by hand: the first two files were Bradford's
11/08 weeklies, already in `Inputs/` byte for byte (deleted on his yes), and on 11/16 the
11/15 MRPC weekly sat there until a session filed it. Asked "Drop folder during a file
get", the sweep became part of the 08:00 run. It runs after the share copy and before the
prune, so a weekly filed from the folder is weighed against the ones already there, and it
needs no new task argument. `watch_sources.classify_drop` reads each name with the rules
the share copy and the mail step already use (no classifier of its own); `drop_plan` says
what happens to each file and `apply_drop` does it:

| The dropped file | What the sweep does |
| --- | --- |
| A recognised input not in `Inputs/` | copies it to that kind's folder through a `.part`, checks the size and that the dropped file did not change during the copy, then removes the dropped copy |
| The same bytes are already in `Inputs/` (any kind folder or the legacy flat one) | removes the dropped copy |
| `Inputs/` holds a different ODD extract, and the dropped one's pull stamp is newer | replaces it; the held extract moves to `Inputs/ODDD/_Archive/<id>_ODDD pulled <stamp>.zip`, never deleted (Aaron, 2026-11-22). The new file carries today's write time, so the share's older extract cannot undo it the next morning. A failed replacement puts the held extract back |
| `Inputs/` holds a different file of that name (any other kind, or an ODD extract whose dropped pull is not newer or has no readable stamp) | leaves both and reports it, naming both pull stamps for an ODD extract. The copy in `Inputs/` may have been saved in Excel on purpose, and a dropped extract may be last month's |
| A name no reader knows, or a subfolder | leaves it and reports it |

A refused delete (some mounts allow writes but not deletes) is reported and the run goes on.
A Drop Folder that is not there is one line in the report. Office lock files and `.part`
files are skipped. `--dry-run` lists what it would do and touches nothing.

**ODD extracts come from ALL FIVE CSMs' folders (Aaron, 2026-09-14).** The data team
lands each CSM's extracts in that CSM's own folder, so `deck_status.SRC_ODDD` lists all
five as `CSM=path` entries (override with `RPE_SRC_ODDD`, same format; a bare path still
works): Aaron `Velocity_company\Aburgard\ODDD`, Daniel Wood `Dan Wood\OD Data Dumps`,
Gregg Miller `GMiller\OD Data Dumps`, James Gilmore `JamesG\OD Data Dumps`, Jordan
Berkowitz `JBerkowitz\OD Data Dumps`. **Each CSM names month folders differently** —
`2026.09 Sep` (Aaron), `2026.09` (James), `September, 2026` (Jordan, Gregg), `090126`
(Dan, the first of the month) — and `deck_status.odd_folder_period` is the one place
that reads them; a folder it cannot read (`Archive`, `2025`) is not a month and is
skipped. **Every client's files are copied — ODD extracts, DCOs and workbooks alike, for
all five CSMs' books, not only roster clients** — except the clients `clients.md` marks
as stopped (`read_roster`'s skipped rows: 1437, 1174, 1658
Client 1658), whose files the data team keeps landing. `clients.md` still decides what gets
BUILT; the copy only decides what is on hand. If `clients.md` cannot be read the copy
falls back to roster clients only, which copies nothing rather than everything. If two
CSM folders hold the same client and month (a handover), the more recent write is
taken. **One unreachable CSM folder counts as off VPN**: the run exits 2 and saves
nothing, because otherwise every extract in that folder would read as gone. Copy-only: nothing in `Inputs/` is ever deleted by a copy (some mounts
refuse deletes anyway); a `.part` file is written and renamed over the target so a
copy that dies half way never leaves a truncated extract under the real name, and the
size is verified after. **The ODD extract is only ever copied from the newest month on
the share for that client.** The watch scans two months and the local copy carries no
period in its name, so once this month's extract is in `Inputs/` last month's at source
"differs" from it forever — copying it back would be the stale-ODD failure in its
purest form. `copy_plan` is where that rule lives, and `tests/test_watch_sources.py`
pins it. A client `clients.md` marks as stopped (1437, ended) gets nothing
copied at all — no extract, DCO or workbook — even though the data team keeps landing its
files.

**The share refuses some zipped extracts, silently (2026-10-13, 1815).** The log
read `1815_ODDD.zip FAILED: size mismatch after copy (13838993 vs 13410387)` on 10-07, 10-08
and 10-13 while `Inputs/ODDD/1815_ODDD.zip` stayed September's (13.8 MB; October's is 13.4 MB).
Probed by hand: a `.part` file, a plain zip and both raw CSVs written to `Inputs/ODDD` survive;
a zip holding the ODD CSV alone survives; the full extract — the ODD CSV plus the data team's
`…_monthlytrans.csv` — vanishes the instant it is written, under any name, and `shutil.copy2`
returns without an error. So `os.replace` of the vanished `.part` failed, the fallback write
left the old file in place, and the size check reported the old file's size. 1147's extract,
packed with a different kind of transaction file, is held, so the refusal is by content — the
same agent that refuses four `Inputs/Txn Files` zips. `apply_copies` now falls back to
`_land_odd_member_only`: the ODD member(s) written into a new zip with their original entries
(the pull stamp `deck_status.odd_stamp_period` reads is unchanged), `reduced` on the record,
and the report line names what was left out. The reduced copy's write time is newer than the
source, so the next morning's "differs" is left alone by the changed-on-purpose guard. October's
1815 extract was landed this way by hand at 15:05 (2.5 MB, stamp 2026.10).

**A "differs" file is overwritten only when the SOURCE is the newer write.** A local
copy modified after the landing is a deliberate change, not a re-landing — a workbook
opened and saved in Excel so its formulas carry values, which is what the extractors
read. The first copy run clobbered 1539's recalculated 2026.08 workbook with the
share's never-evaluated original and every ARS figure for client 1539 read 0
(2026-09-08; recovered by recalculating in Excel). **A landed workbook can arrive with
its formulas unevaluated**: openpyxl then reads the template defaults (1 month, 0
mailings, $0). `build/ars_pipeline/base_guard.py` is the one definition of that
check: both ARS extractors and the ARS builder exit with `UNEVALUATED WORKBOOK: ...`
on such a base, and the dashboard refresh reports the row as "carries no calculated
values" rather than rendering zeros. The fix is to open the workbook in Excel, save,
and rebuild. `tests/test_base_guard.py` pins that every ARS entry point uses it.

Because the copy happens before the 08:30 dashboard refresh, a new month's
workbooks reaching `Inputs/` roll the performance artifact forward the same morning.

**...and prunes what a newer version supersedes (Aaron, 2026-09-08).** With
`--prune`, also passed by the task, a workbook-ish file in `Inputs/` is deleted
when a NEWER version of the same thing is there: same client id and kind (DCO, ARS
workbook, MRPCPM analysis, ICS workbook) with a later period, or the same weekly family
(MRPCEnrollmentSummary, CashPleaseSummary) with a later stamp. The newest of each group
is always kept; a file that is the only one of its kind for a client is never touched
however old (1174's lone 2026.07 DCO, 1537's 2026.06 ICS workbook); two files with the
same version key (a weekly and its "- Copy") are ambiguous and both stay; the ICS Charts
workbooks, the ODD extracts and anything unpatterned have no "newer version" this code
can identify and are left alone. The newer file must exist and be non-empty at the
moment of deletion. `prune_plan` holds the rule; the tests pin it. Consequence: the
delivery dashboard's input columns for a PAST period read "not copied" once that
period's inputs are pruned — the deck is built and that is the column that matters.

**The watchdog — the unattended 08:00 fire has to be watched from OUTSIDE (Aaron,
2026-09-11).** Three mornings running (2026-09-09, -10, -11) the daily task fired at
08:00 and produced nothing: no log entry, no report, killed by Task Scheduler at its
30-minute limit. The process was not hung in our code — it was created SUSPENDED and
never executed a single instruction (0 handles, 0 CPU, one thread parked in
Wait/Suspended; a real block in SMB or Outlook COM has loaded modules and live CPU).
Every run started by hand, on an awake machine, finished normally in 1-3 minutes,
including immediately after diagnosing this — so a code-level timeout cannot be the
fix: the process never gets far enough into our code to run one. The one plausible
culprit (never positively confirmed) is Symantec Endpoint Protection, installed on
this machine, intercepting process creation and relaunching under its own supervision
— a manual retry showed every python launch in this pipeline appearing twice in the
process list, the second a direct child of the first with an identical command line
and creation timestamp, consistent with exactly that kind of hook.

```
powershell -ExecutionPolicy Bypass -File scripts\register_watchdog_task.ps1 [-Time 08:15] [-Unregister]
```

`scripts/watch_task_watchdog.ps1` runs as its own scheduled task, **"RPE Source Watch
Watchdog"**, from 08:20 and **every 30 minutes for four hours** (Aaron, 2026-09-21; **one fire a
day at 08:10 since 2026-10-15** — "the source watchdog is running too often. I want this running
only at 8am or manually": on 2026-10-15 the 08:00 run came off the VPN with exit 2 and the
watchdog logged "needs a human look" every half hour until 13:38; a later check is now a hand run,
and `register_watchdog_task.ps1 -RepeatHours 4` restores the window), so a
fire created suspended at 09:00 or 10:00 is cleared while the morning still matters. It asks
`watch_sources.py --check-today` — has a run REACHED THE SHARES today, from the run record —
rather than reading the report's age: on 2026-09-21 the 08:00 report was 52 minutes old and
fresh while the 09:01 fire sat suspended and that morning's copy was never going to happen.
(An older checkout without the flag falls back to the report's age.) Not a background thread of the main task — if whatever suspends
the main process can suspend it, a thread living inside that same process is exactly
as stuck; a second, independently-triggered task is the only vantage point actually
outside the failure. Each firing: if `source_watch_latest.md` is already fresh
(within 3 hours), it exits silently — the common case, every healthy morning. Otherwise
it looks for a `watch_sources.py` process matching the suspended signature (near-zero
CPU, near-zero handles, old enough — 4+ minutes — that a healthy run would have
finished), kills the whole process tree, and retries the main task; up to two
kill-and-retry cycles before giving up and logging for a human. Every attempt is
appended to `Build Artifacts/source_watch_watchdog.log`. Registered on this machine
2026-09-11, verified end-to-end via `Start-ScheduledTask`. **The kill-and-retry path
has now run for real (2026-10-05).** At 11:31 it found the 08:00 fires of 2026-10-01
and 2026-10-03 still present and suspended — ages 4.1 and 1.7 days, CPU 0, handles 0 —
killed both, retried the task, and the retry reached the shares three minutes later and
started on the 65 files that had landed since the last real fetch. Without it that day
would have had no fetch at all, which is why it stays (Aaron, 2026-10-05: "keep the
watchdog"). Three things that day and the next showed; two are now explained and fixed:

- **The scheduler's execution limit does not clear a suspended fire.** Task Scheduler
  reported the 2026-10-01 fire terminated (`0x41306`) at 08:50, and the process was
  still there four days later. Only the watchdog's kill removed it. Still open.
- **The detection missed a lone process.** On 2026-10-01 the watchdog fired nine times
  and reported "no suspended process found" about the same process it found and killed
  on 10-05. Explained 2026-10-07: `Find-StuckWatchProcesses` returned its list bare, and
  Windows PowerShell 5.1 unrolls one result to a scalar with no `.Count`, so a single
  stuck process was never counted — every "found" line in the log was a pair. Fixed
  (`, $stuck` and `@()` at the call site; `tests/test_watchdog_single_process.py`).
  **That fix over-corrected** (2026-10-08 and 2026-10-12): `,$stuck` met the `@()` at the
  call site and the result was wrapped twice, so NO process came back as one element, an
  empty array. Attempts 2 and 3 of each of those mornings logged "found 1 stuck
  process(es)", then `PID  (parent ): age s, CPU , handles  --` with every field blank,
  killed nothing and fired the task again while the retry they had just started was
  running. Fixed 2026-10-13 ("fix the watchdog log bug too"): the function writes each
  stuck process to the pipeline as its own object and the callers keep their `@()`, the
  one shape that counts right for none, one and several. The tests now call it the way the
  script does and pin the empty case, the per-process fields and the logged line.
- **The run that reached the shares then hung in its mail step** (13:49 on 10-05, until
  killed by hand that evening; again from 08:16 on 10-06). The endpoint agent relaunches
  every python start as a child with the same command line; a relaunch it leaves suspended
  inherits the mail child's output pipe; `subprocess.run(timeout=)` killed only the child
  and then read the pipe to an end that never came. Two consequences: the hung run looked
  healthy to the watchdog (73 s of CPU, 161 handles) and, the task being `MultipleInstances
  IgnoreNew`, the next 08:00 fire was dropped. Fixed 2026-10-07 (Aaron: "do both"):
  `mail_step` hands the child FILES, not pipes, and on a timeout kills the whole tree
  (`_kill_tree`, `taskkill /T`); the watchdog treats any `watch_sources.py` process older
  than `MaxAgeSecondsAlive` (3 h) as stuck whatever its counters, and clears one even on a
  morning whose run reached the shares, so it cannot block the next fire.

A morning that logs "needs a human look" IS the human look: check for a `pythonw.exe`
with 0 CPU and 0 handles, or one from yesterday, by hand.

`register_watch_task.ps1` had drifted from the live task it describes — the
registered task already carried `--mail` (added when the mailbox step landed,
2026-09-09) but the checked-in script's `Argument` string did not, so re-running it
would have silently dropped mail reading. Fixed 2026-09-11; both now agree.

---

## The Daily source watch section as it stood in CLAUDE.md on 2026-11-25

### Daily source watch

```
python scripts/watch_sources.py [--notify] [--dry-run] [--period 2026.09 ...]
python scripts/watch_sources.py --check-stale     # has the daily watch been running?
powershell -ExecutionPolicy Bypass -File scripts\register_watch_task.ps1 \
        [-Time 08:00] [-Repo <checkout>] [-RetryHours 0] [-Unregister]
```

`deck_status.py` answers "is it there now"; `watch_sources.py` answers "what landed since I last
looked" (Aaron, 2026-09-08). It scans this month's and last month's folders on the CSI shares — ODD
extracts in all five CSMs' folders on `Velocity_company`, DCOs / ARS workbooks / MRPCPM analyses on
`Velocity_clientreports` — diffs the inventory against the last one, and reports files that are new,
re-landed (same name, new bytes) or gone, roster clients first. State lives in `Build Artifacts/`
(`source_watch.json`, `.log`, `_latest.md`, `source_watch_runs.json`). Share roots and their
`RPE_SRC_*` overrides come from `deck_status`. The full account — the incidents behind each rule,
the registration history and the watchdog's record — is in
[`docs/OPERATIONS-source-watch.md`](docs/OPERATIONS-source-watch.md); the rules that matter when
touching this code are here.

**Scheduling**
- **The file-get runs ONCE a day, at 08:00, and no more (Aaron, 2026-10-05).** Do not start a
  hand-run beside it: two copiers writing the same `Inputs/` folder produced a duplicate. The one
  sanctioned second fire is the watchdog's retry, on a morning the 08:00 fire never executed.
- The task is **"RPE Source Watch"**, run as the logged-on user (the share needs those credentials,
  the toast needs a desktop), with a 50-minute execution limit. `-Repo` targets a checkout other
  than the script's own — a worktree has no `.venv` or `.env` and cannot host the task.
- **Off VPN it exits 2 and leaves the saved inventory alone**; saving an empty one would make every
  file "new" the next morning. The scan's report, log block and inventory are saved BEFORE the copy
  and the steps after it, so a run killed part way still leaves its scan.

**Health is checked from OUTSIDE the watch.** A run that never executed writes nothing, so the
watch cannot report on itself — do not "simplify" this by having it check its own health.
`watch_sources.run_health()` reads the run record (`ok` / `stale` / `never`, by last FINISH,
outcome ignored); `refresh_performance_dashboard.py` prints it at 08:30 and the delivery dashboard
banners it; `--check-stale` scans nothing and answers off VPN. The **"RPE Source Watch Watchdog"**
task (`scripts/watch_task_watchdog.ps1`, **one fire a day at 08:10**, Aaron 2026-10-15: "I want this
running only at 8am or manually"; it was 08:20 and every 30 minutes for four hours from 2026-09-21,
which on a morning off the VPN logged "needs a human look" every half hour into the afternoon) asks
`--check-today`, and if no run has reached the shares it kills a fire Windows created suspended
and retries the main task, appending to `Build Artifacts/source_watch_watchdog.log`. It stays
(Aaron, 2026-10-05). A later check is a hand run: `Start-ScheduledTask -TaskName "RPE Source Watch
Watchdog"`, or the script itself; `register_watchdog_task.ps1 -RepeatHours 4` restores the old window. **A `watch_sources.py` process older than `MaxAgeSecondsAlive` (3 h) is
stuck whatever its counters say** (Aaron, 2026-10-07): a run that reached the shares and then
hung looks healthy, and the task is `MultipleInstances IgnoreNew`, so the next 08:00 fire is
dropped while it lives — the watchdog clears one even on a morning whose run did reach the
shares. A morning that logs "needs a human look" is the human look: check for a `pythonw.exe`
with 0 CPU and 0 handles, or one from yesterday, by hand.

**A retry has to be able to start (2026-12-10).** That morning the 08:00 fire (PID 78632) was
created suspended; the watchdog logged "killed PID 78632" at 08:10, 08:13 and 08:16, and each time
the same PID was there three minutes later. The kill had not taken, the task still read Running,
and with `MultipleInstances IgnoreNew` every `Start-ScheduledTask` was dropped: it gave up at 08:20
and a hand start at 11:36 did the copy. Before each retry the watchdog now runs
`Clear-TaskInstance`: it waits up to `StateWaitSeconds` (60) for the killed processes to go and
the task to leave Running, logs any PID still present ("still present 60 s after the kill"), and
ends a task instance still Running with `Stop-ScheduledTask`. The ILS analysis landing's watchdog
does the same before its one start. `tests/test_watchdog_single_process.py`.

**Copy (`--copy`)**
- Every file for **every client except a stopped one** (`clients.md` skipped rows) that `Inputs/`
  lacks or holds a different landing of is copied — all five CSMs' ODD folders, which each name
  month folders differently (`deck_status.odd_folder_period` is the one reader). `clients.md`
  decides what gets BUILT; the copy only decides what is on hand.
- **The ODD extract is copied only from the newest month on the share** for that client
  (`copy_plan`; `tests/test_watch_sources.py` pins it) — the local copy carries no period in its
  name, so copying last month's back would be the stale-ODD failure.
- **A "differs" file is overwritten only when the SOURCE is the newer write.** A workbook opened and
  saved in Excel so its formulas carry values is a deliberate change. A workbook that lands with
  unevaluated formulas reads as 1 month, 0 mailings, $0; `build/ars_pipeline/base_guard.py` stops
  every ARS entry point with `UNEVALUATED WORKBOOK` (open it in Excel, save, rebuild).
- Copy-only — a copy never deletes. A `.part` file is renamed over the target and the size verified.
  Small files first (`_copy_order`): every DCO, workbook and analysis before any extract, extracts
  smallest first, so a cut-short run never leaves a workbook waiting behind an extract.
- **An extract the share refuses as a zip is re-landed as its ODD member alone** (2026-10-13, 1815
  Client 1815): a security agent on the share deletes a zipped extract that carries the data team's
  monthly transaction file the instant it is written, under any name, with no error — the copy
  "succeeded", the `.part` was gone, and three mornings logged "size mismatch after copy" while
  Inputs kept September's extract. The raw CSVs and a zip of the ODD member alone are held.
  `_land_odd_member_only` writes the ODD member(s) into a new zip with their original entries (the
  pull stamp is unchanged), the record carries `reduced`, and the report says what was left out.
  Every deck reads only the ODD member; the transaction member feeds one opt-in James view. A
  workbook mismatch is never reduced.
- One unreachable CSM folder counts as off VPN.

**Drop Folder (`--copy`, Aaron, 2026-11-16: "Drop folder during a file get").** `<root>/Drop Folder`
(`rpe_env.drop_folder()`) is where a person drops input files by hand; Aaron allows moving, sorting and
renaming them. The same `--copy` that the 08:00 task passes sweeps it, after the share copy and before
the prune, so the task needed no new argument. Each file is read by the naming the share copy and the
mail step already use (`classify`, `mail_sources.classify_attachment`, the DDA count's saved name;
`watch_sources.classify_drop`) and filed into that kind's `Inputs/` folder.
- Not in `Inputs/`: copied through a `.part`, size checked, and the dropped file must not have changed
  while it was copied; then the dropped copy is removed.
- Byte-identical copy already in `Inputs/` (any kind folder or the legacy flat one): the dropped copy is
  removed ("Yes, delete the duplicates", 2026-11-10).
- **A different file of the same name in `Inputs/` is never overwritten**: both stay and the report says
  so. **The one exception is an ODD extract whose own pull stamp (`(MMDDYY_HHMMSS)`) is newer than the held
  one's** (Aaron, 2026-11-22: "yes, newer stamp should replace it automatically"): it replaces the held
  extract, which moves to `Inputs/ODDD/_Archive/<id>_ODDD pulled <stamp>.zip`, never deleted. The new file
  carries today's write time, so the share's older extract (an older write) cannot undo it the next morning.
  An older, equal or unreadable stamp is left with both stamps in the report. A file no reader knows, and
  any subfolder, are left.
- A refused delete is reported, never fatal. A folder that is not there is one line in the report.
  `--dry-run` lists what it would do. The report gets a `## Drop Folder` section; an empty folder adds nothing.

**Prune (`--prune`).** A workbook-ish file in `Inputs/` is deleted only when a NEWER version of the
same client id and kind (or the same weekly family, later stamp) is present and non-empty. The
newest of each group is always kept, a lone file is never touched however old, files with the same
version key are ambiguous and both stay, and ODD extracts and ICS Charts workbooks are left alone
(`prune_plan`; tests pin it). The delivery dashboard's input columns for a PAST period therefore
read "not copied" once its inputs are pruned.

**Mail (`--mail`, `scripts/mail_sources.py`).** Bradford Sanders' MRPC and CashPlease reports and
CashPlease marketing emails, and Matt Milliman's ICS workbooks, come from Outlook and are filed by
kind with everything else.
- Outlook COM as the logged-on user, **read-only** (nothing marked read, moved, deleted or replied
  to). An unreachable mailbox is reported and skipped, never fatal.
- **The mail step cannot hang the run**: share results are saved BEFORE it, it runs as its own
  process (`watch_sources.mail_step`, `MAIL_TIMEOUT` = 10 min) and a timeout is reported;
  `mail_sources._outlook()` tries `GetActiveObject` before `Dispatch` because the latter can block.
  **The child writes to FILES, never pipes, and a timeout kills its whole process tree**
  (`_kill_tree`, `taskkill /T`; 2026-10-07): the endpoint agent relaunches each python start
  under the first, a relaunch left suspended inherits the pipe, and `subprocess.run(timeout=)`
  killed only the child and then read that pipe to an end that never came — the run hung for
  hours on 2026-10-05 and -06. Do not hand a child `subprocess.PIPE` with a timeout anywhere here.
- Senders are matched on the resolved SMTP address, and each sender may supply only their own
  kinds. Scan Inbox AND Archive plus subfolders; keep only the newest of each thing; an attachment
  whose name does not match `<id>-<period>-<kind>` is parked in the legacy folder and reported,
  never guessed at.

**ICS referrals (`--ics-referrals`, `--branch-names`).** `scripts/ics_referrals_pull.py` merges
each saved all-clients referrals query result into `ics_referrals.csv` (a referral = client,
account, issue date; a newer pull replaces the older rows) and rewrites the query's `@since` to the
day of the newest referral merged, so windows overlap on purpose and a skipped day widens the next
one rather than leaving a gap. `--branch-names` then adds new branch names from the Charts
workbooks and that pull to `Inputs/Branch Names/branch_names.csv`.

**Issue reports (`--issues`, Aaron, 2026-10-05).** `issue_reports.sync()` files every report queued
from CSM Sheila and refreshes the issue list its **Feedback** tab reads. It runs here because `gh`
is authenticated on this machine only; a morning with no `gh` or internet leaves reports queued.

**ILS analysis pulls (`--ils-analysis`, Aaron, 2026-11-24).** After the report is saved, lists each
client on the ILS analysts' review schedule (review in the next 60 days, or OVERDUE) with its newest
pull on the analysis share, by folder and zip NAME, and reports the pulls new since its last listing
(`Build Artifacts/ils_analysis/watch_state.json`) and the clients still waiting for a current pull.
It copies nothing: `scripts/land_ils_analysis.py --apply` does, as its own task ("RPE ILS Analysis
Landing", 08:20, `register_ils_landing_task.ps1`). The analysis server is not in `reachable()`; it
being down is reported and the last listing kept, never a failed watch.

**The ILS analysis landing's watchdog (2026-12-10).** Every 08:20 fire of "RPE ILS Analysis Landing"
from 2026-12-05 to 12-09 ended with result 267014 (0x41306, ended at the 50-minute limit) and never
reached `main()`: `Build Artifacts/ils_analysis/landing_latest.md`, which `--apply` truncates first
thing, and `Inputs/ILS Analysis/_schedule/pulls.json` stayed dated 2026-12-04, while the same script by
hand did a full dry run in 30 s and a one-client `--apply` in under two minutes. CSM Sheila read the
stale `pulls.json` and showed client 1607's ILS Review card as waiting for ILS data with the analysts'
2026-12-02 pull on their share (1191, 1587 and 1832 also had current pulls unlanded); nothing noticed
for five days. The same class as the 08:00 watch's suspended fires, so the same answer: health checked
from OUTSIDE, by a second task. (The 2026-12-10 fire ran normally, result 0, report written 08:20-08:32.)

```
powershell -ExecutionPolicy Bypass -File C:\Projects\RPE-Tasks\scripts\register_ils_landing_watchdog_task.ps1 -Repo C:\Projects\RPE-Tasks [-Time 08:35] [-Unregister]
```

`scripts/ils_landing_watchdog.ps1` runs as **"RPE ILS Analysis Landing Watchdog"**, one fire a day at
**08:35**. A sibling of `watch_task_watchdog.ps1`, not an extension of it: that one fires at 08:10,
before the landing has fired. Each fire:
- **Healthy is "the report was written since the task's own LastRunTime"**, with two minutes' slack
  for the share's clock, not "the report is dated today": a hand `--apply` earlier in the day (1607's,
  2026-12-09) would otherwise hide a fire that never ran. A healthy morning exits 0 and logs nothing.
- **A live `land_ils_analysis.py` process** (CPU or handles) with the report not moved is logged for a
  human look and left alone: a second copier is never started beside one.
- **A suspended one** (under 0.05 s of CPU and 10 handles, at least four minutes old, any age above
  that) is killed from its roots, and the task is started **once**. The same one retry is made when
  today's fire has already ended without writing its report and left no process. The task is
  `MultipleInstances IgnoreNew`, so the watchdog waits up to a minute for it to leave Running and
  otherwise ends that instance with `Stop-ScheduledTask` before the start.
- **The retry is checked once**, 200 s later: report written is "recovered"; a suspended retry is
  killed and the watchdog gives up for a human. There is never a second start (the file-get rule: one
  sanctioned retry). A live retry that has not written yet is left to run.
- **The task has not fired today** and nothing is stuck: logged, needs a human look, no start.
- **The data root unreachable** (off the VPN): exit 2, nothing touched, nothing logged on the share.
Every line goes to `Build Artifacts/ils_analysis/landing_watchdog.log`. A hand run of the watchdog on a
stale morning IS a landing run: not beside one already going. `tests/test_ils_landing_watchdog.py`
runs the real functions with the scheduler stubbed. Registering it is Aaron's decision.

Because the copy happens before the 08:30 dashboard refresh, a new month's workbooks reaching
`Inputs/` roll the performance artifact forward the same morning. `--notify` raises a toast only
when there is news or the shares were unreachable.
