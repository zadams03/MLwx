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
- D134: F182 accepted, stage E opened with its rulings, its claim airports and second AIFS pull, the range test's open readings, and the next sessions.
- D136: F183 and F184 accepted, the second AIFS pull accepted, and stage E's screen, lock and claim fixed before any blend is scored.
- D137: F185 accepted, the rules for stage E's look and its checker, the plain average kept over learned weights, and the next session.
- F186: session 141's finding (stage E's look at the six claim airports, run once: hourly curve 6 of 6, daily maximum 6 of 6, 6-hourly steps 4 of 6).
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

## 2026-12-28: Session 140 decision: F183 and F184 accepted, the second AIFS pull accepted, and stage E's screen, lock and claim fixed before any blend is scored (owner, planning chat)

**D136. Owner decisions, planning chat (after session 139b's commit): F183 and F184 accepted; the second AIFS pull accepted; stage E's two curves, three ways to combine them, and the rules that choose one; the lock, the look, the bar and the expectation; the checks before the look; the caveats; two small fixes; the next session; and Live index changes.** Written at the start of session 140, before any other edit. No blend has been computed or scored, no AIFS value has been read at the six claim airports except by the pull's own checks, and no value valid on or after 2026-08-01 has been scored.

- **D136.1 F183 and F184 accepted,** with their readings (F183.9, F184.8). F183.9(4) is ruled in D136.14.
- **D136.2 The second AIFS pull is accepted (D134.6, D135.4).** Session 139's `--verify` on `../MLwx-aifs-pull2`, run by the owner (2026-12-27T23:34:31Z), said VERIFY PASS: 521 days; 2,084 of 2,084 cycles; 170,564 messages planned and kept; 0 message gaps and 0 value gaps; 5,458,048 rows; 122,514,142,183 bytes of messages, equal to the first pull's (D131.2). Against the first pull: 170,564 message SHA-256 and 170,564 EGLC rows compared, 0 failures. 59 days came from session 139's script (AWS) and 462 from session 139b's (151,212 messages, all from Google; 40,153 s). The folder is read only from now on. `--verify` writes `verify.txt` there, so it is not run again: session 141 checks the pull by the hashes of D136.12(c), which is what D134.9's "the pull checked" now means.
- **D136.3 The two curves.** Test rows are cycles 2025-08-01T00 to 2026-07-31T18, nothing valid after 2026-07-31T23:00Z.
  (a) The GFS curve: SPEC 9.3's method at leads 3 to 48. Its models are trained once, on complete-case rows valid before 2025-08-01T00:00, and frozen (owner, 2026-12-28); every tracker starts at b = 0 at 2025-08-01T00:00. At the development airports this is D89.3's 2025-26 fold.
  (b) The AIFS curve: D132.3(a) to (d) unchanged (monthly refits), at leads 6 to 48 every 6 hours.
  (c) Both are computed on every row with complete features, with or without an observation (D98.7). A row with no observation is never scored and never updates a tracker or a weight.
- **D136.4 From a 6-hourly blend to the hourly blend (D134.3(b)).**
  (a) At each lead n of 6, 12, ..., 48 where the 6-hourly blend and the GFS curve both have a value, the shift is the blend minus the GFS curve. No observation is needed.
  (b) At a lead between two of these the shift is linear in lead between them; at leads 3, 4 and 5 it is lead 6's. The hourly blend is the GFS curve plus the shift.
  (c) A shift needs both of its steps. If one is missing, the hours that depend on it have no blend value: they are dropped for every method compared, and counted, never filled. From cycle 2026-07-30 00z the last hours have no later step on or before 2026-07-31T23:00Z: 38 hourly rows per airport (planning-chat count, from dates only).
- **D136.5 The three ways to combine (D134.3(a); owner, 2026-12-28).** G is the GFS curve, F the AIFS curve, at the same cycle and 6-hourly lead.
  (a) **A, the plain average:** (G + F) / 2.
  (b) **B, learned weights:** G + w (F - G), one w per airport and lead, the four cycle hours together. For the forecast from cycle c, the past errors are all rows of that airport and lead, from cycle 2025-08-01T00 on, whose valid time is before c and which have G, F and an observation. With d = F - G and e = observation - G, w_past = sum(e d) / sum(d d) over them, equally weighted, then held within 0 and 1; if there are none, or sum(d d) is 0, w_past is one half. With k the number of past errors, w = (120 x 0.5 + k x w_past) / (120 + k): it starts at half and half, and that start counts as 30 days of 4 cycles.
  (c) **C, raw AIFS as extra inputs to the GFS model:** at the 6-hourly leads, one LightGBM model per airport, cycle hour and lead, refit at the start of each month 2025-08 to 2026-07 on all GFS complete-case rows valid before the month's first day, from 2021-03-24 on, predicting the rows whose cycle is in the month. Inputs: GFS's nine columns (SPEC 8.8 G15), then seven from AIFS at the same cycle and lead: AIFS temperature minus GFS temperature (each as stored; the difference rounded to 3 decimals), `cloud_cover`, `wind_speed_10m`, `dewpoint_depression_t2m_floored`, `lapse_rate_t2_t850`, `dswrf_6h_wm2` and `pressure_tendency_6h_hpa` (D131.4). Where there is no AIFS row (every cycle before 2025-02-26), the seven are marked missing (NaN), never filled; the row is kept. Target, settings and row order as SPEC 8.8 G14, G17, G19 and G20. A test row needs all 16 inputs. Its own drift correction, as D132.3(d). C's curve stands as the 6-hourly blend in D136.4.
  (d) Descriptive only, used by no rule: C's refits and drift correction without the seven AIFS inputs, which shows how much of C's gain comes from newer data.
- **D136.6 The screen's rows and metric.** Six development airports. **The hourly set:** test rows at leads 3 to 48 with an observation, where raw GFS, G and the hourly blends of A, B and C all have a value. **The 6-hourly set:** test rows at leads 6 to 48 every 6 hours with an observation, where G, F, A, B and C all have a value. MAE per airport pooled over each set; headline, the unweighted mean of six; folds, D131.7's three, by the cycle's month; decisions by D89.6.
- **D136.7 The choice (owner, 2026-12-28).** "X beats both curves" means X beats G on the hourly set and beats F on the 6-hourly set, each by all three parts of D89.6.
  (1) If A beats both curves, A is the method to beat. If not, there is none yet.
  (2) B. If there is a method to beat, B replaces it if B beats it by D89.6 on the hourly set. If there is none, B becomes it if B beats both curves.
  (3) C, by the same rule as B, against whatever (1) and (2) left.
  The method left at the end is chosen. If there is none, stage E is not locked, no look script is written, the claim airports stay unspent, and the owner rules at the review. No other method is tried in this session.
- **D136.8 The daily maximum in the screen (owner, 2026-12-28).** It does not choose the method. The chosen blend's daily maximum, read off its hourly curve by D98.10(a) to (e), is compared by D89.6 with the GFS curve's, on the days with a usable observed maximum where raw GFS, the GFS curve and the blend all have a maximum; a day belongs to the fold of its cycle. If it passes, the daily maximum is in the claim. If it fails, the claim covers the hourly curve only and the daily maximum is described: in that case only, this narrows D134.3(d).
- **D136.9 The lock.** If a method is chosen, stage E is locked on it at session 140's commit: D136.3 to D136.5 (the chosen method only), and D136.10 to D136.12. Nothing in them changes after any claim airport's table is built. F185 records which method, and whether the daily maximum is in the claim.
- **D136.10 The look and its bar.** One look, in session 141, run once, at EHAM, KMIA, KSEA, OEJN, WSSS and SAEZ (D134.5), on D136.3's test rows. GFS tables: the `onboard_*` files recorded in `session111_new_tables.csv`. Per airport, at full precision; strictly lower passes, a tie fails, and a part with no rows fails as "no rows" (D79.2, D101.1(3)).
  (a) **Main verdict, hourly curve:** the blend's MAE at leads 3 to 48 is lower than raw GFS's and than the GFS curve's, on the rows with an observation where the blend, the GFS curve and raw GFS all have a value, and lower than persistence's (D100.5's hourly rule) on those of them where persistence has a value. PASS needs all three parts.
  (b) **Main verdict, daily maximum** (only if D136.8 put it in the claim): the same three parts on D98.10's days, with D100.5's daily persistence.
  (c) **Second verdict, 6-hourly steps:** the blend's MAE at leads 6 to 48 every 6 hours is lower than the AIFS curve's, on the rows with an observation where both have a value.
  (d) The claim, one sentence each: "the blend beats raw GFS, persistence and the corrected GFS curve at N of 6 new airports, hourly curve, 2025-08-01 to 2026-07-31"; the same for the daily maximum; "it beats the corrected AIFS curve at N of 6, at 6-hourly steps". Counted separately, never averaged across airports. The write-up leads each with its smallest margin (D79.1; margins as D132.5).
  (e) Descriptive, never part of the bar: mean errors; by lead band, cycle hour, fold and AIFS version label; 6-hourly leads against the hours between them; the learned weights if used; the daily maximum if it is not in the claim; rows and days counted and dropped by reason. No other way of combining is scored at the claim airports.
  (f) D133.3 and D133.4 hold: if the look stops, nothing is fixed or rerun without an owner's entry, and after a score is printed nothing changes.
- **D136.11 The expectation (owner, 2026-12-28), fixed by rule before the screen.** For each verdict separately, the look's own bar is run at the six development airports (D136.12(b)). If the verdict passes at 6 of 6 there, the expectation is 6 of 6 claim airports. Otherwise it is at least 4 of 6. The resulting numbers are recorded in F185, SPEC and the look script. The write-up says whether each was met.
- **D136.12 Checks before the look.**
  (a) The claim tables' builder reproduces session 136's six development tables from the first pull, and its EGLC table from the second pull, byte for byte.
  (b) The look's whole path at the development airports gives the screen's MAEs for the chosen method exactly.
  (c) Session 140 records the SHA-256 of every claim airport input, read as bytes only, in `data/processed/session140_stage_e/claim_inputs.csv`. In session 141 the builder checks each before building.
  (d) An independent checker, written by a fresh agent from this entry's text, is proved on the development airports in session 140 and run on the look's output in session 141. It fits no model.
  (e) `--build-claim` and `--look` refuse without their flags for session 141; if either script is not committed and unchanged against the value `tests/test_frozen_scripts.py` holds; on any airport other than the six; if any input's or table's SHA-256 differs from the record (the tables' is the builder's own meta file); and if their output already exists.
  (f) Session 141 first builds the claim tables, printing only counts for rows valid on or after 2025-08-01, then runs D132.9(c)'s pipeline check on rows valid before it, then the look.
- **D136.13 Caveats carried with any result.** One year, one look, six airports. The GFS models are frozen at 2025-08-01 while the AIFS models are refit monthly, so some of the blend's gain may come from newer data. The first AIFS refits train on about 155 rows per model. AIFS v2 covers only 2026-05-12 to 2026-07-31. The shift between 6-hourly steps is interpolated. AIFS reaches the archive about 1.5 hours after GFS, so a live blend would be issued later than today's curve (D134.4). OEJN and WSSS have sea in their grid box. The claim airports' observations to 2026-07-31 were used to fit the live GFS models (never scored). The build choices were made on six other airports. Planning these rules, the planning chat had seen the two curves' committed development scores (F147, F180) and no blend's: at the shared leads in 2025-26 their headlines are 1.0815 for GFS and 0.9293 for AIFS.
- **D136.14 Two fixes (F183.9(4)).** README's and RESULTS' limitations say "All the GFS data is from version 16". `src/mlwx/ranges.py`, which the frozen range script imports, is pinned by a test until that script's looks are done.
- **D136.15 Next session.** 141: D136.12(f), the look, the independent checker and the finding. Opus. If nothing is chosen, the owner rules first (D136.7). A GFS v17 Service Change Notice goes ahead of it.
- **D136.16 Live index.** Removed (archived): D135, F183 and F184 (accepted; what is still needed is in STATUS and here). Added: D136 and F185 (F185 when it is written). After session 140: D93, D103, D105, D118, D132, D134, D136, F185.

---

## 2026-12-28: Session 141 decision: F185 accepted, the plain average kept, and stage E's look and its rules (owner, planning chat)

**D137. Owner decisions, planning chat (after session 140's commit): F185 accepted; what happens if the look and the checker differ on a row with incomplete GFS features; the counts expected; the plain average kept over learned weights, and a later comparison of the two; the next session; and Live index changes.** Written at the start of session 141, before any other edit, before any claim airport table is built and before the look. No claim airport row valid on or after 2025-08-01 has been scored by this work, and no value valid on or after 2026-08-01 has been read or scored.

- **D137.1 F185 accepted,** with its readings (F185.10). One note: `gate.meta.txt` names an earlier version of the look script (SHA-256 `e2dc9da9...`). The frozen version (`e4a55819...`) was run again on the gate and gave the same bytes in all 10 files (session 140's output, Step 10), so the gate stands for the frozen script. D136.10 to D136.13 govern the look, D133.3 what happens if anything stops, and D133.4 what stands once a score is printed. The checker is frozen too: if it crashes, it is not edited, and the session stops.
- **D137.2 F185.10(4) ruled: a test row with incomplete GFS features.** It is not expected: none of the 12 airports checked has such a row in 2025-26, and the claim airports' tables come from the same GFS pulls. If the checker does disagree, the session goes on only if all three hold: every disagreement it prints is in the column `shift`, as rows with a value on one side only; every one of those rows has no `gfs_curve` value in the look's predictions; and 42 of 42 bar rows and 18 of 18 verdicts agree. It is then recorded in F186 as this known difference. Any other disagreement stops the session before F186, and the owner rules.
- **D137.3 Checked by the planning chat before the look, by hashes and dates only (2026-12-28).** All 3,701 claim inputs have their recorded SHA-256. At each of the six airports the GFS tables hold exactly the 66,984 test rows at leads 3 to 48, no hour is absent from 2025-07-28 to 2026-07-31T23:00Z, and nothing is valid after it; AIFS has a temperature at 11,644 test rows and at 4,956 rows valid before 2025-08-01. So the look should show, per airport, 66,984 rows in the test year, 38 of them with no blend because of the end of the window (D136.4(c)), and 364 local days, 363 at SAEZ. One of those days has no blend maximum at EHAM and at OEJN, for the same reason. Missing observations lower the scored counts further.
- **D137.4 The plain average (A) is kept over learned weights (B) (owner, at session 140's review, 2026-12-28).** On the development airports' spent data B's hourly gain over A is 0.36 %, with a 95 % interval of -0.12 to +0.89, and all of it comes from KDSM: without KDSM, B is 0.30 % worse. At the 6-hourly steps alone B's gain is 1.77 %, +1.13 to +2.54. These are the planning chat's figures (two-week block bootstrap), also in `docs/commits/commit-140.txt`; they are build-choice figures, never results. **A later comparison:** after the look, in a later session with its own entry written before any of its scores, A and B are compared at the six claim airports too. It is descriptive: evidence for the live tool, never part of the claim, and it changes no verdict. The claim is about A only, so a live tool that used anything else would not carry it. It is not run in session 141, where D136.10(e) and D133.4 hold. An idea for the same session, not opened here: a better way than a straight line to fill the hours between the 6-hourly steps, since B's gain fades there.
- **D137.5 Next session.** 142: stage E's result folded into SPEC (11.7 and the stage E bullet), RESULTS and README; and, if the owner's rulings are collected beforehand, D137.4's comparison under its own entry. If session 141 stops, the owner rules first. A GFS v17 Service Change Notice goes ahead of it.
- **D137.6 Live index.** Removed (archived): D132 (stage D's lock; its look is spent, SPEC 10 restates it, and it stays binding from the archive) and F185 (accepted; its hashes are held in the tests and the look script). Added: D137 and F186 (F186 when it is written). After session 141: D93, D103, D105, D118, D134, D136, D137, F186.

---

## 2026-12-28: Session 141 finding: stage E's look at the six claim airports

**F186. Three verdicts, counted separately; nothing is averaged across airports. Hourly curve: smallest margin +5.883 % (+0.0469 degrees C), OEJN, against the GFS curve; the blend beats raw GFS, persistence and the corrected GFS curve at 6 of 6 new airports, hourly curve, 2025-08-01 to 2026-07-31. Daily maximum: smallest margin +5.355 % (+0.0547 degrees C), OEJN, against the GFS curve; the blend beats raw GFS, persistence and the corrected GFS curve at 6 of 6 new airports, daily maximum, 2025-08-01 to 2026-07-31. 6-hourly steps: smallest margin -0.606 % (-0.0070 degrees C), SAEZ, against the AIFS curve; it beats the corrected AIFS curve at 4 of 6, at 6-hourly steps. D137 was recorded first; the claim tables, the pipeline check, the look and the independent check were each run once, in that order, the scripts unchanged, and all finished without error. Full output: `notes/session-141-output.txt`, with `session-141-build.txt`, `session-141-pipeline.txt`, `session-141-look.txt` and `session-141-check.txt` beside it. Run 2026-12-28 13:57:33 to 13:59:19 UTC (tables to look), offline. Python 3.12.2, numpy 2.5.2, lightgbm 4.7.0.**

- **F186.1 Expectations (D136.11): all three met.** Hourly curve: 6 of 6 expected, 6 of 6 found. Daily maximum: 6 of 6 expected, 6 of 6 found. 6-hourly steps: at least 4 of 6 expected, 4 of 6 found.
- **F186.2 Verdicts and margins.** MAE in degrees C. Each reference cell gives its MAE; the margin in percent, 100 x (1 - MAE(blend) / MAE(reference)); and the difference in degrees C. Persistence is scored on its own rows: its n is given where it differs, and the blend's MAE on those rows is in `look_bar.csv`.

| Verdict | Airport | Result | n | Blend MAE | Raw GFS | GFS curve | Persistence | AIFS curve |
|---|---|---|---|---|---|---|---|---|
| hourly curve | EHAM | PASS | 66,777 | 0.8201 | 1.0447; +21.495; +0.2246 | 0.9083; +9.710; +0.0882 | 2.4748; +66.864; +1.6547; n 66,608 | - |
| hourly curve | KMIA | PASS | 66,805 | 0.7745 | 1.1155; +30.565; +0.3409 | 0.8542; +9.328; +0.0797 | 1.8581; +58.318; +1.0836; n 66,664 | - |
| hourly curve | KSEA | PASS | 66,823 | 0.8799 | 1.5897; +44.654; +0.7099 | 0.9748; +9.742; +0.0950 | 2.5401; +65.360; +1.6602; n 66,700 | - |
| hourly curve | OEJN | PASS | 66,930 | 0.7505 | 1.9334; +61.182; +1.1829 | 0.7974; +5.883; +0.0469 | 1.4630; +48.694; +0.7124; n 66,914 | - |
| hourly curve | WSSS | PASS | 66,938 | 0.8728 | 1.2446; +29.872; +0.3718 | 0.9407; +7.217; +0.0679 | 1.2314; +29.118; +0.3586; n 66,930 | - |
| hourly curve | SAEZ | PASS | 66,775 | 1.2201 | 1.7530; +30.403; +0.5330 | 1.3786; +11.502; +0.1586 | 3.5825; +65.959; +2.3630; n 66,604 | - |
| daily maximum | EHAM | PASS | 362 | 0.6901 | 0.9209; +25.064; +0.2308 | 0.7920; +12.869; +0.1019 | 2.6953; +74.534; +2.0089; n 361 | - |
| daily maximum | KMIA | PASS | 363 | 0.7851 | 0.8943; +12.208; +0.1092 | 0.8627; +8.987; +0.0775 | 1.8614; +57.722; +1.0744; n 362 | - |
| daily maximum | KSEA | PASS | 362 | 0.8609 | 1.5246; +43.533; +0.6637 | 1.0594; +18.734; +0.1985 | 3.2361; +73.373; +2.3744; n 360 | - |
| daily maximum | OEJN | PASS | 363 | 0.9664 | 4.0554; +76.169; +3.0889 | 1.0211; +5.355; +0.0547 | 2.0275; +52.335; +1.0611 | - |
| daily maximum | WSSS | PASS | 364 | 0.8744 | 2.0204; +56.723; +1.1460 | 1.0051; +13.005; +0.1307 | 1.1319; +22.750; +0.2575 | - |
| daily maximum | SAEZ | PASS | 362 | 0.9045 | 1.6436; +44.967; +0.7391 | 1.1485; +21.240; +0.2439 | 3.4515; +73.765; +2.5460; n 361 | - |
| 6-hourly steps | EHAM | PASS | 11,628 | 0.7826 | - | - | - | 0.8231; +4.922; +0.0405 |
| 6-hourly steps | KMIA | FAIL | 11,604 | 0.7412 | - | - | - | 0.7394; -0.239; -0.0018 |
| 6-hourly steps | KSEA | PASS | 11,628 | 0.8480 | - | - | - | 0.9023; +6.023; +0.0543 |
| 6-hourly steps | OEJN | PASS | 11,644 | 0.6948 | - | - | - | 0.7682; +9.558; +0.0734 |
| 6-hourly steps | WSSS | PASS | 11,644 | 0.8486 | - | - | - | 0.8521; +0.402; +0.0034 |
| 6-hourly steps | SAEZ | FAIL | 11,620 | 1.1694 | - | - | - | 1.1624; -0.606; -0.0070 |

- **F186.3 The independent check: PASS.** The frozen checker (`scripts/session140_independent_check.py --claim`), first run: 42 of 42 bar rows and 18 of 18 verdicts agree; the largest difference in any bar number is 4.6e-14 (limit 1e-9); all seven columns are equal on 66,984 rows at each airport, with no row that has a value on one side only. D137.2's exception was not needed. It fits no model, so it does not test the model fits (the gate does, F185.5).
- **F186.4 Descriptive, never part of the bar (D136.10(e)); no cause is claimed.** Mean error (observation minus forecast), the blend against the GFS curve. Hourly: EHAM -0.0424 against -0.0379; KMIA -0.0147 against -0.0146; KSEA +0.0034 against -0.0164; OEJN +0.0058 against +0.0499; WSSS +0.0024 against +0.0230; SAEZ -0.0094 against +0.0009. Daily maximum: EHAM +0.0759 against +0.0656; KMIA +0.4941 against +0.4785; KSEA +0.1237 against +0.0795; OEJN +0.4163 against +0.4291; WSSS +0.4659 against +0.4800; SAEZ +0.2255 against +0.1844. The blend's hourly MAE at the 6-hourly leads and between them: EHAM 0.7826 and 0.8281; KMIA 0.7412 and 0.7815; KSEA 0.8480 and 0.8866; OEJN 0.6948 and 0.7622; WSSS 0.8486 and 0.8779; SAEZ 1.1694 and 1.2307.
- **F186.5 Folds of the smallest margins and the failing parts, descriptive.** The blend's MAE against the reference's, for cycles 2025-08 to 2025-11, then 2025-12 to 2026-03, then 2026-04 to 2026-07. Hourly, OEJN, GFS curve: 0.7252 against 0.7886; 0.7069 against 0.7543; 0.8197 against 0.8494. Daily maximum, OEJN, GFS curve: 0.9994 against 1.1533; 0.8282 against 0.8227; 1.0723 against 1.0867. 6-hourly, SAEZ (fails), AIFS curve: 1.1294 against 1.1454; 1.2400 against 1.2367; 1.1393 against 1.1052. 6-hourly, KMIA (fails), AIFS curve: 0.8634 against 0.8608; 0.6638 against 0.6696; 0.6948 against 0.6863.
- **F186.6 Rows and days: as D137.3 expected.** Test rows: 66,984 at each airport. No blend because a step it needs is valid after the window: 38 at each airport; none for any other reason. No observation, never scored: EHAM 169, KMIA 141, KSEA 123, OEJN 16, WSSS 8, SAEZ 171. Of the scored rows, no persistence: EHAM 169, KMIA 141, KSEA 123, OEJN 16, WSSS 8, SAEZ 171. Local days in the test year: EHAM 364, KMIA 364, KSEA 364, OEJN 364, WSSS 364, SAEZ 363. Days left out before that count: cycle outside the test year, EHAM 1, KMIA 0, KSEA 0, OEJN 1, WSSS 1, SAEZ 1; last hour after 2026-07-31T23:00Z, EHAM 1, KMIA 1, KSEA 1, OEJN 1, WSSS 1, SAEZ 2. No blend maximum: EHAM 1, KMIA 0, KSEA 0, OEJN 1, WSSS 0, SAEZ 0. No usable observed maximum: EHAM 1, KMIA 1, KSEA 2, OEJN 0, WSSS 0, SAEZ 1. No persistence maximum: EHAM 1, KMIA 1, KSEA 2, OEJN 0, WSSS 0, SAEZ 1. No day lacks a raw GFS or GFS curve maximum. The claim tables: 16,636 rows per airport, 4,956 of them valid before 2025-08-01; no observation that differs from the GFS tables', no absent hour, no test row without a GFS row and no empty column.
- **F186.7 Caveats (D136.13).** One year, one look, six airports. The GFS models are frozen at 2025-08-01 while the AIFS models are refit monthly, so some of the blend's gain may come from newer data. The first AIFS refits train on about 155 rows per model. AIFS v2 covers only 2026-05-12 to 2026-07-31. The shift between 6-hourly steps is interpolated. AIFS reaches the archive about 1.5 hours after GFS, so a live blend would be issued later than today's curve (D134.4). OEJN and WSSS have sea in their grid box. The claim airports' observations to 2026-07-31 were used to fit the live GFS models (never scored). The build choices were made on six other airports. When the rules were planned, the two curves' committed development scores had been seen (F147, F180) and no blend's: at the shared leads in 2025-26 their headlines are 1.0815 for GFS and 0.9293 for AIFS.
- **F186.8 SHA-256** (all in `data/processed/session141_stage_e/`): `aifs_claim_EHAM.csv.gz` `0c676a32eee87ad13a222d53602c85ee4c781d9b8f3f5c25fc2cfffec3b4ff68`; `aifs_claim_KMIA.csv.gz` `0738c5f89b8b55e14d27da32fa1e48dac48d2331df702c7547dacfc84c7c83c3`; `aifs_claim_KSEA.csv.gz` `38bd798508c12d3cec694945797e491b0bab19aa773ce17a680bb3e5b161630f`; `aifs_claim_OEJN.csv.gz` `d66bbf3b8abf2c594d637007df8276e07fc9e4aca74db5aea0862131ac2bc713`; `aifs_claim_WSSS.csv.gz` `5939369f696e3abea4153affcb666d4b3710925c050ac55ece4a474bad935b72`; `aifs_claim_SAEZ.csv.gz` `55806a942f36ba2358596e15765a28b6419a3cca64346a1f2b9b4e2311a7a500`; `table.meta.txt` `b30fa380c497383db8b62b3917c63a4177941559beb11d968b26a4b50dd73816`; `look_bar.csv` `a5baf37e00c54d9a0ce0a6975dd73f368d65bcc5b06abf87fb0c0057f25122e0`; `look_verdicts.csv` `a327f542f535a763ddaf75257d4c926994fbba2853a3163b6021cf3c1ce83f8b`; `look_days.csv` `3774fed16b0c24746d1abd1b206ea4b26536aa3687a9d21cfc488f0ce30824e0`; `look_descriptive.csv` `f56267cb6f0eff718548fc2c5ae0c33bceaddc7a783d470c996de7934c748508`; `look.meta.txt` `d044a63376dcd084252dae26874e9ffe62ec3c71788f71fea3ac7a0fbff67aca`. The six prediction files' (`../MLwx-stagee/look_pred_<ICAO>.csv.gz`) are in `look.meta.txt`.
- **F186.9 Readings for the owner.** (1) The look is spent and is not run again (D136.10). (2) At 6-hourly steps, three of the six differences are under 0.01 C in size: the two failures, KMIA and SAEZ, and the pass at WSSS (+0.402 %, +0.0034 C). No interval was computed for any margin. (3) The blend's daily maximum runs low on average at all six airports (F186.4). (4) At OEJN the blend's daily maximum is worse than the GFS curve's in the middle fold (F186.5). (5) The citation test fails from Step 1 until this entry, on D137's forward citation of F186, as expected (D132.1).
- **F186.10 Not done.** No SPEC, RESULTS, README or ANALYSIS edit (session 142, D137.5); no comparison of A and B at the claim airports (D137.4); no diagnosis or follow-up test; no other mode of either script run; nothing valid after 2026-07-31T23:00Z read or scored; no network call; no commit.
