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
- D132: F180 accepted, and stage D locked on AIFS with its claim pre-registered on the six claim airports.
- D134: F182 accepted, stage E opened with its rulings, its claim airports and second AIFS pull, the range test's open readings, and the next sessions.
- F183: session 139's finding (the AIFS write-up, the range test's scoring script, stage E's claim airports, and the second AIFS pull's script).
- D135: the second AIFS pull's source and saving (Google first, AWS as the fallback, saved message by message).
- F184: session 139b's finding (the faster second AIFS pull's script, its test days and the owner's command).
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

## 2026-12-15: Session 137 decision: F180 accepted, and stage D locked on AIFS with its claim pre-registered on the six claim airports (owner, planning chat)

**D132. Owner decisions, planning chat (after session 136's commit): F180 accepted; `R`'s rounding stated; stage D locked on AIFS; the frozen method at the six claim airports; the look; the bar, the verdicts and the claim; the expectation; what is descriptive, the daily maximum included; the checks before the look; the caveats; SPEC; the next session; and Live index changes.** Written at the start of session 137, before any other edit and before any claim airport's AIFS table is built. No claim airport row valid on or after 2025-08-01 has been scored, and no value valid on or after 2026-08-01 has been read or scored.

- **D132.1 F180 accepted,** with its readings (F180.8). Reading (2) is ruled: `R` (`dswrf_6h_wm2`) is rounded to 3 decimals, like every other feature column and like GFS's `R`; D131.4 is read with this from now on. Reading (5), the citation test's failure between a D entry and the F entry it names ahead, is accepted as expected within a session (as F179.9).
- **D132.2 Stage D on AIFS is locked.** Its build choices are closed for this claim: D131.4 (the feature mapping, with D132.1), D131.6 (the table), D131.7 (the protocol), D131.8 (the incumbent structure, F180.5) and D131.9 (the drift correction, F180.6). Nothing in D132.3 to D132.8 changes after any claim airport's table is built.
- **D132.3 The frozen method, at each claim airport (EPWA, KATL, KDAL, RJTT, ZUUU, SBGR; D130.7).**
  (a) Data. Every cycle of the owner's pull (D131.2), 2025-02-26 00z to 2026-07-31 18z; leads 6 to 48 every 6 hours, valid on or before 2026-07-31T23:00Z. Features by D131.4 with D132.1; positions by D130.8 (the four grid points and weights in `data/processed/session91_pull_airports.csv`); the observation by D88.7 from the saved IEM files (`data/raw/iem_asos_*`), loaded as session 106 loaded the claim airports'; complete case as D88.6; season terms by the record's `year_fraction`. The table is built by code that reproduces session 136's six development tables byte for byte (D132.9(a)).
  (b) Elevation. D108.3 for AIFS, as session 136 did: AIFS's step-0 surface geopotential divided by 9.80665, one height set per grid label, interpolated with the airport's four weights; the station elevation is `elevation_m` in `data/processed/session90_airports.csv` (IEM's, as session 114 used at claim airports); the constant is 7.429 degrees C per km times (terrain minus station elevation), held at 4 decimals (session 114's `elevation_correction`), one per grid label. From AIFS's own terrain, never GFS's `height_diff_m`. Fixed when built; never refit.
  (c) Models. D131.7 unchanged. For each test month from 2025-08 to 2026-07: one LightGBM model per airport, cycle hour and lead (32 per airport), with the record's settings and SPEC 8.8 G14, G15 (with `T` and `R` at their places), G17, G19 and G20, fitted on the complete-case rows valid before 00:00 UTC on the month's first day, from 2025-02-26 on, and predicting that month's test rows as session 136's code assigns them. Twelve refits per airport. Nothing is chosen or tuned per airport.
  (d) The curve. The baseline's forecast plus b, D97.4 to D97.7 as D131.7 states: w = 0.02; one tracker per airport, cycle hour and lead; b = 0 at 2025-08-01T00:00; updated in ascending valid time by the baseline's own errors on scored rows, using only errors valid before the forecast's cycle; never reset at a refit. Rows with complete features and no observation are predicted and corrected, never scored (D98.7).
  (e) Raw AIFS is the table's elevation-treated 2 m temperature, as stored.
  (f) Persistence, D100.5's hourly rule unchanged: for valid time v and cycle c, the table's observation at v - 24k hours, k the smallest whole number of days with v - 24k before c (k = 1 at leads 6 to 18, 2 at leads 24 to 42, 3 at lead 48). If that observation is missing, persistence has no value for the row; no older value is used.
- **D132.4 The look.** One, at each claim airport: cycles 2025-08-01T00 to 2026-07-31T18, nothing valid after 2026-07-31T23:00 UTC. A row belongs to the look by its cycle. It is run once, in session 138, and not run again.
- **D132.5 The bar (owner: stage C's rules unchanged).** The hourly curve only, per airport, at full precision; strictly lower passes and a tie fails (D79.2). The curve's MAE must be lower than both: (a) raw AIFS, on the common set: the look's scored rows (complete case, with an observation) at leads 6 to 48 where the curve and raw AIFS both have a value, pooled over cycle hours and leads (D89.5); (b) persistence, on the subset of (a) where persistence has a value, with the curve's MAE taken on the same subset. A bar half with no rows does not pass, and the write-up says "no rows" (D101.1(3)). Margin: 100 x (1 - MAE(curve) / MAE(reference)), with the difference in degrees C beside it.
- **D132.6 Verdicts and the claim.** Per airport: PASS if both halves pass, otherwise FAIL (one look, so no SPLIT). The claim: "the AIFS curve passes at N of 6 new airports for AIFS, 2025-08-01 to 2026-07-31" (D130.6). Nothing is averaged across airports (SPEC 5.0). The write-up leads with the smallest of the 12 margins (6 airports x 2 halves), naming its airport and half; a failing margin is negative and leads (D79.1). It states plainly whether D132.7's expectation was met.
- **D132.7 Expectation, stated before any claim airport row from 2025-08-01 is scored (owner).** The hourly curve passes at all six claim airports.
- **D132.8 Descriptive, never part of the bar.**
  (a) The daily maximum, labelled "6-hourly steps" (D108.4(b), D130.5). Days and their cycle c by D98.10(a) to (c), in the airport's own time zone (`time_zone` in `session90_airports.csv`): the four 6-hourly valid times inside the local day, all from c. The curve's and raw AIFS's maxima are the highest of those four; a day missing any of them has no value and is counted. Truth: the observed daily maximum (D82.8). Persistence: the observed maximum of the latest local day whose last hour is valid before c (D100.5). MAE and mean error on the common days, per airport. No bar and no verdict.
  (b) The baseline without b; mean error (observation minus forecast) per airport; leads 6 to 24 and 30 to 48; per cycle hour; per fold (D131.7's three); per version label (D131.5); per process identifier value (3, 4, "3+4", 5); training rows per model at the first and last refit; rows and days counted and dropped by reason. No intervals, and no GFS reference (D130.5).
- **D132.9 Checks before the look (session 137).** (a) The table builder reproduces session 136's six development tables byte for byte. (b) The six claim tables are built once; their SHA-256 are recorded in a meta file and held as constants in the look script (D98.2). For rows valid on or after 2025-08-01 only counts are printed. (c) A pipeline check on claim airport rows valid before 2025-08-01 only: raw AIFS's mean error and MAE at leads 6 to 24 are printed, and only a gross value (above 8 degrees C in size) stops the session; nothing is chosen or changed from them. (d) The look script's gate: run on session 136's six development tables, its code path reproduces `data/processed/session136_aifs/screen_scores.csv` exactly (every cell's n and MAE). The bar and the daily maximum's descriptive figures are also run there as a smoke test on spent data, descriptive only. (e) `--look` refuses in session 137. In session 138 it runs only with `--confirm-look 138`, on the claim airports only, when the script is committed and unchanged (its SHA-256 equal to the one `tests/test_frozen_scripts.py` holds), every claim table's SHA-256 equals its constant, and no `session138_*` output exists. No refusal depends on comparing a made-up date with the real date (D131.12).
- **D132.10 Caveats carried with any result.** The first refits train on about 155 rows per model (F180.5). v2 covers only 2026-05-12 to 2026-07-31, so its lower error is not separated from the season (F180.8(4)). In 108 cycles a row's messages carry the mixed process identifier "3+4" (F180.8(1)). The elevation constants come from AIFS's own terrain and differ from GFS's (F180.8(3)). RJTT has sea in its grid box (session 90's `sea_flag`). Positions are GFS's grid points and weights (D130.8). The claim airports' observations to 2026-07-31 were used to fit the GFS product models (D130.6). Build choices were made on six other airports. One year and one look. The MAE at 6-hourly steps is not comparable with stage C's leads 3 to 48.
- **D132.11 SPEC (owner).** Session 137 writes SPEC section 10 (stage D on AIFS, at its lock), restating D130.3 to D130.8, D131.4 to D131.9 and D132.2 to D132.10 without any result, and gives stage D's bullet in SPEC 6 status sentences. SPEC 3.4's span stays unchanged. RESULTS.md changes only after the look.
- **D132.12 Next session.** 138: the look, run once, and its finding. Opus. Then stage E (D121.2); a GFS v17 Service Change Notice goes ahead of it.
- **D132.13 Live index.** Removed (archived): D130 (restated where needed in D132.3 to D132.10; binding from the archive) and F180 (accepted, D132.1). Added: D132 and F181 (F181 when it is written). After session 137: D93, D103, D105, D118, D131, D132, F181.

---

## 2026-12-26: Session 139 decision: F182 accepted, stage E opened with its rulings, its claim airports and second AIFS pull, the range test's open readings, and the workflow rules (owner, planning chat)

**D134. Owner decisions, planning chat (after session 138's commit): F182 accepted; stage E opened on corrected GFS and corrected AIFS; five rulings for it; its defaults; the rule for its claim airports; a second AIFS pull; the readings the range test leaves open; where D133.7's rules go; the next sessions; and Live index changes.** Written at the start of session 139, before any other edit. No stage E score has been computed, no AIFS value has been read at any airport outside the 18 of D130.9, and no value valid on or after 2026-08-01 has been scored.

- **D134.1 F182 accepted,** with its readings (F182.8).
- **D134.2 Stage E is opened (D72.3, D121.2).** Its first step combines corrected GFS (SPEC 9.3) and corrected AIFS (SPEC 10.3). NBM and station guidance are not in it (D121.3 stands). Nothing in the live tool changes.
- **D134.3 The owner's rulings for the first step (2026-12-26).**
  (a) How to combine: screen both routes at the six development airports. The starting point is the plain average, half and half, of the two corrected curves; it must beat each corrected curve alone by D89.6. Two challengers then meet it by the same rule: a blend with weights learned from past errors only, and raw AIFS as extra inputs to the GFS model (D72.2(b)).
  (b) The hourly curve: at leads 6 to 48 every 6 hours, the shift is the blend minus the GFS curve. Between those leads the shift is interpolated linearly in lead; at leads 3 to 5 it is lead 6's. The hourly blend is the GFS curve plus the shift, at leads 3 to 48. The daily maximum is read off it by D98.10.
  (c) The claim is judged at six new airports, never scored for GFS or AIFS (D134.5), on cycles 2025-08-01 00z to 2026-07-31 18z.
  (d) Two verdicts per airport, counted separately. The main one, for the hourly curve and for the daily maximum: the blend's MAE is lower than raw GFS's, persistence's and the corrected GFS curve's. The second, at the 6-hourly steps only: the blend's MAE is lower than the corrected AIFS curve's.
  (e) The work is split so that the pull runs during session 140 (D134.9).
- **D134.4 Defaults.** GFS and AIFS are paired by the same cycle. AIFS reaches the archive about 1.5 hours after GFS (F156.8), so a live blend would be issued later than today's curve; this is stated with any result. Every remaining detail (row sets, folds, the learned weights, the extra-input model, what a challenger meets if the plain average fails, the lock's bar and the expectation) is fixed in session 140's entry, before any score.
- **D134.5 The claim airports: rules fixed before any count is made.**
  (a) Pool: the 37 airports of F153.6, less LFPB (D82.7(a)) and the six of D130.7's draw: 30 airports.
  (b) Eligible: D130.7(b)'s two observation rules, as counted in session 135's `eligibility.csv`; and at least 1,200 complete-case GFS rows valid before 2025-08-01T00:00 UTC in every one of the 184 cells (D104.7's threshold, applied to the data the claim's GFS models can train on). Only counts are read.
  (c) Strata and sizes, in this order: Europe 1; North America 2; Asia 2; South 1.
  (d) Draw: `random.Random(20261226)`, one generator, as D130.7(d). It runs once; neither the seed nor any count is changed after it.
  (e) Cost, recorded: the look will spend these airports' year from 2025-08-01 for GFS, AIFS and the blend, and the GFS models will train on their year from 2024-08-01, which D104.8 had kept unscored.
- **D134.6 The second AIFS pull.** The same messages as the first (D130.9, D131.2), because each message is global and the first pull kept only 18 airports' points. This one keeps the 31 other live airports, so that no third pull of these cycles is needed for them, and EGLC as a control. Plans are taken from the first pull; day chunks; 4 workers. It is accepted only if every message's SHA-256 and every EGLC value equal the first pull's. The owner runs it by hand from session 139's commit into `../MLwx-aifs-pull2`. Pulling a value is not scoring it.
- **D134.7 The range test: readings D129 leaves open, fixed before any 2026-27 value is scored.**
  (a) Order: the range test's look for a period runs after the live test's look for that period, and uses its saved observations, so both tests score the same rows. If the rows differ, it stops.
  (b) Random draws: each period's look starts its own `numpy.random.default_rng(134)`, airports in D103.4's order, the hourly curve before the daily maximum at each. This replaces D129.6's "period A before period B", which would make period B depend on replaying period A.
  (c) The margin in part (b) is 100 x (1 - range's score / reference's score). The coverage interval nearest to falling outside 0.75 to 0.85 is the one with the smallest of (upper end - 0.75) and (0.85 - lower end); a negative value is a failure.
  (d) An airport and output with no rows fails both parts and draws nothing; the write-up says "no rows".
  (e) For D129.8's split, "after the redeploy" means cycles from 2026-11-15 18z (D130.2).
- **D134.8 Documents.** The AIFS result goes into SPEC 10.7, RESULTS and README. D133.7's rules and session 138's lessons go into `docs/PROJECT-INSTRUCTIONS.md` and `CLAUDE.md`. README's ECMWF credit gains the AIFS folders committed since session 135.
- **D134.9 Next sessions (replaces D133.8).** 139: this entry's documents, the range test's script, the draw and the pull script. Then the owner's pull. 140: stage E's screen on development data, its lock, its table builder and its look script, all committed before any claim airport table is built; it can run while the pull does. 141: the pull checked, the claim tables built by the committed builder, then the look, once. A GFS v17 Service Change Notice goes ahead of these.
- **D134.10 Live index.** Removed (archived): D131 (settled; its mapping and protocol are restated in SPEC 10 and stay binding from the archive), D133 (its workflow rules are in the two rule files; its session order is replaced by D134.9) and F182 (accepted; SPEC 10.7). Added: D134 and F183 (F183 when it is written). After session 139: D93, D103, D105, D118, D132, D134, F183.

---

## 2026-12-26: Session 139 finding: the AIFS write-up, the range test's scoring script, stage E's claim airports, and the second AIFS pull's script

**F183. D134 was recorded first. The AIFS result is written up; the range test's scoring script passed its gate and an independent check and is frozen; stage E's six claim airports are drawn; the second AIFS pull's script passed its test chunk. No model was fitted, no `--score` was run, and nothing valid after 2026-07-31T23:00Z was read or scored. Full output: `notes/session-139-output.txt`. Python 3.12.2, numpy 2.5.2.**

- **F183.1 Documents (D134.8).** SPEC sections 1, 6 and new 10.7; RESULTS (new 7.6, sections 10 to 12) and README, with the ECMWF credit; D133.7's rules in `docs/PROJECT-INSTRUCTIONS.md` and `CLAUDE.md`. SPEC 3.4's span is unchanged (2,050 bytes, the same SHA-256) and now sits at lines 259 to 290.
- **F183.2 The range test's script (D129.9): `scripts/session139_range_score.py`,** SHA-256 `e87392b0bcadb6de1ad04d396aae248289f352c5e1ed1624a268181eaffeacc3`, held by `tests/test_frozen_scripts.py` (twelve scripts); not edited from here on. It scores the observations the live test's look saved, and has no network code. Its readings are in its docstring; none can change a verdict. `--score` has not been run.
- **F183.3 Its gate: PASS.** (a) Session 133's `winner_coverage.csv`: 24 rows, 384 of 384 cells equal, the file byte-equal. (b) The whole path on synthetic logs against a direct computation: 24 rows, 168 of 168 cells equal at full precision. The figures in `data/processed/session139_gate/` are a code check, never a result: the ranges were built from these same errors.
- **F183.4 The independent check: agrees.** A fresh agent, given D128.5, D129.2, D129.3, D129.5 and the input paths, reports that it opened no script of this repo. At 24 of 24 cells n is equal, and coverage and interval score, for the range and the reference, agree within 1.8e-15 (limit 1e-9). It computed no bootstrap interval and no verdict; gate (a) covers the interval.
- **F183.5 Stage E's claim airports (D134.5): EHAM, KMIA, KSEA, OEJN, WSSS, SAEZ.** `scripts/session139_stage_e_draw.py`; `random.Random(20261226)`, run once. Pool 30, eligible 27: Europe 7, North America 7, Asia 12, South 1. Left out: FACT (usable days 85.38 % of the window), RCSS (69.04 % and 56.44 %), OPKC (8 of 184 cells below 1,200 rows, smallest 1,096). Smallest cell at the six drawn: EHAM 1,580, KMIA 1,586, KSEA 1,587, OEJN 1,588, WSSS 1,587, SAEZ 1,581. None is among the 18 airports already used for AIFS. Only counts were read.
- **F183.6 The second AIFS pull's script (D134.6): `scripts/session139_aifs_pull.py`,** SHA-256 `ef2919e4e9a993f19db99636f1a50d35f434a5654497ab53c1dab22c28335393`. 32 airports (the 31, and EGLC). The first pull's plans hold exactly its 170,564 messages, each once, in 521 days. Test chunk (2025-03-01 and 2026-05-12): 8 cycles, 656 messages, 0 gaps, 20,992 rows; all 656 SHA-256 and all 656 EGLC rows equal the first pull's; both grid geometries met. PASS.
- **F183.7 The owner's command,** from MLwx at session 139's commit: `caffeinate -i .venv/bin/python scripts/session139_aifs_pull.py --pull --workers 4 --outdir ../MLwx-aifs-pull2`. Run it again until it says "failed chunks none" (finished days are skipped), then `.venv/bin/python scripts/session139_aifs_pull.py --verify --outdir ../MLwx-aifs-pull2`, which must say PASS.
- **F183.8 Its cost.** At least 122.5 GB of transfer and about 0.26 GB on disk. About 11 h at the rate of the first pull's third run (91,512 messages in 21,480 s, planning included). Much longer when throttled: the test chunk's two successful attempts ran at 1.7 messages a second, which is about 28 h, and its failed attempts and waits made 2,340 s in all, with 1.17 GB fetched for 0.47 GB kept.
- **F183.9 Readings for the owner.** (1) South had one eligible airport, SAEZ, so nothing was drawn there by chance. (2) Some hourly reference rows lie exactly on a range's end in decimals (8 to 30 per cell, the checker's count), so rounding decides them. This moves only the reference's coverage, by at most about 0.00005, which is descriptive; the range itself has no such row in any cell. (3) One test of the draw script's judging rule had a fault in the test itself and errored just before `--eligible` and `--draw` ran; the command chain did not stop on it. The test was corrected, the script was not changed and nothing was run twice; a separate count agrees at EHAM and OPKC. (4) README and RESULTS still say "All the data is from version 16" in their limitations, which is true of GFS only; the prompt did not list that line. (5) SPEC 6's closing note says a stage gets a section when the owner opens it; stage E is open and gets its section at its lock (D134). (6) The citation test fails from Step 1 until this entry, on D134's forward citation of F183, as in earlier sessions.
- **F183.10 Not done.** No stage E score, screen or lock; no full pull; MLwx-live not cloned or opened; ANALYSIS.md, `src/`, `deploy/` and every existing script untouched; no commit.

---

## 2026-12-27: Session 139b decision: the second AIFS pull's source and saving (owner, planning chat)

**D135. Owner decisions, planning chat (after session 139's commit): the second AIFS pull is to be fetched from Google's copy of ECMWF's open data first, with AWS as the fallback, and saved message by message; its acceptance is unchanged.** Written at the start of session 139b, before any other edit. No value has been scored.

- **D135.1 The state of the pull (D134.6).** Started by the owner on 2026-12-26 at 19:28 UTC with session 139's script. At 11:07 UTC on 2026-12-27, 59 of 521 days were done, with no gaps; other days had failed three times on HTTP 503 (ECMWF's AWS bucket throttling) and were passed over. A day is lost whole when one message fails, so much of the transfer was repeated.
- **D135.2 The test of the other source.** ECMWF lists Google Cloud among the mirrors of its open data. On 2026-12-27 the owner fetched 194 messages, every eighth of the first pull's on 2025-03-01, 2025-05-04, 2025-10-15, 2026-05-12 and 2026-07-30, from `storage.googleapis.com/ecmwf-open-data` by the first pull's paths and byte ranges, at 4 workers, while the AWS pull was running. All 194 had the first pull's SHA-256, none failed, at 3.2 messages a second. The planning chat found one gap in that copy: 2025-02-26 00z has no GRIB file there.
- **D135.3 The ruling (amends D134.6 on the source and the saving only).** A new script fetches each message from Google first and from AWS if Google fails, keeps a message only if its SHA-256 equals the first pull's, and saves each message as it arrives, so that a refused message costs only itself. Session 139's script is not edited (D116.10).
- **D135.4 Acceptance: unchanged.** The pull is accepted only if session 139's `--verify` says PASS on the whole folder: all 2,084 cycles, every message's SHA-256 and every EGLC value equal to the first pull's. Days already finished are kept.
- **D135.5 Next.** After session 139b's commit the owner stops the running pull and starts the new script on the same folder. The session order of D134.9 is otherwise unchanged.
- **D135.6 Live index.** Removed: none. Added: D135 and F184 (F184 when it is written). After session 139b: D93, D103, D105, D118, D132, D134, D135, F183, F184.

---

## 2026-12-27: Session 139b finding: the faster second AIFS pull's script

**F184. D135 was recorded first. A new script takes each message from Google first and from AWS if Google fails, and saves each as it arrives; its test days pass session 139's `--verify --partial`. No value was scored and no model fitted. Full output: `notes/session-139b-output.txt`.**

- **F184.1 The script:** `scripts/session139b_aifs_pull.py`, SHA-256 `f69e1e6077c86558f6e8a7e10a8a1e8f3b6b7645e3da4e554a3982617c72e791`. Session 139's script is imported unchanged. New tests: `tests/test_session139b_pull.py`, 12, offline; the suite runs 574, 1 skipped.
- **F184.2 Test days,** in a folder under `$TMPDIR`: 12 cycles, 984 messages, 0 gaps, 31,488 rows; VERIFY PASS, all 984 SHA-256 and EGLC rows equal the first pull's. All three were run while the owner's AWS pull was also running.
- **F184.3 2025-10-15, 4 workers:** Google 328, AWS 0. Killed after 103 messages and started again: the other 225 were fetched, in 53 s (4.2 a second).
- **F184.4 2026-05-12, 8 workers:** Google 328, AWS 0, in 61 s (5.4 a second).
- **F184.5 2025-02-26, 8 workers:** Google 0, AWS 328. AWS answered 503 five times running for 3 messages; 325 were saved and the second attempt, after the 300 s wait, fetched only those 3. About 1.1 a second in the first attempt, 0.45 over the whole day.
- **F184.6 The owner's command,** only after the running pull is stopped with Ctrl+C: `caffeinate -i .venv/bin/python scripts/session139b_aifs_pull.py --pull --workers 8 --outdir ../MLwx-aifs-pull2`. Run it again until it says "failed chunks none", then session 139's `--verify` on the same folder (D135.4).
- **F184.7 Time for the rest.** 59 of 521 days were finished when checked, so about 151,000 messages (about 109 GB) are left: about 8 h at 5.4 a second. Longer for any day Google lacks, and if the rate differs from a one-day test's.
- **F184.8 Readings for the owner.** (1) A message that neither source has fails the day, where session 139's script would write a gap and finish it: every planned message is in the first pull, so a gap could never pass `--verify`. (2) Google's copy lacks all four cycles of 2025-02-26 at the steps asked (0 and 6 h, HTTP 404), not only 00z as D135.2 says. The owner's folder has that day finished already. (3) The finished-day count was 59, the same as D135.1's at 11:07 UTC, when checked after 11:31 UTC. This session's AWS requests (mostly 2025-02-26) share the bucket and may have added to the throttling.
- **F184.9 Not done.** No full pull; `../MLwx-aifs-pull2` not written and the owner's process not touched; other days Google may lack are not looked for; no stage E work; no commit.
