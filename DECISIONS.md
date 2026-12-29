# DECISIONS.md — the project's memory of *why*

This is the live log. New entries are added at the bottom, and no entry is
ever edited or deleted. Entries outside the Live index move verbatim to
DECISIONS-archive.md (D93.8). Each entry is dated.

It records choices made, why they were made, open questions, and findings.

## Live index

<!-- live-index-start -->
- D93: the workflow rules (Live index, size limit, finding length, guardrails).
- D103: F151 accepted, and stage G's design (the live product v1, GFS only).
- D105: F153 accepted, the redeploy, a pre-registered test of the live forecasts, and the observation snapshot.
- D118: F166 accepted, the redeploy, rulings for fix groups 7 and 9, the scheduler closed, and the Project-knowledge sync.
- D139: F187 accepted, the live blend's design and its pre-registered 2026-27 test, the refit and version rules, and a lost cycle.
- F188: session 143's finding (the daily maximum's correction adopted, the comparisons, the coarser files, the live blend built and gated; nothing in it is a claim).
<!-- live-index-end -->

Every entry not listed here is in DECISIONS-archive.md, unchanged and still
binding. Entry numbers never change, so every citation resolves in one of the
two files. This list changes only through an owner's DECISIONS entry; a
session adds its own new entries (D93.8).

---

## 2026-10-09: Session 99 decision: F141 accepted, the session order, and a workflow overhaul (owner, planning chat)

**D93. Owner decisions, planning chat (after session 98c): F141 accepted,
three carried items, GFS v17, the session order, and a workflow overhaul
that cuts the reading cost of each session.** Written at the start of
session 99, before any other edit. No 2026-27 value has been read or
scored.

- **D93.1 F141 accepted,** with all nine F141.7 readings.
- **D93.2 The invocation.** The claude.ai Project instructions and section
  4 of `docs/PROJECT-INSTRUCTIONS.md` both give D92.4's invocation, with
  `docs/sessions/session-NN.md` (planning-chat check, 2026-10-09).
- **D93.3 lightgbm.** From D90.9 and F140.7, new scripts may import
  lightgbm directly, with no libomp shim.
- **D93.4 RESULTS.md section 7.** Its roadmap paragraph is out of date
  (F140, F141). It is fixed once, in the session that closes D82.5's
  model-structure comparisons, so that it is edited with their outcome.
  Until then it stays an open item.
- **D93.5 GFS v17 (planning-chat check of the NWS notices page,
  2026-10-09, not checked by this session).** Still no Service Change
  Notice for GFS v17. The newest SCN listed is SCN 26-91 (6 October 2026).
  With 30 days' notice the earliest go-live is about 8 November 2026. Also:
  SCN 26-47 (updated) now ends NAM MOS on 3 November 2026, not 14 October
  as D77.1 and F127's correction give. NAM MOS was already excluded
  (D77.1), so nothing changes.
- **D93.6 Session order (amends D90.3).** Session 99 is this workflow
  overhaul. The first of D82.5's alternatives against the baseline
  (D89.10) moves to session 100. Its open choices (which alternative
  first, the rule if both alternatives beat the baseline, the model
  settings, and how the cycle hour is encoded) are fixed in session 100's
  own entry, before any score. Nothing else in D89 changes.
- **D93.7 Why the archive step stopped working.** DECISIONS.md had grown
  to 343,813 bytes (about 4,100 lines), against 773 lines after D46, and
  the archive was last changed on 2026-09-29. The end-of-session archive
  step existed, but: (a) its criterion kept any entry still cited by
  STATUS or by a live entry, and each new entry cites recent ones, so
  recent entries never became movable; (b) its default was "when in
  doubt, keep live" (D46); (c) Claude Code applied it alone each session,
  often by repeating an earlier session's reasons, and the planning-chat
  review accepted "nothing moved" without checking the file's size; (d)
  finding entries copied full tables already held in the output files.
  The step checked a criterion but never its outcome. D93.8 to D93.10
  replace it with an explicit list and a size limit checked every
  session.
