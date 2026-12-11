# Changelog

Behavior changes to the deck pipelines. The point of this file is that a
reversal like the 2026-08-20 one below should be findable without reading an
80KB source file.

Record corrections and changes (Aaron, 2026-09-01): anything that changes a
number on a client-facing slide, changes where a number is sourced from, changes
what a slide claims, or changes what a slide RENDERS. A fix that moves no figure
still belongs here — the MRPC retention line below moved no figure and could not
be seen on any deck that carried it. Judging an entry by whether a number moved
is how a correction goes unrecorded.

Format: newest first, dated, with the reason — not just the change.

---

## 2026-12-11 — CashPlease Charge-Offs by Month Made: a stray open loan in an old month no longer ends the chart (`build/cashplease_pipeline/build_cp_gen.py`)

Summary: The charge-off slide stopped at the first month with any loan still open, so one old overdue loan cut a client's chart off years ago (one ended in 2018) or removed the slide. A month at least a year old now counts as settled when no more than 2% of its loans are still open, and the slide says how many open loans the months shown carry.

- **The defect.** The slide released earlier today showed only months in which EVERY loan was completed, and ended the series at the first month that was not. A single loan left overdue, funded or pending from years back ended it there. In the 2026.12 decks: client 1131 charted July and August 2018 only, 1564 stopped at December 2021, 1734 and 1771 showed one month, 1770 stopped at January 2025, and 1632 had no slide (one open loan in its first month). Across all 76 client tabs of the 2026-12-06 weekly, 39 charts ended more than 18 months ago and 10 clients had no slide.
- **The rule now (Aaron, 2026-12-11: "try the rule change").** A month is settled, and shown, when every loan made in it is completed, OR when it was made at least 12 months before the latest complete month and no more than 2% of its loans is still open (or one loan, in a month of ten or more loans). 12 months and 2% come from the same weekly: the share of a month's loans still open falls until about month 12 and is flat near 2% after it. The one-loan allowance needs ten loans because one open loan of two is half the month.
- **Where the series ends.** At the first unsettled month under 12 months old: those months are still maturing, and nothing after it is shown. An older month over the allowance is skipped and the series carries on (as `month_complete` does for a month that collapses mid-extract).
- **The rate is not redefined.** Still charged off ÷ (paid off + charged off). The open loans a shown month carries stay out of the rate, so that month reads slightly low if one is later charged off; the notes say so.
- **Stated on the slide.** The subheading says how many open loans the months shown carry and how many months inside the span were left out. The "Loans still open" tile now counts the still-maturing months only. The notes list the shown months with open loans, the months skipped inside the span and the maturing months, each with its figures.
- **12-month average.** Drawn only where the twelve months behind a point are consecutive, so it is never averaged across a skipped month.
- **New check: a chart that ends long ago is left out.** If the latest settled month is more than 18 months behind the latest complete month, the slide is left out and the build log prints `slide left out (no data)` with that month. This is mostly clients whose bad loans stay overdue rather than charged off, and clients that stopped lending: months are aged from the report date (`latest_complete_month`), not from the client's last loan month, so client 1728 (three months of loans ending February 2025) no longer gets the slide.
- **A month with loans open and none completed is left out, not dropped.** It has no rate, and the first version skipped it unseen: the series ran on past it and it appeared nowhere (clients 1770 and 1671). It is now unsettled like any other month: it ends the series if it is under 12 months old, and is listed as skipped if older.
- **Effect on the 2026-12-06 weekly, all 76 tabs.** 65 clients get the slide (49 with 12 or more months), 7 are left out as ending long ago, 4 have no settled month. Clients 1131, 1564, 1632 and 1734 now chart 24 months each.
- **Validation.** The first wording of the subheading ran to three lines on client 1771 and the gate FAILed it; it is now held to two.
- Tests: `tests/test_cp_charge_offs.py` (nine new; eleven of the sixteen fail on the old code). The ten CashPlease clients with a 2026.12 deck were built from this branch into a scratch folder: 0 FAIL each (CashPlease-only builds; 1632 and 1734 ship as combined decks, gated again at rebuild).

## 2026-12-11 — ILS analysis: the appendix matrix detail pages are dropped, and a long Custom Inclusion criterion fits its card (`build/ils_analysis/ils_review/matrix_prep_slides.py`)

Summary: The ILS Program Analysis deck no longer adds the dense "Appendix: matrix detail, every factor and override" pages (and their "overrides continued" pages); the review prep deck's matrix slides do that job. On the matrix overview slide that stays, a custom inclusion rule too long for its card (such as a list of branch codes) now shows a short form, with the full rule in the notes.

- **Appendix pages dropped.** Aaron, 2026-12-11: "drop Tim's appendix matrix slides from the deck … the matrix slides from our 'ILS review prep' setup are better". `add_matrix_detail_slides` (the page built against the 2026.11 client 1245 review) and the helpers only it used are removed; `add_matrix_prep_slides` queues nothing for the appendix. Its overrides slide shows the first 11 rows, as before. The rows past those used to point at the appendix page; they are now listed, in order, in that slide's notes, and the slide says so.
- **Custom Inclusion card.** The card printed the criterion as it is, shrinking only to 12 pt. Client 1191's criterion is a chain of seven `Branch = '...' OR` terms: 11.2 in at 12 pt on a 2 in card. It wrapped over its label and the gate failed the analysis build (7 FAILs; the ILS Review with prep slides leaves the matrix section out, so its delivered deck was not affected). `inclusion_text` keeps the criterion as it is when it fits at 12 pt. Otherwise a one-field OR chain becomes "<Field> in <codes>" (runs of three or more consecutive codes collapsed to a range), then "<Field>: N values"; anything else reads "See notes". Whenever the card is shortened, the full criterion is added to the slide's notes.
- **Card values keep room in hand.** PowerPoint sets bold Montserrat a little wider than `textfit` measures it, and the gate measures the same way: rendered, "Branch: 7 values" measured 1.84 in at 16 pt against 1.87 in of room and wrapped. `_value_pt` now keeps 8% of the room in hand (`CARD_FIT = 0.92`; slide titles keep 12%), so a value that only just fitted drops a point size. No figure changes.
- Tests: `tests/test_ils_analysis.py::test_the_matrix_section_adds_no_appendix_matrix_pages_and_long_override_lists_go_to_the_notes` (replaces the appendix overrides test), `::test_a_long_custom_inclusion_chain_is_shortened_to_fit_its_card_and_kept_whole_in_the_notes`, `::test_collapse_codes_keeps_short_runs_and_odd_values_as_they_are`, `::test_a_card_value_keeps_room_in_hand_so_powerpoint_does_not_wrap_it` (fail on the old code).

## 2026-12-11 — CashPlease: new slide, Charge-Offs by Month Made (`build/cashplease_pipeline/build_cp_gen.py`, `cp_charts.py`, `cp_extract.py`)

Summary: CashPlease decks gain a slide showing, for each month, the share of that month's loans that ended up charged off. It counts completed loans only (paid off or charged off), and shows only months in which every loan is completed, with a 12-month average line.

- **Why.** Aaron, 2026-12-11: he wanted to see how the loss rate changes over time, "calculated only on completed loans", and chose to show "only months fully completed". The deck's only loss figure was the tab's Charge Off % (L9), a program-to-date figure.
- **Why only completed months.** A loan is charged off months after it is made: the median is about 280 days in client 1750's loan history. So a month with loans still open reads low, because its finished loans are mostly early payoffs. 1750's April 2026 read 0.6% with 86% of its loans completed, against about 7% for its settled months.
- **What the slide shows.** Up to the 24 most recent months in which no loan is pending, processing, funded or overdue. The series stops at the first month with an open loan. Each bar is charged off ÷ (paid off + charged off), and the teal line is the 12-month average.
- **Tiles and notes.** Three tiles: the latest shown month, the 12-month average, and the loans still open in the months left out. The notes list every month left out, with its figures.
- **No data.** A client with no fully completed month gets no slide, and the build log prints `slide left out (no data)`.
- **Data.** `cp_extract` now also keeps each month's Pending, Processing and Closed counts (columns C, D and H of the 'Created Date' series), which the completed-month test needs. No existing figure changes.
- **Cross-check.** For every fully completed month, the weekly's counts matched client 1750's loan-level history from its ILS data pull (`cp_loanHistory_20261130.csv`).
- Tests: `tests/test_cp_charge_offs.py` (seven tests, all failing on the old code). 1750 built from this branch into a scratch folder: 14 slides, 0 FAIL, 0 REVIEW.

## 2026-12-11 — ILS branch charts and tables: a shared bank prefix no longer swallows every branch label, and bubble labels no longer overlap (`build/ils_analysis/ils_review/r_accounts.py`, `branch_slides.py`)

Summary: Where a client's core names every branch "<bank name> - <branch>", the ILS branch bubble charts, the accounts-opened chart and the branch tables now show the branch part ("CEDAR GROVE", "PINE RIDGE"), not the same cut-off bank name on every label.

- **What was wrong.** Labels were cut at 16 characters (bubbles), 14 (the accounts-opened ticks) and 22 (the branch tables) from the front of the name. For client 1587 every branch begins "<BANK NAME> - ", so all 26 bubbles read the same truncated bank name and the table rows could not be told apart (Aaron, 2026-12-11: "fix the 1587 bubble labels").
- **Now.** `r_accounts.branch_labels(names, n)` works over the whole set of names: a leading "<head> - " shared by two or more branches is dropped, and a name still too long loses a trailing BRANCH / BR / OFFICE before it is cut. Names without the shared head (a loan office, a department) keep their own text. Bubbles, ticks and the ranked-bar tables all use it.
- **Bubble labels no longer sit on each other.** With 26 distinct labels, the dense middle of 1587's charts put labels on labels. `r_accounts.place_bubble_labels` labels the largest bubbles first and tries eight spots round each bubble (above first, where labels used to sit), taking the one clear of other labels, the plot edge and, where it can, other bubbles; each label carries a thin white halo so it reads where it has to cross a bubble. A bubble on its own keeps its label above, as before. No figure changes; clients whose branch names do not share a head only see the trailing BRANCH / BR / OFFICE dropped, and only where a name was already being cut.
- Tests: `tests/test_ils_analysis.py::test_branch_labels_drop_a_shared_bank_prefix_so_every_branch_reads_apart`, `::test_branch_labels_keep_a_head_that_only_one_branch_carries`, `::test_bubble_labels_in_a_tight_cluster_do_not_cover_each_other` (all fail on the old code).

## 2026-12-11 — ILS limit distribution chart: the key sits under the chart, not over the bars (`build/ils_analysis/ils_review/r_scoring.py`)

Summary: On the ILS "Scoring summary — limit distribution and heat map" slide, the left chart's key (Non-user, User, Heavy user) now sits in one row under the chart instead of over the tallest bar.

- **Why.** Aaron, 2026-12-11, on client 1750's deck: "put the key at the bottom for the left chart so the bar and key don't overlap". The key was inside the axes at top right. That is where the tallest bar stands whenever most accounts sit at the matrix maximum.
- **Now.** `r_scoring.limit_distribution` draws the key as a figure legend in one row under the x-axis label. `tight_layout` keeps a strip (`LEGEND_STRIP`) for it, because `R.save` does not crop. No figure changes.
- Tests: `tests/test_ils_analysis.py::test_limit_distribution_key_sits_under_the_chart_not_over_the_bars` (fails on the old code).

## 2026-12-10 — ILS POS / ATM slide: a long top-branch name no longer wraps the title (`build/ils_analysis/ils_review/client_slides.py`, `theme.py`)

Summary: When the top branch's name is too long for the POS / ATM slide's title, the title now gives only the overall share ("POS and ATM items are 56% of personal NSF/OD items"). The branch is still the first row of the slide's top-ten table, and the speaker notes name it.

- **What was wrong.** The title read "POS and ATM items are N% of personal NSF/OD items; <top branch> is at X%". `Deck.content` shrinks a title to 18 pt and no further. Two clients' top branches (long names, in capitals) made it 13.2 in and 14.3 in against a 12.1 in box, so it wrapped into the subtitle. The gate stopped both decks (1191, 1587; `one-line label wraps and collides`) on 2026-12-10.
- **Now.** `Deck.title_fits(title)` answers with the same measure `content` uses at its smallest size (`Deck.TITLE_MIN_PT`, 18). `add_branch_atm` uses the full title when it fits and the portfolio clause alone when it does not, adding "Highest branch: <name> at X%" to the notes. No figure changes.
- Tests: `tests/test_ils_analysis.py::test_pos_atm_title_keeps_one_line_when_the_top_branch_name_is_long` (the long-name case fails on the old code). Both clients' decks were rebuilt from this branch into a scratch folder: 0 FAIL.

## 2026-12-10 — ILS Program Analysis: "how to read it" text moves to the speaker notes (`build/ils_analysis/ils_review/client_slides.py`, `analysis_slides.py`, `story_slides.py`, `branch_slides.py`, `matrix_slides.py`)

Summary: The ILS Program Analysis deck carries less explanatory text. Lines that only told a banker how to read a chart, and subtitle detail such as sample sizes and day-level windows, are now in the speaker notes; findings with figures stay on the slides. No figure changes.

- **Why.** Aaron, 2026-12-10, on client 1750's 2026.11 ILS Review: "remove extra descriptions and text where the slide is obvious to a banker". He approved the list slide by slide.
- **Moved to the notes:** the "How to read it" captions on the six-figure, year-over-year, usage-segment, status-code (personal and business) and Reg E by year opened slides; the "HOW TO READ IT" boxes on the eligibility, limit-distribution, limit-changes and charge-offs-vs-opened slides (their charts carry legends); the pulled-back slide's bar caption; the exception-items window line; the paid-vs-returned and notices-by-matrix-position instructions; the debit-declines population detail; the sample size of the notices heat map; the fee-trending day-level window; the communication-strategies subtitle.
- **Shortened on the slide:** fee trending's subtitle names months ("Sep 2024 to Nov 2026"); the branch overview's subtitle no longer lists the held-out back-office codes (the source line names each one); the branch summary subtitles drop "Tables: top ten, NSF/OD users of any status."; the debit-declines subtitle is the population and its count.
- **Kept on the slide:** every finding with its figures (paid vs returned, the NSF share's month-against-month, the notices heat map's peak), now under "WHAT THE DATA SHOWS"; the six-figure slide's caption when charge-offs read n/a (it states a data gap); the pulled-back slide's "no savings are claimed" statement (Aaron's call, 2026-12-10); "complete months" wording. The Scoring Summary factor subtitles are not changed here (`scoring_summary.py` has other work in flight).
- Tests: `tests/test_ils_analysis.py::test_no_how_to_read_it_text_on_the_default_slides` (fails on the old code: one caption left, and it is the n/a gap).

## 2026-12-10 — ILS peer slides say the client's figure beside the median; the Contact Us logo clears the title (`build/ils_analysis/ils_review/peers_slides.py`, `build/shapes.py`)

Summary: The ILS Program Analysis peer slides are shorter: each measure now reads "12.6% against a peer median of 12.1%" under its rank, the "How to read it" line is gone, and the title no longer carries a peer count. On every program's Contact Us slide the CSI logo is a little smaller and higher so it no longer touches the title.

- **What was wrong.** On client 1750's 2026.11 ILS Review (Aaron, 2026-12-10: "check the peer median values ... remove extra descriptions and text where the slide is obvious to a banker"): the medians, ranks and peer counts were right (recomputed from every peer's value), but the tile said "0.4 points above the peer median (12.1%)" (the unrounded gap, 0.435) while the chart beside it printed 12.6% and 12.1%, which subtract to 0.5. The title's count was the larger measure's ("against 67 ILS clients") beside a subtitle that said 68 had current data. The "How to read it" caption restated the chart's own legend.
- **Now.** The tile prints the client's figure and the median exactly as the chart does; no gap is computed, so the two cannot disagree. The title reads "<type> accounts: <topic> against <group>"; the subtitle is "Open <type> accounts, trailing 365 days."; the group size, current-data count, the five-peer minimum and how to read the strip moved to the speaker notes. Medians, ranks and every peer value are unchanged. `peer_compare.relation_phrase` (Live Review, ARS) is not changed.
- **Contact Us.** The logo's picture box (3.6 in wide from 0.75 in, transparent padding included) ran 0.3 in into the "Contact Us" title box and the gate flagged it on every Contact slide. It is now 3.4 in wide from 0.55 in and ends above the title. Every program's Contact slide moves with it (one shared geometry, `shapes.CONTACT_*`).
- Tests: `tests/test_ils_analysis.py::test_peers_are_client_numbers_only_and_need_five` (no caption, no gap wording, method in the notes), `tests/test_contact_slide.py::test_the_logo_box_ends_above_the_title_box` (fails on the old geometry).

## 2026-12-10 — Transaction Intelligence: running out of memory is said as that, not as a bad file (`build/ars_pipeline/ti/odd.py`, `build/ars_pipeline/ti_build.py`)

Summary: When a PC runs short of memory during a Transaction Intelligence build, Sheila now says the PC ran out of memory and to close other programs and build again. It used to show a CSV parsing error that read as a fault in the client's files.

- **What was wrong.** On 1100 (2026.11), with about 4 GB free while a test run used the PC, reading the ODD from this PC's saved copy ran out of memory. `odd._cached_raw` took any error for "no usable copy" and parsed the 0.44 GB csv instead, which needs several times the memory; that failed as `pandas.errors.ParserError: Error tokenizing data. C error: out of memory`, and that line was the reason Sheila showed.
- **Now.** `_cached_raw` lets a `MemoryError` (pyarrow's included) through; a copy that cannot be read for any other reason still means reading the zip. `ti_build.run` ends the log on one plain line (`OUT OF MEMORY: ...`) for a `MemoryError` or the csv reader's own out-of-memory `ParserError`; the launcher shows the log's last line as the reason. Any other error stops the build as before.
- No figure moves: a build that has the memory reads exactly what it read before.
- Tests: `tests/test_ti_out_of_memory.py` (the two reader tests fail on the old code).
## 2026-12-10 — Tests: the synthetic ODD fixture is generated safely when the suite runs in parallel (`tests/conftest.py`)

Summary: A test-suite fix only: CI no longer fails at random on a fresh run. No deck, figure or slide changes.

- **Why:** CI runs the suite with `-n auto`, and each worker generated `tests/fixtures/synthetic_odd.csv` into the same path at once, so a worker could read it half written. A different ODD test failed on each fresh run, among them `test_combined_insights::test_the_responder_side_reproduces_before_after` on PR #253 (passed on re-run). Locally, with the CSV deleted first and 8 workers, 4 of 4 runs failed.
- **The fix:** each worker writes the CSV to a file of its own and renames it into place. The first worker's copy wins and the others drop theirs, since the generator is seeded and every copy is identical. A copy already in place is never replaced, because replacing it made a Windows reader fail with "Permission denied". After the fix, 8 of 8 fresh parallel runs passed.

## 2026-12-10 — ILS not-repaid slides: no "Chart: … Table: …" caption (`build/ils_analysis/ils_review/client_slides.py`)

Summary: The two "Percent of NSF/OD items not repaid" slides in the ILS analysis deck lose the "Chart: … Table: the last 12 complete months." wording under the title. The subtitle now reads "Personal accounts, notices <from> to <to>." No figures change.

- Aaron, 2026-12-10: "look for text like this 'Table: the last 12 complete months.', it's unnecessary".
- The chart's window stays in the subtitle, because the chart does not state it. The table's months are in its own rows. The speaker notes still say the table covers the last 12 complete months.
- No other ILS slide carries a "Chart:" or "Table:" caption.
## 2026-12-10 — The source watchdog's retry ends the stuck run first

Summary: When the 08:00 source watch gets stuck, its watchdog now makes sure the stuck run has really ended before it starts the watch again. On 2026-12-10 its three retries did nothing, and the files were copied only by a hand start at 11:36. No deck, figure or slide changes.

- **What happened:** the 08:00 fire (PID 78632) was created suspended. `watch_task_watchdog.ps1` logged "killed PID 78632" at 08:10, 08:13 and 08:16, and each time the same PID was still there three minutes later. The task still read Running and is `MultipleInstances IgnoreNew`, so every `Start-ScheduledTask` was dropped and it gave up at 08:20.
- **The fix:** before each retry, `Clear-TaskInstance` waits up to 60 s (`StateWaitSeconds`) for the killed processes to go and the task to leave Running. It logs any PID still present, and ends a task instance still Running with `Stop-ScheduledTask`. The number of attempts and the timing between them are unchanged.
- Tests in `tests/test_watchdog_single_process.py`; `docs/OPERATIONS-source-watch.md` records the morning.
## 2026-12-10 — Transaction Intelligence: a client's config can set which ODD accounts its decks count (`build/ars_pipeline/ti/book.py`, `ti_build.py`)

Summary: A client's entry in `ti_clients_config.json` can now say which ODD rows are its accounts: the products, the status that counts an account as open, and whether an open account needs a balance or card use in the last N months. Client 1100's Attrition & Retention deck then compares 144,079 accounts, in line with the client's own ~145,000 open, not 186,639. **Clients without the new keys are unchanged.**

- **Why.** Client 1100's ODD (2026.11) holds 335,048 rows against a core master file of about 153,000: a core conversion left legacy records in its ARS database. Counted as open were 686 legacy-product rows, 5,736 Inactive or Dormant rows and about 40,000 accounts the core marks Active with a $0 balance, $0 average and no card use in 12 months. Daniel Wood (2026-12-10): the master file has "~145" thousand flagged open, ILS ties out close to that, and filtering to the CK products cleans up the legacy codes. Aaron (2026-12-10): count only Active CK accounts with a balance or card use in the last 12 months.
- **The keys (opt-in).** `BookProductCodes` (every row, closed or not), `BookStatusCodes` and `BookActiveMonths` (only rows with no close date). A closed row is kept on its product alone: its status reads Closed and its balance $0 whatever it was while open, so testing it would remove every closure. The keys do not reuse `EligibleStatusCodes` / `EligibleProductCodes`, which drive the ARS eligibility funnel, and they are not derived from the code tables (which mark CK04 as not offered and the legacy codes as offered for 1100).
- **Stated, never silent.** The build log and every slide's notes name the rule and the rows left out; slide 4's footnote names it in place of "whatever its status or balance", and slide 5's base reads "every counted account".
- **What moves on 1100 (2026.11), full build with the rule against the same build without it.** 121,868 of 335,048 ODD rows left out (79,881 other products, 5,736 open under another status, 36,251 open with no balance or card use). The closures stay; the bases shrink, so the rates rise:
  - Slide 4: 186,639 accounts compared, 3.2% closed (2.3% without Jun'26), becomes 144,079 and 4.2% (3.0%). Accounts fading: 44.3% of open accounts with a card, now 43.8%.
  - Slide 5: at risk 202,367 at 5.5% (5.9% per account-year) becomes 159,776 at 6.9% (7.7%). The highest-attrition branch changes.
  - Slide 7: the two legacy products (0 closures) are gone; Basic closes at 8.7%, not 6.7%; the peak band stays 0-6 months (9.3% a year, was 9.7%).
  - Slide 22: 2+ stressors 24,225 (12.7%) becomes 23,998 (16.1%); with transactions 12,451 (6.5%) becomes 12,420 (8.4%).
  - `validate_deck`: 0 FAIL on all three decks; REVIEW 7 / 37 / 37 (was 7 / 38 / 38).
- **Not yet live for 1100.** Its entry in the shared `ti_clients_config.json` needs the three keys; until then its decks build as before. Tests: `tests/test_ti_book.py`, plus slide wording in `tests/test_ti_retention_deck.py` and `tests/test_ti_attrition_review_1798.py`.

## 2026-12-10 — Attrition & Retention: each account count says which accounts it is, and the stressor slide says what it counts (`ti/deck/retention_slides.py`, `attrition_inline.py`, `attrition_slides.py`)

Summary: Three Attrition & Retention slides now say in plain words which accounts they count, and the stressor slide no longer claims its second count only adds "banking elsewhere". No figure changes.

Raised by Daniel Wood on client 1100's 2026.11 deck.
- **Closures by month (slide 4).** "Accounts compared … open on April 30" read as the status Open: the CSM expected about 150k against 186,639. The count is every account with no close date by then, Inactive, Dormant and $0 accounts included. The tile now reads "not closed on <date>" and the footnote says every account not closed counts, whatever its status or balance. Which accounts SHOULD count is a separate question (see `ti/PORTING.md` rule 3).
- **Attrition by branch and group (slide 5).** The group table's "At risk" (202,367 on 1100) is a 12-month base, every account open at some point in the window, against the slide before's six-month one (186,639). The footnote now names the window.
- **Accounts under several stresses (slide 22).** The subtitle read "Open at anchor, transacting join" and the footnote listed condition names ("Gone quiet", "In the hazard-peak tenure band") with no meaning. The subtitle and footnote now say what each condition is, with the thresholds read from the code that applies them.
- **A corrected claim on the same slide.** The headline said the second count was the ODD's "once banking elsewhere is counted". The transaction count cannot read deposits slowing, so on 1100 it ran LOWER (12,451 against 24,225). When the transaction count leaves out a condition the ODD count has, the headline now reads "on the card-file count" and the subtitle names what it leaves out. Why that count cannot read deposits slowing is not changed here.
- Checked on 1100 (2026.11), redrawn from its pack: 0 FAIL on all three decks, the same REVIEW counts as before (7, 38, 38), and the longer footnotes wrap to two lines inside their boxes. Tests: `tests/test_ti_retention_deck.py`, `tests/test_ti_attrition_review_1798.py`.

## 2026-12-10 — Live Review is light by default, in the CSI web style (`build/review_page/static/live.css`, `live.js`)

Summary: Live Review now opens light whatever the PC's own setting: a light grey page, white cards, a white top bar and side list, and navy for the selected item. The dark theme is still there on the moon button (or D). No figure, chart colour or chart moved.

Aaron, 2026-12-10: "the live review site is too dark. Let's lighten the mood. Use the standard CSI style guide."

- **What was dark.** Three things, even in the light theme: a navy-to-teal gradient behind everything, a frosted sheet over it, and a dark glass top bar, side rail and presenter footer (the 2026-11-04 "liquid glass" look). And a PC set to dark mode got the dark theme with no choice made.
- **Light now follows the CSI web page** (`.claude/skills/velocity-artifact-design/assets/velocity-page.css`): a flat `#F5F7FA` ground with no gradient and no frosted sheet. Cards are white with a `#E4EAF1` hairline and the house's soft shadow. The bar, rail and footer are translucent white with navy text. The selected item (program, screen, the small switches) is navy `#00274C` with white text.
- **Light is the default.** The `prefers-color-scheme` rules are gone from the stylesheet and the theme button. Dark is only what the moon button, D or `?theme=dark` picks, and the choice is still remembered.
- **Dark keeps the glass look.** The bar, rail and selected-state colours are now theme tokens (`--ch-*`, `--sel-*`, `--bar-solid`, `--stage-shadow`) instead of fixed dark values. The one change in dark: the selected item's gradient ends at `#2A8FD0`, not `#1F86C9`, because its dark text was 4.24:1 on the old end, under 4.5:1.
- **Not changed:** the highlight stays the finance dashboard's blue (Aaron, 2026-11-06: "i don't like the orange highlight"), so CSI orange is still not used. Also unchanged: the chart palette, the product colours on each screen's eyebrow, every figure and the decks.
- Tests: `tests/test_live_review_glass.py` (10). Both themes define every surface token. Nothing follows the OS setting. Light carries the CSI web values. Text keeps 4.5:1 on the page, on cards, on the bar (including over a navy tile scrolling under it) and on the selected item, in both themes. The no-blur and less-transparency fallbacks are solid.
- Checked on client 1539, 2026.11: the summary, a branch chart in present mode with its footer, the peers screen in dark, and the phone layout.
## 2026-12-10 — Transaction Intelligence: branches are named for clients with a hand-built config entry (`build/ars_pipeline/ti/config.py`)

Summary: Transaction Intelligence and Attrition & Retention slides name a client's branches, rather than "Branch 180", whenever the branch-name dataset knows them. Until now a client with an entry in `ti_clients_config.json` got names only if that entry carried its own, and 12 of its 317 entries did.

- **What was wrong.** `client_config` returned a v5-shaped entry as stored, and the names in `Inputs/Branch Names/branch_names.csv` were read only on the derived path. Most entries carry a profile, self-names and competitors but no `BranchMapping`, so their branch slides read numbers. Raised by Daniel Wood on client 1100's 2026.11 Attrition & Retention deck (slide 19, asking to send a branch list); the dataset already held 25 of its branches.
- **Now.** An entry with no `BranchMapping` takes the dataset's names and is marked `_branch_source: branch_names.csv`. A `BranchMapping` the entry carries is kept as stored. A branch the dataset does not name still reads "Branch <n>".
- **What moves.** Branch labels on every branch slide. Branch tables group by display name (`subsets.branch_names`), so where the dataset gives two of a client's codes one name they now read as one branch, as they already did on the derived path. Client 1100's 25 names are all different, so none of its figures moves.
- Eligibility codes are NOT filled the same way: that moves figures for most clients and is the open decision in `ti/PORTING.md` rule 3. Tests: `tests/test_ti_config.py`.

## 2026-12-10 — ILS Scoring Summary: Default Rate in place of % Fatal Notices (`build/ils_analysis/ils_review/scoring_summary.py`)

Summary: The Scoring Summary slides in the ILS analysis deck show a Default Rate again, in place of % Fatal Notices, as Tim Barrett asked. A default is any notice a charged-off account had on or after its last positive balance, so the rates are four to ten times higher than the fatal notice rates. The not-repaid slides still show the fatal notice rate.

- Aaron, 2026-12-10: "Update the risk slides to show default rate instead of the fatal notice rate, per Tim". This reverses the 2026-11-30 entry below.
- **The measure:** on the default basis (`notebook`), every notice of a charged-off account on or after the account's last positive date counts as a default. This is the analysis notebook's `CURE` flag, which reproduces Tim's 1245 tables band for band. Example from 1174: the 2,000+ personal band reads 4.98% against 0.44% fatal, and all personal notices read 7.43% against 1.17%.
- **The labels:** the table column, the chart title and axis, the speaker notes, the source line and the Data Notes slide all say "Default Rate".
- **Unchanged:** the window (425 to 60 days before the newest notice), the population (limit at or under the matrix maximum) and the losses (the account's charge-off amount, once, on its fatal notice). The not-repaid slides (`r_fees.not_repaid`) keep `FATAL2`.
- Tests: `tests/test_ils_analysis.py` (two defaulted notices of four read 50%, labelled Default Rate; losses still counted once).

## 2026-12-10 — The CSM_Reporting root is tidied: data files in Config/, older launchers in Tools/, "Drop Folder" loses its dash (`build/rpe_env.py`, `scripts/release_launcher.ps1`, `scripts/launchers/`)

Summary: The CSM_Reporting folder now shows only CSM Sheila App.bat and the user guide. The roster, CSM list and contact cards are in Config, the other two launchers are in Tools\Launchers, the Claude extension is in Tools, and the drop folder is "Drop Folder". No deck changes.

- Aaron, 2026-12-10: "Only CSM Sheila App.bat, and the user guide need to stay. Everything else should get sorted into proper folders", and "also remove the dash from '-Drop Folder'".
- `rpe_env.config_file()` resolves `clients.md`, `client_names.json`, `Client CSM List.csv` and `CSM Contacts.csv` in `Config/`. While a file has not been moved yet, its root copy is read, so this release can go out before the share is tidied and nothing ever reads two copies. `gl_data_ingest.client_names`, `sheila_mcp/who.py`, `branch_names.morning_update` and four `scripts/issue_pages/` helpers built those paths themselves and now go through the resolvers.
- `rpe_env.drop_folder()` reads `Drop Folder/`, and `-Drop Folder/` until the share's folder is renamed.
- The release writes `CSM Sheila App.bat` and the guide to the root, `ARS Deck Builder GUI.bat` and `Build ARS Deck CLI.bat` to `Tools\Launchers\` (they now find the root two folders up), and `CSM Sheila.mcpb` to `Tools\`.
- `ARS ICS Escalation Dates.xlsx`, which no code reads, is in `Notes\`.
- After the release, the four data files, the two launchers and the .mcpb are moved by hand and `-Drop Folder` renamed. The root fallbacks come out in a later change.
## 2026-12-10 — ILS Analysis: business matrix bands carry their own labels; long status-code lists no longer overflow

Summary: The business matrix slides printed the personal deposit-band labels against the business factors, so they named the wrong band where a factor peaks; they now print the business bands. A client with a long list of overdraft status codes failed the gate because the appendix table ran over the table below it; such a list now gets its own appendix slide, and the segment table the next one.

- **Business band labels** (`matrix_data.range_grid`): personal and business ranges share range indexes but not labels, and the grid took each row's label from whichever account type came first (personal), even when asked for business only. Client 1607's business "Monthly deposits ($)" slide said the factor reached $2,000 at "800.49 to $850"; the extract has it at "$15,001+". The grid now reads only the account types it is given. Affects the business "limits and how the score is built" slide and the business matrix appendix, for any client whose business bands differ from its personal ones. Test: `test_business_factor_table_carries_the_business_band_labels`.
- **Table rows** (`client_slides.table`): a row is never set shorter than its font needs (`min_row_h`: one line plus the cell margins). A 24-row table squeezed into 2.45 in was set at 0.1 in a row and PowerPoint grew it; the bottom edge the function returns is now where the table really ends. `table_fits` tells a caller beforehand. Test: `test_a_table_is_never_set_shorter_than_its_rows_need`.
- **Status-code appendix** (`_eligibility_detail`): unchanged when the code list fits in its 2.45 in. A longer list goes on its own slide, "Appendix: every overdraft status code, <type>" (in two halves side by side when one column is taller than the slide body), and the item segments on "Appendix: every NSF/OD item segment, <type>". Client 1607: 23 personal and 18 business codes, so its deck grows by two slides (82).
- **Status-code slide caption**: names the codes left out of the chart by number only (the table beside it names them), and `caption()` sets a caption smaller, down to 11 pt, when it measures too wide for its one line. Client 1607's caption named two codes in full and wrapped into the footer.
## 2026-12-10 — A watchdog for the 08:20 ILS analysis landing

Summary: A new scheduled task, "RPE ILS Analysis Landing Watchdog" (08:35), checks each morning that the ILS analysis landing actually ran. If the landing never started, it clears the stuck process and runs the landing once more. No deck, figure or slide changes. The task still has to be registered on Aaron's machine.

- **Why:** every 08:20 fire from 2026-12-05 to 12-09 was ended at its 50-minute limit (result 267014) without reaching `main()`. `landing_latest.md` and `Inputs/ILS Analysis/_schedule/pulls.json` stayed dated 2026-12-04, and CSM Sheila showed client 1607's ILS Review card as waiting for ILS data while a 2026-12-02 pull sat on the analysts' share (1191, 1587 and 1832 also had current pulls unlanded). Nothing noticed for five days. This is the same class as the 08:00 watch's suspended fires, so it is watched the same way, from outside.
- **`scripts/ils_landing_watchdog.ps1`**, a sibling of `watch_task_watchdog.ps1`. The run is healthy when `landing_latest.md` was written after the landing task's own LastRunTime, not merely today, because a hand `--apply` earlier in the day would otherwise hide a fire that never ran.
  - **Suspended process:** a `land_ils_analysis.py` with the suspended signature (near-zero CPU and handles, at least four minutes old) is killed from its roots, and the task is started **once**.
  - **Ended without a report:** the same one retry is made when today's fire ended without writing its report.
  - **Live process:** a live landing process is never killed and never has a second copier started beside it.
  - **After the retry:** a retry that is also suspended is killed and logged for a human, with no second start.
  - **Off the VPN:** exit 2, nothing touched.
  - **Log:** `Build Artifacts/ils_analysis/landing_watchdog.log`.
- **`scripts/register_ils_landing_watchdog_task.ps1`** registers it at 08:35 with a `-Repo` for the tasks checkout. Not registered by this change.
- `tests/test_ils_landing_watchdog.py` runs the real functions with the scheduler stubbed. `docs/OPERATIONS-source-watch.md`, `docs/ILS-ANALYSIS-INPUTS.md`, `docs/FILE-MAP.md`, CLAUDE.md and the `tasks-health` skill name the fourth task.

## 2026-12-09 — Live Review: "Compare with" on the peer strips (all clients, Fed district, regulator, region) (`build/review_page/peer_groups.py`, `peers.py`, `programs/*.py`, `static/live.js`, `live.css`)

Summary: Every "How you compare" strip in Live Review now has a Compare with switch: all clients, the client's Fed district, its regulator or its Census region. One click moves every strip on the screen. A group with fewer than five peers is stated, not shown. Fed district, and the regulator of a bank, show as "not on file" until the FedFis institution profile is saved to the share. The decks are unchanged.

Aaron, 2026-12-09: "add a slider on peer slides where you can switch between all clients, Fed region, regulator, and geographic region."

- **When the profile file lands**, list the distinct `primary_regulator` and `fed_district` values and confirm their spelling before relying on the groups: a regulator spelled two ways would split a group.
- **Where each group comes from** (`peer_groups.py`). Region is the state in `Client CSM List.csv`, placed in one of the four Census Bureau regions. Regulator and Fed district are `primary_regulator` and `fed_district` from the FedFis institution profile (`sql/ils_fi_profile_all_clients.sql`, saved by a person as `Inputs/ILS FI Profile/fi_profile <date>.csv`), read by client number with the ILS deck's own reader. A client with no profile row that the CSM list types as a credit union is NCUA. Nothing is matched by name: an exact-name match to the FDIC table placed only 46 of the 66 RPE banks, and 5 of those had two candidates. No district is taken from a state, because a state can be split between two districts. As of today no profile file is on the share, so Fed district is "not on file" for every client and regulator only for banks.
- **The arithmetic is the all-clients one.** `peers.group_comparisons` runs `peer_compare.evaluate` on the peers in the client's group and registers every figure with the tracer, as the all-clients strip does. The sentence names the group ("9th of 13 ARS clients in the South (Census region)"). A group under five peers with current data says how many there are and that none is shown. Peers whose group is not on file are counted and said to be in no group. Only the subset's values and client numbers reach the model, as on the all-clients strip. No peer's state, regulator or district is in it.
- **The page.** The strip block carries `groups` (all clients first). One page-wide choice (`S.pg`) draws every strip, and the switch shows once per screen. The trend line and the histogram stay all clients, and each says so in its subtitle. `peer_compare` and `peer_pool` are unchanged; `peers_screen` takes the client's number (`client_id`) from its five callers, and without it a strip is all clients only.
- **Counts behind the design** (roster, not current data). A typical ARS client has about 17 others in its Census region, and only 26 ARS peers have current data. Fed-district sizes cannot be counted until the profile is on the share. A rough guide, taking each state's main district, puts a typical ARS client at about 8, so many Fed-district groups will be under five and will say so.
- Tests: `tests/test_live_review_peer_groups.py` (11, synthetic clients 9999 and 7001 to 7012, including the FedFis reader itself on a synthetic `fi_profile` CSV and an unset data root). The reader is cached per client for ten minutes, so one page build reads each client's row once. Seen on client 1539, 2026.11: Regulator NCUA (10th of 18), Region South (9th of 13), Fed district not on file. On the combined How you compare screen, all 26 strips follow one click.

## 2026-12-09 — Live Review: charts easier to read on a shared screen (`build/review_page/static/live.js`, `live.css`, `blocks.py`, `programs/cashplease.py`, `programs/mrpc.py`)

Summary: Live Review's charts are easier to read when shared in a call. Presenting draws chart text at 15 px. The peer strip's axis stops at 100% for a share and falls on round numbers. The branch quadrant names only the branches low on both measures. A donut never has more than five parts. No figure changes, and the decks are not touched.

Items 2, 3, 4, 8 and the axis part of item 6 from `docs/LIVE-REVIEW-CHART-STYLES.md` section 7. These are Live Review only: `build/brand.py`, `templates/STYLE.md` and the decks are unchanged.

- **Donut guard (item 2).** `blocks.DONUT_MAX_PARTS` = 5 and `blocks.donut_fits(values)`. CashPlease's Loans by status shows ranked bars (largest first) when the weekly has more than five statuses. MRPC's Bars / Share toggle is offered only when the mix fits a ring, so it never shows bars twice. The page applies the same limit itself (`DONUT_MAX` in `live.js`), drawing the same parts as ranked bars. Nothing is summed into an "Other" row, because a figure the page adds up is not traced.
- **Chart colours (item 3).** Gold is out of the categorical palette (`PAL`): it sat too close to orange, and five colours cover five parts with no repeat. The light theme's steel is now `#7595B3` (3.13:1 on white; it was 2.91:1). This is `live.css` only, not `brand.STEEL`. Donut slices are parted by a 1.5 px surface-coloured border.
- **Present-mode type floor (item 4).** While presenting, chart text and legends are 15 px (they were 12 to 13) and value labels 16 px. Every label is measured at the size it is drawn (`tk()` in `live.js`), so rotation, label spacing and the quadrant's name collisions follow the larger text. The inline 11 and 11.5 px sizes are gone. A capped branch chart's note ("Largest 6 of 16 · T for the table") now has its own line above the bars; at 15 px it had crossed the chart's top edge on client 1539's ARS take rate, Reg E and ICS branch screens. Checked on every screen of client 1539 presenting: no chart text falls outside its chart, including 24 rotated labels on the ILS summary and the profit bridge.
- **Peer strip axis (item 6, axis only).** The ticks are round numbers (`niceTicks`), not the range split in four. The axis is never below zero for a measure that cannot be, and never past 100% for a share whose values stay at or under 100%. Before, it ran about 6% past the lowest and highest values and split that range in four at unrounded values.
- **Quadrant (item 8).** With the shaded corner on, only the branches below both medians are coloured and named. The rest are grey and unnamed, and each one's name stays in its tooltip.
- Tests: `tests/test_live_review_charts.py` (6 new: the donut limit in Python and the page, CashPlease's ranked bars past five statuses, the palette and steel contrast, the 15 px floor and the measuring size, the strip axis, the quadrant labels). Seen on client 1539, 2026.11, at 1280x720 presenting, in light and dark.

## 2026-12-09 — Transaction Intelligence: decks drawn faster and the financial-services matcher sped up (`build/ars_pipeline/ti/deck/charts.py`, `build/textfit.py`, `build/ars_pipeline/ti/transaction_intelligence/financial_services.py`)

Summary: A Transaction Intelligence build draws its decks about 40% faster and matches financial-services names faster. Every figure, slide and chart image is the same as before.

- **Charts are measured without being painted.** Before a chart is saved, the chart layer measures its labels: it angles colliding tick labels, drops labels that would print on each other, and checks that a segment label fits. Each of these passes drew the whole figure, so a chart was painted three to five times before the one render that is saved, and painting text is most of a chart's cost. They now lay the figure out with matplotlib's `draw_without_rendering` (`charts._measure`): the same layout with no pixels. On 1776 (2026.11), alternating old and new code over two rounds: the ARS deck 124 to 81 s, the ICS deck 124 to 73 s.
- **Slide text is measured once per string** (`build/textfit.py`, shared by every program). `text_width_in` opened the font file again for every word of every title and subtitle it wrapped. It now keeps each face and each measured width, and returns the same widths as before.
- **The financial-services matcher tries only categories that can match** (`classify_strings`). A text was tested against every category before the categories whose patterns cannot open with any of its words were skipped. It now looks up the categories its own words can open (`_opened_by`) and tries them in the same order. On 1776: 20.0 to 15.5 s over the three passes.
- **Parity:** full builds of 1217 and 1776 from local copies of their inputs, old code against new: 0 of 33,102 and 0 of 65,082 pack values differ. No slide differs either (text, notes, positions and every chart image's bytes, across all six decks), and all six validate at exit 0.
- Tests: `tests/test_ti_speedups.py`. Trying every category gives the same classifications. A kept text width equals a fresh measure. Charts measured with a full draw give the same image bytes. Laying out without painting measures what painting measured.

## 2026-12-09 — No client names in the repository; the QA gate checks for them

Summary: Client names are gone from the code, tests, docs and this log; clients are named by their id. The two lists the code needs (the CashPlease weekly's cut sheet names and the gate's reference clients) moved to `CSM_Reporting\client_names.json`, and the QA gate now fails when a client name is in a file git tracks. No figure, slide or deck name changes.

- **Why** (Aaron, 2026-12-09: "make sure client names are only stored in CSM_Reporting, not in github"): the repo is public. The roster moved to the share in the entry below; this removes the rest.
- **Prose** (docs, comments, docstrings, this log) names a client by its id: "1705 <name>" became "1705", a name alone "client 1705". **Test data** uses "Client <id>" wherever a real name stood, so a filename keeps its shape (`1204-2026.09-Client 1204-DCO.xlsx`). A name made only of generic words was replaced only where its own id stood beside it: alone, it matched a different client's name in the CSM list, or a competitor in the Transaction Intelligence matching tests, which keep their institution names. Tests that needed a name's shape use made-up names (`Sample Harbor Federal Credit Union`, `Brightwater FCU`, `Harbor Bank`).
- **`rpe_env.client_names()`** reads `<RPE_DATA_ROOT>/client_names.json` (`RPE_CLIENT_NAMES` replaces the path); `{}` when it is not reachable. `cp_extract.name_overrides()` replaces the `NAME_OVERRIDES` dict, with the same 25 entries. `validate_deck.REFERENCE_CLIENTS` is "Union Financial" and "Bank Name" plus the file's `reference_clients`; without the share (CI, off VPN) only those two are checked and `validate_deck` prints a note saying so; with the share reachable, a missing or unreadable `client_names.json` is a FAIL, since the hardcoded list it replaced could never go missing.
- **`validation/name_leaks.py`**, a new step of `qa_all.py`: any client name in a tracked file fails the gate. The names are read from the share's roster, Client CSM List and `client_names.json` at run time, so off the VPN and in CI the step is SKIPPED and the gate's closing banner says so. A distinctive name counts anywhere, case ignored. A name made only of generic words counts as written (case kept); in the Transaction Intelligence code and tests, where such a name is usually a competitor in a merchant descriptor, only beside its own id. Short forms and acronyms found in a second pass (by every distinctive word of every name, and by initials) are in the file's `leak_check_aliases`. Checked on this branch: 0 leaks over 418 names.
- The suite reads `tests/fixtures/client_names.json` (made-up names) through `tests/conftest.py`. `tests/test_name_leaks.py` covers the check on synthetic names.
- Three competitor names the first pass had turned into a client id in older entries here (a consumer lender and a waste company, in the 2026-11 Transaction Intelligence lists) are restored.
- Not changed: the Transaction Intelligence dictionaries' institution names and this log's lists of large competitor banks (competitors, not clients, though a few are also clients), git history, and pull request titles and bodies already on GitHub.

## 2026-12-09 — The client roster moves to CSM_Reporting; no client names in GitHub

Summary: The list of which clients get which programs (`clients.md`) now lives only on the share, at `CSM_Reporting\clients.md`, and is no longer in the GitHub repository, which is public. Sheila, the monthly build and the dashboard read it from there; nothing on a deck changes. Adding or changing a client no longer needs a release.

- **Why** (Aaron, 2026-12-09: "make sure client names are only stored in CSM_Reporting, not in github"): the repo is public and the roster named every client.
- **`rpe_env.roster_file()`** is the one resolver (`<RPE_DATA_ROOT>/clients.md`; `RPE_ROSTER` replaces the path). `build_month.read_roster`, `read_cashplease_roster` and `read_ils_roster` read through it, and raise when the file is unreachable (off VPN) rather than return an empty build list. `refresh_performance_dashboard.py` no longer builds its own repo path.
- **No repo copy and no fallback.** `clients.md` is removed from the repo and ignored; `release_launcher.ps1` no longer ships it, so a roster edit reaches every copy of Sheila at once. CODEOWNERS no longer lists it: roster edits have no pull request review or git history now, so the `add-client-to-roster` skill shows Aaron the rows before writing them.
- **Tests** read `tests/fixtures/clients_roster.md` (set in `tests/conftest.py`): the same headings, tables and ids, with "Client <id>" for every name; checked to parse to the same 78 active, 3 stopped, 76 CashPlease and 67 ILS rows as the share copy. The test that compared six real names to their delivered decks is removed: it checked roster content, not code.
- Client names elsewhere in the repo (code, tests, docs, this log) are removed in a separate change.

## 2026-12-09 — Transaction Intelligence: a reference number before a bank's name no longer hides the bank (`build/ars_pipeline/ti/transaction_intelligence/financial_services.py`)

Summary: A payment printed with a reference number in front of the bank's name (POS 1234 CHASE BANK) counts again as a payment to that bank in the competition layers, as it already did in financial services.

- The 2026-12-04 bank-matching change required the bank's name to open the description, after nothing but words that say how the money moved (POS, ACH, DEBIT). A number after such a word is a reference, as `house_number` already read it, but `opens_description` refused it, so the layers' matcher dropped these while financial services kept them.
- A number that opens the description is still a house number (30575 HUNTINGTON RD), and a number after a shop's name is not a reference (EXXON 1234 ...): both are still refused.
- **No figure moves on 1100 (2026.11):** none of its 354,517 distinct card descriptions has this shape. Other clients' card files may hold some. Tests: `tests/test_ti_bank_name_places.py`.

## 2026-12-04 — Transaction Intelligence: the mailing cohorts summed faster, and the tests keep out of the PC's cache

Summary: The Campaign chapter's mailing cohorts are worked out faster, with the same figures, and running the test suite no longer leaves a file in the PC's Transaction Intelligence cache. No figure, slide or chart changes.

- **The mailing cohorts** (`monthly_analysis/cohort`) build each wave's masks once, not once per month offset, and sum a numeric column on its own array the way `Series.sum` does (missing values as 0, in the column's own type), so each total is the same to the last bit; any other column goes through `Series.sum`. The Campaign chapter: 1217 14.1 to 10.9 s, 1776 9.6 to 7.7 s.
- **Checked** on 1217 and 1776, built from the same local copy of their inputs on `main` of 2026-12-03 and with this change (together with an ICS and a description-cache change that #233 made the same way and that this change now takes from `main`): every one of 33,102 and 65,322 pack values and every slide of the six decks (text, notes, positions and chart image bytes) identical, 0 FAIL.
- **The test suite keeps out of the PC's TI cache.** Since 2026-12-03 a test build of the synthetic client 9999 left its ODD extract (0.6 MB) in the cache of whatever PC ran the suite; `tests/conftest.py` now points `TI_CACHE_DIR` at a folder of the suite's own, removed when the run ends, and `test_local_cache` fails if it is not.
- `tests/test_ti_speedups.py` runs the cohorts both ways (with `Series.sum` put back) and compares every figure, checks the cohort sum against `Series.sum` to the bit for five column types, and runs the ICS comparison on synthetic ICS stamps: it must not fail (the test harness carries on past a failing section, so a failure there passed every other test) and must give what `.loc` gave.

## 2026-12-04 — Transaction Intelligence: a bank's name on an arena, a street or a person is not a payment to the bank

Summary: Transaction Intelligence counted arena food, shops on streets named after a bank, and people paid through Cash App as payments to a bank or credit union. They no longer count. **The competitor, financial services and "banking elsewhere" figures go down; rebuild a deck before comparing it with an earlier one.**

- **What was wrong.** A match needed only the bank's name somewhere in the merchant description. `ARMK FROST BANK` is the caterer at an arena, `RENT A CENTER 110 W HUNTINGTON ST` is a shop on a street, `CASH APP*CHASE` is a person, `IKEA LIVE OAK` is a town.
- **What counts now.** The name has to be who was paid: not in the street address or town, not at a venue (or its caterer or ticket seller), not after a payment app, and not behind another business's name. A bank on its own street still counts (`CITIZENS B 1 CITIZENS BANK WAY`). Words after a one-word name must be one of that bank's branches, or its street (`CHASE SHARYLAND` counts, `CHASE TOWING` does not).
- **Both matchers follow the same rules:** the financial services one (`financial_services.py`) and the competition layers (`competition_layers.py`). In the dictionaries, `LIVE OAK` became `LIVE OAK BANK` and `LIVE OAK BANKING`, and an arena was added to American Bank's false positives.
- **On 1100, 2026.11** (138,780 personal accounts, same inputs before and after):
  - Accounts paying a bank or credit union: 28,462 (20.5%) to 17,418 (12.6%); dollars $28.3M to $26.9M. Many accounts with small amounts came out, so accounts fall far more than dollars.
  - Accounts with any competitor: 32,507 (23.4%) to 29,899 (21.5%).
  - Accounts using outside financial products: 69,872 (50.3%) to 68,207 (49.1%).
  - Local institutions: 3,009 account relationships to 418. Most were two arenas named after banks.
  - Accounts that paid a competitor now close 1.3 times as often as the rest; before, 1.0 (no difference). Branch closures against competitor reach: correlation 0.13 to 0.38, "weak association".
  - The ARS and ICS decks have two slides fewer each: one page of the institution list (165 institutions to 152), and the filed-balances slide that named an institution now too small to show.
- **Other clients checked on their merchant descriptions, not rebuilt:** 1776 loses a gas station counted as Chase (about $223K over five months); 1798 changes little; 1217 prints no merchant descriptions, so nothing changes.
- **Payments it now misses:** some heavily shortened branch names (`CHASE S BRDWY E BETERV`, about $22K over five months on 1776), H&R Block's Emerald Advance (16 accounts on 1100) and one Blue Cross payee.
- `tests/test_ti_bank_name_places.py` holds both matchers to one list of descriptions.
## 2026-12-04 — Transaction Intelligence: the closure rate by account age is per year

Summary: The closure table by account age named the oldest accounts as the most likely to close. It compared age bands of different lengths as if they were the same. It now shows closures a year, and new accounts close most. **The "Closure hazard" column, its headline and the stress counts change.**

- **What was wrong.** Each row was the share of accounts that closed inside a band, and the bands run from six months to five years. A five-year band holds more closures than a six-month one however safe its accounts are. Accounts still open inside a band were also left out, while those that closed in it were counted.
- **Now:** closures in the band for every 100 account-years lived in it. An account still inside a band counts for the time it has had. The columns are Tenure, Account-years, Closed in band, Closed a year. A band needs 50 account-years to be named the highest (it was 50 accounts).
- **On 1100, 2026.11:**

  | Age | Share closed in the band (before) | Closed a year (now) |
  |---|---|---|
  | 0-6 months | 4.8% | 9.7% |
  | 6-12 months | 4.0% | 7.9% |
  | 1-2 years | 6.2% | 6.2% |
  | 2-3 years | 4.8% | 4.7% |
  | 3-5 years | 8.7% | 4.1% |
  | 5-10 years | 20.8% | 3.4% |

- **The stress count used the same table, from the wrong accounts.** One of its conditions is being in the age band that closes most. With card data it read that band from the book's table (5-10 years on 1100); on the ODD alone it read open accounts only, where nothing has closed, so it named one of the youngest bands whatever the client. Both now use the whole book.
  - 1100, accounts under two or more stresses, with card data: 50,980 (26.6%) to 12,451 (6.5%). This was measured together with the bank matching fix of the same date, which also lowers it.
  - On the ODD alone: 24,225, unchanged. The band it named happened to be the right one for this client; it may not be for another.
- Tests in `test_ti_conditions.py`, `test_ti_stressors.py` and `test_ti_attrition_slides.py`.
## 2026-12-03 — ILS pre-go-live: Reg E codes optional, and the fee box says OD (`build/ils_pipeline/pre_go_live/codes.py`, `run.py`, `scripts/ils_runs.py`, `scripts/sheila_hub_ils.py`)

Summary: a pre-go-live build no longer needs a Reg E opted-in value, and a Reg E code the extract does not carry is a warning, not a stop. The card's single fee box is now "Current OD (paid) fee $".

James, 2026-11-11: 1842 has no Reg E yet (its Reg-E column holds only D), and the build stopped on "rege_opt_in: ['Y'] not among ... ['D']". Reg E counts for such a client are 0. Missing open-status and OD-status codes still stop the run. The fee box only ever fed the OD fee into the decline scenarios, so "NSF/OD" misled where the OD and NSF fees differ; a blank box already fell back to the OD fee under Deck inputs, and the placeholder now says so. The NSF fee is not used in any calculation.
## 2026-12-04 — Transaction Intelligence: deposits and ICS worked out faster, the same figures

Summary: Transaction Intelligence builds for large clients finish sooner, mostly in the deposits and ICS steps. No figure, slide or chart changes.

- **Checked on 1100** (63.4M card rows, about 8M deposits), full build before and after on one PC: all 1,130 metrics identical to the last digit, every warning identical, every slide of the three decks identical (312: text, tables, positions, pictures), 0 FAIL.
- **Time on that PC:** deposits 279 to 130 s, ICS accounts 76 to 9 s, build and deck check 22.9 to 16.8 min. Part of the total is not this change: the earlier build read the ODD extract again (83 s against 29 s), and the PC's speed varies between runs. **Not yet timed on a slower PC**, where 1100 took 38.2 min on 2026-12-03.
- **What changed:**
  - Deposits: each account id is its place in the ids' sort order while the file is sorted and grouped (`core/deposits/coded.py`), and each per-account answer (rhythm, milestones, streams, income shape) is kept while the same file is asked about again. The milestones alone were worked out five times.
  - ICS accounts: the comparison looks each account's values up directly instead of through a pandas lookup per question.
  - `financial_services.normalize_core` keeps room for every distinct text of the largest client. It had room for 1.05M and 1100 has about 1.5M, so each pass pushed out the answers the next one needed. About 60 MB more memory.
  - The bank and credit union list is read once, not twice; a merchant key is sorted into its keyword bucket once, not in every section; the layers' active accounts a month are marked, not sorted.
  - The client's ICS lists are picked by name before the share is asked about them; it was asked about every client's list.
- `tests/test_ti_account_numbers.py` checks the replacements against the old way or the plain count. The ICS comparison as a whole is checked by its existing tests and the 1100 build.
## 2026-12-04 — Transaction Intelligence: a client's files are read the same on every PC

Summary: A Transaction Intelligence build on one PC could count every account that was never mailed as a mailed non-responder. Blanks in the ODD are now read the same on every PC, and a build stops if a PC's Python has other libraries than the ones Sheila ships. **Rebuild 1100's 2026.11 Transaction Intelligence decks of 2026-12-03: their responder comparisons are wrong.**

- **What was wrong.** 1100's 2026.11 decks, built on a second PC, had 171,459 mailed non-responders and no unmailed account; the same files on another PC give 24,524 and 146,935. 65 figures differed, and the deck check passed (0 FAIL).
- **Why.** The ODD holds a NUL character where a blank belongs (77.5 million of them). The released pandas reads a lone NUL as blank; that build kept it as a value, so every account had a "mailing". The same build also blanked transaction field 9, which is `0429` on every row sampled from the files. Both point to another pandas on that PC; its version was not in the log, so this is **not confirmed**.
- `ti/odd.py` takes the NUL characters out before the csv is parsed. On 1100 the frame is identical to the one the released pandas gave before (335,048 rows, 403 columns).
- A saved ODD extract or saved month made by another pandas is read again from the share, not reused. A saved month whose field is not held as text is read again too: the loader used to blank that field without saying so.
- `ti/libraries.py`: the build log names the Python, pandas, numpy and pyarrow in use, and the build stops, saying which and where, when one is not the version in `requirements.txt`.
- Build steps no longer see libraries a person installed for themselves (`PYTHONNOUSERSITE`, `scripts/build_month.py`); Python puts those before the ones Sheila ships.
- `tests/test_ti_same_read_everywhere.py`.

## 2026-12-03 — Transaction Intelligence: faster builds, the same figures

Summary: Transaction Intelligence builds run faster and use less memory, and a rebuild no longer copies the ODD extract from the share when it has not changed. No figure, slide or chart changes.

- **Checked figure for figure** on 1217 and 1776, each built before and after from the same local copy of its inputs, with nothing saved on the PC and again with its months saved: every one of 33,102 (1217) and 65,322 (1776) pack values, every warning, and every slide of the six decks (text, notes, positions and chart image bytes) identical. Every new deck validates 0 FAIL.
- **Time:** with months saved, 1217 2.6 to 2.3 min and 1776 6.4 to 5.8 min (about 10%); built from local inputs, so the share's speed is not in these. The larger savings grow with a client's rows and branches, so 1100 (63M rows) gains more than these two show; it was not timed.
- **What changed:**
  - `lens.family_table` (accounts, transactions and dollars per branch, product and swipe tier) reads the card rows once instead of once per value. Each value's dollars are still the sum of the same numbers in the same order.
  - The months with transaction rows (`ti_build._months_present`) are found without one string per row (about 3.7 GB for 1100).
  - `compat.code_values` keeps the loader's sorted codes as they are instead of re-sorting the text; the by-lens tables of card behavior, merchants and interchange look an account up once per account, not once per row (`compat.codes_in`, `n_distinct`).
  - The mailer detail sums each month's swipes and spend once, not once per tier; `subsets.norm` cleans each distinct value once (only for a text column with few values); the stressor names are built without a Series per account.
  - Attrition & Retention counts every behavior and group as four matrix products (`attrition_behaviors._counts`), whole counts held exactly.
  - `financial_services.normalize_core` keeps its answer for a text it has seen, so the financial services, competition and layers passes no longer redo it.
  - **The ODD extract as read is kept on the PC** (`odd_parquet/<id>/` in the TI cache, inside its 3 GB and 21-day limits) while the zip on the share is unchanged, so a rebuild neither copies the zip again nor parses it. A copy is kept only when reading it back gives the identical frame (names, types, missing cells, and the type of every text cell); otherwise the build says so and reads the zip as before.
- **Not done:** the per-account `map` calls in the mailing code (about 5 s, and matching their missing-value handling exactly would cost more than it saves), and charts drawn once for both lenses (each redraw feeds the next layout step).
- `tests/test_ti_speedups.py` runs each old way beside its replacement.

## 2026-12-03 — Transaction Intelligence: the deck says what it was built without, and Sheila counts the months the build reads

Summary: The agenda slide of each Transaction Intelligence and Attrition & Retention deck now has one line naming any month or file that was missing. Sheila's count of transaction months on hand now matches what the build reads; 15 clients showed too few.

- **The deck states the gaps** (`completeness.deck_note`, pack key `input_gaps_note`, `build_ti_gen.state_gaps`): for example "Card transactions cover 11 of the 12 months from Nov 2025 to Oct 2026; not available: Oct 2026." Slides say "last 12 months", which read as complete for the 78 of 81 clients short a month. A build with nothing missing has no line. No figure changes.
- **Sheila's check before a build** (`ars_launcher.txn_months_on_hand`) counted from file names alone, so months the build now reads showed as missing: 1632 and 1780 showed none on hand and have 11 and 10. It uses the build's own rules (`txn_stage.months_on_hand`), opening a file only when its name does not say what it is, once per session. Compared for all 82 clients: the same months as the build reads for every one.
- `tests/test_ti_txn_recognize.py`.

## 2026-12-03 — Transaction Intelligence: a separate Attrition & Retention deck

Summary: The Transaction Intelligence build now also makes an Attrition & Retention deck: what is closing, what comes before closing, who is fading, and how much warning there is. The attrition slides moved into it, so the Transaction Intelligence decks no longer have an Attrition section.

- **The deck** (`<id>-<period>-TI-ANR-<Client> Attrition & Retention.pptx`): four chapters, drawn from the same figures in the same build (`ti/chapters/retention_deck.py`, `cut.RETENTION`). It covers the whole book, so there is one, not one per lens. The launcher needs no change: it already validates and files every TI deck the build makes.
- **Moved, never copied**: the Attrition chapter's slides and the Competition layers' "Competition and attrition". Their figures are computed where they were. No slide is in two decks (tested).
- **Eight new slides** (`ti/deck/retention_slides.py`): closures by month, what comes before closing, what the accounts that stay have in common, before closing by account type and by ARS group, account health by group, what comes before fading, and branches closing against fading. Each rate has its count beside it. The wording is association, never cause.
- **An unusual month** is named and shown with and without. A finding that depends on that month is never a headline.
- **Corrections to moved slides**:
  - "Attrition by branch" no longer lists groups the outcome itself defines ("Closed accounts 208.6%", "Still open 0.0%", "Recently inactive", "Declining").
  - "Where closures cluster" makes room for its whole table; the band named in the headline could be among the rows not shown.
  - "Competition and attrition" leaves out our own matching buckets ("Card-issuing banks (review)", "Unresolved") and says "paid a competitor", not "exposed".
  - "How much warning do we get" has no tile for a first-year account's one-month age band.
  - "Accounts under several stresses" no longer calls a condition unavailable when the ODD side counts it.
- **A client the files give no attrition figures for** gets no such deck, and the log says why. A chart that fails in it still stops the build.
- `ti/slides.json`: the Attrition chapter is replaced by the four chapters. The slide ledger lists them.
- `tests/test_ti_retention_deck.py`.

## 2026-12-03 — Transaction Intelligence: every account behavior joined to closing and fading

Summary: Transaction Intelligence now works out, for every account, which behaviors came before it closed or started fading. The figures and an account list are in the build's output. No slide changes yet.

- **One account table** (`ti/transaction_intelligence/attrition_behaviors.py`): one row per ODD account, holding the competitors it pays, the outside products it pays for, its card use, merchants, deposits and account facts, and both outcomes. Nothing is classified again: it reads the rows the other sections already matched.
- **Figures** (`anr_*`): accounts open six months before the window end; behaviors read before that date; closures read after it; health read at the window end. Each behavior is compared across personal, business, responders, mailed non-responders, not mailed, and ICS.
- **Rules**: no rate under 50 accounts and no ratio under 10 closures on either side. The overdraft limit is read three months early. Groups are as of the split. A closing month 1.75 times the median is shown with and without.
- **Account list**: `attrition_accounts.csv` with the build's other lists.
- The section runs after the Competition layers and adds seconds to a build. It says in the log when a source is missing or too short.
- `tests/test_ti_attrition_behaviors.py`.

## 2026-12-03 — Transaction Intelligence: shared work is done once, and the two decks are drawn together

Summary: Transaction Intelligence builds are several times faster and use less memory. One kind of figure can change: when a card description fits two banks equally well, the same one is now named every time.

- **Codes inside the sections** (`ti/compat.py`: `code_values`, `plain`, `distinct`, `counts_of`, `months_of`, `month_starts`): the card file's accounts, merchants and types stay codes through every transaction section. They were turned back into text, over every row, in most of them.
- **One answer per distinct description** (`financial_services.classify_rows`, `competition.name_rows`, `competition_layers.classify_cards`): a description is matched once, not once per row or per pass. The personal and business competition passes share the answers. A word test skips the patterns a text cannot match.
- **Deposit streams and income shape** (`ti/core/deposits/streams.py`) are worked out once per file. They were asked for eight times.
- **The ARS and ICS decks are drawn side by side** (`ti_build.build_decks`), each in its own process with its own chart folder (`art/ars`, `art/ics`). A chart that fails in either still stops the build with its reason.
- **Deliberate change: a tie between two banks.** When two registered banks fit a description equally well and sit equally far away, the old code took whichever came first in a set, which could change from one run to the next. It now takes the lower registration id, every run. The figures behind the name do not change.
- **Less held at once.** The matched competitor rows are let go after their last reader, and the card rows after the Deposits chapter. Deposit timing works through the accounts in parts. The merchant and PIN/signature sections copy only the columns they read. Account groups that are the same rows share one table. No figure changes.
- `tests/test_ti_compute_once.py`, `tests/test_ti_daily_deposits.py`.

## 2026-12-03 — Transaction Intelligence: "What is spent after a deposit" draws again

Summary: Transaction Intelligence decks can be filed again. A client with a deposits file no longer stops the build, and two slides no longer fail the deck check.

- `ti/deck/deposit_slides.py` handed the chart the slide's navy (0-255) where a chart takes a hex color. The chart failed, and a failed chart stops the deck. It now uses the chart's own navy. No figure changes.
- The same slide's date range, "1 Dec 25 to 31 Oct 26", was read by the validator as a change from 25 to 31, which failed the deck. Dates on the deposits slides now read "Dec 1, 2025".
- "Every institution paid" (`ti/deck/txn_layers.py`) put 15 institutions on a page, and the table ended under the logo. Every page that held 15 failed the deck, so no deck with one could go to Outputs. A page now holds 14.
- `tests/test_ti_daily_deposits.py` draws the real charts from the slides. `tests/test_ti_competition_layers_slides.py` checks a full page against the logo.

## 2026-12-02 — Transaction Intelligence: each month's file is read once and kept small

Summary: A Transaction Intelligence build reads each month's transaction file once, the first time it sees it. Later builds load the months already read in seconds instead of minutes. No figure changes.

- **Codes, not text** (`ti/transaction_intelligence/loader.py`): account, merchant, type and the other repeated fields are kept as codes from the moment a file is read. Dates, amounts and merchant keys are worked out once per distinct text, not once per row. Categories run in text order, so a grouping lists them as text did.
- **The raw text is not kept** (`ti/txn_stage.py`): a month is copied out, parsed, and the copy let go. The parsed copy holds the raw file's line count, so a short read is still caught without it. A short read is never kept, and its raw file stays.
- **The first read of a client copies six months at once** (`txn_stage._Ahead`), ahead of the one being parsed. One reader gets only part of what the share can give.
- Parsed months older than the window, and those an older loader wrote, are removed. A folder listing that comes back empty removes nothing.
- `compat.str_values` replaces `astype(str)` on the account and merchant columns in the sections (it was already used on the others, issue #161). A blank account still reads as "nan", as before.
- The parsed copies are re-made once (`CACHE_VERSION` 9).
- `tests/test_ti_txn_codes.py`, `tests/test_ti_txn_stage.py`.

## 2026-12-02 — Transaction Intelligence: every transaction file on hand is read, and read right

Summary: Transaction Intelligence now reads transaction files it used to skip or misread. Some clients' decks will show more months, more accounts, or larger purchases than before. Each build also names any month, deposits file or ODD extract it is missing.

Figures change for the clients named in the pull request. A survey of the 591 files on hand for 82 clients found:
- **80 files were skipped for their names** (15 clients). The name inside the zip had to say "tran", end in .txt or .csv and carry a date. `ti/txn_stage.py` now judges any other file by its own first line, which names the file type and the day it was made, as `scripts/land_txn_files.py` reads it; with no such line, by its rows. The other 15 skipped files are 13 account master files, one Excel file and one second copy of a month; the build log names them. A month sent twice under two names is read once.
- **Headers the loader did not know** (`loader._names_from_header`): "Date of Transaction", "Primary Account #", "ACCT NBR", "Transaction Amount (DDHI)" and others left the date or the account blank, and every row was dropped. The contract's first six columns are now taken by position when their header matches nothing. Eleven clients' newest accepted file had no usable row before.
- **Amounts of $1,000 or more written "1,390.83"** were read as blank and counted as $0. They are read as numbers.
- **Merchants in another column** (`loader.merchant_position`): where the merchant column holds a reference number or only a city, and the next column or Merchant ID holds the names, the names are read. Judged on the file's own card rows.
- **Deposits** (`ti/core/deposits/load.py`): the separator is read from the header line, not the extension. A tab-separated file named .csv parsed to nothing.
- **Gaps** (`ti/completeness.py`): a missing month, deposits file or matching ODD is in the pack as `input_gaps` and in the log as `INPUT GAP`. `ti_build.py --require-complete` stops on any of them before a figure is computed. It is off by default: 3 of 81 clients have all 12 months of the Nov 2025 to Oct 2026 window.
- The parsed copies are re-made once (`CACHE_VERSION` 8), so each client's next build reads its files again.
- `tests/test_ti_txn_recognize.py`, `tests/test_ti_deposits_input.py`.

## 2026-12-02 — CSM Sheila: picking a cycle sticks even while the list is refreshing (`scripts/ars_launcher_web.py`)

Summary: Choosing an earlier cycle from the menu at the top right of CSM Sheila now always switches to it. Before, if the client list happened to be refreshing at that moment, Sheila could jump straight back to the current month.

Daniel Wood, 2026-12-02: "I see the cycle toggle in top right of the app but it wont update when I select one in the dropdown." A list refresh takes seconds against the share. One that started before the pick finished after it and stored the old cycle's list over the new one, so the page went back to the old cycle and stayed there until the next refresh. A refresh now notes the cycle it started on and reads the list again if the cycle changed meanwhile. `tests/test_ars_launcher_web.py` pins it.

## 2026-12-01 — ILS Analysis deck: 50 slides is a goal, not a cap

Summary: An ILS Analysis deck longer than 50 slides is no longer flagged as an error. Fifty stays the goal; the build log and the Sheila card state the slide count against it.

- Aaron, 2026-12-01: "remove the 50-slide cap", "that's a goal but not realistic today". The cap (`config.MAX_SLIDES`, 2026-11-04) added every longer deck to the build's errors, so each such build said "1 section(s) reported an error" when no section had failed. The 1174 rebuild after the notebook parity work runs 82 slides.
- `config.SLIDE_GOAL` = 50 replaces it. A longer deck builds and delivers unchanged; `build.py` logs "The deck has N slides; the goal is 50 or fewer." and nothing more.
- `tests/test_ils_analysis.py`, `tests/test_ils_review_card.py`.

## 2026-12-01 — ILS Analysis deck: eligibility, branch, Reg E and debit-decline slides follow the analysts' notebook

Summary: The ILS Analysis deck's eligibility, branch, Reg E and debit-decline slides now count the same accounts the analysts' notebook counts, and each slide says which accounts those are. The deck gains the debit-decline slides, a POS and ATM by branch slide and a "Business Account Summary Details" divider. The branch-behaviour slides no longer set a branch aside for being large.

A comparison of one client's deck with the analysts' delivered deck for the same pull found the account slides counting different populations. Each change below matches the analysis notebook (`ILS Analysis - Python Script.ipynb`) or its helper `debit_decline_file.py`, not the delivered deck's labels. Every slide states its population on its face and in its notes.
- **Eligibility tables** (`r_accounts.eligibility_tables`, the notebook's `199_OD_BETA` / `201_HU_BETA`):
  - a blank 33- or 365-day deposit counts as $0 in the medians, as the notebook fills the extract's numeric columns with 0 before any table;
  - a Pay Rate column (paid items over items presented, `PD_365 / items365`);
  - the segment table's Reg E Opt In counts every opted-in account, not only those that can overdraft;
  - the notebook's `REGE_OUT` is opted in AND cannot overdraft. The delivered deck heads it "Reg E Opt Out"; here it reads "Opted In, Cannot Overdraft";
  - the median 33- and 365-day deposit and pay rate columns;
  - medians round half up at the cent, as the analysts' Excel tables do.
- **Debit declines** join the default sections:
  - the personal segmentation follows `debit_decline_file.py`: accounts that can overdraft, updated in 365 days, Reg E D or N, any status; its deposit averages are over accounts with a deposit;
  - the business segmentation is gone; the analysts build none;
  - the limit-band tables (`230_Rege_Lim`) gain a Scored column and stop at the matrix maximum, and an account with no limit is no longer counted as Zero Score;
  - business bands run on past 2,500 (2501-3000, 3001-3500, 3500+) through a new `DECLINE_LIMIT_BANDS`; `SCORE_BANDS`, which the Scoring Summary's limit profile also reads, is unchanged.
- **Branch summary** (`r_accounts.branch_report`, the notebook's `300_branch_report` and `TS_b_px`):
  - branches with 100 or more open accounts, every one of them, where a floor of 0.14% of accounts had let a small digital branch rank first;
  - the top-ten tables show NSF/OD users of every account status, from the notices of the 365 days to the newest notice, under an "NSF/OD Users" heading. They had shown open active accounts headed "Accounts";
  - Reg E opt-in is over all open accounts;
  - accounts opened in 365 days count every status, and the new-account opt-in is the notebook's `REGE_NEW_90`; the bars and points are labelled.
- **New section `branch_atm`:** the notebook's `107_rank_atm` / `126_br_pos_atm`, the POS and ATM share of NSF/OD items against Reg E opt-in, with the top ten.
- **Reg E:**
  - by year opened counts every account of the type, closed and charged-off included (`112_REG2`), in the notebook's year bands;
  - the election table (`111_REGE`, open active accounts) shows every column: % Can OD, collected fees, users, heavy users and their fees;
  - the notebook's ribbon of items and declines by election, every status, sits beneath it.
- **Branch classification** (`ils_data.classify_branches`):
  - a code is no longer set aside as back-office for holding more than 20% of open accounts: on one client that held out its largest real branch from the branch-behaviour slides while the rankings kept it;
  - a code is back-office by its name, or by holding open accounts with none opened in 365 days; the rule is skipped when the extract has no open dates.
- **Fees per user** on the branch overview now uses the deck's user definition (an NSF/OD item in 365 days). The card names its user count, and the subtitle names the back-office codes held out.
- **Business divider:** a fifth agenda part, "Business Account Summary Details", opens the business Scoring Summary, as the analysts' divider does. The pullback slide moves ahead of it, so the part holds business slides only.
- `tests/test_ils_accounts_notebook.py`; `tests/test_ils_analysis.py` updated for the fifth part and the Scored column.
## 2026-12-01 — ILS Analysis Scoring Summary: the analysis notebook's predictors, bands and sample; four notes worded from their figures

Summary: The ILS Analysis deck's Scoring Summary now matches the analysis team's notebook. It adds a Windfall Ratio slide for personal and business accounts and puts the predictors in the notebook's order. Deposit counts use the notebook's bands, and the ILS Limit chart keeps its empty bands. The notices-by-matrix-position heat map uses the same window and sample as the notebook. The limit histogram counts the same accounts as its table. Four speaker notes and one title now state what their figures show. The rate shown, % Fatal Notices, is unchanged.

- **Windfall Ratio is back as a predictor slide**, the hand-built deck's personal and business Windfall slides. It was held out on 2026-11-04 because the matrix trends are shown On / Off only; this slide uses the notebook's "Analysis 2" ratio at each notice, not the trend.
  - Formula (cell 111): 33-day deposits over the average of the 66-, 99- and 124-day deposit totals, blanks read as $0, in the bands 0-0.1 to 5+.
  - A notice with no deposit history has no ratio, so it is left out of the table, as the notebook leaves it out.
  - The ZTrend loader reads only two of the four deposit totals, so `scoring_summary.deposit_history` reads the four columns from the ZTrend file once per build.
  - On the client it was checked against, notices, collected fees and losses match the hand-built tables band by band.
- **Order:** Days On Book, 33 Day Deposits, 33 Day Deposit Count, ILS Limit, Days OD, Windfall Ratio (notebook cell 116). ILS Limit used to come after Days OD.
- **33 Day Deposit Count** uses the notebook's `dept33_cut`: 0, 1, 2-5, 6-10, then steps of five to 36-40, then 41+. It replaces twelve bands of our own, one of which straddled two of the notebook's.
- **The ILS Limit chart keeps its empty bands** up to the band holding the matrix maximum, as the notebook's chart does. The table still lists only bands with notices, and the speaker notes name the empty bands.
- **The dashed average line** on every predictor slide is now every notice in the window, the notebook's one rate. Windfall Ratio's line had read lower than the other slides' because it left out the notices with no ratio.
- **Notices by matrix position:**
  - It now reads the predictor slides' window and population (`scoring_summary.scoring_notices`). It had used the as-of date minus 60 days, a window three days off.
  - It counts the notebook's sample: 10,000, 20,000, 50,000 or 100,000 notices by population, seed 9001. That reproduces the hand-built figure's row totals exactly. The note had said the hand-built figure sampled 100,000.
  - The age rows cut at 3,650 days, as the notebook's do. The top row was labelled "10+ Yrs" but held 9 years and over; the band below it now reads "3-10 Yrs".
  - The "how to read it" line was a constant; it now names the cell with the most notices from the grid. The dollar axis labels no longer render as mathtext.
- **Limit distribution:** the histogram now counts open active accounts that can overdraft, the population of the limit band profile table beside it. It had no CanOverdraft filter and counted more accounts than its own table.
- **Limit band profile:** a blank 33-day deposit count, 33-day deposit amount or 365-day deposit amount counts as no deposits, as the notebook reads it. This reproduces the hand-built medians.
- **Speaker notes and a title now worded from their figures** (`analysis_slides.yoy_say_first`, `story_slides.*_say_first`):
  - Year over year said "fees are higher than a year ago" over a fall in fees. It now follows the +/-2% band: almost flat, up with the figures, or "did not increase" with the figures.
  - The NSF share title stated one month's share as if it were the year's. It now states the last 12 complete months' share.
  - The charge-offs note said "a small share" over a ratio near one in four. It now states the ratio.
  - The limit-changes note said "many accounts have already moved" under a title of a few percent. It now states the count and the share.
  - The heavy-user note says "most" only when the group holds more than half of the fees.
- **Charts:** `charts.predictor_bubble` draws a band with no notices as a tick with no bubble or label.
- `tests/test_ils_scoring_parity.py` covers all of the above, synthetic data only. Each speaker-note test builds the slide and fails if its sentence contradicts the figures. `tests/test_ils_analysis.py` pins the new predictor order.
## 2026-12-01 — ILS Analysis decks: the fee slides follow the analysis notebook

Summary: The ILS Analysis fee slides now count the way the analysts' notebook does: fees per business day, the 30-day line over notice days with every day drawn whole, the full paid vs. returned table with a Total row, halves rounded up, and the exception items over the year back from the newest notice. The paid vs. returned note now states the slide's own returned shares.

- Checked against the analysts' official deck for one client on the same pull (Aaron, 2026-12-01), and their notebook (`ILS Analysis - Python Script.ipynb`) and `paid_returned_files.py`.
- **Collected fee trending.** The table is the notebook's `198_NEWTS_BETA`, built once (`r_fees.monthly_rows`) and read by the fee-trending and not-repaid slides alike: OD accounts, collected fees, Biz Days (the dates in the month with notices), Fees / Biz Day in cents, pay rate and Ineligible. Fees per day had divided by calendar days, which read about 40% low. The 30-day line is the notebook's `01_TS_FEES`: an exponentially weighted moving average (span 30, `adjust=False`) over the dates that have notices, its first 38 left out as warm-up; it had been a rolling mean over calendar days with weekends filled with zero, about 30% low. The axis reaches the highest day, so no spike is cut off. The year-on-year line is per business day too.
- **Paid vs. returned.** All 14 columns of the analysis team's table and a Total row (the account types summed, its shares recomputed from the sums), above the bars. The subtitle no longer says "open and active" accounts: the table counts every account status's items, as theirs does. ZTrend money columns are summed in float64 at the cent (the loader keeps them as float32, which drifted a returned-item total by $1-2).
- **Its spoken line was a constant** ("about a quarter of the fee dollars come from returned items") over a slide whose returned shares were far lower. It is now worded from the returned fee shares (`r_fees.paid_vs_returned_words`), as is the reading note beside the bars; `tests/test_ils_fees.py` builds the slide on two synthetic books and fails when the note states a share the table does not.
- **Rounding.** Fee slide figures round halves up, as the analysts' Excel output does (an exact 0.125% reads 0.13%, not 0.12%; Fees / Biz Day shows its cents). The KPI rollup's figures use the same rule.
- **Percent not repaid.** The chart's axis is set from the highest day, not the 99th percentile, so a spike is drawn whole. The trend line is unchanged.
- **Trends in exception items.** The window is the notebook's treemap window, the 365 days back from the newest notice in ZTrend with both ends included (it was 365 days to the data as-of date, first day excluded, a few days later than the notices run), accounts split by IsPersonal, and counts labelled as the notebook's (thousands rounded to a whole K). The slide and its notes state the window; the notes name ZTrend as the source and say the DBIC is not used. The DBIC channel slide's medians follow the same window.
- `tests/test_ils_fees.py` (new, synthetic data); `tests/test_ils_analysis.py::test_channel_medians_are_per_channel_over_the_year` moved to the new window.
- **About this data** no longer says the DBIC feeds exception items by channel (they come from ZTrend now); its ZTrend row says what the notices feed, and the DBIC footnote names the 365 days to the newest notice. The ZTrend loader reads `deptotal99` and `deptotal124` too, so the Windfall Ratio predictor takes them from the loaded frame instead of reading the file a second time.
## 2026-12-01 — ILS analysis deck: the financial institution profile (the analysts' slide 28)

Summary: The ILS analysis deck can now carry the institution profile slide the analysts' decks have (headquarters, assets, branches, regulator, Fed district, core, ILS go-live, version and contract dates), read from a FedFis export someone with warehouse access saves once for every client. Without that file the slide is left out and the Data Notes page says why.

- Aaron, 2026-12-01: "I believe slide 28 comes from FedFis." It does: the analysts' `FinancialInstitution` class reads FED_FIS joined to CLIENT_SETUP from the analytics warehouse into a `fi_data.csv` that stays in the analyst's own working folder, so it never reaches the data pull and the warehouse is not reachable from here.
- `sql/ils_fi_profile_all_clients.sql` is that SELECT for every client (the one-client WHERE taken off; the two account counts grouped by client). A person runs it and saves the result as `Inputs\ILS FI Profile\fi_profile <YYYY-MM-DD>.csv`; the newest file wins (`rpe_env` kind "ILS FI profile", not scanned by the watch).
- `ils_review/fi_profile.py` reads the client's row and draws the slide after About this data. Nothing is typed in from a delivered deck: a blank cell reads "not in the profile", and the active DDA count is labelled as the warehouse's (status above 2, not deleted), since no count in the extracts reproduces it.
- `tests/test_ils_fi_profile.py`.
## 2026-12-01 — ILS Review decks: no "-REV-" in the file name

Summary: The ILS Review deck (the analysis with the prep slides merged in) is now named `<id>-<yyyy.mm>-ILS-<Client> ILS Review.pptx`, without the "-REV-" tag, like the ILS Analysis deck. A deck delivered under the old name is archived when it is rebuilt.

- Aaron, 2026-12-01: "drop the -REV- tag too", after the "-ANL-" tag came off the analysis deck the same morning. `ils_job.TITLES` gives the review deck an empty tag and `LEGACY_TAGS` keeps "REV", so `deck_glob` (by title) still finds an older deck and `deliver` archives it when its replacement lands. No "-REV-" deck was in any CSM's Outputs when this shipped. The PGL and KO names are unchanged.
- `tests/test_ils_review_card.py`: the with-prep test archives a "-REV-" deck; the title glob finds the review deck and never the analysis, PGL or prep deck beside it.

## 2026-12-01 — ILS Analysis decks: no "-ANL-" in the file name

Summary: The ILS Analysis deck Sheila puts in Outputs is now named `<id>-<yyyy.mm>-ILS-<Client> ILS Analysis.pptx`, without the "-ANL-" tag. A deck already delivered under the old name is archived when it is rebuilt.

- Aaron, 2026-12-01: "Drop the -ANL- section." The tag was added with the ILS Review card (2026-11-24) to match the PGL and KO decks; the title already says what the deck is. `ils_job.deck_name` builds every ILS deck's name and `ils_job.deck_glob` finds them, matching the analysis deck by its title, so a deck named "-ILS-ANL-" before today is still found by the card. `deliver` archives an "-ANL-" deck of the same period when its replacement lands, rather than leaving both. The PGL, KO and REV (with prep slides) names are unchanged.
- `tests/test_ils_review_card.py::test_the_analysis_deck_carries_no_tag_and_replaces_one_named_with_the_old_anl_tag`.

## 2026-11-30 — Excluded Accounts: the Code column fits long product codes

Summary: The Excluded Accounts table's Code column now widens to fit long product codes, taking the room from the product names, so a deck with nine-digit codes no longer fails the gate.

- One client's November rebuild stopped at the gate: two nine-digit product codes were wider at 16 pt than the
  Code column's fixed 1.07" share, and a code cannot wrap. `excluded_accounts_slide._col_widths` now gives Code
  and Accounts their fixed share or their widest cell, whichever is more, and the product name the rest; row
  heights are measured at those widths, so the table still stops above the note. Short codes keep the old layout.
- `tests/test_account_population.py::test_long_product_codes_widen_their_column_rather_than_break`.

### 2026-11-30 — ILS Scoring Summary: % Fatal Notices, not a default rate (`build/ils_analysis/ils_review/scoring_summary.py`)

Summary: The Scoring Summary slides in the ILS analysis deck now show % Fatal Notices, the same measure as the not-repaid slides and the R scripts, in place of a "Default Rate". The old figure counted every notice a charged-off account had after its last positive balance and ran four to ten times the fatal notice rate. The new one counts each charged-off account once.

Aaron, 2026-11-30:
- "For the ILS decks, you're showing default rate, is that the fatal notice % from the R scripts? If so, keep the Fatal Notice language."
- "fatal notice rate tops out at 2% at the highest limits. we would expect lower limits to have higher fatal notice rates because those accounts have more risk."
- "yes, switch it to % Fatal Notices."

**What it was.**
- **The rule:** on the default basis (`default_basis="notebook"`), each band's rate was the analysis notebook's `CURE` flag: every notice on a charged-off account dated on or after the account's last positive date. One account could count several times.
- **What it reproduced:** Tim Barrett's 1245 tables, band for band (2026-11-13).
- **Why it was wrong:** it was not a fatal notice rate. On 1174 it read 4.98% in the 2,000+ personal band against 0.44% fatal, and 7.43% across all personal notices against 1.17%.

**What it is now.**
- **The measure:** fatal notices over all notices in the band. A fatal notice is a charged-off account's ONE notice nearest its last positive date: the R scripts' `FATAL2`, the flag the not-repaid slides already use.
- **The labels:** the table column, the chart title and axis, the speaker notes and the Data Notes slide all say "% Fatal Notices".
- **Unchanged:** the window (425 to 60 days before the newest notice), the population (limit at or under the matrix maximum) and the losses. Losses were already the account's charge-off amount once, on its fatal notice.
- **Checked against 1174:** the fatal rate falls as the limit rises, as expected. Personal runs 4.66% at 1–50 and 2.22% at 501–750, down to 0.44% at 2,000+. Business runs 2.45% at 501–750, down to 0.31% at 2,000+.
- **The other bases:** the 40-day fit (`--default-basis deck`) and the README rule (`--default-basis readme`) keep their repayment-day default and the "Default Rate" label.
- **The figure sidecar** now carries `rate_label`, `rate_pct` and `avg_rate_pct`.

**Tests:** `tests/test_ils_analysis.py`.
- A charged-off account with two notices after its last positive date counts once, giving 25% of four notices where CURE read 50%.
- The other bases keep their label.

### 2026-11-30 — Take Rate by Branch: a column for every month of the window (`build/ars_pipeline/metrics_gen.py`, `validation/validate_deck.py`)

Summary: The Take Rate by Branch tables in the ARS appendix left out the first month of their 12-month window. Each branch's monthly figures added up to less than its Cards total, on every ARS deck. The table now has a column for every month, the months add up to the Cards, and the deck check fails a table whose months don't.

Aaron, 2026-11-30: "Look at that take rate chart logic, and other similar charts, and make the necessary corrections."

**The defect.**
- **Where it came from:** the take-rate cohort is the ARS-eligible personal accounts opened in the 12 months from J25 to J26. The month columns were `smonths[-11:]`, the extract's last eleven activity months, a count written for a pull whose table ran Aug25..Jun26. The cohort's first month had no column.
- **How it showed:** on 1075's 2026.11 appendix the columns ran Dec to Oct under a "Nov 2025 – Oct 2026" heading. The Total's months came to 6,383 against 6,755 cards, and November's 372 were nowhere on the page.
- **Scope:** every ARS deck in Outputs carries it: 21 of the 45 decks for 2026.11 (each one with an ARS section) and 26 of the 50 for 2026.10 (the 2026.10 decks on the old "12-Month Take Rate by Branch" slide). The same series feeds Live Review's take-rate table, which had the same gap.

**The fix.**
- **The columns:** `metrics_gen` now takes them from the cohort's own window, one per calendar month from J25 to J26 (`take_window` records it). A window longer than 12 months labels each column with its year.
- **Each count:** each account's opening month is read once.
- **A guard:** the build log says so if the columns ever fail to add to `take_new_cards`.
- **The appendix notes** now say the columns are the month each account was opened and that each row's months add to its Cards.

**The check.** `validate_deck.take_month_sum_findings` FAILs a branch-detail table (shape "Branch Detail Table") whose month columns do not add to its Cards column, row by row, Total included. The template shells' old "12-Month Take Rate by Branch" slide carries dummy figures and is dropped by every build, so it is not read.

**Other similar charts.**
- **Correct already, so unchanged:**
  - the other branch tables in the appendix, Reg E Opt-In and Reg E New Accounts, have no month columns;
  - the Transaction Intelligence take-rate matrix already uses 12 trailing months (`trailing(anchor, 12)`);
  - the remaining `smonths[-n:]` reads are activity windows (swipes, spend), where the latest n months is what is meant.
- **Table width:** a 12th column fits under the width rule merged earlier today (#213).

**Checked.**
- Client 1075's extract now gives 12 columns, Nov to Oct, adding to 6,755 cards, with every branch row reconciling.
- Tests: `tests/test_metrics_gen.py` (the columns cover the window and add up on the synthetic ODD), `tests/test_take_month_sum.py` (the gate check).
- The full suite passes, and `qa_all.py` passes with 0 drifts.

Decks already in Outputs change only on rebuild.

### 2026-11-30 — The branch appendix tables stay on the slide (`build/ars_pipeline/branch_appendix_slides.py`)

Summary: The Take Rate by Branch appendix table could run past the slide's right edge when a branch has a long name. Client 1075's November deck was held back for it. The table now always fits inside the slide's margins: the figure columns narrow to fit, and every figure keeps room in its column.

1075, 2026.11: the build stopped at 3 FAIL, "runs off the slide (right=13.47")" on Appendix: Take Rate by Branch (1-3 of 3).
- **Why it ran off:** "Online Account Opening", a branch name the ODD now resolves, took the first column to 2.05". The eleven month columns and Cards, Elig and Take% each got a fixed 0.78". The table came to 12.97" wide, starting at 0.50", on a 13.33" slide.
- **The fix:** `_widths` now caps every branch-detail table at the slide less its 0.5" margins (`_MAX_W`, 12.33").
  - When the fixed widths don't fit, the figure columns share what is left, never narrower than their own widest header or value plus margins.
  - If even that is not enough, the branch column takes what is left, its longest names wrap, and the build log says so.
  - A table that already fitted keeps its widths.
- **Result:** Client 1075's month columns are 0.73", and the table ends at 12.83".
- **Tests:** `tests/test_branch_appendix_slides.py` covers 11 and 12 months with long branch names inside the margins, with every figure fitting its column. A fitting table is unchanged.

### 2026-11-30 — The gate sees a table grown by short rows and empty cells; Excluded Accounts' table fits at 16 pt (`validation/validate_deck.py`, `build/ars_pipeline/excluded_accounts_slide.py`)

Summary: The deck check that catches a table running into the shape below it now also counts rows set shorter than one line of their text and empty cells, which PowerPoint draws at the deck's default size. It found the Excluded Accounts table on client 1100's and client 1800's ARS decks overlapping the note under it; that table now names only as many products as fit, with the rest in "All other excluded products" and the Total unchanged.

`table_growth_overlap_findings` grew a row only when a cell's text WRAPPED. Two things it could not see, both found on client 1125's ILS matrix appendix (2026-11-25): rows set below one line of their own text (0.14" for 10 pt), and empty cells, which PowerPoint draws at their paragraph end mark's size or, with none, the deck's default text size (14 pt in every RPE deck), ignoring an empty run's size. A rebuild of that slide passed the gate at 0 FAIL while the render showed the last four overrides under the Trend Settings bar.

- Every row now counts at least one line of its tallest cell, and an empty cell counts at its end mark's size, else the presentation's default text size (`_default_text_pt`, `_empty_cell_pt`).
- Across the 103 decks in Outputs for 2026.10 and 2026.11 and the templates, this newly FAILs only ARS slide 6, Excluded Accounts, for 1100 and 1800 (both months): rendered, the "Total — excluded products" row sits on the "$0 average balance" note. A Transaction Intelligence table the first draft flagged (assuming 18 pt for empty cells) clears its slide number in the render and is not flagged.
- **Excluded Accounts, fixed in the same change.** Its table was built at 11 pt in 0.29" rows and `restyle_fonts` floors every run at 16 pt, so eight rows (five products, the rollup and the Total, one name wrapping) ran from 5.75" to about 6.29", over the note at 6.05". The table is now built at 16 pt, each row measured (`_row_heights`), and the number of products named drops until the rows fit above 5.95" (`_fitted_product_rows`); the others go into the "All other excluded products" row. Rebuilt from those two decks' own rows: three products named on each, the table ending at 5.44", 0 FAIL, and the render clear of the note.
- Tests: `tests/test_table_word_break.py` (empty cells with and without an end mark, rows set under one line), `tests/test_account_population.py` (seven long product names fit above the note at 16 pt, with the Total whole).

### 2026-11-28 — CSM Sheila as a Windows desktop app, beside the browser version (`scripts/sheila_app.py`, `scripts/launchers/CSM Sheila App.bat`)

Summary: Sheila can now run as a desktop app. Double-click "CSM Sheila App.bat" and she opens in a window of her own, with her own taskbar icon, no address bar or tabs, and no black window to keep open. Close the window and she stops, after finishing any build in progress. The browser version ("ARS Deck Builder GUI.bat") is unchanged, and both show the same Sheila.

Aaron, 2026-11-28: "Create a version of Sheila that will run as a desktop app. Maintain both the web version and the app version. This needs to run on Windows."

- **One Sheila, two windows.** `ars_launcher_web.py --app` starts the same 127.0.0.1 server, token, page and build queue, and shows the page in Microsoft Edge's app mode instead of a browser tab. Nothing about the page is forked, so every change reaches both versions.
- **Why Edge's app mode.** Edge and its WebView2 runtime are on every Windows 11 PC, so nothing is added to the shared Python runtime and no `-Runtime` release is needed. A native-window library would need pythonnet, which the runtime's Python 3.14 does not reliably support.
- **The window owns the app.** Edge runs on a profile of Sheila's own, `%LOCALAPPDATA%\RPE\sheila_app`, which remembers the window's size and place and stays out of the CSM's own browser. Edge keeps that profile's `lockfile` locked while a window is open (`sheila_app.window_open`), and the server stops when it is released. Deck builds and ILS runs in progress, queued ones included, finish first (`ars_launcher_web.busy`).
- **No console.** The `.bat` starts Sheila with `pythonw`; what she prints goes to `%LOCALAPPDATA%\RPE\sheila_app.log`.
- **Fallbacks.** With no Edge, or an Edge that shows no window, she opens in the default browser and keeps serving, as the web version does.
- **Release and docs.** The release copies the new `.bat` to CSM_Reporting with the others. The user guide says how to start the app. VERSION 2.6.
- **Tests.** `tests/test_sheila_app.py`. Also checked end to end against the real Edge (headless): the window was seen open, and closing Edge stopped the server.

### 2026-11-25 — ICS cohort table: right table, after ICS Revenue, no repeated column; peer slides balanced (`build/ics_pipeline/build_ics_gen.py`, `build/peer_slide.py`)

Summary: Three changes from Aaron's review of client 1539's November deck. The ICS cohort table now follows ICS Revenue. It no longer shows "Year 1" and "Program to Date" side by side with the same figures. The "How You Compare" peer slides spread their charts down the slide instead of leaving the lower half empty.

- **Wrong table (a bug).** The Results by Branch block reused the variable `_all` for its branch list, so by the time the cohort table was chosen `_all` meant "this sheet has branches", not "this sheet has every cohort". A sheet with only the newest-cohort window (Client 1539's: 9 cohorts, Nov'25 – Jul'26) was drawn as the program-year table, its newest nine months labelled "Year 1 (9 mo)" (the program's FIRST year) beside an identical "Program to Date". The branch list is now `_brs`; such a sheet gets "Program Results by Month Opened", the newest-cohort table, as intended.
- **One program year, one column.** A program whose every cohort fits one program year (a program in its first year) now shows one column, "Program to Date (N mo)"; Year 1 and Program to Date were the same numbers.
- **Order.** The cohort table (either title) now comes straight after ICS Revenue (Aaron: "move Program Results by Opening Year after ICS Revenue"); `build/slide_inventory.py` lists it there.
- **Peer slides.** The strip plot used only the height its strips needed (two strips filled the top half). The picture now runs the whole band down to the key; each strip keeps its size in the middle of its own slot, each rank and sentence sits beside its strip, and a one-strip slide centers its strip. All four programs' peer slides change.
- Tests: `tests/test_ics_channel_split.py` (a sheet without the full tab keeps the month table whatever its branches; the table follows ICS Revenue; one program year is one column) and `tests/test_peer_slide.py` (the strips fill the band, ranks beside their strips, a single strip centered). Checked by drawing client 1539's ARS and ICS peer slides from the share's figures and rendering them in PowerPoint.

### 2026-11-25 — ILS matrix appendix: a long override list no longer runs under Trend Settings (`build/ils_analysis/ils_review/matrix_prep_slides.py`)

Summary: The ILS Program Analysis deck's "matrix detail" appendix slide now sizes its Overrides table to fit, so a client with a long override list builds instead of stopping at validation. Client 1125's personal and business matrices (17 and 15 override rows) failed the build on 2026-11-25; their overrides now print at 8 pt, the size of the factor tables beside them, and a list too long even at 8 pt continues on an "overrides continued" appendix slide.

The panel gave the table a fixed 2.55" whatever its length: rows were set to 2.55" divided by the row count (0.14" for 18 rows) at 10 pt, below one line of text, and two of client 1125's rules wrap ("RDI (33 days) / Deposits (33-days) Non-zero BETWEEN 0.25 AND 0.50"). `validate_deck.table_growth_overlap_findings` FAILed slides 72 and 73 (the table grew to ~5.05" and ran into the Trend Settings bar at 4.75").

- `_fit_overrides` measures every cell in the bundled font (`_row_heights`, the same line height as the gate) and picks the largest size from 12 to 8 pt that leaves the Trend Settings block its room; each row is drawn at the height it will take. Short lists keep their roomier rows and 12 pt.
- Past 8 pt the line saying the extract carries no enabled / pending flags or trend switches moves to the speaker note (it is already in the Source line) unless the slide's note carries a "†" return or the Deposit Regularity / Windfall warning. Past that, the rules that fit stay and the rest go on "Appendix: matrix detail, overrides continued — <type>" slides straight after, each rule kept whole with its sub-conditions; the matrix slide says "Overrides continue on the next slide." No override is dropped.
- Every table cell now carries its size on the paragraph's end mark (`_end_size`). An EMPTY cell (a rule with no Returns or Stop, a sub-condition with no #) is drawn at its end mark's size and, with none, at the deck's default 14 pt; the empty 8 pt run is ignored. That alone made client 1125's rows two and three times their height in PowerPoint, which the gate could not see.
- Checked by rebuilding client 1125's deck from its 2026-10-16 pull into a scratch folder (0 FAIL, the same 31 REVIEW as before) and rendering slides 72 and 73 in PowerPoint: every override clears the bar.
- Test: `tests/test_ils_analysis.py::test_matrix_appendix_overrides_never_grow_under_the_trend_bar` (3 to 40 rules, continuation slides, every rule listed once in order, end marks set).

### 2026-11-25 — Live Review from Sheila opens the browser before it says "ready" (`scripts/live_review_ui.py`)

Summary: When a CSM opens Live Review from Sheila, the page is now opened in the browser before the card switches to ready, so "ready" always means the page has been opened. Nothing a CSM sees changes except that the card may say "starting" for the moment the browser takes to open.

`_work()` set the session to "ready" (with its link) and only then called the opener, so anything watching the state could see ready before the page was opened. `tests/test_live_review_ui.py::test_open_serves_the_page_reuses_it_and_stop_ends_it` waits for ready and then checks the page was opened; it failed main CI once on a slow runner (run 45662344335, 2026-11-25; passed on rerun).

- The server is held on the session and serving before the opener runs, so Stop during the open still shuts it down; the link and "ready" are published after the opener returns, and only if the session was not stopped meanwhile.
- A browser that fails to open still leaves the page ready and serving (the card shows the link, as before). The reuse path (a second Open of a ready session) is unchanged.
- The seconds-to-ready figure is still measured to when the server started serving, not to when the browser finished opening.
- New test `test_the_page_is_opened_before_ready_is_published_and_a_failing_open_still_serves`: a slow opener that raises sees the card still "starting" with no link, and the page is then ready and served. It fails on the old order.

### 2026-11-25 — CSM Sheila: calmer, clearer signals (`scripts/sheila_hub.py`, `sheila_hub_lift.py`, `sheila_hub_live.py`)

Summary: Sheila now says when a build finishes even while you are in another window (the browser tab's title shows it, and the message stays until you close it), the Lift Matrix overview keeps its column headings and client names in view as you scroll, Live Review's "Nothing to show yet" is no longer drawn in red, single-letter shortcuts can be turned off from the `?` list or Ctrl K, and Sheila's see-through panels turn solid when Windows' transparency effects are off. Nothing a deck shows changes.

Aaron, 2026-11-25: "do 2, 3, 5, 6, 7, 8", six of eight proposals drawn from public design guidance (GOV.UK, Nielsen Norman Group, IBM Carbon, Microsoft Fluent, GitHub Primer, W3C WCAG 2.2) and compared with Sheila 2.5.

- **A finished build is noticed.** `buildFinished()` is the one notice for both ways a build ends: the open client (`follow`) and a client that is not open (`finishedElsewhere`, which now asks `/api/job` how it ended instead of "finished, open it to see"). When Sheila is not in front, the tab title carries "✓ 7104 done" or "✗ 7104 not in Outputs" until she is looked at, and the toast stays until closed; a failure always stays. In front, a success fades as before, with the confetti. A toast that stays has a 24 px close button. The title goes through one painter (`paintTitle`), so changing tab keeps the flag.
- **One screen-reader line.** The client list, the client card and the Data Issues, Slide Review and Feedback lists were live regions, so a screen reader read them out again on every 60-second refresh and every 1.5-second build tick. Only the toasts and one hidden status line (`#sr`, `say()`) are live now: a filter or search result ("4 clients shown: Ready"), a shortcut switch, and a Lift Matrix recalculation ("Figures updated.").
- **Lift Matrix overview.** The table scrolls inside its card, with the header row and the client column pinned and the card on one solid ground; `scroll-padding` keeps a focused row out from under the header (WCAG 2.4.11). Full height on a phone, where only the column is pinned.
- **Red is for what broke.** Live Review's "Nothing to show yet" (no deck build to read from yet) is a neutral chip in a plain card; "Could not open" keeps its red chip.
- **Single-key shortcuts can be turned off** (WCAG 2.1.4): a switch in the `?` list, and "Turn single-key shortcuts off/on" in Ctrl K, which never turns off. Off, every single-character key (letters, `/`, `?`, a tab's own keys) does nothing, arrows, Enter, Esc and Ctrl K still work, and the letter hints on buttons and under the list are hidden. Kept per browser.
- **Solid when transparency is off.** Under `prefers-reduced-transparency` (Windows "Transparency effects" off) the glass surfaces take the sheet colour and nothing is blurred, in both themes.

Proposed and not picked this round: the blocking reason on a Blocked row, and the reason for a held Build or Export shown beside the button rather than in its tooltip. Tests: `tests/test_sheila_calm_design.py`.

### 2026-11-25 — Five operations skills: rebuild-decks, fix-deck-failure, tasks-health, sheila-change, publish-dashboard (`.claude/skills/`)

Summary: Five new instruction files tell Claude how to do this week's routine jobs the same way each time: rebuild a set of decks, fix a deck that fails the gate, check the morning tasks, change Sheila, and refresh the performance dashboard. Nothing a deck shows changes.

Aaron, 2026-11-25: five project skills from this week's runs.

- **`rebuild-decks`:** asks whose decks first (other CSMs review theirs), runs `ars_launcher.py build --rebuild` one client at a time from the tasks checkout as a background job with a progress file (a Monitor kills its command after 30 minutes), builds ARS clients first and checks each peer slide (a measure needs five peers; on 2026-11-24 five ARS decks were built before account growth had them), then refreshes the dashboard.
- **`fix-deck-failure`:** the validator report beside the deck, classify (builder, data, false positive), prove the fix on a copy, a test that fails on the old code, render the slide, then PR, release on Aaron's word and rebuild. Worked example: the Contact Us role that wrapped (#199).
- **`tasks-health`:** the three morning tasks' times (and the clock-change drift seen in November), the tasks checkout against `RELEASE.txt`, its `.venv` junction and `.env` hard link, and the latest reports. Re-registering needs Aaron's yes. It records that `register_watchdog_task.ps1` takes no `-Repo` (it registers the checkout it lives in).
- **`sheila-change`:** where the page, routes and ILS cards live, the page conventions, the tests (the page-parse test skips without `node`), seeing it on a scratch data root with headless Chrome, and VERSION, the user guide and a release.
- **`publish-dashboard`:** refresh from the tasks checkout with `RPE_REPO` set, publish only on `changed` to the one URL after diffing the page against the live artifact with the data line removed, then `--mark-published`.
- **CLAUDE.md** lists them in the routing table; `tests/test_roster_and_changelog_tools.py` pins each skill's essentials and that every script it names exists.

### 2026-11-25 — CLAUDE.md trimmed to the rules; the detail moved to docs (`CLAUDE.md`, `docs/`)

Summary: The instructions every Claude session loads are now about a quarter of their old size, so long sessions stop running out of room. The rules are all still there; the history behind them, the full file map and the operational detail moved, word for word, into files under `docs/`.

Aaron, 2026-11-25: keep the rules, move the history.

- **Why:** `CLAUDE.md` was about 147 KB and is loaded into every message of every session in this repo.
- **What stays in `CLAUDE.md` (about 35 KB):** the routing table and every standing rule, each in a sentence or two with its date and who said it, plus a "Where the detail lives" list and a short project map.
- **Where the rest went, verbatim:** `docs/FILE-MAP.md` (the full per-file index; keep it current there), `docs/PIPELINE-NOTES.md` (file locations and the full Inputs table, shared conventions, cadence, Summit, data sources), `docs/OPERATIONS-dashboards.md` (the delivery dashboard and the performance artifact) and the end of `docs/OPERATIONS-source-watch.md` (the watch section as it stood).
- **Checked:** every sentence of the old file is in the new `CLAUDE.md` or one of those files. `docs/COLLABORATORS.md`, the PR template and `README.md` now point at `docs/FILE-MAP.md` for the file map.
- **Stale text corrected (Aaron's go-ahead, the same day):**
  - four programs and four template shells, CashPlease included;
  - data sources named by their `Inputs/` kind folders, with a CashPlease line;
  - the ICS workbook folder;
  - `qa_all` checks package integrity and does not prove a deck opens;
  - the retired `C:\Data Pipelines` root marked as history;
  - in the file map: deleted entries removed, misplaced entries moved, and sections added for the CashPlease and ILS build folders;
  - three stray control characters removed;
  - `docs/COLLABORATORS.md` and `README.md` now state the 2026-11-22 no-data rule.
- **No behaviour change.** Nothing a build reads or renders moved.

### 2026-11-25 — CSM Sheila has RPE Decks and ILS Decks (`scripts/sheila_hub_ilsdecks.py`, Sheila 2.5)

Summary: Sheila's sidebar now has RPE Decks (what Decks was) and a new ILS Decks tab listing every ILS client with its review status, review date, newest data pull and which other ILS cards apply. Clients on ILS alone moved out of RPE Decks. A client's page is now RPE only when opened from RPE Decks and ILS only when opened from ILS Decks, where the ILS Review, Pre-go-live and Kickoff cards are all shown with no dropdown.

Aaron, 2026-11-25: "We'll need to view ILS only clients in Sheila now. On the left side bar change Decks to RPE Decks, add another entry for ILS Decks."

- **RPE Decks** is the old Decks tab, renamed. It lists only clients with an RPE program (ARS, ICS, MRPC, CashPlease), so its KPI tiles, "Waiting on you" and its badge count RPE work only. Its address is unchanged (none, or `#decks`), so bookmarks still work.
- **ILS Decks** (`#ils`, `G` then `S`) lists every ILS client:
  - who is on it: the clients on the analysts' review schedule snapshot, the clients with pre-go-live or kickoff inputs landed, and the clients.md ILS roster (so a CSM's own ILS clients show even with nothing scheduled);
  - the filter: the same CSM filter as RPE Decks;
  - each row: name and number, programs, review status, review date and status from the schedule, newest data pull, and the pre-go-live / kickoff inputs landed;
  - the statuses: Ready, In Outputs, Blocked · waiting for ILS data, Blocked · ILS data problem, No review scheduled, and Not checked when the share or the card could not be read (never Ready);
  - the tiles: five KPI tiles that filter the list.
- **A client on both** stays on RPE Decks for its RPE deck and is also on ILS Decks. Its RPE status is never touched by the ILS one.
- **The badge** on ILS Decks counts the shown CSM's ILS reviews that are **Ready to build**: on the schedule, this review's pull landed and sound, and no deck for this review in Outputs yet.
- **A row opens the client's ILS page** inside ILS Decks. Back, Close and Esc return to the list, and `#ils&client=<id>` opens it from a bookmark.
- **The client page has two sides.** Aaron, the same day, after the screenshots: "fix the ILS client page clutter in this release too. Note that the ILS Pre-GoLive and Kickoff can be moved to the ILS Decks section, and it no longer needs the dropdown to show them."
  - **The ILS page is ILS only.** It shows the ILS Review card, then the ILS Pre-go-live card, then the ILS Kickoff card, all shown, with no fold. A card whose extract has not landed is a compact one saying which extract is missing, where it goes, and Check again. A client not on the review schedule gets the review card saying so.
  - **No RPE clutter on the ILS page.** It drops the code-sheet note, the Lift Matrix and Data Issues links, the "Not on an RPE program" sentence and the Live Review card. The header keeps the name, number, CSM, review chip and Close, and "ILS checked at … · Check ILS again" re-reads the ILS readiness. No RPE status is read for this page.
  - **The RPE page is RPE only.** The ILS cards left it.
  - **A client on both lists** gets one line on each side: on the RPE page, "ILS: <state> · open in ILS Decks"; on the ILS page, "RPE: <state> · open in RPE Decks".
  - **A client on ILS alone** asked for on RPE Decks (a bookmark) opens on ILS Decks.
- **Where the figures come from:** all of it is worked out in the background list refresh (`ars_launcher_web.ils_clients`). It reads the schedule snapshot, `pulls.json` and the landed folders in Inputs, never the analysts' shares.
- **Fewer wasted checks:** clients on ILS alone are no longer given RPE pre-build checks at startup or in the background renewal. Those checks could only stop.
- **Sheila in Claude:** `clients` says which list each client is on. `my_month` groups only the RPE clients and lists the ILS clients after them with their review state.
- **Phone:** the bottom bar has RPE and ILS. A long folder path on an ILS card now wraps instead of widening the page.
- **Tests:** `tests/test_sheila_ils_decks.py`. The existing pins that said "Decks", the tab keys and the served `ils` block were updated.

### 2026-11-24 — A release also moves the scheduled tasks' checkout (`scripts/release_launcher.ps1`)

Summary: The morning source watch, its watchdog and the ILS analysis landing now run from their own clean checkout, and each Sheila release moves that checkout to the code just released, so they always run what the CSMs run.

Aaron, 2026-11-24: "have the release update the tasks checkout too".

- **Why:** the scheduled tasks ran whatever was checked out in the working checkout, and that day it was an old branch holding another session's unfinished edits. The watch was missing weeks of merged fixes. They now run from a checkout of their own, a worktree that shares the real checkout's `.venv` and `.env`.
- **What the release does:** after a release from origin/main succeeds, `Update-TasksCheckout` checks out that exact commit in the folder named by `RPE_TASKS_CHECKOUT` (environment, else `.env`).
  - Unset: skipped and said.
  - A folder that is not a worktree of this repo, or that holds local changes: left alone with a warning.
  - It never fails a release, because the release has already happened by the time it runs.
  - `-FromWorkingTree` releases never move it.
- **Tests:** `tests/test_release_launcher.py` pins the order (after the release succeeded), the released commit, the setting, and that the step never throws or touches a checkout with changes.

### 2026-11-24 — CSM Sheila builds the ILS review deck (`scripts/ils_review_runs.py`, the ILS Review card)

Summary: A client on the ILS analysts' review schedule now has an ILS Review card in Sheila that builds the ILS Program Analysis deck from the client's landed data pull and puts it in Outputs\<CSM>\ILS when it passes validation. A second button merges the client's prep slides in when they are on the PC.

Aaron, 2026-11-24: "We need to build the ability to generate the ILS review decks into Sheila." The clients are those on the analysts' review schedule; the deliverable is the ILS Program Analysis deck in `Outputs/<CSM>/ILS/`, with a second button that merges the prep deck when one exists. It replaces the card that said "Coming soon".

- **Readiness**, from what the landing step leaves in `Inputs/ILS Analysis/_schedule/` and the landed pull, never the analysts' shares: unknown when the share cannot be read (never ready); waiting when nothing has been landed, the landing has not reached the client, or the newest pull is an earlier review's (the card gives the pull and review dates); not scheduled; blocked when the landing reported a problem or the ZAccounts extract is not on hand (checked on disk, not only in `pulls.json`). A missing ZTrend or other extract, peer metrics table or this month's industry file is reported and does not block: the builder skips those sections and says so on its Data Notes slide.
- **The run** is a third ILS job kind, "review", one step, in its own process like the pre-go-live and kickoff runs: the pull is staged unzipped into the local cache (`ils_review/<id>/<pull>/`, under `local_cache`'s size and age limits; a client's older pulls there are removed), the builder runs unchanged into `Build Artifacts/ils/review/<id>/<pull>/`, and `validate_deck.py` runs on the deck. Only a parsed 0 FAIL with the validator's zero exit goes to `Outputs/<CSM>/ILS/` as `<id>-<yyyy.mm>-ILS-ANL-<Client> ILS Analysis.pptx`, the deck it replaces moving to `ILS/_Archive/`; anything else stays in Build Artifacts and the card says why. The builder's own lines come back to the card: the slide count against its 50-slide cap, sections that failed, and its deck checks.
- **Contact Us:** the schedule's consultant, a name only, looked up in CSM Contacts.csv and passed as `--consultant`. No name, no row, or the consultant being the client's CSM: the CSM card alone, and the card says which. The schedule snapshot now keeps the `consultant` column (a name; never contact details), and `pulls.json` carries it.
- **Build with prep slides:** offered only when `RPE_ILS_PREP_DIR` (environment, `.env`, else the local ILS Pipeline folder) holds the client's `<id>-<yyyy.mm>-ILS-*Prep Slides*.pptx`, matched by client number because the prep deck is named for the review month and the analysis deck for the pull month; the newest by period, then time, and the card names the file. The analysis deck is built again without its own matrix section (built with it, the merged deck carried the matrix slides twice), merged with `merge_review.py`, validated, and delivered as `<id>-<yyyy.mm>-ILS-REV-<Client> ILS Review.pptx`.
- **"In Outputs" means this review's deck:** reviews recur, so the card reads In Outputs (and offers Rebuild) only for a deck whose period is this review's pull month; an earlier review's deck is listed as such.
- **Sheila's list** includes every scheduled client, an ILS-only one with its name and CSM from the schedule when the Client CSM List has none. Its status for a client on ILS alone comes from the ILS Review card, not the RPE pre-build checks (which always stop for a client with no RPE program, so every such client used to read Blocked): Ready, In Outputs for this review's deck, Blocked only while it waits for this review's data or its pull has a problem, and a plain "ILS" note for a pre-go-live or kickoff client with no review scheduled (`ars_launcher_web.ils_list_state`, worked out in the background list refresh). **Sheila in Claude**: `ils_status` describes the card, `ils_run` takes `kind="review"` (and `merge_prep`), `ils_progress` returns the builder's notes and the verdict.
- **Tests:** `tests/test_ils_review_card.py` (synthetic): each readiness state, the run with the builder and validator stubbed, delivery and archive, the fail-closed gate, the prep match by client number, the page's card and Sheila in Claude. `test_sheila_ils.py` no longer pins "Coming soon".

### 2026-11-24 — ILS analysis pulls landed for the scheduled reviews (`scripts/land_ils_analysis.py`, `scripts/ils_analysis_landed.py`)

Summary: The newest data pull of each client on the ILS analysts' review schedule can now be copied into Inputs/ILS Analysis, zipped, and the morning source check lists new pulls. Each client gets a note saying whether its pull is current for the coming review. No deck changes.

Aaron, 2026-11-24, ahead of CSM Sheila building the ILS analysis review: the scope is the clients on the analysts' review schedule; copy each one's newest pull once, zipped, as its own step; and "add the analysis data folders to our scan for data files".

- **Landing:** `land_ils_analysis.py` (dry run unless `--apply`) reads the schedule and the client analysis share, both read only, and lands every extract of each scheduled client's newest pull as `<id>/<pull>/<canonical name>.zip`, named by `ils_analysis_inputs.target()`. Each file goes through a `.part` and is read back before it takes its name. A zip the share does not keep is landed raw. A file on hand at another size is reported and never overwritten. The analysts' own decks and workbooks are not copied. A client number matching two folders is reported, not guessed. Current pulls land first, then the smallest files. A 45-minute budget stops between files. Every landing is logged as it is made, so a run stopped at the task's limit still leaves a record. A kind whose file on hand differs from the share's is not counted as landed.
- **Which clients, and current or not:** a review in the next 60 days, or OVERDUE, not cancelled, the same selection as the analysts' weekly scheduling email. A pull is current when it was run no more than 60 days before the review (or after it). On the schedule's own history since June 2025, the newest pull came a median of 22 days before the review, 56 days at the 95th percentile. The judgement goes in `_schedule/pulls.json` beside a snapshot of the schedule's columns that these rules read.
- **The schedule file:** the share's `current_scheduled_analysis.csv` was last written in October 2022, so no row of it is upcoming today. `RPE_SRC_ILS_SCHEDULE` takes the analysts' live `.xlsx` with the same columns, and it is read from the repo's `.env` as well as the environment, so the scheduled tasks see it (`.env.example` shows the line). The landing step warns when its schedule is more than 30 days old.
- **Naming:** `ils_analysis_inputs.kind_of` now reads the short names some pulls use (`za`, `zt`, `dd`, `zaccount`, `declines`, `matrix`), matched on the whole name only. A landed `<name>.zip` is filed as its member is, so the rename tool leaves it in place.
- **Watch:** `watch_sources.py --ils-analysis` lists each scheduled client's newest pull by name and reports the new ones and the clients waiting. It copies nothing and never fails the watch. `register_watch_task.ps1` passes it; `register_ils_landing_task.ps1` registers the landing as its own 08:20 task (not run).
- **Inputs kind:** `ILS Analysis` is registered in `rpe_env.INPUT_KIND_DIRS` and `NOT_SCANNED_KINDS`, and `ils_analysis_inputs.SUBDIR` reads it from there.
- **Tests:** `tests/test_land_ils_analysis.py` on a synthetic share and schedule.

### 2026-11-24 — Contact Us: a long job title gets two lines (`build/shapes.py`)

Summary: On the Contact Us slide, a job title too long for one line now wraps onto a second line, and the phone and email move down to make room. Before, the ICS program contact's long title ran into her phone number, and every ICS deck failed its check.

- **What failed:** rebuilding the 2026.11 decks, every deck carrying the ICS program contact failed the gate. Her title ("Strategist and Program Manager for Invitation Checking® System") is 6.7 in wide at 18 pt in a 5.2 in column, so it wrapped out of its one-line box into the phone row. This started when the phone and email were moved up under the name (2026-11-06), after the 2026.11 ICS decks had first been built, so it showed only on this rebuild.
- **The fix:** `draw_contact_slide` measures every role first. When any needs a second line, the role boxes get two lines and the phone and email of EVERY column move down one line, so the two columns stay level. A one-line role leaves the slide exactly as it was.
- **Tests:** `tests/test_contact_slide.py` draws a long role in either column and alone, and runs the gate's own wrap and collision checks on the slide. These fail on the old code. A one-line role keeps the rows where they were.

### 2026-11-24 — Faster peer reference compile and ICS workbook read (`scripts/build_peer_reference.py`, `build/ics_pipeline/ics_workbook_extract.py`)

Summary: The peer comparison file and the ICS workbook figures are worked out much faster. No figure changes: the same inputs give the same output.

Aaron, 2026-11-24, after the profiling of the monthly data reads: "yes, do the speed fixes".

- **Peer reference:** `_rel`, which names each source file relative to the data root, resolved every path it was given, a round trip to the share each time (about 0.46 s a path). It now works the root out once and names a path under it without asking the share; only a path outside the root still resolves, as before. On 125 real share paths: 57 s down to 0.2 s, with the same names.
- **ICS workbook:** `extract` read the workbook cell by cell through openpyxl's read-only sheets, which re-read a sheet from the top on every cell. It now opens the workbook through `xl_cache`, as the ARS extractors do, so each sheet is read once. Four real workbooks: 170 s down to 3 s, with byte-identical output. The ICS deck builder, the local ICS sheet build and the peer tables all read workbooks through this extractor.
- Tests: `tests/test_peer_reference.py` (paths under the root are named without resolving; the root is worked out again when it changes) and `tests/test_ics_local_sheet.py` (the workbook is read through the cache).

### 2026-11-24 — Web page tables in the "Mission Control" style (Velocity page CSS, CSM Sheila, the performance dashboard, Live Review)

Summary: Every table on our web pages now reads the same way: a quiet header, one thin rule between rows with no stripes or grid lines, figures right-aligned with their header in even-width digits, the client in bold over its number, status as a coloured pill with a dot, and the table on a card with a thin coloured rule along the top. No figure, sort order or wording changes; no deck changes.

Aaron chose the table style of his "Mission Control" dashboard on 2026-11-24, in the Velocity colours, and asked for the same data formatting in Sheila ("apply the same data formatting to Sheila").

- **House page CSS** (`.claude/skills/velocity-artifact-design/assets/velocity-page.css`, SKILL.md): a table component (`v-table-card`, `table.v-table`, `th.sorted`, `v-cell-main` / `v-cell-sub`, `v-pill good|warn|bad|neutral`, `v-num`, `v-meta`, `td.v-empty`) with good / warn / bad tokens for both themes, documented with a snippet. The older `<div class="v-table"><table>` markup still renders, in the new look.
- **CSM Sheila**: the shared table style lives in the shell (`sheila_hub.py`, in the Hub's own colours, amber rule) and is used by the Lift Matrix overview and client tables and the Slide Review Summary. The Summary marks Delete as the sorted column (↓, `aria-sort`, a title saying so), which is the order the server already gives; its Leading column is a pill. Compact density still tightens rows. The Lift Matrix overview now draws its rule between clients, not between a client's workbook and calculated rows (it was the other way round), and its two dense matrices keep tighter padding across so ten columns fit at desktop width. The Decks list, Data Issues, Feedback and the ILS cards are lists and cards, not tables, and are unchanged.
- **Performance dashboard** (`perf_dashboard_template.html`, `perf_workflow.html`): CSS, plus the sort arrow (↑ / ↓ on the sorted column, hidden on the others until hover). Each program section's card carries a rule in that program's colour. The header labels and the data are unchanged.
- **Live Review** (`build/review_page/static/`): the zebra stripes are gone; the sorted column is marked with ↑ / ↓, darker ink and a title; a table card carries a rule in the product's colour; "No rows match." is a muted full-width row. The sticky header, first column and total row keep an opaque ground.
- Checked by rendering each page with synthetic data in light, dark and at 400 px.

### 2026-11-24 — Peer comparisons: CashPlease against the median, rates in points, unreported charge-offs left out, Sheila's ARS peers from the deck's code (`build/peer_compare.py`, `build/review_page/peer_pool.py`, `build/cashplease_pipeline/build_cp_gen.py`, `sheila_mcp/reports.py`, `scripts/refresh_performance_dashboard.py`)

Summary: Every CashPlease peer figure a client sees is now the median of the other current CashPlease clients, the same comparison as the How You Compare slides: the Overview sentences and the Peer Comparison slide no longer compare with the workbook's all-clients rollup, and a gap between two rates is said in percentage points on every program's peer slides. A charge-off of exactly 0.0% on 500 or more loans is treated as not reported and left out of the charge-off comparison only. Sheila in Claude's ARS peer_compare now says exactly what the client's deck says.

Aaron, 2026-11-24, choosing among the options in the peer-comparison review: "D: median, pooled internal" (CashPlease), "Leave out of charge-off peers" (a 0.0% charge-off on a large book) and "A: use the deck's code" (Sheila's ARS peer_compare).

- **CashPlease deck.** The Overview's loans-per-DDA and charge-off sentences, and the Peer Comparison slide, read ONE evaluation, `peer_compare.for_deck("CP", ...)` with the client's own pack (`build_cp_gen.peer_eval`), and hand the same evaluation to the How You Compare slides, so the three cannot disagree. The Peer Comparison slide's left column is now "Median client" (the median of the other current clients with a figure; rank and n in the notes) and its index chart reads 100 as the median client. A row whose measure has fewer than five other clients with a figure is left out and said; with no row at all the slide says so instead of being dropped. The rollup's cohort notes (tab count, DDA cohort) are gone from the face and the notes; the notes now say who the peers are, each measure's n, median and middle half, and who was left out and why. Until now the Overview said "above/below the CashPlease client average" against a pooled figure that the largest books dominate, so a client near the median read as well above it, and a charge-off could read as below the "average" while above the median.
- **Rates in points, every program** (`peer_compare.relation_phrase`). A percentage measure's gap from the median is stated in percentage points ("1.2 points above the peer median (3.4%)"), not as a percent of the median ("35.3% above"). This changes the wording on every program's How You Compare slides and Live Review screens for rate measures (ARS Reg E, take rates, retention, account growth; ICS and MRPC share of goal, MRPC activity and take rate; CashPlease overdue, charge-off, paid off; REMS opt-in) and on the ILS review's peer slides. "Almost flat" is still within 2% of the median (the house band, unchanged); a gap under 0.1 points prints with two decimals; with a median of zero any gap is stated. Live Review's tracer registers the points gap.
- **Unreported charge-offs** (`peer_pool.CP_ZERO_CHARGE_OFF_MIN_LOANS` = 500). A client whose charge-off reads exactly 0.0% on 500 or more loans booked is left out of the CHARGE-OFF comparison only and still counted for loans per 1,000 DDAs and every other measure. It applies wherever a CashPlease peer is collected (the decks, Live Review, the peer reference, the dashboard's median row and Sheila). The comparison says how many were left out and why ("taken as not reported, not as no losses"), in the notes and on the Peer Comparison slide; a client that is itself such a case is told its charge-off is not compared, instead of being ranked first. `peer_compare.evaluate` carries this as its own channel (`excluded`, `metric_notes`, `reasons`), so it is never reported as "had no current data".
- **Performance dashboard.** The CashPlease company rows now span EVERY current client in the weekly (peer_pool's one currency rule, all CSMs); they covered only the clients whose main roster row carried CP. Two rows: "Median current CashPlease client" (`cp_peer_median`, medians and counts only), the figure clients are compared with, and "CashPlease book, pooled" (`cp_peer`), labelled internal only. A client's charge-off is flagged against the median.
- **Sheila in Claude.** `cashplease_report` gives the client against the median with its rank and the deck's wording, not the "All CP" and "Current" pooled columns; `cashplease_portfolio` adds the book pooled over current clients, labelled "CashPlease book, pooled (internal only)"; `one_pager`'s CashPlease line reads the median. `peer_compare` is `peer_compare.for_deck("ARS", client, period=<the client's newest launcher period>)`: the deck's pool (the client left out of its own pool, snapshots from the same activity month), quantiles, rank, n, sentence and the 5-peer minimum. Asked with no period it uses the client's own newest build, never today's newest pack per client. Its measures are the deck's ARS measures (Reg E all and new, debit take rate whole book and new, account growth, one-year retention), named by their keys; the old names still work, and "open checking with a debit card" and three-year retention, which no deck compares, are said to be not compared. The peer reference no longer records the raw `metrics.*` fields Sheila used to rank.
- **Speed.** Sheila's answers now read every client's pack, so the packs are kept in memory and read again only when a file's size or time changes (`peer_pool._pack_json`, `peer_tables._json`), and a launcher folder's two packs are timed from one directory listing: on the share a separate stat cost about as much as a read. A first ARS answer over the share takes tens of seconds; a repeat a few seconds.
- Not changed: cp_extract still writes `peer_benchmark.json` (the rollup) for the internal pages and the peer reference.
- Tests: `tests/test_peer_decisions.py` (14, synthetic clients 7001 and up: points wording and the band, the zero-charge-off exclusion and its notes, Live Review's screen passing its tracer with the exclusion said, the deck's Overview and Peer Comparison on the median with the gate's text rules, too few peers, Sheila's CashPlease report and portfolio, Sheila's ARS peers at the client's own build period and the 5-peer minimum); updated `test_cashplease.py`, `test_sheila_mcp.py`, `test_refresh_performance_dashboard.py`, `test_peer_reference.py`, `test_peer_slide.py`.

---

### 2026-11-24 — Deck tables: thin rules instead of stripes, figures right-aligned (`build/table_style.py`, `shapes.add_table`, `fit_layout.fit`)

Summary: Every table in every deck now has white rows with one thin rule between them instead of grey stripes and grid lines, and figures are right-aligned so they line up. The navy header and the orange total row are unchanged.

Aaron, 2026-11-24, on bringing his Mission Control page's table layout into the decks: "Pages and decks", "Keep the navy header", all four row treatments, then "go ahead as shown" after the before/after slides.

- **Every deck:** `table_style.restyle_deck` runs inside `fit_layout.fit`, which every builder calls before saving, so ARS, ICS, MRPC, CashPlease, the Companion and Transaction Intelligence decks, the combined deck and the ILS decks Sheila builds all match. Tables a template shell carries are restyled at build time; the shells themselves are unchanged.
- **Kept:** the navy header, the orange total or highlighted row, and any deliberate colour (a navy band row, a heat cell). Only zebra greys and white are cleared.
- **Figures** (numbers, percentages, money, ratios, and n/a or Pending beside them) are right-aligned with their column header; text columns left-aligned.
- **Status pills:** a column headed Leading, Status or vs peers shows a known status word as a tinted cell with the word in colour (good navy on the pale grey, attention orange on peach, neutral grey). `shapes.add_table` also takes `{"text", "pill"}` and `{"text", "sub"}` cells (a bold label over a smaller grey line).
- Colours come from the existing palette (`LABEL`, `PEACH`, `ROWALT`, `TICK`); no new grey. Tests: `tests/test_table_style.py`. The QA gate's layout baseline is unchanged (the shells are not edited).

### 2026-11-17 — Financial services: the mailing calendar on the monthly series (`ti/transaction_intelligence/financial_services.py`, `txn_sections.py`)

Summary: Adds `fin_mail_months`. Based on `feat/ars-ti/fs-09-institution-registry`. Adds a figure only; **no slide and no existing figure changes.**

- **`fin_mail_months`:** the months a mailing dropped, so the monthly series (`fin_monthly`) can mark them. A month is a mail month when the ODD's `<tag> Mail` column has any entry, the same columns the mailer analysis reads (`monthly_analysis/mailer.py`), so it follows the data. Months outside the window are left out; no calendar, no key.
- **1798:** mails every other month; six mailings in its 12-month window (Dec, Feb, Apr, Jun, Aug, Oct), about 23,000 accounts each.
- **Not built:** drawing the marks on a chart. The series and the calendar are in the pack; the chart is for Aaron.
- Tests: four in `tests/test_ti_finserv_trend.py`; the guide documents the figure.

---

### 2026-11-17 — Financial services x institution: named by the registry when the Competition layers ran (`ti/transaction_intelligence/institution_view.py`, `txn_sections.py`, `chapters_txn.py`)

Summary: Adds to `fininst_*` (merged in #167); **no slide and no other figure changes.** Based on `main` after the Competition layers (#173-#180).

- **Why.** `fininst_*` named a bank or credit union only from Competition's configured list (the universal names plus the client's own), so most depositories were not found. The layers section now matches card descriptions against every FDIC bank and NCUA credit union and keeps the result in `cl_parts`.
- **Now:** the section runs **after** `competition_layers` and, when `cl_parts` exists, names the institution from the registry match and carries its tier (National, Digital, Local, Regional, State, Other, card-issuing). An ambiguous name is left unplaced, never guessed. If the registry did not run, or its rows do not line up with the card rows exactly, it falls back to the configured match as before.
- **`fininst_source`** (`registry` or `configured`) says which was used. Still a cross-tab of the two views, never a third total (tested); still a floor, since the files are card rows.
- **Order change:** `T.institution_view` moves from before to after `T.competition_layers` in `compute_all`.
- The Financial Services guide's wording and status table are brought up to date (merged, not yet released), and `docs/financial-services.html` is regenerated.
- Tests: six new in `tests/test_ti_finserv_institution_view.py`; the TI group passes (1,369).

### 2026-11-23 — Transaction Intelligence: the market reference store gets a build script, and mail lists are deliverables (`scripts/build_market_reference.py`, `scripts/ti_lists_backfill.py`, `CLAUDE.md`)

Summary: The competition-layers slides need the public FDIC / NCUA reference store on the share, and nothing built it; a new script fetches it, checks it and puts it there. The TI mail lists now officially belong in each CSM's Outputs folder beside the deck, and earlier builds' lists can be copied there too.

Aaron, 2026-11-23: "You can add the reference files to the market reference folder, and you can also send those lists to
outputs, sort them into each CSM's folders with the other files."
- **Market reference.** Since #181 tossed eleven older Competition slides in favor of the layers slides, a client
  with no store at `Inputs/Market Reference` got neither. The fetchers in `ti/core/market/sources.py` existed but
  nothing called them all. `build_market_reference.py` fetches every table into local scratch, checks each against
  its row floor and loads the whole book as a build does, and only then lands the files on the share (`.part`,
  rename, size check, nothing deleted). A failed or short download leaves the share as it was. Moves no figure by
  itself; a build after it carries the layers slides it skipped before.
- **Mail lists.** CLAUDE.md said Outputs holds decks only; it now records the exception for
  `Outputs/<CSM>/<id>-<period>-TI-Lists/`, which #170 already wrote. `ti_lists_backfill.py` copies the lists builds
  made before #170 left in Build Artifacts, only where that period's TI deck is in Outputs.

### 2026-11-23 — Slide Review: a vote can be changed or cleared, and no change is lost (`scripts/sheila_hub_votes.py`)

Summary: In Slide Review each slide now has a Clear button beside its vote, and a slide's changes are saved one at a time in the order they were made, so the vote you see is always the vote that is kept.

Aaron, 2026-11-23: "Don't lose existing votes, and I do want to be able to clear them or change them."

- **Clear:** the row's Clear button (shown only when the slide has your vote), the 0 key, or clicking the chosen button again. Clearing keeps the slide's star and comment. A vote is changed by choosing another.
- **Nothing lost:** a comment saved as its box lost focus and the vote clicked straight after went to the share as two saves at once. Each carries the slide's whole state, and the newest stored one wins, so when the comment's save arrived second it carried the OLD vote and the change was lost. Saves now go out one at a time, in order (`post`, `V.chain`). A save the share refuses is put back on the row and the program's votes are read again, so the page shows what is stored.
- **Existing votes are untouched:** every vote is its own file and none is removed. Documents written by earlier versions (a vote, or a star with no vote) read exactly as before.
- Tests: `tests/test_slide_votes.py` (change, clear, vote again, every file kept; earlier documents still read; the page's ordered saves and Clear button). Checked in the browser against an empty data folder: a comment then Appendix, a change to Delete, and a clear each survive a reload.

### 2026-11-23 — Spend trend reads the ODD member of the ODDD zip, not the first .csv (`build/ars_pipeline/spend_trend.py`)

Summary: The ARS build for 1799 stopped at `build_ars_gen` with "spend trend: no header row with 'Debit?' in 1799_32212_..._velocitytransactions_fullmonth_20260930.csv". Its ODDD zip carries the month's transaction file beside the ODD extract, listed first, and `spend_trend._open_csv` took the first .csv in the zip. It now picks the member with `rpe_env.extract_odd_csv`, as the rest of the build already does (2026-09-16), and also accepts an ODD .csv path. No figure changes for a client whose zip holds only the ODD; for a zip like 1799's the spend-trend slides now build from the ODD instead of the build stopping.

- Tests: 2 new in `tests/test_spend_trend.py` (a transaction file listed first; an ODD .csv path).

---

### 2026-11-19 — The morning file get sweeps the Drop Folder (`scripts/watch_sources.py`, `build/rpe_env.py`)

Summary: Files dropped in the CSM_Reporting Drop Folder are now filed into Inputs by the 08:00 file get, by the same naming rules as files from the shares and the mailbox. A file it cannot place, or one whose name already holds different contents in Inputs, is left in the folder and listed in the morning report. A dropped ODD extract whose pull stamp is newer than the one in Inputs replaces it, and the older one is archived.

Aaron, 2026-11-10: "added a Drop Folder for input files here: \\PADMIS105\Velocity_company\CSM_Reporting\-Drop Folder. You can move, sort, and rename them." On 2026-11-16: "Drop folder during a file get"; on 2026-11-19: "start the drop-folder sweep in watch_sources".

- **Runs under `--copy`**, which the "RPE Source Watch" task already passes, after the share copy and before the prune. The task does not need registering again.
- **No new classifier.** `classify_drop` uses the watch's own `classify` (ODD extracts, DCOs, ARS workbooks, MRPCPM analyses, ICS workbooks), `mail_sources.classify_attachment` (the MRPC and CashPlease weeklies, the CashPlease marketing files) and the DDA count's saved name (`ils_dda_count_mail.SAVED_RE`). The folder name is `rpe_env.DROP_FOLDER_DIRNAME`, resolved by `rpe_env.drop_folder()`.
- **Filed:** a recognised file not in Inputs is copied through a `.part`, checked by size and against a change during the copy, then removed from the Drop Folder. **Already filed:** a byte-identical copy in Inputs means the dropped one is removed.
- **Never overwritten, except a newer ODD pull:** a different file of the same name in Inputs leaves both, with both pull stamps named for an ODD extract. The exception (Aaron, 2026-11-22: "yes, newer stamp should replace it automatically") is an ODD extract whose own pull stamp is newer than the held one's: it replaces the held extract, which is moved to `Inputs/ODDD/_Archive/<id>_ODDD pulled <stamp>.zip`, never deleted, and the new file carries today's write time so the share's older extract cannot copy back over it. An older, equal or unreadable stamp is still left. A name no reader knows, and any subfolder, are left. A refused delete is reported, never fatal.
- The report and log carry a `## Drop Folder` section; the one-line summary says "Filed N from the Drop Folder." (with how many replaced an older ODD extract) or "Drop Folder needs a look (N).", and `--notify` raises a toast for the latter.
- Tests: 15 new in `tests/test_watch_sources.py`, 26 cases (the naming, each outcome, a refused delete, a file still arriving, `--copy` with and without `--dry-run`, a missing folder).

---

### 2026-11-22 — Peer comparisons: ARS on what the client controls, two to a slide; a slide with no data is left out (`build/peer_slide.py`, `review_page/peer_pool.py`, `metrics_gen.py`, `shapes.py`, the four builders)

Summary: ARS clients are now compared with their peers only on what they control: Reg E opt-in, debit card take rate, account growth and retention, never the program's own results. Every deck's "How You Compare" slides carry at most two comparisons each. Any slide with no data for the client is left out of the deck rather than shown with a sentence saying so.

Aaron, 2026-11-22: "For ARS peer comparisons, don't compare program results. Compare things the customer controls, like Reg E, account growth, debit card take rate."; "Don't put more than 2 peer comparison charts on a slide."; "skip a slide if it doesn't have data" (on client 1537's Responder Age Profile, which read "Date of birth is not carried in this client's data extract...").

- **ARS peer measures** (`peer_pool.ARS_METRICS`, read by Live Review, the decks, the peer reference and Sheila in Claude):
  - **Now compared:** Reg E opt-in (open personal accounts; accounts opened in the last 12 months), debit card take rate (the whole eligible book; new accounts), account growth, one-year retention.
  - **No longer compared:** response rates, responder spend before and after a mailing, swipe-tier movement, swipes and spend per account, cards in use, ARS revenue per 1,000 (`ARS_PROGRAM_RESULTS`). Sheila in Claude's `peer_compare` lost "response", "repeat", "active_new" and "active_book" and gained "account_growth".
- **Account growth is new** (`metrics_gen`: `n_open_personal`, `acct_growth_pct`, `acct_growth_window`, `acct_growth_net`): personal accounts opened minus closed over the last 12 complete months (a month counts once the extract was pulled after it ended), as a share of the personal accounts open at the start of those months. A pack built before today does not carry it, so the measure fills in as decks are rebuilt; it needs five peers with it before it is drawn.
- **Two comparisons a slide** (`peer_slide.GROUPS`, `MAX_PER_SLIDE`). Each program's slides are titled "How You Compare — <pair>":
  - **ARS:** Reg E Opt-In; Debit Card Take Rate; Accounts Gained & Kept.
  - **ICS:** Referrals and Revenue; Revenue by Source; Spread on Deposits.
  - **MRPC:** Enrollments; Cardholder Activity.
  - **CashPlease:** Loan Volume; Repayment.

  The slide inventory (Slide Review) lists each one. Every title is checked to fit on one line.
- **A slide with no data is left out** (CLAUDE.md, the rule that replaces "Never drop slides automatically"), named in the build log as `slide left out (no data): <title> - <why>`:
  - the ARS Responder Age Profile with no date of birth;
  - the MRPC Program to Date and Current Program Status slides when the weekly has no tab for the client;
  - CashPlease Loan Volume by Month with no loans in the workbook;
  - a peer slide with no measure that has five peers, and the peer section when the program has fewer than five other clients;
  - every opt-in ARS view (James / Companion / test slides) that drew a "not shown" sentence.

  A failure to READ the peers' figures still draws its slide and fails the gate.
- **`shapes.drop_slide`** takes a slide out (its list entry and relationship) and renames the kept parts in order, so a slide added later never reuses a freed part name.
- Tests: `tests/test_peer_slide.py` (rewritten), `tests/test_skip_no_data.py` (new), a no-DOB golden build in `tests/test_golden_deck.py`, account growth in `tests/test_peer_tables.py` and the golden pack. The golden deck is 50 slides, not 51: it has no peers, so its peer slide is now left out.

### 2026-11-22 — The peer reference is updated whenever a deck is built (`build_peer_reference.py --update`, `spawn_update`)

Summary: Building a deck now refreshes that deck's programs in the peer reference file on the share, in the background, so the file follows the newest decks without a hand run. The build does not wait for it, and its result never depends on it.

Aaron, 2026-11-22: "update data on the peer comparison dataset when we build new presentations."

- **When:** once a deck is in Outputs. `ars_launcher build` (CSM Sheila's builds and Sheila in Claude's included), `build_cashplease.py`, and `build_month.py` once at the end of a batch start `build_peer_reference.py --update --programs <the deck's programs>`. The ILS rows change when the ILS peer pull (`ils_review/peer_pull.py`) writes the peer table, so the pull starts an ILS update once it has written a client. Transaction Intelligence and Companion decks carry no peer figure and start nothing.
- **Background, never in the build's way:** the update runs as its own detached process, with its output appended to `Build Artifacts/peer_reference_updates.log` (a file, never a pipe). A failure to start it is printed and ignored. Over the share ARS takes about five minutes, ICS about one and a half, CashPlease about one, MRPC seconds.
- **Only what the build touched:** an update recompiles the deck's programs and keeps every other program's rows, sources, catalog entries and compile time from the newest file. Each row keeps the `compiled_at` of the run that made it. A program that fails keeps its previous rows; the manifest names it under `failed` and `stale`, so the file is never quietly short a program. With no file yet, an update compiles every program.
- **Several PCs at once:** `Peer Reference/.update.lock` is created exclusively, with host, pid, user and time inside, and is broken after 90 minutes. A second update waits up to an hour for it, then skips any program another update began compiling after it was asked for (`program_compiled_at` in the manifest, to the microsecond). Each writer's temporary file now carries its host and process id, so two writers never share one.
- **Off switch:** `RPE_PEER_REFERENCE_UPDATE=0`; the test suite sets it, so no test starts a real update.

### 2026-11-20 — ILS analysis: peer comparisons on eight measures, two to a slide (`build/ils_analysis/`)

Summary: The ILS analysis deck's peer comparison grows from three measures on one slide to eight measures over four slides per account type, never more than two on a slide: NSF/OD usage, fee revenue, items paid and losses, and refunds and Reg E. A measure the client's extract cannot give is left out and said why, never shown as 0.

Aaron, 2026-11-20: "build out additional peer comparison slides. No more than 2 comparisons per slide."

- **Measures**: items per 1,000 open accounts and users as a share of open accounts; fees per open account and per user; pay rate and loss rate; refunds as a share of fees and Reg E opt-in (Personal only). `peers_slides.GROUPS` holds the pairs and `MAX_PER_SLIDE = 2`; a test fails if a group grows past two.
- **One calculation**: the client's own figures and every peer's come from `peer_pull.metrics_from_frame`, with the same Data Validation clean-up (`validate_zaccounts`), so a slide cannot compare two arithmetics.
- **Unknown is blank, not 0**: refunds when the extract's Refund_Amt_365 is blank; a loss rate above 100% or no charge-off dollars on a book with 100 or more users (the extract does not carry charge-offs); Reg E when no open account is coded opted in. Such a peer is left out of that measure only; each measure has its own peer count.
- **Peer table**: `peer_pull` reads six more ZAccounts columns and re-reads any row from before them. Re-pulled 2026-11-20 for 347 client and account-type rows; the old table is kept in `peers/_before_2026-11-20/`.
- **A section that vanishes says so**: a section that adds no slide and gives no reason, or a Contact Us slide that could not be drawn, is now a REVIEW in the deck checks. Industry Update, the peer slide and Contact Us dropped silently when the share root was passed through a Bash shell, which turns the share's leading `\\` into a single `\`.
- Tests: four new in `tests/test_ils_analysis.py`, synthetic data only.

### 2026-11-20 — ILS analysis: the analysis team's own rules for losses, active accounts, the KPI population and data clean-up (`build/ils_analysis/`)

Summary: The ILS analysis deck now follows the analysis team's notebooks for monthly loss rates, open active accounts, which account types the 365-day KPI counts, and the Data Validation clean-up (negative charge-offs, savings accounts, 1970 null dates); the KPI table gains Active Checking Accts, % Closed Accts Charged Off and % Active Users. On twenty recent analyst-built pulls the not-repaid and KPI tables now match the analyst decks cell for cell.

Aaron, 2026-11-20: "continue to iterate. use as much time and data as you need to be confident in the results." Each rule below is the notebook's ('ILS Analysis - Python Script.ipynb', 'ILS Analysis - Data Validation.ipynb'), found by comparing built decks with the analysts' tables by script:

- **Monthly loss rate**: a charged-off account with no last positive date on any notice has no fatal notice, but its Chargeoff_Amt_365 still counts, on its earliest notice (notebook cell 30). Leaving it out made loss rates read low, never high, while % fatal and the 365-day total agreed. The Scoring Summary's band losses follow the same rule.
- **Open active accounts**: open, with more than $50 deposited or at least one NSF/OD item in 365 days (the notebook's ACTIVITY flag). It replaces a 240-day deposit window fitted on one client, which ran -3% to +9% elsewhere.
- **KPI population**: account types starting P, Q, B or Z, grouped by IsPersonal; any other type ("New Start - Personal") is left out, where it had been folded into Business. New rows Active Checking Accts, % Closed Accts Charged Off and % Active Users, as the notebook computes them.
- **Data Validation** (`ils_data.validate_zaccounts`): savings and time-deposit types left out; a negative Chargeoff_Amt_365 taken as its absolute value; 1970-01-01 read as blank; ZTrend rows with no account id dropped. Each change is listed in the build notes.
- **Robustness**: a header line repeated inside ZAccounts is dropped and numeric columns are read as numbers (a sum had concatenated text); a folder holding the analysis team's cleaned za.csv / zt.csv / dd.csv is read, dd.csv's renamed columns included; a branch tile whose dollar figure does not fit is shown compact.
- Tests: seven new in `tests/test_ils_analysis.py`, synthetic data only.

### 2026-11-20 — ILS analysis: deck checks after every build; prep slides merged hidden; more input and empty-data checks (`build/ils_analysis/`)

Summary: Every ILS analysis build now checks its own deck for failed sections, stale extracts and all-zero or all-n/a columns; the ILS prep slides merge into the deck as hidden context, with the matrix slides visible at the start of each account type's risk analysis; and empty data, tab-delimited files and very large percentages no longer break a slide.

Aaron, 2026-11-20: "Use this to build checks rather than highlighting specific client issues", and "Build the ILS prep slides as hidden slides at the front of the deck so they don't print or show when we display ... I like the matrix slides at the beginning of the risk analysis for personal or business." Found by building twelve recent analyst-built pulls and checking each by script:

- **`ils_review/deck_checks.py`**, run at the end of every build: FAIL for a section that failed to build; REVIEW for a stale extract, a table column that is zero or n/a in every row, a table with no rows, a peer slide that is "Lowest" on every measure, and a chart stated as having no data.
- **`merge_review.py` is general** (it was one client's script): prep slides go in hidden after the cover; the Matrix Parameters / Overrides slides go in visible before the first Scoring Summary slide of their account type, or after the Appendix divider when the deck has none; optional CashPlease section before Thank You; page numbers count visible slides only. `tests/test_ils_merge_review.py`.
- **Delimiters** are read from each extract's first line (`sniff_sep`): a tab-delimited decline file stopped a build.
- **Empty data is stated, never a crash**: every chart helper writes "No data for this chart" where python-pptx raised on an empty chart; branch overdraft activity and year over year leave out an account type with no users or no notices, and say so.
- **Charged-off accounts with no notice history**: when fewer than a quarter of an account type's charged-off accounts have any notice in ZTrend, the Scoring Summary notes that its near-zero default rates come from missing history, not missing losses.
- **Fit**: the data-integrity table sizes its Table and Column columns to the longest database name (`REF_CHARGE_OFF` broke mid-word); a percentage of 1,000% or more drops its decimals; "Pulled" falls back to the file's own time when its name carries no date.
- Tests: `tests/test_ils_analysis.py` (eight new) and `tests/test_ils_merge_review.py`, synthetic data only.

### 2026-11-20 — ILS analysis: input checks for headerless, stale and empty extracts (`build/ils_analysis/ils_review/`)

Summary: The ILS analysis build now checks each extract before it builds: it reads debit-decline and refund files saved without a header line, names any dated extract that ends well before the data date, shows n/a instead of zero where a window has no data, and leaves out fee-trend and peer slides for an account type with no notices.

Aaron, 2026-11-20: "Use this to build checks rather than highlighting specific client issues." Each check below came from a pull that built with an error or a misleading slide:

- **Headerless extracts.** A DebitDecline or RefundHistory file whose first line does not name `AcctID` but has the query's field count (10 and 14) is read with the known column names (`DECLINE_COLUMNS`, `REFUND_COLUMNS`), and Data Notes say so. It stopped the build with `KeyError: 'acctid'`.
- **Stale extracts** (`extract_checks`, `STALE_EXTRACT_DAYS` = 31). A ZTrend, DebitDecline or RefundHistory extract whose newest row is a month or more before the data date, or that holds no dated rows, is named in the build log and on Data Notes. "About this data" prints the decline file's date range.
- **No data is not zero.** "Debit declines by ILS limit" reads n/a in its decline columns, with a line naming where the extract ends, when the extract stops before its 90-day window. It showed 0 in every band.
- **An account type with no notices in the window.** Fee trending and paid vs returned skip it with the reason. They raised `IndexError` and `ZeroDivisionError`, which also lost the other account type's paid-vs-returned and not-repaid slides. The peer slide is left out for an account type with no NSF/OD items in 365 days, where it ranked zeros as "Lowest of N clients".
- Tests: `tests/test_ils_analysis.py` (five new, synthetic data).

### 2026-11-20 — The peer reference: every peer comparison's figures in one dated file (`scripts/build_peer_reference.py`, `rpe_env.peer_reference_dir`)

Summary: Every figure a peer comparison uses is now compiled into one dated, tagged file on the share, `Peer Reference/peer_metrics_<date>.csv`, with a latest copy and a manifest. Nothing that a deck, Live Review or Sheila shows changes yet.

Aaron, 2026-11-20: "develop a peer comparison reference file that gets saved to the reporting folder. any metrics we use for peer comparisons should be compiled in one source, tagged and dated."

- **One row per figure**: program, metric, segment, scope (a client, or a cohort benchmark), client number, period, period basis, whether the month had ended when the source was made, the value, its unit, which way is better, the definition, the source file and its date, and which consumers read it. No name field is carried.
- **Values are the consumers' own.** Each program's rows are what `review_page/peer_pool.py`'s collectors return, the code behind Live Review's "How you compare" and every deck's How You Compare slide. They are run with a client id that is in no pool, so every client comes back with its own number. Also recorded: the ARS fields Sheila in Claude ranks, the two CashPlease cohort benchmarks and the ILS peer table. A test checks the rows against the collector.
- **Dated and idempotent.** Today's file is rewritten only when its content changed, and an earlier day's file is never touched. A program that fails to compile stops the write unless `--allow-partial` is given.
- **Found while compiling it: places where one comparison is computed two ways.** These are recorded in the PR for a decision and are not changed here:
  - **CashPlease has three peer definitions, and two of them are on one deck.** The first compiled file (2026-11-20) shows how far apart they are:

    | Measure | All-tabs rollup (Peer Comparison slide) | Current clients, pooled (dashboard) | Median of current clients (How You Compare slide) |
    | --- | --- | --- | --- |
    | Loans per 1,000 DDAs | 16.7 | 14.6 | 12.4 |
    | Charge-off rate | 6.3% | not available | 3.4% |

    The Peer Comparison slide reads the workbook's all-tabs rollup, which includes cancelled and non-current tabs. The performance dashboard pools current clients. The How You Compare slide takes the median of current clients.
  - **Sheila in Claude's `peer_compare` ranks ARS clients with arithmetic that is not `peer_compare.py`'s:**
    - nearest-rank quartiles
    - the client counted in its own pool
    - a pool limited to the exact period
    - ranking on the latest mailing's response rate
    - no minimum-pool guards on Reg E or take rate (they change no figure today, because all 41 packs pass them)
  - **Two problems that are in the code but change no figure today:**
    - ICS referrals per 1,000 DDAs can put two numerators in one distribution: the all-clients referral file, or the VIP trend for a client the file lacks. Every row in the first file came from the referral file, and the `source_kind` column shows the source on every row.
    - MRPC monthly enrollments and share of goal are not trimmed to complete months in `peer_pool`. The file judges `month_complete` against each source's own date, and no row in the first file was flagged `no`.

### 2026-11-19 — Insurance by line says "Life"; the competition report reads a short window (`ti/dictionaries/financial_services_patterns.json`, `deck/txn_leakage.py`, `competition_report.py`)

Summary: The Transaction Intelligence Insurance by line slide now names the life line "Life", and a client with under six months of transaction data no longer stops the Transaction Intelligence build.

Two defects that came in with the insurance PR (#142), found in review before a release:

- **"Life & annuity" is "Life".** The subtype name prints on the Insurance by line slide (headline and rail), and "annuity" is a banned word, so `validate_deck` failed any deck whose life carriers ranked in the top three lines and the launcher kept it out of Outputs. The carriers and patterns are unchanged.
- **The threat score's growth reads n/a on a short window.** `competition` leaves growth out when the data covers under six months (`MIN_GROWTH_DAYS`), and the text report formatted it as a number, so `ti_build` raised a TypeError before any deck was drawn.
- **The check that would have caught each** (`tests/test_ti_label_guards.py`): every category, subtype, tier and institution name in the two dictionaries is checked against the validator's banned list, and the report is run with a missing growth figure.

### 2026-11-17 — The slide ledger lists the competition layers slides (`ti/ledger.py`)

Summary: `ti_slide_ledger.csv` now has a line for every competition layers slide, so a layers slide that is tossed, declined for a client or merged is listed with its reason instead of being absent.

The ledger walked only the 20 older competition builders, so the 55 layers slides were drawn or declined with no line, against the rule that nothing leaves the deck without a line saying why. A real 1798 build listed 12 drawn, 12 merged, 7 hidden and 28 tossed and none of the layers slides.

- The layers builders are listed under the Competition chapter with the same four statuses. No deck changes.
- Two tests: the count of lines now includes the layers builders, and a layers slide declined for a client is listed as hidden with its reason.

### 2026-11-17 — ILS analysis: build as of an earlier data date; exception items on one slide (`build/ils_analysis/ils_review/`)

Summary: An ILS analysis deck can now be built as of an earlier date, so a newer pull can match a review already given. The two exception-item slides are now one: the median item amount per channel sits in the paid and returned table.

Aaron, 2026-11-17, on 1781: "Why is the October 26' fatal notices so high? validate this.", then "That doesn't match up with William and Tim's deck". Shown the two options, he chose to rebuild as of William's data date. Then, of "Exception items by channel" and "Trends in exception items": "these two slides have the same data. Combine them into one slide."

- **Why October read 17%.** With 99% of client 1781's accounts flagged charged off, almost every account with a notice gets one "fatal" notice: the one nearest its latest positive date. For an open account that keeps coming back to positive, that date is recent, so the newest month piles up, and it moves as data lands. One more week took September from 9.29% (William's slide 35) to 7.77% and put 1,100 fatal notices in October. 1,097 of those are on open accounts, each dated on the day the account was last positive. The rule is William's, reproduced: cut at his date, the table matches his.
- **`--as-of YYYY-MM-DD`** (`cli.py`, `BuildConfig.data_as_of`, `ils_data.load`). It sets the as-of date and leaves out notices, debit declines and refunds dated after it. ZAccounts is one row per account as pulled, so its fields and the DBIC stay as pulled. "About this data" and the Data Notes say what was cut and what was not. On 1781 at 2026-10-25: 2,878 notice rows and 1,599 declines left out. The not-repaid table reads Oct 2025 to Sep 2026 and matches William's in 11 of 12 months to the hundredth (August 5.85% against his 5.86%).
- **One exception-items slide.** When the DBIC carries its channel table, "Exception items by channel" adds a "Median item amount" row under each account type, from ZTrend `Item_Amts` over the 365 days to the as-of date (`r_fees.channel_medians`; the subtitle and footnote name the window). The ZTrend treemap slide "Trends in exception items" is not built then (`build._sec_exception_items`). With no DBIC channel table, the treemap slide is built as before.
- "About this data" now says the debit declines feed the Debit declines slide, and the DBIC feeds program health and exception items by channel. It used to name "Exception items by channel" against the declines.
- Tests: `test_as_of_cuts_the_dated_rows_and_says_so`, `test_channel_medians_are_per_channel_over_the_year`, `test_exception_items_are_one_slide_when_the_dbic_carries_the_channels`.

### 2026-11-17 — ILS analysis: an impossible loss rate marks the charge-off data unusable (`build/ils_analysis/ils_review/r_common.py`)

Summary: The ILS analysis deck now also treats charge-off data as unusable when charge-offs exceed every fee collected in the year, and withholds charge-off dollars and loss rates. On client 1781, the not-repaid slide's speaker note now says the flag is known wrong instead of reading the rate out.

Aaron, 2026-11-17: "Client 1781's charge-off information is incorrect and we know it. A high charge-off client will have maybe 20%, but most of our clients are between 4 and 12%." Then: "4 to 12% would be the loss rate, not the percentage of accounts charging off. For 1781, we will keep those slides for the moment."

- **The check.** Until now the only test was the share of accounts flagged charged off (above half). The loss rate is the measure Aaron's range describes: 365-day charge-off dollars over 365-day collected fees, across the extract. Real pulls read 11.8% (1403), 16.3% (1568) and 17.4% (1245); 1781 reads 303,433% ($2.02B against $667K). Above 100% (`LOSS_RATE_LIMIT`), the dollars are a load fault, withheld and said so, whatever the flag share. Client 1245's scoring tables are unchanged.
- **The slides stay** on 1781 (Aaron's call) with the flag stated on each. The line on a slide names whichever check fired (`Frame.co_slide_line`).
- **The speaker note** on the not-repaid slides no longer tells the presenter to read the rate out when most accounts carry the flag: with 99% flagged, every account with a notice gets one "fatal" notice, so the rate looks normal and means nothing.
- The test fixture's charge-off ($500 on $118 of fees, a 424% loss rate) is now $15 (12.7%), which the new check would otherwise catch.

### 2026-11-17 — ILS analysis: William's not-repaid and default rates replace the 60-day cure slides; November industry edition

Summary: The ILS analysis deck now reports the analysis team's own "not repaid" (fatal notice) rates and Scoring Summary default rates, the way William's client 1781 review computes them, in place of the 60-day cure-rate slides; it adds the Branch Summary slides and the November 2026 industry edition, and fixes three chart and table layout faults.

Aaron, 2026-11-17: "Your cure rate slides are wrong. Look at the fatal notice rates in the deck that William built. Reproduce that logic from his analysis code." Then: "continue adding slides from Williams code overnight, work to organize the deck."

- **Not repaid (`r_fees.not_repaid`).** A charged-off account's fatal notice is its notice nearest its last positive date (the largest Last_Positive_Date over its notices), once per account: `ILS Analysis - Python Script.ipynb` cells 30-34, the same rule as `MasterQueryReordered2025.R`. The table is the notebook's `198_NEWTS_BETA` (accounts, collected fees, business days, fees per business day, pay rate, ineligible %, % fatal, loss rate) for the 12 months to the last complete month; the chart is the daily share over the scoring window with a lowess trend. On 1781, cut at William's 10/25 data date, all twelve monthly % Fatal Notices equal his slide 35, and accounts, fees, business days, pay rate and ineligible % match to the cent. It replaces the "last notice before charge-off" approximation, and is on by default (`include_not_repaid`).
- **Scoring Summary.** The default rate (the notebook's CURE flag) now shows on an extract whose charge-off flag is on most accounts, as William's deck shows it, with the flag share stated on the slide; only losses and loss rates read n/a. Notices with a limit above the matrix maximum are left out, as the notebook's `risk_set` does ($1,500 on 1781 reproduces William's band counts and fees exactly). 1245's ten predictor tables are unchanged.
- **Default story.** `performing` (cure = back to $0 within 60 days) left `DEFAULT_SECTIONS`; `scoring_personal`, `scoring_business` and `branch_summary` joined the Observations part, debit declines lost their stray "Client Analysis" divider, and the business block opens with a "Business Accounts" divider.
- **Layout.** The predictor bubble chart's key and average now sit above the plot (they collided with the highest bubbles); the Scoring Summary table budgets a two-line header (a 17-band table grew into the slide number); a sparse daily series takes a plain local fit (the robust passes pulled 1781's business trend to "-0.0%").
- **Industry.** `standard_slides` gains four slide kinds (status cards, a headline panel beside a table, chips, a dated record) for the November 2026 edition in `Build Artifacts/ils_analysis/standard/industry_2026-11.json`; the settlements table wraps its cells at 13 pt instead of shrinking to 10 pt.
- **Pre-go-live deck.** The core-versus-ILS matrix headers break at their dash on purpose; the new word-break check failed them.
- Tests: `tests/test_ils_analysis.py` (the fatal rule, dollars withheld but rates kept, the default story, lowess).

### 2026-11-16 — CashPlease roster: every client in Bradford's weekly; ILS analysis matches the analysts' figures; two new table checks

Summary: The CashPlease roster now lists every client in the 11/08 CashPlease weekly (54 added: 44 build, 10 wait for a CashPlease confirmation), so their CashPlease modules show in Sheila after a release; the ILS analysis deck now uses the analysis team's own Scoring Summary and debit-decline rules, holds back charge-off figures when a client's charge-off data is unusable, and the deck gate fails a table word that breaks mid-word or a table that grows into the shape below it.

Aaron, 2026-11-16: "update the roster, and add any CP clients from Bradford's weekly summary spreadsheet"; "create the CashPlease deck for client 1781"; "check the deck for visual issues. The e on Active here wraps and looks bad."

- **`clients.md` CashPlease roster.** 1781 (standalone deck), then every weekly tab the table lacked, from `scripts/roster_candidate.py`: 41 standalone decks for clients whose only RPE program is CashPlease; 1121, 1806 and 1816 as sections (they build once their ICS/ARS rows are on the main table, which this change does not add); and Build **no** for ten clients the Velocity export does not list with CashPlease (1049, 1140, 1164, 1472, 1487, 1512, 1543, 1690) or that are not in the Client CSM List (1688, 1701), each with a note to confirm. Names and CSMs come from the Client CSM List.
- **`scripts/build_cashplease.py`.** `--period` defaulted to a literal `2026.08`, so a November module was filed as `1781-2026.08-CP-...` under a "November 2026" cover; it now defaults to the current month.
- **ILS analysis (`build/ils_analysis`).** Built against Tim Barrett's 1245 review from the same pull: the Scoring Summary default is now the analysis notebook's rule (a notice on a charged-off account on or after its last positive date; losses once, on the nearest notice), which reproduces his tables band for band and client 1544's 10.1% first band; Debit Declines to ILS Limit uses the notebook's population (open, can-overdraft, Reg E opted-in) and 90-day count; Private Banking counts with Personal in the KPI rollup only. 1781: when more than half of accounts are flagged charged off (every account there: the flag mirrors daily "Charge" rows in the Adjustments feed), charge-off dollars, loss rates and the Scoring Summary read n/a or are left out, with the reason on About this data; a four-branch client keeps its branches (the "dominant branch" rule now needs six or more); text OD status codes are named from the matrix mapping; cure-rate slides skip when the extract cannot see 60 days ahead; layout fixes (zero-based bars, branch tables without repeats, override rules cut at words, treemap slivers, colours, agenda badges). `merge_review.py` adds the ILS prep build's Program Detail, fee schedule and matrix slides and the CashPlease section to a review deck.
- **Gate.** `validate_deck.table_word_break_findings` (a word wider than its cell breaks mid-word) and `table_growth_overlap_findings` (wrapped rows grow a table into the shape below it); both found real defects on the client 1781 deck that passed at 0 FAIL. Tests: `tests/test_table_word_break.py`.

### 2026-11-17 — Competition layers read transaction_type through `str_values` (`competition_layers.py`)

Summary: The two places the layers cast the categorical transaction type to text row by row now use `ti.compat.str_values`, the rule issue #161 set, so the guard test passes with the layers on main.

- `competition_layers.compute` upper-cased the type of every card row and listed the rails in the file with `astype(str)`; both now cast each category once. No figure changes.

### 2026-11-14 — Transaction Intelligence: large clients no longer run out of memory on the transaction type and merchant columns (`ti/compat.py`, `ti/transaction_intelligence/`, issue #161)

Summary: The Transaction Intelligence build for a client with a very large transaction file (1100, 46.9 million rows) stopped with "financial_services failed: MemoryError". It now reads those columns without the huge temporary copy; no figure changes.

James Gilmore, 2026-11-13 (issue #161): "1100 - Memory issues with Transaction intelligence", with Sheila's error "Unable to allocate 8.39 GiB for an array with shape (46941130,) and data type <U48".

- **What was wrong.** The loader keeps the repeated transaction fields (transaction type, merchant key, MCC, field 9 / 11) as categoricals. The ported v5 code turns them into text with `astype(str)`, and under the pandas 2 string rules the cut runs on, that first builds a fixed-width string array over every row: 46,941,130 rows x 48 characters x 4 bytes = 8.39 GiB in one piece, for one column. The 2026-10-29 change for 1798 (merchant descriptions read once per distinct value) did not cover these columns.
- **What changed.** `ti.compat.str_values` casts each category once (and runs any `.str.upper()` / `.str.strip()` on the categories only), then points every row at its category's string. A missing value still reads "nan", exactly as `astype(str)` writes it, so every figure is the same row for row. All 23 such calls in the transaction sections (portfolio, financial services, competition, merchants, merchant profiles, card behaviour, interchange, relationship, mapping audit, the card-merchant table) now go through it, so the next section does not fail the same way. On a test frame the financial-services step's peak memory fell from about 930 to about 160 bytes a row (measured at 100,000 and 400,000 rows).
- **Checks.** `tests/test_ti_str_values.py`: the same strings as `astype(str)` (missing values, numeric codes, `.str` steps, filtered rows), a peak-memory bound on the financial-services step that the old code fails, and a source check that no TI module casts one of those columns row by row again.
- **Not verified on 1100's own file.** The fix was checked on synthetic frames; 1100's TI build has not been rerun. The rest of the step still holds about 160 bytes a row at its peak (about 7.5 GB at 46.9 million rows), so a PC with little free memory can still be short; if it is, the next step is reading the window in parts.

### 2026-11-17 — Competition: one set of figures in the deck, and three fixes from reading a full real deck (`slides.json`, `ti/deck/txn_layers.py`, `ti/deck/charts_layers.py`)

Summary: The Competition chapter no longer carries two sets of figures that disagree. Eleven slides of the older competition section are tossed in the register because the layers slides carry the same figures for banks and credit unions only, and three slide defects found in a full 130-slide deck are fixed.

Found by reading every competition slide of a built 130-slide Transaction Intelligence deck for a credit union (1798). The older section said 20% of accounts, $21.1M, 79 institutions and a $4.9M review queue; the layers said 15.6%, $16.4M, 202 institutions and $376K unplaced. The older figures count payment apps, lenders and card issuers as competitors; the layers count banks and credit unions only, as the plan states.

- **Register.** (The combined slide What competitors take and how much they own is tossed with its two parts, and its pair entry is removed from the combined list, since it can no longer be combined.) Tossed in `slides.json`, with the reason under `_tossed_2026-11-17`: Who competes for our members, The local field, Where the field sits, Where we lose and where we leak, Gaining and losing, Where the dollars go, Who owns the relationship, What competitors take and how much they own, Is the competitor money still moving, Winback targets, Depth against growth. Kept: Filed growth, Payment apps and buy now, pay later, and the ecosystem slides. `TI_SLIDES` all-keep draws them all again, and the ledger lists each as tossed.
- **Universe slide.** The headline said 174 institutions appear in card spending while the summary said 202: 174 are matched to a registry institution, 6 are digital-only names and 22 are names that fit several institutions. It now says 202 and how many of them are registry institutions.
- **Lens slide.** The headline carried three group figures and ran into the subtitle; it is now short and the figures are in the subtitle.
- **Multi-institution slide.** The legend sat on top of the bars; for stacked columns it is now below the chart.
- Two tests.

### 2026-11-17 — Competition layers: three slide fixes found reviewing a real client's deck (`ti/deck/txn_layers.py`)

Summary: A month with no card rows stays on the trend axis as a gap, the full list's "% of base" carries a % sign, and the ladder headline no longer says "local institutions take 0%" for a client with no local tier.

Found by looking at the exported slides of a real credit-union client's Transaction Intelligence deck.

- **Trend axis.** The month axis came from months that had card rows, so a month with none (a gap in the client's files) dropped off the chart and the line ran straight across it. `_span` fills every month from first to last; the missing month has no point (a gap), never a zero.
- **Full list.** "% of base" showed `0.90` with no unit; it now reads `0.90%`.
- **Ladder headline.** With no local tier in the card spending the headline now says no local institution appears, instead of stating 0%.
- A test covers all three.

### 2026-11-17 — Competition layers: three fixes from Aaron's review of the analyses (`competition_layers_modules.py`)

Summary: A branch on the map takes the tier of the longest matching institution name, not the first; "live" means the same thing in the movement, recency and winback figures; and the section that wires the analyses into the pack is now tested.

Aaron, 2026-11-17, reviewing the stacked pull request 175: "Three things to fix before merge."

- **Map tiers.** `nearby()` found a branch's tier by looking for a seen institution's name inside the branch's institution name and returned the first hit in dictionary order, so a short name such as "First" could take the tier of "First National" or the reverse. It now takes the longest matching name, and a tie goes to the name that sorts first, so the result no longer depends on order. A test with two overlapping names, in both orders.
- **One definition of live.** `live (30d)` in the recency figure included a relationship exactly 30 days old (its band is right-closed), while `live_30` in the movement figure and the live count in the winback figure used a strict cutoff and left it out, so one relationship was live in one table and cooling in another. All three now use `is_live`: the last payment was `LIVE_DAYS` (30) days ago or less, the day itself included. A test pins a relationship exactly 30 days old and one 31 days old across all three.
- **The wiring is tested.** `tests/test_ti_competition_layers_section.py` runs `txn_sections.competition_layers` on a small context: the pack keys it writes, the `cl_parts` hand-off left on the context, each institution row carrying its movement and depth, nothing written under the `_cl_` hand-off keys, and the two cases that add nothing (no classification; no reference store, which is stated in the build warnings).
- No figure changes except the 30-day boundary: a relationship whose last payment was exactly 30 days before the data month now counts as live in the movement and winback figures, as it already did in recency.

### 2026-11-16 — Competition layers month over month: what changed since the prior pack, the triggers, and the portfolio row (`ti/transaction_intelligence/competition_layers_compare.py`, `ti_build.py --prior-pack`)

Summary: A build can be given the previous month's `ti_pack.json` for the same client and then draws "this month's changes": each tier's share of accounts against last month, the institutions that gained or lost accounts, and the triggers that fired. The pack also carries the one row a month adds to a portfolio benchmark. Figures and slides added only.

James Gilmore, 2026-11-16: "i like it monthly."

- **Usage.** `ti_build.py <id> <period> <name> <out dir> --prior-pack <last month's ti_pack.json>`. The pack for another client is refused with a sentence; a prior pack with no layered figures says so in the build warnings and the slides are hidden. Nothing is recomputed from the transaction files: the comparison reads two packs.
- **What is compared.** The two 12-month windows overlap by eleven months, so a change is what the newest month added and the oldest dropped; the slides say so. Tiers are compared by their share of the transacting accounts, in points; institutions by the number of accounts paying them, each marked new this month, not seen this month or continuing.
- **Triggers** (defaults in `competition_layers.DEFAULTS`, set per client with `CompetitionLayers`): an institution newly seen with 50 or more accounts, a tier's share moving 0.3 points or more, and coverage under 95%.
- **Portfolio row** (`cl_portfolio_row`): accounts, the share paying any bank or credit union, dollars, institutions placed, coverage, and the share of accounts paying each tier and each group. It carries no client identifier; whatever writes the benchmark adds the client and the period. Writing the benchmark file is not done here.
- **Slides** (three, appended to the layers slides): "This month's changes", "Who moved this month", "Triggers this month"; each declines with its reason when no prior pack was given. `ti/slides.json` lists them as keep.
- **Fix to the stage before it.** The build warning that a file "also carries ... rows" counted a blank transaction type as a rail and read "NAN rows"; a blank type is no longer reported.
- Tests: `tests/test_ti_competition_layers_compare.py` and the extended slide tests.
- **Not done:** Sheila does not yet find the previous month's pack by itself; the launcher would need to pass `--prior-pack`, which is a launcher change and its own pull request. A portfolio ledger file is not written.

### 2026-11-16 — Competition layers slides: the full set, drawn after the Competition chapter's own (`build/ars_pipeline/ti/deck/txn_layers.py`, `charts_layers.py`, `chapters_txn.py`, `slides.json`)

Summary: The Competition chapter now ends with the layers slides: how to read them, a summary, the layer ladder, a map of competitor branches near the client, the top institutions, **every institution paid in a ranked list**, six slides for each of the five main tiers, and fifteen whole-book slides. Every headline is computed from the figures it sits on; the chapter's own twenty builders are unchanged.

James Gilmore, 2026-11-16: "the visuals, the charts, the insight ... the list of competitors."

- **What is drawn.** Orientation (how to read the layers, summary, ladder, branch map, registry against institutions paid, top by dollars and by accounts); the full ranked list, 15 institutions a page; for each of Local, Regional, National, Digital and Other: who the money goes to, who pays (by group), movement in 90 days, depth, reach against depth, and profile cards; then the heat table of group by tier, every group against every tier, near-responders (ARS lens only), spend, PIN share and competitor share by month and group, institutions per account, recency, distance from a client branch, competition and attrition, the branch scatter, winback counts, coverage and the unplaced text, and the action register. About 55 slides for a client with every analysis available.
- **Headlines state the finding** and are computed: "National and digital institutions take 68% of competitor dollars; local institutions take 15%" is the figure, not a template. A client's own base is "members" at a credit union and "customers" at a bank, and "accounts" when the client's type is unknown; a competitor's base follows that institution's type.
- **A view the client's files cannot support declines with its reason and is hidden**, as every builder of the cut does: no closure dates (competition and attrition), no branch coordinates (the map), fewer than three institutions in a tier (that tier's slides), a client with no near-responders. Nothing is drawn as a zero.
- **Both lens decks.** The ARS lens draws responders, mailed non-response (with the near-responder split) and no mail; the ICS lens draws ICS account, direct mail, referral and not ICS.
- **Slide notes** name the client and say these slides are computed by the competition layers section and are not ported from the ARS v5 engine.
- `ti/slides.json` lists all 52 new titles as "keep" and in the Competition chapter's register. `COMP_BUILDERS` stays v5's twenty (the existing test pins it); the layers builders are appended to what the chapter draws. `Deck.helpers()` gains `lens` and `relabel`.
- Branch labels carry no decimal; charts use the cut's palette and type floor, and a bubble's label starts at its own bubble's edge so the chart layer's overlap check passes.
- Chart labels on a bar, a wedge or a heat cell are navy with a white stroke, never white: `tests/test_chart_colors.py` refuses a mark drawn in the canvas colour.
- Tests: `tests/test_ti_competition_layers_slides.py` (synthetic figures: every builder declines on an empty client and draws on a full one, the full list covers every institution once, the ICS lens, and the whole set through the real `Deck` helpers into a presentation).
- **Not done in this stage:** the month-over-month comparison slides.

### 2026-11-16 — Competition by layer: the analyses on the layered figures (`build/ars_pipeline/ti/transaction_intelligence/competition_layers_modules.py`)

Summary: The `cl_*` figures now carry ten analyses of who members pay and how: a monthly trend by group, 90-day movement, depth of wallet, institutions per account, recency, distance from a client branch, winback counts, closure after paying a competitor, a branch table, and the competitor branches near the client for a map. It adds figures only: no `comp_*` figure and no slide changes in this stage.

James Gilmore, 2026-11-16: "rich insights at every level."

- **Trend** (`cl_trend`): card dollars, active accounts, PIN share and competitor share by month, for the whole base and each group. Every month is a complete month inside the 12-month window the loader returns.
- **Movement** (`cl_movement`, `cl_tier_movement`): per institution, relationships (an account paying an institution) first seen in the last 90 days, last seen before that, and live in the last 30. The window is 12 months, so "new" is a floor and "stopped" counts long-quiet relationships; the slides say so.
- **Depth** (`cl_depth_tiers`, `cl_depth_institutions`): each relationship by the share of the account's card dollars it takes (under 5%, 5-20%, 20% or more); 20% or more is primary-relationship competition.
- **Institutions per account** (`cl_multi`), **recency** (`cl_recency`: live in 30 days, 31-90, 91-180, dormant), **distance** (`cl_distance`: competitor dollars by the distance of the institution's nearest branch to a client branch; a name on the universal list takes the distance of the registry institution it names, so a national with a branch next door is not counted as distant).
- **Winback** (`cl_winback`): heavy relationships still live in the last 30 days at a Local, Local (25-50 mi), Regional or State institution, by institution and group. Counts only: no account list is written.
- **Competition and attrition** (`cl_attrition`): closure in the second half of the window by whether the account paid a competitor in the first half, for any institution and for each tier, with the relative risk. An association, never a cause; the cohort is the accounts with card activity before the midpoint that had not closed by then. Needs the ODD's `Date Closed`; without it the build says so and the figure is absent.
- **Branches** (`cl_branches`): per ODD branch with 50 or more transacting accounts, the competitor share by tier and the 12-month closure rate. A branch is written as a person writes it: no decimal on a number ("309", not "309.0") and "(no branch)" when it is missing.
- **Map points** (`cl_map`): the client's branches and every competitor branch within the local radius, each carrying its institution's tier when the institution appears in the card spending.
- Each institution row in `cl_institutions` also carries its new, stopped and live counts and its heavy and mid depth counts.
- Tests: `tests/test_ti_competition_layers_modules.py` (synthetic matched rows, each analysis pinned to figures worked out by hand).
- **Not done in this stage:** the slides and the monthly comparison.

### 2026-11-16 — Competition by layer: every bank and credit union members pay, placed in a layer, split by group (`build/ars_pipeline/ti/transaction_intelligence/competition_layers.py`, `ti/txn_sections.py`)

Summary: The transaction figures now include `cl_*`, which finds banks and credit unions in the card file by matching against every FDIC and NCUA institution (not a list of about 100 names), places each in a layer, and splits the result by the account groups. It adds figures only: no `comp_*` figure and no slide changes in this stage.

James Gilmore, 2026-11-16: "we should be able to find all the competition ... national, regional, district, state, local."

- **Why.** On the lab check of one client the existing competition figures named 79 institutions from a fixed dictionary, while the card file held more than a thousand bank-and-credit-union-looking names: card text is cut near 22 characters and carries processor tags (`CU#`, `OBP*`), which defeated name matching (a configured credit union matched $34K while $321K of its own spend sat unmatched in the review queue). The Regional tier was empty and the Fed-district layer from v5's competitor book was not carried over.
- **How an institution is found.** The registry (`ti.core.market`, the FDIC and NCUA reference store the filed figures already read) holds every bank and credit union with its branches. A description is matched on whole tokens in `normalize_core`'s form, after the tag is dropped and a cut ending is repaired (`CREDIT UNIO`, `FEDERAL CREDIT`). A credit union matches as its stem plus CU or FED CU, never as a bare stem; a bank needs two words or BK. Marketplace tags (`SQ *`), venues named after a bank (an arena) and the client's own names are refused. A name that fits several institutions goes to the nearest only when it is more than 25 miles nearer, else it is left "Unresolved (ambiguous)".
- **Layers.** National (the universal list, or branches in 10 or more states), Digital, Local (a branch within 25 miles of a client branch), Local (25-50 mi), Regional (headquartered in the client's Fed district), State, Other, and Card-issuing banks (FDIC banks whose payments are card payments, shown apart for review). The thresholds are `competition_layers.DEFAULTS`, overridable per client with `CompetitionLayers` in the client config. The Fed district is the client's `FedDistrict`, else its state's primary district.
- **Scope.** Banks and credit unions only; lenders, auto captives, brokerages, payment apps and BNPL stay in the financial-services figures. Card rail only (PIN and signature): a file that also carries ACH or check rows says so in the build warnings, and transfers to institutions are not in the layers.
- **Groups.** Responders, mailed non-response, no mail; the mailed non-response split into near-responders (`NU 1-4` on a mailer's Resp column, below the response threshold) and no response at all; and, for an ICS client, ICS account, direct mail, referral, not ICS. Each tier row carries every group's accounts, percentage and dollars. Accounts do not add across tiers, so `cl_any` is the de-duplicated total.
- **Figures added** (`cl_scope`, `cl_base`, `cl_any`, `cl_tiers`, `cl_institutions`, `cl_review_queue`, `cl_coverage`, `cl_universe`): coverage is placed dollars over placed plus unplaced bank-like dollars, and the unplaced text is listed (60 names), never dropped. A client with no market record, no Fed district or no reference store says so in the build warnings and the affected tiers are not placed, never zeroed.
- The configured names in the client config (`LocalCompetitors`, `RegionalCompetitors`) are matched to the registry and kept as aliases; a name the registry does not know becomes an institution of its own in that tier.
- Tests: `tests/test_ti_competition_layers.py` (synthetic institutions and accounts; the look-alike descriptions that matched wrongly in the lab, the cut and tagged names that must match, tier placement, ambiguity, group partition, reconciliation).
- **Not done in this stage:** the analyses built on these figures (trend, movement, depth, recency, attrition, branches, winback), the slides, and the monthly comparison; each is its own stage.

### 2026-11-16 — Transaction loader reads the 6.0.11.0 export: `DDA Account`, `Description1`, `External Transaction Code` (`build/ars_pipeline/ti/transaction_intelligence/loader.py`)

Summary: A client whose monthly transaction files use the 6.0.11.0 header now loads with an account, a transaction type and a description on every row; before, all three were empty on every row, so the Transaction Intelligence cut read no card rows for that client.

James Gilmore, 2026-11-16: "build everything completely."

- **What was wrong, found by reading one client's cached files.** The files carry a pipe banner and then a named tab header: `Transaction Date`, `DDA Account`, `External Transaction Code`, `Transaction Amount`, `MCC Code`, `Description1`, and a second `External Transaction Code`. The loader's header map had none of `DDA Account`, `Description1` or `External Transaction Code`, so those columns were read as extras: in all 11 cached months 100% of rows had no account and no transaction type, and a build reported 0 personal card rows.
- `DDA ACCOUNT` is read as the account, `DESCRIPTION1` as the merchant text, and the **first** `EXTERNAL TRANSACTION CODE` (the rail: `PIN`, `ACH`, `CHK`) as the transaction type. The **second** column of that name is the numeric code and is read as `transaction_code`, never as a second type column. A header that names the same field twice keeps the first and reads the rest as extras.
- A cached parquet whose account column is empty on every row is discarded and the raw file read again, with the warning "no parseable dates or no accounts". Without this, the months already parsed with the old header would have been served from the cache.
- No figure moves for a client whose files already parsed: the single-account-header layout reads exactly as before (`test_a_layout_with_one_account_header_is_unchanged`).
- **Not done:** this layout carries ACH and check rows as well as card rows, so the transfer-rail rules in the competition and leakage sections apply to it; they have not been checked against a build of that client's real files.
- Tests: `tests/test_ti_loader_dda_header.py` (synthetic rows).

### 2026-11-16 — User guide: Transaction Intelligence and the mail lists (`scripts/launchers/ARS Deck User Guide.html`)

Summary: Documentation only. Based on `docs/financial-services-guide`, which sits on the Financial Services stack; **describes what that stack delivers, so it should merge after it.** The copy on the share is released from this file (Aaron's release), so the share is unchanged until then.

- New section **Transaction Intelligence and the mail lists**: the `<id>-<period>-TI-Lists` folder beside the deck, the master list and how to use it, the blank `cif` column, the personal-accounts base, and the three words on the slides (any leakage, addressable, adjacency).
- Where things are: a row for the lists folder. Terms: any leakage, addressable, master list, review queue. If something goes wrong: the deck is in Outputs but the lists are not. Contents and the Sheila panel paragraph link to the new section. Footer date 2026-11-16.
- A new generated page, `docs/financial-services.html` (`scripts/build_financial_services_guide.py`), is the full reference; the guide points CSMs to Aaron for the current copy.

### 2026-11-16 — The Transaction Intelligence build now puts the mail lists in Outputs beside the deck (`scripts/ars_launcher.py`)

Summary: Based on `feat/ars-ti/fs-07-dictionary-v7` (stacked on PR 163). **A launcher change (`build_ti`), which Sheila's button depends on: for Aaron's review.** The deck delivery is untouched.

- **What was wrong.** `ti_build` writes the lists, the review queue and the slide ledger into the staging folder, and `build_ti` copied only the validated `*.pptx` out, so a CSM never saw any of them (found while documenting where the lists land).
- **Now:** after the deck is delivered, `ti_lists_to_outputs` copies `lists/` (one CSV per category, `finserv_master_list.csv`, `finserv_review_queue.csv`) and `ti_slide_ledger.csv` to `Outputs/<CSM>/<id>-<period>-TI-Lists/`. A folder already there for the same period is archived under the CSM's `_Archive`, never overwritten, the same way a superseded deck is.
- **A problem copying the lists is a warning, never a stop,** and never un-delivers the deck.
- Tests: four in `tests/test_ti_launcher.py` (delivery, archive on rebuild, no lists, a copy failure). The seven tests in `test_ti_launcher.py` and `test_companion_deck.py` that raise `SystemExit` from `rpe_env` with an empty data root fail the same way on clean `main`.

### 2026-11-16 — Financial-services dictionary v7: 14 names read from 1798's review queue (`build/ars_pipeline/ti/dictionaries/financial_services_patterns.json`)

Summary: Based on `feat/ars-ti/fs-06-portfolio-ledger` (stacked on PR 163). **Moves figures**, so it is its own PR: more rows match, no matched row changes category.

- **Why these names.** The review queue (descriptors the dictionary missed, by dollars) on 1798's October 2026 file was $1.14M; its top rows were consumer-finance lenders, insurers and a crypto on-ramp. The depository names in the same queue (Nusenda, Mountain Star, Raiz, White Sands, Hughes, US Eagle) are Competition's, not added here.
- **Added (14):** Payday / Small-Dollar Loans: World Finance, World Acceptance, Sun Loans, Security Finance, Republic Finance, Regional Acceptance, Heights Finance. Buy Now Pay Later: Snap Finance. Insurance: Fred Loya, Foremost Insurance. Crypto: Transak, Trust Wallet. Mortgage: Bilt Mortgage. Auto Loans: Stellantis Financial. Names already in the dictionary (Mariner, Lendmark, OneMain, Chrysler Capital) were not repeated.
- **Effect on 1798, October 2026 (one month):** 1,765 rows ($338K) newly matched: Payday 983 rows / $158K, Insurance 611 / $78K, Crypto 15 / $34K, BNPL 127 / $27K, Mortgage 10 / $23K, Auto 19 / $18K. **Accounts with any leakage 13,694 to 14,393 (+5%).** No row that matched before changed category. Every newly matched descriptor was read.
- Lookalikes stay unmatched (tested): World Market, Sun Valley Hardware, Security Storage, Republic Services, Regional Medical Center, Snap Fitness, Heights Bakery.
- Tests: `tests/test_ti_finserv_dictionary_v7.py` (21).

### 2026-11-16 — A slide ledger and a portfolio row beside every TI build (`ti/ledger.py`, `ti/portfolio.py`, `ti_build.py`)

Summary: Based on `feat/ars-ti/fs-05-institution-view` (stacked on PR 163). Writes two small files beside the decks; **changes no slide and no figure.** A failure writing them is printed and never costs the decks.

- **`ti_slide_ledger.csv`:** every slide of the Transaction Intelligence and Competition chapters with its status (`drawn`, `merged`, `hidden`, `tossed`) and the reason, so nothing leaves the deck without a line (James reviews the whole deck and needs to see what was removed). Today's selection file: 59 slides, 27 drawn, 14 merged into 7 pairs, 18 tossed in `ti/slides.json`; `hidden` comes from the client's own declined slides.
- **`ti_portfolio_row.csv`:** one row for this client and data month (any / addressable / adjacency leakage rates and dollars, coverage, review-queue dollars, accounts at a named depository). The Competition columns are added to `portfolio.COLUMNS` when that chapter's registry lands.
- **The shared table is opt-in.** If `RPE_TI_PORTFOLIO` names a file, the row is also upserted there (the same client and month replaced, other clients and any columns a newer build added are kept). The build never chooses a shared location itself; where the table lives is Aaron's call.
- Tests: `tests/test_ti_ledger_portfolio.py` (18).

### 2026-11-16 — Financial services x named institution: who holds the product members pay for (`ti/transaction_intelligence/institution_view.py`, `txn_sections.py`, `chapters_txn.py`)

Summary: Based on `feat/ars-ti/fs-04-trend-depth` (stacked on PR 163). A new section, `institution_view`, runs right after `competition`. Adds figures; **changes no slide and no existing figure.**

- **`fininst_by_category`:** per leakage category, accounts and dollars, and how many sit at a named national, regional or local bank or credit union. **`fininst_matrix`:** the top category x institution pairs.
- **Both views count the payment; they are never added** (James). Competition counts `NUSENDA CU LOAN PMT` as Nusenda; Financial Services counts it as a loan. This is a cross-tab of the two, not a third total: every pair's dollars are already inside the category's dollars (tested).
- **A floor.** The match uses what Competition is configured with today (the universal list plus the client's regional and local names). A depository in neither is not found; the Competition registry is what closes that.
- **1798, October 2026:** 867 personal accounts at a named depository; Insurance at USAA 511 accounts / $171K; Credit Cards at Capital One 226 / $47K; Auto Loans at TD Bank 24, Capital One 23, Wells Fargo 12. Buy Now Pay Later, Personal Loans and Payday: none (fintech lenders, not banks).
- Depository tiers only (`National Bank`, `Regional Bank`, `Local Bank / CU`); card issuers, captives, brokerages and ecosystems are not named here.
- Tests: `tests/test_ti_finserv_institution_view.py` (9). The TI group passes except the four `test_ti_launcher.py` tests that fail the same way on clean `main`.

### 2026-11-16 — Financial services: a monthly series per category, a three-month trend, and the products leakers hold with us (`ti/transaction_intelligence/financial_services.py`)

Summary: Based on `feat/ars-ti/fs-03-definitions-coverage` (stacked on PR 163). Adds figures; **changes no slide and no existing figure.**

- **`fin_months`, `fin_monthly`:** for every category, accounts paying and dollars in each month of the window. The month axis is the file's months, so a month with no match reads zero instead of disappearing.
- **`fin_trend`:** last three months against the three before (dollars and % change) per category, from six months of data; `peak_month` from twelve. A category that spikes seasonally (insurance renewals, tax) should be read against `peak_month`, not the three-month change.
- **`fin_leakers_hold`:** for each addressable category with 20+ leakers, the top three products they hold with us (ODD `Prod Desc`), so a list can say what to offer.
- **Not built:** marking mail months on the series needs the mailing calendar, which is not in these figures; charts and slides for the series are for Aaron.
- Tests: `tests/test_ti_finserv_trend.py` (7), including the empty-month case a first draft got wrong.

### 2026-11-16 — Financial services: one printed definition of "leaking", and a coverage figure (`ti/transaction_intelligence/financial_services.py`, `finserv_report.py`, `ti_build.py`)

Summary: Based on `feat/ars-ti/fs-02-lists-master` (stacked on PR 163). Adds figures and a build-log read-out; **changes no slide and no existing figure.** Slide wording is for Aaron (see below).

- **`fin_definitions`:** "any leakage" (the headline) and "addressable" (the by-lens table) side by side, each as accounts, % of the base and dollars, with the base size and the accounts in the file; adjacency (P2P, fintech wallets) reported apart and never added. On 1798 October 2026 these are 26.9% and 18.6% of 49,615 accounts; the deck's 42% and 18% are the same two definitions over twelve months.
- **`fin_coverage`:** matched rows and dollars as a share of the file, card vs transfer rows, whether wallet share can be computed (it needs the ACH/check rail), and the review-queue dollars. 1798 October: 8.8% of rows and 15.9% of dollars matched, $1.14M in the review queue.
- **`finserv_review_queue.csv`:** the whole review queue (634 descriptors on 1798), written beside the lists when `lists_dir` is set. The deck still shows the top rows; this is for dictionary work.
- **Build log:** `finserv_report.lines` prints both definitions and the coverage line after the v5 read-outs. `sections_report.py` is a v5 port and is untouched.
- **For Aaron, not built:** the headline slide's sub-line could print both rates and the base. It is Sheila-reviewed wording, so it is left as it is.
- Tests: `tests/test_ti_finserv_definitions.py` (8).

### 2026-11-16 — Financial-services mail lists: every category, one master list, and the build now writes them (`ti_build.py`, `ti/transaction_intelligence/financial_services.py`, `lens.py`)

Summary: Based on `feat/ars-ti/fs-01-finserv-dictionary-repair` (PR 163); merge that first. Adds files; changes no figure on a slide.

- **The lists were never written.** `financial_services.compute` wrote its lists only when `ctx.shared["lists_dir"]` was set, and nothing in the build set it. `ti_build.compute_pack` now takes `lists_dir` and `main` passes `<out dir>/lists`. This also turns on the lists Competition already knew how to write (`competition_*.csv`); they are v5's files, unchanged.
- **A list for every category, not only the 16 addressable ones** (22 now). A category nobody is in gets its header only, so the file set does not change month to month.
- **`finserv_master_list.csv`:** one row per account per category: `acct_id`, `cif`, `list_type`, `kind`, `addressable`, `tier`, `txns`, `dollars`, `wallet_share`, `last`, `mailable`. Rows are the personal-account base the headline counts.
- **`cif` is blank today.** No client file carries a member key (`ti/core/facts.py`). `compute` takes an optional `cif_map` and `txn_sections` reads it from `ctx.shared["cif_crosswalk"]`; when a crosswalk is loaded there it fills with no other change.
- **`mailable`** is the ODD's `Mailable?` (now kept in the lens attributes), or `unknown` for an account the ODD does not list.
- Checked on 1798, October 2026 card file: 22 lists, 36,716 rows, master equals the sum, no account twice in a category.
- Tests: `tests/test_ti_finserv_lists.py` (11).

### 2026-11-16 — Financial-services dictionary v6: one category per pattern, generic descriptors are never the provider, payday lenders and known misses added (`build/ars_pipeline/ti/dictionaries/financial_services_patterns.json`, `ti/transaction_intelligence/financial_services.py`)

Summary: A change to what the Financial Services figures count, so it is its own PR (COLLABORATORS: a change to what a figure computes). Found by auditing the chapter and re-running 1798's October 2026 card file before and after. No Competition code changed; Competition reads the same matcher, so a descriptor that moves category here moves there too.

- **Generic descriptors published as a provider.** `CARD PAYMENT`, `AUTO LOAN`, `LOAN PAYMENT`, `AUTO FINANCE` and `INS PREMIUM` showed in the who-they-pay tables as if they were lenders. The dictionary now lists `generic_descriptors`; they keep their category and publish as `(unnamed)`. On 1798: 120 rows relabelled, none left.
- **16 patterns sat in two categories** (SOFI BANK, SYNCHRONY BANK, SALLIE MAE BANK, WEALTHFRONT, SANTANDER CONSUMER, LOAN DEPOT, EMPOWER, MARCUS, ACORNS, FIDELITY NETBENEFITS, three PAYPAL forms). Each is now in the more specific product category. These are judgment calls; review them before merging.
- **Added:** bank + AUTO / MTG / MORTGAGE patterns for PNC, USAA, Wells Fargo, Bank of America, US Bank, Truist, Fifth Third, Regions, Citizens (so `WELLS FARGO AUTO` is an auto loan, not an online bank); DISCOVER CARD, CREDIT ONE, LENDINGCLUB, GOLDMAN SACHS BANK, DAVE COM; a new addressable leakage category, **Payday / Small-Dollar Loans** (Advance America, Speedy Cash, Check N Go, Ace Cash Express, Plain Green, Check Into Cash, OppLoans).
- **Effect on 1798, October 2026 (one month):** matched rows 183,157 to 183,360; accounts with any leakage 13,637 to 13,694; 203 rows ($55K) newly in Payday; 16 rows moved from Online Banks to Auto Loans; 1 row Financial Advisory to Retirement. Every new payday and Wells Fargo match was read and is a real lender.
- Categories 21 to 22, so a deck's category count and any hard-coded category list move with it.
- Tests: `tests/test_ti_finserv_dictionary_v6.py` (25 new). The TI group passes except four `test_ti_launcher.py` tests that fail the same way on clean `main` with an empty data root.

### 2026-11-09 — ILS review reader: every cover style, and a plain reason when a review's figures are pictures (`build/review_page/ils_review_pack.py`)

Summary: Live Review's ILS reader now reads the client's name and date from all four cover styles in use, and says when a review's tables are pictures instead of calling it "not an ILS Program Analysis"; it still reads the same 5 of the 46 reviews on the share, because the other 41 hold their figures as images.

Aaron, 2026-11-09: "teach the reader the other review layouts."

- **What was wrong, found by running the reader over all 46 reviews on the share.** 18 failed on the cover (the line it needed is not on the cover of the 2026 layouts, which print the title later, with stray spaces in "PARTNERING FOR SUCCESS", or on the older ones carry only the legal notice) and 23 on "fewer than three tables". With the covers fixed, **no review gained a pack**: the other 41 are the analysis team's current decks, whose KPI rollup, peer comparison and monthly tables are pasted in as pictures, so there is no text to read a figure from. What the text layer still gives them is the institution page (39 of the 41) and the consultant's opportunity bullets (31 of the 41), never a number the page could trace.
- Cover: the title is searched on the first three pages in all four styles ("Partnering for Success <client> <date>", "PARTNERING FOR SUCCESS · ANNUAL REVIEW ILS® Program Analysis <client> <date>", "ILS Program Analysis <client> <date>", both phrases together). A cover with no title takes the client from the file name and has **no day**: the pack carries `review_period` (the file name's month) and the page says "the July 2026 review", never a day it was not given. `title_from` records which.
- A review with fewer than three text tables is refused with the reason ("only N of the review's tables are text: the rest are pictures in the PDF"). Live Review's message for a client whose review is on the share but has no pack now says that, not "not on the share yet". The three-table bar is unchanged, so no near-empty pack is written.
- **Not done, and Aaron's call:** reading the pictures (OCR: a new dependency, and every figure would still have to reconcile with its total), packing the institution page and bullets alone, or taking the ILS figures from the data pull with `build/ils_analysis`, which already builds the deck from a pull (1821 was built that way on 2026-11-09).
- One file-name oddity on the share: 1677's review is named 2022.02 but its cover is dated January 30, 2023.

### 2026-11-06 — ILS review PDFs go on the share, and Live Review's ILS section is offered from Sheila

Summary: Each client's newest ILS Program Analysis review PDF is now copied to the CSM_Reporting share and read into the figures Live Review shows, so any CSM can open the ILS pages from Sheila without the OneDrive Clients library. The ILS pages are now offered from Sheila.

Aaron, 2026-11-06: "put ILS review PDFs on the share" (the ILS source decision left open when Live Review first opened from Sheila).

- New input folder `Inputs/ILS Reviews/<id>/` (`rpe_env.INPUT_KIND_DIRS["ILS reviews"]`, never scanned by the watch). `scripts/land_ils_reviews.py --from <Clients library>` copies the newest review per client from its `ILS Delivery` folder, copy-only: nothing deleted or overwritten, an older review stays beside a newer one, a same-name file at another size is reported and left.
- The same run reads the review into `Build Artifacts/ils_analysis/review_packs/<id>_ils_review.json`, so a CSM's PC reads that pack and parses no PDF. A review whose tables do not reconcile is landed and reported with no pack, and a client with a pack that cannot be refreshed keeps the old one.
- `live_review_ui.EXCLUDED_PROGRAMS` is now empty: ILS is on Sheila's Live Review. The card's readiness list names the ILS review for a client that has one, and for a client the roster lists on ILS that has none yet.
- A page for a client with no ILS pack says the review is not on the share yet and to ask Aaron (it used to say to run a Python script).
- The ILS pages show the review's own date and its data-through date and do not change with the period the page is opened for, so a client whose newest review is old (the oldest newest is 2018) shows an old review.

## 2026-11-06 — Live Review opens from a client's page in CSM Sheila (prototype)

### 2026-11-06 — Live Review opens from a client's page in CSM Sheila (prototype)

Summary: A CSM can now open Live Review for a client from the client's page in Sheila, with a Live Review card (Open, Stop and what is ready), instead of a command in a terminal. It is still a prototype, the peer comparisons show client numbers only, and the ILS section is not offered yet.

Aaron, 2026-11-06: "what would it take to let other CSM create these?", then "start with the Sheila button and release, include peer comparisons with the client number only. LR stays in prototype status."

- `scripts/live_review_ui.py` runs Live Review's server inside Sheila's own process on a thread. It is not a build job: it takes no place in the build queue and not `build.lock`, so a review held open for an hour does not stop the PC's builds. Building the page reads the share and can take minutes, so Open returns at once and the card shows "Building the page" until it is ready; the page then opens in the CSM's browser.
- The traceability audit still refuses to serve a page with a figure that traces to no pack (the card lists the figures); a peer is a dot whose hover gives its client number and nothing else.
- ILS is held back from this door (`EXCLUDED_PROGRAMS`) whether or not a build of Live Review has it; its section reads a finished review PDF that not every CSM can see. Decision pending.
- `scripts/sheila_hub_live.py` is the card; `ars_launcher_web.py` adds the `live` block to a client's status (file presence only; a failure never costs the RPE status) and the `/api/live/*` routes behind Sheila's token.
- `tests/test_live_review.py`: the old "Sheila does not know about it" test now says Sheila reaches it only through `live_review_ui`. `tests/test_live_review_ui.py` is new.
- Reaches CSM PCs with the next release (the release already mirrors `scripts/` and `build/`); nothing about the release script changed.

## Changes, newest first

This section was headed "Unreleased" until 2026-10-12, and nothing ever moved an entry out of it:
there is no release-tagging step. What is released is what `Tools\RPE\RELEASE.txt` names, and this
file travels with the code, so Sheila's change log page shows that stamp above these entries.

### 2026-11-09 — Slide Review: a comment or a cleared vote no longer fails to save (`scripts/slide_votes.py`, `scripts/sheila_hub_votes.py`)

Summary: In Slide Review, typing a comment on a slide before choosing Keep, Delete or Appendix no longer shows "Couldn't save that: a vote is keep, delete or appendix", and the Appendix click that followed it is no longer lost. Clearing a vote on a slide with no star or comment now saves too, and a cleared vote is not counted in the Summary.

Issue #158 (James Gilmore, 2026-11-06): choosing Appendix on a slide with a comment showed the error. The comment was saved on blur, with no vote, and the share refused a save that had neither a vote nor a star, which also refused clearing a vote. A comment is now saved on its own, and the row is not repainted while the comment is saved, so the click on a vote button beside it still lands. A stored document with no vote, star or comment counts as cleared: it does not add a voter or a row to the Summary, and the CSV labels a comment with no vote as "comment" rather than "star".

- Reported in CSM Sheila: slide review on the Reported page.

### 2026-11-06 — Live Review: the side bar's list scrolls under its border, not over it (`build/review_page/static/live.css`)

Summary: In Live Review's side bar, the screen names now slide under the bar's top edge as the list scrolls, instead of crossing it.

Aaron, 2026-11-06: "on the LR side bar, the item labels should slide under the slide bar border, not over it."

- The bar's lit top edge was an inset shadow, which is painted beneath the content, and 18 px of padding above the first item was part of the scrolling area, so a scrolled label crossed the edge and showed in that strip. The edge is now the border, there is no padding to scroll into, and the old padding is two spacers that scroll away with the list. The phone's bottom bar is unchanged.

### 2026-11-06 — Contact Us slide: phone and email are centered under the name (`build/shapes.py`)

Summary: On every deck's Contact Us slide the phone number and email address now sit centered under the contact's name, with the small icon to the left of each line.

Aaron, 2026-11-06: "placement for phone and email should be centered under the name." `draw_contact_slide` used to center the icon-and-text pair as a unit with the text left-aligned, so each line's words started at a different place and sat off the name's center line. The text box is now centered on the name's column and its paragraph centered; the icon hangs off the text's left edge. A missing phone still lets the email take its row. `tests/test_contact_slide.py` pins the centering for one and two contacts.

### 2026-11-06 — Live Review takes the Burgard Finances dashboard's blue glass colors in place of orange (`build/review_page/static/live.css`, `live.js`)

Summary: Live Review no longer uses orange to mark what is selected. It now uses the blue accent, black selected pill and blue-teal background of the Burgard Finances dashboard, in light and dark.

Aaron, 2026-11-06: "i don't like the orange highlight. use the color scheme from my financial dashboard." The selected program tab, the selected screen, the page mark, the sidebar and bar highlights, a selected table row, this client's dot and legend in the peer plots and a single highlighted bar all wear the accent (`#0E6FB0` light, `#58B6EC` dark); the selected pill in a segmented control is black in light mode and near white in dark; the page ground is the dashboard's blue-teal gradient. The second series color in a chart is the dashboard's amber for money out (`#D08A1A`, `#E5B15B` in dark), not the old CSI orange. The title card shown when the story moves to another product keeps its deck artwork (the orange wedge); its progress track uses the accent. Program tag colors (REMS in rust) are unchanged.

### 2026-11-06 — Live Review: an ILS section built from the client's latest ILS Program Analysis review (`build/review_page/programs/ils.py`, `ils_review_pack.py`, `scripts/ils_review_pack.py`)

Summary: Live Review has a new ILS program that shows a client's latest ILS review as four pages: program summary, fees and losses, how accounts use the program, and how the client compares with its peers. A script reads the review's PDF into a pack first, and refuses a table that does not add up.

Aaron, 2026-11-06: "build a LR page for client 1539 using their last ILS analysis review" (Client 1539's July 18, 2026 review, data through June 25, 2026). The review is a deck, so `scripts/ils_review_pack.py <review>.pdf` reads its text tables (institution, peer comparison, account utilization, mature accounts, the two 12-month periods and their annual comparison, the OD risk metrics) into `Build Artifacts/ils_analysis/review_packs/<id>_ils_review.json`; the 12 months of each period must add to the annual row and the utilization tiers to their total, or nothing is written. The page derives only differences (a percent change, points apart) and records each; the review's own commentary and opportunity analysis are quoted in the Sources panel, not restated as claims. Every screen says the figures are the review's date, whatever period the page is opened for. The review's charts are pictures and are not on the page. Fee changes are stated with both figures and no cause, because the +/-2% movement wording is about what the program did and a price cut is not that. New `pct2` format (two decimals) for a default rate, which a one-decimal percent shows as 1.4% against a prior 1.69%.

### 2026-11-06 — Inputs/ILS Analysis gets a naming convention and a tool that applies it (`scripts/ils_analysis_inputs.py`, `docs/ILS-ANALYSIS-INPUTS.md`)

Summary: The ILS Analysis inputs folder now follows one layout: a folder per client number, a folder per data pull named by its date, extracts named `<id>_<kind>_<yyyymmdd>`, and the analysts' workbooks kept by name under an `analysis` folder. A tool applies it, and it can undo what it did.

Aaron, 2026-11-06: "clean up the file names in Inputs\ILS Analysis and create a naming convention and organization system for those files going forward." The folder was a copy of the analysis share's small files with dozens of spellings of a pull folder (`DataPull_202209`, `Data Pull 2017-07-13`, `2015_08 Redwood`, `DataPull_2024.11.5 1155 winsouth`) and half a dozen of an adjustments file. The extract kinds are the names the ILS Program Analysis builder finds, so a pull folder can be handed to it as it stands. Nothing is deleted or overwritten, every move is listed in `Build Artifacts/ils_analysis_inputs/renames-<stamp>.csv` first, and `--undo` restores it.

### 2026-11-06 — ILS analysis deck: "About this data" slide after the agenda, no "As of" pill on every slide (`build/ils_analysis/ils_review/client_slides.py`, `build.py`)

Summary: The ILS Program Analysis deck no longer repeats the "As of" date at the top of every slide. A new slide 3, "About this data", gives the as-of date, when each extract was pulled, and four size figures: accounts pulled, open accounts, branches analysed.

Aaron, 2026-11-06: "we don't need to repeat the same data on the ILS deck every slide, especially on the Agenda slide. We can add a slide outlining when the data was pulled at the top with some key summary metrics." The pull dates are the date stamps in the extract file names and the counts are the rows read, so the slide cannot disagree with the slides after it. The Data Notes slide's subtitle no longer repeats the date either. Other slides' subtitles still name their own window ("trailing 365 days to ...").

### 2026-11-06 — ILS analysis deck: cover logo at the bottom right, no client numbers on the peer slides (`build/ils_analysis/ils_review/build.py`, `peers_slides.py`)

Summary: On the ILS Program Analysis deck the client's logo now sits at the bottom right of the title slide, balancing the CSI mark at the top left. The peer comparison slides no longer print other clients' numbers, and the orange dot is named with the client's own name instead of "This client".

Aaron, 2026-11-06: "move the client logo to the bottom right to balance against the CSI logo in the top left"; "For the power point version, don't show Client IDs since we can't hover to show them. Also, where it says 'this client' use the actual client's name." The strips no longer label the highest and lowest peer, the legend reads "Another client / Middle half of peers / Median / <client name>", and the "how to read it" line describes the shaded band and the median. The speaker notes and the figure sidecar still carry every peer's number and value. Live Review is unchanged: it shows a peer's number on hover.

### 2026-11-05 — ILS Program Analysis deck: four-part agenda, matrix in the appendix, and the ILS consultant on Contact Us (`build/ils_analysis/ils_review/`)
Summary: The ILS Program Analysis deck now follows Aaron's agenda (Industry Update, Program Performance, Observations and Recommended Actions, Appendix and Matrix Validation), with no description lines, the matrix moved into the appendix, and the ILS consultant's card beside the CSM on Contact Us.

"use these agenda items and remove the descriptions of the agenda items" (Aaron, 2026-11-05). Each part has one divider with no subtitle; the story's three-act dividers are gone, so the slide count is unchanged. Industry Update now comes first. Observations and Recommended Actions holds the slides that explain what drives the numbers (exceptions, eligibility, Reg E, branches, where the limit calculates, performs and pulls back); no recommended actions are written, those are the consultant's call. The matrix and communication strategies are built after Contact Us, ahead of the appendix detail. `--consultant "Name|Title|Phone|Email"` adds a second Contact Us card (Tim Barrett, from Aaron's Outlook directory); without it the slide carries the CSM only, as before.

### 2026-11-05 — ILS Program Analysis deck: large-book figures fit their tiles (`build/ils_analysis/ils_review/client_slides.py`, `branch_slides.py`)
Summary: The ILS Program Analysis deck now shrinks the six headline figures to fit when a client's numbers are large, and shortens long branch names in the highest and lowest tiles, so client 1670's deck builds with no layout failure.

Found building client 1670 FCU (1670): "$35.43M" wrapped inside its tile at 30 pt and "Cohoes - 219 Ontario Street" ran out of its branch tile. The headline tile now takes the largest size (30 down to 20 pt) at which both values stay on one line, measured with `textfit`, and the branch tile label is cut at 16 characters.

### 2026-11-06 — CI runs the unit suite on parallel workers (`.github/workflows/tests.yml`, `requirements.txt`)

Summary: The GitHub test check now splits the unit suite across the runner's CPUs (pytest-xdist), so a pull request's check finishes sooner. No deck, figure or slide changes.

Aaron asked for a more efficient workflow after running out of Actions minutes. `pytest -n auto` passed the whole suite locally (3,835 passed, 29 skipped) with two workers, so no test shares state. `requirements.txt` gains `pytest-xdist==3.8.0`; the workflow adds `-n auto`.

### 2026-11-05 — Deposits chapter: daily deposits, and what is spent in the days after a deposit, for every spend category (`build/ars_pipeline/ti/core/deposits/daily.py`, `build/ars_pipeline/ti/monthly_analysis/deposit_daily.py`, `build/ars_pipeline/ti/odd_sections.py`, `build/ars_pipeline/ti/chapters/deposits.py`, `build/ars_pipeline/ti/deck/deposit_slides.py`, `build/ars_pipeline/ti/deck/charts.py`, `build/ars_pipeline/ti/slides.json`, `tests/test_ti_daily_deposits.py`)

Summary: The Transaction Intelligence Deposits chapter now has the deposits file per calendar day (deposits, dollars, accounts), its weekday and day-of-month pattern, and, for accounts in both the deposits and the transaction file, how much of each spend category goes out within 0-3 days after the account's own deposit against an even spread. Five new slides; each declines with its reason when a file is missing.

James, 2026-11-05: "we should have daily [deposit] amounts (aggregate count and amount), we could tie up with large txns around bnpl or something", then "i meant daily deposit amounts (the daily aggregate amount)", and "r7 daily deposit amount could be overlayed with any and all spend categories".

- Daily series (`dep_daily`, `[date, deposits, dollars, accounts]`, at most 366 days): every calendar day from the file's first to its last date, a day with nothing posted counted as zero, credits only. With the average and median day, the weekday and day-of-month tables (`% of the average day`) and the top ten days.
- Deposit timing (`dep_timing`): for every category (card merchant categories, financial-services categories including Buy Now Pay Later, all outflows, and large transactions), the share of its dollars spent 0-3 days after a deposit, the share an even spread would put there (each account's covered days over its observed days, weighted by its dollars in the category) and the ratio of the two. The ratio is stated only on 30+ accounts and 200+ transactions; the base is in the table and on the slides.
- "Large" is the account's own: above its 90th-percentile outflow, for accounts with 10 or more outflows in the window.
- Overlay series (`dep_daily_by_category`, `{category: [[date, txns, dollars], ...]}`, days with activity only): every category that reaches the base, at most 20, so the deck can draw deposits against any of them.
- Slides: "Deposits, day by day", "What is spent after a deposit" (every ranked category), and the overlay for the two most deposit-timed categories and for buy now, pay later. With no deposits file all five decline "no deposits file"; with no transaction file the four timing slides decline "no transaction files for this period"; a short transaction load declines them as "What arrives against what leaves" does.
- Not changed: the eleven existing deposit slides, their figures, and the transaction chapters' figures. The timing reads the categories the Transaction Intelligence chapter already computed.

### 2026-11-05 — A field trace of the transaction file, rebuilt from the code (`scripts/ti_field_trace.py`, `docs/ti_field_trace.md`, `docs/ti_field_trace.json`, `tests/test_ti_field_trace.py`)

Summary: A trace of every transaction-file field, showing which Transaction Intelligence analyses and slides use it, is now generated from the code, and a test fails when it is out of date. No figure changes.

James, R10: "id really like to trace each individual field in the transaction file by analysis." A hand-kept list would be wrong the first time an analysis changed, so the trace is generated from the source and a test fails when the checked-in copy no longer matches. No figure, slide or loader rule moves.

- `scripts/ti_field_trace.py` reads the loader, the analyses in `ti/transaction_intelligence/`, the section driver `ti/txn_sections.py` and the slide builders in `ti/deck/txn_*.py` with `ast` (nothing is run) and follows each field by data flow: loader column and header aliases, the functions that read it, the pack keys computed from it (with `key_prefix` expanded per caller: fin_, finb_, comp_, compb_, mch_, mchb_, beh_, ic_, rel_, and the business subsets filtered as `txn_sections` filters them), the hand-offs between sections, and the slides (titles from `chapters_txn.TITLES`) that draw each key. ODD columns the analyses read are traced the same way.
- `docs/ti_field_trace.md` (CRLF) has one table per field plus a key-to-slide table; `docs/ti_field_trace.json` holds the same data. Today: 13 positional columns, 8 kept and all 8 read; 358 pack keys, 61 slide builders, 17 ODD columns. Anything the scan cannot resolve is listed under Unresolved (7 items: frames handed to `ti/core` and `monthly_analysis`, two whole joins of the lens attribute frame, and `filed`'s keys), never dropped.
- `tests/test_ti_field_trace.py` fails when the trace is stale (run `python scripts/ti_field_trace.py`), when a kept field is read by no analysis, and when an analysis reads a transaction column the loader does not keep unless it is in the test's `DERIVED_COLUMNS` allowlist with a reason (today only `merchant_key`).

### 2026-11-05 — One window for every file: the ODD and the deposits file end with the last completed month too (`ti/core/odd_transform.py`, `odd.py`, `deposits_input.py`, `ti_build.py`, `scripts/ars_launcher.py`)

Summary: In Transaction Intelligence the ODD and the deposits file now stop at the same last completed month as the transaction files, and the Sheila files-on-hand check uses the client window length.

James: the last-N-completed-months rule "should apply to all files". The transaction files took it
on 2026-11-04; the ODD and the deposits file still ran to whatever they carried.
- ODD: transaction-track month columns (PIN/Sig $ and #, MTD, Spend, Swipes) dated after the window's
  last month are left out before anything is computed, with a warning naming them, so the data month
  and every rolling total (last 3-mon, last 12-mon) stop at the end of the previous month. The
  mail/response track runs a month ahead by design and is kept. An ODD whose newest month is not the
  window's last month is warned.
- Deposits: days outside the window (the last N completed months) are left out and counted; a file
  that stops short of the window end is warned.
- Launcher: the files-on-hand check reads the client's N (`TxnWindowMonths` in clients_config, or
  `TI_WINDOW_MONTHS`), not a fixed 12; a bad value stops the check and says where it came from.
- Not changed: measures defined by a fixed span keep it (accounts opened in the last 12 months, L12M
  take rate, 12-month closure rate, cohort 12 months on); they now end at the window's end.

### 2026-11-04 — TI transaction window is the last N completed months before the cycle (`ti/window.py`, `ti_build.py`, TI deck copy)

Summary: Transaction Intelligence totals now cover the last N completed months before the cycle (12 by default), rows outside that window are left out with a warning, and slides name the real window instead of a year.

James: "it has to be the Last N completed months. these will run on the 4th or later every month, it
will always include through the end of the previous month." The window was 12 months ending at the
ODD's newest month, and rows were never filtered by date, so a file carrying a few days of the next
month put them in the figures. Now:
- The window ends on the last day of the month before the cycle (cycle 2026.11 runs through 31 Oct
  2026). N is 12 by default; `TxnWindowMonths` in the client config or `TI_WINDOW_MONTHS` for a run
  sets 1, 3, 6, 18 or any whole number of months.
- Rows dated outside the window are left out, with a warning that counts them. A month in the
  window with no rows is named in a warning; nothing is filled in.
- A warning when the ODD's newest month is not the window's last month, and when a run for the
  current cycle happens before the 4th.
- The pack carries `txn_window_months`, `txn_window_start`, `txn_window_end`, `txn_window_label` and
  `txn_window_missing`; `txn_anchor` is now the window's end month.
- Slide copy no longer says "a year" or "12 months" for transaction totals: it says the real window
  ("in the last 12 months", "Last 6 months" on the rail, the chart axes too). The figures were window
  totals all along, never annualised, so "a year" was only true at N = 12.

### 2026-11-05 — Buy now, pay later: providers, merchants and who uses it (`ti/dictionaries/competitors.json`, `ti/dictionaries/financial_services_patterns.json`, `competition.py`, `competition_report.py`, `deck/txn_compete.py`, `chapters_txn.py`, `deck/txn_slides.py`, `ti/slides.json`)

Summary: The Transaction Intelligence buy now, pay later section names more providers, shows the merchants behind each payment, repeat use and stacking, and adds two slides: what buy now, pay later pays for, and who uses it.

James: "i think our BNPL section needs to be expanded and improved. there are alot of gaps, especially around vendors/merchats." The competition chapter gave BNPL one slide: reach, dollars and five provider blocks. It never said what the payments bought, how each provider is used, or who uses BNPL.

- **Providers.** Added patterns real descriptors carry: `CASH APP AFTERPAY` (Afterpay; it was filed under Cash App before), `ZIP PAY` and `ZIPPAY` (Zip), `PAYPAL PAY LATER` and `PAYPAL PAY MONTHLY` (PayPal Credit). Two new providers: Apple Pay Later and Credova. The finserv `Buy Now Pay Later` category carries the same patterns. Chime Credit Builder is a secured card, not BNPL, and is not added.
- **Merchants.** `comp_bnpl` now reads the merchant a card descriptor names after the lender and a star (`AFFIRM *PELOTON`, `KLARNA*TARGET`, `ZIP.CO*BESTBUY`). The name stops at a phone, store or reference number and keeps the first two words, the same rule `merchant_key` uses. A payment that names only the lender (`AFFIRM.COM PAYMENTS`, `KLARNA INC`) has no merchant. New figures: the top merchants by dollars and by accounts, each with the lender behind most of its dollars; the share of BNPL dollars that name a merchant; the merchant count.
- **Vendors.** Each provider row gains payments, the median payment, and repeat use: the accounts that paid it in 3 or more distinct months. The tier as a whole gains payments, the median payment, repeat use, and stacking: accounts on 2 or more providers, with a 1 / 2 / 3+ split.
- **Who uses it.** For each lens, the share of its transacting accounts that paid a BNPL provider, against every transacting account. This covers responders, mailed non-responders, personal, business and new accounts. BNPL users are also compared with non-users in the personal base on card dollars an account a month, the share paying a named competitor, and median balance.
- **Slides.** *Buy now, pay later* keeps its headline. Its provider blocks add the median payment and the repeat share, and its rail adds repeat users and accounts on 2+ providers. Two new slides follow it in the Competition chapter:
  - *What buy now, pay later pays for*: merchants by dollars, coloured by lender, with the merchant-named share.
  - *Who uses buy now, pay later*: each group against the book, with users against non-users on the rail.
  Groups under 30 accounts are left off. The ICS deck shows the ICS groups, following its lens list. All figures are window totals and the slides say "in the window", never "a year".
- **Numbers that move.** `comp_bnpl` accounts and dollars grow by any member the new patterns name. A `CASH APP AFTERPAY` payment moves from Cash App to Afterpay, so `comp_ecosystems` falls by those payments. Competitor figures do not move.
- **Text report.** `competition_report` prints repeat use, stacking, the median payment and the top merchants under the BNPL line.

### 2026-11-04 — Buy now, pay later is its own competitor tier, apart from the payment apps (`ti/dictionaries/competitors.json`, `competition.py`, `deck/txn_compete.py`)

Summary: Buy now, pay later lenders are now their own competitor group in Transaction Intelligence, so payment-app figures no longer include them, and the group names the same 12 providers as the financial-services BNPL category.

James: "payment ecosystem should not have BNPL. BNPL is distinct." The five BNPL lenders (Affirm, Klarna, Afterpay, Sezzle, Zip) sat in the Payment Ecosystem tier with a `bnpl` flag. That put them inside every payment-app figure, and the competition chapter's BNPL list was narrower than the financial-services BNPL category (5 providers against 12 patterns, so PayPal Credit counted as a P2P PayPal transfer).

- **New tier.** `Buy Now, Pay Later` has its own kind, `bnpl`. Like adjacency, it is reported apart from competitors, so penetration, threat, winback and the tier donut do not move.
- **Providers aligned.** The tier now names the same 12 patterns as the finserv `Buy Now Pay Later` category. PayPal Credit / Pay in 4, Perpay, Splitit, Sunbit and Uplift are added. `UPLIFT DESK` is a false positive (the standing-desk store).
- **Numbers that move.** `comp_ecosystems`, `comp_ecosystem_accounts` and `comp_ecosystem_dollars` are now P2P and wallets only, so "In a payment app" on *Who competes* and the headline of *Payment apps and buy now, pay later* fall by the BNPL-only members. `comp_bnpl` grows by the newly named providers and PayPal Credit. The payment-app slide still draws BNPL in orange, now from `comp_bnpl`.
- **Snap Finance (added after rebasing onto main).** Dictionary v7 put Snap Finance in the Financial Services Buy Now Pay Later category, so it joins this tier too (`SNAP FINANCE`); the two lists stay the same, as `test_same_providers_as_the_finserv_category` requires.
- **Numbers that don't move.** Competitor figures. The pre-closure leakage curve keeps the same rows it had.
- **Code.**
  - `mapping_audit` reads the tier's kind instead of the literal "Payment Ecosystem".
  - The "How members spend" lead still skips BNPL names.
- **Parity.** The v5 figure-for-figure match no longer holds for `comp_ecosystems` / `comp_bnpl`.

### 2026-11-04 — "Competitor spend before closure" reads named competitors only, and joins the ODD like the lenses do (`competition.py`, `leakage.py`, `lens.py`)

Summary: The Transaction Intelligence competitor spend before closure curve now counts named competitors only, not payment apps, and accounts whose ID was read as a number are no longer dropped from it.

James asked for this fix after the TI overview review.

- **Payment-app dollars removed.** The pre-closure curve was fed every matched row, including payment-app rows (Venmo, Cash App, PayPal; also BNPL, while it sat in that tier). Those are not competitors, and they lifted the curve. `_competitor_monthly` now carries competitor-kind rows only. On the slide, mean competitor dollars per closer per month fall by the payment-app share, and so do the control's. The divergence month can move.
- **Float account IDs now join.** `leakage.py` keyed the ODD by the raw id string, so an id read as a float ("12345.0") never matched the transaction file and the account dropped out of the curve silently. The lenses already removed the ".0". The new `lens.account_ids()` does it once, for both.
- **Docstring corrected.** It said the curve was a share of the account's spend. It is mean raw dollars per account per month, and the docstring now says so and explains why raw dollars bias against a finding rather than towards one.

### 2026-11-05 — Leakage and competitor use by member age, account age and branch (`build/ars_pipeline/ti/transaction_intelligence/band_lenses.py`, `financial_services.py`, `competition.py`, `merchant_profiles.py`, `lens.py`, `build/ars_pipeline/ti/core/account_lenses.py`, `build/ars_pipeline/ti/deck/txn_leakage.py`, `txn_slides.py`, `build/ars_pipeline/ti/chapters_txn.py`, `build/ars_pipeline/ti/slides.json`, `tests/test_ti_band_lenses.py`, `tests/test_ti_chapters_txn.py`)

Summary: The Transaction Intelligence chapter gains three slides that cut financial-services leakage and competitor use by the member's age band, by how long the account has been open, and by branch: for each band, the accounts in it, the share paying an outside financial product, the share paying a named competitor, leakage dollars per leaking account, and the top category and top competitor.

James, 2026-11-05: "it would be nice to have the age band lens, maybe branch lens. account age lens". The by-lens tables compared responders with the book; nothing said which members leak. The card side already cut spend by age and tenure, so these use its bands rather than new cut points.

- Lens families: `age_band` (Account Holder Age) and `tenure_band` (tenure from Date Opened) sit beside `branch`, `product` and `swipe_tier`. The bands are the card slides' own (18-25 ... 65+; < 3 mo ... 10+ yrs), moved from `merchant_profiles.py` to `core/account_lenses.py` unchanged, so both sides share one definition. A family whose column the ODD lacks returns nothing, and the run log says the cut was not drawn.
- Figures: `fin_by_age_band`, `fin_by_tenure_band` and `fin_by_branch` (financial services) and `comp_by_age_band` and `comp_by_tenure_band` (competition), each with `_columns` and `_basis`. Rows: band, accounts, paying, paying %, dollars per payer (window total), top category or institution and its accounts. The base is the same as the existing by-lens and by-branch tables: every transacting account in the band, personal and business. That way a band's leakage row and its competitor row divide by the same accounts. A band needs 50 transacting accounts, the floor `comp_by_branch` already uses. Branches keep the 12 largest. Accounts left out are counted in the run log.
- Competition does not get a second branch table: the branch slide reads the competitor share from the existing `comp_by_branch`, which has the same base and floor.
- Slides: "Leakage by member age", "Leakage by account tenure" and "Leakage by branch" (eight largest branches), placed after "Leakage by group and category", all "keep". Each shows paired bars (outside financial product against named competitor) with a rail for accounts, the leading band's dollars per leaking account, its top product and its top competitor. The headline names the band with the highest leaking share and says when bands tie. Dollars are described as window totals, never "a year". A slide with fewer than two band rows is declined and hidden for that client.

### 2026-11-05 — MCC codes by spend, transactions and members (`build/ars_pipeline/ti/transaction_intelligence/merchant_profiles.py`, `build/ars_pipeline/ti/deck/txn_cards.py`, `build/ars_pipeline/ti/deck/txn_slides.py`, `build/ars_pipeline/ti/chapters_txn.py`, `build/ars_pipeline/ti/slides.json`)

Summary: The Transaction Intelligence chapter gets a new slide, "MCC codes by spend, transactions and members". It shows the top 10 MCC codes three ways, side by side, and shades any code that is top 3 one way but outside the top 10 another.

The user: "mcc code should be included / we should see mcc code by spend, transactions, # of members/customers". The only MCC table (`mch_mcc_top`) ranked codes by card dollars, so a code with many members and small tickets (fast food, transit) never showed. That slide ("The MCC codes behind the categories") was also tossed in `slides.json`.

- `merchant_profiles.py` writes `mch_mcc_by_dollars`, `mch_mcc_by_txns` and `mch_mcc_by_accounts`, top 10 each. Every row carries all three measures, $/txn, the % of card accounts using the code and its rank on each measure (`*_columns` keys give the order). Ties break on the lower code.
- The base is card transactions (PIN and signature) in the window that carry an MCC. Accounts are distinct accounts with a card transaction in that MCC, and the % is of every account with a card transaction in the window (`mch_mcc_card_accounts`, `mch_mcc_ways_window`, `mch_mcc_ways_note`).
- `mch_mcc_standouts` lists codes that rank very differently: top 3 on one measure and outside the top 10 on another, with both ranks. Codes that lead on members or transactions are listed first.
- The new slide (`txn_cards.mcc_codes_three_ways`) is a table with three ranked lists side by side. Each code reads as its category and code, e.g. "Dining (5814)". The headline names the widest gap ("Dining (5814) is #1 by members but #12 by card dollars"); with no gaps, it names each measure's leader. The rail shows the card-account base and up to three standouts. It is registered in `TI_BUILDERS`, `TITLES`, `txn_slides.BUILDERS` and `slides.json` (keep).
- `mch_mcc_top` and the dollar-only slide are unchanged and still tossed.
- Tests: `tests/test_ti_mcc_three_ways.py` (new), plus updated counts in `tests/test_ti_chapters_txn.py` (62 builders, 40 in the chapter) and the order in `tests/test_ti_merchant_profile_slides.py`.

### 2026-11-05 — Financial-services and competitor matching: no more stadiums, towns and refunds; missed lenders and insurers added (`financial_services.py`, `competition.py`, both dictionaries, `chapters_txn.py`, `deck/txn_leakage.py`, `deck/txn_compete.py`)
Summary: Financial services and Competition match more carefully. Stadiums, towns, street names and refunds are no longer counted as a bank or lender, the client's own name in every spelling is never an outside lender, and missed lenders, insurers and payment apps are now found. Leakage figures rise for most clients (1100: $68.7M to $136.2M), mostly from payments the old rule missed.
From the TI readiness review (James: "Yes, fix them here"). The matcher counted a cinema as Marcus by
Goldman Sachs, a stadium as Capital One, a beach town as Huntington, a store purchase as Kohl's card,
a tax refund as tax paid, and the client's own loans as an outside lender. Competition shares the
finserv matcher, so both sides change.
- **Towns.** The merchant's town and state are cut off before matching (HUNTINGTON BEACH CA,
  LIVE OAK FL, TRAVELERS REST SC), as is a street address after a house number (1425 ROBINHOOD DR,
  77 MAIDEN LN). Competition now uses the same guard.
- **Venues.** A name followed by a venue word is not the institution: CAPITAL ONE ARENA, US BANK
  STADIUM, PNC PARK, MARCUS THEATRES, GREAT LAKES BREWING, ALLIANT ENERGY, CITI TRENDS
  (`venue_words`, ~65 words). A payment app opening the descriptor is exempt (CASH APP MARINA).
- **One-word names.** A one-word match needs a word around it that says money is moving (PMT, LOAN,
  CARD, ONLINE, BILL... and their cut-off forms FINANCI, PAYM, MORTG). Ordinary words that are also
  brands (KOHLS, MACYS, MARCUS, REGIONS, HUNTINGTON, TRAVELERS, PROGRESSIVE...) always need one
  (`needs_context`). Coined names that open the descriptor (COINBASE, SYNCB, CITIBANK, SANTANDER,
  ONEMAIN...) count on their own (`strong_tokens`), as does the payee after a bill-pay processor
  (PNM SANTANDER, OPC*AVANT: `payment_prefixes`) and a payment processor before a star or at the
  start (VENMO *NAME, KLARNA*TARGET, AFTERPAY: `processor_tokens`).
- **Money coming in.** Refunds, rebates, reversals and chargebacks are not leakage (`inbound_words`);
  the pack reports what was set aside as `fin_inbound_excluded`. The files carry no debit/credit
  flag and every amount is positive, so wording is the only signal.
- **The client's own name.** Self names expand to their bank/credit-union variants (BRIGHTWATER FCU,
  BRIGHTWATER FEDERAL CREDIT UNION...), and a descriptor naming the client is dropped whole, so its own
  loan payments are no longer an outside lender. Generic roots (FIRST, CITIZENS, COMMUNITY...) get no
  short variants. FIDELITY BANK is a false positive; TO LOAN is an internal transfer.
- **Missed institutions added.** Installment lenders (World Finance, Security, Regional, Heights,
  Tower Loan, Sun Loan, Republic Finance, 1st Franklin, ACE, Upstart Network), auto (Sheffield, Stellantis,
  Regional Acceptance), insurers (Fred Loya, Foremost, Dairyland, CSAA, Tesla), RH Brokerage, LPL,
  Apple Card / GS Bank, Discover Cap, and IRS USATAXPYMT. Competitors gains the same lenders.
- **A blank merchant field declines.** When 95% or more of a client's descriptors are blank (1038),
  both chapters decline with the reason instead of reporting near-zero leakage.
- **Growth needs six months.** Competitor growth and win-back need 183 days of data; with less, the
  threat score uses penetration and dollars only and the slide says why. "How long it has run" and
  "Started and stopped" decline below six months.
- **Headlines from the data.** "How long it has run" and "Started and stopped" headlines are computed
  ("N more started than stopped — X gained most"); "Where the outflow goes" now says the figure is
  balances held with us, not outflow.

Before → after, 12 months to 2026-09-30:

| Client | Leakage | Addressable | Review queue | Competitor $ |
|---|---|---|---|---|
| 1075 | $396.9M → $505.1M | $392.4M → $436.9M | $72.7M → $64.4M | $375.9M → $388.9M |
| 1100 | $68.7M → $136.2M | $67.4M → $135.0M | $23.0M → $17.6M | $35.2M → $39.5M |
| 1776 | $24.3M → $30.7M | $23.6M → $30.0M | $4.2M → $3.3M | $6.6M → $6.2M |
| 1798 | $51.4M → $67.6M | $50.2M → $66.3M | $13.6M → $10.1M | $21.5M → $24.4M |

Most of the rise is payments the old rule missed: Venmo, Klarna and Afterpay card payments (1100:
Klarna $2.1M → $17.2M, Afterpay $0 → $11.8M; 1776: Venmo $0.3M → $27.0M), Citibank and Santander
($4–5M each at 1100), and the installment lenders. 1075's $63.6M of IRS USATAXPYMT is tax paid and sits
in leakage, not in addressable. Dropped: stadiums, street names, duty-free (DFS), Fidelity
National/Life, and Chase branch-name rows (CHASE INC PISMO, CHASE NORTHGATE — 1776's Chase fell from
2,254 accounts to 40).

### 2026-11-05 — Category drill-downs: one slide per leading addressable category (`ti/deck/txn_leakage.py`, `chapters_txn.py`, `slides.json`)
James: "would be nice to have category summary slides/drill downs". The pack already held every
figure a category needs (top providers, recency, new and stopped, the lens-by-category table, the
leakers' profile, and since R2 the split by line); no slide put them together for one category.
- New builder `category_drilldowns`, after "Insurance by line": one slide for each of the top 5
  addressable leakage categories by dollars with 100+ accounts.
- Each slide: the accounts and dollars and the lead provider's share in the headline; the share
  still paying in the last 90 days, how many started and stopped, and the lens it over-indexes in
  (against all accounts, only on a lens base of 200+) in the subtitle; a rail with accounts,
  dollars, still paying, the median balance those accounts hold with us, and the over-index; and
  the providers as bars, or the category's lines when it has a split (Insurance).
- All the drill-downs share one topic, "Category drill-down", in `slides.json`, so they are kept or
  tossed together. No category qualifying is a stated decline.

### 2026-11-05 — Insurance is addressable, and split by line: auto, home, life, health (`dictionaries/financial_services_patterns.json`, `financial_services.py`, new slide "Insurance by line")
Summary: Insurance now counts as addressable, since many clients sell it through an agency partner, so it joins the addressable dollars and action lists. A new slide, "Insurance by line", splits it into auto, home, life and health; category totals do not change.
James: "we shouldnt default insurance as non-addressable. but we should try to discern auto vs life vs
health". Many clients sell insurance through an agency partner, so it was wrong to grey it out.
- Insurance is now `addressable: true`. It joins the addressable dollars, the funnel's "in a category
  we offer" band, the reach table and the action lists; "Their financial life" can now lead with it,
  and its subtitle no longer says insurance is not a product the institution sells.
- A category may carry `subtypes` ({subtype: [patterns]}). Insurance's 136 named carrier patterns are
  filed by the line the carrier writes: Auto (30), Home & property (6), Life & annuity (26),
  Health & dental (24), and Auto & home (50) for multi-line carriers (State Farm, Allstate, USAA...),
  which the descriptor cannot split. The 5 generic patterns (INSURANCE, INS PREM...) report as
  Unspecified. Category totals do not move: subtypes only divide them.
- New pack key `fin_subtypes` {category: [subtype, accounts, % of category accounts, txns, dollars,
  % of category dollars, top 3 providers]}, Unspecified last.
- New slide "Insurance by line", after "Who they pay": the lines as bars, a known line navy,
  multi-line and unspecified grey; the headline names the biggest known line.

### 2026-11-04 — Live Review takes the liquid-glass look of the Pack 205 Hub and his finances page (`build/review_page/static/live.css`, `live.js`)

Summary: Live Review's page now has the same frosted-glass look as Aaron's Pack 205 Hub and finances pages: a lit navy page behind a frosted stage, cards with a lit top edge, a dark glass bar and side list, in light and dark. The figures, charts, colors and keys are unchanged.

Aaron, 2026-11-04: "apply the liquid glass look from Pack 205 and my finances to LR." Only surfaces change. The CSI palette stays (CSI Orange `#F15D22` marks the active item and the product ribbons, navy carries the type, the `--c-*` chart colors and the product colors are untouched), so charts read as before on the new cards. What is new: a fixed gradient page behind a frosted stage; cards, tiles and program cards with a rim light, a soft shadow and the page blurred behind; the top bar, the section list and the presenter strip as dark glass in both themes; a drawer for sources, tables and the agenda that stays solid so a table never shows through; a sheen that follows the pointer (set by a few lines in `live.js`, skipped for touch). Light and dark are both designed and the theme button still switches them. Where the browser has no backdrop blur, or the viewer asks for less transparency or more contrast, every glass surface becomes a solid one with the same layout; reduced motion switches the hover lift off. Text contrast was checked numerically with every translucent layer composited over the page's darkest and brightest points (body text, chart labels, tooltips, the bar, the orange pill: all at least 4.5 : 1), and `tests/test_live_review_glass.py` keeps that check, the dark-theme token pairs, the blur fallback and the no-network rule. Nothing about the figures, the story, the audit or the trace rules moved.

### 2026-11-04 — ILS Program Analysis deck: simpler slides, an appendix, peers, year over year and the industry update (49 slides, 50 at most)

Summary: The ILS analysis deck now has one message per slide: dense tables moved to an appendix, the matrix is four readable slides per client (with the full factor tables in the appendix), and the deck adds an agenda, a peer comparison against other ILS clients (client numbers only), a year-over-year slide, a heavy-user fee slide, Reg E by year opened and a standard industry update.

What changed, for Aaron's "easy to explain and narrate, not too busy" (coordinator, 2026-11-04). The 365-day KPI table is six headline figures (the full table is an appendix slide). Paid versus returned keeps five columns. The eligibility drilldown shows the top six status codes and the rest as one row at 14 pt (every code is in the appendix), and the Reg E drilldown is two slides (opt-in by year opened, and the election table). The matrix is, per account type, a limits-and-scoring slide (limit cards and one bar chart with a one-sentence caption per scoring factor) and an overrides-and-trends slide (override list at 13 pt, trend On / Off chips); the old dense page with every factor band is an appendix slide. Communication strategies are one line each in large type. The data notes are ONE appendix page; everything skipped or compared is in its speaker notes and `figures_index.json`. Detail slides are queued with `Deck.defer` and built after the story sections.

From the analysis team's delivered decks (Kevin Higginbotham's, read only): `analysis_slides.py` (year over year: the last 12 complete months against the 12 before; fees by NSF/OD items, heavy users 24+), `standard_slides.py` (an agenda that matches the sections, and the cycle's consumer-survey and regulatory slides read from `industry_<yyyy-mm>.json` in `Build Artifacts/ils_analysis/standard/`, not from git). Parity with his figures is recorded in each sidecar: the heavy-user share of fees agrees to within a point, the year-over-year changes agree to within about two points, and his year-over-year LEVELS cannot be reproduced from the extract (his windows are not defined in it). His cure-by-deposit-regularity slides are not built (the Windfall predictor is not shown), and his cure-by-share-of-limit slide is not built because his measure is an item pay rate, not the 60-day cure.

Peers (`peers_slides.py`, `peer_pull.py`), on Live Review's `peer_compare.py`: very large clients (assets of $10B or more, or the top 10% of ILS clients by DDA count: `VERY_LARGE_ASSETS_M`, `VERY_LARGE_TOP_SHARE`) against other very large clients, every other client against the clients in its Census region that are not very large; items per 1,000 open accounts, collected fees per open account and users as a share of open accounts; five peers at least, else the slide says so; client numbers only (the highest and lowest peer on the slide, every peer in the speaker notes). The peers' figures are read from their own newest ZAccounts extract on the analysis share (read-only) into `Build Artifacts/ils_analysis/peers/`. The deck is capped at `MAX_SLIDES` = 50; a build over it says so on the data notes.

### 2026-11-04 — ILS Program Analysis deck: the story is now where the limit is calculating, performing and pulling back (37 slides)

Summary: The ILS analysis deck now tells one story in about 37 slides: where the program stands, what drives it, where the ILS limit is calculating (who is eligible by overdraft status, how limits are spread and change), where it is performing (cure rate within 60 days by limit, deposits and days on book), where it pulls back, and the two matrix slides, with one message per slide.

Aaron's definitions, in `story_slides.py`: eligible for a limit is decided by the Overdraft Status Code (read from the matrix validation extract's OD STATUS CODE MAPPING), not CanOverdraft or ODLimit; cured means a negative balance reaches $0 or more within 60 days; NSF is collected fees on returned items and OD on paid items, not netted for refunds; charge-offs are counted by Chargeoff_Date month against accounts opened, complete months only. The 40-day Scoring Summary slides, the not-repaid slides, the debit-decline, branch-bubble, DBIC and peer-placeholder slides, and the Business branch slides are no longer in the default story (each still builds when named with --sections). The pulling-back slide shows how many eligible accounts have a limit below their own earlier maximum and by how much; it does not compare charge-offs, because MaxODLimit is a recent-window figure (charged-off accounts carry a $0 earlier maximum), and it says so. Each slide has a one-line speaker note ahead of its Source line.

### 2026-11-04 — ILS Program Analysis deck: two matrix slides, narrower bar charts with a figures panel, de-noised fee charts, Contact Us, and strategic refunds, trend detail and inactive communication strategies taken out

Summary: The ILS analysis deck's matrix is now two slides (Personal and Business, each with limits, scoring factors, overrides and trends as On or Off, all read from the matrix validation extract), the branch ranking bar charts are 60% wide with the headline figures beside them, the daily fee charts show a labelled 30-day average instead of a spiky daily line, and strategic refunds, trend rule detail and inactive communication strategies no longer appear.

Aaron's review of PR #132. Matrix: `matrix_prep_slides.py` replaces the multi-page matrix section with the ILS prep deck's layout drawn in RPE styling; everything comes from the MatrixVal file named in each slide's notes, and the slide says what the extract does not carry (override enabled / pending flags, trend switches: a trend is On when its grid is in the extract with a non-zero factor). Strategic refunds are gone (section, matrix helper, the Zaccounts column alias, a DBIC caption); the extracts do not tag refunds as strategic, so the KPI "Refund Amt" is all refund-history fees and cannot be split. The Windfall Ratio predictor slides are dropped as trend detail. Communication strategies list only active ones, and "None active" when there are none. Bars: `branch_slides.ranked_with_panel` draws the intensity, engagement and volatility rankings at about 60% of the slide with the three highest and three lowest coloured and the rest muted, four headline tiles, a six-row table and the share of the book held by the five largest branches. Charts: the fee and not-repaid lines are a 30-day average with the days faint behind, the end point is labelled with what it is, its window and date, and the fee slide adds last complete month against the same month a year earlier in the +/-2% wording; DBIC feed lines are 5-business-day averages; treemap tiles and bubble labels carry their unit. Contact Us (the CSM, through `rpe_env.csm_contact`) closes both decks; the ILS consultant card is not built because the only record is initials.

### 2026-11-04 — Transaction Intelligence: a Super-Regional Bank tier of 31 banks in the shared competitor dictionary

Summary: payments to 31 large regional banks now count as named-competitor payments in their own Super-Regional Bank tier. Until now they matched nothing unless a CSM had listed the bank for that client.

**Moves the competition figures for any client whose account holders pay one of these banks**: penetration, dollars, the competitor list and the quadrant. James, on 1441 (2026-09-30): "19 national banks seems wrong." The shared dictionary had the 19 national banks and nothing between them and a client's own RegionalCompetitors / LocalCompetitors lists.

- **Where:** `ti/dictionaries/competitors.json` gains the `Super-Regional Bank` tier (kind: competitor), placed between the national and regional tiers.
- **The 31 banks:** Comerica, First Citizens, First Horizon, Synovus, Frost, BOK, Webster, Valley, Old National, Flagstar, Associated, Prosperity, Wintrust, UMB, Pinnacle, Texas Capital, Popular, Cadence, Hancock Whitney, Arvest, BankUnited, Simmons, United Community, Atlantic Union, Commerce, FNBO, Fulton, client 1044, Ameris, client 1708, FirstBank.
- **Client lists still win:** a client's own Regional / Local lists take precedence by name.
- **Origin:** the list and patterns come from the 2026-09-30 `test/unified-analysis` work (kept as `backup/txn-intelligence-migration`). No pattern is shared with another institution.
- **Test:** `tests/test_ti_super_regional_tier.py`.

### 2026-11-04 — ILS Program Analysis deck: the analysis team's Python builder on RPE styling, with the pasted R / Power BI / Excel charts redrawn in Python (new, `build/ils_analysis/`)

Summary: A new builder, `build/ils_analysis/`, makes a client's ILS Program Analysis deck from the extracts in a data-pull folder on RPE styling, and draws in Python the charts and tables the analysis team pastes in each cycle from R, Power BI and Excel; it is separate from the Executive Review, writes only to Build Artifacts, and is not wired into the monthly run.

Aaron asked to replicate the current analysis decks using the python code in the analysis directory, in our styling, so the R charts move to Python, without changing the analysis share. The analysis team's `ils_review` package is copied in with its module names (README records provenance), rebuilt on the 13.333 x 7.5 canvas with `brand` / `shapes` / `cover_divider`, Carlito charts and `MMM'YY` axes. New modules `r_common`, `r_fees`, `r_accounts`, `r_scoring`, `client_slides` compute the KPI rollup, fee trending, paid vs returned, items not repaid, exception-item treemaps, eligibility, branch summary, Reg E, debit declines, limit heat maps and the Scoring Summary tables from ZAccounts / ZTrend / DebitDecline, each with a JSON sidecar of its numbers; `compute_predictor`, a placeholder upstream, is implemented. On client 1544 (1544, 2026-09-11 pull) the figures reproduce the hand-built deck for the KPI rollup, fee table, paid vs returned, exception counts, items-segment table and Reg E fees to the dollar; the not-repaid chart, branch bubbles, alluvial, windfall predictor and the deck's "open active" population are close but not equal because their definitions are not in the extracts. The Scoring Summary default (40 days, never-repaid excluded) differs from the README's 30-day rule because that rule gives 40% where the deck prints 10.1%; `--default-basis readme` restores it. Peer NSF / OD fee slides are labelled placeholders (the data is ILS-wide). Tables are a declared dense-table exception at 10-12 pt (8 pt on the matrix tables); `restyle_fonts` is not run on this deck. The client 1544 deck validates at 0 FAIL.

### 2026-11-03 — Every Executive Review deck carries a "How You Compare" slide

Summary: Each ARS, ICS, MRPC and CashPlease deck now has one slide, "How You Compare", that shows the client against every other client on the program (a dot for each, the median, the middle half, the client's own mark and its rank) with no other client named or numbered.

Aaron, 2026-11-03: "I'd like to see our LR peer comparisons in the Sheila decks."

- **`build/peer_slide.py`** draws the slide (strip plots in the deck's palette, the rank in orange, one plain sentence per measure, a Source line in the notes naming the client) from `peer_compare.for_deck`, the same collectors, metric lists and arithmetic as Live Review, so the deck and the page show the same figures. It is drawn by each builder and placed by title, not baked into a shell: ARS before "ARS Key Takeaways", ICS before "New in 2026: E-Learning Modules", MRPC after "MRPC Current Program Status", CashPlease after "CashPlease Peer Comparison". A combined deck carries each one inside its own section (`assemble_combined` keeps a program's slides by exclusion).
- **No peer is identified.** Live Review's hover gives a peer's client number; a deck gives nothing, because a printed deck is forwarded. `validate_deck.peer_slide_findings` FAILs a peer slide whose notes name another client or whose face carries a client-number-like figure.
- **Always drawn, never silent.** With fewer than five other clients the slide says so in a sentence. If the peers' figures cannot be read (the share is down), the slide says that and the deck FAILS validation, so it cannot ship quietly.
- Measures per deck: ARS response rate, responder spend after a mailing, repeat responders moving up a swipe tier, debit spend per eligible account, Reg E opt-in; ICS referrals per 1,000 DDAs and revenue per account per month by source (only with a workbook for the period); MRPC enrollments per 1,000 debit accounts, still active, take rate, share of goal; CashPlease loans per 1,000 DDAs, overdue, charge-off.
- Slide Review lists the four slides (`slide_inventory.ADDED`); `templates/TEMPLATES.md` and `templates/STYLE.md` record them. Tests: `tests/test_peer_slide.py`.

### 2026-11-03 — Peer comparisons: one shared arithmetic, and ARS plus ICS revenue per account added

Summary: Live Review's "How you compare" now also compares ARS clients (mailing response rate, responder spend after a mailing, swipes and spend per eligible account, Reg E opt-in, take rate, retention, revenue per 1,000 accounts) and ICS clients on revenue per account per month by source, and the arithmetic behind every peer comparison now lives in one module so the Executive Review decks can show the same figures.

Aaron, 2026-11-03: "I'd like to see our LR peer comparisons in the Sheila decks. I'd also like to enhance the peer comparisons - revenue per account for ICS, response rate for ARS, improved swipe/spend for ARS, etc." This is the shared half; the deck slides follow in their own change.

- **`build/peer_compare.py`** holds the quantiles, rank, +/-2% relation, like-period alignment, the one-line sentence and `evaluate()`; `review_page/peers.py` now calls it and keeps its old names. A deck calls `peer_compare.for_deck`, which reads the SAME collectors and metric lists as Live Review and strips every peer's client number (a printed deck is forwarded).
- **ARS** (`peer_pool.collect_ars`, `build/peer_tables.py`): read from the data pack every deck build leaves in `Build Artifacts/launcher/<period>/<id>/` (38 peers for 1539, 2026.10): response rate (the deck's Mailing Response Summary arithmetic, pooled over the 12 months to the extract month, and by mailing), responder spend 3 months before against 6 after (`before_after.py`), repeat responders moving up a swipe tier, swipes and spend per eligible account, Reg E opt-in (all, and accounts opened in the last year), new-account take rate, cardholders swiping, one-year retention, workbook revenue a month per 1,000 eligible accounts. A peer whose pack reads another extract month is left out of the snapshot figures, and a pack built on shorter before/after windows is left out of the spend gain. No ODD extract is opened for a peer.
- **ICS revenue per account per month** (total, interchange, NSF/OD and other fees, spread): the ICS deck's own arithmetic (revenue over account-months, every cohort) for each client's newest ICS workbook; 25 peers for a client with a current workbook (26 workbooks hold a usable row). The client's figure appears only when its workbook is for the period, the deck's own rule; a peer's workbook may be up to three months older. A source a workbook never filled is left out, not compared as $0.00. Reading the workbooks takes minutes over the share, so each is cached by file size and time (`Build Artifacts/peer_tables/ics_revenue.json`); `scripts/warm_peer_tables.py` warms it by hand. Nothing is added to the 08:00 watch.
- **CashPlease** also compares average loan size, average interest per loan and the share of loans paid off, program to date (the figures its deck's cohort slide already states), from the packs the page already reads.
- A metric the client has no current figure for now says so in "Left out" instead of blaming the peers.
- `scripts/warm_peer_tables.py` is named so on purpose: a `scripts/peer_tables.py` shadowed `build/peer_tables.py` wherever `scripts/` leads `sys.path`.
- Tests: `tests/test_peer_compare.py`, `tests/test_peer_tables.py`; `test_live_review.py` expects the ARS "How you compare" screen.

### 2026-11-03 — Live Review chart styles tried on client 1539 data and scored (documentation only)

Summary: A new note, docs/LIVE-REVIEW-CHART-STYLES.md, draws client 1539's real figures in 41 alternative chart styles, each set against the shipped one, scores them against a fixed rubric, sets out the published guidance behind the scores, and lists changes to Live Review with effort estimates; no screen, figure or behavior changed.

Aaron asked to try multiple chart styles, analyze them, and research presentation tips. The note records a default style per job (branch comparison, parts of a whole, trend against a goal, before and after, peer position, two measures, mix, KPI tiles), the colour contrast and colour-vision measurements behind them, and what could not be verified. The 61 screenshots are in docs/chart-styles/. Nothing was merged or released.

### 2026-11-03 — Live Review: charts with several measures on a switch get a Combined view

Summary: A bar chart that switches between measures (Spend, Accounts, NSF/OD items by swipe tier) now has a Combined button that draws all of them together: measures in different units are each shown as their share of their own total, so you can see where one tier holds most of the spend but few of the accounts.

Aaron, 2026-11-03, with the "Spend by swipe tier" chart: "for charts like this give me a combined option".

- **Units.** Measures that are rates in one unit (the branch scorecard's take, Reg E and closure rates) sit side by side as they are; measures in different units (dollars, accounts, items) are each drawn as a share of that measure's total. Client 1539: the 26+ swipe tier is 83% of spend, 37% of accounts and 68% of NSF/OD items. The tooltip gives the share and the raw value ("83.1% ($40.56M of $48.8M)").
- **When offered.** Two to five measures, up to 14 categories, no negative values; a chart with more categories (branches) stays on its switch. Live Review only; `tests/test_live_review.py`.

### 2026-11-03 — ICS: every cohort from the program's start, early-program revenue called out, direct mail told apart from branch referrals

Summary: The ICS slides now show every cohort from the first month of the program, with the first 12 months called out, and a new slide shows direct mail and branch referral accounts side by side (plus interchange by channel, age and product slides where the ODD allows). Referral counts for a client with no VIP sheet come from the referral export, which matches VIP, and the appendix is grouped by program year and category.

Cindy Draper's review of 1195's ICS deck (2026-11-03; notes on the slides of "Meeting with Aaron and James on New Deck 10.2026"): "Why show newest accounts (least profitable) instead of onboarded accounts? Started ICS in December of 2022- can we show all?", "see the split between direct mail and branch referrals", highlight revenue from early in the program.

- **Every cohort, early program called out.** The cohort charts (Total / per-account Interchange, NSF/OD and Spread, Revenue Composition, Revenue per Account per Month by Source) read the workbook's full Monthly Detail tab (`monthly_detail_full`) instead of the newest twelve cohorts. The first 12 months (Year 1) are drawn orange, each program year (12 cohorts) carries its own total or blended per-account figure above the bars, and each slide has a third tile: the early year's revenue and its share of the program, or its blended revenue per account per month. A sheet extracted before the full tab was kept keeps the newest-twelve charts and says so. `ics_charts_gen.cohorts / early_stats / program_years`.
- **Program Results by Opening Year** replaces "Program Results by Month Opened": every cohort grouped into program years (Year 1 header orange), with a sentence stating what the first 12 months have earned and, where a direct-mail list is on file, which early cohorts predate direct mail and are all branch referrals. A sheet without the full tab keeps the month table. Renamed in `slide_inventory`, `restyle_fonts`, STYLE.md.
- **The split.** New `build/ics_pipeline/ics_channel_split.py` (its docstring says what each source can and cannot split). New slides: **Direct Mail and Branch Referral Accounts** (workbook accounts opened by cohort, direct mail from the CSM's program-to-date list = measured, branch referral = the workbook less direct mail = derived; the cross-check against the referral export is in the notes; an account on both lists counts once, as direct mail); **Interchange by Channel** (ODD debit spend x the blended rate the workbook implies, per open account per month by year; printed only when that rate is stable across cohorts, 0.900% on every client 1195 cohort; months the extract carries no debit dollars for are named, client 1195's May-Aug 2026); **Age Demographics** (with Cindy's benchmark ages 35 / 50 / 53, stated as supplied) and **ICS Accounts by Product Type**, placed between the Financial Summary and Comparisons as in her markup. Spread, NSF/OD and other fees cannot be split and the Interchange slide says so in one sentence. A direct-mail list that is not program to date (Client 1537's is one month) makes no split; no direct-mail list or no ODD gives the slides it can support and no others.
- **Referrals from the export.** A client with no VIP sheet and no per-client referral file but rows in the all-clients referral export (`Inputs/ICS Referrals/ics_referrals*.csv`, the merged file and any dated landing) and the period's ICS workbook now builds the "full" shape from it instead of the workbook-only one. For client 1195 the export reproduces the VIP table exactly (831 year to date at 2026-10-13, Whitehall 128, Pickerington 117). Guards: the export is used only when the client's newest referral reaches the month before the deck (1680's stops 2026-08-28 and stays workbook-only), and only where the workbook is on file, so it never puts an ICS section in front of a client that had none (a read-only roster pass found 14 such clients, e.g. 1217, 1487, 1615, which stay unbuilt until Aaron says a referrals-only deck should be offered). Nine roster clients move from workbook-only to full (1126, 1195, 1403, 1439, 1542, 1746, 1759, 1776, 1800). The workbook-only shape remains for a client the export does not carry, and its notes now say the workbook's row counts accounts matched to a referral or a direct-mail piece.
- **Results by Branch lists every branch** (up to 14 a row; beyond that the smallest are one "All other branches" row), and its total is every branch.
- **Performance of ICS Accounts:** Cindy's rule ("if under 2 years on program use 6.9 years- if over 2 years- use their life of account") now holds for the workbook's Present Value and ROI too. Checked against every ICS workbook on the share: its Present Value per account is the annual profit per account discounted at 3% over the client's MODELED life whatever the program's age, so a program under two years old (twelve clients: 1100, 1537, 1542, 1632, 1734, 1776, 1800, 1806, 1808, 1811, 1816, 1826) is recalculated by the same method over 6.9 years and the notes name the workbook's own figures. ROI moves for them, e.g. Client 1100 15.14 -> 10.22, client 1537 11.57 -> 7.87, client 1542 29.50 -> 23.03, client 1776 5.28 -> 3.99; client 1734 8.26 -> 9.09 and client 1808 7.97 -> 8.16 rise, their modeled lives being under 6.9. This reverses 2026-10-13's "carry the workbook's ROI" for those clients only; client 1195 (3.8 years) is unchanged.
- **Financial Summary:** Average Balance is the workbook's own Program to Date figure ($1,163.76 on client 1195) instead of a balance weighted by accounts opened ($1,195).
- **Comparisons:** the Close Rate row compares the workbook's Last 12 Months rate with Velocity's 12-month average (Client 1195 2.3% against 6.7%, Non-ICS footnote 5.7%); program to date (7.8%, 13.6%) is kept in the sheet and the notes. This partly reverses 2026-10-13's "program to date everywhere" for this one row, on Cindy's note; the other rows stay program to date.
- **Divider:** a deck with the workbook sections previews profit contribution, annual profit per account and payback instead of the referral figures the next slide repeats (a referrals-only deck keeps them). **ICS Revenue** donut text is larger. **Appendix: Monthly Detail** is a page per program year with the rows under Accounts / Revenue / Expense & profit bands.
- Tests: `tests/test_ics_channel_split.py`, `tests/test_ics_channel_odd_slides.py`; `test_ics_local_sheet.py` updated for the divider, the close-rate window and the present-value rule.
- Open: the ICS Financial Summary's ROI (7.17) already matches the workbook's Value tab, so Cindy's "Average Balance and ROI differ" is read as the average balance only; the "I like this one" note on Revenue Composition is not acted on; client 1195's Charts Goals tab has no goal for Hamilton Quarter (VIP has 20 for ten months); client 1195's ODD carries no signature/PIN dollars for May-Aug 2026.

### 2026-11-03 — Live Review chart styles tried on client 1539 data and scored (documentation only)

Summary: A new note, docs/LIVE-REVIEW-CHART-STYLES.md, draws client 1539's real figures in 41 alternative chart styles, each set against the shipped one, scores them against a fixed rubric, sets out the published guidance behind the scores, and lists changes to Live Review with effort estimates; no screen, figure or behavior changed.

Aaron asked to try multiple chart styles, analyze them, and research presentation tips. The note records a default style per job (branch comparison, parts of a whole, trend against a goal, before and after, peer position, two measures, mix, KPI tiles), the colour contrast and colour-vision measurements behind them, and what could not be verified. The 61 screenshots are in docs/chart-styles/. Nothing was merged or released.

### 2026-11-03 — Live Review: charts with several measures on a switch get a Combined view

Summary: A bar chart that switches between measures (Spend, Accounts, NSF/OD items by swipe tier) now has a Combined button that draws all of them together: measures in different units are each shown as their share of their own total, so you can see where one tier holds most of the spend but few of the accounts.

Aaron, 2026-11-03, with the "Spend by swipe tier" chart: "for charts like this give me a combined option".

- **Units.** Measures that are rates in one unit (the branch scorecard's take, Reg E and closure rates) sit side by side as they are; measures in different units (dollars, accounts, items) are each drawn as a share of that measure's total. Client 1539: the 26+ swipe tier is 83% of spend, 37% of accounts and 68% of NSF/OD items. The tooltip gives the share and the raw value ("83.1% ($40.56M of $48.8M)").
- **When offered.** Two to five measures, up to 14 categories, no negative values; a chart with more categories (branches) stays on its switch. Live Review only; `tests/test_live_review.py`.

### 2026-11-03 — Live Review has three more chart types: donut, waterfall and quadrant scatter

Summary: Live Review now draws part-of-whole donuts (loans by status, MRPC cardholders by tier and engagement), a revenue-to-profit waterfall on the ARS financial screen, and quadrant scatter charts that put each branch on two measures (take rate against Reg E opt-in, take rate against value per account), alongside the bars, lines, tables and peer strips it already had.

Aaron, 2026-11-03: "I'd like to see more chart types in LR too."

- **Donut.** `blocks.donut`: a whole split into parts, each with its value and its share; the total in the middle. CashPlease "Loan summary" has loans by status; MRPC "Program status" has tier and engagement as Bars or Share (a View switch, bars first).
- **Waterfall.** `blocks.waterfall`: ARS "Financial performance" has a Profit bridge beside the monthly chart (By month stays first): incremental revenue, less each cost line, is the profit, for the last month, the year to date and the program to date. The cost steps are derived from the P&L through the tracer, so the audit still ties every figure to the workbook.
- **Quadrant scatter.** `blocks.scatter`: each branch is a bubble sized by its accounts, the medians cross, and the corner below both is shaded as the branches to coach. The branch scorecard has "Take and Reg E" and "Branch value gap" has "Take and value" beside their bars (four branches or more). Axes run to the data, never negative for a measure that cannot be, and percentages stop at 100.
- Live Review only; no deck changes. `tests/test_live_review_charts.py`.

### 2026-11-03 — GL data and NSF performance tracking spreadsheets are one JSON table, with the originals archived

Summary: The GL data and NSF / OD performance tracking spreadsheets that clients email us are now read into one table, `Inputs/GL Data/gl_data.json`, keyed by client, and the originals are archived; nothing reads the table yet, it is there to validate our own figures against.

Aaron, 2026-11-03: "Inputs\GL Data is added for clients that email us GL data or NSF performance tracking spreadsheets. These should be added to a JSON table in this folder to cover all clients. The original files can be archived." Then, with four spreadsheets in the folder: "Organize those as you see fit. We'll use them to validate later."

- **Script.** `scripts/gl_data_ingest.py` (`--dry-run`, `--archive`) reads a monthly GL sheet (dates down the side, a column per measure) or the ILS NSF / OD Performance Tracking workbook (a line per item across statement-cycle dates, one sheet each for all, personal and business accounts). The tracking workbook keeps every line with whether it was typed in or calculated, and gathers the key lines (gross NSF income, waivers, refunds, net NSF income, continuous OD fees, charge-offs, recoveries) under one name each. Dates are kept as the workbook has them: in the tracking workbook they are statement-cycle dates, so a column's calendar month is not necessarily the activity month.
- **Which client.** A client number at the start of the file name, else a name in `aliases.json` beside the table, else the file stays put and is reported. A blank template is reported as one and left. A file is archived (`_Archive/<id> <client>/`, never deleted) only after the table is written and read back.
- **Today's four files.** `Client 1204 GL.xlsx` is 1204 (55 months, March 2022 to September 2026: interchange, NSF, total NII, debit card spend, IC rate) and the other workbook is 1179 (75 lines, 10,516 cells, through January 2025); both archived, and every cell of both was compared with the spreadsheet (0 differ). `NSF Performance Tracking Workbook.xlsx` has a client's figures through September 2026 but no client named anywhere in it, so it is kept under `unassigned` until it has one; `NSF-OD Performance Tracking_2025.xlsx` is the blank template. Both stay in the folder.
- New `GL Data` input kind in `rpe_env` (not scanned by the watch). `tests/test_gl_data_ingest.py`.

### 2026-11-03 — Live Review: presenting The review goes one product at a time

Summary: While presenting The review, the right arrow on a product's last screen now holds the next product's title card until you press it again, and the arrows no longer carry on out of the review into All programs or a product's own tab.

Aaron, 2026-11-03: "when presenting from The review, it still jumps between products. it should do one product at a time." Asked what the arrow should do at a product's last screen, he chose: a title card, then wait for the right arrow.

- **The cause.** After the last screen of The review the arrows carried on into "All programs" and then each product's own tab (`walkOrder`), so presenting wandered between products even though the review itself is ordered by product.
- **Now.** Presenting, on a product's last screen the first right arrow shows the next product's title card and holds it ("Press → to start Transaction Intelligence"); the second starts that product. Any other key puts the card away and stays put, the left arrow just goes back, and the review's first and last screens are its ends. Outside presenting the arrows are unchanged.

### 2026-11-03 — Live Review: the MRPC peer comparison uses every client in the weekly

Summary: The MRPC comparison now leads with enrollments per 1,000 debit-card accounts over the last 12 months, read from the weekly enrollment file for all of its clients (about 22 current ones), instead of the share-of-goal measure that only the 6 clients with a VIP sheet could be compared on.

Aaron, 2026-11-03: "we should be able to do peer comparison for MRPC too", "but we must have more than 6 MRPC clients...".

- **Why 6.** The share of goal needs the goal, which only the VIP sheets carry (6 MRPC clients). The weekly (`MRPCEnrollmentSummary`) has a tab for every client with monthly enrollments (platinum, gold, business) and the open accounts with a debit card, so enrollments per 1,000 debit-card accounts needs nothing else. Client 1539: 36.6 per 1,000, against 22 current peers.
- **Current.** A client counts when it enrolled in the last six months the weekly carries (counted back from the newest month any client has), not in its own last six months, which let clients whose series stopped in 2020, 2024 and 2025 count. The active-cardholder and take-rate measures use the same pool, so they lose those stale clients.
- The share of goal stays as another measure for the clients that have a VIP sheet. `tests/test_live_review_mrpc_peers.py`.

### 2026-11-03 — Live Review: the combined "How you compare" is a series of charts, peer screens start on a chart, and bar charts sort

Summary: The combined "How you compare" screen now shows one chart for every measure of every product (instead of one card per product), each peer screen starts on its chart with its takeaway inside the chart's card, and horizontal bar charts such as take rate by branch can be sorted largest, smallest, A to Z or as listed.

Aaron, 2026-11-03: "'Combined view · How you compare' should have a series of charts", "all the peer comparison slides should start on a chart", "make charts like this sortable".

- **Combined view.** `registry._compare_overview` takes every peer strip from each product's peers screen (the ones a product's own screen hides behind a measure selector too), titles each with its product ("MRPC: Cardholders still active") and keys it by product (two products both have `per_1k`). Presenting, it shows the first chart of each product. `#all/compare` now opens that screen (the combined view's screens are addressed by id).
- **Chart first.** The per-measure takeaway ("4th of 6 REMS clients; 7.1% below the peer median") is the strip's own sentence, drawn under its title, instead of a text block above the chart.
- **Sortable bars.** Horizontal bar charts with more than two bars get Largest, Smallest, A–Z and Listed beside the chart title. Listed (the order the data comes in) is the default in the regular view; presenting a list of more than six still defaults to largest first, and the cap on how many bars fit says "Largest 12 of 16", "Smallest ..." or "First ...". The drill into a bar's row works in any order.

### 2026-11-03 — Live Review REMS: compare the last 12 months pooled, and leave out the demo client

Summary: With the real REMS file in place, the REMS peer comparison now leads with each client's opt-in rate over the last 12 months pooled, because a single month holds only tens of responses, and it no longer counts the demo client (999, Union Financial Bank) as a peer.

Aaron saved `rems_responses 2026-11-03.csv` in `Inputs/REMS` (658 rows, 14 clients, the columns the section reads). Built against it, client 1539's section showed 47 responses and 83.0% opted in in October.

- **12 months pooled.** A month of REMS is small (Client 1539's October: 47), so the monthly rate left only 5 comparable peers and moved with a handful of responses. The first comparison is now opt-ins over responses for the last 12 complete calendar months (at least 30 responses in them to be compared); the monthly rate stays as the second view and the trend. Client 1539: 85.3%, 3rd of 6 REMS clients, 7.2% above the peer median (79.6%).
- **Demo client.** Client 999 (Union Financial Bank, the deck demo client) is in the query's result from 2010; it is skipped as a client and as a peer.
- **Current** now means a response in the last six calendar months before the pull, not in the client's own last six months, which counted client 1549 (last response April 2023) as current.

### 2026-11-03 — Sheila cleans up after herself: the Transaction Intelligence cache has a size and an age limit

Summary: Sheila no longer lets her local Transaction Intelligence cache grow without end. It stays under 3 GB and clears any client not built for 21 days, least recently used first, when she starts and at the start of each Transaction Intelligence build; `ars_launcher_web.py --tidy` does it on demand.

Aaron, 2026-11-03: "my harddrive is nearly full. make sure sheila cleans up after herself."

- **What grew.** `%LOCALAPPDATA%\RPE\ti_cache` holds each client's transaction files, unzipped once, and their parquet, so the share is read once per file. Nothing ever removed a client, so it held 5.6 GB across three clients. Everything in it is rebuilt from `Inputs/Txn Files`, so a client let go costs only that client's next build a re-read.
- **The limits.** `build/local_cache.py` `trim_ti_cache`: 3 GB for the whole cache (`TI_CACHE_MAX_GB`) and 21 days unused (`TI_CACHE_MAX_AGE_DAYS`), evicting whole clients, least recently used first. The client being built is never evicted. Each client has a small stamp file (`used/<id>`) touched when it is staged.
- **When.** At Sheila's start (in the background, with `sweep_temp` for scratch a crashed build left in the temp folder), at the start of every `ti/txn_stage.stage`, and by hand: `python scripts/ars_launcher_web.py --tidy`.
- Everything else Sheila writes locally was already cleaned: build scratch (`rpe_env.temp_dir`, removed at exit and swept at the start of each build) and the launcher's working files, which live on the share. `tests/test_local_cache.py`.

### 2026-11-03 — Live Review has a Reg E Management Solution (REMS) section

Summary: Live Review has a new product section for Reg E Management Solution: responses and opt-ins by month, and how the client's opt-in rate compares with every other REMS client. It reads the saved result of the REMS query; until that file is saved it says what to run.

Aaron, 2026-11-03: "add a section for Reg E Management Solution (REMS)".

- **Data.** `sql/rems_responses_report.sql` runs against MRDB and SRDB, which Claude cannot reach, so a person saves its result as `Inputs/REMS/rems_responses <YYYY-MM-DD>.csv` (the CSV with `client_id`, `client_name`, `response_year`, `response_month`, `num_responses`, `num_opt_in`, `pct_opt_in`). The date in the name is the pull date; the month it falls in is in progress and is left out. The new `REMS` input kind is not scanned by the watch.
- **Section.** REMS is a product like ARS, ICS and CashPlease: its own rail group, colour, divider card and progress-track entry. Two screens: "REMS responses" (responses, opt-ins and the rate, to date and for the last complete month, with the monthly bars and table) and "REMS: how you compare" (the opt-in rate against every other client in the file that had responses in the last six complete months; a month under 10 responses is too small for a rate and is left out; peers are numbered, never named). A client with no REMS rows in the file has no REMS section.
- `tests/test_live_review_rems.py` pins all of it on a synthetic file.

### 2026-11-03 — Live Review: sections are organised by product, and the title cards show only while presenting

Summary: Live Review's screen list, agenda and progress bar are now grouped by product (ARS, Transaction Intelligence, ICS, MRPC, CashPlease), each with its own sections, and the product title card appears only in presenter mode.

Aaron, 2026-11-03: "the section slides should only show during presentation mode. Also, the sections need to be organized by product", "treat Transaction Intelligence as a product".

- **By product.** `story.SECTIONS` / `OPTIONAL` carry a product per section: ARS (with its Companion views) first, then Transaction Intelligence, then ICS, MRPC and CashPlease where the client has them. Each product's peer screen sits with that product, so the separate "Other programs" and "How you compare" sections are gone. The rail has a coloured heading per product and numbers its sections within it; the progress bar and the agenda follow the product ("section 2 of 5").
- **Where the 20 screens went.** "What it is worth next" is now ARS (five points) and Transaction Intelligence (what a card and an opt-in earn, branch value gap) is its own section, "What it is worth". No screen was added or dropped.
- **Title card.** Shown only while presenting; clicking into another product with the screen list, or reading in the regular view, shows no card.

### 2026-11-03 — Live Review: the ICS peer comparison uses every ICS client, not just the VIP sheets

Summary: "Referrals per 1,000 DDAs" on the ICS "How you compare" screen now compares the client with every ICS client that has referrals and a DDA count (38 peers for client 1539, up from at most 9), read from the all-clients referrals file instead of the 11 clients whose VIP sheets are pulled.

Aaron, 2026-11-03: "look at the VIP data we're pulling and use all peers for peer comparison for ICS, MRPC and CashPlease."

- **ICS.** The VIP store holds sheets for 11 ICS clients, but `Inputs/ICS Referrals/ics_referrals.csv` (the all-clients referrals pull, 87 clients) holds a row per referral for every Velocity ICS client. `peer_pool.referrals_by_month` reads it and `collect_ics` puts referrals per 1,000 DDAs (ILS DDA counts) on every client with a DDA count and a referral in the last six complete calendar months, the client included, so one source feeds both sides. The month the file was pulled in is left out. The share of the monthly goal stays VIP-only: goals are not in the all-clients file. Without the file the comparison falls back to the VIP sheets as before.
- **CashPlease** already compared against every current client with a pack (73 for client 1539), and **MRPC** against every tab of the weekly (23) for the active and take-rate measures; MRPC's share of goal is VIP-only (6 clients) because goals come from the VIP sheets.
- Tests: `test_ics_per_1k_uses_every_client_in_the_all_clients_referrals_file`, `test_the_ics_comparison_falls_back_to_the_vip_sheets_without_the_referrals_file`.

### 2026-11-03 — Live Review: sections are organised by product, and the title cards show only while presenting

Summary: Live Review's screen list, agenda and progress bar are now grouped by product (ARS, Transaction Intelligence, ICS, MRPC, CashPlease), each with its own sections, and the product title card appears only in presenter mode.

Aaron, 2026-11-03: "the section slides should only show during presentation mode. Also, the sections need to be organized by product", "treat Transaction Intelligence as a product".

- **By product.** `story.SECTIONS` / `OPTIONAL` carry a product per section: ARS (with its Companion views) first, then Transaction Intelligence, then ICS, MRPC and CashPlease where the client has them. Each product's peer screen sits with that product, so the separate "Other programs" and "How you compare" sections are gone. The rail has a coloured heading per product and numbers its sections within it; the progress bar and the agenda follow the product ("section 2 of 5").
- **Where the 20 screens went.** "What it is worth next" is now ARS (five points) and Transaction Intelligence (what a card and an opt-in earn, branch value gap) is its own section, "What it is worth". No screen was added or dropped.
- **Title card.** Shown only while presenting; clicking into another product with the screen list, or reading in the regular view, shows no card.

### 2026-11-03 — Live Review: the product title card is the deck's section divider

Summary: When Live Review moves into another product, the title card now looks like the section dividers in the Executive Review deck (the blue gradient, the orange wedge and CSI logo, the product name and its topics, three headline figures and the progress track), and it no longer shows a slide count.

Aaron, 2026-11-03: "the section dividers are good. these should look like the transition slides in our RPE deck. Also, the number of slides was wrong too, but we don't need that number of slides shown."

- Drawn the way `build/cover_divider.draw_divider` draws it: product at 52 pt, topics at 24 pt, figures at 40 pt, labels at 16 pt, the track naming ARS, TI, ICS, MRPC and CashPlease with the current one in orange. The figures are the product's own summary figures (Transaction Intelligence has no summary, so it shows the first figures on its first screen).
- The slide count is gone; it counted the story's screens for the product, which is not what the page shows. The card stays up 2.6 s and any key or click dismisses it.
- The CSI logo is a 9 KB PNG inlined in the stylesheet, so the page still needs no network.

### 2026-11-03 — Live Review: the rail and the Present button work again

Summary: Fixes a Live Review bug from the product marker released earlier today, where every click was read as "go to ARS" so the left-hand screen list and the Present button did nothing.

Aaron, 2026-11-03: "it opened but the left hand navigation isn't working", "the Present button isn't working either".

- **Cause.** The product marker set `data-prog` on the page's root element for its colours. The click handler's first rule treats any element with `data-prog` as a program tab and looks for it with `closest`, which finds the root for every click. The attribute is now `data-product`.
- `tests/test_live_review.py` pins that `data-prog` is never set on the page. Checked in a browser: rail clicks, Present and Esc, program tabs.

### 2026-11-03 — Live Review: the product is marked, and the peer screens name the client and give peer numbers

Summary: Live Review now shows which product is on screen (a coloured tag and top rule, and a title card for a moment when the story moves into another product), the peer screens call the client by its name instead of "This client", and a peer dot's hover gives that client's number instead of "Another client".

Aaron, 2026-11-03: "we also need to make it obvious when we switch between products", "on the peer reviews use the client name rather than 'This client'", "on the peer comparison mouse overs use the Client ID rather than 'another client'". Asked whether peers should show their number always, only off the presenter view, or not at all, he chose always.

- **Product.** A tag in the story bar and a 6 px rule across the top in the product's colour (ARS, ARS analysis, Transaction Intelligence, ICS, MRPC, CashPlease), and the kicker takes the colour. When the story crosses into another product a full-screen title card shows for 1.8 s ("Now showing ICS, Invitation Checking System, 4 screens"); any key or click dismisses it and the key still counts. The ARS analysis views sit among the ARS screens and count as the same product.
- **Client name.** The registry renames the client's own series ("This client") to its name on every peer screen, and the legend, hover and strip label use it.
- **Peer numbers.** `peer_pool` hands each peer over with its client number as `id`, `peers.compare` returns `dot_ids` beside `dots`, and the hover reads "Client 1234: 61%". **This replaces the 2026-11-02 rule that a peer is a value and never an id.** A peer's name, logo and CSM still never reach the page; fewer than five peers is still stated, not shown. `tests/test_live_review_peers.py` now asserts no peer name appears and that a number appears only in `dot_ids`.

### 2026-11-03 — Live Review shows as many branches as the window holds, with larger names

Summary: In presenter mode a horizontal bar chart, such as take rate by branch, now lists as many bars as fit under the title, largest first, instead of stopping at six, and the branch names are 16 pt instead of 12.5. A 1280 x 720 window still shows the largest six.

Aaron, 2026-11-03: "these branch slides can show many more branches, and make the fonts larger on the branch names".

- The number of bars is `floor((window height - 540) / row height)`, never fewer than six; a taller window or a bigger monitor shows more. Client 1539's 16 branches all show at about 1,090 px of height. What is left out is counted in the caption ("Largest 10 of 16") and is one keypress away in the table (`T`).
- Names are 16 px in presenter mode and 14 px otherwise, bar height 18 px, value labels 15 px. Live Review only; no deck changes.

### 2026-11-03 — the interior-gap rule is in the code: a month that collapses mid-series is left out, not charted

Summary: A month in the middle of an ODD extract that collapses and then recovers (Client 1539 August 2026 NSF/OD, 390 items against about 19,000) is now skipped by every comparison and trend, as the 2026-10-13 entry below describes; the code for it had not been committed.

- `month_complete.assess(..., interior=True)` and `interior_gaps` find the gap; `usable_months` is the complete prefix less any gap. `odd_completeness` sums every month and asks for interior gaps on all four measures.
- Callers read `usable_months`, never `months[:complete]`: `metrics_gen`, `lift_values`, `ticket_calc`, `responder_activity` and `james_views`. The three-month swipe window label names a month left out inside it.
- `tests/test_month_complete.py` gains the interior cases. Decks already in Outputs keep their figures until their next build.
- Also committed: the `vip-rescan` project skill.

### 2026-11-03 — The RPE Client Performance page hands over the Live Review command for each client

Summary: Build readiness on the RPE Client Performance page has a Live Review column. Copy command puts the PowerShell that opens one client's Live Review on the clipboard, and Copy Live Review script does it for every client listed.

Aaron, 2026-11-03: "give me links for the live review pages for my clients in my RPE client tracking artifact. Or if you can't give me links, then have it copy the PowerShell script."

- **Why a command and not a link.** Live Review is served on 127.0.0.1 with a fresh port and token each run, so no link to it can exist. The page hands over the command that starts it instead.
- **Which period and checkout.** Each client uses the period of its newest deck. The commands run from the checkout the refresh ran from (`DATA.live_review.repo`; `RPE_REPO` overrides it), so no path is written into the page. The script stops with a warning if that checkout has no `scripts/live_review.py`.
- **Blocked clipboard.** The artifact sandbox can refuse copying; the page then opens a box with the text selected.
- Only a numeric client id and a `yyyy.mm` period are put into a command. `tests/test_perf_live_review_links.py`.

### 2026-11-02 — Sheila is the Hub layout: every screen moved, and the old page is gone

Summary: CSM Sheila now looks and works like the Hub for everyone: a sidebar, a Ctrl K search, keyboard shortcuts, light and dark, and the slide-stack mark in the corner, on every tab (Decks, Lift Matrix, Data Issues, Slide Review, Feedback) and on the change log; the old page and the /hub switch are gone.

Aaron, 2026-11-02: "go with option E for the heading. also, move Sheila entirely to the hub layout. It's a LOT better. We need to update the other screens for the hub."

- **Everywhere.** Sheila is at `/` for everyone; `/hub` redirects there; `RPE_SHEILA_HUB` does nothing now. Old bookmarks still work: `#lift`, `#issues`, `#votes`, `#reported` open that tab, and `#lift&client=1705` opens a client. `G` then `D`, `L`, `I`, `V` or `F` jumps between tabs, `?` lists the keys of the tab you are on, and Ctrl K reaches every tab, client and action.
- **The mark.** Two stacked slides, navy in front of teal (light and dark), in the corner and as the tab icon; no orange in the header. The change log page uses the same colors and a Back to Sheila link.
- **Decks.** As in the preview, plus the ILS pre-go-live and kickoff cards on the client page (folded unless a client has something to run), and the links row (code sheet, Lift Matrix, data issues) under each client's name. The list shows one status per client, so the old "TI in Outputs" and "Companion in Outputs" chips are gone from it; each panel on the client page says when its decks are in Outputs.
- **Lift Matrix.** The overview shows the workbook row and the calculated row with the change as an up or down chip; a client's page has the rates up top and figures that follow them a moment after each edit (Enter at once), a tile for the value per account per month weighted by accounts against the workbook's, and Export held until the figures on screen are current. Same server logic, same export record.
- **Data Issues.** Clients with open items are listed with counts beside their cards; tiles filter by kind; Mark complete is one click with a toast and an Undo; the sidebar badge is the open count for the clients shown.
- **Slide Review.** One key per slide: 1 Keep, 2 Delete, 3 Appendix (each moves to the next slide not voted on), S star, C comment, N next unvoted, `[` `]` change program, W Summary; a meter shows progress; the Summary exports the CSV.
- **Feedback.** A short report form (Ctrl Enter sends, with a toast; a Report button in the top bar from any tab) beside the list of reports with their states.
- **Gone.** The old page (about 1,100 lines of HTML, style and script in `ars_launcher_web.py`), `slide_review_ui.py`, the ILS card splice in `ils_ui.py`, and the tests that pinned them; their intents moved to `tests/test_sheila_hub.py` and `tests/test_sheila_hub_tabs.py`. The routes, the build queue, the token and Host checks and the logic behind every tab are unchanged. `#100` (colors on the old page) and `#101` (no sent tracking) are on main: the Hub has no sent state, and what #100 pinned about the orange now lives in `tests/test_sheila_hub.py`.
- Updated: `ARS Deck User Guide.html` (the Sheila section names the new screens and keys). Not released.

### 2026-11-02 — a Hub-style Sheila to try at /hub (off unless you turn it on)

Summary: CSM Sheila has a second layout, the Hub look with a command palette, keyboard shortcuts and status shapes, at /hub; it opens on your own clients and is off for everyone unless RPE_SHEILA_HUB=1 is set where Sheila starts, so CSMs see no change.

Aaron, 2026-11-02: "I want a hub style layout to test on my own before rolling it out to everyone ... rip off and duplicate some of [the best of breed UIs'] look and feel ... fun to use and effective."

- **Turn it on.** Set `RPE_SHEILA_HUB=1`, start Sheila as usual, and open the address she prints with `/hub` on the end. Without the variable `/hub` answers 404. The same token and localhost checks apply, and the page talks to the same API as the classic one, so a check or build started there is the launcher's own.
- **Your clients first.** The server works out once, at startup, which CSM the signed-in person is: the Windows login (`aaron.burgard`) matched to the Client CSM List's CSM name (Aaron Burgard) or to the local part of that CSM's email in `CSM Contacts.csv` (`rpe_env.contact_by_name`). The Hub then opens filtered to that CSM with "Showing Aaron Burgard's clients · Show all", and the CSM filter still switches. No match, or more than one, filters nothing and says so in one quiet line, never a wrong CSM. `RPE_SHEILA_CSM="Name"` replaces the login (for testing, or for someone running Sheila from another login). It is a convenience, not security, and only the Hub does it; classic Sheila is unchanged.
- **What is real.** The Decks view: the client list (search, CSM filter, five KPI tiles that filter it), the client page with the Executive Review, Transaction Intelligence and ARS Companion cards, their checks, Build / Rebuild (with a Yes before a deck in Outputs is replaced), the build queue and live steps, Show in File Explorer, the cycle menu and What's new. Lift Matrix, Data Issues, Slide Review and Feedback are links to the classic page, which now opens a tab from `/#lift`, `/#issues`, `/#votes` and `/#reported`.
- **Statuses.** Ready, Building, In Outputs, Needs attention and Blocked, each a shape as well as a colour. There is no sent state anywhere: that stays in the delivery dashboard.
- **The feel.** Linear's dense rows with a status shape in front and J / K / Enter; Vercel's pulsing dot for a build (it, the Building tile's ring and the build steps move only while a build is running or queued; with nothing running the tile is a still ring); Raycast's Ctrl K palette and compact mode; Stripe's tinted status pills; skeleton rows while loading; toasts; a short confetti burst when a deck lands in Outputs (not under reduced motion). Clicking the open client's row again (or Enter on the cursor row, Back on a phone) closes it and returns to the Decks overview with "Waiting on you"; a build for it keeps running and its steps are back when you open it again. The glass sidebar, both themes and the palette come from the Pack 205 Hub. The selected client is a tinted fill with a thin ring, no accent bar.
- Superseded the same day by the entry above: the Hub is now the only page and the gate is gone.
- `tests/test_sheila_hub.py` pinned the gate, the token and host checks, no sent wording, every looked-up element present, every colour defined and legible in both themes, the selected row with no accent bar, and who-is-asking (by name, by email, none, ambiguous, override). No deck code changed; nothing was released.

### 2026-11-03 — Live Review: the review presented from a web page, as a full suite with peer comparisons (prototype)

Summary: `python scripts/live_review.py <id> --period <yyyy.mm>` presents a client's review from a web page on a local server, now as a seven-section storyline (the ARS screens, six ARS analysis views and seven Transaction Intelligence screens, with an agenda), plus a first screen or two each for ICS, MRPC and CashPlease and an anonymous "How you compare" screen for each of those three. It reads the packs a deck build left behind, builds nothing, writes nothing to Outputs, and is not in CSM Sheila or the release.

Aaron, 2026-11-02: "what if we presented results from a presentation web page instead of PowerPoint"; "we would run it on the local Python server the way we do for Sheila"; test client 1539. 2026-11-03: "go through them and pick the most impactful as if you're a banker in charge of retail performance"; the product is called **Live Review**; "build in peer comparisons for MRPC, ICS, and CashPlease".

- **Name.** `review_page.PRODUCT_NAME = "Live Review"` is the one constant the page title, header and server banner read. The script stays `scripts/live_review.py`; the package is `build/review_page/` (a package named `live_review` beside that script breaks imports).
- **Same numbers as the deck.** ARS reads `Build Artifacts/launcher/<period>/<id>/` and uses the deck's own P&L, ratio and Lift Matrix functions; the analysis views read the Companion build's `combined_insights.json`; the TI screens read `ti_pack.json`. ICS, MRPC and CashPlease read what their deck builders read. A pack that is not there is a greyed program or a "run this first" state that names the command: nothing here builds a deck or starts the 25-minute transaction run.
- **The storyline** (`story.py`, ranked table in `docs/LIVE-REVIEW-SELECTION.md`): The program; Where the revenue comes from; Branch performance; Member behavior; Competition and leakage; Attrition and deposits; What it is worth next; then, for a client that has them, Other programs and How you compare. 20 screens chosen from the 38 Companion views, the 151-slide TI cut (PR #106's cleaned deck) and the 7 ARS screens, each tying to dollars and naming a decision. Sections show in the nav and as a progress strip; arrows walk every section; **A** opens the agenda.
- **Every figure traces to a pack.** `trace.audit` fails the server on a number no pack or derivation explains, a number in a sentence no pack figure explains, a banned word, or "lift" as prose. Complete months only (`month_complete`): Client 1539's Aug 2026 NSF/OD is a gap in the line, not a zero; a month in progress is in no rate or trend.
- **How you compare** (`peers.py`, `peer_pool.py`; `peer_data.py` is the per-client ICS / MRPC / CashPlease reading moved out of `refresh_performance_dashboard.py`, which imports it back, so the dashboard and Live Review read each sheet one way). The client against the other clients on the same program: its value, the peer median and middle half, its rank ("3rd of 14 ICS clients", the +/-2% "almost flat" wording against the median), a strip plot with every peer an anonymous dot, a metric switch, the client against the median over the last complete months, and the histogram. **Privacy:** nothing carrying another client's name, id, logo, CSM or any keyed value reaches the page, the model JSON or the Sources drawer (the collectors hand back values, not clients); fewer than five other clients on the program, or fewer than five with current data for a metric, is stated and nothing is shown. Months align like for like and fall back (said on the screen) to the latest month enough peers share. MRPC revenue is left out: VIP's revenue is stale.
- **Presenting at 1280 x 720:** the slide is the finding as the headline, up to four tiles, one chart (the largest six bars of a long one) and the first so-what line; the table is **T**, the sources **S**.
- **Not** in CSM Sheila's page, the release, Outputs or `deliveries.json`. `release_launcher.ps1` mirrors `build/` and `scripts/`, so the package travels as inert code; add `/XD review_page` there to keep it off the share. Tests: `tests/test_live_review.py`, `test_live_review_story.py`, `test_live_review_peers.py` (synthetic client 9999 and peers 7001 to 7009; the peer test serialises the model and the page and asserts no peer id or name is in either).

### 2026-11-02 — Transaction Intelligence deck cleanup: twelve pairs of charts drawn as one slide, nine repeated slides left out, two charts fixed

Summary: the Transaction Intelligence deck is 21 slides shorter (109 to 88 on 1776) with the same figures: twelve pairs of one-chart slides now share a slide, two charts side by side, and nine slides that repeated another are left out. A chart that drew no bar for card spend now draws it, and the attrition-by-branch chart no longer lets a one-account branch set its scale.

Aaron, 2026-11-02: "go through the entire transaction intelligence deck and optimize and clean it up. There are certainly some redundant slides there. There are slides that don't generate data. There are charts that can be combined into one slide."

Nothing was recomputed: no figure, headline or note changed, and the ARS deck, its metrics and its template are untouched. Measured on 1776's own 2026-11-02 compute, both lenses: 109 slides before, 88 after.

- **Pairs drawn as one slide** (`ti/deck/combine.py`; each chapter lists its pairs in `COMBINED`). Each builder is run against a probe that records its headline and its one chart; the two charts are then redrawn at half a slide, so their type keeps its size, and each panel is captioned with its builder's own headline. The pairs:
  - Transaction Intelligence: relationships' age and turnover; card spend by age and by tenure; merchants rising, falling, new and faded; card dollars by merchant and by category; PIN and signature.
  - Competition: what competitors take and how much of the account they own; payment apps and buy-now-pay-later.
  - Attrition: cohort closure and survival by tenure. Deposits: how members are paid and how steady it is; members who stopped being paid and how long since money last arrived. Campaign: program reach with response by offer; depth of engagement with first-time against repeat responders.
  - A pair that cannot share a slide is drawn as it always was and the build log says why: a half draws a table, tiles of its own or two charts, a half-width figure would land under 0.86 of its size, or one half is declined for the client (the other is drawn alone, the declined half is recorded as declined). The two economics stacks were tried and left apart: 17 and 9 columns do not fit in half a slide.
  - The rail of key figures on each half is not carried over; each panel's caption is the headline that carries the figure.
- **Slides left out** (`ti/slides.json`, "toss", each with its reason under `_tossed_2026-11-02`): How the money moves; How deep the leakage runs; Card behaviour by lens; What the dictionary does not know yet; Where we leak, by branch; Banks against the ecosystems; ICS never activated; ICS sustained activity; ICS closure hazard. Each repeats a figure another slide carries, or is about our own tooling. A slide with a combined slide's title keeps "keep" for its parts, which still draw alone when their pair cannot be combined.
- **A chart that drew no data.** "What arrives against what leaves" drew inflow but not card spend: the axis started at zero and the negative bar sat off the canvas, its label (`$-644,976,863`) over the axis labels. `charts.value_waterfall` now reaches left of zero and writes `-$644,976,863`.
- **The attrition-by-branch chart** drew every branch although its headline and footnote rate only those with 150+ accounts at risk, so a branch of one account that closed read 100% and one of 35 read 40%, and those bars set the scale for the twelve real ones. It now charts the branches the footnote names (with fewer than three over the floor, all of them, as before) and the footnote says "charted".
- **A validation FAIL that blocked a build.** The ICS quality slide's first tile (`37%` over a two-line note) was a FAIL on 1776 on `main`; the note no longer carries "(the ARS synergy)" and fits one line.
- **Half-width charts.** `_untangle_ticks` breaks a multi-word tick label over two lines before it angles it, and the band-stack legend takes two rows, when a figure is under 7in wide.
- Not changed, and worth Aaron's call: slides that overlap the Executive Review deck (DUPLICATES.md rows 12-14, 16, 28) are kept; null-finding slides ("Depth against growth", "Competitor spend before closure") are kept because the finding differs by client.

### 2026-11-02 — the ARS branch tables move to the Appendix; the main deck keeps the branch charts

Summary: the take-rate-by-branch table and the Reg E opt-in-by-branch table are no longer in the main ARS deck. The Appendix now carries every branch for each: Take Rate by Branch, Reg E Opt-In by Branch (all personal accounts) and Reg E New Accounts by Branch, over as many pages as the branches need. The charts stay where they were.

Aaron, 2026-11-02: "in the executive review deck for branch data around debit cards and Reg E, I want the full branch performance in the appendix. We don't need the branch detail in the main deck, just the charts."

- **Main deck.** "12-Month Take Rate by Branch" (the template's monthly table) and "Reg E Opt-In by Branch — Last 12 Months" are gone from the main deck; the branch bar charts on the two Take Rate slides and the two Reg E slides are unchanged. Two slides fewer in the main section.
- **Appendix.** `branch_appendix_slides.py` adds "Appendix: Take Rate by Branch (k of n)", "Appendix: Reg E Opt-In by Branch (k of n)" (all open personal debit-card holders, new) and "Appendix: Reg E New Accounts by Branch (k of n)" after the Branch Reference. Every branch the metric reports is listed (1441: 27 branches, two pages each); a branch under the threshold (15 new accounts, 40 holders) is no longer lost: the remainder against the program figure is an "All other branches" row, so each table ends on a Total that is the number the chart slides state. Order is unchanged (take rate by branch number, Reg E by rate).
- **Type.** The tables are 12 pt, 15 lines a page; `restyle_fonts` leaves them there by the table's shape name (`BRANCH_DETAIL_TABLE`), replacing the "Reg E Opt-In by Branch, 14 rows" title rule. Everything else on the slide keeps the 16 pt floor.
- **Mechanics.** The template slide is dropped in phase 2 with the other orphan (strip, then add), so no partname is freed for a later slide; nothing was added to or removed from `ars_template.pptx`. `rege_branch_slide.py` and its two-table layout are retired (the slide's content is the third appendix family). The opt-in "Where Cards Lag" view now anchors on "12-Month Eligible Take Rate — Business". `slide_inventory` lists the three appendix families and no longer lists the two main-deck slides, so Slide Review follows the build.
- **Not changed.** `templates/ars_template.pptx` still carries the old slide (it is the build's source, dropped at build time); the Companion and Transaction Intelligence decks; assemble_combined (the Appendix is ARS-only and travels with the ARS deck).

### 2026-11-02 — the Contact Us slide is the Questions & Discussion gradient with the contact centred

Summary: the Contact Us slide is now a full-bleed navy-to-blue gradient slide like Questions & Discussion, with the CSI logo, the title and the CSM's name, title, phone and email centred and grouped closely, instead of a flat navy card with large gaps between the lines.

Aaron, 2026-11-02: "add this gradient to the contact card", then, seeing it: "there's too much space between the lines on the contact card. we need to do something else with that slide." He chose the full-bleed design from three (a compact gradient card, a wide card, a full-bleed slide).

- **Slide.** `shapes.draw_contact_slide` draws it for every deck: the closing slide's gradient (`build/assets/csi_brand/closing_fill.xml`, 00274C at 37% to 035B95 at 100%, the one place the stops live), the white CSI logo, "Contact Us" at 44 pt, then the contact centred: name 30 pt, title 18 pt bold orange, phone 20 pt and email 18 pt together with a small drawn icon each. Like the closing slide it has no slide number and no data logo. No phone on file means no phone row and the email takes its place. One contact, or two columns for the ICS program contact beside the CSM.
- **Who draws it.** `fill_contact_slide` (was `fill_contact_card`) redraws the shell's slide whole for the ARS, MRPC, CashPlease, Transaction Intelligence and ILS decks, and the ICS, MRPC and ARS builders' own Contact slides call `draw_contact_slide` instead of drawing a card and a title, logo and number beside it. The contact is still `rpe_env.csm_contact`'s, never typed into the code. `contact_card_lines` and the card constants are gone.
- **Text.** Every line is 16 pt or larger and white, except the title line, which is bold orange at 18 pt (large text): about 3.6:1 against the gradient in the first column and 3.1:1 in the second, against 4.5:1 on the flat navy.
- **Divider detection.** The slide is full bleed with a 44 pt title, so `cover_divider.is_divider` took it for a section divider and the ARS builder redrew it as one (title and name only; the golden deck test caught it). It is excluded by title, like Questions & Discussion.
- **Not rebuilt.** Decks already in Outputs keep the old card until their next build. `tests/test_contact_slide.py` and `tests/test_csm_contact.py` pin the stops, full bleed, one and two contacts, the 16 pt floor, the grouping, the icons and that every builder goes through the helper.

### 2026-11-02 — five greys instead of eight

Summary: the deck palette now has five greys, one for each job, where it had eight; no deck is rebuilt, so the change shows in each client's next deck as a slightly paler card, line or tertiary bar.

Aaron, 2026-11-02: "I do want you to align the grays across the deck so we don't have a bunch of different grays out there. Don't rebuild anything. We can wait for new decks."

- **`brand.py`.** `TICK`, `LABEL`, `ROWALT`, `GRID`, `MUTED` stay. `TILE` (#ECF0F4), `HAIRLINE` (#D9DEE5) and `LIGHT` (#C9D6E3) are now aliases of `ROWALT`, `GRID` and `LABEL`, so every import keeps working. The largest shift is `HAIRLINE` to `GRID` (a slightly fainter left spine on the ARS and MRPC charts); the others move by two points or fewer. The comment that said there were five greys had been wrong since `LIGHT` and `HAIRLINE` were added. `CANCEL_RAMP`'s pale slice follows `LABEL`.
- **Builders.** Hard-coded near-greys now read the role: `build_ars_gen` (text grey, band), `build_ics_gen` (text grey, panel, and the table stripe `#F2F5F8` -> `ROWALT`), `build_mrpc_gen` (the callout subline), and `status_slides` (a second text grey, `#5A6778`, one step from `TICK`). The Pre-GL/ILS deckkit and the ported v5 code keep their own values.
- **Guard.** `tests/test_brand.py` pins the five, keeps them visibly apart, and fails on a builder that declares a retired grey (a line that must read one back from a template says `retired-grey-ok`).
- **Checked.** `LIGHT` is never drawn beside `LABEL` as separate series: ARS charts alias their own `LIGHT` to `STEEL_SOFT`, and ICS, MRPC and CashPlease charts do not draw `LABEL` as a series. Unit suite and the template gate pass (0 FAIL, 0 layout drift); layout baseline not re-snapshotted, no deck rebuilt.
- **Not changed.** The template shells still carry the old stripe `#F2F5F8` (105 uses in the ARS shell, 76 in ICS) and `#ECF0F4` panels; MRPC reads `#ECF0F4` back from its shell on purpose. Regenerating the shells is the next step. CSM Sheila and `dashboard.py` have their own greys and are a separate change.

### 2026-11-02 — the RPE Client Performance page is in the Hub look and lists one CSM's clients

Summary: the RPE Client Performance page now looks like CSM Sheila's Hub, and it lists only one CSM's clients (Aaron Burgard's by default) instead of every CSM's.

Aaron, 2026-11-02: "rebuild the RPE Client Performance artifact in hub fashion. Also limit that artifact to my own clients, since we now have Sheila."

- **Scope.** `refresh_performance_dashboard.py` takes `--csm "Name"` (else `RPE_DASH_CSM`, else Aaron Burgard)
  and decides whose clients these are BEFORE it reads anything for a client, from the Client CSM List. Another CSM's
  client is no longer extracted and is not in the embedded dataset: the old page carried all five CSMs' clients and
  filtered them in the browser, so every client's figures were in the page for anyone who could open it. There is no
  "all CSMs" option, a client no list names is left out rather than guessed, and a CSM with no clients stops the build
  rather than publishing an empty page. The scope is in the content hash. Rankings now say "among your N clients".
- **The CashPlease company row** still benchmarks against every current Velocity CashPlease client, but it now
  carries rates and averages only. Its loan, principal and DDA totals were sums over other CSMs' clients and are gone.
- **The page.** Rebuilt on the Hub's frame: a glass sidebar that folds to a rail and a bottom bar on phones, KPI tiles,
  dense rows, light and dark themes, the slide-stack corner mark, 44 px targets. Sections are Overview, ARS, ICS, MRPC,
  CashPlease, Build readiness and Needs a CSM, with the workflow page linked as "How decks are made". The CSM and
  product filter chips are gone (one CSM; the sidebar is the product filter); a find box filters the view by name or
  number. Each program view has KPI tiles, a ranked chart with a table view, a trend chart of all the clients together
  with a hover readout and a table view, and the sortable table it always had. Hub colors only, no orange; the four
  program colors were validated with the dataviz script (light on white, dark on #141D38).
- **Unchanged:** every figure and its source, the newest-at-or-before-the-cycle rule, complete months only, Mark sent
  and Undo send, the Build readiness period picker, `--mark-published`, `--merge-sent` and `--export`. The sent
  records the page writes keep the same store keys, so the daily task's `read_db` / `--merge-sent` step is unaffected.
- **Tests:** `tests/test_refresh_performance_dashboard.py` pins the scope (an out-of-scope client is not read and is
  nowhere in the dataset or the page), the company row's shape and the new page's frame; the pins on the removed
  filter chips went with them.

### 2026-11-02 — Sheila no longer reads or shows whether a deck was sent

Summary: CSM Sheila (the page and Sheila in Claude) no longer shows a Sent chip, groups clients as "Sent", or reads deliveries.json; whether a deck went to the client is tracked only in the delivery dashboard, and a deck no longer in Outputs now builds without the "already made" question.

Aaron, 2026-11-02: remove anything involving tracking and the sending of decks from Sheila; that stays in the delivery dashboard.

- **Page.** The client list's and the Executive Review card's Sent chips are gone, and `compute_clients` / `compute_status` no longer call `deck_status.read_deliveries`.
- **Pre-build check.** `ars_launcher.built_line` asked "already made" for a deck in Outputs **or** one recorded as sent. Only Outputs remains (the Transaction Intelligence and Companion checks already read Outputs alone). What the sent half protected: a deck sent to the client and then moved out of Outputs (archived by a newer build, or filed by hand) asked before a rebuild; it now builds at once and replaces what the client may hold. Only Aaron recorded sends, so no other CSM's clients had it.
- **Sheila in Claude.** `my_month` drops the "Sent" group and labels in-Outputs decks plainly; the client brief, the meeting-prep sheet and the client list no longer print sent state.
- **Signatures.** `rule_checks`, `all_checks`, `built_line`, `ti_checks` / `ti_status`, `companion_checks` / `companion_status`, `build_ti`, `build_companion` and `_context` lose their `sent` argument.
- **Untouched.** `scripts/dashboard.py`, `scripts/deck_status.py` and `Build Artifacts/deliveries.json`; `tests/test_sheila_*`, `test_deck_status` and the launcher and dashboard suites pass.

### 2026-11-02 — Sheila draws the current orange, defined colours and readable label grey

Summary: CSM Sheila's page now uses CSI Orange #F15D22 (it still drew the old #F47A29), the report dialog's labels and the period menu's hover now show (they named colours the page never defined), and the grey on small labels and times is dark enough to read.

Aaron, 2026-11-02: "If Sheila has known issues, go ahead and fix those separately."

- **Orange.** `--orange`, `--focus`, the period pill's and Delete vote's glows, and the change log page's rules moved from #F47A29 to #F15D22 (the Sept. 2026 brand template).
- **Undefined variables.** `var(--rowalt)` (the period menu's hover) is now `--soft`, and `var(--muted)` (report dialog labels and hint) is `--ink2`; both used to resolve to nothing.
- **Label grey.** `--ink3` measured 3.1:1 on white (2.8:1 on the fill) in light and 4.0:1 on the dark fill; small text needs 4.5:1. It now equals `--ink2` in each theme (#566370 light, #A7B4C1 dark), which also takes one grey out of the page.
- `tests/test_sheila_palette.py` fails on the old orange, on any variable used but not defined, and on label greys under 4.5:1 on any ground in either theme. No deck changes; nothing was rebuilt or released.

### 2026-11-02 — the branch charts and the Reg E by Branch table show more branches

Summary: the take-rate and Reg E branch charts now seat up to 30 branches instead of 12, and the Reg E by Branch table lists up to 27 branches in two side-by-side tables instead of 10 plus an "All other branches" row.

Aaron, 2026-11-02: "let's see if we can expand the debit card and Reg E by branch slides to show more branches."

- **Charts.** `chart_lib.BRANCH_CAP` 12 -> 30; the rate labels drop from 10 to 9 pt past 20 bars. Tick labels were already measured and shrunk to fit their slot.
- **Table.** `rege_branch_slide` uses two tables of 0.26in rows when the branches do not fit one (14 left, 13 right plus the Total); past 27 the last slot is an "All other branches" roll-up. A client with 10 or fewer branches is unchanged.
- Found on 1441 (27 branches: 12 charted, 10 tabled, 17 rolled up).

### 2026-11-02 — Account status reads the client's code sheet when the wording and O/A/C/X codes do not

Summary: a status that neither the generic wording nor STAT_CODE_MAP recognizes is now read from the client's own code sheet (`ars_code_tables.json`, `status_codes`). A blank code counts as a code when the sheet lists it. Statuses that already classified are unchanged.

James Gilmore, 2026-11-02: the 1585 build stopped at metrics_gen with "no open personal debit-card holders, so there is no Reg E base". The ODDD and the code sheet are both correct: 1585 writes numeric codes with its own wording (1 New Acct Opened Prior Business Day, 2 File Maintenance, 3 Account Closed, 4 Pending Close) and leaves both fields blank on 2,572 accounts, and its sheet lists blank, 1 and 2 as active. "It needs to align with the codesheet on file, and recognize a null and numeric value."

- **Where** (`build/ars_pipeline/odd_rows.py`): `client_of(path)` reads the SRDB from the ODD file name; `client_status_codes(cid)` loads the sheet. `isopen`, `status_class` and oddd_optimize's `classify_status` consult it only for what they do not already recognize. Callers pass the client: metrics_gen, product_mix_slide, excluded_accounts_slide, combined_insights, lift_values, responder_activity, ticket_calc, oddd_optimize.
- **Inactive is not closed.** A sheet-inactive code is closed only when the sheet's own description says closed, charged off or purged (1585 code 3). 1226 DORMANT and 1637 F Frozen stay unknown, as before.
- **1585 figures:** Reg E base 0 → 11,623 (3,998 opted in, 34.4%). Product Mix open 31,673; Excluded Accounts 12,711 closed with no unmapped-status flag.
- **Other clients:** 1549, 1204 and 1637 Reg E bases unchanged. 1509 gains 4 blank-status accounts as open (not in the Reg E base). **1226** goes from no Reg E base to 5,865, because its sheet lists ACTIVE and INACTIVE as active; it was a known data issue, so review its next deck.

### 2026-10-30 — Transaction Intelligence: Sheila's 1798 slide review, fixed in the builder

Summary: Transaction Intelligence decks no longer ship blank charts, "Not shown for this client" pages, "n/a" cards or raw merchant names, and their text is easier to read. Repeated slides are folded together, so 1798's deck goes from 144 slides to 81.

Sheila's 1798 slide review, 2026-10-30 (`Notes\Slide review\TI and ARS notes - 1798 - 10.30.xlsx`): 5 blank charts, 22 "Not shown" slides, empty Deposits and ICS sections, 9.5–10pt text on 109 slides, figures that disagree (11,669 vs 13,983; Cash App $78M against a $49.6M total; 908 vs 20,991; $524 vs $371 a month), 17 groups of repeated slides, and the Summit promo ahead of the agenda. James Gilmore, 2026-10-30: fix it in the pipeline, not the deck; "cash app and the p2p stuff need to be in".

- **Blank charts, and a gate.** The v5 month labels ("Jan24") failed the house month-axis check. `Deck.chart` caught the error, the chart was silently left off, and the deck still validated 0 FAIL. Month ticks now go through `periods.axis_months` (`charts._axis_labels`, and at the cohort, PIN/signature and campaign call sites), so six charts on 1798 draw again. A chart that still fails stops the build (`helpers.ChartFailed`), so the deck never reaches Outputs with a gap.
- **Declined slides are hidden for that client** (exception to "never drop slides automatically", TI only, approved by James; see `CLAUDE.md`). Each is logged as `[--] hidden for this client` and listed in `art\hidden_declined.json` and the pack's `hidden_declined`. A chapter with nothing left loses its divider and agenda row (Deposits and ICS on 1798).
- **Type floors.**
  - Subtitles 14pt (never below 12).
  - KPI and rail labels and notes 12pt.
  - Tables 10pt; a long table ends "+ N more rows not shown" instead of shrinking.
  - Footnotes at least 10.5pt.
  - Chart text drawn at 13pt, about 12pt on the slide.
  - Month axes carry at most 12 labels.
- **Names and copy.**
  - `labels.display_name` gives "Lowe's", "Circle K", "Walmart", "Mountain America CU".
  - "One unclassified counterparty is"; "peaks at 7.7% at 5-10 years".
  - IC rate as 0.68%; the rate card always states its unit ("$1.86 to $30.58 a month").
  - Singular counts read correctly ("1 card has been issued"); "program" is said once on the hero.
- **No "n/a" cards.** Missing values on the attrition slides are stated in a note, not drawn as cards. "Competitor spend before closure" now reads the month just before close; it used to read the month furthest from it.
- **Figures that disagree are labelled, not recomputed** (no compute changed):
  - 11,669 unique accounts vs 13,983 account-category relationships.
  - Cash App is one figure, $78.3M (`comp_ecosystems`), on the payment-ecosystems slide, shown as P2P and wallet flow outside the $49.6M paid to financial products. "Banks against the ecosystems" is kept, so the P2P story stays in.
  - 908 (ODD-only stressors) and 20,991 (plus banking elsewhere) side by side.
  - $524/mo (three months after mail) and $371/mo (12 months on) on one chart.
  - Circle K's two card descriptors are combined: down $100K, not up $4.6M.
- **Repeated slides folded** (combine groups A–Q). The replaced titles are set to "toss" in `ti/slides.json`.
  - $49.6M leakage 4→1; card mix 2→1; signature/PIN 4→2; responder leakage 3→1.
  - Competitor reach + Synchrony 4→1, as a penetration × $ quadrant; concentration 2→1.
  - Attrition by branch/group 2→1; stressors 2→1.
  - Reach funnel 2→1; responder gain 6→1; P&L / booked vs DiD 3→1; tier movement 4→1; offer return 2→1.
  - Value per account 4→2.
  - The 12 mailer summary slides are now one "Mailer summaries" table.
  - Tossing "The campaign hero" applies to every client, so a client with no workbook loses that fallback slide.
- **Executive Summit** now sits just before Questions & Discussion in TI decks (`build_ti_gen.summit_before_questions`). RPE decks are unchanged.
- **New chart options.** `line_with_base(..., highlight=)` and `branch_quadrant(..., size_idx=)` are added for later use.

### 2026-10-30 — Sheila reaches Claude as a Claude Desktop extension, and her launchers no longer touch Claude

Summary: Sheila in Claude is now the "CSM Sheila" extension, `CSM Sheila.mcpb` in the CSM_Reporting folder, that a CSM installs once in Claude Desktop. Opening Sheila's page or the command-line launcher no longer changes anything in Claude.

James Gilmore, 2026-10-30: "none of this should be in the sheila.bat gui"; asked how a CSM should get Sheila in Claude instead, he chose a Claude Desktop extension.

- **The extension.** `sheila_mcp/pack_extension.py` writes `CSM Sheila.mcpb`, and the release puts it in the CSM_Reporting root beside the launchers. It is MCPB manifest 0.3, a Windows-only `binary` server. Its version comes from `VERSION`, and its tool list is read from the server's own `@mcp.tool` functions, so the two cannot drift. Its one setting is the CSM Reporting folder (default `M:\CSM_Reporting`).
- **No code inside it.** `extension/server/sheila.cmd` runs the share's `runtime.cmd` (the refresh Sheila's page does), then serves `python -m sheila_mcp` from the PC's copy. A release therefore reaches Claude the next time Claude starts. `runtime.cmd` reads nothing from stdin and writes only to stderr, because stdout carries Claude's messages. A test started it as Claude does, from a folder with spaces in its name, against a test share: 15 tools and a working tool call, about 10 seconds on first copy.
- **The launchers never touch Claude.** `runtime.cmd` no longer runs `sheila_mcp/register.py`, and `register.py` is gone. A test fails if a launcher mentions Claude again.
- **Two Sheilas avoided.** A PC that opened Sheila on this morning's release has a `sheila` entry in `claude_desktop_config.json`. `legacy.py` runs when the extension starts and removes that entry: only an entry whose script is `sheila_start.py`, keeping a `.bak`. It also deletes the old `sheila_start.py`.
- **The user guide** has a "CSM Sheila in Claude" section on installing the extension.

### 2026-10-30 — Sheila in Claude: the CashPlease report and portfolio, peer compare, the one-pager, and client brief and prep

Summary: six more things a CSM can ask Sheila in Claude, all answered from the share: one institution's CashPlease against all CashPlease clients and the current cohort; the whole CashPlease book; how a client's ARS figures rank against every client built the same cycle; a one-page view with the figures worth saying; and a client brief and a meeting-prep sheet.

James Gilmore, 2026-10-30, of his v5 tools cashplease_*, ars_peer_compare, client_one_pager, client_brief and client_prepare: "these need to be in there".

- **They read the share, not James's v5 folder** (`sheila_mcp/reports.py`). CashPlease comes from `Build Artifacts\cashplease\packs\` (the packs the CashPlease build writes from the newest export in `Inputs\CashPlease`) and the dashboard's current-client cohort. Peer figures come from each client's `Build Artifacts\launcher\<period>\<id>\metrics.json`, the numbers its deck was built from. Programs, revenue, readiness and decks come from `perf_dashboard\dataset.json`.
- **Peers are every client whose ARS deck was built the same cycle.** With fewer than five, Sheila gives ranks, not percentiles. Measures: debit take rate (all and new), Reg E (all and new), latest response rate, repeat responders, new-account and book activity, debit on open checking, and 1- and 3-year retention. All are percents as the deck shows them. Responders per 1,000 is left out until its base is confirmed.
- **The one-pager's figures must earn their place:** each beats the client's own prior cycle by at least a point, or the peer median by at least two, with five or more peers.
- **CashPlease portfolio** leaves cancelled institutions out of the book and repeats the CashPlease build's own flags (no DDA count, under 12 months).
- **Brief and prep drop James's flows.** Notes, tasks, calendar and mail are each CSM's own Microsoft 365: the brief says so, and Claude is told to use the CSM's Microsoft 365 connector for them when it is on. Prep adds what to fix before the call (no deck, deck not sent, a failed build, missing inputs) and what to raise.

### 2026-10-30 — Summit pages can carry a chart beside a section, and Summit pages are routed to the skill

Summary: the Summit one-pager builder can place a chart beside any section's bullets, and CLAUDE.md now routes Summit one-pager requests to the skill.

Aaron, 2026-10-30: "Will you automatically use skills for doing projects like this, or do I need to tell you that explicitly?"

- **Routing.** A row in the CLAUDE.md routing table sends "Executive Summit one-pager", "Summit handout" and "Key Performance Metrics page" to the `summit-one-pager` skill, so a session reads it at the start instead of rebuilding the page from a scratch folder.
- **Section chart.** `kpm_page.py` takes `chart` and `chart_w` on a section; `kpm_charts.py` has a `share` chart type for percentages. Used on client 1632's Account Engagement section.

### 2026-10-30 — the Summit one-pager skill builds the Key Performance Metrics page

Summary: the Executive Summit one-pager skill now covers the multi-program Key Performance Metrics page used for Fort Lauderdale, with its builder, chart helper and brand template kept in the repo.

Aaron, 2026-10-30: "If you aren't using and updating a skill to build these, you should do that."

- **Builder.** `.claude/skills/summit-one-pager/kpm_page.py` builds one page from a JSON spec (four tiles, a chart, sections of bullets, notes that name every source). It draws a border on the logo badge, reads the contact line from the client's own CSM through `rpe_env.csm_contact`, refuses notes with no sources, and can measure wrapped lines so the gaps between sections come out equal. `kpm_charts.py` draws the year-over-year bar chart and the monthly bars; `assets/brand.pptx` is the 2026 CSI brand template.
- **Skill.** `SKILL.md` now describes both pages. The Key Performance Metrics process is: attendees from Aaron's list only, one read-only verification pass per client against the newest reports, the build, a render in PowerPoint that is looked at, and a save to OneDrive with the previous version kept. Aaron's corrections of 2026-10-30 are recorded as standards: year over year not month over month, check the longer window before quoting a short one, no unproven branch counts, name the basis of every figure, equal section gaps, a border on the logo.
- **Test.** `tests/test_summit_kpm_page.py` builds a synthetic client with no logo and no data root and pins the border, the sources in the notes, the contact line and the equal gaps.

### 2026-10-30 — Sheila in Claude: every CSM can ask her for their reporting

Summary: Sheila is now also a connector in Claude Desktop. A CSM can ask "where am I this month?", "build 1798", "what's in 1798's TI deck?", "where does slide 127's 9.7% come from?" or "run the PGL for 1737", and Sheila answers from the same checks and builds her page uses. Nobody sets anything up: opening Sheila adds her to that PC's Claude.

James Gilmore, 2026-10-30: "turn my m365 tools into Sheila tools ... Sheila, create this report"; "this will be for all CSMs"; "it should be built once, no csm has to do it"; "the focus is ... communicating with our Sheila via claude".

- **A second front door, not a second Sheila.** `sheila_mcp/` serves 15 tools: `my_month`, `clients`, `client_status`, `build`, `build_progress`, `build_queue`, `deck_summary`, `review`, `explain`, `outputs`, `data_issues`, `ils_status`, `ils_run`, `ils_progress` and `whats_new`. Each calls the function the matching button calls (`clients_doc`, `status_doc`, `start_build`, `job_doc`, `issues_doc`, `changelog_entries`, `ils_runs.client_doc` / `start`), so the page and Claude cannot disagree.
- **A deck in Outputs is replaced only on a yes.** `build` returns what it would replace and asks; it rebuilds only when called again with `confirm=true`, after the CSM says so. A blocked client is refused with the launcher's own stop lines. A client whose page offers only the combined button (no ARS, or Aaron's multi-program clients) builds combined, as the page does.
- **One build at a time on a PC, whichever door started it.** `Job.run` takes `%LOCALAPPDATA%\RPE\build.lock` before starting `ars_launcher.py build`; a build that has to wait shows "Waiting for another build on this PC to finish". The OS drops the lock if a build dies.
- **`build --ti --deck-only` from Sheila.** `build_cmd`, `Job` and `start_build` take `deck_only`, so a slide-only Transaction Intelligence redraw can be asked for. It replaces the decks in Outputs, so it asks first too.
- **The validator's full report is kept beside the deck** (`<deck>.pptx.validation.txt`, written by `run_validator`), so "what needs my review" names each slide and reason, not only "26 REVIEW". Decks built before today have only the count.
- **"Where does this number come from"** (`explain`) gives the slide's headline, its figures in reading order, the source its speaker notes name (extract file, lens, analysis), and any validator finding on that slide.
- **No new packages.** The MCP stdio protocol is spoken with the standard library (`sheila_mcp/stdio.py`), so Sheila's Python runtime is unchanged and nothing new is unpacked on any PC.
- **Built once.** The release copies `sheila_mcp/` with the code. `runtime.cmd`, which every Sheila launcher runs, ends by running `sheila_mcp/register.py`. That writes `%LOCALAPPDATA%\RPE\sheila_start.py` and adds a `sheila` entry to `claude_desktop_config.json`: the installer's copy and the Microsoft Store one. It keeps every other entry, saves the old file as `.bak`, rewrites nothing that is already right, and leaves a PC without Claude Desktop alone. Each time Claude starts Sheila, she refreshes her code from the share as the page does, then serves from the local copy.
- **Who is asking** comes from the Windows sign-in (`james.gilmore` is "James Gilmore" in the Client CSM List), with `CSM Contacts.csv`'s email as the fallback. A CSM can still ask about anyone's book by name.

### 2026-10-29 — TI: change measures decline when the files hold no prior window

Summary: Gaining and losing, Depth against growth and the momentum column on Who competes are not drawn when no account was seen in the prior window; the slides say they are not compared.

Aaron, 2026-10-28, from the review of 1075's Transaction Intelligence deck (issue #86): When stopped is 0 for every institution (or every growth reads the same), `txn_compete` declines the two slides with "not compared: no prior window in the files" and leaves the momentum column blank. If the Mar-Jun files should exist, they need landing in `Inputs/Txn Files/1075/`; that and a missing-window message in `ti/txn_stage.py` are not done here.

### 2026-10-29 — TI: Who leads each product no longer prints a count per category

Summary: the Who leads each product slide names the leading institution in each category without an account count or dollar figure, because the data has only whole-book figures per institution.

Aaron, 2026-10-28, from the review of 1075's Transaction Intelligence deck (issue #87): `who_leads_each_product` used the institution's whole-book reach and dollars for every category it appears in, which put one figure beside three categories. It now draws the names only (`leader_names`) and the headline claims no count.

### 2026-10-29 — TI: card-use heat map names posting dates when the weekend is empty

Summary: the When the card gets used slide says the dates are posting dates, and no longer calls Monday the busiest day, when Saturday and Sunday are empty.

Aaron, 2026-10-28, from the review of 1075's Transaction Intelligence deck (issue #88): `when_the_card_is_used` detects empty weekend rows beside busy weekdays and words the headline and subtitle as posting dates ("weekend activity appears on Monday"). Whether the file carries a true transaction date is a question for the data team.

### 2026-10-29 — TI: Where PIN gets pressed declines when no merchant carries PIN

Summary: the Where PIN gets pressed slide no longer draws an all-signature chart when the file shows no PIN dollars at any merchant; it states that the file has no PIN/SIG mix.

Aaron, 2026-10-28, from the review of 1075's Transaction Intelligence deck (issue #89): `where_pin_gets_pressed` now declines with the existing "no PIN/SIG mix in the file" sentence when PIN (or signature) is $0 at every merchant, since that means the indicator is missing or unmapped, not that the market is signature-only. Whether 1075's file carries a usable indicator is still a data question.

### 2026-10-29 — Sheila: a client's list status is renewed, not left on "Checking…"

Summary: clients with no deck yet no longer sit on "Checking…" in the list; while the page is open, Sheila re-checks each client in the background before its status expires.

Aaron, 2026-10-29: "Max's accounts are getting stuck on Checking."

- **Cause.** A stored status lives `STATUS_TTL` (10 minutes), and the list reads an expired or missing one as "Checking…". The start-up warm-up checks every client once (about 90 seconds for 84 clients), and nothing checked again unless someone opened the client. Ten minutes after start, every client with no deck in Outputs read "Checking…" for good. A client with a deck shows its "In Outputs" chip instead, so it went unnoticed on those.
- **Fix.** Each list request now starts one background pass (`_renew_statuses`) that re-checks the clients whose status is missing, for another cycle, or past 70% of its life, four at a time, one pass at a time. The page asks for the list every minute, so statuses are renewed about three minutes before they would expire. Only `main()` turns it on (`_renew["on"]`), as with the share caches, so no test starts real checks.
- **Not changed.** A client page still reads "Check again" fresh, and the Build buttons are still held while an old status is being re-read.
- **Cost.** One pass over the roster about every seven minutes, only while a Sheila page is open. It is the same read as the start-up warm-up.

### 2026-10-29 — the command-line launcher is Build ARS Deck CLI.bat, and the user guide is rewritten

Summary: the window version of the ARS build is now called Build ARS Deck CLI.bat in the CSM_Reporting folder, and the ARS Deck User Guide now explains how a deck is built, the data it needs, where that data lives, and what each field and term means.

Aaron, 2026-10-29: "rename Build ARS Deck.bat to Build ARS Deck CLI.bat"; "re-write ARS Deck User Guide.html with information on the deck building process, required data feeds, data location, data dictionary, etc."

- **Rename.** `scripts/launchers/Build ARS Deck.bat` is `Build ARS Deck CLI.bat`; its window title, the launcher's messages ("run Build ARS Deck CLI again"), the GUI launcher's comment, `release_launcher.ps1`, `CLAUDE.md` and the pinning test follow. The release copies every launcher `.bat` to the share root and never removes one, so the old `Build ARS Deck.bat` stays on the root until someone deletes it by hand.
- **Guide.** `ARS Deck User Guide.html` keeps the how-to sections and adds: how a deck is built, what is in the ARS deck, the feeds an ARS deck needs and what happens when each is missing or old, the other programs' feeds, where things are on the share, a data dictionary (the ODD columns the build reads, the standard Reg E and account status categories, the workbook tabs, MM vs SM) and a glossary of the terms on the slides. It also describes Slide Review and the Transaction Intelligence and ARS Companion panels.
- **Left undefined on purpose.** The DCO is described by what it supplies, not by an expansion, and the ODD's `Prog`, `Mailable?` and `Acct Mask` columns are not listed: nothing in the repo says what they mean to the client, and a guessed definition in a reference page is worse than none.
- **Source for every statement** is the code and `CLAUDE.md`: `odd_rows`, `oddd_optimize`, `metrics_gen`, `before_after`, `extract_base_gen`, `extract_lift`, `lift_window`, `rpe_env.INPUT_KIND_DIRS`.

### 2026-10-29 — Transaction Intelligence: a failed analysis never reaches Outputs, a month is staged once, and the slides can be redrawn without recomputing

Summary: a profiled build of 1798 (23.6M transaction rows) took 16 minutes just to load its transaction files. The 1798 folder holds every month two or three times (a 12-month zip, the same 12 CSVs unzipped, and three older monthly zips), and each copy was staged over the last. So every build re-copied about 3 GB from the share and re-parsed every month. The twelve transaction sections took another 18.5 minutes between them. An earlier rebuild ran out of memory in `financial_services`, put out an 87-slide deck where the full one has 144, and that deck validated 0 FAIL and replaced the full one in Outputs.

James Gilmore, 2026-10-29: "we obviously need to find a better, more efficient way to review large txn files."

- **The launcher refuses a deck whose analyses failed** (`ars_launcher.ti_failures`). This covers a section or chapter that raised, and a workbook or tracker read that failed. The deck stays in the build folder to look at, and the deck already in Outputs is untouched.
- **One copy of each month is staged** (`txn_stage.one_per_name`). It uses the copy already staged when one matches, so neither the copy nor the parquet cache is redone. Otherwise it uses the newest copy. A duplicated month is a warning in the pack.
- **Merchant cleaning runs once per distinct description** (`merchant._by_unique`). On one real 1798 month (1.98M rows, 285,262 distinct) the output is identical and about 5 times faster.
- **Timings.** Every step and every transaction section writes its seconds and the memory in use to the build log, as `[time] …`, and into the pack's `timings`.
- **`build <id> --ti --deck-only`** redraws the decks from the last full build's `ti_pack.json` without computing (`ti_build --from-pack`). It is refused for a pack from another client or period, and for one whose ODD extract or transaction files changed. The client config, workbook and trackers are not compared, so a change to those still needs a full build.

### 2026-10-29 — Transaction Intelligence: a mailer chart never covers a two-line headline's subtitle

Summary: six campaign slides placed their chart at v5's fixed 1.55in from the top. They are the most recent mailer, its responder trajectory, the most recent offer, and Offer detail's summary, segment and responder slides. When a headline wrapped to two lines, the subtitle was pushed down behind the chart. On 1798's slide 127 ("Aug26 reached 22,914 accounts and 2,226 responded: 9.7%"), only the top half of the subtitle showed. Each chart now starts where the cut's `slide()` says the headline block ends, and is shortened by the same amount so it still ends above the footer.

James Gilmore, 2026-10-29: on slide 127, "Fix and rebuild". `tests/test_ti_campaign_chapter.py` pins it with a two-line headline. The test fails on the old placement.

### 2026-10-29 — the PGL deck ends on the project timeline

Summary: the pre-go-live deck has an "ILS Configuration & Project Timeline" slide in the Summary & Next Steps chapter, just before Questions & Discussion. It takes the place of the plain "Key Decisions and Dates" table that opened the Partnership chapter. It's laid out like the Velocity "ILS Configuration & Project Timeline/Next Steps" slide, drawn in our frame.

James Gilmore, 2026-10-29: "the PGL should have a timeline slide like this, in our format."

- **Rows** come from the card's key dates, entered one per line as `milestone | date | done or at risk`. The status part is optional. If the field is left empty, the slide lists the Velocity project plan's 14 standard milestones with every date TBD, plus a "to be completed" line.
- **Highlighting:** the ILS Pre Go-Live Analysis row is highlighted because it's this meeting. A milestone marked done carries a check and "Complete". One marked at risk is red.
- Dates are text as the CSM types them, such as "In Process" or "11/11/25 - onward". Nothing is computed from them.

### 2026-10-29 — Slide Review lists the build's slides, never a client's deck

Summary: The Slide Review tab's slide lists now come from the build itself: each program's template
shell with the slides its builder adds, the Transaction Intelligence register, and the titles of the
ARS Companion's views. Nothing is read from Outputs, so the tab opens at once, and the ICS list is
always the full workbook shape rather than whatever the newest decks happened to carry.

Aaron, 2026-10-29: "the decks all carry the same slides, because they're all built using the same
processes. We shouldn't need to scan the decks"; "the ICS section should review a full list of slides
where we have an ICS workbook, not the short list where we don't". `build/slide_inventory.py` is the
one source: `template_titles` reads the four shells, `ADDED` splices each builder's slides where the
builder anchors them (a lost anchor is stated, never silent), `ti_titles` reads `ti/slides.json`,
`companion_titles` the James view modules. `ars_launcher_web.votes_program_slides` reads it; the lists
cache, the Refresh link and the decks scan from 2026-10-28 are gone. `tests/test_slide_inventory.py`
pins the lists and `tests/test_golden_deck.py` checks every slide the ARS builder produces is on it.

### 2026-10-29 — Sheila: the ILS pre-go-live and kickoff cards fold under one line

Summary: On a client's page in Sheila the ILS Pre-go-live and ILS Kickoff cards now sit under a single
"ILS pre-go-live and kickoff" dropdown, closed unless the client has an extract landed, a run in
progress or a deck built. Those reports are made once per client, so the open cards only showed
"No extract yet" for almost everyone; the line now says what state each is in, and opening it shows
the cards as before.

Aaron, 2026-10-29: "put those behind a little dropdown on the build screen so we don't see errors 99% of
the time." `ils_ui.ilsDraw` wraps the three cards in `details.ilsfold`, `ilsActive` decides the default,
`ilsSummary` writes the line, and the open state a CSM chose survives the status redraw.
`tests/test_sheila_ils.py` pins it.

### 2026-10-29 — ILS decks are delivered to the CSM's Outputs folder

Summary: a finished ILS deck run from Sheila (pre-go-live or kickoff) is now copied to `Outputs/<CSM>/ILS/` as `<id>-<yyyy.mm>-ILS-PGL-<client> ILS Pre-Go-Live Review.pptx` or `...-ILS-KO-<client> ILS Kickoff.pptx`. The run's own folder under Build Artifacts keeps its copy, its metrics and its report.

James Gilmore, 2026-10-29: "the decks should be going in the respective output folders."

- **Why a subfolder** (`scripts/ils_job.deliver`): five readers take any `<id>-<period>-*.pptx` in `Outputs/<CSM>/` for the client's RPE deck. They are the ARS build's "already in Outputs, rebuild?" check, Sheila's In Outputs chip, deck readiness, the performance dashboard, and the step that archives a client's other decks for the month. A 1759 PGL deck there would have stopped the 1759 ARS build to ask, marked 1759 as built, and been archived by the next ARS build. None of those readers looks below a CSM's folder, so `ILS/` keeps the two apart.
- A re-run in the same month replaces the delivered deck, and the one it replaces moves to `Outputs/<CSM>/ILS/_Archive/` with "(superseded <date>)". Nothing is deleted.
- **The card**: "open the deck" opens the copy in Outputs, and "open the folder" opens the run's folder. Reveal now accepts a deck under Outputs as well as Build Artifacts/ils.
- A deck that cannot be copied (the Outputs copy open in PowerPoint, the share unreachable) is a warning, and the deck stays in the run's folder.

### 2026-10-29 — ILS pre-go-live: every OD code can be counted eligible, and the agenda no longer runs together

Summary: the PGL's ILS-eligible OD status takes `ALL`, meaning every OD status in the extract, and Sheila's PGL card fills it in by default. The PGL agenda's nine numbered badges are re-spaced so they no longer touch.

James Gilmore, 2026-10-29: "i think 1737 is wrong", "agenda numbers are squished and touching", and "i also want to set all codes to eligible for the PGL cuz they are going to mass maintenance codes the night before. so what their codes are wont be the same in the future".

- **Why 1737 was wrong**: the run took OD code `0` as the only eligible code, because the ILS matrix dump marks only `0` as able to overdraft (CAN_OVERDRAFT = 1). In the extract every code-0 account has a $0 core limit and a $0 ILS limit, while ILS sets limits on 001, 002 and 003. So the eligible base was 5,994 accounts that all get $0, and every limit slide read $0. With `ALL`, the base is all 16,799 open personal and 4,857 open business accounts.
- **`ALL`** (`pre_go_live/run.py`, `codes.all_values`): expands to every non-blank OD status the extract carries, most common first. The run warns which codes it took, and records `pgl_od_all`. The OD-codes slides then say every status is counted eligible because the client mass-maintains codes the night before go-live, in place of the "% eligible" and "sit on ineligible statuses" lines.
- **Sheila's PGL card** (`scripts/ils_job.py`): the OD-eligible suggestion is now `ALL`, with the matrix's own reading kept in the basis line. A suggestion fills only an empty field, so a code saved on an earlier run stays until the CSM changes it.
- **Agenda** (`sheila_deck._space_agenda`): `assemble_combined.set_agenda` fits nine rows at a 0.47in pitch, under the template's 0.62in badges, so the badges overlapped into one bar and the top-anchored headings sat above their centred numbers. The PGL deck now re-lays the rows itself: 0.44in badges spread between 1.45in and 6.45in (clear of the logo at 6.78in), with each heading centred on its badge. `set_agenda` is unchanged, so ARS, ICS and MRPC agendas are as before.

### 2026-10-28 — ILS pre-go-live: core limits against ILS limits, and the fee chapter names its notice window

Summary: the PGL deck now sets the core's overdraft limits against the limits ILS proposes, personal and business, two slides each, before the limit tiers. The fee chapter says it is built on N days of notice items, and every yearly fee figure is marked as an estimate.

James Gilmore, 2026-10-28: "also need to compare the ILS limit with the core limit / we are trying to show their current system is inefficient compared to ILS limits", and "i know i dont have a full year of notice data, is it annualized? or can we note its only X months?"

- **Core Limits vs ILS** (`insights.core_vs_ils`, on the open, eligible base): the average core limit and the average ILS limit by deposit quintile (each labelled with its median 33-day deposit), the share of accounts at the core's most common limit, and how closely each limit follows deposits (Pearson correlation, −1 to 1). 1759 personal: 91% at $500; the core moves $476 to $493 from the bottom fifth of depositors to the top, ILS $48 to $1,698; correlation 0.06 core, 0.44 ILS.
- **Where the Core Limit Misses**: core limit against ILS limit on accounts with no deposits in 33 days, depositors at or above the median held at the core's typical limit or less, total limit, the share of returned items (items less paid) and debit declines on accounts ILS would raise, and a core band × ILS band table. 1759 personal: $823,450 of core limit on 1,647 no-deposit accounts against $7,725 on 17; 4,954 depositors held at $500 or less whose ILS average is $1,633; 92% of returned items and 89% of declines on accounts ILS raises.
- A base of fewer than 5 accounts cannot be split into fifths: the quintile slide is left out and the second slide stands. A single account gives no correlation.
- **Notice window**: on the fee chapter the pill reads the notice items' own dates ("Notices 7/1–10/27/26"), not the extract's; the baseline slide says the items cover "Jul 1 – Oct 27, 2026: 119 days (3.9 months)", that yearly figures are those days × 365/119 (×3.07) and assume the rest of the year looks the same (seasonality can move it either way); every yearly column and chart title carries "(est.)". No figure moved: the annualizing was already 365/days.

### 2026-10-28 — ILS pre-go-live: an Opportunities & Risks chapter, and fees by transaction type

Summary: the PGL deck has a new Opportunities & Risks chapter of eight slides from the extract, and the fee chapter shows the notice items by transaction type. Each slide names its base, and the decline scenario is labelled as one.

James Gilmore, 2026-10-28: "i feel like the analysis is missing something ... if we have the PGL dataset, what else can we do?", then "All of them".

The slides (`pre_go_live/insights.py`, `notices.py`), with what 1759 shows:

| Slide | What it shows | 1759 |
| --- | --- | --- |
| Debit Decline Opportunity | declines by proposed limit and by Reg E; what paying 10%, 20% or 30% of eligible accounts' declines would earn at the OD fee, in the extract's decline window (July's First Central deck used 30%) | 143,807 declines ($8.66M); 2,396 eligible accounts with declines not opted in to Reg E; 30% paid = $485,619 |
| Heavy Users | the share of NSF/OD items and Rolling 12 fees the top 1, 5, 10 and 20% carry, and the YTD item buckets | top 5% carry 57% of items and 60% of fees |
| Overrides & Trending | each ILS override on eligible accounts, and the deposit and repayment trending cuts | 693 eligible accounts carry an override |
| New Accounts | accounts opened in the last 90 days, 91-365 days, and over a year ago: share at a $0 limit, average limit, Reg E | 73% of 446 new accounts at $0; 17% opted in |
| Second Chance Accounts | any account type other than personal and business, in the review shape, with its proposed limits | 155 open, 76 eligible |
| Days Overdrawn | open accounts by days overdrawn | 131 overdrawn 30+ days |
| Product Mix | open accounts by product code, in the review shape | |
| Fee Revenue Check | the extract's Rolling 12 fees against the notice items annualized | 9.6% apart |
| Fees by Transaction Type (fee chapter) | items, paid, returned and fees by ACH, card, check and other | card items carry 52% of fees and are never returned |

Both test decks pass `validate_deck` with 0 FAIL and 0 REVIEW (1759: 51 slides). `tests/test_ils_pgl_review.py` adds 1 test.

### 2026-10-28 — ILS pre-go-live: median deposits, charts, and the fee chapter as cap, de minimis and combined pricing

Summary: every review table now shows the median deposit beside the average. The deck draws native PowerPoint charts on its key slides, and the fee chapter is three slides: the daily fee cap, de minimis waivers, and "Finding the Right Structure", which combines them and shows the OD fee that would hold revenue.

James Gilmore, 2026-10-28: "we should also do median deposit, not just average"; "some better visualizations"; "the daily fee cap scenario to be its own slide"; "de minimis to be its own scenario slide"; "a combined (analysis to find optimal pricing) as a third slide that brings the previous two together".

**Median deposits.** Each review row ends with the median deposit $ over 33 days, so no earlier column moves and the 1616 workbook check still holds. The limit-tier slide's $250 bands are computed from the accounts in each band, because a median cannot be combined from the tiers inside it.

**Charts** are native PowerPoint, in navy with the focus bars in orange:

- change in score: share of accounts against share of NSF/OD items;
- proposed limits: accounts by band, $0 and the maximum highlighted;
- Reg E opt-in rate by year opened.

**The fee chapter**, from the raw notice items (`pre_go_live/notices.py`):

- **Daily fee cap:** account-days by the number of fees charged that day, and the fees returned a year at every cap from 1 to 10. The table covers caps 3 to 8, with Velocity's 4–6 highlighted.
- **De minimis waivers:** fee items by item amount and by how far overdrawn, with the transaction ($1–$10) and balance ($5–$50) curves.
- **Finding the Right Structure:** every combination of no cap or a cap of 4, 5 or 6, a $2 transaction de minimis and a $5 or $10 balance de minimis, applied together. A de minimis item is not charged, so it does not count toward the day's cap. The slide shows what each combination returns to members a year, its share of fees, and the OD fee that would hold today's revenue, with Velocity's guidance highlighted.

**On 1759's 119 days:** 82% of fee days carry one fee. A 4–6 cap returns $4,279–$17,244 a year. Velocity's full guidance returns $31,323–$50,591 a year (1.5%–2.4% of fees), and holding revenue would take an OD fee of $27.41–$27.67 instead of $27.00.

`tests/test_ils_pgl_review.py` and `tests/test_ils_pgl_sheila_deck.py` add 2 tests. Both test decks pass `validate_deck` with 0 FAIL and 0 REVIEW.

### 2026-10-28 — The ILS Pre-go-live card takes the deck's CSM inputs

Summary: the ILS Pre-go-live card in Sheila has a new "Deck inputs" section where the CSM enters what only they can tell the deck. It is saved per client, and every Build reads it.

The four inputs, and where they go:

| Input | Goes to |
| --- | --- |
| Key decisions and dates, one per line (`milestone \| date`) | the Key Decisions and Dates slide |
| The current program: OD fee, NSF fee, de minimis balance and transaction amounts, sustained OD fee, stop payment fee, daily cap | the Current Program Key Details slide |
| Notes on the data | the PGL Data Analysis slide |
| OD code descriptions, one per line (`code = description`) | every OD-code row, taking the place of the matrix's description |

James Gilmore, 2026-10-28: "Yes, add the inputs".

The inputs are saved as `Build Artifacts/ils/PGL/<id>/deck_inputs.json`, with the date and the CSM who saved them, beside the confirmed codes (`ils_runs.save_inputs`, `POST /api/ils/inputs`). An empty input still draws its "to be completed by the CSM" line. When the card's fee field is blank, the program's OD fee prices the fee sections. What a CSM types survives the redraw a status refresh makes until it is saved.

The run sends the client's name as Sheila's list shows it, so the deck's cover and closing name the client and not the bare number.

Tested in Sheila on 1759: inputs saved, field summary read, Build pressed, and the 39-slide deck carries them. `tests/test_sheila_ils.py` adds 2 tests. One of them parses the page's script with Node, because a line break written inside a JavaScript string once stopped the whole page loading.

### 2026-10-28 — The ILS pre-go-live deck: the Velocity PGL review, in Sheila's format

Summary: Build on Sheila's ILS Pre-go-live card now makes a new deck. It is the Velocity PGL review in seven chapters, drawn in Sheila's format, and replaces v5's 13-slide deck (1759: 39 slides). It also prices the fee baseline, the daily fee cap and de minimis from the raw overdraft notice items, when the delivery includes them.

James Gilmore, 2026-10-28: "i want the format, look and feel in Sheila template, but i want the analysis and insight from velocity", and "reuse his" (Tim Barrett's ILS Matrix Validation Deck Builder).

**The chapters** follow Tim's client 1647 template and James's decks for two other clients:

1. Partnership: key dates, current program.
2. PGL data review: the reconciliation to the ILS system, account status, open accounts by type.
3. Personal accounts: OD codes, change in score, proposed limit tiers, Reg E, Reg E opted in, Reg E by year opened.
4. Business accounts: OD codes, change in score, limit tiers.
5. ILS matrix: parameters, settings and OD code mapping, overrides, factor grids, trending triggers.
6. Program structure and fees: fee cap and de minimis, the fee baseline, what each waiver would cost.
7. Summary and recommendations.

**The look** is Sheila's: the ARS template shell (cover, Executive Summit, agenda, Questions & Discussion, Contact Us), `cover_divider`'s section dividers, the Transaction Intelligence frame on every content slide, and `shapes.add_table` for every table. Every slide's notes name their source.

The tables are the A-1 to A9 review tables (checked against the 1616 workbook). The cover reads "ILS Program Analysis"; the shared cover function is unchanged. An OD code carries its description, from the CSM first and otherwise the matrix (1759: "8 · ODP Charge Off").

**Missing CSM inputs** (key dates, the current program, data notes) are drawn as a "to be completed by the CSM" line, so the gap shows in review. A client not yet on the Client CSM List gets a "CSM to be confirmed" Contact Us card, never the shell's own CSM.

**The matrix chapter** reads the dump with Tim's builder, copied unchanged into `ils_pipeline/matrix_validation/`. One correction is made in RPE's adapter, never in his copy: the 2026-10 exports misspell the banner "ACCCOUNT TYPES AND MIN/MAX LIMITS", so without it his reader finds no account types.

**The fee chapter** (`pre_go_live/notices.py`) reads the raw notice items, every NSF/OD item with its account, date, amount, ending balance, fee and paid/returned status:

- the fee baseline by paid and returned;
- the daily fee cap at 4, 5 and 6 (the fees past the Nth on one account in one day);
- the transaction de minimis at $2;
- the balance de minimis at $5 and $10 (items leaving the account overdrawn by $X or less).

Each is shown over the file's window and annualized. On 1759's 119 days (7/1 to 10/27, 32,812 items):

- fees $685,179, about $2.10M a year;
- a cap of 4 waives $17,244 a year, a $2 de minimis $22,866, a $10 balance de minimis $11,106.

65 items with an ending balance beyond ±$9,999 are flagged before the balance de minimis is quoted. A notice file is never taken as the account extract.

**Checks:** both test decks (1759, and 1737's updated delivery) pass `validate_deck` with 0 FAIL and 0 REVIEW, checked on a PowerPoint render. `tests/test_ils_pgl_sheila_deck.py` adds 3 tests.

### 2026-10-28 — ILS pre-go-live computes the Velocity PGL review's tables (A-1 to A9)

Summary: a confirmed pre-go-live run now computes the twelve tables of the Velocity PGL review in the workbook's own layout, ready for a deck in Sheila's format. Each table is also written for a CSV backup.

James Gilmore, 2026-10-28: "your PGL analysis is woefully incomplete", and "i want the format, look and feel in Sheila template, but i want the analysis and insight from velocity". The tables are the pivots of the Velocity PGL workbook (`1616_PreGoLive_20251210-working.xlsx`), column for column, in `pre_go_live/review.py`:

| Table | Base | Grouped by |
| --- | --- | --- |
| A-1 account status | all accounts, deleted out | Account Status |
| A-2 account type | open | Personal_Business, so Second Chance and Fresh Start appear |
| A3 personal OD status | open personal | OD status, in Eligible / Ineligible blocks on the confirmed codes |
| A4 personal change in score | eligible personal | UpOrDown |
| Personal limit tiers | eligible personal | proposed ILS limit, in the matrix's rounding step, with average deposit $ |
| A5 Reg E opted in change in score | eligible personal, Reg E Y | UpOrDown |
| A6 Reg E | eligible personal | Reg E value |
| A7 Reg E by year opened | eligible personal | year opened (before 2010 together), then each month of the newest year |
| A8 business OD status, and business Reg E | open business | OD status / Reg E |
| A9 business change in score | eligible business | UpOrDown |
| Business limit tiers | eligible business | proposed ILS limit |

Every row has the workbook's columns: accounts, % of accounts, NSF/OD items since import, % of items, paid items, pay ratio, average core limit, average ILS limit, average deposit count and $ (33 days), decline count and $.

**Checked against the workbook:** on 1616's extract with the workbook's codes (open O; eligible ODP and CUST OPIN), 134 of 134 figures match its pivots across every table.

**Moves no figure:** the existing sections, report and deck are unchanged. The deck in Sheila's format follows. `tests/test_ils_pgl_review.py` adds 6 tests.

### 2026-10-28 — ILS pre-go-live offers the codes the ILS system holds, and builds when a status code is NULL

Summary: the pre-go-live field summary, and its card in Sheila, now offer the open, OD-eligible and Reg E codes read from the vendor's matrix validation and integrity check, each with its evidence. The card fills empty fields with them, and the CSM checks them and presses Build. A NULL OD status code in the dump no longer stops the deck.

James Gilmore, 2026-10-28: "you can get codes from the matrix validation and database integrity check in the zip". Tim Barrett's ILS Matrix Validation Deck Builder reads the same matrix tables. Where each code comes from (`pre_go_live/dump_codes.py`):

- **OD-eligible**: the status codes the matrix's OD STATUS CODE MAPPING gives `CAN_OVERDRAFT = 1`. A blank status is never offered.
- **Open**: the Account Status value whose live count (deleted rows out) equals the integrity check's open/active accounts, summed over account types.
- **Reg E opted in**: likewise against the opt-in count. **Opted out** is then the one other value, when there is exactly one.

A code is offered only on an exact match. Otherwise the run says why, for example when the extract cannot be read. The CSM confirms; the client confirms nothing.

**Checked on three deliveries:**

- 1737 August: the dumps give O / 001 / Y, the codes v5's August run used.
- 1759 October: O (16,338 = 16,338) / Y / Y (5,902 = 5,902) / N.
- 1737 October: OD-eligible 0. The matrix now lets only code 0 overdraft, not 001. Open and Reg E are not offered until the extract is re-exported with its header.

**The NULL status.** 1759's integrity dump lists 123 accounts on a NULL OD status the matrix does not map. It was carried as `None`: the report read "None (123)" and the deck stopped joining it (`TypeError: sequence item 0: expected str instance, NoneType found`). It is named "NULL" now.

**The waterfall.** "ILS calculates a limit" counts the blank statuses of the accounts it leaves out (1759: "their OD status: blank (105)"). Before, it printed an empty list.

**Moves no figure:** August's 1737 was re-run with the same codes and all 117 figures are unchanged. The only addition is `pgl_dump_codes`.

1759 now builds on the derived codes: 13 slides. `tests/test_ils_pgl_dump_codes.py` adds 4 tests.

### 2026-10-28 — ILS pre-go-live reads the 2026-10 deliveries: landed zips, .csv dumps, SQL messages, a missing header

Summary: the ILS pre-go-live engine, and its card in Sheila, now reads a delivery left as a zip in `Inputs/ILS PGL/`. It never takes the vendor's system dump as the extract, reads a dump saved as `.csv`, and no longer reads SQL Server's message lines as table rows. An extract with no header row stops with a message saying to ask for a re-export.

James Gilmore, 2026-10-28, testing the two deliveries in `M:\CSM_Reporting\Inputs\ILS PGL`: both failed in step 1. These are changes to v5's ported logic. Each file's first line now names its change.

- **Zips** (`pgl_input.py`). Both deliveries arrived as one zip each in the kind's folder, not unzipped into `<id>/`, so the card showed "No extract yet". A zip named `<id>_….zip` is now unpacked as a copy into `Build Artifacts/ils/PGL/<id>/_landed/<zip name>/`, and again only when the zip changes. Inputs is never changed, and the newest extract across the client's folder and its zips still wins.
- **A dump taken as the extract** (`loader.find_extract`). 1759's dumps are named `1759_MatrixValidation_PGL2.csv` and `1759_IntegrityCheck_PGL2.csv`. With no date in the name, the matrix dump was dated by file time, tied with the real extract's date and won, and the run failed reading a text report as a CSV. A file named MatrixValidation or IntegrityCheck is never an extract now.
- **`.csv` dumps** (`system_view.load`). Those two files are the same fixed-width text reports as 1737's `.txt` ones and parse completely. Both extensions are read now.
- **SQL Server messages** (`system_view._table`). 1737's October integrity dump prints `Warning: Null value is eliminated by an aggregate or other SET operation.` directly under six tables, deposit history among them. It was read as a row, so the newest deposit day was the message, its figure was blank, and the report failed. The deposit and overdraft histories had 61 days; they now have 60. The line now ends the table, as `(60 rows affected)` already did.
- **No header row** (`run.py`). 1737's October extract starts with an account record, so that record was read as the column names and the field summary came back empty without a word. The run now stops and says the file has no header row and must be exported again. It does not guess the column names: the same file also has `AcctNo` blank on all 32,795 records, which only a re-export can restore.

Sheila's ILS Pre-go-live card lists a client whose delivery is a zip, and a run that stops now shows why (`ils_job.py` prints the run's own error lines).

**Moves no figure:** August's 1737 extract was re-run with the same codes and all 117 figures are unchanged.

**Results on the October files:**
- 1759 now reads its real extract (22,567 accounts) and both dumps.
- 1737 stops, naming the missing header.

`tests/test_ils_pgl_intake.py` adds 8 tests.

### 2026-10-28 — ILS kickoff workbook and deck gain the Day 2 analyses

Summary: The ILS kickoff run (the CLI and Sheila's ILS Kickoff card) now writes six more workbook tabs, ported from the ILS Kickoff Day 2 app (`M:\JBerkowitz\ILS Kickoff Day 2 app`): Day 2 Highlights, OD Status for Reg E opt-ins (personal and business), Accounts by Year Opened (personal and business), and Reg E by Year Opened. Each is also a slide in the kickoff deck, under a new "Day 2 read-out" section after "How it is configured", with its table in the appendix. The nineteen existing tabs and slides are unchanged.

James Gilmore, 2026-10-28: "the deck should be the same output pipeline as sheila". The Day 2 slides are built by the same `deck/slides.py` and `deck/forms.py` as the other nineteen, one chart form, headline and caption each; there is no second deck.

James Gilmore, 2026-10-28: incorporate the Day 2 analysis "into our Sheila system", additive to the existing kickoff analysis. Only the analysis was taken; the Day 2 app's deck, consulting text and GUI were not.

Day 2 Highlights is one row per finding per segment: OD/NSF user share against the CFPB 2012 27% benchmark, how many accounts generate 75% of items, pay ratio against the 90% target and whether it rises across the NSF bands, whether deposits rise with usage, OD-eligible share against the 80% floor and 90% preferred, Reg E opt-in share against the user share, and the Reg E opt-ins that are not on an eligible Stat Code (opted in, receiving no limit).

One rule changed on the way in. The Day 2 app guessed codes: an OD status containing "activ" was eligible, a Reg E value of "Y" or "1" was an opt-in, and when nothing matched the largest status was assumed eligible. Here eligibility is the confirmed Stat Code(s) and opt-in is the confirmed Reg E value, as for every other kickoff tab. With opt-in unconfirmed the Reg E measures are left blank and say so, and the Reg E opt-in tabs are skipped with a warning. A rule matching every account or none is marked not meaningful. Without an Open Date column the year-opened tabs are skipped with a warning.

### 2026-10-28 — ILS pre-go-live and kickoff run from a client's page in Sheila

Summary: A client's page in Sheila now has three ILS cards below the ARS Companion: ILS Pre-go-live, ILS Kickoff, and ILS Review, marked Coming soon. A CSM can run either analysis from the page: read the field summary, confirm the codes from it, then Build. The deck and the workbook or report go to `Build Artifacts\ils`. VERSION is now 2.2.

James Gilmore, 2026-10-28: "a CSM can run either ILS analysis option from the Sheila webpage", "the option should be when i click a client", and "then add an ILS Review - Coming Soon". The engines are James's v5 ones, merged into `build/ils_pipeline/` today and unchanged.

Each card keeps the engine's two steps:
- **Read the field summary** lists every value in the extract's code fields, with counts, and computes nothing.
- **Build** runs on the codes typed in. It is refused until the required codes are filled in.

Which value means open, personal, OD-eligible or opted in is the CSM's call from the field summary (James Gilmore, 2026-10-28: "the user will confirm the limits. the client wont confirm anything"), so the tool never chooses. The codes a client's last run was confirmed with are saved (`Build Artifacts/ils/<PGL|kickoff>/<id>/confirmed_codes.json`) and offered back with that run's date, CSM and file. Nothing runs on them until Build is pressed.

Until an extract has landed, a card says where to put it (`Inputs/ILS PGL/<id>/` or `Inputs/ILS Kickoff/<id>/`). A client with an ILS folder is in Sheila's list even when they are on no other program. Each step runs in its own process (`scripts/ils_job.py`), as a deck build does. "Open the deck" opens only a file under `Build Artifacts\ils`, so the Outputs-only rule for the other decks is unchanged.

The cards are in `scripts/ils_ui.py` and `scripts/ils_runs.py`, spliced in as the Slide Review tab is. The Executive Review, Transaction Intelligence and Companion cards, and their builds, are untouched.

Tested end to end in Sheila on real extracts:
- 1737 pre-go-live: a 13-slide deck.
- 1842 kickoff: workbook and deck, with the estimated-items option.

### 2026-10-28 — Transaction Intelligence: a workbook with no life-to-date figures is stated, not printed as $0

Summary: The Transaction Intelligence economics headline no longer prints "$0 of program profit in 1
months" when the ARS workbook's Executive Financials tab is a shell, as an SM client's is; the deck
states that the figures are not in the workbook. A count of one now takes the singular for months,
mailings and the other count words, not only accounts.

1075's rebuild on 2026-10-28 failed validation on that headline. `ti/workbook.read` drops the
wb_ economics when revenue, costs and profit to date are all empty and warns; `Deck._singulars` knows
month, year, day, week, mailing, offer, wave, branch, slide, transaction, category and deposit.

### 2026-10-28 — Slide Review opens at once: the slide lists are kept on disk

Summary: The Slide Review tab no longer reads every deck in Outputs each time it opens. Each
program's slide list is built once from the decks in Outputs and kept under Build Artifacts, with
the time it was built shown on the page; a list older than ten minutes is rebuilt behind the page,
and Refresh reads the decks again now. Each deck's slides are read once per landing, by any copy of
Sheila.

Aaron, 2026-10-28: "this is really slow. Just build the slide list from the builder script and cache
it." `slide_votes.deck_slides` keeps its results in `slides_cache.json` (keyed by the deck's name, size
and time), and `ars_launcher_web.votes_build_lists` writes every program's list to `program_lists.json`;
`votes_lists` serves memory, then disk, builds only when there is nothing for the cycle, and past
`VOTES_TTL` rebuilds in a background thread; `/api/votes/programs?refresh=1` rebuilds now and the page's
Refresh link calls it. `python scripts/slide_votes.py lists [period]` builds the lists from the command
line. `tests/test_slide_votes.py` pins the disk cache, the no-reread rule and the background rebuild.

### 2026-10-28 — Slide Review is by program, not client, and slides can be starred; Summit one-pager skill

Summary: Slide Review no longer asks for a client. A CSM opens Sheila beside any deck, picks ARS, ICS, MRPC, CashPlease, Transaction Intelligence or ARS Companion, and votes Keep, Delete or Appendix on that program's slides; a star marks a favorite. The Summary counts each program's slides in whole.

Request (Aaron): "update the Slide Review page so it's not tied to a client ... a CSM can open Sheila and a deck side by side and make their election. The Summary should be for ARS, ICS, MRPC slides, etc. in whole, not per client." And: "add a little clickable Star icon where we can select favorite slides."

- The list for a program is the union of its newest three decks in Outputs; a combined deck is split into programs at each divider (the ARS Appendix, after Contact, is ARS's). Cover, agenda, dividers, Questions and Contact are not voted on.
- A vote file now carries the whole state for the slide (vote, star, comment) and no client; the newest per voter and slide wins. A star can stand alone or sit beside a vote. First-round votes are read as before where the deck was single-program, and left out of the Summary where it was combined (the slide could not be placed in a program).
- API: `/api/votes/programs`, `/api/votes/program?program=`, `/api/votes/summary?program=`, `/api/votes/export`; `/api/votes/clients`, `/decks` and `/deck` are gone. The CSV has Program and Stars columns and no client count.
- New project skill `summit-one-pager`: ask which attendees, show the figures unranked, wait for Aaron's call on the story, then build. It does not choose metrics and is not scheduled (CLAUDE.md, Executive Summit one-pagers).
- Tests: `tests/test_slide_votes.py` rewritten for program-level votes, stars, combined-deck splitting and the legacy read; `tests/test_summit_skill.py` pins the skill's guards.

### 2026-10-28 — Transaction Intelligence charts: one money grammar, labels that clear each other, and a check that sees inside the chart

Summary: Every figure on a Transaction Intelligence chart now uses the deck's one money grammar
($1.2M / $482K / $73), on bars, rails and axis ticks alike, so the waterfall no longer prints
"$79,340,378.0K" and a bubble chart no longer shows a "1e7" axis. A zero series gets no label, a
net count of accounts prints as a count rather than a percentage, bubble names move clear of
crowded neighbours with a leader line, the provider ledger names every row, and long Pareto names
wrap instead of being cut. Each chart is checked for labels on bubbles or off the canvas when it is
rendered; a few are reported in the build log and a chart past the threshold is withheld with its
reason stated on the slide.

Aaron, 2026-10-28, from 1075's October deck: "a lot of long overlapping numbers in charts
and labels". `labels.money` gains a billion tier and `count` / `signed_count`; `_money_tick`,
`charts_txn._fmt_money`, `attrition_slides._money` and `deposit_slides._money` all delegate to it.
`waterfall_bridge` prints dollars; `_grouped_on_ax` takes a callable format and skips a zero bar;
`_momentum_fig` takes `momentum_unit` and the competitor momentum column passes "" for its net new
accounts; `_quadrant_fig` / `branch_quadrant` take `xfmt` / `yfmt` and switch the scientific offset
off, with money on the spend, dollars-per-account and balance axes; `place_point_labels` tries a third
ring and draws a leader line for a name that moved; the branch chart's portfolio caption sits at the
left end of the band; `charts_story._ledger_fig` is one named row per counterparty; the Pareto's names
are clipped at 28 and wrapped at 14. `charts._report_overlaps` runs in `_save` and feeds
`RENDER_WARNINGS`, drained by `Deck.chart` and printed as `[!!]` lines by `Deck.run`; past
`UNREADABLE_LABELS` (6) it raises `ChartUnreadable`, which the helper turns into a stated decline.
`tests/test_ti_chart_labels.py` pins all of it. The method questions the review raised (change
measures with no prior window, per-category leaders, zero weekends, PIN at $0) are issues #86 to #89
for James, not formatting.

### 2026-10-28 — CashPlease Peer Comparison: the label breaks before its window, and the cohort footnote moves to the notes

Summary: On the CashPlease Peer Comparison slide, the "Loans per 1,000 DDAs (12 mo)" label now puts
"(12 mo)" on its own line instead of wrapping in the middle of the parenthesis, and the footnote
describing the cohort (the rollup's loan count and tab count, the narrower DDA cohort) is off the slide
face and in the speaker notes. A row that is absent is still stated on the face. No figure changed.

Aaron, 2026-10-28, from client 1771's slide: the 13 pt label in its 2.34" box wrapped as "(12" / "mo)".
`build_cp_gen` writes the label as two paragraphs; the index chart still wraps the label its own way.

### 2026-10-28 — ICS referral export landed by hand in a client folder is found (#73)

Summary: Sheila and the builders now find an ICS referral export that was dropped in a folder named for the client, or named with the client number at the end, instead of reporting the referral list as missing.

James reported 1766 showing the direct-mail list, referral list and transaction files as missing. The direct-mail list and transaction files were already on hand under the expected names; the referral export had been landed as `Inputs/ICS Referrals/1766/ics_detailed referral_1766.xls`, and both readers (`ti/lens.ics_list_files` and `ics_local_sheet.find_referrals`) only looked for a file in the folder itself with the id at the start of its name. They now also read `<folder>/<id>/` and a name ending in the id, matched as a whole number (1766 never matches 17660).

### 2026-10-28 — Sheila's client page is three cards, not three walls of text

Summary: A client's page in Sheila now shows one card per presentation (Executive Review, Transaction
Intelligence, ARS Companion) with a state chip, one line on the last build with a link to open the deck,
the checks that need attention, and a short Build or Rebuild button. Checks that passed are folded under
"N checks passed". A Lift Matrix whose window ends this month or next now shows a warning that the next
workbook is due. Nothing about what the buttons do changed.

Aaron, 2026-10-28: "this page is hard to follow because there's so much text". Each panel said "in Outputs"
three times (a BUILT row, a verdict box and a last-build line), carried instruction text on every visit and
a button label with the product list inside it. `deckCard` in `ars_launcher_web.py` draws every card;
STOP and WARN rows stay visible, OK and BUILT rows fold into a `<details>`; the button reads Build, Rebuild
or Retry with the consequence under it, and names its build only when two are on offer (ARS only /
combined); the product mix is the card's subtitle. "Open the deck" reveals the file by name through
`reveal_deck` (one link per Transaction Intelligence lens). `lift_checks` adds the WARN when the data month
is the window's last month or the one before (`_months_between`). `tests/test_sheila_build_panel.py` and
`tests/test_ars_launcher.py` pin it.

### 2026-10-28 — Sheila's tabs and chips carry the same light as the buttons

Summary: The header tabs, the reporting-month pill, the status chips (Ready, In Outputs, Sent,
Queued, Building, Blocked, Error) and the filter chips on Data Issues now carry the same light
along the top edge, shade along the bottom and line where they meet the page as the Build buttons.
Building and Error are tints like the other status chips instead of solid orange and red fills.
Nothing about what any of them does changed.

The tab rail is recessed into the header and the selected tab is raised out of it; the filter
chips press in like the buttons and a pressed one carries the navy glow. The highlight, shade and
touch line are the `--hi` / `--lo` / `--touch` tokens in `ars_launcher_web.py`, softer in dark mode;
Building reads from the new `--build` / `--build-bg` pair and Error from the stop pair
(Aaron, 2026-10-28: "some dark, some light. Let's go lighter on the building and error chips").

### 2026-10-28 — 1828 added to the roster

Summary: 1828, a new ARS and CashPlease client, now appears in CSM Sheila as blocked until its data lands.

Aaron, 2026-10-28: "Yes, add client 1828"; "Correct, no kickoffs yet for 1828. This is a new client." Found by `scripts/roster_candidate.py`: the Velocity export lists ARS, CashPlease and ILS, but the client is "In Process of Converting", with no ODD extract, ARS workbook, DCO or CashPlease tab yet. Added to the main table (ARS) and the CashPlease roster with Build `no`, which keeps the CashPlease build from failing every run for want of a tab. Sheila shows it Blocked, with the missing inputs named. Path is MM, the model every new ARS client is on, until a workbook says otherwise. Needs a release to reach the CSMs' PCs.

### 2026-10-28 — Skills for merging and releasing Sheila and for adding a client to the roster

Summary: There are now two project skills, one for merging pull requests and releasing Sheila and one for adding a client to clients.md, with two small tools behind them: a CHANGELOG conflict resolver and a read-only roster row finder.

Aaron, 2026-10-28: "yes, build skills 1 and 2". `scripts/changelog_merge.py` keeps both sides of a CHANGELOG conflict and fixes the blank line between entries. `scripts/roster_candidate.py` prints the main-table and CashPlease rows a client is missing from the CSM list, the workbook and the CashPlease pack; it writes nothing. `.claude/skills/merge-and-release/` and `.claude/skills/add-client-to-roster/` hold the procedures, including that nothing merges or releases without Aaron's word and that a roster change reaches the CSMs only through a release.

### 2026-10-28 — A skill and a figures tool for the Delivery Call Notes

Summary: There is now a project skill for updating the Mail Strategy Delivery Call Notes, with a read-only tool that works out each client's review date and ICS, MRPC and CashPlease comparisons from the same data the decks use.

Aaron, 2026-10-28: "Should we create a skill for updating Mail Strategies?" ... "yes, build the mail strategy skill". `scripts/mail_strategy_facts.py` gives the last send, profitability below 3:1 and the last-complete-month comparisons in one wording; `.claude/skills/mail-strategy-notes/SKILL.md` records the whole procedure: where each fact comes from (proofs from the mailbox, the on-site date from the calendar), the note format, the safe way to fill the live form (month-grid snapshot, a table and a yes before filling, a yes before Submit, reload and compare) and that ILS items are not part of these notes. It writes nothing itself.

### 2026-10-28 — Sheila shows one Build button when the two builds would make the same deck

Summary: A client like 1585 (ARS plus CashPlease, nothing else) now has one button, "Build ARS + CP (one deck)", instead of two buttons that built the same deck under different names.

Aaron, 2026-10-28, from a screenshot of 1585: "These buttons should be Build Separate ARS and CP, or Build Combined ARS and CP. The current labels are unclear." Both buttons built one ARS deck with its CashPlease section, so there was no real choice to label; CashPlease slides ride inside the client's own deck, never as a separate one. A client whose combined build adds ICS or MRPC keeps both buttons.

### 2026-10-28 — The ARS Companion build now adds James's slides (it stopped with a missing-file error)

Summary: Building the ARS Companion deck stopped at the end with a missing companion_slides.json; the build now carries the settings that add James's views, so the deck is cut and put in Outputs.

Aaron, 2026-10-28, from Sheila on 1075: the Companion build ran every step, then FileNotFoundError ... companion\1075\companion_slides.json. `build_month` copies the environment once, when it is imported, so the Companion switches were set too late and the ARS build ran without James's views, never recording their slides. They are now handed to the build process directly, and a test pins it.

### 2026-10-27 — ILS pre-go-live: proposed home and input folder for James's v5 PGL engine (draft, computes nothing)

Summary: a proposed `build/ils_pipeline/` with v5's PGL extract loader and an `Inputs/ILS PGL/<id>/` input kind; no deck, build, launcher or Sheila change, and nothing reads it yet.

James Gilmore, 2026-10-27: port the ILS pre-go-live and kickoff engines from v5, each on its own branches. This first PGL stage is a PROPOSAL: `CLAUDE.md` routes ILS to the hand-run `ils-prep-deck` skill and `docs/COLLABORATORS.md` limits v5 ports to `ti/`, so it stands only if Aaron agrees. It adds v5's loader (`pre_go_live/loader.py`, logic unchanged; one import now reads the folder through `ils_pipeline/pgl_input.py`) and one input kind, `ILS PGL`, in `NOT_SCANNED_KINDS` because the extract is member-level and hand-landed. A client reads only its own folder. No figure on any deck moves.

Stage g11-02: v5's `codes.py`, `field_summary.py` and `system_view.py`, `AnalysisResult` / `Timer` and the atomic writer (`ils_pipeline/core/`), and the needs_codes half of `run.py`: a run without confirmed codes returns the field summary and the vendor dumps' view, computes nothing and writes nothing; a run with codes checks them against the file and stops there until the analysis stages land. Logic unchanged; the default folders come from `pgl_input.py`. `tests/test_ils_pgl_{codes,field_summary,run,system_view}.py`.

Stage g11-03: v5's `bases.py`, the populations every section reads (all, personal, business, open, eligible, opted in), deletion-stamped rows dropped and reported, and the open-status sanity guard. Logic unchanged. The system view landed a stage early, with the needs_codes run. `tests/test_ils_pgl_bases.py`.

Stage g11-04: v5's eleven sections (`pre_go_live/sections/`: summary, readiness, reconcile, waterfall, status, OD status, core state, score, Reg E, limits, fees) and their shared cut, logic unchanged, and v5's universal fee-tier scenarios as `ils_pipeline/config/ils_fee_tiers.json` (a byte copy of v5's `0_Config` file; read only when a run is given the client's fee). `tests/test_ils_pgl_sections.py` and the section half of `tests/test_ils_pgl_system_view.py`.

Stage g11-05: v5's whole `run.py`, `report.py` and `__main__.py` (`python -m ils_pipeline.pre_go_live <id> --open-status ... --od-eligible ... --rege-opt-in ...` from `build/`), and `core/layout.py` reading RPE's `templates/` and `build/assets/`. A coded run writes `pgl_metrics.json` and its manifest to `Build Artifacts/ils/PGL/<id>/<yyyymmdd>/`, never to `Outputs/`. On 1737's 2026-08-07 extract, with v5's codes, the port's metrics equal v5's key for key (117 of 117) and the report text is identical. `tests/test_ils_pgl_run.py`.

Stage g11-06: v5's board deck (`deck.py`, `deck_charts.py`; `--deck`, `--current-only`) on `ils_pipeline/deckkit/`, v5's deckkit facade with only the parts PGL draws: the slide helpers, grid, colours and `DeckResult` from v5's `ars/deck/build.py`, `_clean` / `_save` and the font setup from `ars/deck/charts.py`, `money` from `labels.py`, and `polish.py` whole, each kept line for line. The deck opens RPE's `templates/ars_template.pptx` read only (it asks for one layout, index 0 `BLANK`, which RPE's template carries as v5's does) and lands beside the metrics in `Build Artifacts/ils/PGL/<id>/<yyyymmdd>/`. On 1737 the deck has v5's 13 slides with the same titles, text, tables and shape geometry; the five chart images differ only as matplotlib 3.11 renders them against v5's 3.10. `tests/test_ils_pgl_{deck,deck_charts}.py`.

### 2026-10-27 — ILS kickoff: the extract loader from James's v5, proposed (computes nothing yet)

Summary: A proposal, not agreed: James's v5 ILS kickoff loader is ported to `build/ils_pipeline/kickoff/`, reading a client's one-time data extract from a new input folder, `Inputs/ILS Kickoff/<id>/`. Nothing computes from it yet and no deck, slide or figure changes.

James Gilmore, 2026-10-27, pending Aaron. The first stage of the ILS kickoff engine (v5 `02-Scripts/ils/kickoff_analysis/`, at `7ba1e63`): `kickoff/core/io.py` finds the newest `<id>_OneTimeData_<yyyymmdd>.csv|.xlsx` by the date in its name, maps the export's column spellings to one set of names, refuses two spellings of one column, and reports the open accounts in neither segment, the unconfirmed Reg E mapping and a 100% pay rate rather than guessing them. The logic is v5's unchanged; the only edit is the folder lookup, which v5 took from `01-Data/ILS/{YYYY-MM}/{client}/` and which here is `ils_pipeline/kickoff_input.py`, one folder per client with no month. The new input kind `ILS Kickoff` is in `NOT_SCANNED_KINDS`, so the watcher and `report_dirs()` never look in it. The metrics, workbook and deck are later stages on their own branches; nothing here is wired into a build, the launcher or Sheila. `tests/test_ils_kickoff_loader.py` (v5's loader tests plus the RPE lookup).

Second stage, `feat/ils/g12-02-metrics`: v5's eight analyses and their shared helpers (`kickoff/metrics/`: account status, product code, business vs personal, deposits, NSF stratification at three levels, OD status, OD limit, Reg E), logic unchanged and with no edits but a first line naming the v5 file. They compute tables and write nothing. Pandas 3 changes what v5's loader reports on a blank code (the field summary stops counting it and the Reg E check raises on it), so `build/ars_pipeline/ti/compat.py` is copied byte for byte to `kickoff/_v5/compat.py` and `kickoff_input.load` and the kickoff tests run inside its `legacy_strings()`; nothing sets it process-wide and `ti` is not imported. On 1842's extract the 19 tables are cell-for-cell v5's. `tests/test_ils_kickoff_metrics.py`.

Third stage, `feat/ils/g12-03-run-workbook`: v5's run and its 19-tab workbook (`kickoff/run.py`, `kickoff/deck/report.py`, `kickoff/deck/charts.py`; `kickoff/_v5/core/layout.py` names the template, read only). Run it two ways, both v5's: `ils_pipeline/kickoff_input.run_kickoff` returns the field summary and computes nothing until it is given the client's codes (v5's `ils_run_kickoff` tool), and `cd build; python -m ils_pipeline.kickoff.run <id> <yyyy-mm>` asks for the codes at a terminal (v5's CLI). The edits to v5's files are imports and folder lookups only: the input folder and the default output folder come from `kickoff_input`, and the output is `Build Artifacts/ils/kickoff/<id>/<period>/`, never Outputs. Both run inside `legacy_strings()`. `tests/test_ils_kickoff_run.py`, `tests/test_ils_kickoff_report.py`.

Fourth stage, `feat/ils/g12-04-deck`: v5's kickoff deck (`kickoff/deck/slides.py`, `kickoff/deck/forms.py`: cover, provenance, three section dividers, a slide per analysis, an appendix table per analysis, and a warnings slide when the run has warnings; 45 when all 19 analyses reach it), with `--deck` / `deck=True`, written beside the workbook in Build Artifacts. It draws through v5's own `deckkit` facade and the ARS deck modules it re-exports, copied unchanged to `kickoff/_v5/` with their imports rewritten; it never imports `ti` or any of Aaron's deck code. The one other edit: v5's two orange literals in those copies read `brand.ORANGE` / `brand.ORANGE_RGB` instead (the same value), so the brand single-source test holds. The template is RPE's `templates/ars_template.pptx`, read only: it has every layout v5's has, by the same names in the same order, and the kickoff uses one, BLANK. `tests/test_ils_kickoff_deck.py` (v5's, all of it), `tests/test_ils_kickoff_manual.py` (v5's; skips, as v5's manual page is not ported).

Stage g12-05 (James Gilmore, 2026-10-27: "fix in CSM Reporting"), the first change to what the ported kickoff computes, so its own stage: two real extracts v5 could not run. 1840 names its item counts `Paid Annualized` / `Returned Annualized` (Items = paid + returned on every account, 12,919 = 10,379 + 2,540); they are now read as Paid / Returned Items, where v5 refused the file. 1842 carries Items / Paid / Returned blank on all 5,554 rows: v5 read zero items everywhere and failed in the deck on a 0/0 share; the load now says so (the field summary still works) and the run refuses, naming the file's `Paid Items # Calc` / `Returned Items # Calc` columns, unless it is run with `--items-from-calc`, which reads those fee-derived estimates and puts an ESTIMATED ITEM COUNTS warning on the warnings slide. The stacked paid/returned bar labels are cased (navy, white stroke) instead of white, per `tests/test_chart_colors.py`. `tests/test_ils_kickoff_extract_spellings.py`.

### 2026-10-28 — Transaction Intelligence cut: column names for the tables v5 never named (stage g14-04)

Summary: the TI cut now writes a CSV for 67 more tables. Their column names are in the new `ti/table_columns.py`, each read from the line of code that builds the row. The real 1761 pack goes from 42 CSVs to 72, and 1776 from 101 to 167.

v5's tables layer writes only tables that declare their columns, so 30 of 1761's and 68 of 1776's Sep26 tables had no CSV and could not be backed up row by row. The names sit in an RPE-side file, not in the ported modules, and are applied only on the way into `tables.write`. No ported file changes and no figure in `ti_pack.json` moves.

The business-side tables (`finb_`, `compb_`, `mchb_`) take the names their personal-side siblings already declare. Those declarations were dropped by `txn_sections.py`'s business allow-lists. `beh_routing_by_merchant` takes the names declared as `beh_routing_columns`. In every one of these cases, if the declared names are absent the table stays unwritten and is named in the warnings, so no header is ever invented.

Two keys stay out on purpose:
- `tier_migration_matrix`: its rows carry no tier label, so a CSV could not be read on its own.
- `tier_migration_windows`: month tags, not a table.

On all three real packs every header is exactly as wide as its rows.

Where a name would be easy to misread, it says what is counted:
- `age` and `balance_profile` rates are responders over mailed accounts, a count the row does not carry, hence `response_rate_of_mailed_pct`.
- `comp_recency_bands` counts account × competitor pairs.
- `swipe_tier`'s last column is the monthly NSF/OD item count.

### 2026-10-28 — Transaction Intelligence cut: the ODD's shape is checked before any figure (stage g14-03)

Summary: before any chapter computes, the TI cut's build now runs v5's extract check on the client's ODD. It records the file's shape in `ti_pack.json` as `extract_*` figures and warns when that shape would quietly distort a figure elsewhere.

Before v5 added this check, any of these produced numbers that were wrong in ways no section could detect, because every figure computed over whatever arrived:
- a month missing inside the covered range, which reads as a month of zero activity;
- Swipes and Spend covering different months, so a per-swipe ratio divides one window by another;
- an account appearing twice, so every headcount counts it more than once;
- an anchor month absent from the series.

`ti/monthly_analysis/extract_check.py` is v5's at `a491b5c`, logic unchanged, and it runs first, as in v5's `metrics.py`. It never suppresses a section, it only reports. Its warnings sit in the build log beside the others, and no figure, slide or deck changes. The ARS deck is untouched.

### 2026-10-28 — Transaction Intelligence cut: one concept, one number, or no deck (stage g14-02)

Summary: the TI cut's build now runs v5's consistency audit. Wherever two slides quote the same figure differently, it records each disagreement in `ti_pack.json` and in the build log, and builds no deck until they agree.

v5 added this audit after the real 1585 deck disagreed with itself: the hero quoted 12.4% where the per-mailer table said 11.4% for the same wave, three slides gave three responder counts, and the P&L slide relabelled window revenue as cumulative. James's rule then: "fail safe if the numbers dont align". `ti/monthly_analysis/consistency.py` is v5's at `a491b5c`, logic unchanged. A rule fires only when both of the figures it compares are present, so a section that declined is never a violation. v5 passes its ODD and transaction figures as two dicts. The cut holds them in one, so `ti_build.main` passes that dict as both. Checked against the cut's real Sep26 packs for 1761 and 1776: no violations, so no deck that builds today is refused. One v5 test is not ported because it checks `run.py`'s card-spend reconciliation through v5's whole metrics harness, not this module. The ARS deck is untouched.

### 2026-10-28 — Transaction Intelligence cut: every table behind its slides as a CSV (stage g14-01)

Summary: the TI cut's build now writes v5's analyst tables: each tabular figure that names its columns becomes a CSV in `ti/tables/`, listed in `ti_pack.json`. A tabular figure that names no columns is listed in the build's warnings by name, never dropped silently.

James, 2026-10-27: "i just need to be able to back up the data." A figure on a slide has to be checkable against the rows behind it. v5 wrote these tables in `run.py` beside `metrics.json`. The cut had no equivalent, so its figures lived only inside `ti_pack.json`. `ti/monthly_analysis/tables.py` is v5's `tables.py` at `a491b5c`, logic unchanged: rows are written exactly as the figure holds them, nothing rounded or re-ordered, so a CSV cannot disagree with its slide. The files are UTF-8 with a BOM so Excel on Windows opens accented names cleanly. `ti_build.main` calls it after the figures and before the decks, as v5 does. A failure here is a warning and the build goes on. No figure, slide or deck changes. The ARS deck is untouched. The figures that are tables but declare no columns are named in the warning; declaring them is a follow-up.

### 2026-10-27 — ARS Companion deck: James's analysis slides get their own button in Sheila

Summary: Sheila has a new ARS Companion panel and button that builds a separate deck of James's analysis slides for an ARS client, filed in Outputs beside the Executive Review without changing it.

Aaron, 2026-10-27: "Build functionality in Sheila (a new button) to build a ARS Companion Deck with James's slides." The companion is built the way the Transaction Intelligence deck is: its own checks, its own button on the client page, the same build queue, and its own file name (`<id>-<yyyy.mm>-COMP-<Client> ARS Companion.pptx`) so it is never taken for the period's Executive Review and is never archived by an Executive Review build. It is the ARS deck built with every opt-in view switched on (James's views, the sustained-activity split, the debit spend slides), cut down to the slides those views added plus the cover, Questions & Discussion and Contact. The Executive Review, its template and its slide count are unchanged. VERSION is now 2.1.

### 2026-10-27 — Slide Review: CSMs vote keep, delete or appendix on any deck's slides

Summary: Sheila has a new Slide Review tab where a CSM votes Keep, Delete or Appendix on each slide of any deck in Outputs, and a Summary that counts the votes across clients.

Aaron, 2026-10-27: "an evaluation process for all of the decks so the CSM can vote whether to keep or delete a slide, or to add it to an appendix." **Review**: pick a client and one of their decks in Outputs for the cycle (Executive Review, Transaction Intelligence, ARS Companion), vote on each slide, add a comment; votes are saved as you click and can be changed. **Summary**: one row per slide across clients, most Delete votes first, with clients, voters and comments, filterable by deck family, with an Export CSV. A vote is its own small file under `Build Artifacts/slide_votes/` (so several CSMs voting at once never overwrite each other); the newest vote per voter and slide wins. A slide is matched by its title with the client's name and figures taken out, never by its number. A vote is checked against the deck as it is in Outputs now, so a rebuilt deck refuses a stale page's vote. `scripts/slide_votes.py`, `scripts/slide_review_ui.py`, `tests/test_slide_votes.py`.

### 2026-10-26 — Transaction Intelligence: three headlines that misstated their figures

Summary: Three Transaction Intelligence headlines were wrong, all found reviewing 1776's
deck. "How the leakage builds" said six categories carry $45.1M of the $22.9M that leaves: it summed in
payment apps, which the $22.9M does not count. It now sums leakage categories only: $21.6M of $22.9M. The
ICS summary said ICS "activates them -2 points faster": it now says "2 points fewer of them in month one".
And a store whose card descriptions start "WAL Wal-Mart" was grouped apart from Walmart as "WAL WAL" and
headlined as a faded merchant: it now groups with Walmart, so Flex Finance is the faded merchant and
Walmart's PIN dollars on "Where PIN gets pressed" rise from $14.5M to $17.2M. v5 has all three faults.
Rebuilt 1776's eight-chapter decks, both lenses: 156 slides, 0 FAIL.

`ti/deck/txn_leakage.py`: `how_the_leakage_builds` and `where_the_leakage_goes` keep only rows of kind
"leakage" (`fin_by_category` also carries the adjacency rows), and the count word follows the categories
drawn instead of a fixed "Six". `ti/deck/ics_slides.py`: the month-one gap is worded by its sign.
`ti/transaction_intelligence/merchant.py`: `_two_tokens` skips a word repeated straight after itself;
`loader.CACHE_VERSION` 6 -> 7, because the parquet cache stores `merchant_key` and an old cache would keep
the old key. The merchant tables now differ from v5's wherever a doubled prefix occurs. Tests:
`tests/test_ti_headline_fixes.py` (all four fail without the fixes).

### 2026-10-26 — Transaction Intelligence: the survival-by-tenure overlap is on the register

Summary: docs/migration/DUPLICATES.md gains row 28. The Transaction Intelligence deck's "Account retention
— survival by tenure" repeats the ARS deck's default "Account Retention — Survival by Tenure", and the two
disagree. For 1776 the ARS deck says 94% of accounts are still open at 1 year and 81% at 3
years; the TI slide says 97.3% and 93.8%. The ARS deck's Kaplan-Meier leaves out accounts too young to
reach each mark; v5's method counts them as retained, which raises the 3-year figure. No slide or number
changes. The row's decision is pending, and the review page for keep/toss decisions pairs the two slides.

### 2026-10-26 — Transaction Intelligence: keep or toss any chapter or slide in one file

Summary: Which chapters and slides go in the Transaction Intelligence decks is now set in one file,
`build/ars_pipeline/ti/slides.json`: every chapter and every slide of the cut is listed by name as
"keep" or "toss". A tossed slide is left out of the deck; a tossed chapter loses its divider and agenda
row too. Everything starts as "keep", so no deck changes today. This is how the overlaps with the ARS
deck in docs/migration/DUPLICATES.md get settled (James and Aaron, 2026-10-26: "an easy way to
include/toss slides, especially those that conflict"): each decision is a reviewed change to this file.

`ti/selection.py` reads it (`TI_SLIDES` points at another file); `Deck.run` and the ICS chapter return
only the kept slides, by the fixed title each was drawn under (never the data-driven headline), and
`build_ti_gen.build` drops a tossed chapter before the agenda is laid out. A tossed slide gets no
stated page: leaving it out was a decision, not missing data. A key may use `*` for slides named per
offer ("Mailer * summary"); an unlisted slide is kept; any state other than keep or toss stops the
build. `tests/test_ti_selection.py` checks every key names a real chapter or slide and every slide the
cut draws is listed. 8 chapters, 138 slide entries.

### 2026-10-26 — Transaction Intelligence: the campaign hero and Revenue frames

Summary: The Campaign chapter gains James's v5 hero slide and Revenue frames. The hero's big number
is what the client has earned over the fees paid while a 2:1 guarantee balance is live, the
workbook's program profit otherwise, with the response trend and the response, gain and retention
tiles. Revenue frames sets the workbook's booked revenue and profit beside the
difference-in-differences gain per responder (and that gain as interchange), and says why the two
never tie. 1776, both lenses: both drawn, 0 FAIL ("The 2:1 guarantee holds: $561K earned over the
fees paid"). No ARS deck changes.

Both are lifted from v5's build like the rest of the chapter, after the per-offer summary and before
the Offer detail appendix, as in v5. One change, marked: the hero's tile icons go through the helper
bundle's `chart()` into the chapter's charts folder (v5 wrote them straight to its own, unless
dry_run). v5's `_responses_caption` comes with them. Tests: `tests/test_ti_campaign_chapter.py`
(guarantee math while a balance is live, the workbook's profit once it clears, both frames).
DUPLICATES row 27.

### 2026-10-26 — Transaction Intelligence: the Campaign chapter

Summary: The Transaction Intelligence decks gain an eighth chapter, Campaign: reach and response by
offer, the per-offer summary, the response ladder and NU conversion, segment trajectories, the
penalty box, the counterfactual, which offer earns its postage, the transaction increase over the
ask, lift by segment, depth of engagement, organic against program activation, what a response does
to spend against a control, sustained activity, first-time against repeat responders, who responds,
tier movement and migration, the most recent mailer, and an Offer detail appendix, newest first. A
slide whose figures are missing is stated. 1776, both lenses: 35 slides and 8 per-mailer appendix
slides drawn, 0 FAIL. No ARS deck changes.

`ti/deck/campaign_inline.py` lifts v5's campaign blocks out of `ars/deck/build.py` line for line (each
builder names its v5 lines), with v5's build-function closures bound to the helper bundle (`skip`
draws the cut's stated slide). Three changes, marked where they are made: six slides v5 drew as
`new()` + `register()` + `_title()` go through `slide()` so the title comes first; the per-offer
table shows as many offers as fit above its summary row and note (6 of 9 on 1776, where v5's 7 put
the note on the KPI row) and carries the response rate's "%" in its header; and `Deck.run` swaps
RPE's banned "lift" / "lifted" for "gain" / "raised" (never a figure, never on a Lift Matrix slide).
`ti/deck/migration_slides.py` is v5's tier matrix, with its test. `ti/chapters/campaign.py` computes
v5's migration, mailer, mailer_detail, mailer_summary and cohort sections in v5's order. Tests:
`tests/test_ti_campaign_chapter.py`. DUPLICATES rows 22-26 updated.

### 2026-10-26 — Transaction Intelligence: swipe-tier migration, matching v5

Summary: The Transaction Intelligence cut now computes James's v5 swipe-tier migration: each eligible
cardholder's swipe tier a year ago and now (on a three-month average), how many moved up, held or
moved down, the full then-to-now matrix, the month-by-month movement, the non-users who started
swiping, and the same split by responders, mailed non-responders and the never mailed. Every figure
matches v5 for 1776 and 1761 CapEd. No deck changes yet.

`ti/monthly_analysis/migration.py` is v5's section, unchanged, run through `ti/odd_sections.py`, with
v5's `test_migration_monthly.py` over `tests/ti_v5_harness.py`. v5's `test_migration_matrix_slide.py`
tests the slide module `deck/migration_slides.py` and ports with it in G9-06. Parity: 31/31 on 1776
(2026-09) and 1761 (2026-10), every migration key v5 writes. DUPLICATES row 26.

### 2026-10-26 — Transaction Intelligence: campaign lift, the ladder and the counterfactual, matching v5

Summary: The Transaction Intelligence cut now computes James's v5 cohort and ladder figures: every
account's spend and swipes aligned on the month it was mailed, responders against mailed
non-responders and the never mailed, the lift net of that control at 1, 3, 6 and 12 months, what each
offer earns per 1,000 mailed, how far responders beat their ask and for how long, what spend would
have been without the program, first-time against repeat response, NU 1-4 to success conversion, and
the penalty box. Every figure matches v5 for 1776 and 1761 CapEd. No deck changes yet.

`ti/monthly_analysis/cohort.py` and `ladder.py` are v5's, unchanged (ladder is the library cohort
imports, so they port together), run through `ti/odd_sections.py` as `cohort`, with v5's
`test_swipe_high.py` over `tests/ti_v5_harness.py`. Parity: 58/58 on 1776 (2026-09) and 1761
(2026-10), every cohort and ladder key v5 writes. DUPLICATES row 25.

### 2026-10-26 — Transaction Intelligence: each offer month by month, matching v5

Summary: The Transaction Intelligence cut now computes James's v5 per-offer trajectories: for every
completed wave, average swipes and spend each month from a year before the mailing to three years
after, for responders against their own challenge segment's non-responders (and, where the ODD
carries it, by its own segmentation band). Matches v5 for 1776 and 1761 CapEd. No deck
changes yet.

`ti/monthly_analysis/mailer_detail.py` is v5's section, unchanged, run through `ti/odd_sections.py`,
with v5's `test_mailer_detail.py` over `tests/ti_v5_harness.py`. Its one slide test skips until G9-06,
and the mailer-summary test that read these figures runs again. v5's `test_appendix_depth.py` is not
ported: it builds v5's whole deck through `deck.build`; the offer-detail slides get the cut's own
chapter test in G9-06. Parity: matches on 1776 (2026-09) and 1761 (2026-10), where v5 wrote only
`mailer_resp_detail` (the segmentation-band table is conditional). DUPLICATES row 24.

### 2026-10-26 — Transaction Intelligence: the per-mailer summary, matching v5

Summary: The Transaction Intelligence cut now computes James's v5 per-mailer summary: for every
completed wave, mailed, responded and the response rate overall and by challenge tier, with five
"Inside the Numbers" figures (new accounts, holders 60+, Reg E opted in, first-time responders, and
repeat responders who moved up). Matches v5 for 1776 and 1761 CapEd. No deck changes yet.

`ti/monthly_analysis/mailer_summary.py` is v5's section, unchanged, run through `ti/odd_sections.py`,
with v5's `test_mailer_summary.py` and `test_mailer_summary_chart.py`. Those tests build a synthetic ODD
with v5's `make_odd` and run v5's `metrics.compute`; `tests/ti_v5_harness.py` carries `make_odd` and its
`CONFIG` verbatim and a `compute` that takes v5's steps over the sections the cut has ported (v5's
harness file is a script that runs on import, so it is not ported as it stands). The one test that
reads mailer_detail's figures switches on with G9-03. Parity: `mailer_summary` matches on 1776
(2026-09) and 1761 (2026-10). DUPLICATES row 23.

### 2026-10-26 — Transaction Intelligence: mailing response, reach and lift, matching v5

Summary: The Transaction Intelligence cut now computes James's v5 mailer figures from the ODD: each
offer's mailed, responded and response rate (offers still in flight left out, not shown as 0%), how
much of the base the program has reached, repeat response, the responder profile, organic against
program activation, and spend six months before against three months after each offer, net of the
mailed non-responders. Every figure matches v5 for 1776 and 1761 CapEd. No deck changes
yet (the Campaign slides port in G9-06).

`ti/monthly_analysis/mailer.py` is v5's section, unchanged, run through `ti/odd_sections.py`, with v5's
`test_response_populations.py` (its 3 deck tests skip until G9-06 / G9-07). v5's
`test_mailer_consistency.py` is not ported: it drives v5's whole `metrics.compute` through the
`test_month_independence` harness, which the cut does not have. Parity: 47/47 on 1776 (2026-09) and
45/45 on 1761 (2026-10); the two keys 1761 lacks are conditional and absent from v5's run too.
DUPLICATES row 22.

### 2026-10-26 — Transaction Intelligence: the Value chapter

Summary: The Transaction Intelligence decks gain a seventh chapter, Value: What a card and an opt-in
earn (with the conversion math), The value ladder, Value per account by branch, What a responder is
worth, Where cards do not follow volume, and Where branches diverge. A slide whose figures are
missing is stated. 1776, both lenses: five slides drawn, "Where branches diverge" stated (no branch
diverges, as in v5's own run), 0 FAIL, 0 REVIEW. No ARS deck changes.

`ti/deck/value_inline.py` lifts v5's six inline value blocks out of `ars/deck/build.py` as `(h, m)`
builders, line for line. `ti/chapters/value.py` computes v5's dctr, rege, interchange and value
sections, then the leak post-passes on their figures, in v5's order, priced at the client's ICRate /
NSF_OD_Fee (filled from the workbook when blank), and registers the chapter after Economics. On 1776
(2026.10): a card is worth $183 a year and an opt-in $178. Tests: `tests/test_ti_value_chapter.py`.

### 2026-10-26 — Transaction Intelligence: where cards and opt-ins leak, priced, matching v5

Summary: The Transaction Intelligence cut now computes James's v5 leak tables: the branches, age
bands, balance bands and products that hold more of the eligible base than of the debit cards or
Reg E opt-ins, ranked by accounts lost; the business gap; the Reg E default never asked; and what
each is worth a year at the value figures. Every figure matches v5 for 1776 and 1761
CapEd. No deck changes yet (the Value slides port in G8-05).

`ti/monthly_analysis/leaks.py` is v5's post-pass, unchanged; `ti/odd_sections.leaks` runs it after the
dctr, rege and value figures and then v5's `value.apply_to_leaks`, in v5's order. It hands leaks the
account bases too: the debit half reads `n_eligible` from them, and the first version, without them,
skipped that half without a word (`tests/test_ti_leaks.py`). Parity: 14/14 on 1776 (2026-09) and 1761
(2026-10). The parity check only compares the keys the port returns, so a key v5 wrote that the port
never produces is not caught by it; for these sections every v5 `dctr_`, `rege_`, `value_`, `ic_`,
`wb_` and `gt_` key was checked by hand to be produced (the one left, `rege_by_balance_band`, is the
balance section's, ported earlier). DUPLICATES row 21.

### 2026-10-26 — Transaction Intelligence: what a card and an opt-in are worth, matching v5

Summary: The Transaction Intelligence cut now computes James's v5 value figures: what a debit card
and a Reg E opt-in are each worth per account a year (interchange plus NSF/OD fees over the last 12
months, carded against not, opted in against not), the potential at three conversion rates, and the
same value by account age, response group and branch, with each gap split into how many accounts
carry the product and how much each one earns. Every figure matches v5 for 1776 and 1761
CapEd. No deck changes yet (the Value slides port in G8-05).

`ti/monthly_analysis/value.py` is v5's section, unchanged, run through `ti/odd_sections.py`; it prices
at the client's ICRate / NSF_OD_Fee, filled from the workbook when the config leaves them blank
(G7-01). Its `apply_to_leaks` post-pass ships with leaks (G8-04). v5's empty-base test, skipped until
now, runs again. Parity: 54/54 on 1776 (2026-09) and 1761 (2026-10). DUPLICATES row 20.

### 2026-10-26 — Transaction Intelligence: an agenda of eight chapters fits

Summary: When a Transaction Intelligence deck carries more than four chapters, its agenda now lists
each chapter by name only, without the one-line description under it. With all eight chapters plus
Questions, each row is about half an inch tall, and each description ran into the next chapter's name
(validate_deck: eight FAILs on the agenda of 1776's eight-chapter deck). The description
still opens each chapter on its divider. Decks of up to four chapters are unchanged.

`build_ti_gen._agenda_headings_only` runs after the shared `assemble_combined.set_agenda`, which is not
changed, and removes the detail boxes once the agenda passes `AGENDA_DETAIL_ROWS` (5) rows.
`tests/test_ti_shell.py` builds four and eight stub chapters; at eight, the descriptions are gone and the
agenda has 0 FAIL (the test fails without the fix). Rebuilt 1776's eight-chapter shell: 0 FAIL.

### 2026-10-26 — Transaction Intelligence: PIN and signature interchange from the ODD, matching v5

Summary: The Transaction Intelligence cut now computes James's v5 interchange figures from the ODD:
card spend split into PIN and signature, each priced at its own rate (solved so the blend equals the
client's interchange rate), the signature-share trend, what a PIN-to-signature shift would be worth,
and the PIN-heavy accounts, by type, age, product and response. Every figure matches v5 for 1776
Client 1776 and 1761 CapEd. Figures only (v5 draws no slide from them); no deck changes.

`ti/monthly_analysis/interchange.py` is v5's section, unchanged, run through `ti/odd_sections.py` as
`interchange_odd` (apart from the transaction file's `interchange`). The parity check now fills a blank
`ICRate` / `NSF_OD_Fee` from the workbook figures v5's run recorded, as that run did before any section
priced anything. Parity: 36/36 on 1776 (2026-09) and 1761 (2026-10). DUPLICATES row 19.

### 2026-10-26 — Transaction Intelligence: the debit take rate and Reg E figures value reads, matching v5

Summary: The Transaction Intelligence cut now computes James's v5 debit take-rate and Reg E opt-in
figures, so the Value chapter can price what a card and an opt-in are worth and where the gaps are
(next stages). Every figure matches v5 for 1776 and 1761 CapEd. The cut draws no
take-rate or Reg E slide of its own: those stay on the ARS deck. No deck changes.

`ti/monthly_analysis/dctr.py` and `rege.py` are v5's sections, unchanged, run through
`ti/odd_sections.py` (`dctr`, `rege`), with v5's Reg E code tests (`test_ti_rege_codes.py`; the one test
that reads v5's client config is skipped, since that file holds client data and stays out of this
repo). Parity: dctr 45/45 and rege 25/25 on 1776 (2026-09) and 1761 (2026-10). DUPLICATES rows 17-18.

### 2026-10-26 — Transaction Intelligence: the Economics chapter

Summary: The Transaction Intelligence decks gain a sixth chapter, Economics: Program P&L by offer, The
2:1 guarantee, Where the month's revenue came from, What each offer has earned, and What an account
earns as it climbs (the workbook's Lift Matrix). While a client has a deferred balance under the 2:1
guarantee, the P&L shows what the client actually pays; once the guarantee clears it shows the
workbook's billed figures. A client with no workbook or tracker gets each slide stated. 1776, both
lenses: all five slides drawn, 0 FAIL. No ARS deck changes.

`ti/deck/economics_inline.py` lifts v5's five inline economics blocks out of `ars/deck/build.py` as
`(h, m)` builders, line for line, with v5's stat tile. Two layout changes keep RPE's validator at 0
FAIL: a guarantee status wider than its tile steps its size down instead of wrapping ("Drawing Down"
on 1776), and the P&L's "latest n of N offers" note joins the footer instead of sitting on it.
`ti/chapters/economics.py` registers the chapter after ICS accounts. v5's deck-harness tests for
these slides are replaced by `tests/test_ti_economics_chapter.py`. On 1776 this repo's P&L slide and
v5's agree to the dollar ($1,121,691 revenue, $712,720 cost, $408,971 profit; DUPLICATES row 12).

### 2026-10-26 — Transaction Intelligence: the 2:1 guarantee from the client's deferral tracker, matching v5

Summary: The Transaction Intelligence cut now reads each ARS client's 2:1 guarantee deferral tracker,
as James's v5 engine does: revenue, charges, amount paid, amount deferred, the running deferred
balance, and whether the guarantee is clear, drawing down or in force. The trackers sit in a new
input folder, Inputs/Deferred Billing (30 clients today), filled from M:\My Rewards Logistics by
James's v5 fetch. Every figure matches v5 for 1776 and 1761 CapEd. No deck changes yet
(the guarantee slide ports next); no ARS deck changes.

`ti/guarantee.py` is v5's `ars/guarantee.py`, unchanged, with v5's tests. `ti/deferred_input.py` finds
a client's tracker by its id as a whole number anywhere in the name (some names lead with a revision
date) and says what v5's run said after reading it: a missing tracker, one more than a month behind
the data, the guarantee's state, and any month whose revenue differs from the workbook's by more than
10%. `rpe_env.INPUT_KIND_DIRS` gains "Deferred Billing", in `NOT_SCANNED_KINDS` like "Deposits" (read
by exact folder; the watcher's copier and pruner never touch it). Parity (`--only guarantee`, on the
tracker v5's run read): 10/10 on 1776 (2026-08, 2026-09) and 1761 (2026-08, 2026-09). 1776 today:
$140,862 deferred, drawing down, through 2026-09. DUPLICATES row 16.

### 2026-10-26 — Transaction Intelligence: the ARS Workbook's economics, matching v5

Summary: The Transaction Intelligence cut now reads the client's ARS Workbook as James's v5 engine
does: the program P&L life to date and by month, revenue by offer, the Lift Matrix rate card, and the
current Interchange Rate and NSF Fee. Every figure matches v5 for 1761 CapEd and 1776.
When the client config leaves the Interchange Rate or NSF Fee blank, the workbook's values fill
them, as in v5. No deck changes yet (the economics slides port next); no ARS deck changes.

`ti/workbook.py` is v5's `ars/workbook.py`, unchanged, with v5's reader tests (`test_ti_workbook*`,
`test_ti_ic_rate_tolerance`); the tests for slides that port later are skipped under the stage that
brings them. `ti/workbook_input.py` finds the workbook in RPE's inputs by `build_month`'s rule
(`<id>-<yyyy.mm>-*Workbook*.xlsx`, never the Invitation Checking workbook) and backfills the rates;
`ti_build.compute_pack` merges the `wb_*` figures. Parity (`scripts/ti_parity.py --only workbook`, on the
workbook v5's run read): 26/26 on 1776 (2026-09) and 26/26 on 1761 (2026-10). DUPLICATES rows 12-15.
One line differs from v5: when the workbook is locked (open in Excel or syncing), the reader's temp
copy goes in an `rpe_env.temp_dir` folder instead of a bare `tempfile.mkstemp`, per this repo's
temp rule. The parity check skips a v5 run that read no workbook.

### 2026-10-27 — ILS is tracked in the roster

Summary: clients.md now lists Aaron's 67 ILS clients in an ILS roster table, so ILS is recorded alongside the other programs; it does not change what gets built.

Aaron, 2026-10-27: "Start tracking ILS in the roster too. You can check my clients for ILS analysis reviews." The table comes from the Velocity export's product list in `Client CSM List.csv`. ILS has no monthly deck, so `build_month.read_roster` skips the section and `read_ils_roster` reads it. Other CSMs' ILS clients are not listed yet.

### 2026-10-27 — The orange box is off the ARS Revenue Lift Matrix slide

Summary: The orange outline around one cell of the matrix on the ARS Revenue Lift Matrix slide is gone; the matrix and the bars beside it are unchanged.

Aaron, 2026-10-27: "Remove the orange box on the ARS Revenue Lift Matrix slide". `render_lift` no longer draws the outline on the caption's example cell. The caption text is unchanged.

### 2026-10-26 — A Transaction Intelligence slide with no data is stated, never silently left out

Summary: Two Transaction Intelligence slides, "When the card gets used" and "Recurring payments on the
card", were left out of 1776's deck without a word when their data was missing: v5's builders return
nothing in that case, and the cut only stated a slide whose builder gave a reason. Now any slide that
draws nothing is stated under its own title ("Not shown for this client: the figures it needs are not
in this client's files"), as every other missing slide is. No figure changes; the TI cut only, no ARS
deck changes. A 1776 deck gains those two stated slides (105 → 107 per lens).

`ti/deck/helpers.Deck.run` counts the slides before and after each builder; a builder that returned
None and drew nothing is treated as a decline. Found by reconciling the built 1776 deck (95 content
slides) against v5's slide list (97).

### 2026-10-27 — 1585 added to the roster

Summary: 1585 now appears in CSM Sheila and builds an ARS deck with its CashPlease section; it was missing from the roster.

James Gilmore, 2026-10-27, from Sheila: "1585 - ARS + CP + ILS - missing". The client has an ARS workbook, a DCO, a CashPlease tab (1,324 loans) and James as CSM, but no row in clients.md, so nothing built it. Added to the main table (MM path, ARS) and the CashPlease roster (ARS-CP section). ILS has no monthly deck and is not tracked in this file. 1766 already reads ARS-ICS. The CashPlease summary names 1585 "Client 1837", which looks like a name mix-up on the data team's side.

### 2026-10-27 — Sheila's button glow toned down

Summary: The glow and shading around Sheila's action buttons are much subtler; the buttons keep a light highlight and edge and still press down when clicked.

Aaron, 2026-10-27, from a screenshot: "buttons glow too much, let's tone it down". The coloured glow went from a 16 px blur at 38-42% to a 6 px blur at 16-18%, and the highlight and edge shading were halved. Colours, press movement and hover are unchanged.

### 2026-10-27 — Sheila redraws a client's buttons and verdicts when a build finishes

Summary: When a build finished, Sheila kept showing its button as "Building..." and, for Transaction Intelligence, the previous build's failure notice, beside a result that said Done. The client page now refreshes itself when the build ends.

Aaron, 2026-10-27, from a screenshot of 1075: the Transaction Intelligence panel showed a greyed "Building..." button and "The last Transaction Intelligence build failed" over a "Done. The Transaction Intelligence decks are in Outputs." result. `follow()` redrew the progress when the job finished but not the page around it, which was drawn before the build started; it now re-reads the client's status (the server drops its cached one when a job ends) and draws it again, then the result. No figure or slide changes.

### 2026-10-27 — Transaction Intelligence deck: overlapping text and labels fixed

Summary: The Transaction Intelligence deck no longer has titles running into their subtitles or chart labels printing over each other, and the radar chart now shows all six of its axes.

Aaron, 2026-10-27, after reviewing the 1075 deck: "We also need to go through that transaction intelligence check and apply formatting rules. Lots of overlapping text." Found by rendering all 90 slides through PowerPoint, which the validator cannot do (it reads the picture charts as images). Fixed in the renderers, not in the deck:

- Titles are sized from the glyph measure of the bold face, with a 5% allowance for PowerPoint setting it wider, instead of a character count that put 98-character titles on two lines that rendered as three (slides 9 and 53). Down to 20 pt, then the lines are counted and the box grows.
- Block and treemap labels (`charts.fit_text`) wrap or step down to fit their block, and are cut with an ellipsis only at the floor (slides 8 and 63).
- Bubble names (`charts.place_point_labels`) are placed beside their own bubble, clear of other names and bubbles, instead of a fixed 14 points above the centre (slides 17, 46, 49, 50, 61).
- Two dollar signs in one label no longer turn it into italic mathtext ("$2,984 vs $6,044" printed as "2, 984vs6,044"), and the two comparison dumbbells (slides 15, 25) give each row its own unit and scale, with the change signed properly (it printed "2984.0%" and "+-3060.0").
- The Pareto's value labels stand clear of the cumulative line (slide 11); the donut's left-hand labels sit left of their leader (slide 48); the radar draws all six axes and their names (slide 39: matplotlib 3.11 had narrowed it to a quarter).

No figure changes. `tests/test_ti_formatting.py` pins each of these; every one of its twelve tests fails on the code before this change.

### 2026-10-27 — Sheila's action buttons are lit, not flat

Summary: The Build, Check again, Recalculate and Export buttons in Sheila now carry a light
along the top edge, shade along the bottom, a line where they meet the page and a glow in
their own colour, and they press in when clicked. Nothing about what they do changed.

The recipe is the four-shadow button Aaron pointed at (2026-10-27): `button.primary` in
`ars_launcher_web.py` layers `inset 0 1px 0` white, `inset 0 -2px 0` black, `0 1px 2px` black
and a `--glow` in the button's own colour (navy, or orange for `.warn`); `:active` swaps the
highlight for an inset shade and moves the button down a pixel; a disabled button is flat
grey as before; reduced motion drops the transition.

### 2026-10-26 — The cover, section dividers and closing slide use the CSI brand template's design

Summary: Every deck's cover, section dividers and closing slide now follow the CSI brand template: a white cover with the blue band and the CSI logo, gradient dividers with the sunrise wedge, and a gradient closing slide with the large logo.

Aaron, 2026-10-26: "start the larger template rebuild" (after the orange-only restyle, #62), from "Updated Brand Presentation Sept. 2026.potx".

`build/cover_divider.py` draws all three. The art (the slanted band, the red-to-gold wedge, the gradients, the three logo pictures) is lifted out of the template once by `scripts/extract_brand_art.py` into `build/assets/csi_brand/` with its theme colours made literal, because the shells' theme is the stock Office one and `accent2`..`accent5` mean other colours there; `build/brand_art.py` places it. The client name is now the 60 pt cover title with the "Executive Review  •  <month>" line under it (the line the validator and combiner read), the products are outline chips, and the client's logo sits on a white card at the top right; the 84 pt month and the orange client name are gone. Dividers: the section name at 52 pt, the benefits line at 24 pt, the progress track moved up to 5.65" to clear the wedge. The closing slide is redrawn by `cover_divider.restyle_closing` in the ARS, ICS and MRPC builders and `redraw_closing_in_place` in CashPlease and Transaction Intelligence, keeping the "<client>  •  <month>" line each swapped in; it adds the template's "csiweb.com". **The "| Velocity Solutions" half of the old lockup is gone from these three slide types:** the template's logo is CSI alone. A first render showed two defects, both fixed: the combiner put the product chips straight after the background, which hid them behind the band, and the logo's coloured mark vanished against the orange wedge (the divider uses an all-white version, made by the extractor). Checked by rendering 1075 (ARS+ICS+MRPC) and 1632 (ICS+CashPlease) through PowerPoint and looking at the cover, dividers and closing slide; both validate with 0 FAIL. **Not done:** the Contact Us slide, the Executive Summit slide, the content slides' own look, the shells' theme colours, and Sheila and the dashboard pages.

### 2026-10-26 — The Sept. 2026 brand orange (#F15D22) on every deck

Summary: Decks are drawn with the new CSI orange from the Sept. 2026 brand template instead of the old one.

Aaron, 2026-10-26: attached "Updated Brand Presentation Sept. 2026.potx" and asked for a full multi-product deck with the branding template; tested on 1075 with the smaller restyle option, then "merge #62 once CI passes".

The template's slide 18 gives the palette: navy 00274C (unchanged), light blue 035B95, orange F15D22, gold F8971D, red EB2A2E. The pipeline's orange was F47A29. This changes the orange only: `brand.ORANGE` and the orange ramps, the literal colours inside the template shells and the five reference decks (`scripts/recolor_shells.py`, 259 literals; `--check` reports any left), and two builders (`build_mrpc_gen`, the ARS Contact slide) that wrote the old orange as their own literal and are now on `brand.ORANGE_RGB`. Light blue, gold and red are defined in `brand.py` (`CSI_LIGHT_BLUE`, `CSI_GOLD`, `CSI_RED`) but nothing uses them yet. **Not done:** the theme colours in the shells (the stock Office theme; much of the shells' fill and text follows `accent1` / `dk1`, and the new template's `dk1` is blue), the template's own cover, divider and closing layouts and its gradients, and the Sheila and dashboard pages, which keep the old orange. 1075 combined deck rebuilt: 67 slides as before, 0 FAIL / 35 REVIEW as before, 0 old-orange literals (126 before), and the 53 chart images are drawn in the new orange. `tests/test_brand_single_source.py` fails if a builder writes the orange itself or a shell holds a retired colour.

### 2026-10-26 — Sheila's build progress: no "Full output" box, and Transaction Intelligence builds show it in their own panel

Summary: CSM Sheila no longer has a "Full output" box under a build, and a Transaction Intelligence build now shows its progress inside the Transaction Intelligence panel at the bottom of the client page.

Aaron, 2026-10-26: "We can remove the 'full output' section. It's redundant, unless it actually shows more information than the summary workflow." and "move the workflow output to the bottom section."

The box repeated the step list and the checks already shown above it. It was the only place that showed the launcher's own lines after the first step, though: the validation result, a warning, where the deck went. Those lines are now part of the result under the steps (a warning in the warning colour; a STOP line stays the reason it was). The progress list of a Transaction Intelligence build is drawn in `#jobti`, inside that panel under its Build button; every other build draws it where it was. Checked in a browser against fake in-progress, finished and failed jobs for 1075.

### 2026-10-26 — Sheila shows her version, starting at 2.0

Summary: CSM Sheila's header now shows the version, v2.0, so you can tell which release a PC is running.

Aaron, 2026-10-26: "roll the version number forward since we've added a major feature"; then "VERSION file in Sheila's header, start at 2.0".

The project had no version number before this: what was released was named only by the date and commit in `RELEASE.txt`. `VERSION` at the root of the repo holds it (first line, `2.0`); `ars_launcher_web.app_version` reads it and the header shows it beside the name. `release_launcher.ps1` copies it with the code, so every PC's local copy carries it. A copy without the file, or with one that is not `N.N` or `N.N.N`, shows no version rather than a guess. It is bumped by hand, in the commit that adds a major feature. It starts at 2.0 because a major feature has just been added.

### 2026-10-26 — The ODD extract step is about a third faster on a large client

Summary: Reading a large client's ODD extract takes about a minute instead of a minute and a half, with identical figures. Small clients are unchanged.

Aaron, 2026-10-26: "start on oddd_optimize and metrics_gen."

`scripts/oddd_optimize.py`, profiled on 1100 (439 MB extract): 92 s -> 63 s, and `oddd_metrics.json` and `oddd_pack.md` are byte-identical to the old code's on 1100, on 1549 and on 1204 (1549 and 1204 were 10 -> 9 s and 14 -> 13 s). Two changes: the CSV read uses `dtype=object` instead of `dtype=str` (pandas 3 builds Arrow strings for the latter; 22 s of the read), and `classify_rege` maps through a dict built from the column's unique values instead of a lambda that ran once per cell (12 million calls). `metrics_gen` was profiled but not changed: its time is the per-cell accessors in `odd_rows.py`, already tuned, and the saving would come from fewer calls, not faster ones.

### 2026-10-26 — A new ARS client builds: blank path reads as MM, the P&L reads three months

Summary: A new ARS client with no path recorded now builds on the Lift Matrix (MM) model instead of stopping on the template's placeholder tabs, and its Financial Performance slides now work with as few as three months of actuals.

Aaron: "All new clients will be on MM revenue calculations. Also we need to work with as few as 3 months of data. Use both revenue labels also (revenue/revenues)." 1805's build stopped with UNEVALUATED WORKBOOK: its `clients.md` path was `—`, so `build_month` took the SM branch and read the plain `Executive Financials` tab, the template's "Bank Name, October 2007". Its `Executive Financials MM` tab was filled in (3 months, 1 mailing, $3,943).
- `clients.md`: 1805 is MM. Every other ARS row's path was checked against its workbook's `Executive Financials MM` tab (49 clients): all agree.
- `build_month.read_roster`: an ARS row whose path is blank or `—` is MM. SM is recorded, never assumed, so every consumer of the path (launcher, Sheila's Lift Matrix tab, dashboards) sees it.
- `actuals_tab.read`: the month header row needs 3 date columns, not 5, and the revenue row is found under "Total Marginal Revenue" as well as "Total Marginal Revenues".

### 2026-10-26 — A failed validation names its slide in Sheila; a decimal is not a count

Summary: When a build fails validation, Sheila now shows each FAIL line (the slide and the rule)
under the verdict instead of only "1 FAIL, 10 REVIEW". The validator no longer reads a decimal
such as "2.15 of 4" as the impossible count "15 of 4". A Transaction Intelligence build keeps
its own log, so its step list no longer replays the Executive Review's steps.

Client 1075's Transaction Intelligence build (2026-10-26) stopped at "1 FAIL" with nothing in
Sheila to say why; the validator's own output had it: slide 26, "mean breadth 2.15 of 4" read as
"15 of 4". `ars_launcher.run_validator` runs the validator once and returns the verdict and the
FAIL lines, which both build paths print as STOP lines; the count rule requires whole numbers on
both sides. `tests/test_impossible_count.py` pins the decimal case.

### 2026-10-26 — Chart value labels shorten when they would run together

Summary: On the ICS revenue charts, the dollar figure above each bar is written in full unless the
figures would overlap, in which case every label on that chart is shortened to the $12.3K form. The
Client 1195 composition chart Cindy reviewed had three labels running together across twelve cohorts.

Aaron, 2026-10-26: "some of the column labels were overlapping. This was due to longer currency
numbers. If labels are going to overlap we can summarize $17,200 as $17.2k, or M for millions."
Twelve cohorts (nine until 2026-10-13) of five-digit totals on an 11.5-inch figure leave 0.74 inches
per bar, and "$12,260" in 16 pt bold Carlito is wider than that. `brand.bar_labels` measures the
labels with `textfit` against the room `ics_charts_gen.slot_in` reads off the axes, and returns the
full set or the compact set (`usd_compact` with one decimal at K), never a mix; the cohort bar charts
and the composition chart use it. Nothing in the gate can see a chart's text, so the renderer proves
the fit; `tests/test_brand.py` pins the switch.

### 2026-10-23 — The Transaction Intelligence check's window ends at the data month

Summary: Sheila's count of transaction files on hand now covers the same twelve months the
Transaction Intelligence build reads, ending at the month before the cycle; it had run one month
ahead. No deck changes.

Running the portfolio analysis for 1615 on 2026-10-23 showed the builder's window as
Oct 25 to Sep 26 (the ODD's newest month is September) while Sheila's check said Nov 25 to Oct 26 and
reported October missing. `ars_launcher.txn_months_on_hand` now anchors on the month before the
period, as `ti_build` does through `odd.frame_data_month`.

### 2026-10-23 — Sheila builds the Transaction Intelligence decks as a separate presentation

Summary: An ARS client's page in CSM Sheila now has a Transaction Intelligence panel under the
Executive Review checks, with its own readiness checks and a button that builds the Transaction
Intelligence decks (one per lens) into Outputs beside the Executive Review, never in its place. The
list shows "TI in Outputs" separately from "In Outputs". Until a chapter of the cut is ported the
panel says so and builds nothing.

Aaron, 2026-10-23: "add the ability to create a separate Transaction Intelligence presentation,
separate from the currently approved RPE presentation. Add checks for the dependencies to the
readiness check with appropriate caching and optimizations." `ars_launcher.py build <id> --ti`
runs James's `ti_build.py`, validates each deck (0 FAIL and the package check) and files it with
`ti_to_outputs`, which supersedes only the same file name; `status <id> --ti` prints the checks.
`ti_checks` names each dependency: a ported chapter, the client on ARS, this period's ODD extract,
the client's codes (the v5 config file, else `ars_code_tables.json`, which is parsed once and again
only when its size or time changes), the transaction files on hand for v5's twelve-month window
(counted from the file names in `Inputs/Txn Files/<id>/` with James's own name and window rules,
no zip opened; the folder listing is one of Sheila's share answers kept for `SHARE_TTL`), and the
ICS lists for the ICS lens. A TI deck in Outputs is never read as the period's RPE deck, and an RPE
build never archives one. A failure in the TI checks never costs the RPE status. The routing for
James's `feat/ars-ti/...` branches is written down in `CLAUDE.md`, `docs/COLLABORATORS.md` and a new
pull request template.

### 2026-10-23 — A Transaction Intelligence KPI card low on a slide keeps its note under its value

Summary: On a compact KPI card (one drawn low on the slide), a note long enough to wrap was moved by
fit_layout's caption rule into the logo zone and then lifted back over the card's value: 1776's ICS
habits slide drew "vs 72% non-ICS — the card has to exist first" over "75%" (validate_deck FAIL,
both lenses). `ti/deck/helpers._kpi` now places the note where its measured lines fit inside the
card and no lower than fit_layout's own estimate would put it, shrinking the value's box to make
room. No figure changes; the TI cut only, no ARS deck changes. 1776, both lenses: 104 slides, 0 FAIL.

### 2026-10-23 — The Transaction Intelligence cut's two stacks are one: five chapters in deck order

### 2026-10-23 — Deposits: "What arrives against what leaves" reads the transaction figures

Summary: The deposits slide that sets money arriving against card money leaving now draws: it needs the
transaction figures, and the deposits chapter now receives them the way James's v5 engine hands them on.
1776: the slide drew where it was stated before. No ARS deck changes.

v5's run passes the transaction figures to the ODD sections as `config["_txn"]`
(`monthly_analysis/metrics.py`: `config = dict(config, _txn=txn)`), and `deposit_behaviour` reads them for
`dep_vs_card_spend`. The Transaction Intelligence chapter computes first in deck order, so
`ti/chapters_txn.compute_all` ends by handing its figures on the same way. Test:
`test_ti_chapters_txn.py::test_the_transaction_figures_reach_the_odd_sections_as_v5_hands_them_on`.

### 2026-10-23 — Deposits: where money in flight is already going, matching v5

Summary: The flight overlay is ported: the accounts whose balance is falling against its average,
joined to the named competitors and providers their money already goes to. Matches James's v5 engine
for 1776. With this the transaction side of every chapter is in: the Attrition chapter's two
cross-source slides now draw. No ARS deck changes.

`ti/transaction_intelligence/overlay.py` is ported unchanged; it reads the competitor rows and the
addressable accounts the earlier sections hand on (`ti/txn_sections.overlay`, after relationship, as in
v5's run). v5's overlay tests rejoin `test_ti_txn_sections.py` (now whole) and
`test_ti_txn_attrition_slides.py` comes across. Parity: 18/18 on 1776 (2026-09).

### 2026-10-23 — Competition: where the branch loses accounts and leaks money, matching v5

Summary: The branch hotspots are ported: each branch's closure rate beside its competitor leakage, so the
branches losing on both show together. They feed "Where we leak, by branch" and "Where we lose and where we
leak". Matches James's v5 engine for 1776. No ARS deck changes.

`ti/transaction_intelligence/hotspots.py` is ported unchanged with v5's `test_hotspots.py`; it joins the
attrition and competition figures and recomputes neither (`ti/txn_sections.hotspots`, run after the
stressors and before the family tables, as in v5's run). Parity: 11/11 on 1776 (2026-09).

### 2026-10-23 — Attrition: stresses counted across the ODD and the transaction file, matching v5

Summary: The cross-source stressor count is ported: the ODD's at-risk conditions plus "banking
elsewhere", which only the transaction file can see, counted per account. Matches James's v5 engine for
1776. No ARS deck changes.

`ti/transaction_intelligence/stressors_txn.py` is ported unchanged with v5's `test_stressors_txn.py`; it
reads the competitor rows the competition section hands on and the ODD-side conditions, facts,
attrition hazard and stressor count (`ti/txn_sections.stressors_txn`, after leakage, as in v5's run).
Parity: 10/10 on 1776 (2026-09).

### 2026-10-23 — Attrition: competitor spend before a closure, matching v5

Summary: The "Competitor spend before closure" figures are ported: whether money paid to competitors
climbs in the months before an account closes, against open accounts of the same tenure. Matches James's
v5 engine for 1776. No ARS deck changes.

`ti/transaction_intelligence/leakage.py` is ported unchanged; it reads the competitor monthly series the
competition section hands on and the ODD's lifecycle curve, as in v5's run (`ti/txn_sections.leakage`,
after relationship). `ensure_competition` runs financial services and competition once per context, so
the checks of the sections that read them share one run. v5's `test_txn_attrition_report.py` comes
across. Parity: 9/9 on 1776 (2026-09); 1761 was not run (memory was short while another build ran).

### 2026-10-23 — The Transaction Intelligence cut's two stacks are one: four chapters in deck order

Summary: The transaction chapters (Transaction Intelligence, Competition) and the ODD chapters
(Attrition, Deposits, ICS accounts), built in parallel, are merged into one cut. Its chapters now run
in deck order: Transaction Intelligence, Competition, Attrition, Deposits, ICS accounts. No ARS deck
changes.

`ti/chapters/` is the one chapter registry (`ALL`, read lazily as `ti.cut.CHAPTERS`): the transaction
chapters are thin modules (`transaction_intelligence.py`, `competition.py`) over `ti/chapters_txn.py`,
which both share. `Deck.run` states only the reason when v5 words a decline as "<label> (<reason>)",
the label being the slide's title or close to it, and still fixes "1 accounts" after the run.

### 2026-10-23 — Transaction Intelligence: the ICS accounts chapter

Summary: The Transaction Intelligence cut gains the ICS accounts chapter: the accounts the ICS
programme opened, found in the ODD from the client's direct-mail and referral lists, against the
rest of the book (activation, cohorts, usage, quality, closure, branches, composition, personas,
retention). Nothing else in this repo reads ICS accounts from the ODD. Built for 1615
(241 ICS accounts) in both lenses, 0 FAIL. Opt-in (RPE_TI=1); no deck changes elsewhere.

v5's ICS section (`ti/monthly_analysis/ics.py`) and ICS chapter (`ti/deck/ics_slides.py`) are ported
unchanged with v5's ICS tests. `ti/chapters/ics.py` turns every slide v5 skips into a stated slide
under its own title, states the one v5 leaves out without a word (ICS channel with no channel rows),
and keeps v5's order; a client with no ICS accounts gets one stated slide. Primacy and merchants read
the transaction chapter's lens rows and are stated until it is in the build. Two adapter fixes:
slides are numbered after their title is drawn, so the first text shape is the title; and a KPI card
placed low is drawn compact above the content floor, since a full card ran to 7.15in and the layout
pass re-parked its note over its value (1615's ICS quality slide). Parity: ICS 46/46 on 1776
(2026-09). Real build, 1615: 46 slides per lens deck (attrition, deposits, ICS), 7 stated, 0 FAIL,
13 REVIEW (superlative and caption checks). Test: `test_ti_ics_accounts_chapter.py`.

### 2026-10-23 — Transaction Intelligence: the Attrition chapter

Summary: The Transaction Intelligence cut gains its Attrition chapter: closure rates by branch, how
much warning a closure gives, accounts under several stresses, new-account cohorts, where closures
cluster, where the risk sits, attrition by group and survival by tenure. Built for 1615
in both lenses with the Deposits chapter, 0 FAIL from the validator. Opt-in (RPE_TI=1); no ARS deck
changes.

`ti/chapters/attrition.py` computes v5's retention, lifecycle, attrition, stressors and profile
sections once (profile carries the survival figures; parity 64/64 on 1761) and draws v5's five
attrition-module slides (`ti/deck/attrition_slides.py`) plus three that v5 drew inline in its deck
builder, lifted out unchanged into `ti/deck/attrition_inline.py`. The two slides that read the
transaction file (competitor spend before closure, stresses across both files) come with the
transaction chapter's port; until it is in the build they are stated, not dropped. The chapter sits
ahead of Deposits. A ported table that would run into the slide number's band (7.0in) now tightens
its rows (to 0.18in, font scaled, never below 7pt) instead of running off the slide, and keeps every
row: 1615's closure-hazard table ended at 7.65in on a 7.5in slide. Real build, 1615: 28 slides per lens deck, 3 stated, 0 FAIL, 6 REVIEW
(superlative and caption checks). Tests: `test_ti_attrition_slides.py`, `test_ti_table_fit.py`.

### 2026-10-23 — Transaction Intelligence: the Deposits chapter

Summary: The Transaction Intelligence cut has its first full chapter, Deposits: how money arrives,
who is paid here, who stopped, income type, tax refunds, overdrafts by how members are paid, who
banks here first. Built for 1615 from its own deposits file, in both lenses, 0 FAIL
from the validator. The cut is still opt-in (RPE_TI=1); no ARS deck changes.

v5's deposit-behaviour section (`ti/monthly_analysis/deposit_behaviour.py`, with the deposit streams
module) and its eleven slide builders (`ti/deck/deposit_slides.py`) are ported unchanged with v5's
deposit tests. `ti/chapters/` holds the cut's chapters in deck order (`ti.cut.CHAPTERS` resolves
from it on first use); `ti/chapters/deposits.py` computes balance and deposit behaviour once and
draws the eleven slides in each lens deck. A builder that declines is stated under its own title,
without repeating the title in the reason.

Real build, 1615 (2026-10-23, `Inputs/ODDD` and `Inputs/Deposits`): 135 deposit figures; each lens
deck 17 slides (shell, divider, eleven deposit slides); ten draw, and "What arrives against what
leaves" is stated (it needs the transaction chapter's card spend, which is ported separately);
`validate_deck` 0 FAIL, 2 REVIEW (the "largest" superlative check). Parity of deposit behaviour on
1100 (8 million deposit rows) is still to run: the machine had under 1 GB free during this change.

### 2026-10-23 — Inputs/Deposits: the ILS deposits extract, read by the Transaction Intelligence cut

Summary: A new input folder, Inputs/Deposits, holds each client's rolling 365-day deposits extract
(five clients so far). The Transaction Intelligence cut reads a client's own file from it; nothing
else reads it, and the morning watch leaves it alone. No deck changes.

`rpe_env.INPUT_KIND_DIRS["Deposits"]`, added to `NOT_SCANNED_KINDS` so the watcher's copier and pruner
never touch it. `ti/deposits_input.py` takes only the client's OWN file (the name must start with the
client id): v5 at a491b5c gave 1776 the only file on disk, 1100's, and joined 0% of accounts.
The CSV is staged out of its zip once into the local cache and parsed by v5's deposits loader
unchanged; `ti_build.py` attaches it to the config as v5's run does, and a client with no file, or a
file that parses to nothing, is stated, never attached. The parity check attaches the rows v5's own
run read, from v5's cache, and only when that file was the client's own. Parity with deposits: 1100
balance 36/36 and stressors 11/11 (2026-09). 1776's v5 deposit figures were computed on client 1100's file
and are no reference. Test: `test_ti_deposits_input.py`.

### 2026-10-23 — Transaction Intelligence: accounts under several stresses, and balances

Summary: The stressor analysis (accounts carrying two or more at-risk conditions at once) and the
balance analysis it reads (flight risk, sleeping balances, primary-institution signals) are ported.
Every figure matches James's v5 engine for 1761 CapEd, which has no deposits file; for clients with
one, the deposit-driven figures wait on the deposits port. No deck changes.

`ti/core/conditions.py` (the named at-risk conditions), `ti/monthly_analysis/stressors.py` and
`ti/monthly_analysis/balance.py` (whose flight-risk mask a condition uses) are ported unchanged with
v5's conditions and stressors tests; the stressor frame v5 pops before writing is kept for the
call-ready list. Parity: on 1761 (2026-10) balance 36/36 and stressors 11/11. On 1776 and 1100
(2026-09) every difference is a deposit-driven figure (flight risk basis "inflow" vs "balance proxy",
the deposit join rate, the deposits-slowing condition): v5's runs read the clients' deposits files,
which the cut reads from the deposits port onward.

### 2026-10-23 — Transaction Intelligence: attrition, matching v5

Summary: The attrition analysis is ported: closure rates by branch, product, lens group and account
age, the censoring-correct closure hazard, and new accounts cohort by cohort. Every figure matches
James's v5 engine for 1761, 1776 and 1100. No deck changes.

`ti/monthly_analysis/attrition.py` is ported unchanged with v5's attrition tests (by lens, cohort,
exposure, months and control). Parity: 62/62 on 1761 and 1100, 67/67 on 1776. An overlap with the
opt-in "Where Accounts Close" view is already in `docs/migration/DUPLICATES.md` (rows 7 and 8).

### 2026-10-23 — Transaction Intelligence: how much warning a closure gives, matching v5

Summary: The lifecycle analysis is ported: card activity in the months before an account closes,
against open accounts of the same tenure, and the same curves for ICS accounts. Every figure matches
James's v5 engine for 1761, 1776 and 1100. No deck changes.

`ti/monthly_analysis/lifecycle.py` (the event-time maths), `lifecycle_report.py` (v5's "lifecycle"
section) and `lifecycle_ics.py` (the ICS cohort, which the section reads when ICS accounts are on the
frame) are ported unchanged with v5's lifecycle tests. Parity: 18/18 on 1761 and 1100, 31/31 on 1776
(an ICS client, so its ICS curves are compared too).

### 2026-10-23 — Transaction Intelligence: account retention, matching v5

Summary: The retention analysis is ported: which accounts are active, cooling, declining or dormant,
survival by tenure, and the at-risk cuts behind the attrition chapter. All 34 figures match James's
v5 engine for 1761 CapEd, 1776 and 1100. No deck changes.

`ti/monthly_analysis/retention.py` is ported unchanged with v5's retention tests. `ti/odd_sections.py`
runs v5's ODD sections on the shared context, as `ti/txn_sections.py` runs the transaction ones; its
`PARITY` entries join the parity check's registry. A second pandas 2 / pandas 3 difference is
restored inside `ti.compat.legacy_strings()`: pandas 3 returns NaT for `pd.to_datetime(None)` where
pandas 2 returned None, and v5 tests `is not None` after reading an optional date column (24 places),
so a missing column raised instead of skipping its cut. `tests/conftest.py` now applies the same
`legacy_strings()` to `test_ti_*` tests. Parity: retention 34/34 on 1761 (2026-10), 1776 and 1100
(2026-09), run on v5's own config at `a491b5c`.

### 2026-10-23 — Transaction Intelligence charts put months in the house format

Summary: Months on the Transaction Intelligence charts now read "Sep'25", the format every other deck
uses, instead of v5's "Sep 25". Nothing changes on the ARS deck.

v5's two month-label helpers (`ti/deck/charts._month_label`, `ti/deck/txn_value._month_label`) now go
through `periods.mon_yy`, and `ti/deck/charts.py` installs `periods.install_month_axis_guard()` as RPE's
own chart modules do, so a month drawn off-format fails the render instead of shipping. The suite caught
it only when another chart test had installed the guard first; the cut now installs it itself. 1761
rebuilt with the guard: no chart failed, 0 FAIL.

### 2026-10-23 — The Transaction Intelligence and Competition chapters draw their slides

Summary: The cut now builds real slides: a Transaction Intelligence chapter (39 slides: money flow,
leakage to outside providers, card use, merchants, PIN or signature, channels) and a Competition chapter
(20 slides: who competes, the local field, wallet share, winback, BNPL), each with a divider carrying its
three headline figures. 1761 CapEd builds both lens decks from its real files at 0 FAIL. Still opt-in
(RPE_TI=1); no ARS deck changes.

`ti/deck/` gains v5's six transaction slide modules (`txn_slides`, `txn_leakage`, `txn_cards`,
`txn_value`, `txn_compete`, `txn_attrition`), ported unchanged except as listed below, with nine of
v5's slide test files. `ti/chapters_txn.py` defines the two chapters: the Transaction Intelligence
chapter computes v5's whole transaction sequence once for both chapters and both lenses; a client with
no transaction figures gets one stated slide per chapter. In the ICS lens deck the slides that walk v5's
lens list show all accounts plus the ICS groups; in the ARS deck they are drawn as v5 draws them.

Fixed against RPE's validator and a PowerPoint render of 1761 (v5's own validator passed all of these):
the callout tiles fit every label, value and note to the tile with RPE's glyph measure, and draw value
and note as one text box (as two boxes the lowest note sat in fit_layout's caption band and was lifted
onto the value); a subtitle is held to two lines (it ran under the chart); the content and the tile
stack start below wherever the headline block ends and never reach the logo band; "1 accounts" reads
"1 account" in text and chart labels; a tile that named v5's `clients_config` now says "in the client
config". 1761 (2026-10, from Inputs): 63 slides per lens deck, 56 drawn, 7 stated with v5's reasons
(one-rail feed, no filed store, no competitor past the winback threshold, …), 0 FAIL.
Tests: `test_ti_chapters_txn.py` and the ported slide tests.

### 2026-10-23 — Competition: filed growth from the regulators' own reports (no store yet)

Summary: The "Filed growth" figures are ported: what each named competitor reports to the FDIC or NCUA,
quarter by quarter. They need a public reference store that is not on the share yet, so for now the
build says the store is missing and adds nothing. No deck changes.

`ti/core/filed/` and `ti/core/market/` are ported unchanged with v5's five filed test files (31 tests).
`ti/txn_sections.filed` adds the `comp_filed*` figures to the competition figures, as v5's run does,
reading the store from `TI_REFERENCE_DIR`, else `Inputs/Market Reference`, and the client's market record
from `TI_MARKET_DIR`, else `Inputs/ARS Settings/market/<id>.json`. The store is ~100 MB of public FDIC and
NCUA data (no client data); where it should live on the share is an open question. There is no v5 figure
to check against: every reference run's own filed step was skipped (1761, 2026-10-23: "reference cache
incomplete … missing fdic_financials"). Test: `test_ti_filed_section.py` (no store is stated, the figures
handed in are never edited, only added or changed keys come back).

### 2026-10-23 — The Transaction Intelligence build log carries v5's competition and section read-outs

Summary: When the Transaction Intelligence cut builds, its log now lists the competition figures and
the section tables in the same plain-text form James's v5 engine printed after a run. Nothing changes
on any deck.

`ti/transaction_intelligence/competition_report.py` and `sections_report.py` are ported unchanged and
printed by `ti_build.py` after the pack is written. `test_ti_competition_part2.py` comes across, and the
two family-table read-out tests rejoin `test_ti_txn_sections.py` (the overlay tests return with the
flight overlay).

### 2026-10-23 — Transaction Intelligence: what the dictionaries do not know yet, matching v5

Summary: The mapping audit is ported: the card merchants and transfer counterparties none of the three
dictionaries recognise, ranked by dollars, so the dictionaries can be extended. Reports only; no other
figure moves. Matches James's v5 engine for 1761 CapEd. No deck changes.

`ti/transaction_intelligence/mapping_audit.py` is ported unchanged; it reads all three dictionary specs
and financial services' providers, as in v5's run. v5 has no test file for it; the parity check is its
test. Parity: 8/8 on 1761 (2026-10).

### 2026-10-23 — Competition: who competes for the client's members, matching v5

Summary: The competition analysis is ported: which banks, credit unions and payment ecosystems the
client's personal accounts send money to, how much, how many competitors each account uses, the local
field, winback targets and BNPL. Every figure matches James's v5 engine for 1761 CapEd. No deck changes.

`ti/transaction_intelligence/competition.py` is ported unchanged; it reads the competitor dictionary
(`ti/dictionaries/`), the client's own local-competitor and self names (`ti/config.py`), and financial
services' row classification, and hands the competitor rows on to the overlay, leakage and stressor
sections as v5's run does. Eight of v5's competition test files come across (`test_ti_competition*.py`,
`test_ti_fin_attribution.py`, `test_ti_matcher_normalise.py`, `test_ti_txn_formats_1192.py` /
`_1585.py`); one test that reads the slide builder's source waits for the chapter slides. Parity: 79/79
on 1761 (2026-10); on 1776 (2026-09) all 53 figures v5 wrote match.

### 2026-10-23 — Transaction Intelligence: transactions by branch, product and swipe tier, matching v5

Summary: The three family tables are ported (accounts, transactions and dollars per branch, per
product and per swipe tier). They match James's v5 engine for 1761 CapEd and 1776. No
deck changes.

v5's run builds them from the transaction-side lens (`family_table`, already ported); the closing
block of its run is now `ti/txn_sections.family_tables`. Parity: 6/6 on 1761 and 1776.

### 2026-10-23 — Transaction Intelligence: how broad the relationship is, matching v5

Summary: The relationship analysis is ported: how many channels each personal account uses, which
travel together, what a second channel is worth, and the billers paid from the account. Every figure
matches James's v5 engine for 1761 CapEd and 1776. No deck changes.

`ti/transaction_intelligence/relationship.py` is ported unchanged; it reads the row classification the
financial-services section leaves behind, as in v5's run. v5's relationship tests rejoin
`test_ti_txn_sections.py`, and `test_ti_interchange_txn.py` comes across. Parity: 21/21 on 1761
(2026-10); on 1776 (2026-09) all 19 figures v5 wrote match (2 were added to v5 after that run).

### 2026-10-23 — Transaction Intelligence: PIN or signature, matching v5

Summary: The PIN / signature mix is ported: who routes PIN, PIN-heavy accounts, where PIN gets pressed,
by age and product. Unpriced, as in v5 (the ARS deck owns interchange dollars). Every figure matches
James's v5 engine for 1761 CapEd. No deck changes.

`ti/transaction_intelligence/interchange.py` is ported unchanged on the personal card base. Parity:
30/30 on 1761 (2026-10); v5's 1776 run (2026-09) predates this section. Its v5 test also exercises
the relationship section and comes across with it.

### 2026-10-23 — Transaction Intelligence: how the card is used, matching v5

Summary: The card-behaviour analysis is ported: ticket size and intensity bands, recurring payments on
the card, when the card is used, and how each group behaves. Every figure matches James's v5 engine
for 1761 CapEd and 1776. No deck changes.

`ti/transaction_intelligence/card_behavior.py` is ported unchanged, on the personal card base
(`ti/txn_sections.py`). v5's `test_txn_sections.py` comes across as `test_ti_txn_sections.py` with
the tests for sections not yet ported held back (relationship, overlay, v5's text report; each
returns with its section). Parity: 15/15 on 1761 (2026-10) and 1776 (2026-09).

### 2026-10-23 — Transaction Intelligence: card spend by merchant and who spends, matching v5

Summary: The merchant analyses are ported: where personal card spend goes by merchant and category,
which merchants are rising, new or fading, the MCC codes behind the categories, and card use by age
and tenure. Every figure matches James's v5 engine for 1761 CapEd. No deck changes.

`ti/transaction_intelligence/merchants.py` and `merchant_profiles.py` are ported unchanged with v5's
MCC-mapping and merchant-profile tests; both run on the personal card base, sharing one category spec
(`ti/txn_sections.py`). Parity on 1761 (2026-10): merchants 28/28, merchant profiles 25/25. On 1776
(2026-09) merchants match 28/28; v5's run there predates the merchant profiles, so it has none of
their keys to compare.

### 2026-10-23 — Transaction Intelligence: financial services and leakage, matching v5

Summary: The financial-services analysis is ported: which outside lenders, card issuers, brokers,
P2P apps and fintechs the client's personal accounts pay, how much, how recently, and what is still
within reach; business accounts reported apart. Every figure matches James's v5 engine for 1761
CapEd. No deck changes.

`ti/transaction_intelligence/financial_services.py` is ported unchanged with v5's single-token test.
`ti/txn_sections.py` is v5's transaction run, one section at a time, shared by the build and the
parity check; what later sections need (the row classification, the personal and business accounts,
the addressable accounts) is handed on as v5's run hands it on. Parity: financial services 53/53 on
1761 (2026-10); on 1776 (2026-09) all 49 figures v5 wrote match, and the 5 it lacks (fin_reach,
fin_category_pairs and their columns) were added to v5 after that run.

### 2026-10-23 — Transaction Intelligence: the portfolio block, matching v5 on every figure

Summary: The first transaction analysis is ported: the feed's shape (rows, accounts, channels, card
spend, months, top merchants, MCC coverage). Its 31 figures match James's v5 engine exactly for
1761 CapEd and 1776. No deck changes.

`ti/transaction_intelligence/portfolio.py` is ported unchanged, with the v5 `core/deposits` package it
imports a constant from (`ti/core/deposits/`, unchanged; the deposits analysis itself comes later).
The check found one systemic difference and it is fixed once: v5 runs pandas 2.3, this repo pandas 3,
and under pandas 3 `astype(str)` keeps a missing value missing where pandas 2 wrote "nan", so v5's
"nan" clean-ups dropped rows (1761's field 9 / field 11 counts came back empty instead of 9,261,674
blanks). `ti/compat.legacy_strings()` restores pandas 2's string behaviour inside the cut's entry
points only (`ti_build.py`, `scripts/ti_parity.py`), and `tests/conftest.py` applies it to `test_ti_*`
modules only; nothing else in the repo is affected. Parity: bases 15/15 and portfolio 31/31 on 1761
(2026-10) and 1776 (2026-09).

A real load of 1761 from `Inputs/Txn Files` (2026-10-23) read 6 files where v5's run read 7: the
`[2026.10.01]` file is in v5's local copy but has not been landed into `Inputs/Txn Files/1761` yet
(`scripts/land_txn_files.py` is run by hand). A data-currency gap, not a porting one.

### 2026-10-23 — The Transaction Intelligence cut's reference dictionaries are in the repo

Summary: The competitor list, the financial-services patterns and the merchant categories that the
transaction analyses classify against now live with the code. No deck changes.

Copied unchanged from ARS v5 `0_Config/` into `build/ars_pipeline/ti/dictionaries/`. They name public
institutions and merchants, nothing about a client; a client's own competitor and self names come
from the client config (`ti/config.py`). `ti/dictionaries.folder()` is the folder v5's loaders take.
Test: `test_ti_dictionaries.py` (present, parse, carry the sections v5 reads, no client config keys).

### 2026-10-23 — The Transaction Intelligence cut reads the clients' transaction files

Summary: The Transaction Intelligence cut can now read a client's monthly debit-card transaction
files from Inputs/Txn Files, the twelve months up to the ODD's data month, the way James's v5
engine reads them. No deck changes.

v5's transaction loader, merchant key and transaction-side lenses are ported unchanged into
`build/ars_pipeline/ti/transaction_intelligence/` with v5's loader tests. The files stay zipped on
the share; `ti/txn_stage.py` copies the window's files ONCE into a local staging folder
(`%LOCALAPPDATA%/RPE/ti_cache`, or `TI_CACHE_DIR`), each dated with its zip entry's own date, so v5's
parquet cache keys are the same every build and the share is read once per new file. A file that
leaves the window leaves staging; the share copy is never touched. `ti_build.py` puts the rows and
lenses on the shared context, and a client with no transaction files is stated, not failed. The
parity check rebuilds the rows v5 read from v5's own parquet cache, so transaction figures are
compared on identical rows. Tests: `test_ti_txn_stage.py`, `test_ti_txn_loader_dedupe.py`,
`test_ti_txn_quote_swallow.py`, `test_ti_txn_wide_rows.py`, `test_ti_closed_account_lens.py`.

### 2026-10-23 — Ported v5 slides draw on RPE's slide anatomy

Summary: The Transaction Intelligence cut can now draw the slides ported from James's v5 engine
in the house style: RPE's colours, chart face, title, pill, logo and slide number, with a source
note on every slide. A v5 slide that would have been left out for missing data is shown with the
reason instead. No deck changes.

v5's chart renderers, headline writer and copy rules are ported into `build/ars_pipeline/ti/deck/`
(`charts`, `charts_txn`, `charts_story`, `headlines`, `polish`, `labels`, `txn_common`); the chart
palette now comes from `brand.py` (SLATE stands in for v5's steel, which `brand.STEEL` cannot
replace at 3:1 on white; the RAG red and green have no brand token and keep v5's values) and the
face from `rpe_env.use_font(brand.CHART_FONT)`. `ti/deck/helpers.py` re-implements the helper
bundle v5's builders call (`slide`, `chart`, `rail`, `table`, `kpi`, …) on RPE's grid: the title
stops before the period pill, the tile rail ends above the logo band. Every slide it makes gets a
Source note naming the client; a builder that declines becomes a slide saying "Not shown for this
client: <reason>" under its own title (CLAUDE.md: never drop slides automatically).
Test: `test_ti_deck_helpers.py` (0 FAIL from `validate_deck` in both lenses).

### 2026-10-23 — The monthly build can make the Transaction Intelligence cut (opt-in)

Summary: With RPE_TI=1, an ARS client's build also makes the Transaction Intelligence decks, one
per lens, into a ti/ folder beside the ARS deck. They are never delivered, never combined, and
cannot fail the ARS build. Without the flag nothing changes.

`scripts/build_month.build_client` runs `build/ars_pipeline/ti_build.py` after the ARS deck when
`RPE_TI=1`, passing `--ics` for a client on ICS in clients.md. It reads the ODD once, joins the
ICS lists, runs each chapter's compute on one shared context (`ti/context.py`, also the parity
check's), writes `ti_pack.json`, and builds a deck per lens. A lens with no accounts (an ICS
client whose lists match nothing) is stated in the log and the pack, never built empty; a chapter
whose compute fails is stated and the rest still build. The decks stay in `<stage>/<id>/ti/`:
`promote_month.deliverable()` reads only the stage folder's own files, and the step never adds
to the programs that are combined or delivered. With no chapter ported yet it builds nothing and
says so. `ars_launcher.STEPS` names the step. Test: `test_ti_build.py`.

### 2026-10-23 — Where the Transaction Intelligence cut overlaps the ARS deck is recorded

Summary: A new register lists every place the Transaction Intelligence cut overlaps a slide or
figure already in this repo, so nothing is replaced while the cut decision is open. No deck changes.

`docs/migration/DUPLICATES.md` (James Gilmore, 2026-10-22: "note where there are duplicate, we
can decide later what to cut"). Eleven rows to start: the eligible base (v5's curated codes vs
the ODD's Elig flag) and ten slides that overlap the opt-in James views or `spend_trend`; none
overlaps a default ARS slide. Each porting pull request adds the rows its own check finds.

### 2026-10-23 — Ported Transaction Intelligence figures are checked against v5's

Summary: A new script compares each analysis ported into the Transaction Intelligence cut with
the figures James's v5 engine produced for the same client and month. No deck changes.

`scripts/ti_parity.py <v5 run folder> --client <id> --config <v5 clients_config.json>` feeds
the frame v5 computed on (`enriched.parquet`) and the same client config to the ported code,
and compares every key it returns with v5's `metrics.json` / `txn_metrics.json`, nested values
included, with a float tolerance of 1e-9. Running on v5's own frame means a difference is a
porting defect, never a newer extract. `ti/parity.py` holds the compare and `REGISTRY`, which
each chapter's pull request extends. The account bases match on all 15 keys for 1100
and 1776 (2026-09 runs) and 1761 CapEd (2026-10). Read-only. Test: `test_ti_parity.py`.

### 2026-10-23 — The Transaction Intelligence cut finds its ARS and ICS lens groups

Summary: The Transaction Intelligence cut can now split a client's accounts into its two
lenses: responders, mailed non-responders and not mailed, and the ICS accounts found in the
ODD by direct mail and referral. Nothing in the ARS deck changes.

v5's account lenses (`ti/core/account_lenses.py`) and its ICS list join
(`ti/monthly_analysis/ics_sources.py`) are ported unchanged with their tests. `ti/lens.py`
finds the client's newest lists where RPE files them, `Inputs/ICS Direct Mail/<id>-…` and
`Inputs/ICS Referrals/<id>_…`, stages them for the join, and returns the lens groups; a lens
with no accounts raises with the sentence the deck states rather than rendering empty. On
1615 (2026-10-23) the direct-mail list matched 241 of 241 rows through the ODD's
own hash column; no referral list is on hand yet, so the referral channel is left out, not
shown as zero. The ICS lens groups in `ti/cut.py` are now v5's lens keys. Tests:
`test_ti_lens.py`, `test_ti_ics_sources.py`, `test_ti_declining_lens.py`.

### 2026-10-23 — The Transaction Intelligence cut reads the ODD the way v5 does

Summary: The new Transaction Intelligence cut can now read a client's ODD extract and build
its account bases. Nothing in the ARS deck changes, and no build calls it yet.

Five foundation modules of James Gilmore's ARS v5 engine are ported unchanged into
`build/ars_pipeline/ti/core/` (periods, the ODD transform, the account bases, the per-account
facts), with v5's facts tests. `ti/odd.py` reads `Inputs/ODDD/<id>_ODDD.zip` through
`rpe_env.extract_odd_csv` and detects the header row as v5 does. `ti/config.py` supplies the
client config the analyses read: a v5-shaped file when one is supplied, else derived from
`ars_code_tables.json`, and the build says which. The two disagree: 1615 has
22,103 eligible accounts on v5's curated codes and 20,652 on the code tables' active and
actively offered flags (same extract, 2026-10-23). `ti/PORTING.md` records the porting rules.
Tests: `test_ti_odd.py`, `test_ti_config.py`, `test_ti_facts.py`.

### 2026-10-23 — The Transaction Intelligence cut has a deck shell (not wired into any build)

Summary: A new, separate deck is started for the analyses being moved over from James's ARS
engine — transaction intelligence, competition, attrition and deposits — in an ARS lens and an
ICS lens. This change adds only the empty shell and its builder; no build calls it and no
existing deck changes.

James Gilmore (2026-10-22): migrate the ARS v5 analytics one script per branch, "make sure not
to overwrite any of the aaron analysis, note where there are duplicate, we can decide later what
to cut", with "the ars and ics lenses as a separate cut". So the cut lives apart from the ARS
deck: its own package (`build/ars_pipeline/ti/`) and builder (`build_ti_gen.py`), started from
the ARS template shell, whose cover, Summit, agenda, Questions and Contact slides are found by
meaning as the CashPlease builder finds them, and every other shell slide stripped. The file
name is `<id>-<yyyy.mm>-TI-<ARS|ICS>-<Client> Transaction Intelligence.pptx`; "TI" is not a
program tag, so `promote_month` can never read it as an ARS deck, supersede one with it or
archive one for it. The chapter list is empty: the builder refuses to make a deck until the
first chapter lands. Every content slide's notes go through `ti.frame.notes`, which refuses a
note with no Source line. Test: `tests/test_ti_shell.py` (file name, shell shape, both months,
0 FAIL from `validate_deck` on a stub chapter in both lenses).

### 2026-10-20 — The clients' transaction files are collected from the CSM ODDD folders

Summary: A new script, land_txn_files.py, copies each client's monthly debit-card transaction file
out of the ODD extracts in every CSM's ODDD folder into Inputs/Txn Files, one zip per file, skipping
what is already there. September's and October's files were landed with it. No deck changes.

James Gilmore, issue #23 (2026-10-19): "TXN files are currently being delivered in the monthly ODDD
zips per CSM" — he asked for them to be grabbed automatically. Aaron (2026-10-20): "The zip files
of debit card transactions should be in the folders with each CSM's ODDD. Collect those and move
them to the reporting input folder." The data team ships the transaction file inside `<id>_ODDD.zip`
beside the ODD member (a few land unzipped in a `<id>_ODDD/` folder), and `Inputs/Txn Files/` had
been filled by hand through September. The script reads every member that is not the ODD member
(`watch_sources._odd_members`, the readers' rule), checks the export's banner line — 1121's
September extract carried "Monthly Account Data - Master File", which is not a transaction file and
is reported instead — and lands each as `<member name>.zip` in the form `zip_txn_files.py` keeps,
verified and written through a `.part`. The extracts on the share are the data team's originals and
are never changed. It is not in the 08:00 watch: a month's files run to about 10 GB and the task has
a 50-minute limit. The old `Inputs/Weekly Summaries/` cleanup the day before is unrelated.

### 2026-10-20 — Sheila's Feedback tab wraps each report

Summary: On the Feedback tab a report's title and text now wrap inside the table instead of
running off the right edge of the page. Nothing else changed.

"Feedback runs off the page. Make the rows wrap text to keep it clean." (Aaron, 2026-10-20). The
table reused the Lift Matrix table's style, whose cells are right-aligned and never wrap because
they hold figures; the Feedback table now has its own rule (`table.lm.rep`): left-aligned,
wrapping, top-aligned, the What column taking most of the width, and only the issue number,
state and date kept on one line.

### 2026-10-19 — Bradford's weeklies land with their program; the Weekly Summaries folder is gone

Summary: The MRPC Enrollment Summary weekly now lands in Inputs/MRPC Analyses beside the MRPCPM
analyses, and the CashPlease Summary weekly stays in Inputs/CashPlease. Nothing lands in
Inputs/Weekly Summaries any more and the folder has been removed. No figure changes.

Aaron, 2026-10-19: "Let's clean up the landing locations for the summaries from Bradford. We have a
weekly summaries folder and a cashplease folder and an MRPC analysis folder. Let's put them in the CP
and MRPC folders, not in the 'weekly summaries' folder." The CashPlease weekly had moved on
2026-09-16; the MRPC weekly was the last thing in the folder. `rpe_env.INPUT_KIND_DIRS["weekly"]`
now names `MRPC Analyses`, so two kinds share one folder; `rpe_env._scanned_dirnames` lists each
folder once for `report_dirs()` and the copier's `_report_dirs`, so no reader sees a file twice.
The two weeklies on disk were moved (one was already there, byte-identical) and the empty folder
removed. Readers never named the folder — `mrpc_weekly` and `build_cashplease` glob
`report_dirs()` — so no reader changed.

### 2026-10-13 — A month that collapses in the middle of an extract is left out, not read as complete

Summary: A month whose NSF/OD (or swipes or spend) collapses and then comes back is now left out of
every comparison, the same way an unfinished trailing month already was. Client 1539's August 2026
NSF/OD (390 items against about 19,000) passed as complete once September was loaded, because the
check only looked at the newest months. It is now named in the slide notes and skipped by the
NSF/OD year-to-date tile (which reads n/a), the swipe-tier window, before/after, the Lift Matrix
value window and the Average Ticket window.

`month_complete.assess(..., interior=True)` and `odd_completeness` (which now sums every month, not
the last eight) report `interior` gaps: a month below half the median of the baseline months before
it, in a run of at most two, followed by a month back at or above that share. A fall that holds
(three months or more, or no recovery) is a real change and is left alone. Callers read
`usable_months(months, result)`, the complete prefix minus the gaps; `excluded_sentence` and
`excluded_months` name interior months too. Evidence: the 40 ODD extracts on hand carried six
recovering NSF/OD gaps (1529 Jan26, 1539 Aug26, 1615 Jul24, 1637 Oct-Nov25, 1748 Nov24, 1800
Dec25); the one interior spend fall that did not recover (1200 Jul24) is not flagged. Callers
changed: `metrics_gen`, `ticket_calc`, `responder_activity`, `james_views`, `lift_values`. The
swipe-tier caption names a gap inside its three months ("Jun-Sep 2026 (Aug left out)").
Tests: `tests/test_month_complete.py`, nine cases on client 1539's real series.

### 2026-10-13 — The workbook-only ICS shape counts referrals, and the deck carries the workbook's ROI

Summary: An ICS deck built from the workbook alone now shows the ordinary referral slides — The
Power of Referrals, Referral Trend, Results by Branch, with the Charts goals — because the
workbook's "Accounts Opened via Invitation Checking System" row counts referrals. Every ICS deck
built from a workbook now carries the workbook's own ROI and Present Value instead of a
recalculation. 1195 reads 7.17 to 1 and $6.81M, as its workbook does.

Cindy's review of client 1195's first deck. The shape shipped earlier today worded its three count
slides "accounts opened via ICS, not referrals", on the premise that the row was a different
measure from a referral count (on 1776 it runs above the referral detail export, 2,575 vs 2,280).
Aaron: "The monthly detail tab in the workbook is counting referrals in the Accounts Opened via
Invitation Checking System row"; "That'll sum to Accounts Opened via Invitation Checking System on
Value of an ICS account" (it does: 3,877). So `ics_local_sheet.read_workbook_openings` builds the
referral block as `referral_sections` does — monthly goal, previous month against goal, branch
goals ×12 from the Charts Goals tab (now also read when its column is "Goal" beside ramp columns,
as 1195's is), names from the Goals tab then the branch-name dataset — the second vocabulary in
`build_ics_gen._WORDS` and `meta.count_basis` are gone, and the notes name the workbook row. The
1776 difference is between two referral counts and is a question for the data team, as is
Cindy's "data doesn't match VIP" on the count slides. "Carry the workbook's ROI figures" (Aaron):
`ics_workbook_extract` now reads the Value tab's "Present Value of New ICS Accounts @ 3%" and
"Present Value Per Account"; Performance of ICS Accounts and ICS Financial Summary show the
workbook's ROI and Present Value, the bullets say "Workbook present value at 3% over N years", and
the notes say so. The 2026-07-13 recalculation runs only for a sheet with no Present Value (the VIP
pulls carry none) and the notes then say it was recalculated. "Add the full monthly detail to an
ICS appendix" (Aaron): `ics_workbook_extract` now also emits `monthly_detail_full`, every cohort
column of the tab with the expense and profit-to-date rows, and `build_ics_gen` renders it as
"Appendix: Monthly Detail (k of n)" — ten cohorts a page at 12 pt (exempt from the 16 pt floor
like Program Results by Month Opened), placed after the education slides and before Questions &
Discussion so `assemble_combined` keeps the pages inside the ICS section; the notes carry the
program-to-date sums across all cohorts. A sheet without the block (a VIP pull not re-extracted)
gets no appendix. Client 1195's 46 cohorts make five pages.

### 2026-10-15 — Sheila's ARS dot is readable in dark mode

Summary: In Sheila's list, the ARS program dot now shows as steel blue when the page is in dark
mode, instead of brand navy that disappeared into the dark background. Light mode is unchanged.

"The ARS dot is too hard to see in dark mode" (Aaron, 2026-10-15). The dot took `--navy` in both
themes; it now takes `--dot-ars`, navy on the light ground and `#8FB4DA` on the dark one, the
blue the Sent chip already uses there. The header, buttons and the other three dots are as they were.

### 2026-10-15 — ICS for every client with a direct mail list: 36 clients added

Summary: Every client with a 2026.10 direct mail list is now an ICS client in Sheila: 17 ARS
clients gain an ICS section and 19 clients join as ICS only, 1657 among them.
Those with a current ICS workbook build the workbook-only ICS section with the Direct Mail slide;
the rest build no ICS section until a current workbook or a referral source lands, and Sheila
says which.

"List any client with a new direct mail list as having ICS" (Aaron, 2026-10-15). `clients.md`:
ICS = "yes (direct mail list, 2026-10-15; no VIP sheet)" and the deck tag gains ICS on 1217, 1487,
1542, 1615, 1637, 1652, 1673, 1680, 1745, 1746, 1759, 1761, 1765, 1766, 1780, 1799 and 1800; 1657's
row reads ICS; 1002, 1514, 1555, 1710, 1731, 1736, 1743, 1764, 1774, 1782, 1796, 1806, 1808, 1811,
1816, 1817, 1826 and 1835 join the ICS-only table with their CSM. The roster now carries 51 ICS
clients. Workbook-only builds are on offer for 1542, 1680, 1746, 1759, 1800, 1710, 1808, 1816 and
1826, which have 2026.10 workbooks; none of the 36 has a VIP sheet or referral export.

### 2026-10-15 — client 1632's and client 1738's sheets re-extracted from their 2026.10 workbooks; the extractor keeps a sheet's mystery-shop block

Summary: 1632 and 1738 now carry their October ICS workbooks' figures,
so their next decks show the full ICS section with the current workbook. The quarterly extractor
no longer writes its mystery-shop placeholder over a sheet.

"Run the file check again. We've added a folder for ICS Direct Mail with files for all clients
with direct mail, and we've added a lot of ICS workbooks" (Aaron, 2026-10-15). A VIP client's
sheet takes its workbook sections from `ics_workbook_extract --write`, which is run by hand, so a
new workbook on disk changes nothing until it is run: 1632's sheet carried its 2026.07 workbook
and 1738's none while 2026.10 workbooks sat in Inputs. Both were re-extracted (backups in
`Build Artifacts/vip_backups/`): twelve cohorts, the workbook's present value, the program-to-date
benchmark, `monthly_detail_full` and `meta.workbook_month` (September 2026), referrals and direct
mail untouched. The write put the extractor's `{"include": false, "_status": "skip"}` mystery-shop
stub onto 1738's sheet, which had no block; it was removed, and `main` now drops the stub before
writing so a real block from a VIP pull can never be overwritten. All 44 direct-mail files parse;
the readers find each by client id.

### 2026-10-15 — The source watchdog fires once a day, at 08:10, or by hand

Summary: The "RPE Source Watch Watchdog" task runs once each morning, ten minutes after the
08:00 source check, instead of every half hour until noon. Any later check is started by hand.

"The source watchdog is running too often. I want this running only at 8am or manually"
(Aaron, 2026-10-15). Since 2026-09-21 it fired at 08:20 and every 30 minutes for four hours; this
morning the 08:00 run came off the VPN with exit 2 and the watchdog logged "needs a human look"
every half hour until 13:38. `register_watchdog_task.ps1` now defaults to `-Time 08:10` and
`-RepeatHours 0` and the task was re-registered; `-RepeatHours 4` restores the old window.
Ten minutes after the main fire is enough for a healthy run to finish and for a suspended one to
pass the four-minute age the watchdog judges by. `tests/test_watch_sources.py` pins the defaults.

### 2026-10-15 — The spend YoY tile falls back to a like-for-like window

Summary: On Overall Debit Swipes & Spend, a client whose workbook spend series does not reach
back to January of the prior year no longer shows n/a. The tile reads "Spend YoY, like for
like" and compares the months of this year to date that the prior year also carries, with the
caption naming them ("Feb–Sep 25 → Feb–Sep 26"). A full January-to-date pair is still used first.

"For client 1537 how do we have NSF YoY but not Debit card spend?" (Aaron, 2026-10-15). The NSF/OD
tile reads the ODD extract, which carries every month from July 2023; the spend tile reads the
workbook's Key Trends, which for client 1537 start in February 2025, so Jan–Sep 25 had no January and
the rule of 2026-10-12 (every month of both windows complete, else n/a) left the tile empty while
the opt-in Debit Spend per Cardholder slide beside it already compared Feb–Sep like for like.
`build_ars_gen._spend_like_for_like` takes the longest run of months ending at the last complete
month that both years carry, at least three, sums each year over it, and the notes say which
window was used and why; fewer than three matching months still reads n/a. Same rule as
`spend_trend` (2026-10-12).

### 2026-10-15 — The two before/after chart pairs run the full slide width

Summary: On Responder Activity: Before vs After (Mean) and Before vs After by Offer, the pair
of charts now spans the slide instead of sitting narrow in the middle.

"Both charts could be wider on this slide" and "and this one" (Aaron, 2026-10-15, client 1537).
The picture box was already 11.3in wide; the empty space was inside the image — `charts_gen`
drew both pairs at a 2639x1003 canvas with a legend above the panels and letterboxed the tight
crop into it, so the panels filled about two thirds of the box. `DIM` image10 / image31 are now
3240x1003 and the figures 3.8in tall at that aspect, so the tight crop comes out near the canvas
aspect and the panels fill its width; `slide_geometry` gives both titles the full 12.3in,
centered, top 2.0in, height from the image's own aspect and at most 4.0in, so nothing stretches
and the box ends above the caption. The ARS shell carries the rule (its placeholder image is
squarer, so it sits at 10.52 x 4.0) and the layout baseline was re-snapshotted for those two
slides. `tests/test_slide_geometry.py` pins the rule.

### 2026-10-15 — A prior-period ICS workbook is stamped with its data month, and client 1537's onsite deck

Summary: When an ICS deck is built with a workbook older than its period (the opt-in
`ICS_ALLOW_STALE_WORKBOOK` override), the workbook slides now carry the workbook's data month
("PTD · August 2026" for a September workbook) rather than the workbook's file period. Client 1537
Bank's 2026.10 deck was rebuilt that way for the 2026-10-16 onsite review, with the September
ICS workbook re-extracted so it carries today's fixes.

"I need a deck using the October ARS workbook and the September ICS workbook with the fixes
we've built since September was produced" (Aaron, 2026-10-15). `ics_workbook_extract` now reads
the Monthly Detail banner ("August 2026 Data") into `meta.workbook_month` on `--write`, and
`build_ics_gen`'s override prefers it to `_period_label(workbook period)`, which would have
stamped August's figures "September 2026". Client 1537' VIP sheet was re-extracted from its 2026.09
workbook (a backup is in `Build Artifacts/vip_backups/`): twelve cohorts, the workbook's present
value, the program-to-date benchmark and the full Monthly Detail, referrals untouched. The deck
was built through the launcher with the override and `RPE_SPEND_SLIDES=1`, as the 2026-10-12
deck was, at 0 FAIL, and is in Outputs; the 2026-10-12 deck went to the archive.

### 2026-10-15 — The archive lives inside each CSM's Outputs folder

Summary: Superseded decks now go to `_Archive` inside your own Outputs folder
(`Outputs\<CSM>\_Archive\<id> <client>\`), with the review folder for older copies beside it,
instead of a shared `Outputs\_Archive\` at the root. Existing archived decks were moved there.

"Move the Archive under each CSM's folder in outputs rather than in the root Outputs folder"
(Aaron, 2026-10-15). `promote_month.client_folder` resolves `Outputs/<CSM>/_Archive/<id> <client>`
(`csm_archive`), reusing an existing folder there first, else one still under the root archive
(an older copy of the code could leave one), so a client is never split across two places;
`review_root` puts `_older decks - delete after review` beside the client's archive, and
`tidy_client_archive` mirrors that layout. `rpe_env.output_decks` never entered a CSM folder's
subfolders, so a CSM's `_Archive/` is not read as delivered decks, and the root name stays in
`_OUTPUT_SKIP_DIRS` for any leftover. The 2026-09-15 layout (`Outputs/_Archive/<CSM>/`) was
moved on the share: 54 client folders and 117 files under the CSM folders, plus 23 client folders
and 70 files of the review folder, by rename, nothing copied or deleted. `tests/test_promote_month.py`,
`tests/test_archive_dirname.py` and `tests/test_ars_launcher.py` pin the new layout and the
leftover-folder reuse. The user guide and the workflow page name the new path.

### 2026-10-13 — ICS revenue tiles are program to date, the cohort window is twelve, both expense lines are named, Comparisons is program to date

Summary: On every ICS deck with a workbook section, the Interchange, NSF/OD & Other, Spread and
profit-contribution tiles now show program-to-date totals across every cohort; the cohort charts
and the Program Results by Month Opened table show the newest twelve cohorts and say so; the
Financial Summary reads "Referral Fees to Date" and "Acquisition Cost"; and Comparisons uses the
workbook's Program to Date row.

The rest of Cindy's review of 1195, decided with Aaron step by step (2026-10-13). (1) "This
is YTD data - labeled as PTD. PTD is $573,936.31": the tiles summed `monthly_detail`, the newest
nine cohorts ($11,044), beside an all-cohort account count — and 1776's September deck
shipped the same way ($26,570 "Interchange PTD" beside 2,575 accounts and a $328,420 profit
contribution). `build_ics_gen` now reads the tiles from the sheet's revenue components
(`revenue.components`, every cohort; `revenue.total` for profit contribution) and names the window
on every chart subtitle ("newest 12 cohorts (Oct'25 – Sep'26); tile: program to date"); the
per-account figures use program-to-date revenue over all-cohort account-months when the sheet
carries `monthly_detail_full`, else the window's own sums, numerator and denominator always the
same scope, stated in the notes. (2) "I don't understand why you are picking the youngest
accounts": `ics_workbook_extract` keeps the newest TWELVE cohorts (nine until now), and the table
drops to 11 pt for them; its constant "$4.08 amortized per account per month" row — not a workbook
figure — is replaced by the workbook's own Total Expense (referral fee) row, and the amortization
caption is gone. (3) "Doesn't match workbook" on the Financial Summary: "Amortized Program
Expense" $364,433 was the workbook's Total Expense row (referral fees) and "Billed Expense"
$949,865 is $245 × 3,877 accounts, which the workbook does not carry and Net Profit does not
deduct; both stay, as "Referral Fees to Date" and "Acquisition Cost", with the caption saying the
latter is not deducted. (4) "YTD ONLY" on Comparisons: the extractor now reads the Program to Date
row of Life of Account Data for the openings share and the close rate ("Program-to-date
everywhere" — reversing the 2026-09-01 choice of Last 12 Months), the label reads "Close Rate",
the footnote names the window, and the notes say the Velocity close-rate average is a 12-month
benchmark; a workbook without the row falls back to Last 12 Months and `benchmark.window` says so.
Lifetime Value on that slide stays annual profit × life (undiscounted, the Velocity average's
basis), not the workbook's discounted present value per account, which the ROI change had let in.
A VIP sheet extracted before today keeps nine cohorts, no expense row and the 12-month window
until the quarterly step re-runs. `tests/test_ics_local_sheet.py` pins each.

### 2026-10-13 — An ODD extract the share refuses as a zip is landed as its ODD member alone

Summary: 1815's October ODD extract is now in Inputs. The share had been silently
deleting the zipped extract because of the monthly transaction file packed beside the ODD, so the
morning copy failed three times while Inputs kept September's. The copier now re-lands such an
extract as a zip of the ODD member alone, which every deck reads, and says so in the report.

Found by the hand run Aaron asked for ("Run the file check"): `1815_ODDD.zip FAILED: size mismatch
after copy (13838993 vs 13410387)` on 2026-10-07, -08 and -13. Probing the share: a `.part` file,
a plain zip and both raw CSVs survive; a zip holding the ODD CSV alone survives; the full extract
zip vanishes the instant it is written, under any name (`shutil.copy2` returns, the file is gone),
so `os.replace` failed, the fallback write left the old file, and the size check reported the old
size. `1147`'s zip, with a transaction member of a different kind, is held — the refusal is by
content. `watch_sources._land_odd_member_only` writes the ODD member(s) (the readers' own rule:
`-ODD` / `_V2_` in the name) into a new zip with their original entries, so the pull stamp
`deck_status.odd_stamp_period` reads is unchanged; the record carries `reduced` and the report line
reads "ODD member only (2.5 MB): the share refused the full zip; left out `…monthlytrans.csv`". A
workbook mismatch is never reduced, and an extract with nothing to leave out still fails. The
transaction member feeds only the opt-in "How the Money Moves" James view. The reduced copy's write
time is newer than the source, so the next morning's "differs" is left alone by the changed-on-purpose
guard rather than retried daily. 1815's October extract was landed this way by hand at 15:05;
`tests/test_watch_sources.py` pins the reduction, the report line and the two cases that still fail.

### 2026-10-13 — ICS from the workbook alone: a workbook-only shape, counted as accounts opened

Summary: An ICS client with the period's ICS workbook but no VIP sheet and no referral detail
file now gets a deck. Its three count slides show accounts opened via the Invitation Checking
System, from the workbook, and every title, label, caption and note says accounts opened, not
referrals. 1195 is the first.

"Add a workbook-only ICS shape that draws the opening counts from Monthly Detail and the branch
tab, labelled as accounts opened" (Aaron, 2026-10-13). The two counts differ: on 1776,
the one client with both on file, the workbook's accounts opened run above the referral file every
month (Aug 26: 128 vs 124; program to date 2,575 vs 2,280), so a workbook figure is never put on a
slide titled referrals. `ics_local_sheet.available` returns the shape `workbook-only` when the
workbook is for the deck's period and nothing else is on file (an older workbook alone still builds
nothing); `read_workbook_openings` fills the count block from the "Accounts Opened via Invitation
Checking System" row (program to date from the Cumulative row, with a flag when it disagrees with
the monthly sum) and the "Invitation Checking DDA Openings by Branch" table's Year to Date column,
with branch names from the Charts Goals tab, else the branch-name dataset, else the number; the
block carries `count_basis` = `accounts_opened` and `meta.count_basis` with it. Completeness goes
through `month_complete.assess` as of the tab's "Report Generated" stamp: an incomplete last month
is charted hatched and left out of the previous-month and peak figures, stated in a flag. Goals are
not shown: the Charts goals are referral goals. `build_ics_gen._WORDS` holds the wording for both
bases — "Accounts Opened via Invitation Checking", "Accounts Opened by Month – Last N Months",
"Accounts Opened by Branch – Year to Date", "Opened Program-to-Date", "Opened YTD", the divider's
"ICS accounts opened, program to date", the agenda rows, the chart legend "Accounts opened via ICS"
— and the pills carry the workbook's month ("PTD · September 2026"). The selection line and the
trend caption step down to a shorter wording until they fit their boxes, measured with textfit.
The slide face says what IS counted; "not referral counts" is said in the notes, not on the slide
("we need to remove the word 'Not referrals' from Accounts Opened via Invitation checking", Aaron,
2026-10-13).
The workbook sections ride along as on a full build. `build_month` logs the shape and the workbook
instead of a referral file. The Charts Goals tab is now found with its name stripped (1195's is
" Goals"). `tests/test_ics_local_sheet.py` pins the shape, the counts, the branch table, the
fallbacks, the incomplete month, the deck wording and the build_month log line.

### 2026-10-13 — 1195 joins the roster as ICS only (Jordan Berkowitz)

Summary: Client 1195 now appears in Sheila's list as an ICS client. Its 2026.10 ICS workbook and
Charts workbook are on file, but there is no VIP ICS sheet and no referral detail file yet, so the
deck does not build until one lands.

`clients.md` ICS-only table (Aaron: "1195 should be added for Jordan. They have ILS and ICS";
"Client 1195 is listed as client 1195"). ILS has no monthly deck. No ARS, per the Velocity export and Aaron's
2026-09-15 confirmation.

### 2026-10-13 — The watchdog no longer counts "no stuck process" as one blank process

Summary: The morning watchdog's log line for a stuck source-watch process carries its PID, parent,
age, CPU and handle count again, and an attempt whose retry is running fine is no longer logged as
"found 1 stuck process(es)" or fired a second time.

`scripts/watch_task_watchdog.ps1` returned its stuck processes as `,$stuck` so a single one kept
its `.Count` (2026-10-07), and every caller wrapped the call in `@()`. In Windows PowerShell 5.1 the
two together wrap the result twice: no process at all came back as one element, an empty array, so
on 2026-10-08 and 2026-10-12 attempts 2 and 3 logged "found 1 stuck process(es)" followed by
"PID  (parent ): age s, CPU , handles  --" with every field blank, killed nothing, and started the
task again while the retry it had just started was running. `Find-StuckWatchProcesses` now writes
each process to the pipeline as its own object and the callers keep their `@()`, which counts right
for none, one and several; `Kill-StuckRoots` builds its PID set the same way. "fix the watchdog log
bug too" (Aaron, 2026-10-13). `tests/test_watchdog_single_process.py` now calls the function the
way the script does and pins the empty case, the per-process fields, the logged line and the
root-only kill.

### 2026-10-13 — Three more list chips: Checking…, built today, and Sent for Aaron's clients

Summary: Sheila's list now says "Checking…" for a client whose checks have not run yet this
cycle, adds "· built 07:40" to the In Outputs chip on the day the launcher put the deck there, and
shows "Sent <date>" on Aaron's clients once a send is recorded.

"I like each of those status ideas" (Aaron, 2026-10-13). Checking… comes from the same stored
status as Ready and Blocked (none yet, or none for this cycle); the build time is the launcher's
own result record, or the job this server just ran; the Sent chip stays on Aaron's clients only,
because only Aaron records sends and the other CSMs have nowhere to mark theirs (2026-09-15).

### 2026-10-13 — Sheila's list: four dots per client, dividers, and a Blocked chip

Summary: Each client in CSM Sheila's list now shows four dots in a fixed order (ARS, ICS, MRPC,
CashPlease) in a right-hand column, filled when the program is in their deck, with a legend at the
top and hairline dividers between rows. A client whose checks stop shows a red "Blocked · <what>"
chip beside Ready, Building, Queued, Error and In Outputs.

The pills added earlier the same day wrapped under some names and sat beside others, because a
client's pills ran from two to six; Aaron chose dots in their own column ("go with B") so every row
has one shape and the column grows with the window. The client's other Velocity products left the
list; they stay on the client page. "We could add more status options": the Blocked chip comes from
the same stored status as Ready, naming the first stop's subject (`stop_label`: ODD extract, ARS
workbook, DCO, Lift Matrix, no data, product list, clients.md). `tests/test_ars_launcher_web.py`
pins it.

### 2026-10-13 — An ODD extract landed by hand vouches for itself by its own pull stamp

Summary: An ODD extract a CSM copies straight into Inputs (one that never crossed the share) now
counts as current when the member file's own pull stamp names this cycle, instead of reading as
"previous month" until the share holds a copy.

1509's October extract came by email and Aaron copied it into `Inputs/ODDD/` on
2026-10-13; Sheila still said "ODD extract: previous month; no 2026.10 extract at source" ("I just
copied their ODD to the ODD inputs folder before hitting check again. I think something isn't
working"). The share had no copy and the watch no record, so nothing vouched for the file — but the
file itself does: the data team stamps the member "(MMDDYY_HHMMSS)", and a pull in October is the
2026.10 cycle. `deck_status.odd_stamp_period` reads that stamp from the zip's central directory;
`requirements` reports the copy PRESENT when it matches the cycle, STALE and naming the stamp's
month when it does not, and the old "previous month" when there is no stamp. The share, the watch's
record and now the stamp are the three things that can vouch; a file none of them vouches for is
still stale. `tests/test_deck_status.py` pins it.

### 2026-10-13 — Sheila builds every client's deck, not only the ARS ones

Summary: CSM Sheila and the launcher now list and build clients with no ARS: ICS only, MRPC only,
the standalone CashPlease module, and any mix of ICS, MRPC and CashPlease (ICS-CP, ICS-MRPC,
ICS-MRPC-CP). Such a client gets one button, named for the programs whose data is on hand, and
is checked on each program's own data rather than the ARS rules.

"Bring CP only, ICS only, and MRPC only decks into Sheila, also any combination of those" (Aaron,
2026-10-13). Until now the list held the clients.md ARS clients only and the launcher stopped anyone
else at "Not an ARS client". `ars_launcher.client_entry` gives a standalone CashPlease client (on
the CashPlease roster alone) an entry of its own with `["CP"]`; `rule_checks` checks a non-ARS
client's product list against the programs its deck covers and skips the ARS-only rules (ODD
extract, workbook, DCO, Lift Matrix, Aaron's combined-deck stop); `build_programs` takes every
program with data; `cashplease_availability(standalone=True)` admits a module client's weekly. The
deck goes to `Outputs/<CSM>/` like any other, superseding any other mix for the period
(`decks_in_outputs` and the supersede step now match every program, not `ARS*`). Sheila's list
reads the whole roster plus the module clients; `builds_on_offer` names the one button. The Lift
Matrix tab is unchanged (ARS only). `tests/test_ars_launcher.py` and `tests/test_ars_launcher_web.py`
pin it.

### 2026-10-13 — Sheila's client list shows which products each deck covers

Summary: Each client in CSM Sheila's list now carries small pills after the name: the programs
their deck covers (ARS, ICS, MRPC, CP) filled in, and the rest of their Velocity products (ILS,
Reg E, AE, and so on) outlined, so a CSM can see at a glance what the deck will and will not report.

"I feel like we should ID which products are covered for each client. Maybe add little pills after
the client name in the list" (Aaron, 2026-10-13). `ars_launcher_web.covered_programs` reads
clients.md's programs (ICS-REFERRALS is ICS) and adds CP when the CashPlease roster ships the
slides as a section; the other products come from the Client CSM List's product column. It is
computed with the list, never against the share. `tests/test_ars_launcher_web.py` pins it.

### 2026-10-13 — The issue pages take a file's kind from its name, not the folder it sits in

Summary: The ODD and Workbook Issues page, the CSM Data Gaps page and Sheila's Data Issues tab no
longer count a DCO or an MRPCPM analysis dropped into the ARS Workbooks folder as an ARS workbook.

Client 1539's and client 1509's October DCOs (and client 1539's MRPCPM analysis) were copied into
`Inputs/ARS Workbooks/` by hand on the morning of 2026-10-13; `gaps_matrix.kind_files` globbed
`<id>-*` in the kind folder and took the DCO for an October workbook, so both clients' real "no
2026.10 ARS workbook" blocker vanished from the refreshed pages. `common.KIND_TOKEN` /
`kind_matches` now require the name's own token (`-DCO`, `-Workbook`, `MRPCPM`, `Invitation
Checking`), whatever folder a file is in. The launcher and the delivery dashboard already matched
`*Workbook*` and were not fooled. `tests/test_issue_pages.py` pins it.

### 2026-10-13 — An ODD extract the watch copied for this period stays current after the share file goes

Summary: Sheila and the delivery dashboard no longer call a client's ODD extract "previous
month" when the share no longer holds the file the 08:00 watch copied for this period. The
watch's own landing record now vouches for the copy when the size matches.

1539's 2026.10 extract landed in Aaron's folder on 2026-10-06, the watch copied it,
and by 2026-10-13 the file was gone from the share; Sheila read the copy (the same 65,794,434
bytes) as "previous month (2026-10-06); no 2026.10 extract at source" and stopped the build
(Aaron, 2026-10-13: "I think the file checker in Sheila isn't checking the share, because
Client 1539 has those files"). It was checking the share; the share had changed. `deck_status.watch_landing`
reads `source_watch.json` for an ODDD record of that client and period, and `requirements`
reports the copy PRESENT with "the 2026.10 extract the watch copied on 2026-10-06, since removed
from the share" when the sizes agree. A record of a different file, a damaged inventory or no
inventory vouches for nothing, so the stale rule is otherwise unchanged. `tests/test_deck_status.py`
pins it. The ARS workbook stop was right: no 2026.10 client 1539 workbook has landed.

### 2026-10-12 — CashPlease rides on every Sheila deck of a client who ships it as a section

Summary: A client whose CashPlease slides ship inside their Executive Review now gets them on
the plain build too, not only the combined one. In CSM Sheila the first button reads "Build
ARS + CP" for those clients and the deck is tagged ARS-CP; the checks list says "CashPlease: in
the deck" or why it was left out.

"Add the CashPlease slides into Sheila decks" (Aaron, 2026-10-12). Until now CashPlease joined a
launcher build only with `--combined`, so a CSM who chose "ARS only" for 1192, 1681 First
Financial or any other ARS-CP client shipped a deck with no CashPlease section, and nothing on
the page said so. `ars_launcher.build_programs` is the one place a build's program list is made:
ARS, plus CP when `cashplease_availability` says the roster ships it as a section and the weekly
is in Inputs, plus ICS and MRPC when the build is combined. A plain build with two sections is
assembled and package-checked like a combined one. `tests/test_ars_launcher.py` pins it.

### 2026-10-12 — Debit spend per cardholder: two opt-in slides with a like-for-like comparison

Summary: Two new ARS slides, "Debit Spend per Cardholder" and "Cards in Use and Spend per Card",
follow Overall Debit Swipes & Spend when a build asks for them (`RPE_SPEND_SLIDES=1`). They
compare the months of this year to date that the prior year also carries, so a client whose series
is too short for the YTD tile still gets a true year-on-year read.

Aaron, 2026-10-12: "Let's look at the debit card spend trend for client 1537. The YoY says we don't
have enough data. How are they trending on spend per cardholder? how are they trending on spend per
eligible account? Is there a good story we can tell there?" and then "add the new debit card spend
slides to the client 1537 deck. We may include those permanently."

Client 1537's workbook series starts in February 2025, so the Jan–Sep windows cannot be matched
and the Spend YTD YoY tile reads n/a — correctly. `spend_trend.windows` finds the months both years
share (Feb–Sep for client 1537; Jan–Sep for a full series; nothing, stated, for a series with no
prior-year month) and `spend_trend.compare` averages each window. Slide 1 is the workbook's monthly
spend over accounts with a card — the figure to quote (Client 1537: $1,690 to $1,832 a month, +8.4%, on a
flat card base). Slide 2 reads the ODD's per-account monthly Sig $ + PIN $ for the shape: cards in
use (+10.6% for client 1537), spend per card in use (+4.8%) and spend per ARS-eligible account open in the
month (+4.9%). The ODD is today's book, so earlier months are understated and the notes say so.
Wording follows the +/-2% band; every number on both slides comes from `spend_trend`, with the
month-by-month table in the notes. `tests/test_spend_trend.py` pins the windows, the averages, the
wording, the ODD reader on a six-account fixture, and the slides' placement and notes. Opt-in only:
the monthly build and the golden deck are unchanged until the default is flipped.

### 2026-10-12 — build_month builds a CashPlease section for the clients whose roster row says so

Summary: The monthly driver now adds the CashPlease slides to a client's deck when the CashPlease
roster says they ship as a section (Client 1632 and client 1734 as ICS-CP, client 1539 as ARS-ICS-MRPC-CP),
instead of building the deck without them.

Found while building the standalone decks (Aaron, 2026-10-12): 1632 and 1734 came
out as plain ICS decks. `read_roster` read the Active, MRPC-only and ICS-only tables and nothing read
the CashPlease roster's "Ships as" column, so `build_cashplease_section` was never reached for
anyone; only the launcher (through `cashplease_availability`) ever added a CashPlease section. The
roster reader now appends CP for a client whose CashPlease row is built and ships "as a section"; a
CashPlease row for a client not otherwise on the roster is a standalone module and is left to
`build_cashplease.py`. `tests/test_build_month.py` pins 1632, 1734, 1539 and 1542's program shapes,
the ICS-CP deck tag, and that a standalone client (1131) is not added.

### 2026-10-12 — Sheila's change log names its release instead of saying "Unreleased"

Summary: The change log page in CSM Sheila now starts with the release it belongs to — the stamp
from RELEASE.txt — instead of a heading that read "Unreleased" over changes that were long since
released.

Aaron, 2026-10-12: "in Sheila under the change log some updates were listed as unreleased. Is that
tracking just training or is there another step?" — neither; the heading was a convention nothing
updated. Every entry Sheila shows is in the released copy by construction, because CHANGELOG.md is
copied with the code at each release. `release_stamp` reads RELEASE.txt beside the change log;
`changelog_page` puts it in a banner at the top, or says "working copy, not a release" in a
checkout. The section heading in this file is now "Changes, newest first". Tests pin the banner
in both cases.

### 2026-10-12 — The performance dashboard takes a client's CSM from the Client CSM List first

Summary: The "RPE Client Performance" page now names each client's CSM from the Client CSM List
— the same file the decks' Contact card and Outputs folder come from — and reads the reports
share's folders only for a client the list does not name.

Aaron, 2026-10-12: "point the dashboard CSM at the Client CSM List."

The share came first until now, and the share is where the data team files reports, not where
clients are assigned: after Gregg Miller left on 2026-10-02, 1811, 1816
and 1817 were still being filed under his folder, so the page listed him as their
CSM ten days after the list had reassigned them. `refresh_performance_dashboard.csm_list` reads
the list once; `csm_assignments` takes it first, then the share (or its last answer, off the
VPN), then the CashPlease roster column in clients.md, then the settings record, else Unassigned
— never a default. A list-versus-share disagreement is logged, since it is the sign the data team
is still filing under an old folder. The page's provenance line says so. Tests pin the precedence,
the logged disagreement and the reader.

### 2026-10-12 — The performance dashboard's Build readiness section can be switched to another period

Summary: The "RPE Client Performance" page has a period picker in its Build readiness header. It
switches that section to the cycle period, either of the two before it, or the one after — the
inputs, the decks built for that period and the Sent column together — so the Sent list starts
clean for the period chosen, and every viewer sees the same period.

Aaron, 2026-10-12: "The RPE client performance artifact needs an option to change the reporting
period for the Build Readiness section. It should clear the Sent list and reset it for the current
period."

- `refresh_performance_dashboard.readiness_periods` names the periods the page carries (cycle −2
  to cycle +1) and the refresh builds each one's readiness through `deck_status`, as it always
  did for the cycle; `period_views` carries, per client and period, the decks built FOR that period
  and the delivery log's entry for it alone. The flat `readiness`, `decks` and `sent` the page has
  always read are still there, so an older page build still renders.
- On the page, the section reads everything through the selected period: the Deck column shows
  "built <period>" only for a deck of that period, Sent is keyed `<client>-<period>` and a Mark
  sent is stamped with the period showing, so `--merge-sent` files it against the right period in
  `deliveries.json`. Switching periods carries nothing over. The choice is written to the
  artifact's store (`settings/readiness_period`) and followed by every open view, with the
  browser's own last choice as the fallback for a saved copy.
- The figures above the section stay on the reporting period; the picker does not change them.
- Tests pin the period list, the per-period views (a malformed log entry reads as not sent) and
  the page's wiring; the two older template tests now pin the per-period key.

### 2026-10-12 — NSF/OD Items YoY is year to date, not one month against one month

Summary: The NSF/OD Activity slide's YoY tile now compares January through the last complete
month with the same months a year earlier, and says so: "Items YTD YoY (Jan–Sep 25 → Jan–Sep
26)". It used to compare the single latest month with the same month a year before.

Aaron, 2026-10-12: "is this slide comparing YTD Jan through Sept for 2025 and 2026, or just
September 2025 vs. September 2026?" — it was the single month — "change this to YTD rather than
month vs month."

`metrics_gen` sums NSF/OD items for January through the last complete month of the series and
for the same months a year earlier (`nsf_yoy`), names the two windows in `nsf_yoy_window`, and
carries both sums in `nsf_yoy_ytd` for the notes. Every month of BOTH windows must be in the
complete series; otherwise the tile reads n/a and the build says why — a partial sum is never
passed off as a year, and the complete-months rule still ends the series. `build_ars_gen`
relabels the tile "Items YTD YoY", writes the caption from the windows, and the slide's notes
read "Items YTD YoY compares Jan–Sep 25 (N items) to Jan–Sep 26 (N items)". Tests in
`test_metrics_gen`, `test_month_complete` (a partial July ends the window at June) and
`test_golden_deck` recompute the figure from the series rows the caption names.

**The Swipes & Spend tile follows the same rule** (Aaron, 2026-10-12: "did you also update the
YoY comparison for debit card spend?"): "Spend YTD YoY (Jan–Sep 25 → Jan–Sep 26)" sums the
workbook's monthly spend for January through the last complete month against the same months a
year earlier, in `build_ars_gen`; the notes carry both sums in $M, and a series that does not
hold every month of both windows reads n/a. The two YoY tiles on a deck now use one convention.

Client-facing effect, every ARS deck: the NSF/OD and Spend YoY tiles' percentages, labels and
captions change; the charts and the other tiles do not. On client 1676 the single-month NSF/OD
figure was -2%; year to date it is -8%.

### 2026-10-12 — One program-to-date profitability ratio on every slide that states it

Summary: The ARS section divider, the overview bullets and the ARS Financial Performance P&L could
print different profitability ratios from the same figures (Client 1676: 2.1 : 1 and 2.2 : 1). Every
slide now prints the one unrounded quotient the same way, and the gate fails a deck whose slides
disagree.

Aaron, 2026-10-12: "Profitability disagrees on client 1676 between ARS Financial Performance and the
ARS segment slide."

Client 1676's program-to-date revenue is $2,026,429 against $941,929 of fees: 2.1513 : 1. The
extractors (`extract_base_gen`, `base_tab_extract`) stored `profitability` rounded to two
decimals, 2.15, and the slides that print that value formatted it to one decimal —
`f"{2.15:.1f}"` is "2.1", because the float is 2.1499… The P&L formatted the unrounded quotient
and printed 2.2. Each slide was right by its own arithmetic, which is why no single-slide rule
caught it; the shipped 2026.10 deck carried 2.1 : 1 in the Program Overview and appendix bullets
against 2.2 : 1 on the P&L.

- The extractors keep the quotient at full precision; rounding happens only where a figure is
  printed. The one-pager's two-decimal figure and the guarantee note are unchanged by this.
- `revenue_guarantee_slide.ratio_of` is THE value: the Actuals series' quotient when the workbook
  has one — the P&L's own revenue and cost cells must divide to its Profitability cell — then the
  Executive Financials roll-up. It used to prefer base.json's roll-up `profitability` while the
  P&L divided the Actuals, so a workbook whose two tabs differ by a hair printed 3.5 : 1 on the
  divider over a P&L reading 3.4 : 1 (the golden deck, caught by the new check). The guarantee
  slide's gate reads the same value, so it still appears exactly when the deck states a ratio
  under 3 : 1.
- `revenue_guarantee_slide.ratio_text` is THE formatter for a ratio; the P&L's `money(…, "ratio")`
  delegates to it, and `build_ars_gen` builds `prof` — the divider stat and the overview and
  appendix bullets — from `ratio_text(ratio_of(B))`, the same value and formatter as the P&L.
- `validate_deck.ptd_ratio_findings` (standing rule: add the check that would have caught it)
  reads every place a deck states the program-to-date ratio — the P&L's Profitability row, last
  column; the divider stat labelled "revenue to fees, program to date"; any "N.N : 1
  profitability" sentence — and FAILs when they are not one string. The shipped client 1676 deck
  fails it; the month and year-to-date columns are not mistaken for the program figure.
- `tests/test_ptd_ratio.py` pins the double-rounding trap on client 1676's own numbers, the
  formatter, the extractor change, the divider's source and the gate check.

Client-facing effect: a divider or bullet ratio moves by 0.1 for any client whose quotient sits
on a rounding boundary (Client 1676 2.1 → 2.2 : 1); the P&L figure is unchanged. Client 1676's 2026.10
deck was rebuilt.

### 2026-10-08 — Deck assembly is about 2.5 times faster on a large client

Summary: Assembling a large client's ARS deck takes about 1.5 minutes instead of 3.5, with the same slides, figures and notes.

Aaron, 2026-10-08: "continue to work on optimizations for presentation creation."

Profiled `build_ars_gen` on 1100 (439 MB ODD extract): 216.8 s before, 88.4 s after, and the deck's text,
tables, notes and shape geometry compare identical (1,019 items). Four changes:
- `rpe_env.extract_odd_csv` unzips a given ODD once per process. `build_ars_gen`, Product Mix and Excluded
  Accounts each unzipped the same 2 GB member (about 21 s each).
- `odd_rows._code_sets` is computed once. It ran for every account (666,000 calls) and each call added
  `scripts/` to `sys.path` again, 160,000 entries that every later import then searched.
- `shapes.data_logo` resolves and trims a client's logo once per build; 40 slides each re-read it from the share.
- The three pandas readers of the ODD use `dtype=object` instead of `dtype=str`, which pandas 3 turns into
  Arrow strings (2.8 times slower to parse); each immediately `fillna('')`s and uses string methods.

### 2026-10-08 — The ARS workbook read is five times faster on SM clients

Summary: Reading a client's ARS workbook now takes about 3 seconds instead of 18 for clients on the
SM path, with exactly the same figures, so builds start sooner.

Aaron, 2026-10-08: "continue to work on optimizations for presentation creation."

`base_tab_extract.py` (SM clients) read the workbook cell by cell through openpyxl's read-only mode,
which streams the sheet from the top on every `ws.cell(r, c)` call. Profiled on 1038:
2.7 million cells parsed to read a few hundred. `build/ars_pipeline/xl_cache.py` reads each sheet once
into rows and serves the same cell, `max_row`, `max_column` and `iter_rows` calls from them;
`base_tab_extract`, `extract_base_gen` and `extract_lift` use it. Output checked byte-for-byte
against the old reader on 1038 (SM) and on 1200 and 1204 (MM): identical. The MM extractors were
already 3 to 4 seconds. No figure on any slide moves.

### 2026-10-08 — The all-clients ICS referrals query stops at the last completed month

Summary: The all-clients ICS referrals query now returns referrals only through the end of the last
completed month, and client 1632's ICS launch (November 2025) is recorded in clients.md.

Aaron, 2026-10-08: "I need the query to run only through the end of the last completed month."

`scripts/sql/ics_referrals_all_clients.sql` has a new `@period_end` that defaults to the 1st of the
current month (exclusive). It filters both the client list and the per-client query, so a run on
2026-10-08 returns referrals issued through 2026-09-30. `@h_max_period`, the latest balance period,
is not capped. A capped run does not remove later referrals already merged into `ics_referrals.csv`
(the merge only adds and replaces), and the launcher runs the released copy, so this takes effect
at the next release.

Found while checking 1632: the all-clients pull held no referral issued before the November
2025 launch, so the query needed no launch bound. The per-client query that undercounted (2,333
against the view's 2,482 and VIP's 2,472) was a hand-run query, replaced by a rewrite that returns
2,482. The launch month is recorded on the 1632 row of `clients.md`.

### 2026-10-08 — A release comes from origin/main by default

Summary: Releasing the launcher now checks out origin/main into a release worktree of its own and
ships that, so a release never depends on the state of anyone's checkout. Releasing the working
tree is still possible with `-FromWorkingTree`, under yesterday's guard.

Aaron, 2026-10-08: "make -FromOrigin the default."

Yesterday's guard refused a dirty tree; today's release still had to be done from a throwaway
checkout by hand, because another session's uncommitted file sat in the working tree all day.
`scripts/release_launcher.ps1` now does that itself: fetch `origin/main`, check it out detached
into `%LOCALAPPDATA%\RPE\release-worktree`, and re-run inside it with `-FromWorkingTree`. The
worktree is kept between runs and moved with `git checkout --detach`, so robocopy copies only the
files that changed (a fresh checkout gives every file a new mtime and re-copied the templates and
fonts — ten minutes on the share). The `.venv` for `-Runtime` is read from the real checkout, which
is the one place it exists. `RELEASE.txt` names its source: "origin/main (release worktree)" or
"working tree <path>", and `FORCED` when the guard was overridden. A fetch that fails releases
nothing. `tests/test_release_launcher.py` pins the order (worktree, then guard, then copy), the
kept worktree, the venv path and the stamp.

### 2026-10-07 — A release ships only what is on origin/main; the repo gets CI and code owners

Summary: Releasing the launcher to the share now refuses when the checkout has uncommitted
changes or is not on origin/main, so CSMs only ever run code that is in git. The repo also gains
a GitHub Actions run of the unit suite on every pull request and a CODEOWNERS file.

Aaron, 2026-10-07: "i need to protect the repo now that i have multiple contributors" — "set up
3, 4 and 5 now."

- `scripts/release_launcher.ps1` fetches `origin/main` and stops before copying anything when
  the working tree is dirty or HEAD is not a commit on `origin/main`; the 15:06 release that day
  had stamped "with uncommitted changes" and shipped another session's half-finished
  `ils_dda_count_mail.py` to every CSM, because robocopy mirrors the working tree. `-Force`
  releases anyway and `RELEASE.txt` says `FORCED` with the reason. `tests/test_release_launcher.py`
  pins that the guard runs first, checks both conditions, and that the quiet old wording is gone.
- `.github/workflows/tests.yml` runs `pytest tests` on a Windows runner for every pull request
  and push to `main`, against an empty `RPE_DATA_ROOT` so tests that need the CSI share skip
  rather than fail. It is the status check for the branch ruleset to require.
- `.github/CODEOWNERS` asks Aaron to review any pull request touching `build/`, `validation/`,
  `templates/`, `clients.md`, `CLAUDE.md`, `.github/` or the release / task-registration scripts.
- The repo setting "automatically delete head branches" is on.

Branch protection on `main` (pull requests only, one approval, no force-push or deletion, the
`tests` check required) is the remaining step and is a GitHub plan matter: a private repo on a
Free personal account cannot protect a branch.

### 2026-10-07 — The monthly driver can assemble a combined deck with no ARS section

Summary: `build_month` can now build a two-program deck for a client that has no ARS — the
first such client is 1439 (ICS + MRPC). It used to stop with an error before the
assembler ran.

Found while preparing the 1439 build (Aaron, 2026-10-07: "build the 1439 deck once the sheets
land"). `build_client` always passed `--ars made["ARS"]` to `assemble_combined`, so a client with
no ARS section raised `KeyError` in the driver. The assembler itself has not required `--ars`
since 2026-09-01 — the first program present in `BASE_PRECEDENCE` supplies the shell — so the
driver now passes each program flag only for a section it built, ARS included.
`tests/test_ics_local_sheet.py` builds an ICS (referrals-only) + MRPC client through the driver
with the subprocesses stubbed and pins the assemble command (no `--ars`, `--ics` and `--mrpc`
pointing at the built sections, the deliverable named `ICS-MRPC`). No figure moves: a deck that
assembled before assembles the same way.

### 2026-10-07 — The morning source watch can no longer hang in its mail step, and the watchdog clears a run that runs too long

Summary: The 08:00 source check no longer hangs for hours after its mailbox step times out, and
the watchdog now ends any source-check process older than three hours, so a hung run cannot
make the next morning's fire be skipped.

Aaron, 2026-10-07: "do both, with tests, and post them to the changelog."

On 2026-10-05 the run reached the shares at 11:34, copied until 13:49, started its mail step
and never ended; killed by hand that evening. On 2026-10-06 the same, from 08:16. The mechanism:
the endpoint agent on the build machine relaunches every python start as a child of the first
with the same command line, and a relaunch it leaves suspended inherits the mail child's output
pipe. `subprocess.run(timeout=600)` killed the child when the ten minutes were up, then read the
pipe to its end — which never came while the grandchild held it. The task is `MultipleInstances
IgnoreNew`, so a run still alive at 08:00 made the next fire be dropped; and the watchdog could
not see it, because a run with 73 s of CPU and 161 handles is nothing like the suspended fire it
was built to find. The scheduler's own 50-minute limit did not end it either.

- `watch_sources.mail_step` now hands the child two temporary FILES for its output and waits on
  the process, not the pipe; a timeout calls `_kill_tree`, which runs `taskkill /T /F` on the
  child so the relaunch under it goes too, and the report says so. `tests/test_watch_sources.py`
  stands in a fake child that writes to the file it is given and pins: a timeout kills the tree,
  the child is never handed `subprocess.PIPE`, and skip / failure / outcome reading are unchanged.
- `scripts/watch_task_watchdog.ps1` has `MaxAgeSecondsAlive` (10800): a `watch_sources.py`
  process older than that is stuck whatever its counters say, logged with its reason, and
  killed from the roots — including on a morning whose run DID reach the shares, which used to
  be a silent exit; nothing is retried in that case. `tests/test_watchdog_single_process.py`
  runs the real function against a live process aged four hours (found, "older than 10800 s"),
  one hour (not found) and the suspended signature (found, "created suspended"), and pins that
  the silent-exit path looks for an over-age process first.

The two open questions from 2026-10-05 are now one: the lone-process miss was the `.Count`
unrolling fixed earlier today, and the hang is the pipe. What is still open is why Task
Scheduler's execution limit does not end these processes. Nothing about what is copied, pruned
or filed changed.

### 2026-10-07 — The source-watch watchdog now finds a single stuck process

Summary: The watchdog that clears a stuck morning source watch missed it whenever exactly one process was stuck;
it now finds one or several.

On 2026-10-07 the 08:00 fire sat suspended from 08:00:01 to 09:49 (0 CPU, 0 handles, one thread) while the
watchdog logged "no suspended process found ... needs a human look" at 08:20, 08:50 and 09:20 (Aaron, 2026-10-07).
`Find-StuckWatchProcesses` returned its list bare, and Windows PowerShell 5.1 unrolls a one-element result to a
scalar; a `[pscustomobject]` has no `.Count` there, so `if ($stuck.Count -gt 0)` was false for exactly one stuck
process. Every "found" line in `source_watch_watchdog.log` (09-19, 09-22, 09-23, 09-24, 10-05) is a pair, and every
one-process morning (10-01, 10-07, 09-20 and others) is a miss. The function now returns `, $stuck` and the call
site wraps it in `@()`. A real suspended `pythonw.exe` was reproduced from a limited-rights scheduled task: its
counters read as stuck and the detection logic flags it from both limited and elevated contexts, so permissions
and thresholds were not the cause. `tests/test_watchdog_single_process.py` runs the real function with stubbed
processes (one, two, none); the single-process case failed against the old script.

### 2026-10-07 — New checking is compared on open accounts only (Debit Card Penetration, New Checking Balances)

Summary: The Debit Card Penetration and New Checking Balances slides compared open accounts with the book but
counted closed accounts among the new ones, which made new accounts look worse. They now compare open with open.

Client 1204's Debit Card Penetration slide read 67.0% for new checking against 78.2% for the book while its
12-Month Eligible Take Rate slide read 76.3% for the same new accounts (Aaron, 2026-10-07). `metrics_gen` built
the new-checking group from every personal checking account opened in the window, closed or charged-off ones
included, and 119 of the 990 were closed. A closed account's current-state fields are blank, so it read as no
card and a zero balance, while the book it was compared with (`open_chk`) already counted open accounts only.
Open against open the figures are 75.9% (871 accounts) and 78.2%, a gap of about -2.3 points, not -11.2.
`new_chk` is now `ischecking(r) and isopen(r)`; `new_stillopen_pct` and the other new-account measures keep the
closed ones on purpose. Slides affected for every ARS client: Debit Card Penetration, New Checking Balances and
the balance and funded-share figures that cite them. The October decks were rebuilt on 2026-10-07.

### 2026-10-07 — CashPlease client 1825 has a full name

Summary: The CashPlease tab for client 1825 now reads as "Client 1825" instead of the cut-off
"Mutual Savings Associatio".

The CashPlease workbook caps sheet names at 30 characters, so 1825's tab is `1825-Mutual Savings Associatio`.
The extractor flags any 30-character name with no `NAME_OVERRIDES` entry so a cut name cannot ship, and the
data-issues scan reported 1825 (Aaron, 2026-10-07). The full name comes from the client's own Product Settings
record (Company Name) and the Velocity client list, not a guess at the ending. 1825 is not on the `clients.md`
CashPlease roster, so no deck changes today; the entry is there for when it is.

### 2026-10-06 — MRPC revenue by month reads Accounting's MRPC Revenue.xlsx

Summary: The MRPC Revenue by Month and Revenue by Year slides now run through August 2026 for every client in
Accounting's new MRPC Revenue workbook, instead of stopping at May.

The VIP revenue dashboard trails the rest of the program: Client 1075's series ended May 2026 in an October deck,
and VIP MRPC revenue is stale for every client (Aaron, 2026-10-06). Accounting's `Inputs/MRPC Analyses/MRPC
Revenue.xlsx` carries April to August 2026 per client. `mrpc_revenue_file` (read by `build_mrpc_gen` before
`complete_series`) keeps VIP's months before the workbook's first month, takes the workbook's from there on, and
cuts the result to the last 12 months, which is what the Avg Monthly and Trailing-12 tiles say they are. The
"<year> YTD" bar on Revenue by Year is recomputed from the extended series (VIP's own YTD is exactly the sum of its
months), so the projection's YTD and monthly series end on the same month, and life-of-program (the prior years plus the YTD) moves by the same amount, so VIP's and Accounting's figures for a month are never both counted (Aaron: the two do not stack; Accounting's is used). Client 1075's life-of-program goes from $2,385,808 to $2,490,234. `complete_series` judges the extended
months against the workbook's date, not the VIP pull date, which predates them. A client the workbook does not list
is unchanged. Months at about twice the series median would be shown as the workbook states them and named in the notes of both revenue slides. Accounting's first file did have two: Client 1075's May at $66,606 and client 1554's April and July at about double. Accounting sent a corrected file on 2026-10-07 (MRPC Revenue Shares April-August.xlsx, installed as MRPC Revenue.xlsx) with client 1075's May at $33,302.75, VIP's own figure, and client 1554's months fixed, so nothing is called out now and client 1075's projected 2026 is not inflated. The corrected file has title rows above its header and a second sheet of customer refunds, so the reader takes the sheet named Sheet1 and the row that starts "Client". The workbook lives with the MRPCPM analyses but has no
`<id>-<period>` in its name, so the daily prune leaves it alone.

### 2026-10-06 — The money cross-check accepts a one-dollar rounding difference

Summary: The validation gate no longer fails a correct deck because the P&L's program-to-date total is
one dollar away from the extract's rounding. Client 1100's October deck was rejected on it and now passes.

`validate_deck.extract_findings` requires each headline money figure from `base_extract.json` to appear in
the deck. Client 1100's ARS Financial Performance table states program-to-date revenue as the sum of its own
rounded lines, $35,733,424, while the extract's unrounded total is 35,733,424.51, which rounds to
$35,733,425: one figure, two correct renderings, and the check accepted only one (Aaron, 2026-10-06; the
build was rejected with 1 FAIL and delivered after the check was corrected). A dollar either side of the
extract's rounding now passes; two dollars off, or the figure missing, still fails. The table is not
changed: rounding it to the extract's figure would stop its lines adding up.

### 2026-10-06 — A killed build no longer blocks its client for hours

Summary: If a build is killed or crashes, the next build of that client now takes over at once instead
of being refused for up to three hours with "Someone is already building this client".

Client 1075 and client 1038 could not be rebuilt after a build was stopped, because the build's
`.launcher.lock` stayed behind and only expired after `LOCK_STALE_HOURS` (3). The lock now records the
holder's machine and process (`host H, pid N, started T`). `lock()` takes over immediately when the lock
names THIS machine and that process is gone (`_holder_is_gone`); the start time is compared too, so a
reused process number is not mistaken for the holder. A lock from another machine, or an old lock with
no process on it, is judged by its age as before, and a live holder still stops a second build. The
process check uses `OpenProcess` / `GetExitCodeProcess` on Windows and never `os.kill`, which would
terminate the process there.

### 2026-10-06 — Slide fixes from the client 1075 2026.10 review

Summary: Four slide corrections. Product Mix and Excluded Accounts now show the same smaller callout
subtext; the Business take-rate slide hides a Historical Take Rate that has nothing behind it; a month
that has only just begun, with nothing in it, is no longer charted on Referral Trend or MRPC
Enrollments by Month; and the labels on MRPC Revenue by Month no longer run together.

All four from Aaron's review of the 1075 deck (2026-10-06).
- **Callout subtext.** The 12 pt label under each KPI figure on Product Mix stayed at 12 pt (that slide
  is "dense" in `restyle_fonts`) while the same labels on Excluded Accounts were raised to 16 pt. Both
  now keep the smaller size: `shapes.tile(small_label=True)` names the label and
  `restyle_fonts.SMALL_TILE_LABEL` leaves it alone. Every other tile is unchanged. STYLE.md lists the
  exception.
- **Business Historical Take Rate.** It read 0.0% because client 1075 has no ARS-eligible business accounts:
  the rate was 0 / 0, not zero. `shapes.drop_kpi_tile` removes that tile and spreads the other three
  evenly; the notes already say no business account is eligible and now say no historical rate is shown.
  A client with eligible business accounts is unchanged.
- **Empty partial month.** `month_complete.drop_empty_partial_month` removes the latest month from a
  series when it is partial and 0, so Oct'26 is no longer drawn as a bar of 0 beside full-height
  months. ICS Referral Trend and MRPC Enrollments by Month use it; the title's month count, the legend
  and the caption follow, and the notes name the month left off. A partial month with any activity
  still shows, hatched; a complete month at 0 still shows.
- **MRPC Revenue by Month labels.** Twelve near-equal bars put their value labels side by side and they
  overlapped. The labels are now turned upright above each bar, so each is only as wide as its own column
  (navy: the chart rule bars the canvas colour from any mark).

### 2026-10-06 — October ARS decks pass validation: the period pill widens, the P&L table fits

Summary: ARS decks for October were failing the validation gate and could not reach Outputs. The
"PTD · September 2026" pill now widens to fit its text, and a P&L with many cost lines now fits
above the logo band.

All three October builds (1075, 1204, 1537)
failed with 4 to 5 FAILs (Aaron, 2026-10-06). Two causes. (1) The upper-right pill is 2.35 in wide,
sized for "PTD · June 2026"; "PTD · September 2026" needs 2.50 in at 16 pt and wrapped onto the
slide title on four slides (the "September 2026 Data" pill on a fifth). `shapes.widen_pill_to_text`
now widens any one-line pill in that corner to its measured text, right edge fixed, and
`build_ars_gen` runs it over every slide before the layout pass. Every deck whose data month is
September needed it. (2) client 1075 carries nine cost lines, so the P&L table at a fixed 0.46 in
row height ended at 8.15 in on a 7.5 in slide. `pnl_slide` now tightens the row height to the room
above the logo band, never below `ROW_MIN` (one 16 pt line plus the cell margins), and leaves a
short table at 0.46 in as before.

### 2026-10-06 — The launcher runs its code from a copy on the PC

Summary: Sheila and Build ARS Deck now run from a local copy of the launcher code instead of the
network share, so builds no longer crawl or hang on file lookups. The first launch after each
release copies the code, which takes under a minute.

Client 1075's 2026.10 combined build ran for over an hour and never finished (Aaron, 2026-10-06).
A stack trace showed the build inside `import summit_slide`, and a file lookup on the share costs
about 50 ms when the file is not there, which Python does constantly while importing; the same
build ran from a local checkout in about three minutes. `runtime.cmd` already put Python on each PC;
it now also copies `Tools\RPE` to `%LOCALAPPDATA%\RPE\Code` whenever `RELEASE.txt` changes, and both
.bat files run `ars_launcher_web.py` / `ars_launcher.py` from there. `RPE_DATA_ROOT` still points at
the share, so inputs, outputs and build artifacts are unchanged. A status check for 1075 took 4 s
from the local copy and 22 s from the share.

### 2026-10-06 — Sheila's header no longer carries the long name

Summary: CSM Sheila's header and browser tab now read just "CSM Sheila", without the "Smart Helper
for Executive Insights, Layouts & Analytics" line.

Removed at Aaron's request (2026-10-06) from the page header and the page title, and from the
launcher window title and banner in `ARS Deck Builder GUI.bat`. The module docstring and the
`--help` text still carry it.

### 2026-10-06 — Sheila's client list shows a Ready chip

Summary: In CSM Sheila's client list, a green Ready chip now appears under the client name when
every check passes and the deck can be built.

Ready (Aaron, 2026-10-06) comes from the client's stored status: every pre-build check passes and
no deck for the cycle is in Outputs yet. It is shown only for the cycle on screen, from a status
younger than `STATUS_TTL`, and not beside Building, Queued, Error or Lift Matrix expired, so an old
"ready" cannot read as current. No check changed; the chip reads what the client page already says.

### 2026-10-05 — Sheila's Reported tab is now Feedback

Summary: The tab in CSM Sheila that lists reported issues is now called Feedback. Nothing else
about it changed.

The tab button and the view's heading read "Feedback" (Aaron, 2026-10-05). The table's
"Reported" column stays — it is the date a report was made. Internal names (`tab-reported`,
`/api/reports`) are unchanged.

### 2026-10-05 — The morning copy takes the small files first

Summary: The 08:00 source check now copies DCOs, workbooks and analyses into `Inputs/`
before any ODD extract, and the extracts smallest first. A new workbook is on hand minutes
into the run instead of behind a month of extracts.

Aaron, 2026-10-05: "I see client 1075 and client 1038 in the source but not inputs."

The copy went by kind — DCO, then ODDD, then Workbook — so on 2026-10-05 about 2 GB of
October ODD extracts for all five books stood between the start of the copy and the seven
1 MB workbooks the CSMs were waiting on. At the share's rate that morning (~0.3 MB/s beside
a launcher build) the task's 50-minute execution limit fell inside the third extract, and
the next morning's fire would have started the same list in the same order. `_copy_order`
in `watch_sources` is the rule; `tests/test_watch_sources.py` pins it. Nothing about WHAT
is copied changed — only the order — and an extract a cut-short run did not reach is copied
the next morning as before.

Also: `CLAUDE.md` said the task's execution limit was two hours; it is 50 minutes
(`register_watch_task.ps1`, 2026-09-21), and the file now says so, along with the standing
rule that the file-get runs once a day at 08:00 and is never started by hand beside the task.

### 2026-10-05 — Gregg's last eight clients are Unassigned

Summary: The eight clients the Gregg Miller assignment sheet never named a successor for are
now labelled **Unassigned** in Client CSM List.csv rather than still showing a CSM who has
left. Gregg now holds nothing.

Aaron, 2026-10-05: "I think those clients are inactive. Label them as Unassigned."

1088, 1092, 1119, 1122, 1139, 1447, 1455 and 1664. Their `csm_source` says why —
left off the reassignment sheet, believed inactive — so the label is not mistaken later for a
CSM nobody recognises.

Labelled, never deleted: the row is the only record that the client exists and who used to
hold them, and `clients.md` decides what gets BUILT, not this file. None of the eight is on
the build or CashPlease roster, so no deck is affected and `Outputs\Unassigned` is never
created. The previous file is in `Build Artifacts/csm-reassignment/`.

### 2026-10-05 — The Lift Matrix says which accounts it is valued on, and the 08:00 run files Sheila's issue reports

Summary: `lift_values` has a POPULATION variable at the top — "both", "personal" or "business"
— defaulting to **both**, which is every ARS-eligible card holder and is what it already
valued. The scan records which was used. Separately, the 08:00 source watch now files the
issue reports CSM Sheila queues, so a report reaches GitHub the next morning without anyone
running the sync by hand.

Aaron, 2026-10-05: "For Lift Matrix builds we're only building the values based on Personal
accounts. Default to all accounts and add a variable at the top to do Personal, Business, or
Both"; "Add the issue sync to the 8am run."

**The Lift Matrix was not personal-only.** Its only account filters were ARS eligibility and
holding a debit card; business accounts were added on 2026-09-25 ("change the calculate to
include business accounts"). So the default does not change a single figure — what changes is
that the population is now a stated choice rather than an assumption, and the other two are
possible without editing the loop.

- `POPULATION` / `POPULATIONS` at the top, `in_population()` beside `segment()`, and
  `scan(..., population=...)` so Sheila or `build_lift_matrix` can ask for one.
- An account whose `Business?` is **blank** is neither personal nor business: valued under
  "both", left out of the other two rather than guessed at. The ODD carries them, and calling
  one personal would put it in a matrix the client reads as consumer-only.
- The filter sits AFTER the fee block on purpose: the OD fee is the CLIENT's, read off every
  eligible account, and valuing a narrower population must not narrow the fee with it.
- The scan carries `accounts` and `accounts_label`, so a matrix cannot be read without knowing
  what it was valued on. A population with no card holder in it is a stated failure naming how
  many accounts fell outside it, not an empty matrix.
- A setting that is not one of the three stops the build: the file goes to Bradford, and a typo
  must not quietly fall back to valuing everything.

**The issue sync runs at 08:00** (`watch_sources --issues`, now in the registered task):

- It goes with the MAIL step, after the share results are saved, for the reason the mail step
  is there: both reach off the machine, and a step that can hang must not take the share
  check's findings down with it.
- Never fatal. gh missing, no internet, a damaged report — the morning report says so and the
  reports stay queued, which is what queueing them is for.
- `register_watch_task.ps1` passes `--issues`, guarded the way `--once-daily` is: this script
  is routinely newer than the checkout it registers, and an argument argparse does not know
  makes every fire exit without checking anything. The live task was re-registered.

### 2026-10-02 — Report an issue from Sheila, and a view of what was reported

Summary: CSM Sheila has a Report an issue button and a Reported tab. A report is saved to the
share straight away and filed on GitHub by a sync run on Aaron's machine; the tab shows every
report with its GitHub number and state, so nothing reported gets lost or chased twice.

Aaron, 2026-10-02: "Add a button to report issues in Sheila that will send issues to github. I
also need a view into those issues so we can make sure we address them."

**No GitHub credentials on any CSM machine.** Sheila runs from the released copy under
`Tools\RPE` on each CSM's machine and the repo is private, so a token there would be readable
by anyone who can reach the share. So the button only QUEUES:

    Sheila   ->  issue_reports.queue()   a JSON file in Build Artifacts/issue_reports/
    Aaron    ->  issue_reports.sync()    gh issue create per queued report, then gh issue
                                         list written back as issues.json
    Sheila   ->  issue_reports.view()    the queue plus that cached list

The button answers instantly and works with no VPN and no internet. The cost is that an issue
reaches GitHub when the sync runs, which is why a report shows as **queued** until it does —
saying otherwise would have people waiting on an issue nobody can see.

- `scripts/issue_reports.py` is the whole thing: `queue`, `sync`, `view`, and
  `python scripts/issue_reports.py sync | list | report`.
- **A report that cannot be filed stays queued** and is reported, never dropped: the share
  holds the only copy and the person who wrote it has moved on.
- **sync is idempotent** — a filed report carries its issue number, so a re-run files nothing
  twice.
- **The label is created if the repo has not got one.** The first real report failed with
  "'sheila' not found"; a label is a filter, not the point, so a repo that refuses to create
  it gets issues filed without one.
- An issue filed by hand under that label still appears in the view — it is shown, never
  hidden, or the tab would quietly disagree with the repo.
- Verified end to end against the real repo: queued, filed as #13 and #14, closed on GitHub,
  and the view picked up `closed` on the next sync. Both test issues are closed.

`tests/test_issue_reports.py` pins that no path but `sync` calls gh, that a failure keeps the
report, that a second sync files nothing twice, and that a missing label does not stop a report
being filed.

### 2026-10-02 — The client's logo on every data slide, and three slides tightened

Summary: The bank's logo is now the bottom-right mark on every data slide, deliberately. The
agenda's large copy of it is gone, the section dividers no longer say "SECTION" above the
section name, and a client with a single fee line gets one cost row instead of that line and
an identical total.

Aaron, 2026-10-02: "Use the client logo on the data slides"; "with the bank logo moved to the
lower right corner, the larger logo can be removed from the agenda slide"; "remove SECTION
from heading slides"; "if we have just one fee line, we don't need that and a total line".

- **`shapes.data_logo`** is the one placement, because the box was stated in six slide modules
  and four builders. The logo is FITTED and centred in the 1.70 x 0.54 box, never stamped at
  the box's size: client logos run 1.50 to 8.77 wide-to-tall, so client 1539 comes out 1.70 x 0.52
  and client 1549 1.70 x 0.19. Cropped to its ink first; a client with no logo, or an unreadable
  one, falls back to the CSI | Velocity lockup and never fails a build. Wired into the ARS
  branding pass (which re-stamps every data slide, so it covers the slide modules too), the
  ICS builder and the CashPlease builder. Section dividers keep the lockup top-left.
  This also makes the placement DELIBERATE: it had become a side effect of the redesigned
  cover, because the branding pass picks "the canonical lockup" by grabbing the first
  logo-shaped picture off the first big-title slide, which is now the cover.
- **The agenda's client logo is removed** from the ARS and ICS builders (MRPC decks have no
  agenda). It was the only slide carrying the client's mark before today; now every data slide
  does, and the cover carries it at cover size, so the agenda's was the third copy in four
  slides.
- **No "SECTION" kicker** on the dividers: the slide is full-bleed navy with the section name
  at 52 pt, so a label announcing that it is a section said nothing.
- **A lone fee line is its own total.** Client 1539 carries only a Respondent Fee, so the itemised
  row and Total costs were the same three figures twice. The surviving row keeps the fee's
  NAME, which "Total costs" never said, and is styled as the total; two or more lines still
  get a total row to add them up. The notes read both kinds, or a one-fee client would have
  been described as having no itemised cost at all. One row fewer let the chart's ceiling go
  from 2.05in to 2.50in.

### 2026-10-02 — Gregg Miller's accounts reassigned

Summary: Gregg Miller is leaving Velocity. 58 of his clients move to other CSMs per the
assignment sheet, so their decks now file under the new owner's Outputs folder and carry the
new owner's Contact card. Max Willett takes 27 of them and is now in CSM Contacts.csv, without
which his clients' builds would have stopped.

Source: "Gregg Miller Account Assignments final 10-2-26.xlsx" (Aaron, 2026-10-02). Split:
Max Willett 27, Aaron Burgard 11, Jordan Berkowitz 10, James Gilmore 8, Daniel Wood 2; 17 of
them interim, the rest permanent.

- `Client CSM List.csv`: the `csm` column for all 58, with `csm_source` recording the
  reassignment and marking an interim owner as interim. That file is what
  `rpe_env.client_outputs` reads to file a deck and `rpe_env.csm_contact` reads to draw the
  Contact card, so this one column moves both. The previous file is in
  `Build Artifacts/csm-reassignment/`.
- `clients.md`: the CashPlease roster's CSM column for 1526 and 1652.
- **Six clients build decks**: 1147, 1487, 1526, 1637 Valley
  FCU and 1652 to Max Willett; 1156 to James Gilmore.
- `CSM Contacts.csv`: a row for Max Willett, from his signature block. **Five builds were
  blocked without it** — the Contact card is the managing CSM and never falls back to another
  one, so `csm_contact` raises rather than drawing the wrong person. His row carries a cell and
  no office line, like Daniel's and James's.
- Three built decks and five archived ones moved from Gregg's Outputs and `_Archive` folders to
  the new owners'. Each was copied, size-checked and only then removed.

**Gregg's ODD folder stays in the scan** (Aaron, 2026-10-02: "still scan gregg's folders"): his
clients' extracts are still landing there, and `deck_status.SRC_ODDD` keeps his entry.

**Max Willett has no ODD folder yet.** `\\PADMIS105\Velocity_company\MaxWillett` holds client
folders and no OD Data Dumps folder, so he is still not in `SRC_ODDD`. Nothing is broken while
his clients' extracts land in Gregg's folder; the morning watch stops seeing them the day the
data team switches. Add him to `SRC_ODDD` when the folder exists.

**Eight of Gregg's clients have no new CSM in the sheet** — 1088, 1092, 1119, 1122, 1139, 1447,
1455, 1664 — and are still recorded as his. None of them is on the build or CashPlease roster,
so no deck is blocked, but they are unowned.

### 2026-10-02 — A combined deck carries its CashPlease section

Summary: Asked for a combined deck, the launcher and CSM Sheila now include CashPlease for the
clients who ship it as a section. They did not before, so a combined rebuild produced a deck
without it and archived the four-product one as "replaced by a different program mix".

Found by rebuilding 1539, whose deck is ARS-ICS-MRPC-CP: the rebuild came out
ARS-ICS-MRPC and the four-product deck went to the archive. `program_availability` reads the
programs in clients.md's MAIN roster row, and CashPlease is not there — it has its own table in
that file, because the weekly workbook carries every Velocity CashPlease client across all CSMs
and a tab proves a client is live on the program, never that a deck is wanted.

**Thirteen clients ship CashPlease as a combined section** — 1192, 1217, 1526, 1529, 1539, 1542,
1632, 1652, 1681, 1734, 1748, 1761, 1776 — and every one would have lost that section the same
way. Two of them (1632, 1734) have no ARS at all.

- `ars_launcher.cashplease_availability` reads the CashPlease ROSTER, never the workbook. Only a
  row that ships CashPlease AS A SECTION joins a combined deck: one marked "standalone deck"
  gets its own module, and a client whose slides ship inside a combined deck does not also get
  one (CLAUDE.md). A roster row with no weekly workbook in Inputs is REPORTED, not dropped.
- `combined_programs` returns CashPlease last, which is both its section order and how
  `deck_tag` names the file: 1539's is `ARS-ICS-MRPC-CP`.
- `build_month.build_cashplease_section` builds the slides in the build chain — cp_extract then
  build_cp_gen, always from the NEWEST weekly workbook, so the section can carry a later date
  than the sections beside it and is never re-dated to match them. A client on the roster with
  no tab in that week's workbook is named in the error, never guessed at.
- The launcher carried clients.md's own token for each extra program (`ICS-REFERRALS`);
  CashPlease has no token in the main row, so it now falls back to its own name.

Client 1539's deck was rebuilt by hand through the pipeline before this landed; the fix is what makes
the next one come out right without that.

### 2026-10-02 — The cover and the section dividers are redrawn, left-aligned, with the section's figures

Summary: Every deck's cover and section dividers now use one shared layout: the cover
shows the client's logo, the reporting month large, the client name and the products as
chips; each program divider carries that program's three headline figures, and in a
combined deck a progress track along the bottom shows every section with the current one
in orange. Nothing else on any slide changes.

Aaron, 2026-10-02: "Move the section dividers and title slides into main", from the
redesign prototype (`prototype/build_prototype.py`, `docs/STYLE-PROPOSAL-2026-10-02.md`).

`build/cover_divider.py` draws both for all four programs, and each builder calls it:
ARS redraws the shell's cover and every full-bleed divider in place at the end of the
build (sub-section dividers keep their own title and second line, which the builder has
already swapped); ICS, MRPC and CashPlease draw theirs directly. `assemble_combined`
replaces the cover's chips with the included products and draws the track on each program
divider. The slides keep everything the rest of the pipeline reads: the cover is still the
one slide with an "Executive Review" line and still yields the client and month to
`validate_deck` and the combiner's period check; the first text shape is still the title;
the full-bleed rectangle still marks the slide as un-numbered; nothing is below the 16 pt
floor and no shadow is drawn. `restyle_fonts` now leaves a Montserrat weight
("Montserrat ExtraBold") in place rather than flattening it to "Montserrat".

Figures on the dividers: ARS revenue-to-fees, profit PTD and the latest mailing's
response; ICS referrals PTD, YTD and the previous month against goal; MRPC enrollments
PTD, last complete month and trailing 12; CashPlease loans booked, principal advanced and
loans per 1,000 DDAs. The templates are unchanged (the shells still carry the old slides;
the builders redraw them), so the layout baseline did not move.

### 2026-10-02 — The ICS referrals landing says what is actually wrong with it

Summary: When a saved query result cannot be merged, the report now names what arrived —
usually the per-client summary grid instead of the member-level one — rather than telling
you to save it "with column headers" on a file that has them.

Aaron, 2026-10-02: the morning report said `ics_referrals.csv: header is not the ICS
referrals query's first result (save the first grid with column headers)`, and the file did
have headers. It was the SUMMARY grid: 87 rows of client_id, client_name, referrals,
accounts_found, first_issue, last_issue, where the merger wants the first grid's 20 columns,
one row per referred account. The query emits both and the summary is the readable one, so
it is the easy one to save by mistake; the old wording sent the reader looking for a missing
header row instead.

`_why()` now reports the per-client summary grid by name, an empty file, a file that is not
comma-separated, and otherwise the column count with the first few names that are missing.

Two things that made this worse and are worth knowing: the result was saved as
`ics_referrals.csv`, which is the MERGED store rather than a dated landing
(`ics_referrals <date>.csv`), so it overwrote the accumulated detail; and a full pull
(`@since = null`) is the way back, because the database is the source.

### 2026-10-02 — ARS Financial Performance is a P&L

Summary: The ARS Financial Performance slide is now the program's P&L — incremental revenue,
each cost line the workbook itemises, total costs, incremental profit and profitability — in
three columns: the last complete month, the year to date, and the program to date, over a
chart of the last twelve months. It replaces the five tiles and three bullets that were on
that slide. The Revenue Guarantee slide no longer repeats the table.

Aaron, 2026-10-02: "i wanted a P&L slide that makes it easier to see the full financial
picture", "replace the current [slide] with this format", "name it ARS Financial Performance".

The tiles stated four figures and could not show where the money went. Client 1539's read
$144,999 of revenue and $144,999 of profit for August — the same number twice, because August
carried no respondent fee at all — and nothing on the slide said so. The P&L shows the cost
line, the zero, and a chart in which that month is a bar with no cost in it.

- `build/ars_pipeline/pnl_slide.py` builds it, from `revenue_guarantee_slide.pnl` — the one
  place the Actuals tab is read and the complete-month rule applied — so this slide and the
  guarantee arithmetic cannot disagree.
- **Year to date is new** (`pnl`): the complete months of the last complete month's own
  calendar year. On a 97-month program a month beside the lifetime total says nothing about
  how this year is running — client 1539's 2026 is $1,217,922 of revenue against $131,040 of cost.
- **Profitability is a row, per column.** The program ratio was the only one the deck stated
  anywhere; client 1539's year runs at 9.3 : 1 against the program's 5.4 : 1. A column with no cost
  has no ratio and reads as a dash — never infinity, never zero, which would say a program
  returned nothing in a month it simply was not charged for. The orange highlight is bound to
  the PROFIT row, so it did not slide onto the ratio when that row was added.
- **The chart** is each month's revenue split into cost and profit, so its bar heights are the
  table's revenue row and it reconciles with the figures above instead of restating them. It
  shows what the table cannot: when the cost lands. A waterfall was rejected — it would have
  drawn the program-to-date column's three numbers a second time. Sized from the room the
  table and any caption leave and RENDERED at that height, so it runs the full width whatever
  a client's P&L looks like; its margins are reserved in INCHES, because an axes-relative
  legend anchor cleared the top at 1.38in and was clipped against the table at 2.05in.
- **No caption about a month that carried no cost.** It was there first, on the reasoning that
  identical revenue and profit look like an error; the table shows the $0 line and the chart
  shows a bar with no cost, so it was the deck saying the same thing a third time at the cost
  of the chart's height. A month left out as incomplete is still stated.
- **The Revenue Guarantee slide drops its P&L table** and keeps the ratio, the gap and the
  sentence deriving them, as two centred callouts. A client under 3 : 1 gets both slides and a
  deck must not state one thing twice. Its notes point at this slide instead of describing a
  table it no longer draws.

**Drawn IN PLACE over the template's slide of that name.** The first version added the new
slide and dropped the old one from the slide list, which is the defect CLAUDE.md names:
freeing a partname lets python-pptx hand that number to a slide added later, and the Contact
slide is added later. The build log reported both slides built and the finished deck came out
with **Excluded Accounts gone**. Dropping it after every `add_slide` would avoid the partname
but leave an unpopulated shell slide in the deck for every pass in between, including the
figure-consistency gate. So nothing is added and nothing is dropped: the slide is emptied and
redrawn, keeping its partname, its position, its title and the deck's 49 slides.

What the tiles said that this slide does not: "Profitability of N : 1 is well above the 2 : 1
threshold — there is no deferred billing on this program." The ratio is here, but the 2 : 1
framing now appears only on the Revenue Guarantee slide, which builds below 3 : 1 — so for a
client above it that sentence has left the deck. Months and mailings are unaffected; they are
on Program Overview.

`validate_deck.extract_findings` required the extract's revenue and profit VERBATIM in compact
form (`$1.16M`), which only the tiles wrote. It now accepts the compact or the exact-dollar
rendering, since the P&L states the same figure to the dollar — the same trap that failed a
correct deck in 2026-09 over `$830K` against `$0.83M`.

`tests/test_pnl_slide.py` pins that the slide is ungated on profitability, that the guarantee
slide no longer tabulates a P&L, that a zero-cost month gets no sentence and no ratio, and
that the chart's box stays clear of the logo band. The golden deck's pinned slide count stays
at 49, which is the point.

### 2026-10-02 — BUILT leads the launcher's checks, and stops them

Summary: In CSM Sheila and the launcher, a client whose deck is already built now says so on
the first line, and the input, Lift Matrix and other-program checks are skipped — nothing is
going to read those inputs. Client 1075 went from eight lines to four, and from seconds of
share reads to 0.01s.

Aaron, 2026-10-02: "I'd think the BUILT check would be first. We don't need to check for
components if it's already built."

The skipped checks are the slow ones: the ODD extract's month at source, the ARS workbook, the
DCO, the Lift Matrix window and, for a combined deck, every other program's data. They were
being read to answer a question nobody asked about a deck that already exists. A rebuild runs
all of them — `all_checks` only short-circuits when the deck is built AND no rebuild was
asked for, and `ars_launcher.py build` passes `--rebuild` through.

`built_line` is now its own function so the line can lead the list rather than close it.

### 2026-10-02 — Obsidian is out of deck production

Summary: The project no longer names Aaron's Obsidian vault, its paths, or the script that
read it. The facts those notes carried are unchanged — they are about Aaron's client book,
which is a real record whatever application holds it — and nothing in a build ever read it.

Aaron, 2026-10-02: "remove references to Obsidian from the RPE project deck production."

- `scripts/obsidian_roster.py` removed. It read 61 client folders out of the vault for a
  one-time reconciliation on 2026-09-01 and nothing imports it; it is in git history if the
  check is ever wanted again.
- `CLAUDE.md`'s writing-style rule pointed at `Claude/Operating Instructions.md` in the
  vault. The banned words were already listed here in full, so the pointer bought nothing
  and a rule whose source sits outside the repo cannot be checked from inside it.
- `clients.md`: the CashPlease roster's provenance, three roster notes, the 2026-09-01
  reconciliation record and gaps 2 through 7 now say "the client book" and name no
  application, no vault path and no reader script. No fact changed, no gap was dropped —
  they are open questions about a client record, and they stay open.
- `build/cashplease_pipeline/cp_extract.py`: the `NAME_OVERRIDES` provenance comment.

Verified after the edits: `read_roster` still parses 55 clients and `read_cashplease_roster`
19 rows, with 1539 still carrying its "ARS-ICS-MRPC-CP section" row. `clients.md` is a build
input, so a wording pass over it is not a documentation-only change.

### 2026-10-02 — Sheila answers a refused request instead of dropping the connection

Summary: When Sheila refused a request (for example one without its access token), the
caller sometimes got a dropped connection instead of the refusal. Sheila now always sends
the answer. A test that failed now and then on a busy machine was caused by this.

Aaron asked to look into the Sheila token test that failed once in a full run
(`test_the_api_refuses_a_call_without_the_token`). The test was right; the server was not.
`do_POST` answered 403 before reading the request body, and on Windows a socket closed with
unread data is reset. The caller got `ConnectionAbortedError` in 28 of 2,000 tokenless POSTs,
and in 127 of 2,000 with a 100 KB body. Under a loaded full suite that occasionally hit the
test's one tokenless POST. `do_POST` now reads the body first, capped at `MAX_POST_BYTES`
(1 MB; larger is refused 413), then checks the token. 4,000 of 4,000 now answer 403. Tests:
`test_a_refused_post_is_answered_not_reset` (300 refused 100 KB POSTs, all answered) and
`test_a_post_over_the_size_cap_is_refused`.

### 2026-10-02 — Product Mix and Excluded Accounts count one book, and it adds up

Summary: The two account slides disagreed. Product Mix counted every account except closed
(71,466 on client 1539) while Excluded Accounts counted only the open ones (66,462), and the two
eligible counts were two apart. Both slides now count the same accounts, and on Excluded
Accounts the outside-ARS and ARS-eligible figures add up to the total above them.

Aaron, 2026-10-02: "The number of accounts (excluding closed) differs between slides. Make those
numbers flow better. I'd expect to see the same number of Open accounts on either slide, and then
the ARS eligible accounts and the outside ARS accounts should sum to the total open accounts."

Each slide was right on its own terms, which is why this survived two deliberate decisions in
opposite directions: Product Mix moved to the excluding-closed population on 2026-08-28 because
the status-Open count understated ARS's coverage, and Excluded Accounts was scoped to strictly
OPEN accounts on 2026-08-29 because a dormant account is not an answer to "why is this open
account excluded". Neither reading is wrong alone. Read on consecutive slides they cannot both
stand, because a reader's first move is to subtract one from the other.

The excluding-closed population wins, per Aaron, and Excluded Accounts now counts it:

- Its population is every account the shared classifier does not call closed — the same
  population, through the same classifier, that Product Mix counts.
- "Account not open" joins product code, debit card and other as a REASON, first in the
  waterfall, so the other three bars read exactly as before (Client 1539: not open 5,002,
  product 22,473, no debit card 5,454, other 908 — 33,837 outside ARS, plus 37,629 eligible,
  = 71,466).
- Its eligible tile counts eligible accounts in that book, so it matches Product Mix's. The
  dormant-but-eligible accounts the core still flags (2 on 1539, 147 on 1204, 324 on 1509) are
  inside it rather than bridged by a footnote; the notes still name them. It used to count
  eligible accounts across the whole extract, closed ones included.
- Bar percentages are of that same book. Against the whole extract a bar read 17.5% under a
  tile saying 43% of the same accounts.
- Tiles 1 and 4 carry Product Mix's wording as well as its figures, so the two slides compare
  like with like.

Product Mix's table said "Open" over a column counting dormant and inactive accounts too, and
totalled as "Total — open accounts" — the same mislabel the tile above it was fixed for in
August, left in the table underneath. Now "Accounts" and "Total — excl. closed".

Added with the fix (CLAUDE.md: add the check that would have caught it):

- `validate_deck.account_population_findings` FAILs a deck whose Product Mix and Excluded
  Accounts slides state different totals or different eligible counts, or whose outside-ARS
  and eligible figures do not sum to the stated total. It FAILS rather than going quiet when
  it cannot find the tiles it reads, because a check that stops looking when a label is
  renamed reports a clean deck it never examined. It FAILs all 33 of the 2026.09 ARS decks,
  which is correct — they carry the split.
- `tests/test_account_population.py` runs both extractors over an ODD written for it, carrying
  the cases that pulled the slides apart: a dormant account the core flags eligible, and a
  closed one it also flags eligible. All five assertions fail against the old code. The
  synthetic ODD could not have caught this on its own — its `Elig` flag is only ever "Yes" on
  a status code of O or A, so the two readings agree on it by construction.

A general "one tile label, one figure" rule was written first and thrown away: 12-Month
Eligible Take Rate — Personal and — Business carry the same tile labels over different
populations by design, so it failed correct slides, and it could not have seen this defect
anyway — these two slides disagreed about the wording as well as the number.

Not rebuilt: the 2026.09 decks already delivered. Any deck built from now on reconciles.

### 2026-10-02 — The user guide covers the Sheila CSMs open today

Summary: The ARS Deck User Guide now explains CSM Sheila properly: the cycle pill and how to
look at an earlier cycle, the Decks, Lift Matrix and Data Issues tabs, the row of links under
every client, and where a code sheet gets corrected. Re-released to CSM_Reporting.

The guide was written on 2026-09-16, when Sheila was one paragraph inside step 1 of the
double-click-the-.bat instructions. Since then she has gained the cycle picker (2026-10-02),
the Data Issues tab and the Lift Matrix tab (both 2026-09-25) and the shared links row, none of
which a CSM could read about anywhere. A CSM opening the Lift Matrix tab had no written answer
to the question that decides what they do next — whether exporting a matrix changes this
month's deck (it does not; Bradford loads it into the workbook). The sample console output also
still showed `period 2026.09`, which reads as a guide nobody has looked at since.

### 2026-10-02 — MRPC Program to Date and Current Program Status, from the weekly

Summary: MRPC Card Portfolio and Key Metrics are replaced by two slides built from the MRPC
Enrollment Summary weekly. "Program to Date" shows everyone enrolled since the start.
"Current Program Status" shows who is active now. The figures the old slides showed did not
agree with each other or with any current count.

Aaron: "what's the gap between Active Enrollments and Total Cards billed? Create one slide with
Program to Date Totals and another with current program status." Then: "go ahead with the two
new MRPC slides using the weekly."

The gap could not be explained, because neither figure was current. For 1539:
- Key Metrics' "Active Enrollments" (VIP `key_metrics.active_enrollments`, 4,396) carried no
  date or source.
- Card Portfolio's "Total Cards Billed" (VIP "Total Fees by Fee Charged", 6,729) counts
  accounts per fee amount over a window VIP does not state.
- Key Metrics' "Tier Mix (Program to Date)" was that same billing breakdown.

The weekly's own figures reconcile: 7,942 cardholders and 7,408 accounts enrolled to date;
2,755 active accounts and 2,825 active cardholders as of 9/27/2026.

- **Program to Date** (`status_slides.fill_program_to_date`): cardholders and accounts
  enrolled, and the take rate over open debit accounts (19.1%). Also the Platinum / Gold /
  Business mix from the weekly's TOTAL row (6,808 / 1,134 for client 1539). A "Who enrolled" panel
  shows primary / joint, new / existing account and employees (each pair sums to the
  cardholders), and new accounts opened that enrolled (3,019 of 26,898).
- **Current Program Status** (`status_slides.fill_current_status`): active accounts and
  cardholders, and cardholders enrolled in the last 12 complete calendar months (1,412,
  Sep'25–Aug'26). The weekly lists only months with an enrollment, so a missing month counts
  as none, not as a step back in the window. A chart shows every enrolled cardholder by status
  (active 1–90 / 91–180 / over 180 days, inactive). The callout gives the share still active
  (36%), the count past the 90-day trial (2,466) and the last complete month's new-account
  take rate. The notes state the one-count difference between the weekly's status rows and
  its own totals.
- **What is no longer on a slide.** VIP's active enrollments, program-to-date and trailing-12
  enrollments, and the card-billing breakdown (cards billed, monthly billing, average fee,
  cross-sale %) are kept in the Current Program Status notes, with the reason they are not
  shown. This replaces the 2026-07-25 rule to show VIP's Active Enrollments as-is. That rule
  defined active as past the 90-day trial, which the slide now shows from the weekly.
- **One reader.** `mrpc_weekly.py` holds the weekly reader that used to live inside
  `refresh_performance_dashboard.py`. The dashboard imports it, so the page and the deck read
  the weekly one way. `mrpc_charts_gen` swaps `chart_card_pie` / `card_types` for
  `chart_tier_donut` and `chart_status_bars`, drawn at their slot size. The MRPC template
  shell's two slides are retitled to match. A client with no tab in the weekly gets both
  slides with a sentence saying so, never zeros.
  Tests: `tests/test_mrpc_status_slides.py`.

### 2026-10-02 — Changing the cycle in Sheila threw an error

Summary: Picking a different cycle in CSM Sheila showed "Could not change cycle: Cannot set
properties of null". The cycle had actually changed; the error came from the redraw afterwards.
Fixed, and the page's own names are now checked by the test suite.

Two names in the new cycle code were only ever resolved when a CSM clicked, and both were
wrong: `$("#detail")`, an id this page does not have, and `load(true)`, where the function is
called `loadClients`. Each threw AFTER the switch had already happened, so the cycle moved and
the page then said it had failed.

`pickCycle` now reloads the list and re-draws the current tab through `setMode`, rather than
poking at one element — the open client's checks, the lift overview and the issue list were all
about the other cycle anyway.

Two checks were added, because this class of mistake is invisible to Python: the page is a
string, and a bad name costs nothing until someone clicks. One collects every id the script
asks for by name and fails if the page never creates it; the other reads the cycle functions
and fails on a call to a name the page does not define. Both were confirmed to fail on the two
real bugs and to be silent on the shipped page. The name check is deliberately scoped to those
functions: a regex cannot tell a call from CSS or an object key, and a check that cries wolf
over 2,000 lines of script would be switched off within a week.


### 2026-10-02 — MRPC 2026 revenue projection; MRPC chart text at slide size

Summary: MRPC Revenue by Year now projects the current year from the trend of the last six
complete months. The projected part is hatched on the 2026 bar, and the sentence beside the
chart gives the figures. MRPC chart text now reads at its set size on the slide; it used to
shrink to 7–11pt.

Aaron: "Add a revenue projection here based on the trajectory from the past 6 months." And for
MRPC Card Portfolio: "increase chart label font sizes here too."

- **Projection** (`revenue_projection.py`; `build_mrpc_gen.revenue_projection`). A
  least-squares straight line is fitted through the last 6 complete months of VIP Revenue by
  Month (after `complete_series`). It is extended through December, and any month below $0
  is floored at $0 and named in the notes. The projected year is the VIP year-to-date actual
  plus those months. It is computed once and stored as `revenue.projection`, so the chart,
  the narrative and the notes read the same figures. On the chart the projected remainder is
  a hatched, outlined segment on the YTD bar, with the projected total above it. The
  narrative sentence carries the window, the YTD actual, the projected remainder and the
  comparison to the prior year, worded by the +/-2% band. There is no projection when fewer
  than 6 complete months are on hand, or when the YTD bar does not end on the same month as
  the monthly series. The notes give the reason, and that the projection assumes the trend
  holds. 1539: $94.8K projected ($37.8K actual through May + $57.1K
  Jun–Dec), up 16.3% on 2025. VIP revenue currently ends at May, so Jun–Sep are projected
  though they have ended; the notes say so. Tests: `tests/test_revenue_projection.py`.
- **Chart text** (`mrpc_charts_gen.SLOT_IN`). Each figure was drawn 1.2–1.9x larger than its
  slot and shrunk to fit, so 13pt text landed at 7–11pt (the Card Portfolio legend at about
  8pt). Every chart on the deck is now drawn at its slot's size in inches, so the size set
  in the code is the size on the slide. The Card Portfolio donut and legend are re-set for
  that size (names 14pt, detail 12.5pt, centre 22pt/12pt) with wider legend spacing.
  Revenue by Month's value labels are 12pt so adjacent labels do not touch.

### 2026-10-02 — MRPC "Still Active" line drawn from real counts; Non-User vs Threshold test slide

Summary: The Still Active line on the MRPC Retention chart was invented. It is now drawn from
the VIP sheet's actual counts. A new opt-in test slide splits sustained ARS responder activity
into Non-User and Threshold offers, mailing by mailing.

- **MRPC Retention** (`mrpc_charts_gen.chart_retention`). The line read `still_active_approx`, a
  True/False flag, where it needed the `still_active` counts. Because that flag is False on
  every current sheet, the line fell back to 60% of enrolled on EVERY MRPC deck. For 1539, Jun'26 showed about 92 still active where the sheet says 124 of 153. It now draws
  `still_active`. A sheet without a count for every cohort month stops the build instead of
  getting an invented line. The notes list still-active / enrolled for each cohort. Found while
  answering Aaron's 90-day retention question; he approved the fix 2026-10-02. Tests in
  `tests/test_mrpc_charts.py` check the line against the sheet and check that a missing count
  stops the build.
- **Sustained Activity: Non-User vs Threshold** (`sustained_split.py`,
  `sustained_split_slide.py`). Aaron: "create a test slide showing Non User sustained usage and
  Threshold sustained usage split out." It sits after Sustained Respondent Activity by Mailing
  and uses the same definition of sustained, now in import-safe `sustained_split.by_mailing`,
  which `metrics_gen` also calls. The existing slide's figures are unchanged. The segment is the
  offer the account was sent (`<Mon> Mail`: NU, or TH-nn). If that is blank it falls back to
  `<Mon> Resp`. An unknown code goes into "other", is listed in the notes, and is never put in
  a segment. If NU + TH + other does not equal the mailing's total, the build stops. A mailing
  with no month after it yet is left off and stated. A segment under 30 responders is hatched.
  OPT-IN: the slide is added only with `RPE_TEST_SLIDES=1` or `RPE_JAMES_SLIDES=1`, so a normal
  monthly build is unchanged.

### 2026-10-02 — Revenue Guarantee becomes a P&L; CashPlease chart text at slide size

Summary: The Revenue Guarantee slide is now a standard P&L — revenue, each cost line, total
costs and profit, for the last complete month and the program to date — next to the
profitability callout and the gap to (or room above) the 2 : 1 guarantee. The CashPlease
charts' labels now read at about 12–14pt on the slide; before, they were 5–7pt.

Aaron: "The Revenue Guarantee slide needs its spacing improved." Then: "Redo this slide as a
typical P&L, but keep callout for profitability." And for CashPlease Loan Portfolio by Status
and Peer Comparison: "the chart fonts on this slide are too small."

- **Revenue Guarantee** (`revenue_guarantee_slide.py`). The cumulative-lines / two-bar chart and
  its four tiles are replaced by a P&L table and two callouts. The callouts show the
  profitability ratio and the surplus or gap, with the guaranteed minimum beneath them. The
  caption sentence (run rate, months to cover) is unchanged. The figures still come from the
  Actuals tab. `actuals_tab.read` now also returns each cost line between the "Costs" heading
  and Total Cost (`lines`), under the sheet's own labels, because the MM and SM shapes carry
  different ones. A line that is zero for the whole program is left off the table and named in
  the notes. A workbook with no Actuals tab gives a program-to-date P&L of revenue, total costs
  and profit. Spacing: the old subtitle wrapped onto a second line and ran into the tiles. It
  is shorter now, and every element is placed from the measured height at 16pt (the restyle
  floor), not from a fixed top. Carlito measures about 3% narrower than PowerPoint draws
  Calibri, so wraps are measured against a shorter line (`WRAP_SLACK`).
- **CashPlease charts** (`cp_charts.py`, `build_cp_gen.py`). Each figure was drawn 8–11" wide
  and then shrunk into a 4.5–8.5" slide box, so 10–11pt text landed at 5–7pt. The renderers
  now take the slide box in inches and draw at exactly that size (`AXIS_PT` 12, `LABEL_PT` 12,
  `VALUE_PT` 13). The Peer Comparison chart wraps long metric names. Loan Volume and the
  Overview cumulative chart had the same scaling and are fixed the same way. Picture positions
  are unchanged.

### 2026-10-02 — Sheila's cycle advances on the 1st, and you can look back

Summary: CSM Sheila now shows the current month as its cycle from the 1st, and the cycle pill
opens a menu for stepping back to an earlier month — the client list, the checks and a rebuild
all follow the month you pick. The links row under a client's name (code sheet, File Explorer,
data issues) is now the same on every tab, with the other tabs one click away.

Aaron: "sheila needs to auto-advance the cycle on the 1st, so today's should show october. Also,
make it so you can click the date and select previous cycles." And: "I like this row of links on
the Lift Matrix tab. Make that consistent across the tabs."

`cycle_period()` was the newest period of ANY ARS workbook in Inputs, so the tool sat on last
month's cycle until the data team's first workbook of the new month landed — on 2026-10-02 it
still read 2026.09. A cycle is a calendar fact; whether its workbooks have arrived is a separate
question the per-client checks already answer by name ("no 2026.10 extract at source"), which is
the right thing to see on the 2nd of the month rather than a dashboard quietly showing last
month's finished work. `newest_workbook_period` keeps the old reading for the checks that want it.

The pill is now a button. Its menu offers this month and every earlier cycle this pipeline has
anything for — a deck in Outputs or an ARS workbook in Inputs — newest first; months with nothing
behind them are left out, because offering a cycle that cannot be read or built is an invitation
to a blank page. Picking one drops every cached list and status (all of it was about the other
cycle) and names that cycle on the build command line, so a rebuild of a finished month cannot
land under this one. A queued job keeps the cycle it was asked for.

One selection per server, not per browser tab: Sheila is a localhost tool one person uses at a
time, and "which cycle am I working in" belongs to that work rather than to a tab.

The links row is one function used by all three tabs, and it leaves out the tab you are already
on instead of linking to itself — so from a data issue you can open that client's deck checks or
Lift Matrix, and from either of those you can see its issues.


### 2026-10-02 — Sheila's Data Issues show the ODD page's findings; the page keeps last month's clients

Summary: CSM Sheila's Data Issues tab now also lists what the ODD and Workbook Issues page finds on its own (Personal/Business flag scan, Mail Flags, trial run, Lift Matrix dates), and the RPE Client Performance page no longer drops clients whose files for the new month haven't landed yet.

Aaron: "the refresh for data issues should also refresh what's shown in Sheila." Sheila read
`gaps.json` and the dashboard's `dataset.json`, but the ODD page adds findings of its own that it
only ever wrote into HTML; on 2026-10-02 that was 28 Personal/Business flag findings (e.g. 1204's
65 unflagged accounts) that the page showed and Sheila did not. `odd_wb_by_csm.py` now also writes
`Build Artifacts/issue_pages/odd_findings.json` (only the items that did not come from
`gaps.json`, in Sheila's issue shape, built by `common.odd_findings`), and `issues_doc` reads it as
a third source, re-read when its file changes. A Lift Matrix window finding is skipped when the
dashboard's Lift Matrix flag already covers that client. Tests: `tests/test_sheila_issues.py`.

With the period on the calendar month, `perf_clients.share_reports` read only the 2026.10 folder,
which held 27 clients' first DCOs, and the page fell from 85 clients to 65. It now merges the
newest two month folders, the newer one's CSM and name winning. Nothing dropped; 1782 and 1790
appeared with their first DCOs. Test: `tests/test_perf_clients.py`.

### 2026-10-02 — Performance page period follows the calendar

Summary: The RPE Client Performance page now shows the current month as its reporting period; each row still shows its own newest figures, tagged with their month.

The page's period was the newest ARS workbook in `Inputs/`, so on 2 October it still read
"Reporting period 2026.09" because no 2026.10 workbook had landed yet (only DCOs). Aaron chose the
calendar month. `refresh_performance_dashboard.calendar_period()` is now the default; `--period`
still overrides. Nothing goes blank: every section already takes each client's newest workbook,
sheet, sidecar and deck at or before the period and tags rows older than it, so until October's
inputs land the ARS rows read 2026.09 and the deck roster shows October as not built.
`derive_period` stays for anything that needs the newest workbook month. Test:
`tests/test_refresh_performance_dashboard.py`.

### 2026-09-29 — Two James views that broke on clients other than client 1539

Summary: Two James review slides now handle clients with no respondent fees or only one measured mailing, so every sample client builds.

Building the Aaron & James mashups for 1549 and 1800 (the new views had only
been built for 1539):

- **Revenue per Fee Dollar by Mailing** stopped both builds: neither workbook books a respondent
  fee against any mailing, so the ratio was empty and the caption crashed formatting it. The
  slide now states "the workbook books no respondent fees against any mailing" instead, never an
  empty chart. Test: `tests/test_james_views.py`.
- **Responders vs Non-Responders by Mailing** read "In 1 of 1 mailings … runs from X to X" for
  Client 1549, which has one mailing old enough to measure; the validator failed it ("1 mailings").
  One mailing now gets its own sentence with its one figure.

The four mashups (1539, 1038, 1549, 1800) all build at 0 FAIL.

### 2026-09-29 — Outputs/Test Builds is for test decks, and never counts as a delivered deck

Summary: Test decks, such as the Aaron & James mashups, go in Outputs/Test Builds. Sheila, the delivery dashboard and month archiving ignore that folder, so a test deck never shows as a client's delivered deck.

Aaron: "i added a folder for test builds. Push the Aaron & James mashup tests here."

Every reader of `Outputs/` treats each subfolder as a CSM's (`rpe_env.output_decks`). A test deck
is named like a real one (`1539-2026.09-ARS-...`), so in a folder of its own it would have read
as client 1539's delivered September deck: "In Outputs" in Sheila, Built on the dashboard, and a
candidate for `promote_month`'s archiving. `rpe_env.TEST_BUILDS_DIRNAME` ("Test Builds") joins
`_OUTPUT_SKIP_DIRS` with the archive folders. Test: `tests/test_outputs_by_csm.py`.

### 2026-09-29 — "fewer than 1 swipe a month", not "1 swipes"

Summary: The Where the Balances Sit caption now reads "fewer than 1 swipe a month" instead of "1 swipes".

Found checking the rebuilt 1539 sample. The caption wrote its threshold with a fixed "swipes";
`combined_insight_slides.per_month` now makes the noun follow the number. Test:
`tests/test_balance_view.py`.

### 2026-09-28 — Data Issues: mark an item complete until a new workbook arrives

Summary: On Sheila's Data Issues tab each item can be marked complete. It stays complete until a new workbook arrives for that client, then comes back to be checked again.

Aaron: "on the Data Issues tab, I'd like to option to mark those items complete. They should stay
marked complete until we see a new workbook for that client, and then the status can be evaluated."

- Every item (issue-page issue, unmapped codes, Lift Matrix flag) has **Mark complete**. A mark
  records who, when, and the client's newest workbook in each of `Inputs/ARS Workbooks`,
  `Inputs/MRPC Analyses` and `Inputs/ICS Workbooks` at that moment.
- A marked item is left out of the list and the counts, and shown under a **Completed** chip with
  Undo. While the client's newest workbooks are unchanged it stays complete; when any is replaced
  by a newer file it comes back with "Marked complete <when> by <who>; a new workbook has arrived
  since (<file>). Check it again." Marking it again records the new workbook.
- An item is identified by the client, its kind and its own wording, so an issue re-worded by the
  next issue-page run is a new item.
- Marks are kept in `Build Artifacts/issue_pages/done.json` on the share, so every CSM's copy of
  Sheila sees the same marks; the file is merged on write. Tests: `tests/test_sheila_issues.py`.

### 2026-09-25 — Two James-view charts: a clipped legend and a legend over the bars

Summary: On the Revenue Build by Mailing and Where the Balances Sit review slides, the legend no longer gets cut off or covers the bars, and the charts use the full width.

Aaron: "work on additional optimizations ... making the slides clearer and easier to read, making
the charts large and balanced with the text." A read of every slide of the maximized 1539 deck,
rendered through PowerPoint, found:

- **Revenue Build by Mailing** (`insight_charts.build_chart`): the legend sat outside the plot on
  the right, was clipped at the figure edge ("$203K over 13 mo" lost its end) and squeezed the
  plot to 73% of the width. It now sits inside the plot's empty upper-left corner, on a white
  ground, at 12.5 pt, with labels shortened to "Jul 2025 · $203K, 13 mo"; the plot takes the full
  width.
- **Where the Balances Sit** (`insight_charts.balance_chart`): the legend sat on top of the
  bars. It now sits above the plot, in one row, at 12.5 pt.

Found and NOT changed in this pass, for a decision: the standard Responder Activity: Before vs
After (Mean) slide draws its two charts in about 60% of the slide width under a wide empty band
(its picture box comes from the ARS template, so the fix is a template and layout-baseline
change), and Overdraft Limits by Reg E Election and Where Reg E Opt-In Lags draw small panels
with much white space.

### 2026-09-25 — The 2 : 1 guarantee slide is back on every deck under 3 : 1; Sheila's change log shows summaries

Summary: Clients below 3 : 1 get the Revenue Guarantee slide in every ARS deck again, and Sheila's change log now shows a short summary of each update.

Aaron: "I do still want the two-to-one guarantee slide included for clients less than three-to-one,
period. Also, rewrite the change log shown in Sheila to show a summary of what was updated, not my
verbatim instructions."

- **Revenue Guarantee.** The merge earlier today had put the slide behind `RPE_JAMES_SLIDES` with
  the James views. It is not one of them: `build_ars_gen` builds it whenever
  `revenue_guarantee_slide.should_build` finds the client's ratio below 3 : 1, and skips it (and
  says so in the build log) at or above. The golden deck is unchanged (its synthetic client is
  above 3 : 1). A test pins that nothing gates it on the James switch.
- **Change log in Sheila.** Every entry now starts with a `Summary:` line in plain language, and
  Sheila shows that line: in the header's What's new and at the head of each entry on its change
  log page. Sheila's page also leaves out the quoted request paragraph and the inline attributions
  ("(Aaron, …)"), which stay in CHANGELOG.md as the record. An older entry without a Summary line
  shows its first paragraph that is not a quote. Entries from 2026-09-21 on were given summaries.

### 2026-09-25 — Faster: Sheila's status checks, and the monthly build three clients at a time

Summary: Sheila's client status checks are about twice as fast (a workbook is read once and remembered), and the monthly batch build now builds three clients at a time.

Aaron: "continue to find ways to optimize Sheila and the entire RPE build process." A profiling pass
(1705 and 1156, the largest extract, 251 MB) found a client build is mostly CPU
in about twelve child processes that each read the ODD again, not share I/O (metrics_gen: 118 s
from a local copy of 1156's extract against 126 s from the share), and that Sheila opened each
workbook twice through two readers. Two changes now; the in-build ones wait for the James-slides
merge, which touches the same files.

- **Sheila reads a workbook once for both the Lift Matrix date check and the lift views.**
  `lift_values.read_workbook` now also returns the `lift_window` reading, and inside Sheila
  `ars_launcher._window` answers from the stored read (`workbooks.json`, keyed by size and modified
  time), installed with the share caches. `ars_launcher.py build` runs as its own process and never
  sees it, so a build's checks still open the file. The lift folder on the share is made once rather
  than on every call (39 times per overview), and `deck_status._mtime` / `_same_file` join the
  60-second share cache. Measured on 1705, 1539, 1204 and 1453: a cold status check 3.8-6.5 s ->
  2.2-3.4 s, a repeat 1.7-2.6 s -> 0.7-0.9 s; the lift overview 5.5 s -> 4.5 s. `WORKBOOK_VERSION`
  is 2, so every stored read was redone once (64 s, the first time only).
- **`build_month.py --jobs N` builds N clients at once (default 3).** Clients share nothing: each
  has its own folder and log, and `sweep_temp` only removes scratch older than six hours. Three, not
  the machine's 22 cores, because every build reads its extract from the share at about 3 MB/s.
  Progress prints as each finishes; `_results.json` keeps roster order. `--jobs 1` is the old
  one-at-a-time run.

### 2026-09-25 — Sheila: a Data Issues tab, and each client's code sheet one click away

Summary: New Data Issues tab listing each client's known data problems and their fixes, and an "Open code sheet" link on every client page.

Aaron: "build a new tab into Sheila with the data issues identified for each client" and "create a
link on the individual client pages that links to the code sheet saved in the inputs folder."

- **Data Issues tab.** One card per client, filtered by the CSM picker and the search box, with
  All / Blockers / Decisions / Gaps / Warnings / Codes and Lift Matrix chips. It finds nothing
  itself; it shows what two existing checks wrote, each with its own date, because they refresh on
  different days:
  - the issue pages' list (`Build Artifacts/issue_pages/gaps.json`: severity, program, issue, fix),
    as of the last `build_issue_pages.py` run (2026-09-21 today);
  - the morning dashboard's checks (`perf_dashboard/dataset.json` `actions`, from `perf_actions`):
    codes the client's code tables do not map, Lift Matrix filename flags, and what could not be
    checked.
  It re-reads either file only when it changes.
- **Code sheet link.** The Decks and Lift Matrix client pages, and every Data Issues card, carry
  "Open code sheet" (opens the client's newest sheet in `Inputs/Code Sheets` in Excel) and "Show it
  in File Explorer", plus a link to the client's data issues. A browser page cannot open a local
  file itself, so Sheila opens it, as it already shows decks in File Explorer. The file is found by
  client number on the server, never from a path the page sends; the newest is chosen by the data
  team's stamp in the name, and Excel lock files are skipped. The folder listing is kept until the
  folder changes.

### 2026-09-25 — Eighteen more of James's views, and the gap branch merged (opt-in; merged to main 2026-09-25)

Summary: 29 of James Gilmore's views are now available in the ARS deck (18 of them new), switched on only for review builds while we choose which to keep.

Aaron: "work on incorporating more of James's slides. We'll need to add in as many as possible
and then we'll edit down from the maximized copy."

`feature/james-deck-gaps` (through 8320b88) is merged onto main. The swipe-tier floor was
already on main (276d115), so main's `metrics_gen` is kept. **The Revenue Guarantee slide was made
opt-in with the James views too** (reversed the same day: see the entry above): the branch built it on every ARS deck under 3 : 1, which would
have changed the default monthly build before Aaron signed it off. Remove the `RPE_JAMES_SLIDES`
test in `build_ars_gen` to put it back on every deck.

Eighteen new REVIEW slides under `RPE_JAMES_SLIDES=1`, taken from the gap list in the "James vs
Aaron Decks" comparison and James's slide catalogue (`ars/deck/headlines.py`). They are in
`james_views.py` (figures), `james_view_charts.py` and `james_view_slides.py`:

| Slide | James's view | Source |
| --- | --- | --- |
| Revenue per Fee Dollar by Mailing | pnl | Workbook rollup: income, respondent fees and responders per mailing |
| Offer Segments per 1,000 Mailed | segments / segment_traj | ODD Mail/Resp codes; interchange at the workbook rate |
| Response by Offer Number | ladder_waves | ODD: first-time vs repeat met goals, rate by offer number, rung climbed |
| Responders vs Non-Responders by Mailing | per_mailer | ODD, before_after windows per mailing |
| What a Response Is Worth | responder_value / revenue_frames | Pooled difference x workbook Interchange Rate, beside booked revenue |
| Tier Movement by Response | tier_movement | ODD, a year apart, by response group |
| First Swipes: Program and Organic | activation_split | ODD first swipes, new vs mailed-first vs on their own |
| Where Card Spend Goes | card merchants | The ODD zip's monthly transaction file, SIG/PIN by MCC group |
| How the Money Moves | book and flow | Same file, every rail (1539's carries ACH and check) |
| Where Cards Lag | leaks / no_card | ODD by branch; value at the workbook rates |
| What a Card and an Opt-In Earn | value | ODD x workbook Interchange Rate and NSF Fee, 100% collection |
| Value by Account Age | value_ladder | Same, by tenure |
| Accounts Under Stress | concurrent_stressors | ODD: fading card spend, NSF/OD, balance drawdown |
| Branch Value per Account | branch_value / divergence | Same rates, by branch |
| Reg E Elections Over Time | Reg E 24-month trend, opt-in flips | Every month's Reg E Desc (now projected by `read_odd`) |
| Program Cascade | cascade | ODD counts, workbook booked revenue beside them |
| Where Accounts Close | attrition_branch | ODD, 12-month closure by product and branch (150+ floor) |
| Card Spend Before a Close | months_of_warning | ODD, closers vs open card holders in the same months |

Money is priced only at the workbook's own Interchange Rate and NSF Fee
(`lift_values.workbook_assumptions`); a client without them gets the slide saying so. Activity
windows read `month_complete` (1539's Aug 2026 NSF/OD month is left out and stated). A closer is a
card user by spend, not by the snapshot's Debit? flag: only 44 of 1539's year of closers still
carried the flag against 2,019 that swiped in the year before closing.

**Not built, and why:** the guarantee deferral tracker, outside-product / competitor / flight-risk
views and their lists (James's dictionaries and competitor config are not on the share), the
deposits chapter (`Inputs\Deposits` empty), interchange scenarios by rail (no per-rail rate), ICS
behaviour vs non-ICS (no ICS account list matched to the ODD), the penalty box (the suppression rule
is in no file this pipeline reads), PFI tiers (no definition to follow), account-level lists
(privacy; not deck content). Cumulative reach and repeat-responder depth were not rebuilt: the
appendix's Program Reach and Depth of Engagement slides already carry them.

Sample: `Build Artifacts\james_max_2026.09\1539\`, 84 slides, 0 FAIL / 43 REVIEW. Default builds
are unchanged: the golden deck still has 49 slides.

### 2026-09-25 — The Lift Matrix distribution counts NH

Summary: In the calculated Lift Matrix, NH accounts (eligible, no debit card) now count in the distribution, so the eight segment shares add to 100%.

Aaron: "recalculate the distribution including NH accounts."

The distribution was each segment's share of the card holders, with NH at 0% as in the workbook's
file. It is now each segment's share of every ARS-eligible account, NH (eligible, no debit card)
included, so the eight shares add to 100%, and NH's share goes into the file Bradford loads instead
of 0%. The DDA values and the matrix do not change; the seven card-holder segments' shares read
lower than the workbook's by NH's share. 1705: 13,534 eligible accounts, NH 13.4%, NU 16.0% -> 13.8%,
26 Plus 46.6% -> 40.4%. 1539: 37,629, NH 9.0%, NU 23.3% -> 21.2%, 26 Plus 39.0% -> 35.5%.
`SCAN_VERSION` is 5.

### 2026-09-25 — Sheila reads a workbook's Lift Matrix again only when the file has changed

Summary: The Lift Matrix tab opens in seconds instead of over a minute: a workbook is re-read only when the file has changed.

Aaron: "only rescan workbook lift matrix values if the file has changed since the last scan, that
should speed things up."

The Lift Matrix tab reads every ARS client's newest workbook (0.4-2 s each over the share). Sheila
kept those reads only while it ran, so each start, and each CSM's own copy, read all of them again.
Each read is now stored in `Build Artifacts/lift_values/workbooks.json` against the file's size and
modified time, and a workbook is read again only when either changes, or when the reader itself
changes (`lift_values.WORKBOOK_VERSION`). The file is on the share, so one CSM's reads serve every
copy of Sheila. Measured on 2026-09-25 across 49 ARS clients: 75.7 s for the overview with nothing
stored, 9.4 s from a fresh start with the reads stored. What remains is listing each client's files
on the share, not reading workbooks.

### 2026-09-25 — Lift Matrix: business accounts, an independent NH, 100% collection, the outlier cap as a variable, Recalculate, Export

Summary: The Lift Matrix now values business accounts too, gives NH its own value, defaults OD collection to 100%, lets you choose the outlier cap, and has Recalculate and Export this matrix buttons.

Six changes from Aaron the same afternoon, all in `lift_values` and Sheila's Lift Matrix tab.

- **Business accounts are valued; eligibility is the only account filter** ("change the calculate
  to include business accounts, but base the calculation only on ARS eligible accounts"). It was
  consumer only. The debit card is still required for the seven swipe segments, on purpose: counting
  eligible accounts with no card (1,809 on 1705, 3,370 on 1539) put them all in NU, which then read
  27% / 30% against the workbooks' 15% / 23%. Adding the eligible business card holders (135 and 921)
  keeps every segment within about a point of the workbook's distribution. Sheila shows the
  consumer / business split.
- **NH has its own value** ("with the ODD we should be able to calculate an independent NH value").
  NH is the eligible accounts with no debit card, valued on their own spend and NSF/OD items under the
  same cap, at 0% distribution as in Bradford's file. It carried NU's value before; workbooks already
  differ (1204: NH $0.84, NU $1.55). A client with no card-less eligible account falls back to NU's
  value and the page says so.
- **Collection defaults to 100%** ("default the collection rate to 100%"). It was 80%.
- **The outlier cap is a variable** ("Add the 99% percentile option as a variable at the top"):
  `WINSOR_PCT` (0.99) at the top of `lift_values`, and an Outlier cap field beside the three rates:
  95th, 97.5th, 98th, 99th, 99.5th percentile or no cap. The scan values every segment at each option,
  so choosing one never re-reads the ODD and no account-level figure is stored. `build_lift_matrix`
  takes `--winsor`.
- **Recalculate** ("we need an option to recalculate when the variables are changed too"). The page
  recalculated on every keystroke. Now a change greys the figures out, says they are for the previous
  values and holds Export until Recalculate (or Enter), so a matrix is never exported at values other
  than the ones shown.
- **Export this matrix replaces Approve** ("Instead of Approve this matrix, use Export this matrix").
  One click records the export in `Build Artifacts/lift_values/<id>-<period>-exported.json` and
  downloads the Excel file; the page then shows when it was exported, with Download again. The server
  still serves the file only for exactly what was recorded. An `-approved.json` written by the
  previous release (1526 has one) is not read as an export; export it again.

Measured at the new defaults (workbook rates, 100% collection, 99th percentile), new vs the current
workbook matrix. 1705: NH $0.52 ($1.92), NU $1.29 ($1.92), 1-5 $6.66 ($7.14), 6-10 $14.76 ($14.44),
11-15 $13.35 ($15.41), 16-20 $19.43 ($16.83), 21-25 $21.95 ($24.02), 26 Plus $28.89 ($28.34). 1539:
NH $2.38 ($0.92), NU $0.73 ($0.92), 1-5 $5.03 ($4.95), 6-10 $12.28 ($11.86), 11-15 $18.37 ($17.21),
16-20 $23.38 ($21.59), 21-25 $26.44 ($24.63), 26 Plus $31.21 ($28.66). 1539's NH sits above its NU:
its eligible card-less accounts carry more NSF/OD items than its card holders who do not swipe.
`SCAN_VERSION` is 4, so every stored ODD scan is read again.

### 2026-09-25 — build_lift_matrix is a wrapper over lift_values; lift_extract retired

Summary: The command-line Lift Matrix tool now uses the same calculation as Sheila, so both give the same file.

Aaron: "retire build_lift_matrix.py and have it use lift_values."

`build_lift_matrix.py` carried its own valuation: a `.pkl` from `lift_extract.py`, every
card-holding eligible account with business included, 12 months with no completeness check, an
optional book-wide trim and 100% collection by default. Next to Sheila's `lift_values` that was two
valuations of one matrix. It is now a command-line wrapper over `lift_values`:

    python build/ars_pipeline/build_lift_matrix.py <ODDD.zip> <id> "<client>" <yyyy.mm> <out dir|.xlsx>
        [--workbook <ARS workbook>] [--ic-rate] [--nsf-fee] [--collection]

The rates default as in Sheila, and with no NSF/OD fee from any source it stops and asks for
`--nsf-fee`. On 1705 it writes the same values Sheila shows, to the cent. A hand run has no approval
step, so check the values it prints against the current matrix before sending.

`lift_extract.py` is deleted. Its ODD reader (`open_source`, `find_header`) moved into
`lift_values`, the only thing still using it. `tests/test_nsf_is_items.py` now pins the
"MTD is items, priced once" contract on `lift_values`.

### 2026-09-25 — Lift Matrix: current and new side by side, approve, then download

Summary: A client's Lift Matrix page shows the current and new matrices side by side with the change and the step between segments, and the Excel file for Bradford is downloaded from the page.

Aaron: "When the lift matrix is calculated, I want it shown side by side with the previous matrix,
and the value difference between segments shown, and also show the current and new lift grids.
When the matrix is approved it'll allow you to download the file with the lift matrix values."

- The client page shows each segment's distribution and DDA value, current and new, the change, and
  the **step from the segment before** in both. Below it, the **current and new lift grids** side by
  side. The current grid is read from the workbook's Lift Matrix MM block as written, not re-derived.
  New cells are coloured against the current ones.
- **Approve this matrix** records the rates, the ODD landing and the values in
  `Build Artifacts/lift_values/<id>-<period>-approved.json`. Only then does **Download the Excel
  file** appear, and the server serves it only for exactly the approved rates from the ODD now in
  Inputs. Change a rate after approving and it has to be approved again.
- The file is **downloaded, no longer written to `Outputs/`**, which holds finished decks only.
  Its layout matches the client 1705 example cell for cell (text, number formats, bold, merges), now
  including the accounting format on the empty half of the lift triangle.
- Negative lift between segments is allowed (Aaron), so the page no longer warns about it.

### 2026-09-25 — Sheila builds a client's Lift Matrix

Summary: New Lift Matrix tab: every client's current matrix, a new one calculated from the client's ODD with editable interchange rate, NSF/OD fee and collection rate, and the file for Bradford in his format.

Aaron: "add functionality to Sheila to build client Lift Matrix for ARS", and "create a tab in
Sheila showing the lift matrices across clients, and the current calculated lift matrix. To have
the lift matrix implemented we email them to Bradford in this format (but use our standard naming
convention)."

Sheila has a **Lift Matrix** tab next to Decks. It lists every ARS client's current matrix (the
Revenue Segmentation DDA values its newest workbook carries, with the window and an Expired tag)
and, once the client's ODD has been read, the matrix calculated from it. A client's page shows the
calculated segmentation beside the current one, the lift triangle, and three editable rates, and
**Save the Lift Matrix** writes `<id>-<yyyy.mm>-ARS-<Client> ARS Lift Matrix.xlsx` to the client's
`Outputs/<CSM>/` folder in the layout of the file Bradford loads (Client 1705 CU Lift Matrix
Values.xlsx). What it was made from goes to `Build Artifacts/lift_values/<id>-<period>-saved.json`.
SM clients are listed as "SM model: no Lift Matrix" and are never read or saved (Aaron: "Client 1075 and
Client 1038 are on the SM model that doesn't use the lift matrix"); their workbooks carry an empty
template Lift Matrix MM tab, which now reads as no matrix rather than a current one.

The valuation is `build/ars_pipeline/lift_values.py`, one definition:

- **Consumer accounts only** — `Business? = No`, debit card, ARS eligible. Business accounts are
  neither valued nor counted in the distribution.
- **Segment** on mean swipes per month over the last 12 **complete** months, rounded down into the
  band (the deck's rule, 2026-09-22).
- **Outliers**: each account's spend and NSF/OD items are capped at the **99th percentile of its
  own segment**. The 95th was tried and rejected: NSF/OD items sit on few accounts, and on 1539 and
  1705 it took 26-48% off each segment's items where the 99th takes 2-13% (spend 1-4%). 26 Plus is
  valued on its 26-30 swipe accounts, as `build_lift_matrix` already did.
- **Rates**, each editable and each shown with its source: IC rate = the workbook's Interchange
  Rate (Actuals MM, newest month), else 60 BP; NSF/OD fee = the **most common per-item fee** in the
  ODD's `Fees1` column when the extract carries it (Aaron: "For clients with tiered or multiple OD
  rates, we need to use the most common value"), else the workbook's NSF Fee × the monthly OD item
  counts, else nothing — Sheila asks rather than guess; OD collection rate = 80%.

None of the 83 extracts in `Inputs/ODDD/` on 2026-09-25 carries a `Fees1` column (nor does any
transaction file), so every client is valued from the workbook's NSF Fee today. The reader takes
either a dated `<Mon> Fees1` per month or one undated `Fees1`.

The calculated matrix is NOT smoothed. A segment valued below the one before it (Client 1705 11-15 at
$11.57 under 6-10 at $12.55: fewer NSF/OD items per account) puts a negative lift in the file, and
that is allowed (Aaron: "Negative lift between segments is allowed"). Live workbook matrices carry
the same thing (client 1765 16-20 under 11-15, client 1441 26 Plus under 21-25).

### 2026-09-25 — The source watch fires once a morning

Summary: The morning source check now runs once at 08:00 instead of hourly until noon. If the VPN is down at 08:00, run it by hand once it is up.

Aaron: "let's run this source watch just once per day in the morning."

"RPE Source Watch" fired at 08:00 and then hourly for four hours — five fires a morning, with
`--once-daily` making every fire after a successful one exit at once. It now fires once, at
08:00. `register_watch_task.ps1 -RetryHours` defaults to 0 instead of 4, so the checked-in
script and the registered task agree; `-RetryHours 4` puts the old window back.

The retries were not decoration, so what they covered is worth naming:

- **A fire Windows created suspended** (2026-09-09, -10, -11, -18, -19: zero CPU, no modules
  loaded, killed at the execution limit) is still covered — by the watchdog, which recognises
  that signature, kills the tree and restarts the task.
- **A morning off the VPN is not covered any more.** The run goes, finds the shares
  unreachable, reports it and finishes, so there is no stuck process for the watchdog to
  recover — it logs "needs a human look" and stops — and no later fire to go and look. That
  day gets no copy, and `Inputs/` stays where yesterday left it. Run the watch by hand once
  the VPN is up. This is the case that had just happened: on 2026-09-25 the 08:00, 09:00 and
  10:00 fires all found the shares down, and under the new schedule only the first would have
  gone.

The 50-minute execution limit is unchanged. It was sized to clear before the next hourly fire;
with no next fire it is kept because a run that has not finished in 50 minutes is stuck rather
than slow, and the watchdog wants the slot cleared.

### 2026-09-23 — The run record does not live on the share any more

Summary: The morning check now records that it ran even when the VPN is down, so an off-VPN morning is no longer mistaken for a stuck run.

Aaron: "fix the run record flaw."

`source_watch_runs.json` was kept in `Build Artifacts/` with the rest of the morning check's
bookkeeping — on the share. On 2026-09-22 and -23 the 08:00 runs found the VPN down, could not
write a byte anywhere, and left no trace that they had run at all. `run_health` then read
"never", and the watchdog went hunting for a suspended process that did not exist and logged
**"needs a human look"** twice, when the true answer was "off VPN, nothing to do".

A record of WHETHER SOMETHING RAN cannot be stored on the resource whose absence is the most
common reason it did not.

- The record is written to `%LOCALAPPDATA%\RPE\` (the home directory elsewhere; never a temp
  dir, which is swept), and mirrored to the share when the share answers, for the dashboard and
  for anyone reading from another machine.
- `read_runs()` takes the NEWER of the two: a machine off the VPN for a day holds the newer
  local record, a fresh checkout has only the shared one, and neither is authoritative alone.
- `save_report` no longer dies on a share it cannot write to. That was the other half of the
  same flaw: the unguarded write killed the run one line BEFORE the stamp that would have
  recorded it, so the morning that most needed recording was the one that recorded nothing.

The tests are sealed off from the machine's own record: an un-isolated test would read the
developer's real one and pass or fail on whether the morning task had run today.


### 2026-09-22 — Swipe averages round down into their segment

Summary: Accounts averaging between two swipe tiers (5.5 swipes, say) now land in the lower tier instead of 26+. This changed the swipe-tier figures on every 2026.09 ARS deck, which were rebuilt.

Aaron: "round swipes down into the nearest segment."

`metrics_gen.tier` bands an account on its THREE-MONTH MEAN swipe count, against inclusive
integer ranges (`1..5`, `6..10`, …). An average between two bands — 5.5, 10.4, 20.2 — matched
none of them and fell through to the `26+` catch-all at the end of the loop. On 1539
that is **1,381 of the 15,676 accounts in `26+`, 8.8% of the top tier**, averaging fewer than
26 swipes, with the middle tiers short by those same accounts. The Lift Matrix reads its
per-tier values off these buckets, so the effect is not confined to the tier table.

The mean is floored into its segment first. 5.5 swipes is a 5-swipe account, and the bands
stay the plain integer ranges they read as.

**This moves client-facing numbers** on the swipe-tier table, the ranking by tier and anything
read off them. Every 2026.09 ARS deck was rebuilt the same night.

### 2026-09-21/22 — Filling the gaps against James's deck (branch `feature/james-deck-gaps`)

Summary: Ten views from James Gilmore's deck built for review (revenue guarantee, revenue build by mailing, swipe tier migration and others), plus three fixes to earlier James views.

A night's work on the gap list from the "James vs Aaron Decks" comparison. Everything below is
on the branch and **opt-in**: `build_ars_gen` adds these slides only under `RPE_JAMES_SLIDES=1`,
so the monthly build is unchanged. They are REVIEW slides — each one's speaker notes carry the
source, the method and the open issues in full, deliberately blunt (Aaron: "you can be obvious
about issues").

**One defect found that moves client-facing numbers, and needs a decision.** The swipe-tier
bands in `metrics_gen` are inclusive integer ranges (`1..5`, `6..10`) tested against a
THREE-MONTH MEAN, so an account averaging 5.5 swipes matched no band and fell through to the
`26+` catch-all at the end of the loop. On 1539 that is **1,381 of the 15,676 accounts
in `26+` — 8.8% of the top tier — averaging fewer than 26 swipes**, with the middle tiers short
by those same accounts. The Lift Matrix reads its per-tier values off these buckets. Fixed
by flooring the mean into its segment — the 2026-09-22 entry above, which reached main ahead of
the rest of this branch; `combined_insights.swipe_tier` re-implements the same rule and a test
pins that the two agree.

Three defects from the comparison's own issue list, fixed:

- **Revenue by Mailing's per-month line** ranked mailings with 1–5 booked months above mature
  ones — revenue per responder is highest in a mailing's first months, so the newest offer
  peaked the line while the caption beside it read "6 or more months booked". The line now plots
  mature mailings only.
- **Card Account Health** put two denominators on one slide: the tile read "card holders at
  risk" over bars whose shares were of every eligible account. Card states are now shares of
  card holders; "No card" says on the bar that it is a share of eligible accounts.
- **The ARS Scorecard's first-year closure row** was compared with the 12-month closure rate of
  all accounts — a different measure on a different population, so "behind" meant nothing. It is
  compared with the same measure at the median reporting branch, and left off below three
  reporting branches.

Nine new views, each with tests:

| View | What it answers | Source |
| --- | --- | --- |
| Revenue Guarantee | The 2:1 guarantee as figures: program cost, the guaranteed minimum, revenue, the surplus or the gap and the months to cover it | ARS workbook |
| Revenue Build by Mailing | How each mailing got to its total, by months since the drop | Workbook rollup |
| Where This Month's Revenue Came From | Which mailings the newest booked month's revenue came from | Workbook rollup |
| Revenue per 1,000 Offers | What a mailing earned for the offers it sent | Workbook + ODD |
| Where Take Rate Lags / Where Reg E Opt-In Lags | The book cut by tenure, age, balance and product, with the lagging pockets named | ODD |
| Swipe Tier Migration | Where card holders sat a year ago against where they sit now | ODD |
| PIN and Signature Mix | The routing mix by month and each rail's ticket | ODD |
| Overdraft Limits by Reg E Election | Limit coverage and NSF/OD items, by election | ODD |
| Responders vs Their Own Segment | The control comparison split by pre-mailing tier | ODD |
| Where the Balances Sit | Balance concentration, and the top-decile cards that barely swipe | ODD |

Supporting changes: `read_odd`'s column projection now keeps DOB, Avg Bal, the product columns,
MTD and OD Limit (without MTD and OD Limit the overdraft view read 0.0 for every account — a
slide of zeros that reads as a client with no overdrafts rather than a reader with no columns);
`odd_rows` gained `routing()` and `od_limit()` accessors; the golden deck is 50 slides.

**Deliberately not built:** anything needing files that are not on the share — the deferred
expense tracker behind James's monthly guarantee table, the transaction-file views (dictionary
and competitor config absent), the deposits chapter (`Inputs\Deposits` empty), and his
interchange scenarios (no rate table). The Reg E what-if is stated in accounts only for the same
reason: the ODD carries overdraft ITEMS but no fee dollars, so a money figure there would be
invented.


### 2026-09-21 — The CashPlease marketing emails are their own input kind

Summary: Bradford's CashPlease marketing emails (monthly CSVs and per-client workbooks) are now collected automatically into Inputs/CashPlease Marketing.

Aaron: "add a kind for the loan marketing emails." Eight `<id>_<Client>_Loan_Marketing_Emails.xlsx`
attachments from Bradford's "CashPlease Marketing eMails" thread were reported by the morning mail
step and left in the mailbox, one per client, because their names carry no period and so read as
"does not match the `<id>-<period>-<kind>` convention".

That thread carries TWO families, and the reported eight were the smaller one. The monthly data is
`<id>_<Client>_<MM.YYYY>_Loan_Marketing_Emails.csv`, 0.3 to 30 MB per client per month, and the mail
step could not see those at all: it takes only `.xlsx`/`.xlsm` attachments.

Both now classify as kind `CP marketing` (`mail_sources.CP_MARKETING`) and file to
`Inputs/CashPlease Marketing/`; only Bradford may send them, as with his other kinds. A `.csv` is
accepted only when it is one of these (`CSV_KINDS`) — every other CSV these senders attach is not an
input. `cp_marketing_parts` is the one reading of both names, and reads `09.2026` as period
`2026.09`. Inputs holds the newest month per client, as it does for every other input: 10 CSVs
(September for eight clients, August for 1131 and 1734, who had no September send) and the eight
workbooks, 46 MB in all.

The folder stays in `NOT_SCANNED_KINDS` — no reader globs it — so `watch_sources` prune reaches it
through `PRUNE_ALSO_KINDS` instead, and drops a superseded month the same way it drops an old DCO.
The undated workbook has no newer version and is never pruned.

Two smaller fixes in the same pass. `newest_only` could not order two files that carry no period or
stamp, so it kept whichever the scan reached first — Inbox or Archive, by luck; `_is_newer` breaks
that tie on when the message was SENT. And a failed save printed the bare word FAILED
(`outcome.split(":")[0]`), so the error was dropped and nothing recorded why — it now carries its
reason into the morning report.

No deck reads these files yet, so no slide changes. Tests: `tests/test_mail_sources.py`,
`tests/test_watch_sources.py`.

### 2026-09-21 — The watchdog asks the run record, and looks every half hour

Summary: The watchdog now checks every 30 minutes each morning whether the source check actually ran, and restarts it if Windows left it stuck.

Watched live: the 09:01 and 09:06 fires of the morning task were both created SUSPENDED (zero
CPU, zero handles, 1.8 MB — the interpreter never started), while the same command started by
hand ran fine. The watchdog would not have touched either: it judged by the report's age, and
the 08:00 run's report was 52 minutes old — perfectly fresh — so the morning's copy would simply
never have happened.

- `watch_sources --check-today` exits 0 when a run REACHED THE SHARES today, read from the run
  record the runs stamp themselves. `--check-stale` (26-hour view) is unchanged.
- The watchdog asks that instead of reading the report's mtime, and falls back to the report
  when a checkout has no such flag. Its messages say "no run has reached the shares today".
- It now fires every 30 minutes for 4 hours from 08:20 (`register_watchdog_task.ps1
  -RepeatHours`), so a fire created suspended at 09:00 is cleared within half an hour rather
  than waiting for tomorrow.

Tests: `--check-today` over the record (including "off VPN today does not count"), and that the
watchdog asks it and still carries the report fallback.

### 2026-09-21 — The morning check saves its scan before the copy, and gets two hours

Summary: The morning source check saves its findings before copying files and may run up to two hours, so a slow morning no longer leaves no record at all.

The 08:00 source check produced NOTHING on 2026-09-18, -19 and -20: no report, no log entry,
no inventory. Two faults, not one. Windows created the 09-18 and 09-19 runs SUSPENDED (the
watchdog found them at 0 CPU / 0 handles and killed them — the 09-18 one was still sitting
there 24 hours later); the runs that did execute outran the task's 30-minute execution limit
on a slow share, and because the report was written only AFTER the copy, prune, referrals and
branch-name steps, a kill part way left no trace at all — indistinguishable from never having
started.

- `watch_sources.save_report` now writes the report, the log block and the inventory as soon
  as the SCAN is done, before the copy. The steps append to the log when they finish and the
  report is rewritten whole. Tests: a run killed mid-copy still leaves its report and
  inventory; the finished report carries one header, not two.
- The task's execution limit goes from 30 minutes to 2 hours (`register_watch_task.ps1`); today's
  run took 14 minutes, and a weekend's copy is slower.
- The watchdog moves from 08:15 to 08:45 (`register_watchdog_task.ps1`) and treats a report up
  to 2 hours old as fresh, so it judges a run that has had time to write its scan rather than
  one still in the copy.

Both tasks re-registered on this machine 2026-09-21.

### 2026-09-17 — A branch named Marshall is not March (correction)

`periods.parse_month` accepted any 3-9 letter word with a year and checked only its first three
letters, so "Marshall" read as March. With branch names now on the charts, client 1745's label
"Marshall\n74" parsed as Mar'74 and the month-axis guard stopped the build (`charts_gen`,
2026-09-17). A word must now be a month name (abbreviation, full name, or "Sept"). Nothing that
parsed as a real month before parses differently. Test: `tests/test_periods.py`.

### 2026-09-17 — CSM Sheila answers from memory and refreshes behind the page

Aaron: "work on ways to make Sheila's GUI refresh faster." The data root is a network share where every stat,
listing and open is a round trip, and the client list and a client's checks asked it the same questions over
and over: the list ran a `mkdir` on `Build Artifacts` and read a launcher result once per client (50 mkdirs,
2.3 s, for a folder that already existed), and one client's checks made 286 share calls, 157 of them an
`isfile` per file landed on the client reports share. Nothing changes what the page reports, or what a build
checks: `ars_launcher.py build` runs as its own process and reads everything fresh, as before.

- **The client list is served from memory.** Only the first request waits. After that the stored list comes
  back at once with its age ("List as of …", and a Refresh link), and it is rebuilt in the background when it
  is older than 60 s, when Refresh is clicked, or when a build finishes. Builds this server ran — Building,
  Queued, Error and the deck a finished build put in Outputs — and the Lift Matrix tags are laid over the
  stored list on every request, so they never wait for the rebuild. The page shows the last list it had
  (sessionStorage, labelled "Saved list … Updating…") while it loads. A rebuild that fails, or that suddenly
  finds no ARS workbooks at all, keeps the previous list and says the update failed.
- **A status older than ten minutes is shown at once, marked "checking again", with its Build buttons held**
  until the fresh check replaces it, so an old "ready" cannot be built from while a STOP may be on its way.
  "Check again" is still a full fresh read. A client whose list row changes (a deck in Outputs, a send
  recorded, a last build) has its stored status dropped; a check that started before a build finished is
  not stored.
- **Share answers repeated within a check are kept for 60 s, in the web server only**: reachability of the
  shares and the CSM ODD folders, the report folders in Inputs, the VIP manifest, the cycle period and the
  CSM List row. "Check again" reads past them.
- **Fewer round trips everywhere:** `rpe_env.build_artifacts` makes its folder once per process;
  `output_decks`, `report_dirs` and `deck_status._source_reports` read each folder with one listing instead
  of a stat per entry; launcher results are read only for clients with a launcher folder, several at once,
  and re-read only when the file changed. The server's warm-up checks four clients at a time.

Measured on Aaron's machine, same session, share calls counted in every thread (wall times swung 10x between
runs on the share today, so the call counts are the steadier figure):

| | Before | After |
| --- | --- | --- |
| Client list, first request | 267 calls; 34-91 s | 45 calls; 1.1-50 s (once per server start) |
| Client list, every later request | 267 calls; 8-160 s | 0 calls; 0.00 s (4-6 ms over HTTP); rebuilt behind the page with 23-24 calls |
| A client's status, first view | 286 calls; 6-45 s | 82-88 calls; 2-30 s (usually already done by the warm-up) |
| A client's status, later views | 0 calls within 10 min, then 286 calls while the page waits | 0 calls (13 ms over HTTP); past 10 min shown in 66 ms while 53-88 calls re-check it behind the page |
| "Check again" | 286 calls; 2-24 s | 97 calls; 2.6-30 s |

### 2026-09-17 — Take rate and Reg E slides: full-width branch charts; branch names on every branch chart

Aaron approved both on the test branch, then: "Yes, add to main" and "Main decks use names (numbers
where no name is known), wrapped to fit ... Long names will need to be shortened to fit the slide
axis labels."

**Layout** (`build/slide_geometry.py`, the one geometry contract). 12-Month Eligible Take Rate
(Personal, Business): the selection sentence moves from the slide face to the notes, the tiles are
1.05" tall instead of 1.45", and the branch chart runs the full width (12.3 x 3.70). Reg E Opt-In —
All Personal / Opened in Last 12 Months: donut, legend and sentence share one band across the top
and the branch chart runs full width beneath (12.3 x 3.10); selection sentence to the notes. The
charts render at those boxes' aspect (`charts_gen` DIM image11/14/16, the business chart via
`slide_geometry.CHART_DIMS`). STYLE.md's "selection on the slide" gives way on these four slides
at Aaron's direction; the selection is still on record in the notes.

**Branch names** (`metrics_gen`). Every branch series is relabelled from
`Inputs/Branch Names/branch_names.csv` when most of the deck's branch ids have a name; a branch with
no name keeps its number, and the monthly take-rate table keeps branch-number order. Names are
shortened once (`chart_lib.short_branch_name`), so charts, tables and captions agree, and the axis
labels wrap to two lines and size to the bar slot, with an ellipsis as the last resort
(`chart_lib.branch_tick_labels`). With names on the charts, the Branch Reference appendix slide is
no longer added.
The 12-Month Take Rate by Branch table widens its Branch column to the longest name, measured in the
bundled font. **New gate check** `validate_deck.table_label_fit_findings`: a table whose first-column
label wraps and pushes the table past the slide FAILs. It is the defect the first names build shipped
without failing: Great Lakes' "Member Contact Center" wrapped to three lines and the table ran to
about 8.6". Placeholder names from a source ("N/A", "NULL", "NONE") are never used. The geometry
contract parks the selection line at the foot of these slides and `slide_geometry.selection_to_notes`,
called by the builder, moves it to the notes, so the template shell still satisfies the contract.
Tests: `tests/test_table_label_fit.py`.

### 2026-09-17 — Transaction files stored zipped

Aaron: "Zip all the txn files so they read faster." `Inputs/Txn Files/<id>/` held 405 raw
transaction files, about 48 GB, read over the share. Each is now `<original name>.zip` beside
where it was, one file per zip with its original timestamp (`scripts/zip_txn_files.py`). A zip
replaces its original only after its size and CRC match the original and it decompresses cleanly.
402 of the 406 files are stored zipped, 48.2 GB down to 11.6 GB (24%); a full read of one took
4.2s instead of 7.4s.

**Four files could not be stored zipped and are still raw** (1200's 2025.02.07 and 2026.06.01
monthlytran, 1745's 2025.10.03 and 2026.03.02 transaction). Every byte of those archives reaches
the file handle and `fsync` returns, and the file is 0 bytes the moment it is closed on the share.
A zip built locally and copied over is emptied the same way, whatever its extension, and so are
bzip2 and lzma archives of the same rows, so it is the content being rejected by a security agent
on this machine or the share — nothing in this code, and nothing a retry fixes. The originals are
kept, the script reports each one, and `open_txn` reads them as they are.

No deck reads these files, and no slide or figure changes. The only scripts that open them are in
`z-legacy - do not use`, and they were left alone. Any new reader goes through
`rpe_env.txn_files()` / `rpe_env.open_txn()`, which read the zipped or the raw form, and an old
raw path still opens its zip. `Txn Files` is a new input kind, `Txn`, in `NOT_SCANNED_KINDS`, so
neither `report_dirs()` nor the watcher's copier and pruner looks inside it. Test:
`tests/test_txn_files.py`.

### 2026-09-17 — The business take-rate chart renders in Carlito on every deck

`build_ars_gen` set the chart face only on the Monthly Summary path, so on every MM deck the
"12-Month Eligible Take Rate — Business" chart (drawn by `chart_lib.branch_chart` from the builder,
not from `charts_gen`) fell back to matplotlib's DejaVu Sans. `branch_chart` now sets Carlito
itself through `rpe_env.use_font`, which raises rather than substitute.

### 2026-09-17 — Reg E "Anything else" reads as opted out (correction)

**A client-facing number moves.** Aaron: "Reg E Anything Else assigned to Opt-Out, Accepted = Opt-In,
Declined = Opt-Out." `odd_rows.rege_label` counted 1217's "Anything else" as not
applicable, which left those card holders out of the opt-in rate's base; they now count as opted
out, so client 1217's opt-in rate falls. "Accepted" and "Declined" were already read that way by
pattern; they are now exact entries. Test: `tests/test_rege_label.py`.

### 2026-09-17 — No trend line over a partial month; white space under the CashPlease Overview tiles

Aaron: "don't draw trend lines over partial months." The CashPlease Loan Volume by Month chart
hatched the part-month bar but ran the principal-advanced line into it, so September 1-11 read as a
drop from $9K to about $4K. The line now stops at the last complete month; the partial month keeps
its hatched bar and count (`cp_charts.monthly_volume_chart`). The ICS section-intro motif's
cumulative line stops the same way when the referral trend's last month is partial. The ARS, MRPC
and dashboard series already end on the last complete month (`build/month_complete.py`). Test:
`tests/test_partial_month_lines.py`.

Aaron: "add whitespace below the navy callout boxes by moving everything down 1/4"." On the
CashPlease Program Overview slide the chart label, cumulative chart, commentary box and cohort note
all sit 0.25" lower (`build_cp_gen.py`, `OV_DROP`).

### 2026-09-17 — CashPlease settings for 68 clients; prepaid finance no longer reads "N/A%"; September pill fits

Settings records: `Inputs/Product Settings/` went from one file (1632) to 68, exported from an
all-clients pull of the Business Utilities CashPlease records (`C:\Data Pipelines\Product
Settings\Inputs\CashPlease`, Aaron: "copy it to Sheila's inputs folder"). Test accounts and the 18
clients with no loan settings recorded get no file, so they keep getting no settings slide.

Three rendering defects that the wider data exposed on the first 2026.09 modules (Aaron: "build
the CashPlease modules for my clients"), all in `build_cp_gen.py`:
- **Prepaid finance charge** appended "%" to anything not ending in one, so slides read "N/A%
  (standard & MLA)" (1750, 1771), "6% / $25 max%" (1131), "6% up to $25 MAX%" (1770) and "$20%
  standard · $0% MLA" (1564). `_as_pct` now signs a bare number only, and the new `_as_charge`
  shows N/A/0 as "None" (a lone "None" drops the "(standard & MLA)" tail).
- **Four differing loan types** were lower-cased ("22% easy std · 23% manual mla"); they now keep
  "Easy Std / Manual MLA".
- **The content-slide date pill** is 2.70" wide (was the 2.35" `shapes.pill` default): "PTD ·
  September 13, 2026" is 2.16" of Montserrat 12pt in 2.15" usable and wrapped onto two lines on
  every content slide. It grows leftward into the gap after the title.
Tests: `test_cp_settings_slide.py` pins all three. Rebuilt 1131, 1564, 1750, 1770, 1771 — 0 FAIL,
0 REVIEW. Re-assembled the combined decks 1539 (ARS-ICS-MRPC-CP, 72 -> 73 slides), 1632 and 1734
(ICS-CP, 1734 19 -> 20) from the same ARS/ICS/MRPC decks they shipped with and a fresh CP section
(`Build Artifacts/cp_settings_2026.09/`): the only validator differences are the four CP pill
wraps gone; qa_all GATE PASS.

### 2026-09-17 — Comparisons use complete months only

Aaron: "Don't calculate YoY or comparisons on partial months, only use complete months." 1539's 2026.09 NSF/OD Activity slide said "-98% Items YoY (Aug 25 → Aug 26)". Its ODD extract was pulled
09/04/26 and carried whole August swipes and spend (1,104,224 swipes against 1,103,258 in July), but only
390 NSF/OD items on 290 accounts for August against 19,451 on 4,480 in July. The YoY, both NSF/OD tiles and
the chart's last bar all read that half-loaded month as a collapse.

**One definition, `build/month_complete.py`.** A month is incomplete for a measure when the data was
pulled before it ended (the ODD member's `(MMDDYY_HHMMSS)` stamp, a weekly's "Report Generated" date, a VIP
sheet's `data_pull`), or when its total is below half the median of the six months before it. Only
trailing months are judged, at most two, and only where the baseline median is 50 or more (a count floor;
small MRPC enrollment counts have real zeros). Evidence: over every ODD extract on hand (83), the trailing
three months of swipes, spend, NSF/OD items and NSF/OD accounts read 51% of baseline or more everywhere
except 1539 (2%) and 1774 (5%), both August NSF/OD.

**What moved.**
- ARS `metrics_gen`: judged per measure family. NSF/OD series, `nsf_last_*` tiles and `nsf_yoy` end on
  the last complete NSF/OD month; the left-out month is kept as `nsf_excluded`, never charted. The swipe-tier
  3-month window and the before/after windows use months complete in swipes, spend AND NSF/OD; the dot plot,
  sustained windows and the new-vs-book usage tiles use the last complete swipes+spend month
  (`activity_month`); Reg E vintage NSF/OD items per month use the last 12 complete NSF/OD months.
- ARS `ticket_calc`: the same call, so the Average Ticket window equals the swipe-tier window; a response
  window cut short now divides by the months it has, not by 3.
- ARS `build_ars_gen` / `charts_gen` / one-pager / performance dashboard: the workbook's Key Trends spend
  series (Spend YoY, monthly spend, card growth, the chart, the span caption) ends on its last complete month.
- Slides say it: the NSF/OD caption adds "<Mon YYYY> left out: incomplete in this extract.", its tiles name
  the month they show, the swipe-tier and Average Ticket captions name a left-out month, and the notes carry
  the figures behind the call and the months each YoY compares. No slide is dropped or zeroed.
- CashPlease `cp_extract`: a `*` month roll-up for a month that had not ended at report generation is held
  out of `monthly` (`monthly_in_progress`). None does today. The dashboard's `complete_months` now calls the
  shared rule.
- MRPC: `performance_vs_goal` and `revenue.by_month` are trimmed to complete months before slides 5 and 8
  average, peak and range them, with the exclusion in the notes (none today: the Sep pulls end Jul 26 / May 26).
  The enrollments subtitle, notes and chart legend said the last month "is a partial month" unconditionally;
  they now say it only when VIP flags `partial_last`.
- ICS: Results by Branch notes state that the YTD referrals include the month to date. VIP's branch counts
  cannot be split by month, so the pace figure is unchanged; this is the one comparison still on a partial month.

**1539, 2026.09 extract (rebuilt metrics in `Build Artifacts/complete_months_check_2026-09-17/`):**
Items YoY -98% (Aug 25 → Aug 26) → +10% (Jul 25 → Jul 26); tiles 390 items / 290 accounts → 19,451 / 4,480
(July 2026); swipe-tier window Jun–Aug → May–Jul 2026 (NSF/OD column 10,944 → 15,872); Average Ticket window
Jun–Aug → May–Jul; Reg E vintage items per participant up 0.02-0.10 per band. Before/after, dot plot and
usage tiles unchanged. No other 2026.09 ARS deck has a month this rule excludes.

### 2026-09-17 — Questions & Discussion carries the cover's month

Every 2026.09 ARS deck in Outputs — 33, the combined decks built on an ARS shell included — read
"<Client>  •  July 2026" on Questions & Discussion under a cover reading September 2026. `build_ars_gen`
swapped the cover's month but only the client NAME on the closing slide (by index, `S[30]`), so the template
shell's month rode through. It now swaps the whole "<client>  •  <month>" line to `PRESENT_MONTH`, resolved by
title, and a template that changes that line misses the swap gate. ICS, MRPC and CashPlease already wrote the
same month on both slides, and `assemble_combined` keeps the base program's cover and closing slide, so
fixing ARS fixes the combined decks.

New gate check, `validate_deck.closing_month_findings`: FAILs a deck whose Questions & Discussion line names
a different month or client than the cover. It FAILs all 33 of those decks, and passes every template shell
(both slides carry the dummy July 2026) and the 16 ICS / MRPC / CashPlease 2026.09 decks. The 33 decks need a
rebuild to pick up the fix.

### 2026-09-17 — The ILS DDA count is saved from Charles's weekly email automatically

Aaron: "Update the ILS DDA count from Charles's email with subject 'ILS Management Server DDA
Count'. Our CSI Email Monitor task can do this as part of its checks." `scripts/ils_dda_count_mail.py`
takes the newest such email (from charles.baker or velocityalerts) out of Outlook over COM and saves
its body as `Inputs/CashPlease/ILS-DDA-Count-<sent date>.txt`, the file `build_cashplease.py` reads
for the loans-per-DDA denominator. The CSI Email Monitor's runner calls it before its Claude step,
so the ~280 counts are copied, not retyped by a model. It saves only a body that parses to a table,
and a week already saved with a different table is reported and left alone (compared as parsed
counts, so `&amp;` versus `&` in a client name is not a difference). 2026-09-17 saved: 232 clients
with a count, 45 NULL.

### 2026-09-17 — A branch-name dataset in Inputs, kept by the morning source check

Aaron: "create a branch mapping data set in inputs and update it when new branch names are
discovered." `Inputs/Branch Names/branch_names.csv` holds one row per name a source has given a
client's branch number (client, number, name, source, source file, first and last seen); nothing
is removed. `watch_sources.py --branch-names` (now in the scheduled task) adds names from each
client's Charts workbook, Branch Results tab, and from the ICS referrals pull's VIP branch names.
A Charts file is tied to a client only when exactly one client's whole name fits its filename
("federal credit union" read as FCU, "credit union" as CU); the rest are reported for a row in
`charts_files.csv`. `branch_names.client_map(id)` reads it back: the Charts name wins, VIP fills
numbers the Charts file lacks, and a number one source names two different ways is left unnamed
("North Shore" and "North Shore Branch" count as one). First run: 1,638 names for 78 clients;
Client 1539 gets names for all 18 branch numbers its ODD uses, where its Charts file had 15.
Nothing in the monthly decks reads it yet. Tests: `tests/test_branch_name_dataset.py`.

### 2026-09-17 — The morning source check keeps the ICS referrals query current

Aaron: "For the ICS query we need to pull that list periodically. Automatically update the query
during the morning file scan to only pull from the last scan to now, then dedup any overlap."
`watch_sources.py --ics-referrals` (now in the scheduled task) runs `scripts/ics_referrals_pull.py`:
each result saved as `Inputs/ICS Referrals/ics_referrals <date>.csv` is merged into
`ics_referrals.csv`, and `ICS Referrals - new since last pull.sql` is rewritten with `@since` set
to the day of the newest referral merged. Overlap is removed per referral (client, account, issue
date): the newer pull's rows replace the older's, which also keeps the query's branch-join
duplicates from stacking up across pulls. A result whose header or column count is not the
query's (SSMS does not quote a comma in a name) is reported and not merged. The query moved into
the repo as `scripts/sql/ics_referrals_all_clients.sql`. Tests: `tests/test_ics_referrals_pull.py`.

### 2026-09-16 — Six views from James Gilmore's deck, opt-in (`RPE_JAMES_SLIDES=1`)

*Merged into main 2026-09-17 (Aaron: "merge the test branch into main"). Still opt-in: without
`RPE_JAMES_SLIDES=1` no deck changes. Its take rate / Reg E layout and branch names were already
on main by then, in `slide_geometry` and `metrics_gen`, so the branch's own copies were dropped.*

**Branch `test/james-aaron-combined` only; not for delivery.** Aaron: "create a test branch that
combines ideas from both my and James's decks, produce a sample." With `RPE_JAMES_SLIDES=1`,
`build_ars_gen` adds six slides; without it the build is unchanged (the template baseline does
not move). Figures come from the ODD and the ARS workbook the build already reads:

- **Revenue by Mailing** (after Mailing Response Summary) — each mailing's booked incremental
  revenue from the workbook's All Months Rollup MM sheet, with revenue per month booked; a
  workbook without the sheet says so on the slide.
- **Responders vs Mailed Non-Responders** (after Before vs After by Offer) — difference in
  differences. The responder side is the Responder Activity slide's own figure (the build stops
  if the two drift); the control is accounts mailed the same drop that did not meet the goal.
- **Card Account Health** (after NSF/OD Activity) — eligible personal accounts by card-spend state
  (active, declining, cooling, dormant, never used, no card), ratios of the last 3 months to the 3
  before.
- **Take Rate and Reg E Opt-In by Branch** and **Branch Scorecard** (after Reg E by Vintage) — on
  the deck's own definitions, so the Total row reconciles to Program Overview and First-Year
  Closure (pinned in `tests/test_combined_insights.py` against the synthetic ODD).
- **ARS Scorecard** (before Key Takeaways) — each measure against its own comparator; status
  ahead / within 2% / behind from Aaron's +/-2% band, glyph plus colour.

New: `build/ars_pipeline/combined_insights.py` (import-safe computations),
`insight_charts.py` (renderers), `combined_insight_slides.py` (slide insertion).

### 2026-09-16 — ICS per-account subtitles: the worked example is the client's first cohort

The subtitles on "Interchange Revenue per Account per Month", "NSF/OD & Other Fees per Account per
Month" and "Spread Revenue per Account per Month" explain the chart with one cohort. Its label,
account count and months open were literals from the reference client — "Nov 25 ... / 19 / 8" — on
every full (non-referrals-only) ICS deck; the interchange one was literal down to "$398.47 = $2.62",
and the other two put the client's own dollars over the literal divisors. 1776 (2026.08)
printed "Nov 25: $3,693.10 / 19 / 8 = $24.30" while its first cohort was Dec 25 with 103 accounts.
New `build_ics_gen.cohort_example` reads the label, accounts opened and months open from the sheet's
first cohort (months open is `ics_charts_gen._months_open`, what the chart divides by), with each
slide's own series for the dollars. Because the caption's length now follows the data, the NSF/OD
subtitle opens "NSF/OD + other fees ÷ ..." instead of "(NSF/OD + other charges) ÷ ...": at
$123,456.78 / 1,234 the old wording overran its box and the validator failed the deck. Charts and
tiles are unchanged. `tests/test_ics_cohort_example.py` builds a synthetic full deck and checks each
example against the sheet, and checks a wide first cohort still passes `validate_deck`. Full ICS decks
already built carry the literal example and need a rebuild to correct it.

### 2026-09-16 — CSM Sheila shows what's new and links the change log

The page header has a "What's new" menu with the five newest entries of this file (date, title and the first
paragraph) and a "Change log" link to the whole file, rendered at `/changelog` (Aaron: "Add a link to the
change log at the top of Sheila's page, and show the last 5 updates"). `release_launcher.ps1` now copies
`CHANGELOG.md` beside the released code so the page reads the released version.

### 2026-09-16 — Contact Us card names the managing CSM; ICS Direct Mail New Accounts slide

**Contact card** (Aaron: "The contact card should always show the managing CSM"). Every deck's Contact Us
card was one CSM's static card: the ARS, MRPC and CashPlease template shells carried it and the builders
kept it, and ICS read it from the sheet. The card is now the client's managing CSM (`Client CSM List.csv`),
with that CSM's row in `CSM Contacts.csv`, resolved by `rpe_env.csm_contact` and written into the shell
cards by `shapes.fill_contact_card`. A CSM with no phone gets no phone line. A client with no CSM, or a CSM
with no row, stops the build rather than falling back to another CSM. Standalone ICS decks always carry the
Contact slide and add the ICS program contact, Cindy Draper, as a second card (Aaron: "Add Cindy on ICS";
her row added to `CSM Contacts.csv`); combined decks keep the base program's single card. The 24 2026.09
ARS decks in Outputs for other CSMs' clients carried Aaron's card and were rebuilt.

**ICS direct mail** (Aaron: "Direct mail should get its own slide"). A sheet's `direct_mail` block (from
`Inputs/ICS Direct Mail/`) renders as "Direct Mail New Accounts" after Results by Branch: a monthly chart,
program-to-date and latest-month callouts, and the top branches. Those accounts are a different channel and
are never added to referral figures (1776: 384 accounts, Apr'25 – Aug'26). VIP decks without
direct-mail data are unchanged (1676, 1549, 1075 rebuilt before and after).

### 2026-09-16 — ICS section from local files when there is no VIP sheet (1776)

New `build/ics_pipeline/ics_local_sheet.py` builds the ICS client sheet from the referral detail export
(`Inputs/ICS Referrals`), the current-period ICS workbook, the ICS Charts Goals tab and the direct-mail
list (`Inputs/ICS Direct Mail`, recorded, not rendered). `build_month.build_client` falls back to it only
when the VIP sheet is missing; what the files cannot supply (month to date, mystery shop, referred
accounts by product, contacts) is omitted, never zeroed, with the reason in the sheet's provenance.
`build_ics_gen` notes name those files and say "not VIP", the date pill uses the last referral date, and
goal tiles and columns are dropped when no goal is on file. VIP decks are unchanged (1676 and 1549
rebuilt before and after, identical). New `rpe_env.INPUT_KIND_DIRS` kinds `ICS referrals` and `ICS
direct mail`, both unscanned (hand-landed, member-level). The legacy `.xls` referral export is read with
xlrd or, without it, an Excel-converted copy in `Build Artifacts/ics_local_sheet/<id>/`.

**Fix (every ICS build):** a full ICS build with no Contact slide wrote `slide27.xml` twice — the Summit
slide took a static slide's part name, which the package check caught on 1776. Slide parts are now
renumbered before the Summit is inserted; `tests/test_ics_local_sheet.py` pins it.

Open for Aaron (1776): the Charts Goals Total row says 48/month but the branch goals sum to 80 (80 used);
169 pre-2025 referrals on the Charts tab are not in the referral file; the workbook's 2,575 accounts do
not reconcile to 2,280 referrals + 384 direct-mail accounts; whether direct mail gets its own slide.

### 2026-09-16 — CSM Sheila offers an ARS-only or a combined deck; 1776 is on ICS

**Two builds** (Aaron: "add a second Create button so the CSM can elect to build an ARS only deck, or a
combined deck for whichever products have the appropriate data"). `ars_launcher.program_availability`
decides, per clients.md program, whether its data is on hand this period: ICS from its VIP sheet or,
without one, the local ICS workbook and referral files (`ics_local_sheet.available`); MRPC from its
VIP sheet. When any is available the client page shows a second button, "Build combined (ARS + …)",
which runs `ars_launcher.py build <id> --combined`; programs without data are named as left out.
Any CSM may now choose a combined deck; for Aaron's multi-program clients the combined deck is the
only build offered (an ARS-only deck must not replace his combined one). A combined deck also passes
the package-integrity check before it goes to Outputs, and delivering either kind archives the
client's other ARS-bearing deck for the month, so a client has one deck per period.

**1776 is on ICS** in clients.md (Aaron: "Add ICS, but don't pull from VIP"), built from
James Gilmore's ICS workbook, referral detail and direct-mail files rather than a VIP sheet.

### 2026-09-16 — The last two build files left in the temp folder are removed too

A 1539 build died in `build_ars_gen.py` with "OSError: [Errno 28] No space left on
device" while saving its phase deck, with C: at about 6 MB free and several ARS builds running.
The fix below covered the scratch *directories*, but two scratch *files* were still written
straight into `%TEMP%`, where `temp_dir` never sees them and `sweep_temp` (directories only)
never removes them:

- `build_ars_gen.py` copied the template shell to `%TEMP%\_<id>_ars_work.pptx` and never deleted
  it. It now lives in the build's `ars_assets_` scratch dir, removed at exit.
- `build_cp_gen.py` saved `<deck>.__full.pptx` to `%TEMP%` and deleted it only if `strip_dead.py`
  succeeded, so a failed strip left it behind. It is now written inside a `TemporaryDirectory`
  block, removed however the block ends.

`tests/test_temp_cleanup.py` only looked for `tempfile.mkdtemp(`, which is why neither was caught.
It now also fails on `mkstemp`, `gettempdir()`, `NamedTemporaryFile(delete=False)`, a
`TemporaryDirectory` outside a `with` block, and `extractall` (whole-zip extraction) anywhere in
`build/` or `scripts/`; and it checks that the extracted ODD is gone once the process exits and
that both `resolve_csv` functions go through `rpe_env.extract_odd_csv`. Path-only change: no
slide, figure or source note moves.

### 2026-09-16 — Build scratch is removed; every build sweeps the temp folder first

The C: drive reached 0.11 GB free and two Reg E rebuilds (1192, 1554) died with "No space left on
device". Every ARS build unzipped the ODD extract (up to 1.8 GB, plus the month's transaction file
beside it) into `oddd_*` / `oddcsv_*` folders and rendered images into `ars_assets_*` /
`ars_phase_*`, and none of them was ever deleted: 1,241 folders, about 180 GB, back to 2026-08-31.
They were cleared by hand (older than 2 hours only).

- `rpe_env.temp_dir(prefix)` is now the only way the pipeline makes build scratch; it is removed
  when the process exits.
- `rpe_env.extract_odd_csv` extracts only the ODD member of the zip, not the transaction file.
- `rpe_env.sweep_temp()` removes pipeline scratch older than 6 hours (left by a crashed or killed
  build); `build_month.build_client` — and so `ars_launcher` and CSM Sheila — run it first and log
  what they removed (Aaron: "make sure temp drive cleanup is part of the process").
- `tests/test_temp_cleanup.py` fails if any build or scripts file calls `tempfile.mkdtemp` directly.

### 2026-09-16 — Reg E opt-in read as zero for "Opted In / Opted Out" extracts (correction)

**A client-facing number was wrong.** `metrics_gen.regd` recognised only "opt in / opt-in / optin",
so extracts worded "Opted In" / "Opted Out" put every open personal card holder in "no election".
1776 shipped Reg E opt-in at 0.0% on all five Reg E slides and Program Overview (the
extract's latest month has 12,967 opted in, 30,941 opted out, 8,892 default); James Gilmore's deck
for the same client showed 21.1%, which is how it surfaced. `oddd_optimize.classify_rege` read the
same files correctly: two definitions of one rule that had drifted. 16 decks in Outputs carried a
misread Reg E base: 1038, 1192, 1217, 1520, 1537, 1542, 1554, 1652, 1673, 1745, 1759, 1765, 1766,
1776, 1798, 1799.

**Fix.** `build/ars_pipeline/odd_rows.rege_label` is now the one reading, used by both. New wording
mapped with Aaron (2026-09-16): Yes/Y → Opt In; No/N, Revoked → Opt Out; Failed to Respond, No
Decision, Did Not Reply, D → Default; Ineligible, Exempt, "Tracking Type N Does Not Exist", "No
Vaule - No Reg E", "Anything else" → not applicable.

**The check that would have caught it.** `metrics_gen` now stops with a POSSIBLE DATA ISSUE when the
latest Reg E column carries wording no mapping covers, instead of counting it as no election; and
`tests/test_rege_label.py` fails if either file carries its own wording rule again. The synthetic
fixture's unmapped "Undetermined" became "Opted In" (unmapped handling is tested directly).

### 2026-09-16 — ARS Revenue Lift Matrix drawn as a heat grid; caption example is 1-5 → 11-15

**What the slide renders changed (every MM deck).** `render_lift.py` drew two plain tables (the matrix
and the Revenue Segmentation block). It now draws the matrix as a heat grid in the house chart style,
with impossible moves shown as a dash, and the segmentation block as bars of monthly value per card
account with each tier's share of cards (Aaron: "swap the heat grid into render_lift.py for all MM
decks"). No figure moved: both halves read the same lift.json as before, at the slide's picture aspect.

**The caption's worked example changed** (Aaron: "use 1-5 to 11-15 as the example in the bottom
text"). It was Non-User → 26+ written as an equation; it is now "a 1-5 account ($x a month) that moves
to 11-15 ($y) adds $z a month", and that cell is outlined orange on the chart. `render_lift.example_move`
is the one definition; a matrix without that cell falls back to its largest move. `render_lift.py` is
import-safe now so `build_ars_gen` can share it. Tests: `tests/test_render_lift.py`.

**No selection line on the slide** (Aaron: "remove the selection text on the lift matrix slide"). The two
chart titles inside the picture say what the grid and the bars show, and the window is on the pill; the
template's subtitle shape is removed, not blanked, and the build stops if it cannot be found.

**The browser builder is CSM Sheila, the Smart Helper for Executive Insights, Layouts & Analytics.** WILL was renamed again the same day; `ARS Deck Builder GUI.bat`
still starts it.

### 2026-09-16 — The browser builder is WILL; a failed build shows a red Error pill

**Name.** ARS Deck Builder is now **WILL, the Workbook Intake & Layout Launcher** (Aaron). Its
launcher file is `ARS Deck Builder GUI.bat`; the old `ARS Deck Builder.bat` on the share was moved to
`Tools\_retired launchers - delete after review\`. The page title, header, console window and user
guide carry the new name.

**Error pill.** When a client's last build for the cycle was not put in Outputs, the client list
shows a red **Error 2026.09** pill (the cycle period) and the client's button reads **Retry build**
(or **Retry rebuild** when a deck is already in Outputs). `last_build_failed` decides it: a job this
server ran and still remembers wins (running or queued is never an error); otherwise the launcher's
`_launcher_result.json` for the period, unless a deck for the period reached Outputs after that record
was written. On the first run it flagged 1121, 1615 and 1748.
A failed build followed live also turns its button back on as Retry. No deck output changes.

### 2026-09-16 — ARS Deck Builder: a second build queues instead of being refused

Starting a build while another ran on the same PC returned "A build for … is still running. Start the
next one when it finishes", so a CSM had to watch for the first to end. `start_build` now puts the job
in a first-in, first-out queue and one worker runs them one at a time, as before. The client list
polls `/api/queue` every 3 seconds and shows **Building** on the running client and **Queued #N** on
each waiting one, where N is its place in the line. A queued client's page and button say the same.
Asking to build a client that is already building or queued still returns 409. No deck output changes.

### 2026-09-16 — ARS Deck Builder: Full output stays open, shown as a terminal

Clicking "Full output" during a build opened the panel for at most 1.5 seconds: every
job poll rebuilt the whole build area with `innerHTML`, which replaced the open
`<details>` with a closed one. `renderJob` in `scripts/ars_launcher_web.py` now creates
the panel once per build and afterwards only updates the step list and the output
text. The open state survives switching clients, and the output stays scrolled to the
bottom unless someone has scrolled up. The output is drawn as a Windows Terminal
window with `[ok]`, `[!!]`, `[built]`, `[STOP]` and `[..]` in color. No deck output changes.

### 2026-09-16 — CashPlease inputs have their own folder

**CashPlease data now lands in `Inputs/CashPlease/`** (Aaron: "add inputs folder for CashPlease
data"). Bradford Sanders' CashPleaseSummary weeklies and the weekly `ILS-DDA-Count-<date>.txt`
used to share `Inputs/Weekly Summaries/` with the MRPC enrollment weeklies. The folder is the new
`"CP weekly"` kind in `rpe_env.INPUT_KIND_DIRS`. `mail_sources` files a CashPleaseSummary
attachment there, and still keeps only the newest. `build_cashplease` and the dashboard refresh
already search every scanned input folder, so they find it unchanged; their "save it here"
messages and the dashboard's source line name the new folder. The per-client production settings
stay in `Inputs/Product Settings/`, which is the Velocity Product Settings app's folder rather than
a CashPlease one. The two CashPlease files already on hand were moved, not copied.

### 2026-09-15 — the archive is `Outputs/_Archive/`

**`Outputs/Archive/` is renamed `Outputs/_Archive/`** (Aaron: "add to the archive folder names so they
stay at the top, above my name"). "Archive" sorted between "Aaron Burgard" and the other CSM
folders. The underscore puts it at the top of Outputs, beside `_Unassigned`. The name lives in
`rpe_env.ARCHIVE_DIRNAME`, which `promote_month` and `ars_launcher` archive into.
`output_decks` skips both the new and the old name, so a leftover `Archive/` is never read as a
CSM's folder. The folder on the share was renamed, not copied. `tests/test_archive_dirname.py`
covers the name, the skip of both names and the two writers.

### 2026-09-15 — client logos were clipped on the slide

**`rpe_env.trim_logo` cut into 26 of 122 client logos** (Aaron: "Client 1776 needs a corrected
logo"). The logo file was fine. The client 1776 site's SVG renders pixel-identical to
`Inputs/Logos/1776.png`, but the deck's agenda slide carried a 1600x294 slice of the 1600x384 logo,
with the tops of the letters gone.

The cause: a transparent logo whose artwork touches the canvas edges has a full-canvas alpha box.
trim_logo took that as an opaque canvas, sampled the border (the lettering itself) as the
background colour, and subtracted it. The worst cases kept a fragment: 1183 came out 632x28,
1072 133x134 of 1195x258, 1526 166x166 of 1200x437, 1204 320x314 of 1200x314. The opaque-canvas
pass now runs only when at least 90% of the border ring is opaque. Those 26 now keep their full
artwork, and the other 95 trim exactly as before, including the white-canvas logos the pass exists
for (1549). `tests/test_trim_logo.py` covers the opaque canvas, transparent padding and the
edge-to-edge transparent logo.

Decks built before this carry the clipped logo until they are rebuilt. 2026.09 decks in Outputs
affected: 1156, 1204, 1218, 1673, 1734, 1759, 1776 and 1798.

### 2026-09-15 — the issue pages are built from the repo

**The ODD and Workbook Issues and CSM Data Gaps pages are now built by `scripts/issue_pages/`**
(Aaron: "move the issue page scripts into the repo"). They had been built from scripts in a Claude
session scratchpad, with the share and the repo checkout written into them. Every path now
resolves through rpe_env (`common.py`). Working data and both pages live in `Build Artifacts/issue_pages/`,
because they carry client names and products. `build_issue_pages.py` runs the chain in order and
copies both pages to `Notes/`. `tests/test_issue_pages.py` fails on a written-in share or machine
path, and covers the share-history scan and the Notes charset.

What changed on the way in:
- `missing_wb_history.py` is new. Nothing in the scratchpad had written that file; it scans every
  month on the client-reports share for the Missing Workbook clients.
- The ODD page no longer carries a separate "Missing Workbook" table above the CSM sections. A
  Missing Workbook client is listed in its CSM's section only (Aaron: "Jordan's missing client 1805
  workbook should be in his section").
- Stale one-day patches came out: the "recalculated, rebuild in progress" note for 1192 and 1673,
  the hand-added uncalculated-workbook finding for 1673 (it has since built clean) and an empty
  ARS-confirmed override. The Data Gaps page drops from 120 to 119 issues as a result.
- "September" and the 20-client roster count are derived from the period and clients.md, not
  written in.

### 2026-09-15 — an expired Lift Matrix stops the launcher's build

**The launcher now checks the Lift Matrix before an MM client's build** (Aaron: "flag it as having
an expired lift matrix. Add the lift matrix date check to the build criteria"). It stops when the
workbook's data month is past the Lift Matrix MM End Date. It also stops when the workbook filename
carries the data team's flag ("LM EXPIRED", "NEEDS LIFT MATRIX", "NEW LIFT MATRIX NEEDED"; the
same `perf_actions.lift_matrix_flag` the performance page uses). The fix it names is the CSM's: a
new Lift Matrix. SM clients have no Lift Matrix and are not checked. `status`, `build` and ARS Deck
Builder all run it. The builder's client list tags an expired matrix "Lift Matrix expired", read in
the background when the builder starts.

The window reading moved out of `extract_lift.py`, which runs as a script, into import-safe
`build/ars_pipeline/lift_window.py`. The launcher reads the same definition the deck does.
extract_lift's output is byte-identical on 1780, 1441 and 1520. On the 2026.09 batch the dates
expire seven MM clients: 1453, 1487, 1526, 1529, 1637, 1681 and 1780. Five of those workbooks were
already flagged by filename. 1526 and 1681 were not flagged, but their windows ended May 2026 and
Feb 2026.

**The six 2026.09 decks already in Outputs on an expired matrix were taken out of Outputs**
(Aaron, 2026-09-15: move all six): 1453, 1487, 1526, 1529, 1681 and 1780. Each is in
`Outputs/Archive/_older decks - delete after review/<CSM>/<id> <client>/`, named "(expired lift
matrix 2026-09-15)". Nothing was deleted. They are rebuilt once a new Lift Matrix lands, and until
then the launcher refuses to build them.

**The launcher and the builder name a client from `clients.md`**, as its deck does. The Client CSM
List name comes from a workbook filename and had picked up the flag: 1780 read "LM EXPIRED-Client 1780 /
Client 1780". That list entry is now "Client 1780" (backup in `Build Artifacts/`). The builder's list also
drops the program tags and dates its Outputs tag: "In Outputs 2026.09".

**ARS Deck Builder caches what it has checked** (Aaron: "can we speed up the UI by caching
information?"). A client's status cost 3-6 seconds, mostly the share and Inputs checks (about 2s)
and opening the workbook for its Lift Matrix (0.4-2s). Now:
- each status is kept for 10 minutes, and the page says how old it is;
- "Check again" re-reads it, and a finished build drops that client's entry;
- every client is checked once in the background when the builder starts, so a click is usually
  instant;
- the launcher remembers each workbook's Lift Matrix window until the file changes.

`ars_launcher.py build` never uses the builder's cache: its checks run fresh right before the build.

**A deck already in Outputs asks before it is rebuilt** (Aaron: "The deck is already in Outputs, but
it says Build and put in Outputs. It should ask if we need to rebuild"). The rebuild question used
to follow the delivery log, and only Aaron records sends, so another CSM's client with a deck in
Outputs (1815) was offered a plain build. It now follows Outputs: any ARS-bearing deck
for the client and period in any CSM folder. The builder says "This month's deck is already in
Outputs", the console marks it `[built]`, and the .bat asks "Rebuild it and replace it".

**The launcher no longer tells anyone to mark a deck sent** (Aaron: "the other CSM don't have an
artifact to mark those, and i don't have to do that part for them"). The builder's "Sent" chips,
its "tell Aaron it went out" line, the console's "Mark it sent" line and the user guide's step are
gone. Rebuilding a deck already recorded as sent still asks first. Only Aaron's decks are ever
recorded, so other CSMs never see that question.

### 2026-09-15 — ARS Deck Builder: the launcher in a browser

**`ARS Deck Builder.bat` opens the ARS launcher as a page in the browser** (Aaron: "would it be
possible to run Build ARS Deck.bat in an application or browser?"). A browser cannot start a
program, so the .bat starts `scripts/ars_launcher_web.py`, a small server on 127.0.0.1, and opens
its page. The page lists the `clients.md` ARS clients by CSM, with sent and in-Outputs chips.
Picking a client runs `ars_launcher`'s own `rule_checks` and `input_checks`. The button is Build,
Rebuild (after a second click, when the deck was already sent), or Check again when something
stops it. The build is `ars_launcher.py build` run as a child process, and its step lines are
shown as they arrive. A finished deck gets a "Show it in File Explorer" link. The rules, the build
and the delivery to Outputs are unchanged, because the page only calls the launcher. One build
runs at a time per PC.

Only the page this server served can use it: every API call needs the random token baked into
that page and a 127.0.0.1 or localhost Host header, so another site open in the same browser
cannot start a build through localhost. The reveal call opens only a file under Outputs.
`Build ARS Deck.bat` stays as the plain-console fallback. `tests/test_ars_launcher_web.py` covers
the token and Host checks, a bad client number, a build job's lines and deck, the
one-build-at-a-time rule, and the Outputs-only reveal.

### 2026-09-15 — the MM lift matrix slide is titled "ARS Revenue Lift Matrix"

**The MM slide is now titled for what it shows** (Aaron: "This slide should be titled ARS
Revenue Lift Matrix"). It still read "Monthly Summary — Last 12 Months" over a lift matrix
table, because on 2026-08-20 both revenue models kept one title. That decision is reversed for
the MM path only. The SM slide is a 12-month revenue chart and keeps its title. The ARS agenda
line on MM decks names the slide the same way. The speaker note now sources the Lift Matrix
MM tab, because `_note_for` matches "lift matrix". The banned-word check already allows "lift"
inside the named Lift Matrix slide. The date pill still shows the matrix's own 12-month window
from the workbook's Start/End cells.

**The delivered 2026.09 MM decks were rebuilt with the new title** (Aaron: "put it in Outputs as a
v2, then fix the other decks"). Each ARS deck was re-assembled from its batch's staged metrics,
charts and extract; the inputs had not changed, only the builder. Aaron's combined clients were
re-assembled with the ICS section they shipped with. A deck already recorded as sent (1509, 1537,
1676, 1705), and 1539 as asked, went in as "<name> v2.pptx", with the deck it replaced moved to
Archive. Every other deck replaced its copy through `promote_month`. SM decks (1038, 1156, 1652)
have no lift matrix slide and were left alone. The original 1539 deck stays beside its v2 until
the person who has it open closes it.

**1676 was rebuilt in full on a re-pulled ODD** (`1676_ODDD_Code updated.zip`, 09/15
13:13). It carries the same 52,848 rows and columns as the 09/01 pull. The difference is the 6 open
accounts whose `Business?` flag was blank (product codes CBMM and BMM1); all 6 now read "Yes".
The zip also drops the monthly debit-card transaction file, which no reader opens: every reader
takes only the `.csv` member. The source watch did not copy it, because its name does not match
`<id>_ODDD.zip`; it was copied into `Inputs/ODDD/1676_ODDD.zip` by hand. The v2 built from it
replaced the title-batch v2 built on the old extract.

### 2026-09-15 — the four-program agenda hid its "1"

**Row 1's number was drawn under an orange circle on the 1539 ARS-ICS-MRPC-CP deck**
(Aaron: "the first bullet on the Agenda is missing the number 1"). The template's agenda has
four rows, so a fourth program clones a fifth. `set_agenda` cloned the number, then the badge
circle, so the circle sat above its number. During layout it then looked each row's circle
up by position. A clone sits exactly on its source until it is moved, so row 5 found ROW 1's
circle and carried it down. The clone's circle stayed on row 1, covering the "1". The clones
also kept their source's shape ids (119-122 twice on one slide). Each row's circle is now
resolved once, before cloning, and moves with its row. A clone's circle is cloned before its
number, and `_clone` gives every copy a new shape id. Only 1539 was affected: every other
combined deck has four rows or fewer and never clones. A new test assembles a four-program
agenda and checks that every number shows, sits on exactly one circle, and that no shape id
repeats. No earlier test assembled more than three programs.

### 2026-09-15 — 1615's empty debit-usage base stops with a named cause

`metrics_gen` averaged spend over the card holders who swiped in the latest month, for new
accounts and for the open book. 1615 has no such open card holders: 18,912 personal
accounts carry Stat Code `0` with a blank Stat Desc, so only 720 read as open, and none of
those 287 card holders swiped in Aug26. `mean()` of nothing crashed the build with a
`StatisticsError` that named no cause. It now stops with POSSIBLE DATA ISSUE, giving the counts
and the most common status values on accounts that don't read as open. `0` is not mapped: it
is a code-sheet correction for the client, already on the Data Gaps page.

### 2026-09-15 — an ARS deck can be built without Claude

**`Build ARS Deck.bat` in the CSM_Reporting folder** (Aaron: "i'd like to develop a way where
anyone can run an ARS deck so long as the inputs are in place"). It asks for a client number
and runs `scripts/ars_launcher.py`, which applies the checks that used to be done by hand, all
of them BEFORE the build:

- the client is on the Client CSM List, its product list includes ARS (a blank list warns),
  and `clients.md` lists it for ARS;
- a client of Aaron's on more than one program stops, because it ships a combined deck;
- a deck already marked sent for the period is a question, not a stop (Aaron: "can the script
  prompt whether the user wants the presentation re-run rather than failing?"). `status` exits
  3 when that is the only thing in the way, and the .bat asks "Rebuild it and replace the one
  in Outputs". On the command line it takes `--rebuild`;
- the ODD extract and ARS workbook are there and current for the cycle period (the newest ARS
  workbook in `Inputs/`), through the same `deck_status.requirements` the dashboard uses. A
  missing DCO warns. A stale or missing input stops with the fix named for the data team;
- one build per client at a time (a lock in the work folder, taken over after 3 hours).

The build works in `Build Artifacts/launcher/<period>/<id>/`, where its log, charts and data stay
out of sight. A deck that validates with 0 FAIL goes straight to `Outputs/<CSM>/`, and what it
supersedes is archived by `promote_month.promote_one`. If the Outputs deck is open, nothing
moves and the launcher says to close it. There is no staging folder and no separate deliver
step. A `Staging/` folder and a `Deliver ARS Deck.bat` with a typed-YES prompt were built and
dropped the same day (Aaron: "Each CSM will manually review, PDF, and email these
presentations. We can skip staging altogether and go straight to Output.").

The build's own output goes to `build.log`, so the launcher watches that log and prints each
step as it starts. Without that, the window sat silent for up to 15 minutes.
`ARS Deck User Guide.html` sits beside the .bat file.

That exposed a `build.log` defect that affects every build, not only the launcher.
`build_month.run` wrote each step's command line without flushing before the step started, and
the step writes straight to the file. So each command line landed AFTER its own output. A
traceback therefore read as belonging to the step before: 1615's metrics_gen error sat under
the oddd_optimize command. It also meant the launcher named each step when it ended. `run` now
flushes first, and a test checks the order.

`scripts/release_launcher.ps1` copies the code to `Tools\RPE` on the share and, with `-Runtime`,
a zipped Python with the libraries that each PC unpacks to `%LOCALAPPDATA%\RPE` on first use.
The launcher runs the released copy, so a change in the repo reaches it only after a release.
`tests/test_ars_launcher.py` covers the rules.

### 2026-09-15 — the archive is filed by CSM

**`Outputs/Archive/` now has a folder per CSM, like `Outputs/`** (Aaron: "sort the archive by
CSM"). A superseded deck goes to `Archive/<CSM>/<id> <client>/`, and older decks of the same
period and kind go to `Archive/_older decks - delete after review/<CSM>/<id> <client>/`.
`promote_month.client_folder` takes the CSM from `rpe_env.client_csm` (else `_Unassigned`) and
still reuses an existing client folder wherever it is, including a flat one from before. A
rolled-back delivery removes the CSM folder it created if it is left empty. The existing
client folders, 15 in Archive plus those in the review folder, were moved, not copied. Nothing
was deleted. Folders for Max Willett (a CSM with no accounts yet) were created in `Outputs/` and
`Outputs/Archive/`.

`tests/test_promote_month.py` checks that archiving files under the CSM, that an existing
CSM-filed folder is reused, and that the review folder mirrors the CSM layout.

### 2026-09-15 — CSM action items on the performance page

**A new first section lists what a CSM has to take to the client** (Aaron: "If we have unmapped
values for current ARS clients the CSM needs to contact the client to get those fixed. The CSM
also needs to create a new lift matrix if the current one is out of date."). It covers current
ARS clients and follows the CSM, product and client filters.
- **Lift Matrix out of date** is the data team's flag in the ARS workbook's filename ("LM
  EXPIRED", "NEEDS LIFT MATRIX", "NEW LIFT MATRIX NEEDED"), as Aaron chose over the Lift Matrix
  tab's end date. On 2026.09: 1453, 1529, 1780, 1487, 1637; 1743's flag is on its 2026.08 workbook.
- **Codes not mapped** compare each client's ODD (Prod Code, Stat Code, the newest `<Mon><yy>
  Reg E Code` column) with that client's code tables in the ARS database. The terms are the VIP
  Data Specification's: "Product Codes not mapped", "Product codes with no Personal/Business
  flag" (a listed product code whose `is_business` is blank; Personal/Business is set per
  product code, Aaron), "Account Status Codes not mapped", "Mail Flags not mapped" and "Reg E
  Codes not mapped". The ODD carries no raw mail code, only `Mailable?`, which the database has
  already mapped, so a Mail Flag is flagged when that value is anything but Yes or No. Product
  and Account Status decide ARS eligibility, so those items list first and say so. Mail Flag
  decides who is mailed, not eligibility: on 12 clients about 99% of otherwise-eligible
  Mailable?=No accounts are Elig=Yes (1075 514 of 514). Reg E decides neither (Aaron). Each value shows its account count. **Nothing is mapped:** a CSM has the client correct the code
  sheet; no value is added to `STAT_CODE_MAP` or the Reg E classifier (Aaron: "don't force any
  mapping").
- **What cannot be checked is said.** No ODD extract, no code tables, or a column the extract
  lacks is written on the row, never read as "all mapped". A client with no table of a kind in
  the database gets every value listed with a "no table" tag.
- **Where the tables come from.** `scripts/ars_code_tables.py` reads the ARS database export
  (SQL Server text output) and writes only the product, Reg E and status code tables to
  `Inputs/ARS Settings/ars_code_tables.json` (new rpe_env kind "ARS codes", not scanned). The
  clients' code sheets themselves go in `Inputs/Code Sheets/` (kind "Code sheets", also not
  scanned, so the watch and the pruner leave it alone). The
  export's client SETTINGS table carries plaintext FTP passwords and salts: tables are found by
  their id column and only named columns are read, so it is never parsed past its header, copied
  or committed. The mail code table is left out; the ODD has no raw mail code to check against it.
- **No extract is read twice.** The codes are counted in the Client overview's pass
  (`perf_overview`, cache version 3, so every extract is re-read once) and dropped from the page
  data after the check.

### 2026-09-15 — an ARS workbook a month behind is shown the same way for every client

**Seven clients lost their ARS row for want of this month's workbook** (Aaron: "if that's the
case for 1075 isn't the same with others? make sure that behavior is consistent"). 1075
Client 1075 has no 2026.09 ARS workbook on the share. It is on the clients.md roster, so the
page showed its 2026.08 workbook tagged "workbook 2026.08". A client not on the roster had its
programs inferred from THIS month's share files only, so 1100, 1121, 1126
1126, 1147, 1403, 1554 and 1743 all had a 2026.09
DCO, a 2026.08 workbook in Inputs, and no ARS row at all.
- **The rule now.** `page_clients` also puts an inferred client on ARS when Inputs holds its
  ARS workbook from the last two months (`ARS_WORKBOOK_LAG`). The row carries that workbook's
  period and the page tags it, exactly as for client 1075. An older lone workbook (the pruner
  never removes the last one) does not bring a client whose ARS ended back onto the page.
- **MRPC rows get the same tag.** A row whose VIP sheet is for an earlier period than the
  cycle now says "VIP <period>". ICS and the Client overview already tagged theirs;
  CashPlease and the MRPC weekly always use the newest weekly by design.

### 2026-09-14 — the performance page drops its subheading

**The line under the title is gone** (Aaron: remove "85 clients, 5 CSMs, across four programs.
Click a CSM, product or client to show only that one, click others to add them, or click All
for the whole row."). The element and the two script lines that filled it are removed. The
"How the decks are made" link stays in the header.

### 2026-09-14 — the performance page's summaries cover current clients only

**The CashPlease peer row is rebuilt over current clients** (Aaron: "For any of these summary
sections, or the client's statistics, only show current clients"). It was
`cp_extract`'s rollup of every tab in the weekly workbook, and on 2026-09-14 51 of those 72
client tabs were not current clients.
- **How it is built.** `refresh_performance_dashboard.current_peer` uses `cp_extract`'s
  formulas on the current clients' own packs. Cancelled programs and tabs with no loans are
  left out. Summed over every tab, those formulas reproduce the rollup's loans, average loan
  size and interest, and status shares.
- **What is left blank.** Charge-off % and the share of active accounts with loans are values
  the workbook reports, and no weighting of the per-client values reproduces them (the
  rollup's 6.26% against 4.72% principal-weighted, for example). The row shows them as absent,
  not approximated.
- **The decks are unchanged.** The CashPlease decks' own peer slide still uses the rollup.

**A program with no activity in six complete months is no longer shown as current.**
`inactive_since` looks at the six months before the weekly report's month: loans for
CashPlease, enrollments for MRPC.
- **Inferred from data.** The program is dropped and the refresh logs it. 1487's
  CashPlease last booked a loan in Sep 2025.
- **Listed in `clients.md`.** The program stays, because that file decides, tagged "no loans
  since …". 1770's CashPlease last booked a loan in Dec 2025.

### 2026-09-14 — the workflow page describes Outputs by CSM

### 2026-09-14 — an open account is open in any case, and by Stat Code when Stat Desc is blank

**`odd_rows.isopen`, which decides "open" for every ARS metric, disagreed with the two other status
readers beside it.** It matched Stat Desc case-sensitively and never read Stat Code, while
`odd_rows.status_class` (Product Mix, Excluded Accounts, the client overview) and `oddd_optimize`'s
classifier are case-insensitive and fall back to the code. In the all-client trial builds six clients
had no open account at all, and `metrics_gen` stopped with POSSIBLE DATA ISSUE:

- 1637 writes `open`, 1680 `ACTIVE` / `DORMANT`, 1759 `OPEN/ACTIVE`;
- 1743, 1746 and 1815 leave Stat Desc blank on every row and carry Stat Code `A` / `O`.

`isopen` now compares the description case-insensitively and, only when it is blank, reads the
Aaron-confirmed `STAT_CODE_MAP` (O / A = Open). An unmapped code (D, I, F, 0, word codes) is not
guessed open. `metrics_gen` now loads Stat Code.

**One delivered client's figures move: 1509.** 1,755 of its accounts read `inactive` in
lower case. `Inactive` is in the open vocabulary, so the Product Mix slide already counted them open.
The ARS metrics did not, until now. The other roster ARS clients (1038, 1075, 1204, 1537, 1539,
1549, 1676, 1705) do not change by a single account. **1509's September deck has not been rebuilt.**

Still undecided and still stopping the build: 1226 (blank Stat Desc, word codes ACTIVE / DORMANT /
INACTIVE), 1585 (`File Maintenance` on 16,398 accounts and 11,396 blanks) and 1615 (18,912 blanks
with code `0`).

`tests/test_odd_rows.py` covers case-insensitive open and closed wording, the code fallback for the
confirmed codes only, the description winning over the code, and no fallback when Stat Code is absent.

### 2026-09-14 — a malformed ODD row is counted and flagged, and an empty base is named as a data issue

Found in the all-client ARS trial builds.

- **1147 died in `oddd_optimize`.** Three of its 28,930 ODD rows have one extra field,
  from an unquoted comma in a text cell. pandas keeps a row like that and shifts its cells,
  so "Customer Opt In" landed in `Sep23 OD Limit`. The fast (pyarrow) money path cast
  strictly and died, while the pandas fallback had always treated such a cell as missing.
  Both paths now agree: a non-numeric cell in a money or count column counts as missing, and
  the pack's `flags.non_numeric_cells` records how many there were and in which columns, so
  the defect is visible rather than silent. A well-formed extract gives identical figures.
  (`index_col=False` was tried first and does not stop the shift, so it was reverted.)
- **1226 died dividing by zero** in the Reg E rate. Its Stat Desc is blank on every
  row, and the status is only in Stat Code (ACTIVE / DORMANT / INACTIVE), so no account read
  as open. **1121 died on an empty `mean()`**: its newer accounts carry numbers
  (`1`, `39`) in Prod Desc, so no new checking account was found. Neither is fixed by
  guessing. `metrics_gen` now stops with a `POSSIBLE DATA ISSUE` message that names the
  missing base and what the extract carries instead. Mapping word-valued Stat Codes is
  Aaron's call (CLAUDE.md: never guess a status mapping).

`tests/test_odd_malformed.py` covers the flagged non-numeric cells, a clean extract flagging
none, and both data-issue exits, all on the synthetic fixture.

### 2026-09-14 — Outputs is filed by CSM

**Finished decks now go to `Outputs/<CSM>/`, not the flat `Outputs/`** (Aaron: "sort the
Outputs folder by CSM"). The project covers all five CSMs' books now, and one flat folder
of every client's decks would not stay readable.

- `rpe_env.client_outputs(id)` is the one place the folder is decided. The CSM comes from
  `<RPE_DATA_ROOT>/Client CSM List.csv`, else the CashPlease roster's CSM column (the
  CashPlease-only clients 1131, 1564, 1750, 1770 and 1771 are not on the reports share the
  list is built from), else `Outputs/_Unassigned/`. It never guesses a CSM.
- `rpe_env.output_decks(pattern)` is how readers find decks. It searches every CSM folder
  and the flat root, never `Archive/`. `deck_status.built_deck` and b4's
  `refresh_performance_dashboard.decks_and_sent` use it; a reader left globbing the flat
  root would have shown every deck as not built.
- `promote_month` delivers into the CSM folder and archives a copy of the same deck still
  in the flat root, so a client never has a live deck in two places. `build_cashplease`
  writes into the CSM folder. `Outputs/Archive/` is unchanged, one folder per client.
- The 28 files already in Outputs (19 decks and 9 hand-made PDFs, all Aaron Burgard's
  clients) were moved into `Outputs/Aaron Burgard/`: moved, not copied or deleted.

`tests/test_outputs_by_csm.py` covers the CSM lookup, the Unassigned fallback, the roster
fallback, what the readers search (CSM folders and the root, not Archive, not lock files)
and the delivery dashboard finding a deck in a CSM folder. Two `test_promote_month` tests
now expect delivery into the CSM folder.

### 2026-09-14 — credit-union checking accounts count as checking

**`metrics_gen` found no new checking accounts at 1200 and crashed.**
It counted an account as checking only when `Prod Desc` contained "checking". A credit
union's checking account is a *share draft* (Client 1200: "Share Draft", "Share Draft
Aspire"), so the new-checking pool was empty and `mean()` of nothing stopped the build. The
match is now "checking" or "share draft", for both the new-checking pool and the top
checking product. **At a bank the figures do not change. At a credit union, the New Checking
Balances and debit-penetration slides now use its share drafts, where before they used
nothing or crashed.**

### 2026-09-14 — the MM extractor stops charting a blank Key Trends month as $0

**`extract_base_gen.py` turned a blank month into zero, silently.** It read each Key Trends
MM month as `round(spend.get(m, 0) or 0, 2)` and the card-holding count as
`(tot or 0) - (non or 0)`, so a month with no figures became $0 spend and zero
cardholders — a collapse on the Debit Card Swipes & Spend chart that nothing flagged. It
never crashed, which is why it went unseen; the SM extractor's version of the same read
crashed on 1657 and was fixed first (Aaron: "fix the extract_base_gen zeroing too").

- **One definition for both extractors.** `base_guard.key_trends` builds the 36-month
  series with a blank kept as None and its month listed, and `base_guard.data_issue`
  writes the POSSIBLE DATA ISSUE message. `base_tab_extract.py` now uses both instead of
  its own copy.
- **Same order as SM:** the unevaluated-workbook guard first, then any blank month stops
  the run with the workbook and months named and no `base.json` written.
- `extract_base_gen.py` is now import-safe (`main()`), with `extract()` and
  `dco_eligible()` testable directly; its output is otherwise unchanged.

`tests/test_extract_base_gen.py` pins None-not-zero, the data-issue exit, an uncalculated
MM workbook named as such, a populated workbook still extracting with its DCO, and that
neither extractor defaults a blank month any more.

### 2026-09-14 — SM builds had not been reading their DCO since the inputs were sorted

**Every SM (Monthly Summary) client has built without its DCO since 2026-09-09.**
`build_month.build_client` looked for the DCO with `glob(os.path.join(str(REPORTS), …))`.
`REPORTS` became a LIST of per-kind folders when Inputs were sorted by kind, and the string
of a list is not a folder, so the pattern matched nothing and `base_tab_extract` ran with no
DCO argument. Nothing failed — the DCO is optional to the extractor — so it went unseen:
1038's three staged builds on 2026-09-14 all carry `dco_eligible: null`. Found
while preparing staged ARS builds for every CSM's clients. No slide figure moves (the deck's
ARS eligibility comes from the ODD); the DCO's `Eligible ARS Accounts` now reaches
`base.json` again.

`build_month.dco_file()` searches every report folder, the same shape as `ars_workbook()`.
`tests/test_build_month_inputs.py` pins the multi-folder lookup, the period match, the
legacy folder, and that `build_client` no longer joins a pattern onto a list.

### 2026-09-14 — a blank Key Trends month is called out as a possible data issue, not a crash

**1657's ARS extraction crashed, and the crash hid the real problem.**
`base_tab_extract.py` read each Key Trends month with `round(spend.get(m, 0), 2)`, which
defaults only a month that is ABSENT; a blank cell came back as None and raised
TypeError. The crash came before `base_guard`, so the performance page showed a Python
traceback for 1657 when the workbook was simply never calculated — one month, dated Sep
2007 (the template's), with no revenue: the same shape as 1192 and 1673
Neighborhood, which the guard did name (Aaron: "that should be called out as a possible
data issue").

- **Blank is None, never zero.** A blank spend or account cell now extracts as None and
  its month is listed in `key_trends_blank`; the old default would have charted a gap as
  $0 spend had the cell been absent rather than blank.
- **The guard runs first,** so an uncalculated workbook — the likeliest cause — is named
  as UNEVALUATED WORKBOOK with the Excel fix. 1657 now reports exactly that.
- **Any blank month left over stops the run** with `POSSIBLE DATA ISSUE: <workbook> has no
  Key Trends spend or card-holding figures for N of its last M month(s) (<months>)`,
  nothing extracted, so neither the deck builder nor the page receives a gap as data.
- The script is now import-safe (`main()`), so `extract()` is tested directly.

`tests/test_base_tab_extract.py` pins the None-not-zero extraction, the data-issue exit
(no traceback, workbook and month named), 1657's template shape reported as unevaluated,
and that a fully populated workbook still extracts.

### 2026-09-14 — the workflow page describes Outputs by CSM

**`workflow.html` now says decks go to `Outputs/<CSM name>/`**, where it used to say one flat
folder. The decks moved there the same day. The page's Outputs step, its "Writes" path and the
folder map follow the move, and the map names `_Unassigned/` for a client with no CSM. The
daily refresh does not republish this page, so the page was republished by hand.

### 2026-09-14 — the performance page finds decks in per-CSM Outputs folders

**`refresh_performance_dashboard.decks_and_sent` reads built decks through
`rpe_env.output_decks()` when rpe_env has it.** `Outputs/` is moving from one flat folder to
`Outputs/<CSM name>/` at Aaron's request. `output_decks` reads both layouts and never
`Archive/`. Before the helper exists, the refresh uses the old flat glob, which gives the same
answer. So the page's Deck and Sent columns stay right on both sides of the move. A test
covers a deck in a CSM folder with the helper, and the flat folder without it.

### 2026-09-14 — the Clients filter row folds

**The Clients row on the performance page is collapsible** (Aaron: "make the Clients filter
collapsible"). Across every CSM it runs to about ninety chips.
- **Closed by default**, and each viewer's open or closed choice is remembered.
- **The All chip stays visible**, beside a toggle. Closed, the toggle says how far the row
  is narrowed: "Show 85 clients", or "Show clients (3 of 85 selected)".
- **Unchanged:** narrowing works the same. The CSM and product rows still limit which clients
  the page shows.

### 2026-09-14 — ARS revenue to CSI on the performance page; totals before the month

**The two ARS callouts are replaced by ARS revenue to CSI** (Aaron: "we don't need
callouts for ARS incremental prof and ARS incremental revenue. I would like to see ARS
Revenue to CSI for the currently completed month (that's the ARS expense in the
workbook)").
- **The figure.** Executive Financials' "Total Costs" in the current-month Actual column,
  shown as a positive number. The ARS extractors emit it as `cur_costs`, and
  `refresh_performance_dashboard.csi_revenue` carries it.
- **Where it shows.** A summary tile, summed across the selection, and a "Revenue to CSI,
  current month" column in the ARS table.
- **What it includes.** For 2026.09, 1204 (Lift Matrix) reads $6,077.98 and 1038 (Monthly
  Summary) $5,734.80, both the Program Fee alone. A Monthly Summary workbook's Total Costs
  also counts spot and usage mail and points in months they occur.

**A total column now comes before its last-month figure** ("always show the big number
first"):
- **ARS:** Revenue PTD and Profit PTD come before the current month's incremental revenue.
- **ICS:** PTD and YTD come before last month, its goal and % of goal, and the YTD tile
  leads the last-month tile.
- **MRPC:** trailing-12 enrollments come before last month's.
- **Already total-first:** CashPlease and the Client overview.

### 2026-09-14 — trend lines on the performance page show complete months only

**The ICS, MRPC and CashPlease sparklines no longer end on a month in progress** (Aaron:
"on the trend line for ICS, MRPC and CashPlease don't include incomplete months"). A trend
that ends on a partial month reads as a fall-off. In 2026.09, nine ICS trends ended on 13
days of September.

- **ICS.** The VIP trend's month-to-date point, which VIP flags `partial_last`, is dropped
  from the referrals, goal and months series (`complete_trend`). The column header now reads
  "Referrals by month", because the trend is no longer a fixed 15 months.
- **MRPC and CashPlease.** A month on or after the month the weekly report was generated is
  dropped (`complete_months`). The 2026-09-13 weeklies already ended in August, so today
  that removes nothing, but it stops a mid-month weekly from adding a partial month. MRPC's
  "last month" and "trailing 12" columns are read from the same series, so they count
  complete months too.

Year-to-date, program-to-date and CashPlease's trailing-12 loans still come from VIP and the
CashPlease extractor, unchanged.

### 2026-09-14 — every table on the performance page sorts by its columns

**The product sections' tables sort, as the Build readiness table already did** (Aaron: "i
want to be able to sort the product columns too, such as by loss rate"). This covers Client
overview, ARS, ICS, MRPC and CashPlease. Every column that carries a value has a sort
button; the sparkline trend columns do not.
- **Clicks.** A numeric column sorts highest first on the first click, so CashPlease's
  charge-off rate is one click. A text column sorts A to Z. The next click reverses, and the
  third clears the sort.
- **Scope.** Each section keeps its own sort, remembered per viewer.
- **Values.** Each cell is sorted by what it shows (`$1.6M`, `−$1.2M`, `6.85%`, `5.75 : 1`,
  `Aug 2026`), never by its sub-label.
- **Rows that don't move.** A client with no figures and the CashPlease all-clients peer row
  stay at the bottom in both directions.

### 2026-09-14 — a Client overview section on the performance page, from each ODD extract

**The page opens with a Client overview.** Aaron asked for "total open checking accounts,
total business, total personal, 3-month average swipes per month for personal, 3-month
average NSF/OD items per month, 12-month personal openings, 12-month personal closings".
It has a ranked bar of open checking accounts, one table row per client, and a summary tile.
The section is client-level, so it shows whatever products are selected.

**Every figure uses the decks' definitions**, read by `scripts/perf_overview.py` through
`build/ars_pipeline/odd_rows`:

| Figure | Definition |
| --- | --- |
| Open checking | Accounts whose status is not closed: the Product Mix slide's "Excl. Closed" book, so the totals match that slide. Business and personal come from `Business?`; a blank is neither and counts in the total only. |
| Personal swipes | Signature plus PIN counts on personal accounts over the extract's last three months, averaged. |
| NSF/OD | Item counts, never dollars, on every account over the same three months. |
| Openings and closings | Personal `Date Opened` / `Date Closed` in the twelve months ending with the extract's month: `metrics_gen`'s openings-vs-closures rule, over 12 months instead of 24. |

**Each row names the month its extract describes and is tagged when that is older than the
cycle's.** `Inputs/ODDD/<id>_ODDD.zip` has no period in its name, so last month's file looks
like this month's. For 2026.09 a current extract ends in Aug 2026.

Reading 83 extracts (3.9 GB) over the share is slow, so each result is cached in
`Build Artifacts/perf_dashboard/odd/<id>.json`, keyed on the zip's size and time. A refresh
reads only an extract that changed. A client with no extract (1002, 1095
Bank) says so. Tests: `tests/test_perf_overview.py`, plus new cases in
`tests/test_refresh_performance_dashboard.py`.

**The open counts are checked against the Product Mix slide's own extractor.** Run on the
real 2026.09 extracts, `product_mix_slide.extract_product_mix` and the overview agree exactly
for 1204 (19,933 open: 3,403 business, 16,465 personal, 65 unmarked). They also agree for
1549 (31,949: 4,155 / 27,794 / 0), whose core leaves `Stat Desc` blank.
`test_open_counts_match_the_product_mix_slide` pins that agreement, so the two cannot drift.

The first pass read 78 extracts in 571 s. Seventy-seven end in Aug 2026. **1195's
extract ends in Apr 2026** even though it was filed as 2026.09, and the page tags its row.

### 2026-09-14 — filter chip colors: white for a whole row, blue for a pick, gray for off

**The filter chips' three states now read white, blue and light gray** (Aaron: "go white for
all selected, blue for individual selections, and add a slight gray for unselected
options"). This replaces the green, blue and white set from earlier the same day.

| State | Chip |
| --- | --- |
| Whole row selected | White, hairline border |
| Selected | Blue `#245C8C` |
| Not selected | Light gray `#E9EDF1` |

Unselected filter chips have their own `--chip-off` tokens, so the white input chips in the
Build readiness table are unchanged. The dark theme has the same three steps, and the key
under the filters follows the tokens.

### 2026-09-14 — client marks removed from the performance page

**The per-client marks on the ranked bars are gone** (Aaron: "remove the favicon idea. Not
enough clients have them."). A mark could be cut from their own logo for only 20 of the 85
clients. The other 65 showed initials, and 58 of those would each have needed a hand-made
square mark.

Removed: `scripts/perf_marks.py`, its tests, the dataset's `marks` key, and the page's mark
tiles. The bars render as they did before the marks. The three-state filter chips and the
empty-selection filters stay, and so does the duplicate top-level name test, which guards the
page script rather than the marks. The marks cache in `Build Artifacts/perf_dashboard/marks/`
is no longer read.

### 2026-09-14 — client marks on the performance page's bars, and filter chips that show their state

**Each name on the four ranked bar charts has the client's mark beside it** (Aaron picked
concept A from four drawn on the real ARS bars). Client logos are wordmarks far more often
than square icons, so `scripts/perf_marks.py` chooses a mark in this order:
1. A curated `Inputs/Logos/<id>_mark.png`, which always wins.
2. The icon leading the logo, when a clear gap sets it apart from the wordmark.
3. The whole logo, when it is no wider than 1.6:1.
4. Otherwise, the client's initials.

A pure wordmark is never cropped, because a crop of its left edge cuts a letter in half.
The marks are part of the dataset, so a new or curated logo moves the hash and republishes
the page. They are cached by logo file size and time in
`Build Artifacts/perf_dashboard/marks/`. The first run over 85 clients took about three
minutes.

On 2026-09-14 the result was 11 icons, 9 whole logos and 65 monograms. 58 of those 65 have
a logo on file, and each refresh lists them by id: they need a curated square mark.

**The filter chips show three states** (Aaron: "use a 3rd color for when all of a row is
selected, blue for on, white for off"):
- Green (`#E3F1EA`): the whole row is selected.
- Blue (`#245C8C`): selected.
- White: not selected.

Before, a whole-row selection left every chip unmarked, so "all" and "none" looked the same.
Each row now leads with an All chip, which replaces the "All CSMs / products / clients" links
at the right, and a key under the filters names the three colors. Green was picked because
the product chips already carry the program colors. Tests: `tests/test_perf_marks.py`, plus
new template cases in `tests/test_refresh_performance_dashboard.py`.

**A top-level name declared twice in the page's script now fails the suite.** The marks
were first added as `const MARKS` beside Mark sent's `let MARKS`. That is a SyntaxError,
and the page rendered only its filter rows, while every string check in the tests still
passed. The preview caught it before it was published.
`test_template_declares_no_top_level_name_twice` reads the script's column-0
declarations.

### 2026-09-14 — the performance page's filters allow an empty selection

**Any chip can be clicked off, including the last one in its row** (Aaron: "allow zero
selection for CSM, client, etc at the top"). The CSM, product and client rows each used to
keep at least one chip selected. With a row empty, the page says which filter is empty and
points to its All link, instead of showing a blank page. An empty selection is saved as
empty and survives a reload, while "all" is still saved as all.

The page used to reset an empty client selection to all on every render. That reset was
meant for a stale saved selection, so it now runs once, on load, and only when saved
clients match none of the saved CSMs. `tests/test_refresh_performance_dashboard.py` pins
all three rows and the reload.

### 2026-09-14 — the performance page lists every current client and links the workflow

**The page shows all current clients across the five CSMs** (Aaron: "i want the artifact
to show ALL current clients, and then be able to filter by CSM"). It lists the
`clients.md` roster plus every client with reports filed on `Velocity_clientreports` for
the newest month at or before the cycle, except the clients `clients.md` marks as stopped.
1437 is one of those and still lands reports. `scripts/perf_clients.py` reads
the share, and its last answer is kept in `Build Artifacts/perf_dashboard/current.json` for
mornings off the VPN.

**Programs for a client `clients.md` does not list are inferred from that month's files**
(Aaron chose this over recording all 81 current clients in `clients.md`):

| File on hand | Program |
| --- | --- |
| ARS workbook on the share | ARS |
| VIP ICS sheet | ICS |
| MRPCPM analysis, or a tab in the MRPC weekly | MRPC |
| Tab in the CashPlease weekly | CP |

A DCO alone implies nothing. The page tags those clients "from data" and lists a client
with no program data this month under all products. The ARS format (Lift Matrix or Monthly
Summary) is read off the workbook, the same test that set `clients.md`'s Path column. This
is for reading only: `clients.md` still decides what gets built. On 2026-09-14 only 1 of
the 35 non-roster ARS workbooks on the share had been copied to `Inputs`, so the rest show
"not yet copied" until the daily copy picks them up.

**A click on a product chip now shows only that product**, the same as the CSM and client
chips. It used to remove the clicked product from the selection.

**A saved filter of "all" now stays "all".** The page remembered each filter as the exact
list selected, so "all" was saved as that day's 20 clients. The first all-clients build
therefore opened on Aaron's 20 and hid the other 65. "All" is now saved as all, under a new
storage key, so selections saved the old way are ignored.

**The page links a workflow page**, `scripts/perf_workflow.html`, published as
`workflow.html` in the same artifact. It covers:
- the cycle from files landing to a deck recorded as sent
- each program's inputs, and what happens when one is missing
- where everything lives
- what stops a deck
- the filename convention

The daily refresh republishes only the main page, so a change to the workflow page has to
be published by hand. Tests: `tests/test_perf_clients.py`, plus new cases in
`tests/test_refresh_performance_dashboard.py`.

### 2026-09-14 — the archive keeps one deck per period and kind, in a folder per client

**`Outputs/Archive/` had become a flat pile of every rebuild.** 97 files for 15 clients,
nine copies of 1038's September ARS deck among them — each rebuild during the month
archived the one before (Aaron: "in the archive, only keep the last deck created for each
individual period per client, and organize them into folders per client").

- **A folder per client.** `promote_month` archives a superseded deck to
  `Archive/<id> <client>/`. The id is the key: an existing folder for that id is reused
  whatever its name, because delivery names differ by program ("Client 1539" on the
  Executive Review, "Client 1539 Federal Credit Union" on the CashPlease module).
- **The newest deck of each kind per period is kept** — kind being the program tags, so a
  client's September CP module and its September ICS-CP deck both survive (Aaron's choice
  over one deck per period). Newest is the deck's own build time.
- **Older ones are moved, never deleted**, to
  `Archive/_older decks - delete after review/<id> <client>/`. The share has no Recycle
  Bin, so emptying that folder is a person's decision. The tidy runs only after a
  successful delivery, so it can never cost one.
- **PDFs never move** — they are exported by hand before sending.
- A failed promotion still leaves Outputs as it found it, and now also removes a client
  folder it had just created.

The existing archive was reorganised the same way, through the same functions.
`tests/test_promote_month.py` pins the name parsing, the client folder, folder reuse,
the keep rule with PDFs left alone, and the tidy after delivery.

### 2026-09-14 — the pipeline root moved to the CSM_Reporting share

**`RPE_DATA_ROOT` is `\\PADMIS105\Velocity_company\CSM_Reporting`** (Aaron: "we have a new
folder for imports, exports, and other project files … repoint everything"). With the ODD,
DCO and workbook copy now covering all five CSMs' books, a root on one laptop was the wrong
home for it. No code path changed: every reader already resolves through `rpe_env`, so the
move was a copy and one `.env` line — the reason the path was never hardcoded.

- **Copied, then proven, then switched.** A full robocopy (1,926 files, 2.365 GB, 0
  failures), a SHA-256 comparison of every file, and a catch-up pass for the files other
  sessions wrote during the copy (247 more, 0 failures) — ICS Charts workbooks re-saved at
  15:38, 67 CSM client logos, and the 16:00 performance-page rebuild including its
  `published_hash`, so the 08:30 refresh does not republish an unchanged page. Nothing on
  either side was deleted.
- **The old local root is retired, not deleted.** `C:\Data Pipelines\RPE Pipeline` was
  renamed to `C:\Data Pipelines\RPE Pipeline (retired 2026-09-14 - use CSM_Reporting)`
  after verification (all 2,050 files intact), so nothing can keep writing to a copy
  nobody reads; the share is the one copy.
- **The share needs the VPN off-site**, the same as the source shares it copies from.
- `.env.example`, the example path in `rpe_env`'s "RPE_DATA_ROOT is not set" message, and
  CLAUDE.md **File locations** name the share.

### 2026-09-14 — the ODD copy pulls from all five CSMs' folders

**The daily watch only ever looked in Aaron's ODD folder.** The data team lands each
CSM's extracts in that CSM's own folder on `Velocity_company`, so the 08:00 copy and the
delivery dashboard's "has it landed" check saw one book out of five (Aaron: "update the
ODD copy to pull from all 5 CSM folders"). `deck_status.SRC_ODDD` now lists all five as
`CSM=path` entries — Aaron Burgard, Daniel Wood, Gregg Miller, James Gilmore, Jordan
Berkowitz — overridable with `RPE_SRC_ODDD` in the same format; a bare path still works.

- **Five naming conventions for one month.** `2026.09 Sep` (Aaron), `2026.09` (James),
  `September, 2026` (Jordan, Gregg), `090126` (Dan, the first of the month).
  `deck_status.odd_folder_period` reads all four and nothing else, so `Archive`, `2025`
  or a folder named after a client's core migration is skipped rather than guessed at.
  The old code globbed `<period>*`, which matched only Aaron's naming.
- **Every client's files, not only the roster's.** `copy_plan(..., stopped=...)` copies
  ODD extracts, DCOs, ARS workbooks, MRPCPM analyses and ICS workbooks for any client on
  the shares — every CSM's book (Aaron: "update the DCO and workbook copy to pull all
  clients too") — except the clients `clients.md` marks as stopped (1437, 1174, 1658
  today). The reports share was already scanned across all five account-manager folders;
  only the roster filter kept the other books out. With `clients.md` unreadable the
  stopped set is unknown and the copy falls back to the roster rule, which copies nothing
  rather than everything.
- **A client in two folders.** Same client and month in two CSM folders (a handover —
  1808 sits in both James's and Jordan's) takes the more recent write.
- **One unreachable folder is off VPN.** The run exits 2 and saves nothing, and the
  report names which folder failed. Scanning the four that answered would have reported
  every extract in the fifth as gone.
- The report tags each ODD line with the CSM folder it came from.

The first run after this lists the other four CSMs' extracts as new once; that is the
inventory catching up, not a landing. `tests/test_watch_sources.py` pins the four
namings, the named/bare root parsing, the tagged scan, the unreachable-folder rule, the
stopped-client exclusion and the tie-break; `tests/test_deck_status.py` follows the
month-folder lookup.

### 2026-09-14 — filter the performance page by CSM

**The RPE Client Performance page has a CSM filter at the top** (Aaron: "the RPE artifact
is going to need the ability to filter by CSM at the top"), above Products and Clients.
It uses the same chips: from "All CSMs" a click isolates one CSM, later clicks add or
remove, and shift-click isolates. The Clients row then offers only that CSM's clients,
the summary tiles and every section follow, and the choice is remembered per viewer.
Changing CSM resets the client selection, so a client picked under one CSM cannot leave
another CSM's view empty.

**Where the CSM comes from.** The data team files every client's reports under
`Velocity_clientreports\<period>\<Account Manager>\`, so the refresh reads that folder as
the client's CSM. It uses the newest of the last two months at or before the cycle: a
client moved between CSMs follows the move (1805 went from Matt Lindsey in 2026.08 to
Jordan Berkowitz in 2026.09), and a client whose files have not landed yet keeps last
month's CSM. The share needs the VPN, so the last answer read is kept in
`Build Artifacts/perf_dashboard/csm.json`. Without it, a morning off the VPN would blank
every CSM, move the content hash and republish.

**When the share names nobody**, the refresh uses the new `CSM` column of the CashPlease
roster in `clients.md`, then the CSM on the client's CashPlease settings record. The column
exists for the five CashPlease-only clients (1131, 1564, 1750, 1770, 1771): their reports
never land on the share and none has a settings record, so the first build showed them as
Unassigned. If the share and the column disagree, the share wins and the refresh logs the
disagreement, because the share is kept by the people who assign clients. **A client
nothing names is shown as Unassigned, never given a default CSM**: a guessed CSM hides the
client from the CSM who actually owns it. As of 2026.09 every roster client resolves to
Aaron Burgard.

The refresh now reads the roster through `build_month.read_cashplease_roster` (columns by
header name) instead of its own parser. That parser took Build from the third cell, so
the new column would have dropped every CashPlease client from the page. Who appears on
the page is still decided by `clients.md`, so it shows only Aaron's clients; other CSMs'
clients appear only if they are added there.

### 2026-09-14 — undo a recorded send from the performance page, with a confirming click

**A recorded send can now be undone on the page** (Aaron: "click the Sent button to undo
the recorded date, add a click to confirm"). The sent date in the Build readiness table is a
button: one click turns it into "Undo send?", a second click within five seconds removes
the record, and a click elsewhere or Esc keeps it. The old "undo" link only reached sends
recorded on the page and not yet folded into `deliveries.json`; a send already in the log
showed as plain text and could not be undone at all.

**An undo is a row, never a deletion.** The page cannot change `deliveries.json`, and a send
recorded on the page may already have been folded in by the time someone undoes it — so
deleting the page's row would have left the log's copy standing and the date would come back
at the next refresh. The page now writes `{"unsent": true, "undo_of": "<date>"}`, and Mark
sent after an undo writes a send row carrying `undo_of` too. `merge_sent` applies either one
only while `deliveries.json` still holds exactly that date: an undo removes the entry, a send
replaces it, and a row naming any other date is reported as stale and left alone, so an
older undo can never erase a send recorded after it. "deliveries.json wins" still holds for
every plain row. The page reads its own rows by the same rule, so it shows the result
before the refresh does. `tests/test_refresh_performance_dashboard.py` pins removal,
replacement, the stale cases and malformed undo rows; the `rpe-dashboard-refresh` task
instructions describe the exception.

### 2026-09-14 — the Mailing Response Summary lists a mailing still in progress

**A mailing whose response is not yet measured was on no slide.** 1549's
September deck showed "The program's first mailing" — Jun 2026 — while its ODD extract
(Mar26–Aug26) also carries an Aug 2026 mailing on 9,643 accounts with `Aug26 Resp`
blank for every one. `metrics_gen` keeps only "mature" mailings (those with a following
month of activity), which is right for every rate, and dropped the rest without a word.
The workbook does not list it either: its Mail Response Summary MM ("August 2026 Data")
carries Jun 2026 only (Aaron: "if the client has a mailing in process but incomplete,
list it here").

`metrics_gen` now emits `mail_in_progress` — each mailing with no following month and at
least one offer, counted the way the completed rows count (personal accounts carrying a
`<Mon> Mail` value). The builder lists it first as "<Mon YYYY> (in progress)" with the
offers sent and "Pending" in every response column — never a blank or 0.0%, which would
read as a drop that drew nobody. It never enters a rate or the trailing total. The
subtitle names it ("The program's first completed mailing; Aug 2026 still in progress.")
and the notes say why the figures are pending. The label does not match "Mon YYYY", so
`mailing_table_findings` still compares only completed mailings with the count the deck
states. When twelve completed mailings, the total and an in-progress row exceed the
template's 14 rows, rows are added and the table held to the template rows' 5.60in, so
it ends at 7.10in exactly as the delivered 12-mailing decks do (checked in a PowerPoint
render of 1204: fifteen rows, total last, nothing clipped).

**It also lists a mailing dated AFTER the extract's last month.** Five extracts ending
Aug26 already carry populated `Sep26 Mail` offers with no response (1204, 1509, 1537,
1539, 1676), and by the same rule those read "Sep 2026 (in progress)". Of the delivered
2026.09 decks, eight would change: 1038, 1549, 1705 (Aug 2026) and those five (Sep 2026).
Only 1549 has been rebuilt (staged; gate PASS, slide 13 the only difference).

`tests/test_metrics_gen.py` adds a mailing to the synthetic ODD's last month and asserts
it is listed as in progress with the completed rows and total unchanged.

### 2026-09-14 — CashPlease Program Settings in the review, and pills that wrap

**The CashPlease section gains a Program Settings slide** for a client whose production
settings are on file (Aaron: "add those to the CashPlease section of the RPE review").
The record is the client's row on the CashPlease page of the Velocity Product Settings
Power BI app, first pulled for 1632 on 2026-09-14 for their ops meeting. It now
lives at `Inputs/Product Settings/<id>_cp_settings.json` (a copy of
`C:\Data Pipelines\Product Settings\Inputs\1632\wesbanco_cp_settings.json`),
resolved by `rpe_env.cp_settings_file` — never read from the other project's tree.
`build_cashplease.py` passes it to `build_cp_gen.py`, which places the slide after the
Program Overview: loan terms beside eligibility and controls, and a program strip. The
module goes from ten slides to eleven and the combined section from five to six.

- **Production values only.** The ops deck's orange recommendations (a 120-day waiting
  period, a $150 first loan) are agenda items for that meeting, not settings, and are
  not on this slide.
- **Internal fields never reach the file.** The record carries Loan Notes ("Declined
  Best Practices…"), contract type, core, CSM, pricing and the regulator address.
  Speaker notes ship inside the `.pptx`, so the builder reads only the fields named in
  `SETTINGS_SHOWN`; a field added to the app later is ignored by construction.
  `tests/test_cp_settings_slide.py` plants sentinel values in every internal field and
  fails if any reaches the slide or its notes.
- **A record for another client or program is refused** (`Customer #`, `Record Type`),
  and so is one with no `_source`, since the slide's source note is built from it.
- **No record, no slide.** Seven of the eight CashPlease clients have no settings file
  yet. A slide of "Not recorded" would say nothing, so they keep the five-slide section
  and `build_cashplease.py` lists them by name at the end of every run.
- `Product Settings/` is excluded from `report_dirs()` and the watch's copy/prune scan
  (`rpe_env.NOT_SCANNED_KINDS`), like `ODDD/`: it is resolved by exact path.

**Every September CashPlease and ICS date pill wraps to two lines, and nothing said so.**
The settings slide's first pill, "As of September 14, 2026", rendered on two lines in
PowerPoint. The validator missed it because the pill box holds two lines and nothing
sits beneath it, and `single_line_overflow_findings` only fails a spill onto other text.
Worse, PowerPoint wraps before the measured text reaches the box: twelve pills rendered
through PowerPoint held one line at up to 0.940 of the usable width and took two from
0.974 — the settings pill was 0.993, "PTD · September 4, 2026" is 0.984.
`pill_wrap_findings` now REPORTS any pill past 0.955 (`PILL_WRAP_RATIO`). It is REVIEW,
not FAIL, because the fix is a cross-program style decision (a shorter date or a wider
pill) and is not made here. The settings pill uses the short month ("As of Sep 14, 2026").

### 2026-09-14 — the first four-program deck: a cover that overflowed, and a client with two names

Client 1539's September deck is the first combined Executive Review with all four programs
(ARS-ICS-MRPC-CP), assembled alongside ICS-CP decks for 1632 and 1734
(Aaron). Client 1632 and client 1734 passed the gate; client 1539 failed it three times, on two
defects no earlier combined deck could reach.

**The cover listed four products in a box that seats three.** `set_title_products` adds a
paragraph per program at the shell's 40pt, and the product box is 2.0" deep — exactly three
lines. Four ran about 2.7" deep and drew over "Client 1539 / Executive Review" beneath them.
`_fit_product_lines` now shrinks the product lines only when they cannot fit at their own
size, so two- and three-product covers keep exactly 40pt and no existing deck changes.

**The leak checks treated one client's two names as two clients.** 1539 is the
old reference client, so both "Client 1539" and "Client 1539 Federal Credit Union" are on
`validate_deck.REFERENCE_CLIENTS`. A name is skipped only when it appears on the deck's own
filename or cover — and the cover says "Client 1539" while the CashPlease workbook, and so
the CashPlease section's source notes, say "Client 1539 Federal Credit Union". Slides 42 and 46
failed as "a different client's provenance". `REFERENCE_ALIASES` now groups the two names,
and both `reference_leak_findings` and `source_note_findings` count a name as the deck's own
when any name in its group is. A genuinely different client still fails.

`tests/test_combined_cover_and_names.py` pins both: four products fit, two and three keep
40pt, the alias works in both directions, and client 1676's deck naming client 1539 is still a leak.

### 2026-09-14 — the Build readiness table sorts by every column

Every column on the performance page's Build readiness section is now sortable (Aaron):
click a header for ascending, again for descending, a third time to clear back to client
id order. The choice is remembered per viewer in `localStorage`; a stored value the page
does not recognise is ignored. Headers are buttons inside the `th`, so they work from the
keyboard and carry `aria-sort`, and focus returns to the clicked header after re-render.

Each column sorts on what it means, not on its markup: **Ready** puts ready before blocked;
**Inputs** orders by missing, then stale, then unconfirmed inputs; **Deck** puts this
period's build first; **Sent** puts decks still to send before sent ones. A row the column
does not apply to — no readiness check (the CashPlease-only clients), or no deck to send —
stays at the bottom in both directions, so flipping a sort never floods the top with blanks.
Ties fall back to client name in a fixed direction so equal rows do not reshuffle.

**Caught in testing:** Deck first treated "no deck" as not-applicable. Every built deck
ties, so the unbuilt rows sat at the bottom both ways and descending rendered exactly like
ascending — the click looked broken. No deck is the state that column exists to show, so it
is now the last rank and descending puts it first.

### 2026-09-11 — revenue under $1M reads in K, and promote_month stops being a trap

**Five copies of the money rule, and they disagreed** (Aaron: "when revenue is less than
$1M, state it in K"). The ICS Present Value callout divided by a million unconditionally
and printed **$0.83M** for $830K; `ics_charts_gen`'s donut centre fell back to a full
`$830,000`; `build_ars_gen` carried both an unconditional `m2()` and a correct `_fmtk` two
hundred lines apart; `build_mrpc_gen` wrote life-of-program in M whatever its size. All
now call `brand.usd_compact` — `$1.24M` at a million and up, `$830K` below, and the whole
figure under a thousand because "$1K" for $950 is worse than the characters it saves.
MRPC's "$95.6K in 2025" keeps its decimal: it already states K, and the rule is about the
unit, not the precision.

**The fifth copy was in the VALIDATOR, and it failed a correct deck.** `extract_findings`
formatted the EXPECTED `ltd_profit` with its own `/1e6:.2f}M` and looked for it verbatim
in the deck. The moment the builders started writing $830K the cross-check went hunting
for "$0.83M" and the golden deck went red. An expected value formatted differently from
the rendered one is not a check. `tests/test_brand.py` now scans all five files — code
only, since it was flagging its own explanatory comment.

**promote_month: two failures and the trap underneath them.**

A deck open in PowerPoint raised PermissionError, **aborted the whole run at the first
client**, and left that client's hand-made PDF in `Archive/` while its superseded deck
stayed live. Promotion is now all-or-nothing per client — anything already moved is put
back, and the orphan `shutil.move` leaves behind when it falls back to copy-then-delete is
removed — and a blocked client is REPORTED while the run continues, with the exit code
carrying it.

Underneath both: **`main()` resolved its destination from `rpe_env.outputs()` and ignored
its caller.** A test that built a temp `Outputs/` and passed the staging dir to `main()`
wrote into the LIVE folder and delivered 1204's deck under 1038's filename. Recovered from
`Outputs/Archive/` and rebuilt; nothing was sent, and an audit of every delivered 2026.09
deck's title-slide client against its filename found no other mismatch. The destination is
a `--outputs` parameter now, and `tests/test_promote_month.py` re-runs that exact scenario
and asserts the real folder is untouched.

That is three defects in one module from the same root: it reached for globals instead of
taking parameters. Import-safe, parameterised, and covered now.

**PDFs in `Outputs/` are deliberate** (Aaron, 2026-09-11): they are exported by hand before
sending, so they are not strays to clean up. `promote_month` archiving them alongside the
deck is correct — a PDF of a superseded deck is stale — and that move is now part of the
same all-or-nothing group.

### 2026-09-11 — promote_month could not see a colour change, and skipped the delivery

**The navy Summit banner was silently not delivered.** Client 1676 was rebuilt with the
recoloured banner, passed the gate at 0 FAIL, and `promote_month` reported it
`unchanged` and left the old deck in `Outputs/`. `same()` compared slide TEXT and IMAGE
blobs only — a shape's FILL is neither, so a rebuild whose only change is a colour was
indistinguishable from no rebuild at all. A check that cannot see the change reports
success, which is the failure mode this pipeline keeps paying for.

`same()` now also compares how the shapes LOOK: kind, box, solid fill and line colour,
per shape per slide. All of it is derived from shape properties, so it stays stable
across rebuilds the way zip bytes are not — and zip bytes are still deliberately NOT
compared, because they differ on every build and comparing them would re-archive an
unchanged deck every run, which is the thing `same()` exists to prevent.

Verified three ways before delivering: navy vs delivered -> False (the change is seen),
each deck against itself -> True (no false positives).

### 2026-09-11 — the ODD accessors, measured: metrics_gen ~10%, and where the time really is

`odd_rows` accessors run tens of millions of times per client, so the obvious per-row
waste was removed: `mkey` memoised (185,000 `strptime` calls for about three dozen
distinct month tokens), the constant columns (`Business?`, `Debit?`, `Stat Desc`) bound
once instead of hashed per row, the per-month column indices cached so `swipes`/`spend`/
`nsf` stop building `"Jul26 Sig #"` on every call, and `fnum` trying `float()` on the raw
cell first — it already tolerates whitespace and raises on exactly the inputs the
strip/replace path exists for.

**Measured, not assumed.** `metrics_gen` 9179 -> 8262ms on 1676 and 16424 -> 15892ms on
1539 (means of 2-3 runs): 3-10%. **`oddd_optimize` did not change at all** — it has its
own classifiers and barely touches the shared accessors. Every metric is byte-identical:
the `metrics.json` for 1038, 1204, 1676 and 1539 match their pre-change SHA-256 exactly.

**A hypothesis that measured worse, and was removed.** `resp()`/`mail()` accessors were
added to kill the `g(r, f"{m} Resp")` f-string in the hottest loop — 28 call sites. They
made it SLOWER: one call plus a string build became two calls, and 1676 went 8882ms with
them to 8262ms without. Reverted.

**Where the build time actually is** (1676, ~70s): `build_ars_gen` 18.8s, `charts_gen`
11.7s, `oddd_optimize` 10.0s, `metrics_gen` 8.9s, the rest in the extractors, the ICS
build and assembly. The ODD stages are 27% of the build and the largest single stage
touches no ODD row, so this whole change is worth about 1% end to end. Profile the chain
before optimising a stage of it.

**The one structural ODD lever left, NOT taken.** Building the retained row store costs
~3.0s and reloading the same store costs 0.35s, and three processes each build it
independently — about 5s per ARS client. If that cache is ever built it must be
CONTENT-ADDRESSED, keyed on a hash of the zip (~0.2s for 49 MB) and never on path+mtime:
a cache that can go stale manufactures precisely the stale-ODD failure this pipeline has
shipped before, where the wrong month validates perfectly because it is internally
consistent.

`tests/test_odd_rows.py` gains 58 equivalence cases pinning every optimised accessor
against a literal transcription of the original — 24 cell shapes against every column,
the month helpers, the flags, short rows, empty rows and an empty header map. This is the
vocabulary that drifted across three implementations once; "it still runs" is not the bar.

### 2026-09-11 — build-order audit: a duplicate pass, a stale deck picker, and the Summit gap

**ARS decks were restyled twice.** `build_ars_gen` runs `restyle_fonts` and then its
branding, geometry and layout-fit passes before saving; `build_month` ran `restyle_fonts`
AGAIN on the finished file. Measured on a delivered 49-slide deck the second pass changed
nothing on any slide — a subprocess and a full load/save per ARS client for a no-op — and
it re-applied font roles after `fit_layout` had clamped them. ICS and MRPC never had it,
so ARS was the odd one out. Removed.

**`promote_month` could not pick a CashPlease combined deck.** Its combined-deck test was
three literals — `("ARS-ICS", "ARS-MRPC", "ICS-MRPC")` — written before CashPlease became
the fourth program. An `ICS-CP` deck matched none of them and fell through to the "most
slides wins" tiebreak, which picked the right file for 1632 and 1734 by luck rather than
by rule. `program_tags()` now derives them from the filename convention, and a combined
deck with MORE programs wins, so `ARS-ICS-MRPC-CP` beats `ARS-ICS` when both are staged.

**...and could not be imported, which is why that went unnoticed.** It read `sys.argv[1]`
at module scope and did the whole job there, so importing it RAN it — the hazard CLAUDE.md
names for `metrics_gen`. Nothing could import the module to test `deliverable()`, so the
stale tag list had no test to fail. Restructured behind `main()`.
`tests/test_entry_points.py` now pins the class rather than the instance across all eight
drivers: resolve siblings from `__file__` and never the home directory, no `sys.argv` at
module scope, and a `__main__` guard.

**QA gap — nothing failed a deck advertising a Summit that had already happened.** All
eighteen delivered 2026.09 decks named a Summit eleven days gone.
`summit_slide.summit_period()` warned on stderr, but only when a build called it for a
reporting month, and a warning in a build log is not a gate.
`validate_deck.summit_date_findings` reads the slide in every deck. It is **REVIEW, not
FAIL, deliberately**: a deck built the day before an event is indistinguishable from one
built the day after it ended, and a rebuild of an older period must not be blocked.

**The template shells still carried the Boston slide.** `ars_template.pptx`,
`cashplease_template.pptx` and `multi-product_reference_deck.pptx` were stale on slide 2.
Built decks were correct — the builders replace it from the asset — but the shells are
what the gate validates, and the new rule caught all three. Refreshed through
`insert_summit_after_title`, the same one source the builders use. Baseline re-snapshotted.

**No checks were removed.** Counting findings per rule across eleven decks and templates,
13 of 17 produced zero — which is the PASSING state for a FAIL-level rule on a clean
corpus, not evidence of dead code. Deleting them would delete the checks that keep the
corpus clean.

**Known and NOT changed:** the ARS build streams the ODD three times — `oddd_optimize`
(10s), `metrics_gen` (9s) and `build_ars_gen` again, on client 1676's 49 MB extract out of a
70s build. Consolidating is a real refactor: these were re-implemented standalone once
before and drifted, which is why they now share `odd_rows.py`. It needs a decision, not a
drive-by.

### 2026-09-11 — the Summit slide's date banner is navy

The band behind "Fort Lauderdale, FL · November 4-5, 2026" arrived a medium blue that is
not in the palette (Aaron). It is now `brand.NAVY` (#00274C), read from `build/brand.py`
rather than typed in, so it moves if the palette does. Both runs on it keep their colours
and stay legible: the venue is orange, the date is BACKGROUND_1 (white).

Only the fill changed — no geometry, no text. **Decks were NOT rebuilt** (Aaron: "on the
next run"), so the eighteen delivered 2026.09 decks still carry the blue band and the next
rebuild picks this up.

### 2026-09-11 — the LibreOffice render check is gone; the package check absorbs what it can

**Removed, deliberately** (Aaron): LibreOffice is not going on the build machine, so
`qa_all.py`'s render smoke test — open each deck, convert to PDF, compare the page count
to the slide count — had never once run there. Every gate closed with a banner saying the
one check that proves a deck OPENS had been skipped. A check that cannot run is not a
check; it is a banner. Gone with it: `_find_soffice`, `render_check`, `--no-render` and
both skip banners.

**What it covered that nothing covers now.** Steps 1 and 2 read the deck THROUGH
python-pptx, which cannot see a malformed package — not hypothetical: seven 2026.08 ICS
decks passed at 0 FAIL while being unopenable. So the recoverable half moved into
`validate_deck.package_findings`, which reads the ZIP directly and needs no renderer:

- **any part name written twice.** Exactly the defect produced the same day by cloning the
  Summit slide — relating the asset's image Part carried its partname along, so a deck
  that already held `/ppt/media/image2.png` got the entry twice. The existing checks could
  not see it: they look at SLIDE parts, and these are media.
- **a CRC check on every member**, catching a truncated or corrupt part.

What is NOT recovered is everything past "structurally sound": a deck that opens but
renders wrong, a font that does not resolve, an image that will not decode. CLAUDE.md says
so rather than implying the gate still proves a deck opens, and says to open one deck
before a batch goes to clients.

**The new test found a bug in the new check.** `testzip()` RETURNS the first bad name on a
CRC mismatch but RAISES when a stream will not decompress at all, so a badly corrupted deck
threw `zlib.error` out of the gate — which reads as a broken validator, not a broken deck.
Caught and reported as a FAIL now. `tests/test_validate_deck.py` covers a sound package, a
duplicated part and a corrupt member.

All 18 delivered 2026.09 decks were re-checked against the stricter rules: 0 findings.

### 2026-09-11 — one Summit slide, from one file: Fort Lauderdale replaces Boston

**Every 2026.09 deck advertised a Summit that had already happened.** The slide read
"Boston, MA — August 31-September 1, 2026"; the next Summit is Fort Lauderdale,
November 4-5, 2026. Fourteen of the eighteen delivered decks carried it as text and the
other four as a picture.

**It was in two forms, and neither could be replaced from the pipeline.** ICS and MRPC
decks got `assets/Velocity Executive Summit.jpg` — a flat PICTURE of the slide — while
ARS and CashPlease carried the real one baked into their template shells. So replacing
the Summit meant editing three template shells AND re-exporting a JPG, which needs
PowerPoint or LibreOffice and therefore could not be done from here at all.
`insert_summit_after_title` now clones `build/assets/summit_slide.pptx` into every deck,
and the ARS and CashPlease builders call it like ICS and MRPC always did. That file is
also the one `summit_date()` reads, so the slide on the page and the date the build
derives cannot disagree. Replacing the Summit is now one file.

**The asset had never been committed.** `build/assets/summit_slide.pptx` has no history
before today: `summit_date()` returned None, `summit_period()` with it, and four tests
failed on the missing file. The Fort Lauderdale slide is the first committed copy.

**Cloning across decks corrupted the package until it was fixed.** Relating the asset's
image Part into a deck carries that Part's OWN partname with it, so a deck that already
had `/ppt/media/image2.png` wrote the entry twice — zipfile says "Duplicate name:" and
the result is malformed while every text and geometry rule passes, which is exactly how
the 2026.08 ICS decks shipped unopenable at 0 FAIL. Images are re-added from their bytes
through `get_or_add_image_part`, which assigns a free partname and dedupes by hash.
`tests/test_summit_insert.py` promotes that warning to an error and asserts no duplicate
zip entries, that no cloned picture has a dangling relationship, that the slide count does
not move when a Summit slide is already present, and that all four builders call the
shared insert.

The slide is replaced in PLACE when one is already there, never deleted and re-added —
freeing a partname is what hands a later slide the same number.

**The Summit slide had been exempt from the source-note rule by accident.** CLAUDE.md
requires a source line in every slide's notes; while this one was a flat picture it
carried no TEXT, so the validator's data-slide rule never reached it. The moment it
became the real slide, all six ICS-only and MRPC-only decks failed on a missing note.
The rule had always applied — the old shape hid it. `insert_summit_after_title` now
writes one note on every deck, DERIVED from the date line printed on the slide rather
than written as a constant, because a note naming last Summit's city is the stale caption
this pipeline keeps re-learning. The ARS shells' own line called it "standard ARS
Executive Review front matter", which stopped being true when every program began
cloning the same file.

`test_summit_period_reads_the_current_slide` pinned `2026.08` and now pins `2026.11`.
It is meant to fail when the asset changes: replacing the Summit should be a decision,
not a side effect.

### 2026-09-11 — the template shells had never had the geometry contract applied

**The Reg E rewording fixed the built decks and left the shells failing.** Rewording the
opt-in sentence to "have elected to extend their overdraft access to the debit card"
(2026-09-10) made it four lines in a box that holds three. `slide_geometry.py` was
rebalanced to give it the room, and every BUILT deck passed — the builders run that pass.
The shells in `templates/` do not, so `ars_template.pptx` and
`multi-product_reference_deck.pptx` sat at 1 FAIL each and the gate reported FAIL for
anyone who ran it. CLAUDE.md's rule is to fix the builder AND the template shell; only
half of that was done.

Both shells now have `slide_geometry.apply()` applied and saved, so they carry the same
geometry a built deck gets rather than a hand-measured approximation of it — one
definition, per that module's own docstring. What moved, on both Reg E slides (27 and 28)
of both shells: donut 2.85" -> 2.45", the three legend rows and their chips up by 0.38",
the caption to 5.35" and 1.10" -> 1.60" tall, the branch chart to 1.60" and 3.40" -> 4.50"
tall, its caption to 6.22". Plus a 0.02" nudge on "Who Responds — Balance Profile" from
the existing caption-below-chart rule. The ICS, MRPC and CashPlease shells moved nothing:
the contract is ARS-only, as its docstring says.

Slide 28 was fixed in passing — it carries the same box as 27 and the gate had not
flagged it, because the template's dummy sentence there happens to be shorter.

**promote_month.py could not run at all.** Its `sys.path` insert was
`os.path.expanduser("~/Projects/RetailPerformanceEngine/build")`, which is not where this
repo is — it sits at `C:\Projects` — so the script raised ModuleNotFoundError on import
and delivery had to be driven with a PYTHONPATH set by hand. It now resolves `build/`
relative to its own file, the way every other entry point does. A path written into code
is a path that is wrong on the next machine; that is the whole reason `rpe_env` exists.

### 2026-09-11 — the performance page lost every CashPlease figure, and gained a shareable export

**The CashPlease section was blank for all eight clients and nothing failed.** CashPlease
moved into this repo on 2026-09-10, and its build code was deleted from the standalone
checkout in the move. `refresh_performance_dashboard.py` still resolved the extractor as
`CASHPLEASE_HOME` or a sibling `CashPlease/build/cp_extract.py`, so it found nothing, and
the CashPlease block for every one of 1131, 1539, 1564, 1632, 1734, 1750, 1770 and 1771
reported missing. The run still exited `STATUS: changed`, which is what the scheduled task
publishes on — the next 08:30 would have put a page with a hole in it at the live URL.
The extractor is now resolved in-repo first (`build/cashplease_pipeline/cp_extract.py`),
with `CASHPLEASE_HOME` kept as a fallback for a pre-migration checkout. The same move had
left the DDA counts behind too: they are read from
`Build Artifacts/cashplease/dda_counts.json`, where `build_cashplease.py` writes them,
instead of through a `cp_env` import that no longer exists and whose failure was swallowed.

`tests/test_perf_dashboard_export.py` pins the extractor's resolved PATH, not merely that
one was found — asserting "not None" would have passed on the broken morning for anyone
with the old checkout still beside the repo. It also pins cp_extract's argument count,
since the refresh builds that command line by hand.

**`--export` writes a copy that can be handed to someone.** The published artifact is
wrapped in a document skeleton at publish time, so the template carries no
`<!doctype>`/`<head>`/`<body>` of its own and a saved copy opened from a file share has no
publisher to supply one. `--export [PATH]` emits the same rendered HTML inside that
skeleton — charset first, or the em dashes arrive as mojibake — with a `<title>` (the
template's lands in the body, where browsers ignore it) and a line on the page saying the
copy is a static snapshot of its period. The page's own pill says "Last updated", which
reads as something that keeps updating; a file passed around never will.

### 2026-09-10 — the YoY tiles were not year-over-year, and their captions named the wrong months

Cherry-picked from `claude/gallant-allen-dzs1zv` (`7a47b93`, written 2026-09-01 and never
merged), plus one more instance found on the slide beside it.

**The Items YoY figure was not a year.** `metrics_gen` searched the NSF series for the row
labelled `'Jun 25'` and compared it to the LAST row — so it was year-over-year only for a
June deck. On the 2026.09 decks delivered this week the last row is Aug 2026, making it a
**14-month change presented as year-over-year**:

| Client | Deck said | Aug'25 → Aug'26 |
| --- | --- | --- |
| 1038 | −10% | **−1%** |
| 1204 | −3% | **+1%** (wrong sign) |
| 1509 | +16% | **+13%** |
| 1676 | −22% | **−26%** |
| 1705 | +13% | **+4%** |

And a client whose series began after Jun 2025 found no row at all and fell to an `else 0`
branch, shipping a **phantom 0%**. The comparison is now the same month a year earlier by
month arithmetic; absent, it yields None and the tile reads "n/a" with a warning rather
than a zero.

**Three tile captions were template literals.** `(Jun 25 → Jun 26)` uses two-digit years
and `NSF/OD (June)` carries no year, so neither the as-of caption pass nor the
stale-caption gate could see them, and every deck shipped the reference client's months.
All three now come from the data.

The third — **Spend YoY** on the Debit Card Swipes & Spend slide — was not in the
cherry-picked commit. Its FIGURE was already derived correctly; only its caption was
stale, so the tile read "(Jun 25 → Jun 26)" over a number comparing Aug 25 to Aug 26. Same
shape, one slide over.

**The Reg E vintage axis was a typed `range(2018, 2027)`.** An account opened outside it
counted toward the vintage pool and then vanished from the chart, so the chart and its own
pool disagreed. The axis is the years present in the data now.

Verified on 1038 and 1204: `nsf_yoy` −1 and +1 against a window of `['Aug 25','Aug 26']`,
all three captions reading Aug. 721 tests pass.

### 2026-09-10 — CashPlease is merged into this pipeline

The CashPlease build ran out of `C:\Projects\CashPlease` against this repo's shared style
layer. It now lives here, as the fourth program: `build/cashplease_pipeline/` and
`scripts/build_cashplease.py`, dispatched by the new `cashplease-deck` subagent.

**No ARS, ICS or MRPC behaviour changes.** The pieces this depended on had already landed
— `--cashplease` and the four-product agenda in `assemble_combined`, the text-over-text
rule in `validate_deck`, `templates/cashplease_template.pptx`, and the roster in
`clients.md`. What moved is the build itself.

**Paths resolve through `rpe_env`, and `CP_DATA_ROOT` is gone.** The workbook and the DDA
count come from `Inputs/Weekly Summaries/` via `report_files()`, decks go to `Outputs/`,
and packs and figures to `Build Artifacts/cashplease/`. The separate CashPlease pipeline
folder on Drive is no longer read: two roots for one pipeline is the two-stores problem
that deleted `build/{ics,mrpc}_pipeline/data/`.

**Three deletions, each because the thing it duplicated now exists here.** `cp_qa.py` —
its check is `validate_deck`'s text-over-text rule, and the port is better than the
original: glyph boxes on both axes, priced per paragraph. `cp_env.py` — `rpe_env` resolves
these paths. The mirrored `brand.TEAL` / `periods.mon_yy` fallbacks in `cp_charts.py` —
they existed because `da20266` was not on `main`, and it is now. A fallback that can never
fire is a second definition of the palette waiting to drift, which is what `brand.py`
exists to prevent.

**One roster parser.** `cp_roster.py` is folded into `build_month.read_cashplease_roster`,
beside `read_roster`. Two parsers over one `clients.md` diverge, and these two already
proved it: the CashPlease table sits between the ICS-only table and Status changes, and
`read_roster` classifies a row by the section above it, so every CashPlease client was
briefly read as an ICS client — 1658 included, which has no RPE program at all
and is the exact row `clients.md` exists to keep unbuilt. A test now holds that shut.

**CashPlease is WEEKLY**, the only program in the cadence table that is not monthly, and
it always builds from the most recent workbook rather than the one nearest a deck's
period. So a CashPlease section inside a monthly Executive Review can report a later date
than the sections beside it. That is intended and visible: `assemble_combined` prints
each section's period.

Built on the 2026-09-06 workbook with the 2026-09-10 DDA counts: eight 2026.09 decks,
1658 skipped with its reason, 0 FAIL. `tests/test_cashplease.py` adds 19 tests, each one
a defect that shipped or nearly did — the 30-character sheet-name cap, the trailing-window
rule, L8 never reaching a slide, a NULL DDA count never becoming a zero.

### 2026-09-11 — sent is recorded from the performance page, and one section can no longer blank it

Aaron asked to mark a deck sent by clicking the "not recorded" chip on the RPE Client
Performance artifact, with no date to type. That chip is now a **Mark sent** button
(`scripts/perf_dashboard_template.html`) that records today's date against the deck named
in the Deck column, keyed on that deck's period — the same `<client>|<period>` key
`deliveries.json` uses, not the cycle period, which differ early in a month.

The page cannot write to this machine, so a click writes a row to the artifact's own
store (the `db` capability, declared on the artifact) and the daily refresh folds it into
the log: `refresh_performance_dashboard.py --merge-sent <read_db export>` merges before
rebuilding, so the republished page shows a plain sent date. **deliveries.json stays the
one ledger** — an entry already there is never rewritten, so a date corrected by hand
survives a stale page row, and a malformed row is reported and skipped rather than
repaired by guessing. A wrong sent date is the failure that lets a client go unsent, and
a second ledger is the two-stores problem that shipped month-old ICS figures in August.
A client with no built deck has no button at all: sent is recorded, never inferred.
Recorded-from-the-page sends carry an `undo` until they are merged, because a misclick
otherwise had no way back.

Also here, found while testing the above: **one failing section took the whole page
down.** A build that could not read the CashPlease rollup left `cp_peer` null, the peer
row threw on it, and the throw blanked every section AND the roster over one missing
figure. The peer row now states its absence, and `update()` renders each section behind a
guard so a section that cannot render says so while the rest of the page stands.

### 2026-09-11 — a watchdog for the daily source watch, and a registration drift fixed

Three mornings running (2026-09-09, -10, -11) the unattended 08:00 fire of the "RPE
Source Watch" scheduled task produced nothing: no log entry, no report, killed by
Task Scheduler at its 30-minute limit. The process was not hung in our code — it was
created SUSPENDED and never executed a single instruction (0 handles, 0 CPU, one
thread parked in Wait/Suspended). Every run started by hand on an awake machine
finished normally in 1-3 minutes, including a manual retry today that also surfaced
every python launch in this pipeline appearing twice in the process list — the
second a direct child of the first, identical command line and creation timestamp —
consistent with (never positively confirmed) Symantec Endpoint Protection
intercepting process creation and relaunching under its own supervision. Because the
process never gets far enough into our code to run a timeout, the fix cannot be a
code-level one; it has to watch from outside.

`scripts/watch_task_watchdog.ps1` + `scripts/register_watchdog_task.ps1` add a
second scheduled task, "RPE Source Watch Watchdog", firing 15 minutes after the main
task. A healthy morning is a silent no-op (checked: `Report-IsFresh`). Otherwise it
finds any `watch_sources.py` process matching the suspended signature (near-zero CPU
and handles, old enough a healthy run would be done), kills the whole process tree,
and retries the main task — up to two cycles before logging for a human. Verified: a
real idle-but-running process (handles ~123) is correctly NOT flagged; the
stale-report-but-nothing-stuck branch correctly logs and exits for a human; the
healthy-and-fresh branch is a confirmed silent no-op, including through
`Start-ScheduledTask` end to end. The kill-and-retry branch itself is code-reviewed
but not fire-tested against a genuine suspended process — this environment's
sandboxing refused the `CREATE_SUSPENDED` process-creation call needed to manufacture
one, even for a `notepad.exe` control case.

Also fixed: `register_watch_task.ps1`'s checked-in `Argument` string had not been
updated when `--mail` was added to the live task on 2026-09-09 — re-running the
script would have silently dropped mail reading from a task that already had it.

**No client-facing figure moves.** The point is that a morning's inputs reach
`Inputs/` even when the unattended trigger is hit by whatever this is.

### 2026-09-11 — the daily source watch had not run for three days, and nothing knew

**The 08:00 scheduled task produced no check on 09-09, 09-10 or 09-11.** Not a slow
run, not a hang: the process never executed a single instruction. All three were still
resident when this was diagnosed, each showing **zero CPU time ever, zero handles, zero
modules loaded, 2.4 MB peak working set and 7.7 MB peak virtual** against 89 handles and
4 GB peak virtual for a healthy venv interpreter. They were created by the scheduler and
left SUSPENDED, then killed at the 30-minute execution limit.

So it was none of the things it looked like. Not the Outlook hang fixed in `6b61c27` —
the 09-09 run predates `--mail` and failed identically. Not the share scan blocking off
VPN, not `copy_plan`, not prune: `import` never ran, let alone `check()`. Task Scheduler's
own log splits it cleanly — **every unattended time-triggered fire was killed at the
limit; every run started by hand on an awake machine finished in two to three minutes.**

Nothing landed on the shares during the three dead mornings, so no input was missed. What
was missed is that nobody noticed for three days.

**`watch_sources.py` now keeps a run record** (`Build Artifacts/source_watch_runs.json`):
a start stamped before the first share call, a finish stamped after the report is written
and before the mail step. `run_health()` reads it and answers one question — has the daily
watch actually been running — measuring age from the last FINISH, because a killed run
leaves a start with no finish and a run that never starts leaves neither. A damaged record
reads as unknown, never as healthy, and never stops a run: this is bookkeeping about runs,
the opposite trade to the inventory, which is still refused rather than read as empty.

**The check that would have caught this had to live outside the process.** A heartbeat
inside the watch cannot report a run that never starts — nothing in this script could have
caught it. So `refresh_performance_dashboard.py`, which runs at 08:30 on a different
scheduler, prints `source watch: ok|STALE|NOT RUNNING` every morning, and the delivery
dashboard raises a banner: a watch that has stopped means "not copied" below may be the
watch's silence rather than the data team's. `--check-stale` asks the same question from
anywhere, and scans nothing, so it answers off VPN.

**The fire is retried.** `register_watch_task.ps1` registers hourly repeats for four hours
after 08:00 with `-WakeToRun`, on the reasoning that a later fire meets a machine that is
properly awake. The execution limit drops 30 -> 20 minutes so a stuck fire is cleared
before the next one is due, or `MultipleInstances IgnoreNew` would drop it. The repeats
are cheap: `--once-daily` exits at once after a run that **reached the shares** — a run
that found the VPN down does not stop the later ones going to look, which is also why
`run_health` ignores outcome and `completed_today` does not.

The script also gained `-Repo`, because it could only ever register the checkout it lived
in, and it now omits `--once-daily` when the target checkout's `watch_sources.py` does not
know the flag. This script is routinely newer than the code it registers; an unrecognised
argument would make every fire exit without checking anything — trading three silent
mornings for a permanent silent failure.

`--mail` was also added to the registration, which had drifted: the live task passed it,
the script that writes the task did not.

### 2026-09-10 — the Reg E slides are rebalanced, and the opt-in sentence reworded

**The branch chart was 3.40" tall and stopped at 5.35**, leaving roughly 1.4" of empty
slide under its caption while twelve bars and a rate line shared half the height the donut
column used. It is now **7.60 x 4.50**, running 1.60 to 6.10 alongside the left-hand stack,
with the caption following it down to 6.22. `charts_gen` DIM moved to 1520 x 900 to match
the box aspect, or the PNG would stretch.

Making the box taller made the chart WORSE at first: `chart_lib` sized the matplotlib
figure from its height (`H x aspect`), so a taller box produced a NARROWER figure — 5.40"
instead of 7.15" — with the same 10pt tick labels, and "3,825" met "2,434" under the bars.
The figure is now never rendered narrower than the box it lands in. The take-rate chart is
unaffected: identical figure at 8.20 x 3.20 before and after.

**"…are opted in to overdraft" became "…have elected to extend their overdraft access to
the debit card"** (Aaron, 2026-09-10) — the old phrasing reads as opting in to overdrafts
themselves, when the election is about extending existing access to the card. Changed in
both template shells and the builder swap.

That sentence needs FOUR lines at 16pt in the 3.75" left column and the box held three, so
**the gate failed the build** rather than letting it wrap into the page number. The donut
gives up 0.40" (2.85 -> 2.45), the legend moves up with it, and the sentence gets 1.60".
Nothing is shrunk below the 16pt floor.

Three positions that `build_ars_gen` and `slide_geometry` both set — the branch caption,
the legend rows and the summary sentence — now have **one owner**, `slide_geometry`. Two
owners for one stack is how a caption ends up floating in the middle of a taller chart.

All ten deliverable clients rebuilt at 0 FAIL and delivered; 12 Reg E charts verified at
the new height, 6 sentences verified reworded.

### 2026-09-10 — the daily source watch hung in Outlook two mornings running; it cannot now

The 08:00 "RPE Source Watch" runs of 2026-09-09 and 2026-09-10 were killed by the
scheduler at the 30-minute limit (Task Scheduler event 329), with nothing logged.
By hand the whole run takes about two minutes, mail step included. The hang is a COM
call into Outlook while it is starting up after login: `Dispatch` blocks with no
timeout and a thread cannot interrupt it. Meanwhile eleven files had landed on the
shares since 2026-09-08, six of them for roster clients, and none had been copied —
the share check had finished in under a minute both mornings and died unwritten.

Three changes in `scripts/watch_sources.py` and `scripts/mail_sources.py`: the share
results are written before the mail step; the mail step runs as its own process with a
ten-minute deadline (`mail_step`, `MAIL_TIMEOUT`) and a timeout is reported as
"TIMED OUT" rather than lost; and `_outlook()` attaches to the running Outlook with
`GetActiveObject`, which fails at once while Outlook is starting, and only launches a
windowless instance with `Dispatch` when none is running. Pinned by four tests in
`tests/test_watch_sources.py`, including that the report and inventory exist on disk
before the mail step is entered.

Run by hand today after the diagnosis: 6 copied (1218 and 1549 DCOs and ODD extracts,
1539 and 1549 September workbooks), 4 superseded removed, mail step 0 to take.

**No figure moves.** A morning's landings now reach `Inputs/` even when Outlook is busy.

### 2026-09-10 — the dashboard shows build READINESS, not just what was built

Three changes to the "RPE Client Performance" artifact (Aaron, 2026-09-09/10).

**"Clients and decks" became "Build readiness · <period>".** It listed the newest deck
BUILT; what is in front of you at the start of a cycle is what CAN be built and what is
missing. Each row now reads ready or blocked, names what it is blocked on, and shows one
chip per required input — carrying that product's colour, red with a cross when missing,
amber when stale, with the detail in its tooltip. The header counts `N of M ready · K
built`. Client 1075 reads "blocked: ARS workbook", which is the true answer for that client
today.

The readiness comes from `deck_status.collect()`, not a second implementation, so this
page and the delivery dashboard cannot disagree about whether a client is ready. It
degrades to "not checked" rather than failing the refresh — which is what the five
CashPlease-only clients show, since they are not on the roster `deck_status` reads.

**The provenance footer is a bulleted list**, one line per program, plus a new Build
readiness line naming its sources and stating that the CSI shares are not checked there,
so readiness reflects what is on this machine. It was a single dense paragraph carrying
five different sourcing rules.

**A "Last updated" pill sits under the title.** It carries the time as well as the date,
because the page can be refreshed several times a day; `content_hash` already excludes
`generated`, so the timestamp cannot cause a spurious republish.

### 2026-09-09 — branch-chart rate labels moved into a band above the line

They rode their own markers, which put them in the gap between the rate line and the
bars — and that gap closes exactly where a branch is both large and typical. Client 1676's
377-account branch topped out a hair under its own 81% label on the personal take-rate
slide, shipped this morning.

The labels now sit at one constant height above the line. A bar cannot reach them,
because the bars are held to the lower band by their own headroom, and each label is
still directly above the branch it belongs to. The halo stays: on a chart whose rates
run near the top, the line passes beneath the band and must pass behind a number rather
than through it. `tests/test_branch_chart.py` watches where the text is actually drawn.

Affects all four branch charts. **No figure moves**; the decks in `Outputs/` carry the
old placement until they are rebuilt.

### 2026-09-09 — no backup copy; the original sources are the backup

Reverses this morning's write-only-backup decision (Aaron, 2026-09-09). There is no
second copy of the pipeline tree and nothing syncs it anywhere. Every input can be
re-fetched from where it came from — the CSI shares hold the ODD extracts, DCOs, ARS
workbooks and MRPCPM analyses; the mailbox holds the MRPC / CashPlease reports and the
ICS workbooks — and `watch_sources.py --copy --mail` is how they come back. Outputs are
rebuildable from those inputs by definition, and `Outputs/Archive/` keeps every
superseded deck.

Google Drive is gone from the project: **~236 references across 20 files**, including a
set of code identifiers that had become actively misleading once the tree moved —
`drive_glob`, `rec["drive"]`, `drive_odd`, `_drive_periods`, `--no-drive`, `drive_state`
— all naming a location nothing used any more. Also removed: `.env.drive.bak`, the Mac
Google-Drive example root, and the Drive-streaming hints in `rpe_env`'s error messages
("mark it available offline"), which advised a fix for a problem that can no longer
occur.

**This file is deliberately untouched** (Aaron, 2026-09-09 — "keep the changelog, strip
the rest"). Its purpose is that a reversal is findable, and the move off Drive is exactly
such a reversal; scrubbing it would erase the account of how the pipeline got where it
is. `docs/PRD-2026-08-26-…` is marked superseded at the top for the same reason — its
body describes the Drive era accurately and rewriting it would falsify a dated document.

**No figure moves**; `deck_status 2026.09` reports the same 15 clients / 11 ready / 10
built, and the watch and mail steps run unchanged.

### 2026-09-09 — the daily run takes the inputs that arrive by email

MRPC and CashPlease reports (Bradford Sanders) and ICS workbooks (Matt Milliman) never land
on the CSI shares. `deck_status` has said "arrives by email / n/a" for the ICS workbook
since 2026-08-31 because there was no source-side signal to wait on. There is one now.

`scripts/mail_sources.py` reads Outlook over COM — chosen over Graph because the scheduled
task already runs as the logged-on user, so there is no app registration or consent to own
— and `watch_sources.py --mail` runs it as part of the 08:00 check. The task now passes
`--notify --copy --prune --mail`.

Findings from building it, each of which is now a rule:

- **The Inbox is not where these live.** A 45-day Inbox scan read 35 messages and 123
  attachments and found neither sender: a rule files them into **Archive**. The scan covers
  Inbox and Archive plus subfolders.
- **An Exchange sender's `SenderEmailAddress` is an X500 `/o=` path**, not an address, so
  matching on it accepts nobody. Resolved through the Exchange user, then
  PR_SENT_REPRESENTING_SMTP_ADDRESS. Matching is on the SMTP address only — a display name
  is spoofable — and each sender may supply only their own kinds.
- **Only the newest of each thing.** A 120-day scan proposed 25 files; twenty were
  superseded weeklies the pipeline never reads and `--prune` would have deleted the same
  run, and one was a 2026.05 ICS workbook for a client already holding 2026.07. With the
  rule applied: **1 file to take, 21 skipped, each with its reason.**
- A local copy written after the message arrived is not clobbered — the same
  recalculated-workbook guard the share copier has.
- An attachment whose name does not match `<id>-<period>-<kind>` is parked in the legacy
  folder and reported.

Read-only throughout: nothing is marked read, moved or deleted. An unreachable mailbox is
reported and skipped rather than failing the share check. 24 tests, all driving an injected
message list so they run without Outlook.

### 2026-09-09 — the pipeline runs locally; Drive is a write-only backup

`RPE_DATA_ROOT` is now `C:\Data Pipelines\RPE Pipeline` (Aaron, 2026-09-09). The tree
moved with robocopy — **308 files, 1.229 GB, 0 failed, 0 mismatch** — and was verified by
file count, byte total per folder and hashes on a sample before `.env` was repointed.
`deck_status 2026.09` reads identically from the new root.

No code changed: every path resolves through `rpe_env`, which is the whole reason that
indirection exists. What did change is the documentation that would have undone it —
CLAUDE.md said "Google Drive is the source… on every machine" and, separately, **"do not
point `RPE_DATA_ROOT` anywhere under `C:\Data Pipelines\`"**. Both are rewritten, with
the old rule kept as dated history and labelled so it is not "corrected" back, plus a note
that `Renewals Pipeline` is a different project sharing that parent. `.env.example` too.

**One source, always**: the backup direction is local → Drive and never the reverse. A
file read back from Drive recreates the two-stores problem that shipped month-old ICS
figures in August. *Nothing pushes local → Drive yet — that mechanism is still to build.*

### 2026-09-09 — inputs are sorted into a folder per kind

Everything landed in one flat `Inputs/ARS & MRPC Reports/` — DCOs, ARS workbooks, MRPC
analyses, ICS workbooks, ICS Charts and the weekly summaries together, 55 files deep, with
the kind readable only from the filename. `scripts/watch_sources.py` now files each copy
by kind on arrival:

| Kind | Folder | Existing files moved |
| --- | --- | --- |
| DCO | `Inputs/DCOs/` | 17 |
| ARS workbook | `Inputs/ARS Workbooks/` | 10 |
| MRPCPM analysis | `Inputs/MRPC Analyses/` | 6 |
| ICS workbook | `Inputs/ICS Workbooks/` | 8 |
| ICS Charts | `Inputs/ICS Charts/` | 12 |
| Weekly summaries | `Inputs/Weekly Summaries/` | 2 |

All 55 classified, none unrecognised, moved rather than copied. `Inputs/ODDD/` is
unchanged.

**`rpe_env.INPUT_KIND_DIRS` is the only place the folder names live.** Readers resolve
through `rpe_env.report_dirs()` / `report_files()` — `build_month`, `deck_status`,
`build_ics_gen`'s workbook-period check and the dashboard refresh all changed from globbing
one literal folder to globbing the set. The set still includes the old flat folder, for
good, so a file dropped there by hand still resolves and the sort never had to be perfect.

Two rules the copier keeps: a file Inputs/ already holds is replaced **where it is**, so
sorting cannot create a second copy of a workbook sitting in the legacy folder; and prune
compares names across every folder, since a superseded file and its replacement no longer
share one.

**No figure moves**; `deck_status 2026.09` reports the same 15 clients / 11 ready / 10
built before and after.

### 2026-09-09 — the source-watch report said "Drive" while writing to C:

After the move the daily report still read *"not yet current on Drive"*, *"Drive: differs"*,
*"Would copy to Drive"*, *"Copied 1 to Drive."* — describing a destination it no longer
used. 19 strings corrected, four test assertions with them. The destination itself needed
no change: it was always `rpe_env`'s answer, never a literal.


### 2026-09-08 — the Summit one-pager and the monthly deck now share one before/after

Aaron: "the Summits and the regular delivery decks should use the same logic." They did
not. `responder_activity.py` (the one-pager) claimed in its own docstring to mirror
`metrics_gen` (the deck) "so the one-pager agrees with the client's deck instead of
restating it", and differed in four ways at once:

| | deck | one-pager |
| --- | --- | --- |
| cohort | every personal responder | only those still `Elig=Yes` at the snapshot |
| after window | 6 fixed months | every month to the end of the extract |
| winsorizing | ONE cap over before+after | a separate cap per window |
| headline | pooled over responder-observations | mean of the per-mailing means |

Every difference pushed the same way. On 1676, measured against the same
extract on the same day:

| | one-pager (was) | deck, and one-pager now |
| --- | --- | --- |
| responder spend | $459 → $999 (**+118%**) | $467 → $947 (**+103%**) |
| responders | 8,153 | **9,962** |
| customers reached | ~510 / mailing | ~623 / mailing |
| mailings | 15 | 12 |

A Summit attendee could have been handed a one-pager saying +118% while their own
monthly deck said +103%, and 1,809 responders — 22% of them — were missing from the
one-pager because they had closed or gone ineligible since responding. That is the
survivorship filter `metrics_gen` dropped on 2026-08-27; the one-pager kept it.

**The fix is one function, not two matching ones.** `build/ars_pipeline/before_after.py`
holds the measure — cohort, window ladder, winsorizing, pooling, the offer split and the
NSF/OD figures — and both entry points call it. It is import-safe, like `odd_rows`:
importing `metrics_gen` RUNS it (`sys.argv` at module scope), which is the hazard that
made the one-pager re-implement everything in the first place.

Verified behaviour-preserving for the deck: rebuilding 1676 before and after the
extraction gives **121 metric keys identical, none differing**, plus one new key the
one-pager needs. `tests/test_before_after.py` pins each decision and that neither caller
keeps a copy. Also fixed while there: the one-pager's method note described the old
window and cohort as fixed text, and its two headline tiles hardcoded a `+` sign that
would have rendered "+-5%" on a decline. `responder_activity` now also keeps the `MTD`
column, without which its NSF/OD figures would have come back 0 while the deck reported
them.

### 2026-09-08 — responder before/after now measures 6 months after the mailing

Both Responder Activity charts (Before vs After Mean, and by Offer) compared a 3-month
baseline against the **3** months after each mailing. They now compare it against the
**6** months after (Aaron, 2026-09-08).

Measured across all nine ARS clients first, on the mailings every window supports so
that window length was the only difference. The gain decays, consistently, and three
months does not show it:

| Client | Threshold gain, 3 mo | 6 mo | all months after |
| --- | --- | --- | --- |
| 1038 | +50% | +44% | +39% |
| 1075 | +50% | +45% | +40% |
| 1204 | +77% | +68% | +63% |
| 1509 | +93% | +83% | +71% |
| 1537 | +83% | +73% | +69% |
| 1539 | +81% | +71% | +63% |
| 1676 | +97% | +86% | +78% |
| 1705 | +71% | +62% | +55% |

Six months still shows the lift holding well clear of baseline, which is the durable
claim; three months reads closest to a spike. **"All months after" was rejected**: each
bar's window is a different length — the oldest mailing averages 30-plus months, the
newest one — so the bars decline left to right partly by arithmetic. That is the defect
the fixed window was introduced to fix.

Cost: the newest one or two mailings drop out (Client 1676 14 → 12; the axis now ends Jan
2026, not Mar 2026). A young program falls back down a ladder that shrinks the AFTER
side first — the baseline is what the comparison is anchored to, so it gives ground
last — and both lengths are recorded (`ba_before_months` / `ba_after_months`) and stated
on the slide, so a 3-and-1 comparison is never passed off as a 3-and-6 one. The chart
legend derives from them too; it read "After (3-mo window)" as a constant.

1676: pooled Threshold **$548 → $1,078 (+97%)** becomes **$547 → $1,015
(+86%)**; the Mean slide's headline **$467 → $947 (+103%)**.

### 2026-09-08 — "NSF/OD activity stayed roughly flat" was canned; it now carries figures

That clause sat, as fixed template text, beside the NSF/OD panel of the very chart that
measures it. It is the sentence behind the client 1539 correction and Aaron's +/-2% rule
(2026-08-31) — the rule was written, the sentence was not fixed.

It now follows the data and states the figures: within +/-2% reads "almost flat", a rise
states the increase, a fall says the mailings did not have an impact on NSF/OD activity.
`metrics_gen` pools NSF/OD items per responder per month across every responder-mailing
observation, unwinsorized, so the clause agrees with the panel beside it.

**1676 was not flat**: 0.33 → 0.36 items per responder per month, **+9%**. The
slide had been saying otherwise.

Also derived: "Debit spend rose after every mailing" is a claim about all of them, so it
is now made only when it is true of all of them, and states the count when it is not.
(Client 1676: 12 of 12.)

### 2026-09-08 — branch charts: no program-average line

Removed from all four (Aaron, 2026-09-08). The figure is the donut on the Reg E slides
and the 12-Mo Take Rate tile on the take-rate slides, so the dashed rule was a third
rendering of a number already twice on the slide. The four captions dropped their
"Dashed line = X% …" sentence in both `ars_template.pptx` and
`multi-product_reference_deck.pptx`, and the builder swaps that filled that figure in
are gone — a swap matching nothing fails the build, which is what would have caught a
half-done version of this. `tests/test_branch_chart.py` watches for the `axhline` call
rather than reading the source, so a line reintroduced by any route fails.

### 2026-09-08 — branch charts: accounts in the bars, rate on the line

The four branch charts — 12-Month Take Rate Personal (image11), Business
(biz_branch), Reg E All Personal (image14), Reg E Last 12 Months (image16) — drew the
RATE as the bars. A rate without its denominator is not readable: a branch with 15
accounts and 4 opt-ins drew exactly as tall as one with 900 accounts at the same
percentage. Accounts opened now set the bar height and the rate is a line on its own
axis. (The program average was kept as a dashed reference at first and removed the
same day — see the entry above.)

What it surfaces: on 1676, branch **1004 is the largest by a distance — 513
of the last twelve months' accounts, roughly twice the next branch — and the worst on
new-account Reg E opt-in at 8%** against a 14% book. The old chart drew it as the
shortest bar on the slide and said nothing about its size.

Details: one renderer (`chart_lib.branch_chart`) now serves all four — `c_rege_branch`
had its own near-copy that had already drifted on halo, headroom and tick sizes. The
account count sits under the axis beneath its branch number rather than above the bar,
because above is where the rate line lives and the two collide exactly when a big
branch has a low rate. The average line was grey rather than the series colour so it did not
read as a second line where the two cross — it was removed outright the same day (see
above). The rate axis stops at 100%: 1.30x label headroom over a 99% peak
had been printing a 120% tick. The business chart's line is TEAL over its navy bars
(STYLE.md — a mark is never drawn in the canvas colour).

**No figure moves**; the bars now carry a second measure that was not on the slide.

### 2026-09-08 — five ARS charts never adopted `MMM'YY`; a render-time guard now enforces it

`mon_yy` settled the axis format on 2026-09-01 and three ARS charts adopted it. Five
did not, because they build their labels by string-slicing and so call no formatter
for anything to check:

| Chart | Slide | Drew | Now |
| --- | --- | --- | --- |
| `c_before_after_split` (image31) | Before vs After by Offer | `Feb24`, flat | `Feb'24`, 45° |
| `c_before_after` (image10) | Before vs After (Mean) | `Feb24`, rotated 90° | `Feb'24`, 45° |
| `c_sustained` (image9) | Sustained Respondent Activity | `Sep '23`, 30° | `Sep'23`, 45° |
| `c_monthly` (image5) | Monthly incremental revenue | `Aug` — **year discarded** | `Aug'25` |
| `c_ranking` (image6) | Ranking by Tier (y-axis) | `Sep 2023` | `Sep'23` |

`c_monthly` was the one that could mislead: `m.split()[0]` threw the year away on a
12-bar axis that spans two of them, so `Aug'25` and `Aug'26` would have been
indistinguishable had the window ever covered both.

**The check.** `periods.install_month_axis_guard()`, called at the top of all three
chart modules, wraps `set_xticklabels` / `set_yticklabels`: a label `parse_month`
recognises must already equal its `mon_yy` form, or the render raises
`MonthAxisError` and the build stops. It runs where the label is DRAWN because that
is the only place the value exists — a source lint sees `cats`, not `"Feb24"`.
Categories that are not months (branch numbers, offer tiers, age bands, `2025 YTD`)
pass through untouched. `tests/test_chart_axes.py` pins both directions.

`periods.parse_month` also now reads `Sep '23` (space *and* apostrophe). It was the
form Sustained actually drew and the one form the parser could not read, so the guard
would have looked straight past the chart that prompted this.

**No figure moves**; five axes change how they read.

### 2026-09-08 — the ARS builder refuses an unevaluated workbook

`build/ars_pipeline/base_guard.py` holds the one check (at most one month in the
program, no lifetime revenue, no current revenue = the template's defaults). Both
extractors (`extract_base_gen.py`, `base_tab_extract.py`) and `build_ars_gen.py` exit
with `UNEVALUATED WORKBOOK: <file> ... open it in Excel, save, and rebuild` instead of
producing a base of zeros; the dashboard refresh imports the same function and reports
the row. `tests/test_base_guard.py` pins that every ARS entry point uses it.

Why: the guard the dashboard got earlier today would have caught 1539's $0 page and
let the same workbook build a deck saying client 1539 has run ARS for 1 month with $0
in revenue, in prose, on slide 6. Nothing on the deck would have flagged it — a
month-1, $0 client is a shape the builder accepts.

**No figure moves**; a build that would have shipped zeros now stops.

### 2026-09-08 — the copy step overwrote a recalculated workbook; it no longer can

The first `--copy` run replaced Drive's `1539-2026.08-Client 1539-Workbook_v2_1_0.xlsx`
with the share's copy because the two differed in size. The share's copy had never
had its formulas evaluated — Executive Financials MM read "Months in the Program: 1,
Mailings to date: 0" and every revenue cell 0 — while the Drive copy had been opened
and saved in Excel, which is what gives the extractors values to read. The dashboard
rebuilt from it showed client 1539 with $0 revenue; a deck built from it would have
too. Recovered by recalculating the Drive copy in Excel (COM, `CalculateFullRebuild`,
save): months 96, mailings 38, current revenue $154,881.24, matching the shipped deck.

Two guards: `copy_plan` now overwrites a "differs" file only when the SOURCE is the
newer write (a real re-landing); a Drive copy modified after the landing is a
deliberate change and stays. And `refresh_performance_dashboard.uncalculated()` reports
a workbook whose base extracts as one month, no mailings and no revenue as "carries no
calculated values — open it in Excel and save", instead of rendering zeros.

Open question for Aaron: whether other landed workbooks arrive unevaluated too. The
seven September workbooks copied today all carry values; 1539's August one did not.

### 2026-09-08 — the performance dashboard shows each client's newest figures, not one cycle's

`refresh_performance_dashboard.py` picked the ARS workbook, the figure sidecar and
the decks by the cycle period alone. The first September rebuild showed what that
costs: three ARS clients (1075, 1539, 1549) lost their section because their
September workbook had not landed, every client read "not built" because no
September deck exists, and every mailing-response cell went blank. It now takes,
per client, the newest ARS workbook, the newest shipped-deck sidecar and the newest
built deck at or before the cycle period, and the page tags a row whose workbook or
deck is older than the cycle ("workbook 2026.08", "built 2026.08 — no 2026.09 deck
yet"). The footer reads its source lines from the dataset instead of carrying dates
by hand. The scripted 2026.09 page: seven ARS clients on September workbooks, three
tagged August, all decks tagged August.

**Figures move on the page**: the seven September workbooks carry August data, one
month on from what the page showed. Nothing client-facing is touched.

### 2026-09-08 — superseded inputs are deleted from Drive

`watch_sources.py --prune` (passed by the "RPE Source Watch" task after `--copy`)
deletes a file in `Inputs/ARS & MRPC Reports/` when a newer version of the same thing
is there: same client and kind with a later period, or the same weekly family with a
later stamp. The newest is always kept, a lone file is never touched however old, a
tie (a weekly and its "- Copy") keeps both, and the ICS Charts workbooks, ODD extracts
and anything unpatterned are out of scope. The first run removed 53 files (the
2026.07 and 2026.08 DCOs, ARS workbooks and MRPCPM analyses that 2026.09 landings
superseded), leaving 55.

Why: Aaron asked (2026-09-08) that old versions go once an updated input exists.
Every builder resolves the newest file for its period, so nothing reads the pruned
ones; the one visible effect is that the delivery dashboard's input columns for a
past period now read "not copied" — that period's decks are built and sent, which is
the column that matters.

### 2026-09-08 — the daily source check now copies roster clients' files to Drive

`watch_sources.py --copy` (passed by the "RPE Source Watch" task) copies every file on
the CSI shares for a roster client that Drive lacks or holds a different landing of into
`Inputs/`: DCOs, ARS workbooks, MRPCPM analyses and ICS workbooks to `ARS & MRPC Reports/`,
the ODD extract to `ODDD/<id>_ODDD.zip`. Copy-only, `.part`-then-rename, size-verified.
The ODD extract is copied only from the NEWEST month on the share per client: with two
months scanned and no period in the Drive filename, last month's extract at source
"differs" from Drive forever once this month's is copied, and copying it back would be
the stale-ODD failure this pipeline guards against everywhere else.

Why: Aaron found 26 September files sitting in his `Velocity_clientreports` folder that the
watch had recorded at its baseline and nobody had copied; Drive held zero 2026.09 files
and the performance dashboard was still on 2026.08. The first `--copy` run moved 37
files (13 DCOs, 7 workbooks, 4 MRPCPM analyses, 13 ODD extracts) for the 15 roster
clients; 1437's files were left on the share because `clients.md` ends it.

**A client-facing figure can move as a result** — that is the point: the next build and
the next dashboard refresh read this month's inputs instead of last month's.

### 2026-09-08 — the performance dashboard artifact refreshes itself after the source check

`scripts/refresh_performance_dashboard.py` is the aggregator behind the "RPE Client
Performance" artifact, promoted from a per-session scratchpad script into the repo
so a refresh is reproducible: ARS figures through `extract_base_gen` / `base_tab_extract`
and the shipped deck's figure sidecar, ICS and MRPC from the VIP sheets, MRPC and
CashPlease from the newest weeklies (CashPlease through that repo's own `cp_extract.py`).
It injects the dataset into `scripts/perf_dashboard_template.html` (the artifact's
page, checked in) and reports `STATUS: changed|unchanged` against the hash last
published. The Claude scheduled task `rpe-dashboard-refresh` runs it daily after the
08:00 source watch and republishes the artifact in place only when figures moved.

Verified: the scripted dataset reproduces the hand-built 2026-09-08 artifact figure for
figure; the one addition is the CashPlease peer cohort's DDA fields, now populated
because the extractor is given the DDA counts the CashPlease pipeline already keeps.
The page does not render those fields, so nothing visible changed on the republish.
The period is derived from the newest ARS workbook on Drive (2026.08 today) rather
than assumed from the calendar — the same rule the monthly decks follow.

### 2026-09-08 — a daily check of the CSI shares for new inputs

`scripts/watch_sources.py` scans this month's and last month's folders on
`\\PADMIS105\Velocity_company\Aburgard\ODDD` and `\\PADMIS105\Velocity_clientreports`,
diffs the inventory against the one it saved last run (`Build Artifacts/source_watch.json`),
and reports what is new, re-landed or gone — roster clients first, each with whether
the Drive copy the builders read is already current. `scripts/register_watch_task.ps1`
schedules it as the Windows task "RPE Source Watch", daily at 08:00, with a toast
when there is news. Registered on Aaron's Windows machine the same day; the first run
recorded a 309-file baseline.

Why: `deck_status.py` says whether a file is there now, and a morning glance at the
dashboard misses the straggler — 1174's 2026.08 extract landed four days after the
batch, 1502's 2026.09 extract six days after, and a re-landed extract (1539, 2026.09)
keeps its name. Two rules carried over from the dashboard: off VPN the shares are
unknown, not empty (the run exits 2 and leaves the inventory alone), and a damaged
inventory is refused rather than read as "nothing seen".

**No client-facing figure moves; nothing is copied to Drive automatically.**

### 2026-09-02 — CashPlease gets its own shell

`templates/cashplease_template.pptx`: a 10-slide Union Financial demo (cover, Summit,
one-row agenda, divider, the four CashPlease content slides, Questions, Contact),
materialized by running `build_cp_gen.py` on a synthetic pack for client 999 with
invented figures and a dummy source filename. Until now the CashPlease builder
started from `ars_template.pptx` as a bare shell and stripped 42 slides and 33 media
files on every build, and the CashPlease look had no template of record to diff
against. The shell now goes through the gate like the other three, and the layout
baseline carries it. `build_all_cp.py` points at it. Verified: the dummy pack and
1734 both rebuild from the new shell at 0 FAIL, and an ICS-CP deck
assembles from the shells.

**No client-facing figure moves, nothing renders differently.** The five CashPlease
slides are built from the pack either way; the shell only supplies the theme,
masters, embedded fonts and the five shell slides it always did.

### 2026-09-02 — the style guide, the gate and its companions, cleaned up

`templates/STYLE.md` was rewritten as one document (this supersedes the 17:49 reorganization below, done in a parallel session and merged into it: its verified facts — Excluded Accounts open-only, the ICS one-decimal row, label halos and axis striding, the builder-inserted slides — are carried here) with a scope table (Executive
Reviews, the CashPlease module, the ILS review prep slides, the Summit one-pager),
an enforcement map naming the file behind every rule, and a dated decision log
replacing the per-date reversal notes that had accreted through the body. Stale
content went: the 2026-07-10 client 1075 per-chart to-do list (all fixed by 07-24),
`style_tables.py` and `kickoff_lib` (retired), `build_gen`/`build_gen_b`, the
two contradictory MRPC tier-color sections, and a divider line the shells never
carried ("Program Performance Review" — the ARS shell reads "Mailings · Debit Card ·
Reg E"). `templates/TEMPLATES.md` lost the superseded 67-slide client 1539 map and now
tables the three shells with their slide counts, plus the two families that have no
shell (CashPlease, ILS prep). `tests/test_style_doc.py` fails the suite if either
document cites a repo path that does not exist.

`validation/validate_deck.py` was restructured: every rule is a named function
listed in `RULES`, `run()` returns the findings, and the inline rules that lived in
`main()` are now `text_rule_findings`, `geometry_findings`, `autofit_findings`,
`mailing_table_findings`, `extract_findings` and `labelled_metric_findings`.
**Output is byte-identical** on all four templates and all seventeen 2026.08 decks
on Drive, checked by diff. One rule was added.

**Text drawn over text now FAILs.** Ported from the CashPlease project's `cp_qa.py`:
its Peer Comparison footnote was pulled up by `fit_layout` onto a row of capsule
pills and this validator returned 0 FAIL, because every overlap rule it had looked
for text over a CHART. The port compares estimated GLYPH boxes rather than frames —
per paragraph, at that paragraph's size, placed by alignment and vertical anchor.
A frame comparison flagged 109 places on the shipped decks (every ARS title box
overlaps the selection line's box by 0.10"; the ICS education titles sit in boxes
two inches tall; an ICS callout stacks 40 pt over 16 pt); the glyph comparison
flags none of them and still catches the 0.56" footnote. `tests/test_validate_deck.py`
carries both halves.

`validation/qa_all.py`: argparse, and the unit suite is no longer skipped quietly.
The Windows Store python has no pytest, so a gate started with plain `python`
reported PASS having run zero tests; it now prefers the repo `.venv` interpreter
for both pytest and the validator, and prints a banner when the suite could not run.

**Every MRPC and ICS deck renders differently, by two alpha points, and no figure
moves.** The callout drop shadow is now defined once, `shapes.shadow`, and the ARS,
ICS and MRPC builders import it. The ICS builder had its own copy at alpha 26%
against 28% everywhere else — a drift STYLE.md described as "matching".

Docstrings in `build/fit_layout.py`, `build/restyle_fonts.py` and
`build/slide_geometry.py` now state what the code does (the dense-table titles,
the geometry rules per title, the numbers `fit_layout` uses), and `build/README.md`
no longer lists the `data/` folders deleted 2026-08-29.

Not fixed, reported: `build/assets/summit_slide.pptx` is gitignored by the blanket
`*.pptx` rule and is absent on the Windows machine (no Drive `Inputs/Summit/`
either), so the four `tests/test_summit.py` cases fail here and every ICS/MRPC
build would. The asset needs committing (an ignore exception) or copying to Drive.


### 2026-09-02 — the ODD fixture regenerates when its generator changes

`conftest` only built the synthetic ODD when the file was missing, so pulling a change to
`make_odd.py` left a stale CSV in place. When MTD changed from fee dollars to NSF/OD item
counts, a cached fixture failed three correct tests with "non-integer MTD values" — pointing
at the tests rather than at the fixture. It now regenerates whenever the generator is newer
than the file.

### 2026-09-02 — STYLE.md reorganized, and three contradictions in it resolved

The style guide had accreted chronologically — thirty flat sections with headings like
"Slide-check additions (round 2)" — which reads as a changelog rather than something a
colleague can look something up in. Reorganized into eight numbered sections plus an
appendix, with a table of contents: foundations, slide anatomy, the two months, elements,
deck structure, per-product rules, adapting to client data, enforcement.

**The MRPC tier colours were stated three times and disagreed with each other**, and
`build_mrpc_gen.py`'s own docstring stated a fourth, superseded version. The code is the
truth — Gold = orange, Platinum = steel `#9DB8CC`, Business = navy, and the callouts MATCH
the bars. Stated once now, as a table, and the docstring is corrected.

The colour list also named `STEEL #9DB8CC`, but `brand.py` has `STEEL = #7B9BB8` (ARS) and
`STEEL_SOFT = #9DB8CC` (ICS/MRPC). The palette now matches `brand.py` name for name, so a
reader who copies a name gets the colour they read about.

Promoted two things to their own sections because they are the mistakes that actually
recur: **the two months** (reporting vs data, the distinction behind several defects) and
**enforcement** (what runs, in what order, and the three rules learned the hard way).

Dropped the nine "Known per-chart fixes (1075 review, 2026-07-10)" — one-off bug
reports rather than style rules, and the builders have moved past them. Added this week's
rules: Excluded Accounts is open-only, the ICS one-decimal comparison, chart striding and
label halos, and a note that Product Mix, Excluded Accounts and Reg E by Branch are
INSERTED by the builder, so they appear in a built deck but not in the template shell —
which is not obvious from opening the shell.

Divider lines, Reg E slide titles and Responder Activity titles were verified against the
templates and a built deck rather than carried over on trust.

### 2026-09-01 — MRPC Enrollment Performance was drawn from an invented denominator

`chart_perf` read `new_checking_approx`, a key **no client sheet has ever
carried**, and fell back to `enrollments / 0.11` — a guessed 11% penetration. The
real counts sit in `new_accounts` and the real goal in `goal`, present in every
sheet. Because the goal line was derived from those invented bars, every month's
goal was wrong too.

On 1075 the fabrication drew 1,036 new accounts for a month that actually
had 873; on 1539 it drew 236 where the truth was 341. **Figures move on
every MRPC deck.** There is no fallback now — absent keys raise, because a chart
that cannot be drawn from the client's data must not be drawn from a constant.

Enrollment counts also moved from the line to **above the bar**, matching
Retention (Aaron).

### 2026-09-01 — every MRPC deck shipped the template's enrollment sentence

The Enrollment-vs-Goal caption was resolved by POSITION: `txt_at(S[4], top=6.7)`
with a 0.15" tolerance, against a box that sits at **6.40"**. `txt_at` returned
`None`, the `if` fell through, and the caption was never swapped — silently, with
no swap gate in the MRPC builder to catch it. Clients 1075, 1218, 1477, 1502 and
1539 all shipped the same sentence: *"averages ~55% of goal, peaking at 72% in
Feb 2026"* — Union Financial's numbers.

It would not have worked anyway: the replacement read `penetration_summary` from
the client sheet with a `''` default, and no sheet carries that key, so a caption
that DID match would have read "Enrollment penetration ."

Now resolved by CONTENT, derived from `pct_of_goal` (which is present), and it
raises if either the shape or the series is missing. Client 1539 reads "averages 58%
of goal, peaking at 78% in Jun 26". Geometry drifts; the words do not.

### 2026-09-01 — the ICS 12-month close rate was the client's NON-ICS rate

The Comparisons row was inverted. `client` carried the client's **non-ICS**
close rate program-to-date, while the client's own **ICS** rate sat in the
*Velocity average* column — so the row compared a client against themselves and
labelled neither side correctly. It went unnoticed because the first client it
was checked against, 1705, happened to have a 6.7% ICS rate identical
to the Velocity benchmark.

The Velocity average is a **constant**, like the 29% of openings and $1,828
lifetime value beside it, read off the template's "Velocity Clients' Average"
column: `VELOCITY_CLOSE_RATE_12M_PCT = 6.7`.

The footnote had its own defect: it says "your Non-ICS accounts' **12-month**
close rate" and was handed the program-to-date figure. **Figures move on every
ICS deck with a current workbook:**

| Client | Row was | Row now | Footnote was | now |
| --- | --- | --- | --- | --- |
| 1075 | 5.4 vs 51.7 | 6.7 vs 5.4 | 51.7% | 6.5% |
| 1509 | 8.3 vs 44.5 | 6.7 vs 8.3 | 44.5% | 15.3% |
| 1539 | 6.9 vs 35.5 | 6.7 vs 6.9 | 35.5% | 10.4% |
| 1734 | 7.9 vs 13.8 | 6.7 vs 7.9 | 13.8% | 9.0% |

Client 1075's deck previously showed a 51.7% close rate for their ICS programme; it is
5.4%, against a 6.7% benchmark. The stored `benchmark` block is written by
`ics_workbook_extract`, so the client JSONs were re-extracted — the diff was
exactly these three fields on all four clients.

### 2026-09-01 — life-of-account metrics use Last 12 Months only

Program-to-date spans the whole programme and answers a different question: on
Client 1075 it reports a 51.66% non-ICS close rate against 6.45% over the last year.
Mixing the two windows in one table compares figures that are not comparable, so
every metric off the *Life of Account Data* sheet now reads the **Last 12
Months** row (Aaron). *% of Total Openings* moves with it — client 1075 from 25% to
32% (3,609 of 11,109 openings).

### 2026-09-01 — "a program high" was asserted, not found

Two ICS captions declared a record without testing for one. The Power-of-
Referrals line called the PREVIOUS month a programme high unconditionally, and
the Referral Trend caption said the same of whatever sat at `[-2]`. Both were
**false on every client checked**: Client 1539's July was 103 against a June of 129,
Client 1075's July 363 against 423, client 1509's July 40 against a March of 73.

The claim is now earned or dropped, and scoped to what the data can support —
`trend` is a 14-month window, not the whole programme, so nothing there can prove
a *programme* high. Client 1539 reads "July brought 103; the last 13 months peaked at
129 in Jun 26." This is also the "no superlatives or unsupported claims" rule in
CLAUDE.md.

### 2026-09-01 — canned claims that future data can falsify

An audit of every string the three builders write into a deck, bucketed by how it
goes stale: fully canned, fixed-index, and interpolated-but-unearned. Three MRPC
sentences asserted something no one had checked:

- *"Revenue has grown across the life of the program"* — 1502 peaked
  at $8.4K and has fallen for three years. Now tested against the annual series;
  1502 reads "Life-of-program revenue reached".
- *"Monthly MRPC revenue has held around $XK"* — 1502 swings ±15% around its
  mean. Now claims stability only within ±10%, else "has averaged". (The average
  also printed at `,.0f`, so a $669 mean rendered "$1K" beside a "$0.6K–$0.7K"
  range — an average outside its own range. One decimal now.)
- *"Platinum ($14.95/mo) is the most-held card"* — both the leader and the price
  were hardcoded. Both now come from `card_billing`, so a client whose Gold or
  Business Platinum book overtakes Platinum is not told otherwise.

### 2026-09-01 — the gate FAILs a slide whose text contradicts its own figures

`validate_deck.claim_consistency_findings` reads one sentence at a time and
matches each claim to its NEAREST figure pair: a stated percentage against that
pair, a movement or flatness word against the change, a comparative against the
ordering. Flatness is held to Aaron's ±2% band.

Getting it to FAIL rather than advise took three corrections, each found by
running it over shipped decks rather than invented examples: a COMPARISON is not
a MOVEMENT ("lower balances than non-responders, $924 vs $2,477" is correct, and
reading it as a change looks like a +168% rise — that failed six correct slides);
a sentence carries more than one claim (testing every claim against the FIRST
pair failed six more); and negation ("did not increase" is not an increase).

A rule that flagged claims with no supporting figure was **dropped**: it produced
156 findings across 20 files, almost all legitimate bullets whose evidence is the
chart on the slide. A rule that cries wolf 156 times is a rule nobody reads.

Separately, the validator was truncating its own output — findings quote slide
text, and printing an em dash to a pipe on Windows raised `UnicodeEncodeError`
part-way through the report, so the summary line landed and every finding after
it was lost. A gate that cannot say what failed is not a gate.

### 2026-09-01 — Average Ticket describes what the figures actually did

The caption hardcoded "ticket **holds** through response" — true of the
template's own $50→$50 example and of nothing else. It shipped over declines of
5.2% to 8.6% on six 2026.08 decks (1509, 1537, 1539, 1549, 1676, 1705). The same
sentence hardcoded "monthly swipes **rise**"; real clients do rise, so that never
showed on a delivered deck until the golden deck's synthetic ODD fell 3.0% and
said "rise" anyway. Both verbs now derive from the values they introduce, on the
±2% band, as does the chart title above the bars in `ticket_chart.py`.

The closing clause — "the gain is more transactions, not larger ones" — was
dropped (Aaron, 2026-09-01). The two movements are stated; the reader can draw
that themselves.

### 2026-09-01 — one month format on every chart axis, and one overlay-line color

**Axes.** Every month label is now `MMM'YY`, angled 45° — `periods.mon_yy()` /
`axis_months()`. Three formats were in service and none agreed: ARS drew
`Jun'25`, MRPC drew `Aug 25`, and the ICS quarter panels drew `Jul` —
`mm.split()[0]` threw the YEAR away, so a 14-month axis read Jan…Dec…Jan. Fixing
it exposed a gap in the shared parser: `parse_month` never handled `Jun 25` or
`Jun'25`, the pipeline's two commonest forms, so every VIP series fell through to
`None`.

**Overlay lines.** Three goes at this. The MRPC Retention line was drawn plain
WHITE on the assumption it never left a navy bar — it does, and the line was
invisible for its whole length on the 2026.08 decks, legend swatch included.
Then navy with a white casing, which was legible but rejected on looks. Now
**teal `#0D9488`**, which needs no stroke: 4.02:1 against navy and 3.74:1 against
white, both clear of WCAG's 3:1, and close to the best any flat color can manage
against those two extremes (3.88:1). Orange reference lines are left alone —
they already read at 5.5:1 on navy. `tests/test_chart_colors.py` still fails the
build if a mark is drawn in the canvas color.

### 2026-09-01 — ICS Billed Expense drops the account count

"Billed Expense for 6,785 Accounts" wrapped onto the value beneath it. The count
was already conditional on `fits_one_line`, which passed 6,785 and let it wrap
anyway; it is now dropped unconditionally (Aaron). The same figure is already on
the slide in the "ICS Accounts" callout.

### 2026-09-01 — the ODD's `<mon> MTD` column is NSF/OD ITEMS, not fee income

`odd_rows.nsf()` documented the `<mon> MTD` column as "NSF/OD fee income", while
every consumer read it as an item count: `charts_gen` titles it "NSF/OD Items",
`metrics_gen` names it `items12`/`nsf_last_items`, and `build_lift_matrix`
multiplies it BY a per-item NSF fee. Two descriptions of one column, with the
dollar reading only in prose.

Checked against the 2026.08 extracts for 1539, 1705, 1204, 1075, 1549 and 1218
(~580k account-months): every populated `MTD` cell is a non-negative INTEGER,
frequencies decay smoothly from 0 through 1, 2, 3, ..., no value carries cents,
and nothing clusters on a multiple of any fee amount. `<mon> YTD` is the
calendar-year cumulative of the same integers (19,552 of 19,573 sampled 1539
accounts reconcile exactly against Jan..Jul MTD). The ODD carries no OD-fee
dollar column at all — NSF revenue reaches the deck from the workbook's
"Total NSF Revenue" via `base_tab_extract`. ITEMS is correct.

**No client-facing figure moves.** Nothing on a slide was computed from the
dollar reading; every deck consumer already treated it as items, and no template
slide carries "fee income" wording. This is entirely about what the number is
called. Renamed and corrected:

- `odd_rows.nsf()` — docstring now states ITEM COUNT, with the evidence.
- `lift_extract` — `fee12` -> `items12`. A `.pkl` cached before today must be
  regenerated; `build_lift_matrix` now says so instead of raising `KeyError`
  inside the valuation.
- `oddd_optimize` — `od_fee_income_MTD` -> `nsf_od_items_MTD`,
  `od_fee_income_YTD` -> `nsf_od_items_YTD`,
  `top_branches_by_od_income_latest` -> `top_branches_by_nsf_od_items_latest`.
  These were formatted with a `$` in `oddd_pack.md`, including in the DERIVED
  block labelled "for Key Metrics slide" — a mislabelled dollar figure sitting
  where a deck author would reach for one. Now printed as counts, with a line
  saying NSF revenue is not in the ODD. Nothing outside the script read the old
  keys. MTD/YTD/PYTD moved from `money_fams` to `num_fams`; both paths take the
  same sum, so the totals are unchanged.
- `.claude/agents/oddd-optimizer.md` — the sanity-check and pack-contents wording.
- `tests/fixtures/make_odd.py` — the fixture wrote `MTD` as `35.00`/`70.00`, i.e.
  two $35 fees, teaching the wrong meaning to every test built on it. It now
  writes small integers, and `YTD` as their calendar-year cumulative.

Standing-rule check added: `tests/test_nsf_is_items.py` pins the meaning from
both ends — the fixture data must keep the shape of a count (integers, count-scale
magnitudes, YTD >= MTD), and no module that reads the column may describe it in
money terms again. The guard is itself tested against the exact lines the defect
shipped as.

Incidental, same commit: `oddd_optimize` wrote `oddd_pack.md` and
`oddd_metrics.json` with the platform default encoding, so it died on Windows
with `UnicodeEncodeError` on the arrow in "mailed -> responded". Both writes are
now `encoding="utf-8"`. This was blocking all 26 `test_golden_deck` tests on this
machine.

### 2026-08-30 — Average Life of Account prints one decimal on both sides

The ICS Comparisons row compared a pair at two precisions: the Velocity average
rendered "6.9 Years" against a client "6.21 Years". `cfmt`'s `years` format used
`{v:g}`, which prints the shortest form — so it also gave a client at exactly 7 a
bare "7 Years". Both sides go through the one formatter, so `{v:.1f}` fixes the
pair. Affects 1075 (7.66 -> 7.7), 1509 (7.05 -> 7.0), 1539 (7.24 -> 7.2) and 1734
(6.21 -> 6.2); those four decks were rebuilt and reissued, one value each and
nothing else touched.

1537, 1632 and 1676 have no Comparisons slide to fix — their workbooks are 2026.06
and 2026.07 against a 2026.08 deck, so their financial detail is suppressed by the
stale-workbook rule. Checked rather than assumed, since "the slide is missing" and
"the fix broke the slide" look the same from the outside.

### 2026-08-30 — promote_month.py, and its archive stamp comes from the clock

The staging-to-Outputs step is now a script in the repo rather than one written
per run. It archives whatever a deck supersedes, and leaves a deck alone when its
rendered content is identical to the delivered copy — a rebuild that changed
nothing should not churn the archive and bury the copies that matter.

Its date stamp was a literal, which dated four archives to the wrong day and
collided with the previous run, producing "-2" and "-3" suffixes. Now derived from
today; the four mis-stamped files were renamed.

### 2026-08-29 — a whole deck is built in the test suite

`tests/test_golden_deck.py` runs the real chain end to end — oddd_optimize,
metrics_gen, charts_gen, build_ars_gen, restyle_fonts — on the synthetic ODD and a
new synthetic workbook extract (`tests/fixtures/make_base.py`). A pipeline
regression now surfaces in **9 seconds** instead of in a seven-minute run across
fifteen real clients. No client data is involved; both fixtures are invented and
generated on demand.

Assertions are structural, not a hash: a hash fails on every intended change and
teaches people to re-baseline without looking. What is pinned is what must not
silently move — it builds, all 28 charts render, the slide count holds at 49, the
expected slides are present, its own validator passes it, the provenance sidecar
is emitted, and no real client's name appears anywhere in it.

Building it exposed the fixture's own limits: eight branches over 800 rows left
every per-branch cohort under metrics_gen's 15-account threshold, so the Reg E and
take-rate branch tables came out empty and their charts had nothing to draw. The
fixture now uses three branches and a larger new-account cohort.

### 2026-08-29 — the Summit slide may come from Drive

`build/assets/summit_slide.pptx` is replaced by hand before each Summit by whoever
prepares it, who should not need a commit to ship it. `Inputs/Summit/summit_slide.pptx`
now wins when present; the committed copy is the default, so the common path
touches no network and cannot drift.

Everything else stays in the repo deliberately. Fonts are committed precisely so
both machines render identically; the template shells are versioned build inputs
whose geometry `qa_all` diffs against a baseline every run. Moving those to a
streamed folder would trade fast-and-identical-everywhere for a consistency the
pipeline already has.

The optional lookup caught a latent bug on the way in: `rpe_env` raises
`SystemExit` when `RPE_DATA_ROOT` is unset, and `SystemExit` does not inherit from
`Exception` — so an `except Exception` around an OPTIONAL lookup would have killed
the build on a machine that had never configured Drive.

### 2026-08-29 — README

The repo had a one-line README. It now says what the pipeline builds, how to build
a month, where data lives, and what each companion file decides — `CLAUDE.md`,
`clients.md`, `CHANGELOG.md`, `STYLE.md`, `TEMPLATES.md`, the agent docs and the
PRD — so the split between them is discoverable without reading all six.

---


---

## 2026-08-29 — 2026.08 monthly delivery

Everything the 2026.08 client review decks were built with.

The monthly reviews and the Executive Summit are two different deliveries: the
reviews go to every active client each month, the Summit runs a couple of times a
year and only for attendees (Aaron, 2026-08-29). This heading is the monthly one.

### 2026-08-29 — clients.md decides a client's name, and 1204 is renamed

1204 is **Client 1204** (Aaron). It shipped as "Client 1204" while its
workbook said "Client 1204" — three names for one client, none of them agreeing.

The roster's `Client` column is now the delivery name: it goes in the filename AND
overrides what the workbook carries, so the cover and every source note match. Renaming a
client is a delivery decision, so it belongs in the file where such decisions are recorded,
not inferred from a previous filename (which is how "Client 1204" survived a cycle) or
read off a workbook nobody chose.

Six other roster entries carried short forms that had never reached a deck — "Client 1509
CU", "Client 1705 CU", "Client 1218 CU", "Client 1632", "client 1537", "Client 1734 and
Trust". They are aligned to the delivered names, so making the roster authoritative renames
1204 and nothing else. 1204's 2026.08 deck was rebuilt and reissued; the old file is
archived as `(renamed 2026-08-29)`.

### 2026-08-29 — the Summit slide stays, and its date parser is ready for the next one

Confirmed: every results deck carries the Executive Summit slide (Aaron). The slide is
replaced by hand before each Summit — Ft. Lauderdale is next, in November — so
`summit_date()` reads the date off the slide rather than hardcoding it, and now accepts
abbreviated month names and a range that crosses a month boundary. A format it silently
missed would fall back to the previous Summit's date, which is worse than failing.
`summit_period()` warns when the slide still names a Summit that has passed.

### 2026-08-29 — Excluded Accounts explains OPEN accounts only

The slide answered "why is any account on file outside ARS", so its largest bar was the
closed book — an account that is closed is outside ARS by definition and explains nothing.
Dormant and inactive accounts were a second bar, which conflates "this account is not
active" with "this OPEN account is not eligible". Neither is a reason.

The population is now the open book. Reasons are product code, no debit card, and an
account-level remainder. The closed and dormant counts are still computed and named in the
source note, so the scope is stated rather than implied.

The tiles now reconcile — open accounts = open-and-excluded + open-and-eligible. The
eligible tile counts OPEN eligible accounts and says so; the whole-book figure includes
dormant accounts the core still flags eligible (147 on 1204), which left the three tiles
147 apart with nothing on the slide to explain the gap.

### 2026-08-29 — a slide module's own source note is no longer overwritten

`build_ars_gen`'s note pass wrote a title-keyword note onto every slide, including the ones
Product Mix and Excluded Accounts had already written for themselves — losing the
population, eligibility column and scope those modules actually know. It now skips slides
whose module wrote a note. Not "skip any slide that already has one": the template shell
carries stale dummy-client notes that must be replaced.

### 2026-08-29 — ICS and MRPC read the VIP store, and only the VIP store

`resolve_client_json` no longer falls back to `build/{ics,mrpc}_pipeline/data/`, and those
folders are deleted. They held copies that drifted: the Drive store carried 2026-08-29
pulls while the repo still had 2026-08-10, and a build reading the repo shipped month-old
figures that validated perfectly because they were internally consistent. Two stores for
one fact is the problem. Every active ICS and MRPC client was confirmed present in
`Inputs/VIP Data/` first; the only files that existed solely in the repo were two
`_PARTIAL` captures the store's README already records as not copied.

### 2026-08-29 — two chart collisions

*Monthly Summary — Last 12 Months.* The orange average label was drawn with `va='center'`
on the dashed average line, so the dash ran through the text. It now sits just above the
line. The same dash also struck through any bar label near the average — `$284K`, `$282K`
and `$298K` on client 1075 — so bar labels carry a white halo and the line passes behind them.

*Responder Activity: Before vs After by Offer.* The axis labels the newest mailing on top
of a strided tick list, and appended it blindly. 1075 has ten mailings and a stride
of two, so ticks ran `... 8, 9` and "Nov25"/"Feb26" printed on top of each other. The
neighbouring tick is dropped rather than crowded.


---

### 2026-08-29 — the figure sidecar now reaches the deck that ships

`build_ars_gen` names its sidecar after the deck IT wrote — the ARS component. For a
multi-product client that component is an intermediate; the deck that ships is the
combined one. `validate_deck` looks for a sidecar named after the deck in front of it, so
the FAIL-grade figure check silently did not run on any combined deck.

`assemble_combined` now merges each section's sidecar onto the combined deck. Measures are
prefixed with their program (`ARS:responders_latest_mailing`): two programs using one
measure name is coincidence, not identity, and pooling them unprefixed would invent a
conflict between unrelated figures. Within a program the check is unchanged.

### 2026-08-29 — a multi-product client gets the combined deck only

Recorded because the archive shows both shapes historically: some cycles delivered a
client's per-program decks alongside the combined one. The per-program decks are
intermediates that feed `assemble_combined` — one client, one deck (Aaron, 2026-08-29).

### 2026-08-29 — ICS Comparisons header fits the client name

"Client 1734 Data" is 4.64in of Montserrat 16pt in a 3.7in box: it
wrapped onto the value below. Shrinking is not available — `enforce_min_font` floors every
run at `MIN_PT`, which its own comment warns about. The header band now grows upward and
anchors to its bottom edge, so the values never move; a name that fits keeps the original
geometry and anchor exactly, and no other client's deck changes.

### 2026-08-29 — a missing MRPC channel count is not the same fact as a zero

Re-running all 15 2026.08 decks crashed 1539's MRPC build: `chart_channel`
plotted `counts["Paper"] = None` and died on `vals + max(vals)`.

A channel count can be absent for two reasons and the chart must not conflate them. The
client may genuinely have no enrolments on that channel — a real zero, and a normal
state. Or VIP may decline to surface the number: Client 1539's Paper bar is too small to
trigger a tooltip, and the sheet records `None` with the note "~3 implied by 0.04%".
Writing `0` there would be false precision; the share is not zero.

Both now draw a zero-length bar and only the LABEL differs — the count when known, `0`
when the share is also zero, `n/a` when the share is non-zero but the count was not
readable. The totals chart is kept either way. A first attempt fell back to the share
chart whenever any count was missing, which threw away three good counts because of one
and read a genuine zero as a gap.

Affects 1539 only: slide 58's Paper bar is now labelled `n/a` rather than `0`.

### 2026-08-29 — figure provenance sidecar: a measure renders one value, or the build fails

The 2026-08-28 client 1549 defect — the Jun 2026 drop reading 1,077 on the mailing slides and
1,026 on Reach/Depth/Ranking/Sustained — got past two guards. The builder's swap gate fails a
build whose swap string matched NOTHING, but here both swaps landed; they just wrote
different numbers. And `validate_deck.figure_identity_findings` has to INFER from wording
whether two figures are the same measure, which misfires on legitimately different cuts
(personal vs business take rate), so it can only advise.

The builder does not have to infer. It knows which measure produced each number, so it now
says so: `set_exact`/`set_shape_text` take an optional `measure=`, and `build/figures.py`
records (measure, rendered value, slide) as the deck is written. Two consumers:

* **Build gate.** `conflicts()` runs before the phase that materializes the output file, and
  a measure carrying two values fails the build with exit 2, naming both values and the
  slides they landed on. Placement matters — at the final save it still exited 2, but a
  partly-built deck was already sitting at the delivery path.
* **`validate_deck.figure_sidecar_findings`** reads `<deck>.pptx.figures.json` and FAILs on
  the same conflict. This is the FAIL-grade counterpart to the inferred rule, which stays at
  REVIEW: here the builder named the measure, so a difference is arithmetic, not a guess.

Naming is opt-in and only worth doing where one measure reaches more than one slide. Five are
named today (`responders_latest_mailing` across three slides, `mailed_latest_mailing` across
two, plus `resprate_latest_mailing`, `reach_total`, `dot_n`). No deck changes: 1204 rebuilds
to 49 slides, 38 chart images byte-identical, 0 text differences. Only the ARS builder emits
a sidecar; a deck without one validates exactly as before.

The sidecar goes to `Build Artifacts/` under `RPE_DATA_ROOT`, named after its deck, NOT
beside it: `Outputs/` is the delivery folder and holds finished decks only. `validate_deck`
looks there first and then beside the deck, so anything built before the move still
validates. The `.A/.B/.C/.D` phase decks no longer go next to the output at all — they are written to a
temp directory and dropped through `atexit`. They used to land in the delivery folder and
were only removed on the happy path, so a build that died partway left four intermediate
decks there. Cleanup alone would not have been enough: the CSI mount allows creating and
copying but NOT deleting (`rm` returns "Operation not permitted"), so nothing written there
could ever be removed. Verified both ways: a clean build leaves the output folder holding
exactly one file, and a failed one leaves it empty.

### 2026-08-29 — build from the template shell, never from a client deck

CLAUDE.md contradicted itself: one paragraph said each program "clones-and-swaps from the
latest 1539 reference deck", while its own file listing and every builder said
the input is the stripped `templates/*_template.pptx` shell. The builders were right — that
is what `build_ars_gen.py` takes as argv[1].

Cloning a finished client deck carries that client's numbers, captions, branch names and
speaker notes into the next client's file. It is the mechanism behind the reference-leak
rule and behind `validate_deck.reference_leak_findings` existing at all: a figure that was
never swapped is indistinguishable from one that was. Corrected in CLAUDE.md,
`templates/TEMPLATES.md` and all three deck agents, which also still named the retired
Client Presentations drop as the delivery target.

### 2026-08-29 — MRPC template shell carried misleading slide titles

`mrpc_template.pptx` titled two slides "MRPC Revenue to Union Financial" and two "MRPC Key
Metrics". They are four DIFFERENT slides — `build_mrpc_gen` retitles them by position to
Revenue by Year, Revenue by Month, Card Portfolio and Key Metrics — so no client deck was
ever affected, and a real build validates at 0 FAIL with four distinct titles. But a shell
that does not describe what it becomes is a trap for the next person reading it, and it made
the deck look like it shipped duplicate slides. The shells now carry the titles the builder
produces, in both `mrpc_template.pptx` and the reference deck. Built output is unchanged,
verified by rebuilding 1075 (13 slides, 0 text differences).

`assemble_combined.section_slides` also stopped resolving the opening block by position. It
dropped indices 1 and 2 outright, assuming every deck opens with cover + Executive Summit;
that holds for a BUILT deck of any program (summit_slide.py inserts one), so no delivered
deck lost anything — but it is not true of the MRPC template shell, which has no summit
slide and whose divider sits at index 2. Slides are now identified by meaning, as CLAUDE.md
requires: the cover carries the "Executive Review" line, the divider carries the program's
benefits line. Verified to produce identical results to the old rule on a built deck.

### 2026-08-29 — the reporting month comes from the period, never the clock

`build_ars_gen`'s slide-1 note and the one-pager header both took `date.today()`. Correct
only while a deck is rebuilt in the month it ships; rebuild an August deck in October and
the note said October while the cover still said August.

Both now resolve the same way, so a one-pager and its deck cannot disagree: `ARS_PERIOD` /
`RPE_PERIOD`, then the `<yyyy.mm>` tag in the output filename, and nothing else. An
unresolvable period is a hard failure naming both ways to fix it.

There is deliberately no fallback. Not the clock, for the reason above. And not the
Executive Summit's month either — that was tried and reverted the same day: a Summit runs a
couple of times a year and only for attendees, while these are the MONTHLY reviews, so
deriving one from the other would be wrong ten months out of twelve (Aaron, 2026-08-29).
`summit_slide.summit_date()` still reads the date off the slide, but nothing in a builder
depends on it.

STYLE.md draws the distinction and it is easy to invert: the cover and one-pager header
carry the month the report is PRESENTED (STYLE.md:85), while the period pills and PTD
figures carry the DATA month (STYLE.md:44, explicitly "NOT the report/generation month").

### 2026-08-29 — superseded: two reporting months came from the wall clock

The slide-1 speaker note (`build_ars_gen.py`) and the one-pager header
(`build_ars_onepager.py`) both took `date.today()`. Correct only while a deck is rebuilt in
the month it ships; rebuild an August deck in October and the note said October while the
cover, which resolves `PRESENT_MONTH` properly, still said August.

Both now resolve the reporting month the same way — `ARS_PERIOD`/`RPE_PERIOD`, else the
`<yyyy.mm>` tag in the output filename — so a one-pager and its deck cannot disagree. Note
that STYLE.md draws a real distinction here and it is easy to get backwards: the cover and
one-pager header carry the month the report is PRESENTED (STYLE.md:85), while the period
pills and PTD figures carry the DATA month (STYLE.md:44). These are the first kind.

### 2026-08-29 — blank `Business?` counted two different ways in one deck

`ticket_calc.personal()` read `!= 'yes'` while `metrics_gen.personal()` read `== 'No'`, so an
account with a blank `Business?` cell was PERSONAL to one slide and BUSINESS to another in
the same deck. `product_mix_slide` had already settled the house rule by splitting the book
three ways — Yes, No, and everything else — so a blank is neither.

Both now import one definition from the new `build/ars_pipeline/odd_rows.py`. Blanks are
real: 1218 carries 271, 1204 carries 57, 1038 carries 2. No delivered deck moves — the blank
accounts in 1038 and 1204 have no trailing-quarter swipes, so `ticket_calc` skipped them
anyway, and 1218 ships no ARS deck. 1218's blended average ticket would move $44.87 -> $44.79.

### 2026-08-29 — validator gained three rules and the gate gained a test suite

Nearly every entry above this one is a wrong-number bug, but `validate_deck` was a text and
geometry linter. Added, with the calibration each needed to stay quiet on a correct deck:

* **figure identity** (REVIEW) — one labelled measure carrying two different values across
  slides, the shape of the client 1549 1,077/1,026 split. Labels are discovered from the deck
  rather than hardcoded to four words. REVIEW, not FAIL: proving two renderings are the same
  measure needs a builder-emitted sidecar, and inference should not block a ship.
* **period consistency** — FAIL on a span whose stated month count contradicts its own
  endpoints, and on a caption naming a month after the data snapshot. REVIEW on an earlier
  month, which is sometimes correct (carried-forward ICS financials).
* **source-note provenance** — FAIL on a data slide with no note or no Source line, and on a
  note naming a different client. That last is the client 1705-defaults defect;
  `reference_leak_findings` reads slide text only, so a leak in the NOTES was invisible.

`pytest tests/` (277 tests) now runs as step 0 of `qa_all.py` and a failure fails the gate,
because a classifier regression that mis-buckets 18,000 accounts still produces a deck that
passes every layout rule. The fixture is a synthetic 800-row ODD carrying no member data.

### 2026-08-29 — one source for the palette, the slide primitives and the date phrases

Not a behavior change — every rendered colour and every rebuilt deck is byte-identical,
verified by rebuilding 1204 (49 slides, 38 chart images matching, 0 text differences). Logged
because it changes where these are sourced from.

The palette had been re-declared in seven files under four naming conventions, and five
different greys were in service as "the light grey"; it now lives in `build/brand.py`. The
slide primitives lived inside `product_mix_slide.py` — a module about one slide — where ICS
and MRPC could not reach them; they now live in `build/shapes.py`. `slide_geometry.py` moved
to `build/` and all three builders call it, so the next ICS or MRPC layout fix lands in the
contract instead of in one deck. Date phrasing derives from `build/periods.py`; a literal
month is still fine when it is the month being described, but spans and counts are no longer
hand-computed. ICS/MRPC client sheets resolve through `rpe_env.resolve_client_json` under
`Inputs/VIP Data/<PROGRAM>/<id>-<Name>/`, indexed by that folder's `manifest.json`, so a
fresh checkout on the CSI machine is no longer missing them. The loose
`data/<id>_<program>.json` stubs in the repo are searched LAST: the README there records
them as superseded by the per-client folders, and they are an older pull — 1705's stub is
the 2026-07-13 capture against the folder's 2026-07-15, so an earlier search silently
returned the stale one.

### 2026-08-28 — orange KPI tile label read grey

`_tile` drew every tile label in GREYB (#CFDBE8), the muted grey picked for a NAVY tile.
Against ORANGE that pairing carries almost no contrast and the label reads as grey text on
the fill — Aaron flagged it on 1537's Reg E Opt-In by Branch slide.

The label is now white on an orange tile and unchanged on navy. Affects every slide with an
orange tile: Reg E Opt-In by Branch, Excluded Accounts, Product Mix & ARS Eligibility, and
the swipe-tier movement slides.

### 2026-08-28 — Reg E new-account branch caption claimed a staffing effect

The caption under the by-branch chart on "Reg E Opt-In — Opened in Last 12 Months" read
"Lower-staffed branches lag; higher-touch branches lead on new-account opt-in." The ODD
carries no staffing count and no measure of customer contact, so neither half of that claim
could be shown from the data behind the chart. It was template text, so it shipped on every
ARS deck regardless of what a client's branches actually did.

It now states what the chart plots — "Dashed line = <rate> overall." — matching the sibling
caption on the all-accounts slide. Both templates are corrected and the builder also sweeps
the old sentence, so a re-seeded reference deck cannot reintroduce it silently.

### 2026-08-28 — "ODD" no longer appears on a slide face

The Mailing Response Summary subtitle ended "Offers sent and responders counted from the
ODD", naming an internal system on a client-facing page. Removed from all three variants of
the line — first mailing, trailing window, all mailings — so it is gone regardless of how
many mailings a client has. Slide 13's speaker notes still name the workbook, the ODD
extract, its pull stamp and the period, so the figures stay auditable. Verified across all
nine 2026.08 decks; that subtitle was the only on-slide mention.

### 2026-08-28 — ICS financial detail is absent when the workbook predates the deck

Replaces the carry-forward rule. A monthly build carried the last ICS workbook's financial
sections forward and stamped the DECK's period on them: 1537 and 1676 both
showed "PTD · August 2026" over an ICS Financial Summary built from a 2026.06 and a 2026.07
workbook respectively.

The builder now resolves the newest ICS workbook for the client from
`Inputs/ARS & MRPC Reports/` and compares its period to the deck's. On a mismatch the
workbook-driven sections are ABSENT rather than re-dated, reusing the referrals-only path —
the section divider drops to "Referrals" and the agenda stops naming account value, ROI and
financial results. Referrals, Referral Trend, Results by Branch and the education slides are
unaffected.

2026.08 effect: 1075, 1509 and 1539 have current workbooks and keep their financial detail;
1537 and 1676 lose it (ICS section 28 → 14 slides); 1549 had no workbook and was already
referrals-only. The referrals-only log banner no longer claims "no ICS workbook has landed"
in this case, which was untrue when one landed and is merely older.

### 2026-08-28 — empty age chart no longer drawn; last n= notation removed

The Age Profile slide already wrote the right sentence when DOB is absent — "Date of birth is
not carried in this client's data extract" — and then drew the chart anyway: an empty axis
with a row of twelve zeros. Missing data is stated and never zeroed; only the text half of
that rule was implemented. The plot is removed, the statement takes its place, and the
Selection line no longer promises an age mix that is not shown. 1537 is the case: the
DOB column is present and blank on all 29,852 rows, which is a data-sourcing question for
CSI, not a pipeline defect. The PNG is still generated — skipping it would leave the
template's image19 in place and display the REFERENCE client's age chart.

Separately, the two Selection captions still carrying "n=" (New-Account Debit Adoption,
First-Year Closure) now state their population as a bare parenthetical like every other
Selection line.

### 2026-08-28 — Before vs After by Offer chart was unreadable at mailing volume

Every mailing month was labelled with an "(n=…)" second line beneath it. At fifteen mailings
(1038) the axis rendered as overlapping mush and the per-bar dollar labels
overprinted each other. The axis now labels every Nth mailing capped at 8 ticks, always
including the newest; "(n=…)" moves to the speaker notes as NU / TH per mailing, so the count
behind each bar stays auditable rather than dropped; per-bar dollar labels are drawn only
below 8 mailings, above which the y-axis carries the scale.

Affects the seven 2026.08 clients with more than 8 mailings: 1038, 1075, 1204, 1509, 1539,
1676, 1705. Slide 19's Mean chart needed nothing — its rotated labels handle fifteen. Same
shape as the excluded-accounts footnote bug: correct on client 1549's single mailing, wrong at
volume, and passed by the gate because nothing overflows a box.

### 2026-08-28 — clients.md decides what gets built, not the presence of a data file

Program membership was inferred from whether input files happened to exist. That is how
1705 kept producing an ICS section after cancelling — their ICS data was still on
disk. `clients.md` now records intent and is the authority; leftover program data and a
2026.08 DCO file are explicitly not signals to build.

Confirmed by Aaron the same day: 1174 off the books entirely; 1658 has
no RPE at all; 1705 ICS cancelled with ARS continuing; 1437 ends
2026-10-31 with no further reviews; 1218, 1477 and 1502 MRPC-only; 1632, 1734 and 1738
ICS-only. Building the roster surfaced that 1204 had 2026.08 inputs and no deck.

### 2026-08-28 — Excluded Accounts footnote is measured, not assumed

The footnote block sits at 6.05in with the logo band starting at 6.78in, so it holds two
lines. Which observations exist varies by client — 1549 has no Mail column at all, 1537 has
all three and estimated five lines, which failed the gate. Lines are now measured at the 16pt
floor `restyle_fonts` enforces and truncated to what fits; every observation still goes to
the speaker notes, so nothing is lost, only moved. The mail-funnel sentence is shortened to
one line.

The stale-caption check also stopped flagging derived pills. It compared any
template-identical dated text and caught "PTD · June 2026" on four of client 1705's ICS slides,
correct at the time because ICS financials carried forward. It now covers caption prose over
40 characters, which still guards all 21 real template captions and exempts three pill forms
that each have their own swap guard.

### 2026-08-28 — responder counts now agree across slides

The same mailing reported different responder counts on different slides: 1549's Jun 2026 drop read 1,077 on the mailing slides and 1,026 on Program Reach,
Depth of Engagement, Ranking and Sustained.

Cause: those four counted a HISTORICAL mailing's responders through the CURRENT
eligibility snapshot (`<latest> Elig`), which drops anyone who responded and has since
closed or gone ineligible — 51 accounts on client 1549. Slides 18/19 already used the
personal cohort for exactly this reason (2026-08-27); the rest now match.

Affects every ARS deck. Reach, depth and ranking figures rise.

### 2026-08-28 — sustained rate measured after the response month

Sustained compared the extract's trailing 3 months against the ask, for every mailing.
For a recent mailing that window includes months from before the customer responded, so
it reported attrition that had not happened.

A response is recorded in the month AFTER the offer — client 1549 confirms it: 44% of the
Jun 2026 responders cleared their ask in June, 100% in July. The window now starts at
mailing+2. A mailing with no month after its response month reads 100% by definition and
is drawn grey with the caption saying attrition cannot appear yet.

### 2026-08-28 — before/after is mean only, split by offer

The median twin (slide 19) is replaced by the same mean, split into Non-User and
Threshold respondents. The two offers ask for different behaviour and pooling them hid
which one moved. Grouping keys on `<mon> Mail`, as mail_summary does.

A Non-User's baseline is near zero, so its percentage change is meaningless (Client 1549
computes +9,018% off $13); below a $25 baseline the narrative states dollars instead.

### 2026-08-28 — Stat Code fallback in the shared status classifier

`classify_status` only ever read `Stat Desc`. 1549 populates `Stat Code`
(O/C/X) and leaves `Stat Desc` BLANK on every non-open account, so 18,274 of 50,218 rows
classified as "Other". `oddd_optimize.STAT_CODE_MAP` now maps O/A -> Open, C -> Closed,
X -> Charged Off (Aaron-confirmed); the description still wins when it carries text.

Affects the account-status mix on any client whose core fills the code, not the label.

### 2026-08-28 — take-rate-by-branch table showed months twice

`set_table` trimmed surplus template ROWS but not COLUMNS, so a client with fewer
activity months than the template's eleven kept the reference client's remaining
columns. Client 1549's table carried a second Apr/May/Jun and a second Cards/Elig/Take%
block from Union Financial. Columns are now trimmed to the data and the width
re-spread. The table also fills the slide (10 branches, was a fixed 6).

### 2026-08-28 — stale month captions

A dozen template captions carried the reference client's month and no swap ever reached
them, so a Jul 2026 extract shipped "Monthly debit spend (June 2026)", "opt-in status as
of June 2026" and "Jul 2023 - Jun 2026 (36 months)" on a client with five months of data.
Point-in-time phrases and series spans are now derived. `validate_deck` FAILs any dated
caption still byte-identical to the template's, scoped to the template's own reporting
month so a genuinely fixed window (the Kaplan-Meier cohort) is not flagged.

### 2026-08-28 — ICS branch goals pro-rated

Branch goals in the VIP export are ANNUAL, but a program that started partway through the
year has not had a year to hit them. Client 1549 began in May; its Main branch read 24
against a 204 annual goal (12%), which reports the calendar rather than the branch. The
goal is now pro-rated to the months the program has run — Main reads 24 of 68 (35%), and
the top-8 total moves from 14% to 41%. Falls back to the annual goal when the run length
cannot be derived.

### 2026-08-28 — Reg E "no election" wording, and the ICS branch selection line

"No election means the customer was never asked" asserted something the data cannot
show, and put it on the branch. No election means only that we do not hold their
decision — they may well have been asked. Now reads "no election means the customer
hasn't given us one" (the exact phrase "didn't give us their decision" measures 12.30in
against 12.10in of box and wraps onto the tiles).

The selection line was removed from ICS "Results by Branch – Year to Date": with the
callouts and the pro-rating note it ran to ~20in of text in a 9.68in box, wrapped, and
its box overlapped the table above and the logo band below. Selection, branch counts and
the pro-rating basis are all in the notes.

### 2026-08-28 — combined deck split the ARS section at a fixed index

`assemble_combined` kept "the first 30 slides" ahead of the ICS section. That is only
right while the ARS deck is exactly 47 slides. Adding Excluded Accounts and Reg E by
Branch made it 49, and the boundary cut two slides early: "Reg E Opt-In by Account
Vintage" and "ARS Key Takeaways" were pushed AFTER the ICS section. The boundary now
resolves by TITLE ("ARS Key Takeaways") — CLAUDE.md: never by index. It printed a note
about the count mismatch and carried on regardless; it now states where the section ends.

Also: the combined agenda described the ICS section as "Referral trend, account value,
ROI & financial results" even for a referrals-only build that contains none of those.
Detected from the slides actually copied, not from a flag.

### 2026-08-28 — Reg E by Branch is new accounts, not the whole book

The table was built on every open personal card holder — a view dominated by decades of
legacy elections that says nothing about how branches are asking today. It now uses the
same trailing-12-month cohort and >=15 threshold as the new-account chart beside it, and
reconciles to `rege_new_pct`. The heading states the window ACTUALLY used: an extract
carrying fewer than twelve activity months yields a shorter one (Client 1549's is
Mar-Jul 2026), and "Last 12 Months" over five would be false.

### 2026-08-28 — referrals-only ICS agenda listed absent sections

The section divider correctly dropped to "Referrals", but the agenda still listed
Performance of ICS Accounts, ICS Revenue & Revenue Detail, ICS Financial Summary and
Comparisons — four sections a referrals-only build deliberately OMITS. 1549
shipped that way. Rows are now removed, not blanked, for the same reason
`assemble_combined` removes them: an empty numbered row reads as a section that failed
to render. A full workbook-driven build still lists all eight.

### 2026-08-28 — client logo on the Agenda slide (ARS + ICS)

Placed in the right-hand third, which is empty: the agenda's own text reaches at most
8.80in (measured against the bundled TTFs at the 16pt floor), so a logo from 9.30in
clears it. Sourced from `Inputs/Logos/<clientid>.png` via `rpe_env.client_logo`, cropped
to its ink by `trim_logo` and fitted by `fit_box`. Absent logo = slide built without it.

`trim_logo` also re-encodes any file python-pptx cannot embed: 1539.png is really a
WEBP, which PIL opens happily and `add_picture` then refuses outright. MRPC has no
agenda slide, so it is unchanged.

### New slides — Excluded Accounts (ARS), Reg E Opt-In by Branch (ARS)

Excluded Accounts follows Product Mix: the eligibility waterfall (status -> product code
-> debit card, each account counted once) plus the per-client excluded product codes,
derived as those with no eligible account. $0 balance and address quality are reported as
observations, NOT exclusions — neither predicts the `Elig` flag.

Reg E Opt-In by Branch is the table companion to the two Reg E branch charts, carrying
opted-in / opted-out / no-election per branch.


### 2026-08-27 — tier response rate denominators (shipped)

Landed in `metrics_gen.mail_summary` (`metrics_gen.py:184-199`): `nu_sent` and
`th_sent` split on `<mon> Mail`, each group is rated against its own base, the
trailing total pools each group's own recipients rather than averaging the
per-mailing rates, and an unknown offer code raises the warning the PRD asked
for. Verified 2026-08-29. The description of the defect follows, kept because
the reasoning is the reason the fix looks the way it does.

`NU 5+` and `Threshold Met` on the ARS Mailing Response Summary divided by total
accounts mailed instead of by each offer group's own mailed count. They are
shares of the whole file, not response rates, and they sum exactly to the
overall response rate — which is the tell.

The fix, agreed 2026-08-26: each offer group is rated against its own mailed
base. NU responders over NU recipients; TH responders over TH-10 through TH-25
recipients combined; overall responders over total offers sent. The three no
longer sum, because the denominators differ.

The ODD already carries what's needed. `<mon> Mail` holds the offer strategy per
account (`NU`, `TH-10`, `TH-15`, `TH-20`, `TH-25`) — `metrics_gen.OFFER_GOAL`
maps exactly those five values, and the dot-plot code already reads it that way.
`mail_summary` simply never split on it.

Grouping keys on what was mailed (`<mon> Mail`), not on how the account
responded (`<mon> Resp`). Those should agree, but if they ever don't, keying on
the response tier puts a responder in a group whose denominator doesn't contain
them, and the rate can exceed 100%.

Touches `metrics_gen.mail_summary`, the six-value row unpack in
`build_ars_gen.py`, the slide-12 subtitle, and the stale comment block described
in the 2026-08-20 entry.

Affects: all nine 2026.08 ARS decks. None had been sent when this was found.

1705 v3 was patched by hand on 2026-08-26 as a stopgap, sourcing the
rates from the workbook rather than the ODD. The generator fix has since landed,
so v3 is superseded — regenerate client 1705 rather than referring to it.

---

## 2026-08-20

### Mailing response moved from the workbook to the ODD

Slide 12 read tier response percentages out of the workbook while slide 14
computed the latest mailer from the ODD, and the two disagreed on the same drop
— 16.3% vs 10.7% on 1549. Both now use one definition: offers sent =
personal accounts carrying a `<mon> Mail` value; responders = those whose
`<mon> Resp` reached a goal tier.

The rationale recorded in `build_ars_gen.py` states the workbook's denominator
is not the mailed population. That reasoning does not hold for every client —
Client 1705's workbook denominators reconstruct the mailed population exactly
(2,015 NU + 2,756 TH = 4,771 offers sent, Jun 2026). Client 1549 has a single
mailing and no lift matrix, so it was a thin case to generalize from.

Single-sourcing to the ODD was still correct. The denominator was the separate
bug, unfixed here, and carried forward into every deck built after this date.

**Update the comment block in `build_ars_gen.py` when the Unreleased fix lands.**
It currently argues for behavior we are changing.

### Other fixes the same day

- Title-slide and PTD-pill months were never swapped; every 2026.08 ARS deck
  shipped the template's "July 2026" and "PTD · June 2026".
- Business take-rate branch chart had no bar cap while sharing the personal
  chart's geometry — 19 bars on 1549, 37 on 1075, x labels unreadable.
- The 2:1 profitability sentence was a template literal, so a client below the
  threshold shipped "0.2 : 1 is well above the 2 : 1 threshold".
- Mailing Response Summary carried the reference client's rows below a short
  client's data; `set_table(trim=True)` now drops them.

---

## 2026-07-25

- Slide resolution moved from indices to titles (`SB()`), which raises instead
  of silently no-opping. Index access is how the Appendix swaps went stale.
- Swap gate added: any find-string matching nothing fails the build. A miss
  would ship the reference client's numbers.
