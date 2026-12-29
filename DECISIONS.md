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
- D138: F186 accepted, two other hourly fills, learned weights against the plain average, and what follows stage E.
- F187: session 142's finding (the straight line and the plain average both stay; intervals for the margins over the AIFS curve; nothing in it is a claim).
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

## 2026-12-28: Session 142 decision: F186 accepted, two other hourly fills, learned weights against the plain average, and what follows stage E (owner, planning chat)

**D138. Owner decisions, planning chat (after session 141's commit): F186 accepted; two other ways to fill the hours between the 6-hourly steps, chosen on the development airports; the comparison of the plain average (A) and learned weights (B) at the six claim airports (D137.4) and what it decides; intervals for the blend's margins over the AIFS curve; what follows stage E; and Live index changes.** Written at the start of session 142, before any other edit and before any of these scores. All of it is on spent data: build choices and descriptions, never results (SPEC 2.5). No verdict of F186 changes, and no value valid on or after 2026-08-01 has been read or scored.

- **D138.1 F186 accepted,** with its readings (F186.9).
- **D138.2 What the planning chat had seen when these rules were written.** Session 140's committed development figures: A's MAE is 17.6 % below the GFS curve's at the 6-hourly leads and 10.4 % below it between them, and B's gain over A is 1.77 % at those leads and 0.09 % between them (from `screen_descriptive.csv`, headline of six). F186.4's figures for A at the claim airports. No score of S or W anywhere, and none of B at a claim airport.
- **D138.3 The hours between the steps (owner, 2026-12-28).** The 6-hourly blend is A throughout, so all fills are equal at leads 6, 12, ..., 48. x(a) is A's shift at step a (D136.4(a)).
  (a) **L, the straight line,** D136.4(b), is the method to beat.
  (b) **S, a smooth curve.** Between steps a and b = a + 6, with t = (n - a) / 6, the shift is (2t^3 - 3t^2 + 1) x(a) + (t^3 - 2t^2 + t) m(a) + (3t^2 - 2t^3) x(b) + (t^3 - t^2) m(b). The slope at a step is half the difference between the steps either side: m(a) = (x(b) - x(a - 6)) / 2 and m(b) = (x(b + 6) - x(a)) / 2. Where the outer step has no shift, or there is none (before 6, after 48), that slope is x(b) - x(a). At leads 3 to 5 it is lead 6's shift. So S has a value exactly where L has one.
  (c) **W, learned neighbour weights.** Between steps, the shift is u x(a) + v x(b), one pair per airport and lead, the four cycle hours together, starting at the straight line's u0 = 1 - t and v0 = t. For the forecast from cycle c, the past errors are all rows of that airport and lead, from cycle 2025-08-01T00 on, whose valid time is before c and which have an observation, a GFS curve value and both shifts. With r = observation - GFS curve - (u0 x(a) + v0 x(b)), k their number and g = 1 + 120 / k, the changes p and q solve g S11 p + S12 q = R1 and S12 p + g S22 q = R2, where S11, S12 and S22 are the sums of x(a)x(a), x(a)x(b) and x(b)x(b), and R1 and R2 those of r x(a) and r x(b). Then u = u0 + p and v = v0 + q. If k, S11 or S22 is 0, p and q are 0. At leads 3 to 5 there is one weight, on lead 6's shift, starting at 1: p = R1 / (g S11). The 120 is D136.5(b)'s, 30 days of 4 cycles. No weight is clipped.
  (d) **The choice,** by D89.6 on D136.6's hourly set at the six development airports: S against L; then W against whichever is left. The one left at the end is the fill the live blend's design starts from. No other fill is tried.
  (e) Descriptive, deciding nothing: the MAE between the steps, at leads 3 to 5, and at leads 3 to 24 and 25 to 48; the daily maximum of each (D98.10), against L's; W's weights by lead. If S or W is chosen, and only then, it is scored against L at the six claim airports too, hourly and daily maximum: a description that cannot undo the choice. The claim (F186) is about L only, so a live tool using another fill would not carry it.
- **D138.4 A against B at the six claim airports (D137.4; owner, 2026-12-28).**
  (a) Both use L between the steps, so A is the blend of F186. B is D136.5(b) unchanged, computed from the look's saved curves. No model is fitted.
  (b) Reported per airport: the MAE of each, the difference and its interval, on the hourly rows and the days of F186's main verdicts (observation, raw GFS, the GFS curve, A and B all present) and on the 6-hourly rows (observation and both curves present); and B's weights by lead.
  (c) What it decides: D89.6 is applied to B against A on the hourly rows, with these six airports in place of the development ones. If B fails, learned weights are dropped and the live blend uses A. If B passes, the owner rules at the live blend's design. B is never adopted by this rule alone.
- **D138.5 Intervals for the blend's six margins over the AIFS curve (F186.9(2)).** For D136.10(c)'s rows, the margin and the difference in degrees C with an interval each. The verdicts stand at 4 of 6 whatever the intervals show, and no write-up counts them in another way.
- **D138.6 The intervals.** 95 %, by a moving-block bootstrap: blocks of 14 consecutive dates, 10,000 resamples, over the 365 dates 2025-08-01 to 2026-07-31. An hourly or 6-hourly row belongs to its cycle's UTC date, a daily maximum to its local date; a date with no row counts nothing. Each resample joins 27 blocks, their first dates drawn evenly from the 352 possible ones, and keeps the first 365 dates. Each interval starts a fresh `numpy.random.default_rng(142)` and draws all first dates at once, as a 10,000 by 27 array. For each resample the two MAEs are taken over its rows; the ends are the 2.5 and 97.5 percentiles (numpy's default) of the difference and of the percent margin. The headline of a D89.6 comparison gets one too, with the same dates at all six airports. They describe luck within one year, not change between years, and decide nothing.
- **D138.7 No independent agent.** The session feeds no claim (D133.7(e)). Its two gates reproduce the saved figures exactly, and the planning chat recomputes the new ones at the review.
- **D138.8 What follows stage E (owner, 2026-12-28).** Session 143 opens the live blend.
  (a) It is a second output of the live tool, logged separately and shown beside today's curve. The logged `corrected` value does not change, so the live test (D105.5) and the range test (D129.5) go on untouched.
  (b) Stage F's rules for refits and for version changes, for GFS and AIFS, are settled in the same design: the claimed method refits AIFS monthly, while the live tool does not retrain (D103.5).
  (c) A test of the live blend on 2026-27 is pre-registered in that work. By SPEC 2.5 this must be committed before any 2026-27 value is scored in any test. If another test's look falls due first, the owner rules.
  (d) Then stage H's named candidate (D131.11). A GFS v17 Service Change Notice goes ahead of all of it.