- **D93.8 The live file (replaces D46's criterion).** DECISIONS.md opens
  with a Live index: the entries in force for current work. The owner
  changes the index only through a DECISIONS entry; a session adds its own
  new entries to it. At the end of every session, every entry not in the
  index moves verbatim to DECISIONS-archive.md, by
  `scripts/archive_decisions.py`. Being cited elsewhere is not a reason to
  keep an entry live: a citation resolves by number in either file, and an
  archived entry is still binding. The index after session 99: D47, D73,
  D77, D79, D82, D88, D89, F139, D93 and F142. D62 is archived; its rule
  that frozen scripts are never edited (D62.3(a)) stands, restated here:
  `session39_sealed_test.py`, `session48_reserved_year.py`,
  `session60_combine_design.py` and `session62_reserved_confirm.py` are
  never edited.
- **D93.9 Size limit.** Every session reports the byte size of
  DECISIONS.md after its archive step. Above 80,000 bytes is a
  consistency finding that the next planning session must act on.
- **D93.10 Finding entries.** A finding is at most about 40 lines: what
  was done, the numbers a decision needs, readings for the owner, what was
  not done, and a pointer to the output file. Full tables, lists and logs
  stay in `notes/session-NN-output.txt`, which begins with a summary of at
  most 30 lines.
- **D93.11 Long sessions and their guardrails.** Sessions may be longer
  and cover more, so that fewer sessions pay the start-up reading. In
  return each prompt lists the files the session may create or edit,
  checked against `git status` before the end steps; Claude Code writes a
  checkpoint line after each step, stops rather than works around a failed
  check, and after any mid-session compaction re-reads CLAUDE.md, the
  prompt and its checkpoints before going on.
- **D93.12 Keeping context small.** Claude Code does not print large files
  or outputs into the conversation; scripts print short summaries and
  write full tables to files; the archive is never read in full, only one
  entry at a time by line range.
- **D93.13 The planning side** (`docs/PROJECT-INSTRUCTIONS.md`). The
  planning chat reads its guide and STATUS in full; SPEC, CLAUDE and
  DECISIONS by targeted search unless the session being planned edits
  them; DECISIONS-archive.md is uploaded to Project knowledge for search
  only; the GFS v17 check is the weekly task of D93.15; reviews start
  from the output file's summary and checkpoints.
  Related work is combined into fewer, fuller sessions, and the planning
  chat recommends a Claude Code model for each.
- **D93.14 Session 99's plan.** Record this entry; replace CLAUDE.md; edit
  `docs/PROJECT-INSTRUCTIONS.md`; add the Live index; move every entry
  outside it to the archive with a checked script; check that every
  citation still resolves; record F142. No model, data file or existing
  script is touched.
- **D93.15 Two planning-side automations.** (a) A weekly scheduled task
  (Mondays, 08:57 London time) searches for a GFS v17 Service Change
  Notice and alerts the owner only when it finds one. Planning chats no
  longer re-check v17; a D entry mentions v17 only when the task has
  found a notice. (b) After the owner commits and pushes a reviewed
  session, the planning chat copies the changed files into claude.ai
  Project knowledge itself, from the linked computer, without their
  contents entering the chat (`docs/PROJECT-INSTRUCTIONS.md` section 5).
  The owner no longer re-uploads by hand, except when the planning chat
  reports that a sync failed.
- **D93.16 What each session reads, and the invocation (replaces
  D92.4's).** Each session prompt begins with a Read first section that
  lists what Claude Code reads before the steps: files in full, SPEC
  sections, and DECISIONS entries by number, live or archived. STATUS.md
  and SPEC section 2 are always read. With no list, the default is
  STATUS.md, SPEC section 2 and the live DECISIONS.md in full. A step
  that needs something not read reads just that part and notes it in its
  checkpoint. CLAUDE.md is loaded automatically and is not read again. So
  the invocation is fixed: "Carry out the session defined in
  docs/sessions/session-NN.md: first read what its Read first section
  lists, then do its steps, staying strictly within its scope. Stop at
  the end-of-session steps and wait for my review. Do not commit
  anything." Each session starts in a fresh Claude Code conversation (a
  new terminal or `/clear`): carrying a finished session's context into
  the next costs more than the short start-up read and blurs the review
  boundary.

---

## 2026-10-12: Session 109 decision: F151 accepted, and stage G's design (owner, planning chat)

**D103. Owner decisions, planning chat (after session 108): F151
accepted, and stage G's design (D102.4), recorded before any build.**
Written at the start of session 109, before any other edit. No value on
or after 2026-08-01 has been scored. Stage G makes no claim (D102.5).

- **D103.1 F151 accepted,** with its four F151.8 readings as written.
- **D103.2 What v1 is.** For every GFS cycle, a corrected 2 m
  temperature curve at leads 3 to 48 and, for each local calendar day
  wholly inside those leads, its maximum read off the curve, by SPEC
  9.3's method unchanged. GFS only. No accuracy figure is computed or
  shown for any period until a test on it is pre-registered (D102.5).
  The drift tracker's errors are an input, not a score.
- **D103.3 The weather model is a setting.** The code is a package,
  `src/mlwx/`, in this repo (D90.12), with a config per weather model:
  data source and fetch, field map, cycle hours, leads and a version
  table. v1 has only `gfs`. A new model adds a config and an adapter,
  not a rebuild.
- **D103.4 Airports.** v1 runs the 12 airports with stage C tables: the
  development airports (EGLC, LFPG, DSM, YSDU, RNO, KSFO) and the claim
  airports (EDDM, KORD, CYYZ, ZGSZ, ZUCK, NZWN). The rest of D83's
  product list is added later by a one-script onboarding tool.
- **D103.5 Product models.** Refit once at each v1 airport by SPEC 9.3's
  structure and section 8's settings, on every complete-case row valid
  up to 2026-07-31, spent years and the claim airports' look years
  included. This is a build step, not a test: nothing is scored, and
  stage C's look is not run again (D101.2). The models are then frozen;
  v1 does no retraining. Storage: if the whole set is under 50 MB, it is
  committed to the live repo; otherwise it is one Release asset there.
  Either way its SHA-256 is held as a constant (D98.2), and every log
  row cites it.
- **D103.6 Drift tracker.** As D97.5 and D97.6: per airport, cycle hour
  and lead, weight 0.02, updated only by the baseline's own errors whose
  observation is valid before the cycle starts, in ascending valid time,
  each error once. Every tracker starts at b = 0 at the first live cycle
  (D97.7's rule), so early forecasts equal the baseline. Observations:
  IEM routine reports, the nearest within 15 minutes of the valid hour
  (D88.7).
- **D103.7 Live data.** GFS from the same AWS archive, by the same
  byte-range method and at the same four grid points and weights per
  airport as the pull (D82.4); observations from IEM. On any fetch error
  or missing field, that cycle issues nothing, and the page says so.
- **D103.8 The prediction log.** One file per cycle, for all airports,
  written once and never edited. Each row: airport, cycle, lead, valid
  time, raw GFS, baseline, b, corrected value, GFS version, model
  SHA-256, code commit and issue time. A correction is a new file, never
  an edit. Git history is the proof.
- **D103.9 Where it runs.** A separate public repo, zadams03/MLwx-live.
  A GitHub Actions workflow runs four times a day after each cycle lands
  and also catches up any cycle of the past 24 hours missing from the
  log. It checks out this repo's code at a pinned commit, commits the
  log and tracker state, and publishes a static page with GitHub Pages:
  the curve and daily maxima per airport, the GFS version and a status
  line. Public because, on the free plan, public repos get unlimited
  Actions minutes and Pages, and a timestamped, never-edited log is
  forward evidence. This repo receives no automated commits.
- **D103.10 GFS v17 (owner's choice: continue under narrow mapping).**
  Every row carries the GFS version from the config's version table: v16
  until the first operational v17 cycle is recorded in a DECISIONS
  entry. Before a cycle is used, a guard checks every GRIB message's
  identity keys and the grid against the field map; any mismatch stops
  that cycle (D103.7). After v17 starts, the pipeline keeps running only
  under D73's narrow mapping: a fetch may change only if the physical
  quantity is identical, recorded in DECISIONS first. The models are not
  retrained, and the page marks v17 forecasts as not validated.
  Retraining and upgrade policy stay in stage F (D102.4). A 2027-28
  claim (D72.4) would then be on v17; stage F decides how it is framed.
- **D103.11 Plan.** Session 109: this entry; the package; gates that
  reproduce stage C's tables and F147's scores at the development
  airports; the product refit; live GFS and observation adapters, gated
  against committed data; the log, tracker state, page and runner; one
  dry run on the latest real cycle into a temporary folder; the live
  repo's files, written but not deployed; F152. Session 110: the owner
  creates MLwx-live; deployment; the first live runs checked; the
  onboarding script and the remaining airports.
- **D103.12 Live index.** Removed (archived): D102 and F151, which are
  settled. Added: D103 and F152. After session 109: D93, D103, F152.

---

## 2026-10-14: Session 111 decision: F153 accepted, the redeploy, a pre-registered test of the live forecasts, and the observation snapshot (owner, planning chat)

**D105. Owner decisions, planning chat (after session 110's commit and the owner's redeploy): F153 accepted, the redeploy recorded, a test of the live forecasts pre-registered, an observation snapshot added to the log, and the refit and Gate A fix.** Written at the start of session 111, before any other edit. No value on or after 2026-08-01 has been scored, in this test or in stage B (D73).

- **D105.1 F153 accepted,** with its eight F153.9 readings as written. Reading (2) is fixed by D105.8; reading (8) was followed (D105.2).
- **D105.2 The redeploy (owner, by hand, 2026-10-13 evening, not by a session).** Release `gfs-models-49` ("Frozen GFS product models, 49 airports"), asset named `gfs-models.tar` (`MODELS_FILE` unchanged); GitHub's SHA-256 of the asset is `e30f8fb99e275fd410bcc37a41686deb26bf61ccb658cb0acbb419da9769f284`, equal to F153.7's tar. MLwx-live's workflow was replaced: `MLWX_COMMIT` `e37c86d75d8a5f79c3abc236ca7caae0b9fb17c5` (session 110's commit, checked on GitHub), `MODELS_TAG` `gfs-models-49`, one schedule `40 * * * *` (every hour at 40 minutes past, UTC) in place of the four, the job failing only on runner exit code 3, and the header comment updated (D104.5). A manual run at about 19:22 UTC was green: the models were downloaded, and nothing new was due.
- **D105.3 The first runs after it.** Scheduled runs started at about 23:24 UTC on 2026-10-13 and about 02:07 and 08:00 UTC on 2026-10-14, all green; the owner saw 49 charts on the page on the morning of 2026-10-14. F154 lists the cycles issued and their issue times from the log.
- **D105.4 Scheduled runs.** The hourly schedule is kept, but GitHub started only three scheduled runs in about 13 hourly slots overnight, so cycles can be issued hours late. Nothing is lost while some run starts within 24 hours of a cycle (the catch-up, D103.9). No external trigger is added in v1. Lateness is counted by the live test (D105.5(h)), not excluded.
- **D105.5 A pre-registered test of the live forecasts.** Locked here, before any value on or after 2026-08-01 is scored. It adds to D72.4, whose 2027-28 claim is kept; it changes nothing in stage B (D73), and neither test's result changes the other. D103.2 stands until each look: no accuracy figure is computed or shown.
  (a) What is scored: the `corrected` column of MLwx-live's log, as issued. Per cycle, the log file named for that cycle as first committed; any later file for the same cycle (a correction, D103.8) is reported, never scored. Before scoring, MLwx-live's history must show every log file added once and never modified or deleted; if not, the scoring session stops.
  (b) Outputs: the hourly curve at leads 3 to 48, and the daily maximum read off the logged `corrected` and `raw_gfs` curves by D98.10(a) to (e) unchanged, in each airport's own time zone.
  (c) The bar: D100.5 unchanged, per airport, per period, per output, at full precision; a tie fails. Raw GFS is the log's `raw_gfs` (the elevation-adjusted `temperature_grib_c`).
  (d) Airports: the 49 live airports. The 12 of D103.4 start at 2026-10-12 12z; the 37 of F153.6 start at their first logged cycle (F154). An airport added later is not in this test.
  (e) Periods: period A, from each airport's first cycle to the last cycle before the first operational GFS v17 cycle recorded in DECISIONS (D103.10), or to 2027-07-31 18z if none is; period B, from that v17 cycle to 2027-07-31 18z. A row or a local day belongs to the period of its cycle. Nothing valid after 2027-07-31T23:00 UTC is used. Each period is judged separately, once; period B exists only if v17 starts in the window.
  (f) Observations: IEM routine reports fetched fresh after the period ends (no sooner than 7 days after its last valid hour), paired by the live rule (D88.7 with F152.7's ruling 2, `ReportSet(live=True)`). The snapshot (D105.7) is not the source; agreement between the two is reported.
  (g) Verdicts and the claim: PASS or FAIL per airport, period and output. The claim is stated per output and per group: "passes at N of 12 airports" and "at N of 37 airports", in period A, as issued live. The write-up leads with the smallest margin as a percentage (D79.1). Nothing is averaged across airports.
  (h) Counted, never excluded: cycles in the window with no log file, with the reason the state file gives; each cycle's issue lag (issue time minus cycle); rows issued after their valid time, by lead (leads 3 and 4 always are, since a cycle is used from cycle + 4 h 10 min, D103.9); rows and days with no observation.
  (i) Descriptive, never part of the bar: the baseline without b; mean errors; leads 3 to 24 and 25 to 48; per cycle hour; per model manifest and code commit; and days on which the raw, corrected or observed maximum falls in the first or last hour of the local day, counted and scored separately (as at ZUCK, cycle 2026-10-13 06z).
  (j) Expectation, stated before any value is seen: in period A, both outputs pass at all 12 airports of D103.4. None is stated for the 37 (no held-out score there, a shorter window, cold trackers), or for period B.
  (k) Changes during the window: any change to the models, or to code that changes a logged value, is recorded in DECISIONS before it goes live, saying how this test treats the rows after it. The snapshot (D105.7) changes no logged value (checked, F154).
  (l) The look: one per period, in a later session whose scoring script is written, gated on spent data or synthetic logs, and committed before it reads any observation valid on or after 2026-10-12.
- **D105.6 The live log as evidence.** MLwx-live's history is the record of what was issued and when. The owner does not compute errors from the log, the snapshot or the page before a look.
- **D105.7 The observation snapshot.** For each issued cycle, the runner also writes `obs/YYYY/MM/gfs_YYYYMMDDHH.csv`, named like that cycle's log file: one row per airport and valid time the tracker looked up for that cycle, with the columns `airport`, `valid_utc`, `obs_c` (empty if no report within 15 minutes) and `report_utc` (empty if none), sorted by airport and valid time. No forecast, baseline, b or error column. Written once, after the log file, by the same write-once rule; a snapshot problem never blocks or changes the log file, and is printed in the run output. A cycle with no lookups gets a header-only file. The workflow commits `obs/` with `log/` and `state/`. It goes live at the next redeploy.
- **D105.8 The refit and Gate A (F153.9(2)).** The SHA-256 of the 37 airports' 74 tables in `../MLwx-live-build/tables/` is recorded in `data/processed/session111_new_tables.csv`, whose own SHA-256 is held as a constant in `records.py` (D98.2) and checked by a test. Gate before recording: `mlwx.refit` fits OPKC and RCSS from those tables into a temporary folder, and every model file is byte-equal to `../MLwx-live-build/models-49/`'s. `mlwx.refit` then reads the new airports' tables from their own folder and, with no airport list, covers all 49. Gate A (`scripts/session109_gates.py`) checks the 12 airports with stage C tables by default, whatever `gfs_airports.csv` holds.
- **D105.9 The template.** `deploy/mlwx-live/.github/workflows/live.yml` matches the deployed workflow (D105.2) apart from the two `SET-AT-DEPLOY` values, and also commits `obs/` (D105.7). At the next redeploy the owner sets `MLWX_COMMIT` to session 111's commit and copies the template's commit line.
- **D105.10 Plan.** Session 111: this entry; the live-run check; the snapshot and a dry run that re-issues one real cycle; the refit and Gate A fix; the template; F154. Then the owner's redeploy (D105.9). Then a dedicated planning chat on deeper statistics of the current models, using only spent data (the 12 airports' development and look years, and training periods); never a 2026-27 value, and never the 37 airports' years from 2024-08-01 unless an owner's entry spends them (D104.8).
- **D105.11 Live index.** Removed (archived): D104 and F153, which are settled. Added: D105 and F154. After session 111: D93, D103, D105, F154.

---

## 2026-11-01: Session 124 decision: F166 accepted, the redeploy, rulings for fix groups 7 and 9, the scheduler closed, and the Project-knowledge sync (owner, planning chat)

**D118. Owner decisions, planning chat (after session 123's commit and the owner's redeploy): F166 accepted; the redeploy recorded; a planning-chat check of the runs since; the outside scheduler closed for v1; the rulings that fix groups (7) and (9) need (SP05, SP07, SP08, PI07 with PK10, DE03, S06); the Project-knowledge sync returned to the planning chat; session 124's scope; and Live index changes.** Written at the start of session 124, before any other edit. No 2026-27 value has been read or scored.

- **D118.1 F166 accepted,** with its readings (F166.8).
- **D118.2 The redeploy (D117.7; owner, by hand, 2026-10-27).** MLwx-live commit `628df88` copies the template of `bc70489` (session 123's commit). `MLWX_COMMIT` `d6ca3e4e9bd79d55ffbdfd1cc7a9a5d6e21747bb` and `MODELS_TAG` `gfs-models-49`, both unchanged. A manual check run at about 17:59Z was green: it issued 2026-10-27 12z (MLwx-live commit `d39e1fc`), its skip step printed "3 changed path(s): commit, push and publish", and it showed no Node.js 20 warning. D105.9 holds again: the template matches the deployed workflow apart from the two `SET-AT-DEPLOY` values. D112.8's rule on manual runs (none between :35 and :55 past the hour) stays as standing practice.
- **D118.3 Planning-chat check of the runs since (2026-11-01, a fresh clone of MLwx-live; no run log read, no error computed, D105.6).** 19 commits after `628df88`. Every cycle from 2026-10-27 12z to 2026-11-01 00z is logged, none missing. No commit after the redeploy changed only `state/`; before it, 14 of 41 did (F166.3). So the skip appears to work; no run log confirms it. The 2026-11-01 00z cycle was issued at 09:24Z, a lag of about 9.4 h, above F166.2's maximum of 9.20 h.
- **D118.4 The outside scheduler (D112.6(d), D117.4; owner): closed for v1.** None is built. Why: no cycle has come near the 24-hour loss limit (D112.4); late issues are counted by the live test, never excluded (D105.5(h)); and an outside trigger would need a token secret in MLwx-live. It is reopened, by a new entry, only if any cycle's issue lag exceeds 12 h.
- **D118.5 The end goal's wording (SP05, ST02, RM02; owner).** "Private" is dropped. The goal is a live tool for ten or more airports that corrects every GFS run into an hourly curve to 48 hours ahead, plus the daily maximum; version 1 is live and public (D103.9). D82.2's words stand as history. SPEC section 1 and STATUS change in session 124; README line 19 changes in the README update (group 6).
- **D118.6 Stage G in SPEC (SP07, with SP06 and SP11; owner).** No SPEC section for stage G. Section 6's closing note says its design stays in DECISIONS (D103, D105, D112.6, D117). Stage G's bullet gets status sentences, and stage B's names the live test (D105.5) beside D73.
- **D118.7 A pointer to ANALYSIS.md (SP08; owner).** One bullet in SPEC section 6, after stage A: descriptive analysis on spent data, never a source of rules or claims (D107.2).
- **D118.8 Project knowledge (PI07, PK10; owner; amends D115.2, restores D93.15(b) by a new route).** After the owner commits and pushes a reviewed session, the planning chat clones the public MLwx repo fresh from GitHub into its cloud workspace, checks that its HEAD is the pushed commit, and writes each changed file with project_write's `local_path`, so no content enters the chat (tested 2026-11-01: STATUS.md written this way, Project size unchanged). Every file sits at the root under its own name, the archive included (D115.3); ANALYSIS.md is on the list. If a write fails, the planning chat lists the files with their repo byte sizes and the owner uploads by hand (D115.2's route as the fallback). The size rule reads `knowledge_size` and `max_knowledge_size` from project_info, which share one unit that is not bytes (probably tokens, unconfirmed): on 2026-11-01, 668,149 of 2,000,000 for 1,929,457 repo bytes. Above 80 % of the maximum (1,600,000) is an ACTION NEEDED item. Repo byte totals are not used for the rule.
- **D118.9 The archive's order (DE03; owner).** DECISIONS-archive.md's header gets one line saying blocks are in the order they left the live file, not date order (D93.8). The header is not an entry.
- **D118.10 Session 86's gate (S06; owner): deferred.** Nothing is done now. If stage B needs `session86_forward_build.py --gate` before period A is scored, the session that prepares stage B's run builds a wrapper that swaps its DECISIONS lookup at run time for constants checked by a test, as D116.3 did; the frozen script is not edited.
- **D118.11 The planning chat's repo access (PI02).** The Filesystem extension no longer points at the repo. The planning chat asks for access to `~/Coding Projects/MLwx-all` through the linked computer, writes only into `docs/sessions/` and `docs/commits/`, and reads `notes/` only in a review, by the lines it needs.
- **D118.12 Data credits (RM05; group 9).** Session 124 reads each committed source's terms over the network, read-only, and credits each in README section 9 only. If any terms forbid redistributing the committed values in a public repo, the session stops before editing section 9; the owner rules. Any other condition (attribution, non-commercial use) is stated in the credit.
- **D118.13 Session 124's scope.** D118.5 to D118.9 and D118.11 to D118.12, and group (7)'s rows needing no ruling: SPEC SP04, SP06, SP10, SP11; RESULTS RE01, RE02, RE04, RE05; CLAUDE CL03, CL04, CL05 (D116.2's test command), CL07, and D116.10's rule; PROJECT-INSTRUCTIONS PI01, PI02, PI04 to PI08, PI12, PK09 to PK11; STATUS ST02, ST10, ST11 at its overwrite. Not in scope: groups (4) and (6) (the rest of README). No logged value, model, live file or frozen script changes, so D105.5(k) is not engaged.
- **D118.14 Live index.** Removed (archived): D112, D116, D117, F165 and F166, which are settled (D112.8's rule is carried by D118.2; D116.10's by CLAUDE.md and STATUS). Added: D118 and F167 (F167 when it is written). After session 124: D93, D103, D105, D114, D115, D118, F163, F164, F167.

---

## 2026-12-29: Session 143 decision: the live blend's design, its 2026-27 test pre-registered, the refit and version rules, and a lost cycle (owner, planning chat)

**D139. Owner decisions, planning chat (after session 142's commit): F187 accepted; the live blend's method, airports, refits, late-data rule and version rules; its own test on 2026-27, pre-registered; a running correction for its daily maximum, judged on spent data; a descriptive comparison with other forecasts; a lost live cycle and a longer catch-up; the next sessions; and Live index changes.** Written at the start of session 143, before any other edit and before any of its scores. No value valid on or after 2026-08-01 has been scored in any test.

- **D139.1 F187 accepted,** with its readings (F187.8).
- **D139.2 The live blend.** A second output of the live tool (D138.8(a)) at all 49 live airports, by SPEC 11.3's method: the plain average with the straight-line fill (F187). The GFS curve is the logged `corrected` value of the same cycle, unchanged. The AIFS curve is 10.3's method, its trackers starting at b = 0 at the first blend cycle and never reset. It is logged in files of its own, outside `log/`, and shown beside today's curve, labelled as under test. The logged `corrected` value, the live test (D105.5) and the range test (D129.5) do not change.
- **D139.3 Refits (owner).** AIFS is refit at the start of every month, as in the claimed method, on all complete-case rows valid before the month's first day, from 2025-02-26 on. The refit runs automatically in the private repo `zadams03/MLwx-models`, so the weights stay private. A cycle uses the newest month's models available when it is issued; if a refit is late, the month before's are used, and every row says which. A cell with fewer than 365 training rows, about a year of days, gets no model, and its airport no blend that month. Stage E's models started from about 155 rows and grew to about 490, and passed; the floor is set higher so that no live model has seen only part of a year. On rows valid to 2026-07-31 the planning chat counted 366 in the smallest cell at RCSS and at least 495 at the other 48 airports. The GFS models stay frozen until the last 2026-27 look is done (D103.5). Fitting computes no error, so no held-out year is spent (D104.8). Observations of 2026-27 enter the refits and the trackers only as part of the frozen method, always from before the forecast they serve.
- **D139.4 When AIFS is late or missing (owner).** Today's curve is issued as now and never waits. The blend waits and is tried again at every run until the cycle is 20 hours old (D125.2's limit); then that cycle has no blend, and the state file gives the reason. No older AIFS run is used, and today's curve is never shown as the blend. A cycle missing any AIFS message has no blend at all.
- **D139.5 Version changes (owner; stage F's rules, D138.8(b)).** (a) A changed field, unit or grid stops the blend until an owner's entry. (b) GFS v17: the blend goes on under D103.10's narrow mapping and is labelled as not validated on v17. The GFS models stay as they are, with the drift correction adapting. They are not refit on v17 rows alone until every cell has at least 365 of them, and not before the last 2026-27 look. Any refit needs its own entry and must first beat the current models by D89.6, on data already spent by then. A refit on v16 and v17 rows together may be tried earlier than 365 v17 rows, after the last look, under its own entry. Why: short windows have failed before; on 1.5 years an early version of the method lost to raw GFS at LFPG, where it won with the longer history (F87, F91). (c) A new AIFS version: the blend goes on, the monthly refits use the rows of every version, the trackers are not reset, and each row carries the version label and process identifier. That is what the claimed method did across the change to v2 (D131.5).
- **D139.6 ECMWF's file precision.** ECMWF states that since 2026-10-20 its open data is packed with fewer bits, set per parameter; AIFS files are about a third smaller than in August 2026. The models are trained mostly on finer values. Session 143 measures the new steps and their effect on spent data. This is not a version change under D139.5, and it decides nothing unless the blend's average hourly MAE at the six development airports rises by more than 1 %; then the owner rules before the blend goes live.
- **D139.7 The blend's daily maximum (owner).** It reads low by 0.08 to 0.49 degrees C at the claim airports (F186.4). One correction is tried: D99.5's, on the blend's read-off maximum M. The corrected maximum is M plus b, with b = (1 - w) b + w e after each error e (observed maximum minus M), w = 0.02, one tracker per airport, b = 0 at 2025-08-01, in ascending local date, each forecast using only days whose last hour is valid before its cycle.
  (a) It is judged at the 12 airports of stage E, six development and six claim, all spent, on D98.10's days of 2025-08-01 to 2026-07-31. It is adopted only if its MAE is more than 1 % lower on the unweighted mean of the 12 airports, lower at 8 or more of the 12, and lower in at least 2 of D131.7's 3 folds. This is D89.6 with 12 airports in place of 6. A smaller bias alone counts for nothing.
  (b) Why 12: the low reading is largest at KMIA, OEJN and WSSS, and the development airports hardly show it. The planning chat knew the committed mean errors when this was written. From them, assuming normally distributed errors, it estimated the most any constant offset could gain in hindsight: 1.1 % at the six development airports, 5.6 % at the six claim airports, 3.3 % over the 12. It had seen no score of the correction. The choice is made on spent data and is never quoted as a result; the test of D139.11 is what judges it.
  (c) If adopted, live maxima are M plus b, with the airport's one b, learned on D98.10(b)'s cycle, added to every daily maximum shown; both parts are logged. The claim of F186 is about M only. If not, live maxima are M.
  (d) No fixed offset per airport is tried: at the 37 other airports it would need scored errors from years kept unspent (D104.8).
- **D139.8 Comparisons (owner).** The blend is compared with ECMWF IFS at the six development airports, and with NBS, the NBM grid and MAV at KDSM, KRNO and KSFO, on 2025-08-01 to 2026-07-31, with data already held. Descriptive only, in ANALYSIS.md. No new pull.
- **D139.9 A lost cycle, and the catch-up (owner; D125.7's rule has fired).** The planning chat read the issue times in a fresh clone of MLwx-live (`c8d653d`, 2026-12-29), and no forecast error. Of 312 cycles from 2026-10-12 12z to 2026-12-29 06z, 311 have a log file; 2026-12-02 00z has none, and the state file has no stop for it. No run committed anything between 2026-12-02 02:37Z and 2026-12-03 01:09Z, so the cycle left the 24-hour window. Since 2026-10-28, 8 of 249 cycles were issued more than 18 h after they started (the longest 23.65 h; median 8.15 h). Ruling: the catch-up window becomes 48 hours; D125.2's 20-hour limit on fetch problems stays; no outside trigger is built. It changes no logged value of any cycle that would have been issued; it only adds cycles that would have been lost, which the live test scores as issued and whose lateness it counts (D105.5(h), (k)). The lost cycle is counted there as a cycle with no log file. The owner redeploys after session 143's commit. After that redeploy the scheduler is reopened, by a new entry, only if another cycle is lost: lags above 18 h are now known to happen, and they are counted.
- **D139.10 AIFS data and the next sessions.** The planning chat checked by listings: AWS and Google both hold AIFS for 2026-08-01 and for the newest cycles, and the files to 48 h were there 5.4 to 5.8 h after the start in the three cycles looked at. About 80 % of the live cycles since 2026-10-28 were issued later than that. A fetch from GitHub Actions is not yet tested. After session 143's commit the owner runs its pull script for all 49 airports, from 2026-07-30. Session 144: the training tables, the first refit, the refit workflow, the template, a dry run, and this test's scoring script, gated and frozen; then the owner's redeploy, recorded in the next entry. A GFS v17 Service Change Notice goes ahead of these. Then stage H's named candidate (D131.11).
- **D139.11 The live blend's own test, pre-registered.** Locked at session 143's commit, before any 2026-27 value is scored in any test (SPEC 2.5, D138.8(c)).
  (a) **What is scored:** the `blend` column and the logged daily maximum, as issued: the file of each cycle as first committed. Any later file for the same cycle is reported, never scored. The history must show every blend file added once and never changed, or the scoring session stops.
  (b) **Airports:** the 49 live airports, in two groups reported separately: the 12 of stage E (EGLC, LFPG, KDSM, YSDU, KRNO, KSFO, EHAM, KMIA, KSEA, OEJN, WSSS, SAEZ) and the other 37.
  (c) **Periods:** from the first cycle with a blend file after the deployment recorded in DECISIONS. Period A ends at the last cycle before the first operational GFS v17 cycle, or at 2027-07-31 18z; period B runs from that cycle to 2027-07-31 18z (D105.5(e)). Nothing valid after 2027-07-31T23:00 UTC is used. Each period is judged once, whatever its length, and labelled with its dates. If v17 starts before the first blend cycle, only period B exists.
  (d) **The bar,** per airport and period, at full precision; a tie fails, and so does a part with no rows. Hourly curve (main): the blend's MAE at leads 3 to 48 is lower than raw GFS's, the logged GFS curve's and persistence's (D100.5). Daily maximum (main): the same three parts on D98.10's days, the GFS curve's maximum being its read-off. 6-hourly steps (second): the blend's MAE at leads 6 to 48 every 6 hours is lower than the logged AIFS curve's. Each part compares the same rows on both sides, on rows where the blend, the GFS curve and raw GFS all have a value.
  (e) **Observations:** those the live test's look saved for the same period (D105.5(f)). So this look runs after that one, and stops if the rows it needs are not there.
  (f) **The claim:** "the live blend beats raw GFS, persistence and the live GFS curve at N of 12 airports, as issued", and at N of 37, per output and period; "it beats the live AIFS curve at N of 12, at 6-hourly steps", and at N of 37. Counted separately, never averaged. Each leads with its smallest margin (D79.1).
  (g) **Expectation, period A, the 12 airports (owner):** hourly curve 12 of 12; daily maximum at least 10 of 12; 6-hourly steps at least 7 of 12. None is stated for the 37 or for period B. It rests on spent data: over the 12 airports and the three folds of 2025-26, the blend met the hourly bar in 36 of 36 cases, the daily maximum's in 33 of 36 and the 6-hourly one in 27 of 36.
  (h) **Counted, never excluded:** cycles with a GFS log file and no blend, by reason; issue lag; rows issued after their valid time; days whose cycle's blend was issued after the day began; rows and days with no observation; cycles that used an older month's models.
  (i) **Descriptive:** mean errors; lead bands; cycle hours; months; AIFS version; 6-hourly leads against the hours between; the read-off maximum if a correction is used.
  (j) **Changes:** as D105.5(k). A monthly refit under D139.3 is part of the method, not a change.
  (k) **The look:** one per period, by a script written, gated on spent data or made-up logs, independently checked and committed before any look on 2026-27 is run in any test. Until then nobody computes an error from the blend's files (D105.6).
- **D139.12 Live index.** Removed (archived): D138 and F187 (accepted; SPEC 11.8 and this entry carry what is still needed). Added: D139 and F188 (F188 when it is written). After session 143: D93, D103, D105, D118, D139, F188.

---

## 2026-12-29: Session 143 finding: the daily maximum's correction adopted, the comparisons, the coarser files, and the live blend built and gated

**F188. Nothing in this entry is a claim, and no value valid on or after 2026-08-01 was scored. The choices and descriptions are on spent data (SPEC 2.5); F186's verdicts stand. D139 was recorded first. The running correction of the blend's daily maximum passes D139.7's rule and is adopted. The coarser AIFS files change the blend's MAE by +0.013 %, far below D139.6's 1 %. The live blend's code is written and passes its gates. Nothing is deployed.**

- **F188.1 The gates: all PASS.** Daily maximum: read-offs, n and MAE equal the committed ones at 12 of 12 airports, and no forecast used a day from after its cycle. Comparisons: n and MAE equal session 114's at 30 of 30. Precision: with no rounding, inputs, curves and MAEs equal the saved ones at 6 of 6. AIFS adapter: elevation constants equal at 12 of 12; 199,632 of 199,632 feature rows equal; live fetches of 2026-03-10 00z and 2026-05-12 12z, one on each grid, equal the pulls at all 49 airports; the newest cycle (2026-12-29 12z) passed the guard in 8 s, 25 MB, from Google. Refit: July 2026 at EGLC and EHAM, 956 of 956 baselines equal at each. Blend: a year replayed at EGLC, EHAM and SAEZ, every row and day equal, with only the 38 rows that have no later step without a blend. Runner: the GFS log, snapshot and state files are byte-equal with and without the blend pass when it works, waits, stops or crashes; without a models folder every output, the page included, equals the committed runner's.
- **F188.2 The daily maximum (D139.7): ADOPTED.** (a) Mean MAE of the 12 airports 0.8701 to 0.8428, 3.14 % lower (95 % interval +2.21 to +4.13): more than 1 %. (b) Lower at 8 of 12: exactly the number needed. (c) Lower in 3 of 3 folds. So live maxima are M plus b_max.

| Airport | MAE: read-off, corrected | Mean error: read-off, corrected | | Airport | MAE: read-off, corrected | Mean error: read-off, corrected |
|---|---|---|---|---|---|---|
| EGLC | 0.8123, 0.8196 | -0.001, +0.015 | | EHAM | 0.6901, 0.6820 | +0.076, -0.001 |
| LFPG | 0.7715, 0.7745 | +0.089, +0.016 | | KMIA | 0.7851, 0.6393 | +0.494, +0.069 |
| KDSM | 1.0374, 1.0533 | -0.067, +0.014 | | KSEA | 0.8609, 0.8586 | +0.124, +0.034 |
| YSDU | 0.8045, 0.7954 | +0.185, +0.003 | | OEJN | 0.9664, 0.9234 | +0.416, +0.084 |
| KRNO | 0.8174, 0.8198 | +0.174, +0.017 | | WSSS | 0.8744, 0.7602 | +0.466, +0.052 |
| KSFO | 1.1165, 1.1028 | +0.314, +0.074 | | SAEZ | 0.9045, 0.8848 | +0.225, +0.017 |

- **F188.3 ECMWF's coarser files (D139.6).** 216 messages from 12 cycles on both sides of 2026-10-20. Largest step before and after: 2 m temperature, 2 m dew point and 850 hPa temperature 0.03125 to 0.25 K; cloud 0.002 to 1 %; wind components 0.0156 to 0.0313 m/s; pressure 4 Pa, unchanged; radiation 2,048 to 131,072 J/m2. With the test year's inputs rounded to the new steps and the models unchanged, the blend's average hourly MAE at the six development airports goes from 0.9481 to 0.9482 (+0.013 %; largest at one airport +0.064 %, KRNO). It decides nothing.
- **F188.4 The comparisons (D139.8), ANALYSIS 4.3.** The blend's MAE is lower than the other forecast's in all 30 (IFS at six airports; NBS, the NBM grid and MAV at three; hourly and daily maximum), with the interval above zero in 29; the exception is NBS's daily maximum at KRNO (+10.9 % [-1.7, +20.1]). The smallest margin is +6.9 %, MAV hourly at KRNO. The GFS curve alone is lower in 24 of 30. They flatter the blend: it was chosen on these airports and this year.
- **F188.5 The live code.** `src/mlwx/aifs.py`, `aifs_refit.py`, `blend.py`, `data/aifs_airports.csv`; the pass and `--aifs-models` in `runner.py`; the third line and "Blend max" in `page.py`. For a refit at 2026-08-01 the smallest cell has 366 rows at RCSS and at least 495 at the other 48; no airport is below 365. Refit estimate for 49 airports: 1.2 minutes on one core, 132 MB. The catch-up window is 48 hours (D139.9), and a test repeats the lost case.
- **F188.6 Not tested.** A fetch from GitHub Actions; the pass with real monthly models and a real AIFS fetch in one run (its tests use made-up ones); the AWS fallback on the network (AWS answered 503, too many requests, on 2026-12-29).
- **F188.7 The AIFS pull (D139.10), for the owner, after the commit:** `caffeinate -i .venv/bin/python scripts/session143_aifs_backfill.py --pull --workers 8 --outdir ../MLwx-aifs-pull3`, then `.venv/bin/python scripts/session143_aifs_backfill.py --verify --outdir ../MLwx-aifs-pull3`. Tested on 2026-07-30 and 2026-10-25: 656 of 656 messages, 58 s and 34 s, verify PASS. Estimate for the 152 days to 2026-12-28: about 2 hours, 29 GB downloaded, about 110 MB kept. The same command goes on after a stop.
- **F188.8 Readings for the owner.** (1) The correction passes part (b) with none to spare, and most of the gain is at KMIA (+18.6 %) and WSSS (+13.1 %), the only two airports whose own interval lies above zero. At the six development airports alone it would fail: 0.11 % worse on average, lower at 2 of 6. (2) It starts at b = 0 and moves slowly, so for the first weeks live maxima are almost the read-off. (3) The version label and process identifier are written on every blend row (D139.5(c)); the AIFS value columns are empty between the 6-hourly steps. (4) If a cycle's blend was still missing when the cycle left the 48-hour window, the state file records that as a stop and the run exits 3; the prompt had no rule for it. (5) The adapter's requests name no project; the GFS and IEM requests still send "MLwx-live/1.0". (6) `deploy/mlwx-live/README.md` had no "past 24 hours" sentence about the catch-up, so only the workflow's comment changed.
- **F188.9 SHA-256.** `session143_daily_max/scores.csv` `6eb7d29f1f262757f5afe24c251dbf8c8a862ea99c8d9456ca397a42e0a33198`; `session143_daily_max/intervals.csv` `4b54ae782d6ad2f6b67acf244169b48b79c313867b69ce1a9e14b74343d2c6bb`; `session143_daily_max/days.csv` `ab934b4f19c761294cf7897b014bb816cb47e9dd23990c8fd3cad09a0974b93d`; `session143_daily_max/choice.txt` `6e1067ab709ecab7a8da7614e59b1c532996b16959fc74cda391a3f91482c9a8`; `session143_daily_max/meta.txt` `3697592d9cfd33fd2c8f7d82843a1980d0778f7ad92f23ccafdc32c4dcf741f8`; `session143_comparisons/gate.csv` `12caac55cce8d065821c6083383d1abf9ae9565d1ec41c02b3fa1960fe26787c`; `session143_comparisons/comparisons.csv` `0ea8504e8f740280e254416c60702046a203c572bd1f4c2f2a3a3edca43b8815`; `session143_comparisons/meta.txt` `c82e870e1d87bfbb12821c7a6021779b1ddf136da2aafad1301bee395a6d4c35`; `session143_precision/probe.csv` `840913502de6a87f9664ec29d5fb1e3708c83753ebf8382b19243ac2ccdaedaa`; `session143_precision/steps.csv` `43b945dd490007a62115ea8a328d6df8fe9c4d6fea9f2cde1b603363acd3dd87`; `session143_precision/effect.csv` `4baffc8e96047568e5c66780590b6187b3c0ea518b6c817c6e14f7672dd38b63`; `session143_precision/effect.txt` `4abc6aee8cb0ed9d03db17d8a5e57a9f4eb8856c6f0e63b0d99c1d461e6bff7a`; `src/mlwx/data/aifs_airports.csv` `be1a14a2940176ff4d76ff75ca893e14c64945d918f5759a5c406028ba475c58`; `src/mlwx/data/aifs_airports.csv.meta.txt` `1c05c98c14ccb6b4df4301bebec359becfb827055539cac7475691437779ecdb`; `scripts/session143_daily_max.py` `e7c0577f7aac31bf059f8c6ff54be38af441e5f2b2100f3388465d6968a62748`; `scripts/session143_comparisons.py` `0e446b4a699797ca5a1068839867d09250bd433d10ba88178ee9693c67d99144`; `scripts/session143_precision.py` `866711adf200c30e43f3eb116d1efa5198de4f5b889ec3bc7268e660ec446819`; `scripts/session143_aifs_backfill.py` `e4fbbbf58a01c7a950b3c0fb2190ae729d5db8705f0832b31de2df851dc6984c`. The first twelve are in `data/processed/`.
- **F188.10 Not done.** No 2026-27 observation read and no error computed from a live file; `log/`, `obs/`, `state/` and the page of MLwx-live not opened; no other correction tried; no refit for a live month; no training table; no scoring script; no change to a pinned or frozen file or to `ranges.py`; the full pull not run; no deploy; no commit. Full detail: `notes/session-143-output.txt`.