- **D138.9 Live index.** Removed (archived): D134, D136 and D137 (stage E's rulings, lock and look; the look is spent and SPEC 11 restates them; D134.7's range test readings stay binding from the archive and are held in the frozen script) and F186 (accepted; SPEC 11.7). Added: D138 and F187 (F187 when it is written). After session 142: D93, D103, D105, D118, D138, F187.

---

## 2026-12-28: Session 142 finding: two other hourly fills not adopted, and learned weights dropped

**F187. Nothing in this entry is a claim, and F186's verdicts stand. Everything is on spent data: build choices and descriptions (SPEC 2.5). D138 was recorded first. The straight line (L) stays as the way to fill the hours between the 6-hourly steps: neither the smooth curve (S) nor the learned neighbour weights (W) passes D89.6 at the development airports. Learned weights (B) fail D89.6 against the plain average (A) at the six claim airports, so they are dropped and the live blend uses A (D138.4(c)). Both modes of `scripts/session142_fill_and_weights.py` were run once, in order, offline; no model was fitted. Full output: `notes/session-142-output.txt`. Python 3.12.2, numpy 2.5.2.**

- **F187.1 The gates: both PASS, before any new score.** Development: B's weights, 6-hourly and hourly values, and the straight line, recomputed from the saved curves, equal the saved ones at every row; the MAEs of A and B equal `screen_scores.csv`'s, unrounded, on 400,532 hourly and 69,608 6-hourly rows, and A's on the daily maximum. Claim airports: the straight line equals the saved `shift` and `blend` at every row; the blend's n and MAE equal `look_bar.csv`'s at 18 of 18; the daily maxima equal `look_days.csv`'s.
- **F187.2 The choice of fill (D138.3(d)), hourly set, six development airports.** Headlines are part of D89.6's rule, nothing else.
  (1) S against L: 0.9477 against 0.9481, 0.04 % lower (95 % interval -0.005 to +0.091): part (a) fails; 4 of 6 airports; 2 of 3 folds. Not adopted.
  (2) W against L: 0.9446 against 0.9481, 0.37 % lower (+0.118 to +0.675): part (a) fails; 3 of 6 airports: part (b) fails; 3 of 3 folds. Not adopted.
  **The fill the live blend's design starts from: L.** So S and W were not scored at any claim airport (D138.3(e)).
- **F187.3 The fills per airport, development airports.** MAE in degrees C; margins over L in percent, above zero when the other fill is better, with 95 % intervals (D138.6).

| Airport | Hourly MAE: L, S, W | S over L, % | W over L, % | Daily maximum MAE: L, S, W | S over L, % | W over L, % |
|---|---|---|---|---|---|---|
| EGLC | 0.7604, 0.7602, 0.7593 | +0.026 [-0.120, +0.177] | +0.145 [-0.060, +0.399] | 0.8123, 0.8106, 0.8124 | +0.204 [-0.602, +1.090] | -0.013 [-0.745, +0.798] |
| LFPG | 0.8071, 0.8063, 0.8056 | +0.097 [-0.028, +0.221] | +0.182 [-0.367, +0.685] | 0.7715, 0.7690, 0.7727 | +0.331 [-0.579, +1.062] | -0.157 [-1.690, +1.168] |
| KDSM | 1.0806, 1.0765, 1.0573 | +0.373 [+0.273, +0.502] | +2.148 [+1.254, +3.222] | 1.0374, 1.0229, 0.9953 | +1.389 [+0.621, +2.251] | +4.054 [+1.294, +7.320] |
| YSDU | 1.0860, 1.0859, 1.0869 | +0.014 [-0.128, +0.127] | -0.076 [-0.332, +0.145] | 0.8045, 0.8057, 0.8062 | -0.137 [-1.376, +0.839] | -0.210 [-1.318, +0.810] |
| KRNO | 1.0534, 1.0546, 1.0568 | -0.119 [-0.246, -0.003] | -0.323 [-0.681, -0.009] | 0.8174, 0.8239, 0.8132 | -0.792 [-1.648, -0.035] | +0.514 [-0.671, +1.787] |
| KSFO | 0.9012, 0.9027, 0.9015 | -0.163 [-0.300, -0.019] | -0.037 [-0.753, +0.793] | 1.1165, 1.1113, 1.0995 | +0.464 [+0.003, +0.918] | +1.527 [+0.255, +2.893] |

- **F187.4 The fills by lead, descriptive (D138.3(e)).** MAE at leads 7 to 47 that are not steps, L, S, W: EGLC 0.7780, 0.7778, 0.7775; LFPG 0.8252, 0.8242, 0.8235; KDSM 1.1104, 1.1051, 1.0802; YSDU 1.1080, 1.1078, 1.1094; KRNO 1.0741, 1.0758, 1.0798; KSFO 0.9189, 0.9208, 0.9203. At leads 3 to 5, where S equals L, L then W: EGLC 0.6697, 0.6590; LFPG 0.7302, 0.7276; KDSM 0.9053, 0.9018; YSDU 1.0606, 1.0567; KRNO 0.9793, 0.9658; KSFO 0.7897, 0.7774. Leads 3 to 24 and 25 to 48, folds, and W's weights by lead are in `dev_scores.csv`.
- **F187.5 A against B at the six claim airports (D138.4(b)).** MAE in degrees C, and A minus B with its 95 % interval, above zero when B is better. The rows and days are F186.2's.

| Airport | Hourly: A, B; A minus B | Daily maximum: A, B; A minus B | 6-hourly steps: A, B; A minus B |
|---|---|---|---|
| EHAM | 0.8201, 0.8190; +0.0012 [-0.0024, +0.0058] | 0.6901, 0.6833; +0.0068 [-0.0026, +0.0175] | 0.7826, 0.7785; +0.0040 [-0.0010, +0.0099] |
| KMIA | 0.7745, 0.7746; -0.0001 [-0.0097, +0.0094] | 0.7851, 0.7794; +0.0058 [-0.0298, +0.0397] | 0.7412, 0.7293; +0.0119 [+0.0005, +0.0239] |
| KSEA | 0.8799, 0.8805; -0.0006 [-0.0058, +0.0040] | 0.8609, 0.8488; +0.0121 [+0.0018, +0.0254] | 0.8480, 0.8457; +0.0023 [-0.0046, +0.0090] |
| OEJN | 0.7505, 0.7531; -0.0026 [-0.0044, -0.0008] | 0.9664, 0.9697; -0.0033 [-0.0073, -0.0001] | 0.6948, 0.6961; -0.0013 [-0.0033, +0.0006] |
| WSSS | 0.8728, 0.8717; +0.0012 [-0.0052, +0.0073] | 0.8744, 0.8641; +0.0102 [-0.0151, +0.0334] | 0.8486, 0.8376; +0.0110 [+0.0032, +0.0188] |
| SAEZ | 1.2201, 1.2071; +0.0130 [+0.0068, +0.0210] | 0.9045, 0.8896; +0.0150 [-0.0079, +0.0460] | 1.1694, 1.1394; +0.0301 [+0.0201, +0.0423] |

- **F187.6 The rule (D138.4(c)): B fails.** D89.6 on the hourly rows of the six claim airports: 0.8843 against 0.8863, 0.23 % lower (-0.048 to +0.528): part (a) fails; 3 of 6 airports: part (b) fails; 3 of 3 folds: part (c) holds. These headlines are part of the rule only. Learned weights are dropped, and the live blend uses A. B's weight on AIFS, averaged over the year, is 0.51 to 0.82 over the 48 airport and lead pairs (`claim_scores.csv`).
- **F187.7 The blend's six margins over the AIFS curve, 6-hourly steps (D138.5), with 95 % intervals:** EHAM +4.922 [+1.999, +7.091] %, +0.0405 [+0.0167, +0.0579] C; KMIA -0.239 [-2.877, +2.490] %, -0.0018 [-0.0216, +0.0179] C; KSEA +6.023 [+2.093, +9.946] %, +0.0543 [+0.0183, +0.0943] C; OEJN +9.558 [+6.795, +12.453] %, +0.0734 [+0.0511, +0.0958] C; WSSS +0.402 [-1.606, +2.712] %, +0.0034 [-0.0137, +0.0227] C; SAEZ -0.606 [-2.945, +1.526] %, -0.0070 [-0.0334, +0.0183] C. The verdicts stand at 4 of 6.
- **F187.8 Readings for the owner.** (1) The live blend's design starts from exactly the method F186 is about: the plain average with the straight line. (2) W's hourly margin is largest at KDSM (+2.148 %); at no other development airport is it above +0.2 %. W is lower than L at leads 3 to 5 at all six, a description that opens nothing. (3) At the claim airports B's hourly interval lies above zero at SAEZ, below zero at OEJN, and includes zero at the other four. At the 6-hourly steps B is lower at 5 of 6, with the interval above zero at KMIA, WSSS and SAEZ; D138.4(c) judges it on the hourly rows. (4) Of the six margins over the AIFS curve, the interval lies above zero at EHAM, KSEA and OEJN, and includes zero at KMIA, WSSS and SAEZ: both failures and the narrow pass. (5) The intervals describe luck within one year, not change between years (D138.6). (6) D138.3(e)'s "between the steps" is read as leads 7 to 47, apart from leads 3 to 5; `dev_scores.csv` also has all non-step leads together, as session 140 cut them. (7) The citation test fails from Step 1 until this entry, as expected.
- **F187.9 SHA-256.** In `data/processed/session142_stage_e/`: `dev_scores.csv` `7f2197ea939e8feb7302c35158bd569e8c28983122239c542df4a38984273c2e`; `dev_intervals.csv` `3d00881018c1d3a822a6590792658497b7f6937f1e55dc6ec96351147a28aec0`; `dev_choice.txt` `2281dea52953159fbbe2f481dec20e91b7c042393407f4a06f26af0168e02b56`; `dev.meta.txt` `fe1c1ea9948972527fbb5a7718b0bb60a10a7b603a3f6516c219ad472a908777`; `claim_scores.csv` `ef472b0c991c73d39c001a4d0b7d3f7652e2db83fe3145eee1b2e582f23eddec`; `claim_intervals.csv` `25de833bddc13e2dc77c1a2bf73a8188bb5827333026add08492db39c4b91025`; `claim_summary.txt` `9f3baf753a854166047f95fa36777c7377c3b4a3f0e99a9b87973fe3ea9fd99f`; `claim.meta.txt` `22f0ea473dfd1830a41ff1c2041daad11fadbcba819df29527b3a5ffb66f943f`. `scripts/session142_fill_and_weights.py` `6990ae8695bfe54e4196965a57f8f5ef0376b960cf53a5226d6dace264c721dd`.
- **F187.10 Not done.** No other fill or weight tried, nothing tuned after a score; no score of S or W at a claim airport; no mode of any session 140 script run, and the look not run again; no diagnosis; no change to the live tool, ANALYSIS.md, `src/`, `deploy/` or any existing script or test; nothing valid after 2026-07-31T23:00Z read or scored; no network call; no commit.
