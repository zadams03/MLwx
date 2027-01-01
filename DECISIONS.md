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
- D140: F188 accepted, the redeploy and the AIFS pull recorded, the monthly refit's rules, and how the blend test's script reads the logged files.
- F189: session 144's finding (the base tables, the monthly refit, the template and dry run, the blend test's scoring script frozen, and the owner's steps; nothing in it is a claim).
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

## 2027-01-01: Session 144 decision: F188 accepted, the redeploy and the AIFS pull recorded, the monthly refit's rules, and the readings of the live blend's test (owner, planning chat)

**D140. Owner decisions, planning chat (after session 143's commit, the owner's redeploy and the owner's AIFS pull): F188 accepted; the redeploy and the pull recorded; where the monthly refit gets its rows and observations, where it runs, and what it does when something is missing; the live template; how the scoring script of D139.11 reads the logged files; the next steps; and Live index changes.** Written at the start of session 144, before any other edit. No value valid on or after 2026-08-01 has been scored in any test.

- **D140.1 F188 accepted,** with its readings (F188.8). That includes (4): a blend still missing when its cycle leaves the 48-hour window is recorded as a stop, and the run exits 3.
- **D140.2 The redeploy (D139.9; owner, by hand, 2026-12-31).** MLwx-live `4786c95`: `MLWX_COMMIT` `546b11b0eaef870ada3bdcb35c572f9dacc19273` (session 143), `MODELS_TAG` `gfs-models-49` unchanged, so the catch-up is 48 hours. The first commit, `7a1c31e` (21:08Z), had a wrong indent and was not a valid workflow until `4786c95` (21:11Z); no cycle was lost. A manual run was green: issued 0, already done 7, no blend. Checked by the planning chat in a fresh clone: the deployed workflow equals the template apart from the two `SET-AT-DEPLOY` values, and the first cycles issued by the new code are 2026-12-31 18z (at 01:56Z on 1 January) and 2027-01-01 00z (at 09:46Z).
- **D140.3 The AIFS pull (D139.10; owner).** `../MLwx-aifs-pull3`: 154 days, 2026-07-30 to 2026-12-30; 50,512 messages, all from Google; no gaps; 7,059 s; VERIFY PASS; 332 shared messages equal to the first pull's. SHA-256: `meta.txt` `e1f2f002cb0d847316365b1b65b062d3b10fd1fcb9e2aed17c63c55568bc10f8`, `verify.txt` `993de3b661fa6b212b90aef60bde147092f8d69cec0d3c35955310a6b541d820`; the planning chat found both equal on the owner's computer. A refit at 2027-01-01 uses rows valid before that day, so six rows per airport from the cycles of 31 December are missing. Session 144 pulls that day; the two files then change, and F189 records them again. From then on the folder is read only.
- **D140.4 Where the refit's AIFS rows come from.** In this order, for each cycle: (1) the base tables, for the 49 airports, from cycle 2025-02-26 00z to 2026-12-31 18z, built from the three pulls with the live tool's own feature code and kept as a Release in the private repo `zadams03/MLwx-models`; (2) the file the live tool wrote for that cycle (`aifs/` in MLwx-live); (3) the store: a file of the same form in MLwx-models; (4) a fetch of that cycle with the live tool's code, which is then written to the store once. So the days between the pull and the first live blend, and any cycle the live tool missed, are filled from ECMWF's archive and never by an estimate.
- **D140.5 Where the live models are made (owner).** On GitHub, by the workflow in MLwx-models, every month, January 2027 included. Before the blend goes live, the owner downloads January's models with their inputs and refits them on his own computer: every model must be equal. If not, the blend is not deployed, and the owner rules. Why an exact match can be asked: the planning chat refitted four months of the spent year (2025-08, 2025-12, 2026-03 and 2026-07) at EGLC, KSFO and KDSM on a Linux machine, and all 11,796 forecasts equal session 136's, made on the owner's Mac. January needs no fetched cycle, so that run also fetches one cycle the base holds and compares it: this is the test of AIFS from GitHub Actions (F188.6).
- **D140.6 When something is missing at a refit (owner).** The refit is tried four times a day on the first three days of a month. On day 1, a cycle that can be got from no source, or that fails the guard, makes the run fail, and it is tried again. From day 2 the refit goes on without it: nothing is filled, the cycle is listed with its reason, and the owner is told. Observations that cannot be fetched always make the run fail. A refit never publishes if any cell has fewer rows than in the month before. A published month is never changed. Until a month is published, D139.3's rule holds: the month before's models are used, and every row says so.
- **D140.7 Which observation a training row gets (owner).** Rows valid up to 2026-07-31T23:00Z: the committed files by the record's pairing, as in the claimed method. Rows valid from 2026-08-01 on: IEM's routine reports fetched fresh at each refit, by the live pairing (D88.7 with F152.7's ruling 2), which ignores a report time that is there twice with different values. Why: the record's rule keeps the first of them, and their order is not stable between downloads. Each refit's replies are kept with its models, so it can be repeated exactly.
- **D140.8 The live template.** It holds the newest two months' AIFS models, since a cycle of a month's last day can be issued after the next month's models are there. Nothing about the AIFS models can stop or change today's curve: if they cannot be fetched, it is issued and the run ends red. A run that changes only the time of the last run, in either state file, commits nothing (D117.5(c), now for two files).
- **D140.9 Deploy files are given whole (owner).** At each redeploy the planning chat gives the owner every changed deploy file complete, with its values filled in and parsed as YAML beforehand, not as single lines (D140.2's wrong indent).
- **D140.10 How the scoring script reads the blend's files: D139.11's open points, fixed before the script is written.** None changes the bar.
  (a) The first cycle is the first blend file in MLwx-live's history after the deployment recorded in DECISIONS. It is given to the script, which stops if the history says otherwise.
  (b) Every file under `blend/`, of both kinds, must have been added once and never changed, and each cycle has both or neither; otherwise the script stops. Files under `aifs/` are not scored: a change there is reported.
  (c) Before any observation is read, each blend row's raw GFS and GFS curve must equal the GFS log file's for the same cycle as first committed, and the logged numbers, where they are given, must add up: AIFS curve = baseline plus b; blend = GFS curve plus shift; maximum = read-off plus b_max; read-off = the highest blend over the day's hours. A difference stops the script.
  (d) Hourly rows: leads 3 to 48 with an observation, where the blend, the GFS curve and raw GFS all have a value. The persistence part is on those of them where persistence has one. 6-hourly rows: leads 6 to 48 every 6 hours, where the blend and the AIFS curve both have a value.
  (e) Days: D98.10's, each from its one cycle. The blend's maximum is the logged `maximum`; the GFS curve's and raw GFS's are read off the GFS log. A day is scored where all three and the observed maximum are there. Persistence as D100.5.
  (f) An airport without models in a month has no rows then: counted, never a failure by itself. An airport with no rows in the whole period fails as "no rows" and stays in N of 12 or N of 37.
  (g) The observations are the live test's saved ones, reloaded as the range test's script does.
- **D140.11 Pins.** D125.4's seven files stay pinned until D139.11's looks are done too, because that script imports session 129's. The columns of the blend's files do not change before then.
- **D140.12 Next.** Session 144's review and commit; then the owner's steps, listed in F189: the base tables, the refit workflow, January's refit and its check, and the redeploy with the blend, recorded in the next entry. Then stage H's named candidate (D131.11). A GFS v17 Service Change Notice goes ahead of these.
- **D140.13 Live index.** Removed (archived): F188 (accepted; D139, SPEC 11.9 and ANALYSIS 4.3 carry what is still needed). Added: D140 and F189 (F189 when it is written). After session 144: D93, D103, D105, D118, D139, D140, F189.

---

## 2027-01-01: Session 144 finding: the live blend's training tables, monthly refit, template and dry run, and its test's scoring script, gated and frozen

**F189. Nothing in this entry is a claim, and no value valid on or after 2026-08-01 was scored. The base tables, the monthly refit, the template, the dry run and the scoring script all pass their checks, and the independent check agrees, so the blend is ready for the owner's steps (F189.8). Nothing is deployed.**

- **F189.1 The pull (D140.3): complete.** 2026-12-31 fetched with session 143's script: 328 of 328 messages, all from Google. VERIFY PASS: 155 days, 50,840 messages, no gap. New SHA-256: `meta.txt` `d1cfeb464e0ab59df73bad507c0405a175b51c660e36f337f2bcb8b32cda65f7`, `verify.txt` `26e785d155343ae028565b426f170cda6014f8044fd515196dc4af6e530d19e2`. Read only from here on.
- **F189.2 The base tables (D140.4): all gates PASS.** 674 days, 2,696 cycles and 21,568 rows at each of 49 airports, 1,056,832 in all, as expected and none missing; 102,067 observation pairs to 2026-07-31, 900 of them empty. (a) 199,632 of 199,632 rows equal at the 12 airports of stage E, observations too. (b) 2026-07 refitted at EGLC and EHAM: 956 of 956 saved baselines equal at each. (c) For a refit at 2026-08-01 the smallest cell is 366 at RCSS, then 495.
- **F189.3 The monthly refit (D140.4 to D140.7): all gates PASS.** (a) 2026-07 again, with June's 119 cycles given as live and store files: the same models, and nothing asked of IEM. (b) `--reproduce` on it: PASS; it says FAIL on a changed input and on a changed model. (c) `--check-cycle 2026123100`: 392 of 392 rows equal in every column at 49 airports, from Google, 25 MB, 16 s.
- **F189.4 Fitted here, for the dry run only.** December 2026 and January 2027: 49 airports each, no cell below 365 (smallest 487 and 518, both RCSS), no cycle missing, none needed after the base. No cell has fewer rows in January than in December. Under 4 minutes and about 180 MB a month; 49 IEM requests each. `--reproduce` on January: PASS, 196 of 196 files.
- **F189.5 The template and the dry run.** The workflow finds and caches the two newest months' models, calls the runner always, and cannot be stopped by the AIFS steps (D140.8); the page names the models' month. Without a blend the page is byte-equal to before. Dry run: a clone of MLwx-live taken back to 2026-12-30T17:07Z, seven runs 6 hours apart to 2027-01-01T11:58Z, real GFS, AIFS and IEM fetches, nothing pushed. All ended with 0. Seven blend cycles, each 49 airports and 2,254 rows, none empty; December's models in December, January's in January; 0 problems in 15,778 rows and 335 maxima; 463 errors applied to the trackers, none from at or after its cycle; the last run repeated changed nothing. Raw GFS and baseline equal the public log's at 13,524 of 13,524 rows. 7 to 9 s per blend cycle, no extra IEM request, 658 kB per cycle, 114 kB packed.
- **F189.6 The blend test's scoring script (D139.11, D140.10): gated, checked and frozen; not run.** `scripts/session144_blend_score.py`. Gate, on spent data: (a) all 84 bar rows of sessions 140 and 141 equal, both files byte for byte; (b) with session 143's correction, the daily maximum's n and MAE equal the recorded ones at 12 of 12. The independent check, by a fresh agent from the rules' text: 84 bar rows and 36 verdicts agree, largest difference 4.62e-14, no bug fixed after comparing. It ran with `b_max` 0, without ties or airports with no rows; the script's own tests cover those. Seventeen scripts are now frozen.
- **F189.7 Not tested.** Anything on GitHub itself: both workflows, AIFS fetched from GitHub Actions, the Releases, the cache. Their text and shell steps are tested here, and all three templates parse as YAML. The AWS fallback on the network. A refit that needs a cycle after the base, except on made-up values and June's real rows (gate (a)). February's refit is the first real one.
- **F189.8 The owner's steps, one at a time, after the commit and its push.**
  (1) In MLwx-models, a Release `aifs-base-2026-12` with `../MLwx-aifs-live-build/aifs-base.tar`. Expect 39,659,520 bytes and SHA-256 `3fb7ed501b5d70a7e9efb3bcf23eec5769367f375ecf6a10178623c41b0ef0dc`, also after downloading it again.
  (2) The files of `deploy/mlwx-models/` copied there, with `MLWX_COMMIT` set to session 144's commit. Expect the workflow "refit" in the Actions tab. Step (3) should follow at once: on the first three days of a month the schedule could otherwise make January's Release first, without the cycle check.
  (3) That workflow run by hand with `month` 2027-01 and `check_cycle` 2026123100. Expect CHECK PASS at 49 airports, a green run, and a Release `aifs-models-2027-01` with two tars, whose notes say 49 airports fitted, smallest cell about 518, no cycle missing.
  (4) Both tars downloaded into one folder, then here: `PYTHONPATH=src .venv/bin/python -m mlwx.aifs_monthly --reproduce FOLDER --base ../MLwx-aifs-live-build/base`. It must say REPRODUCE PASS, or nothing is redeployed (D140.5).
  (5) MLwx-live redeployed from the whole template, with its two `SET-AT-DEPLOY` values. Expect a green run and no change to the GFS files' form.
  (6) The first blend cycle looked at, by counts and labels only: 49 airports, 2,254 rows, `models_month` 2027-01. Its cycle is recorded in the next entry: the scoring script needs it.
- **F189.9 Readings for the owner.** (1) **A ground rule was broken once.** Looking at the dry run's clone, this session printed three GFS tracker b values of December 2026 (CYYZ 00z, leads 10 to 12). No error was computed, nothing was chosen from them, and they are in no file. (2) Exit code 4 of the refit (published, but cycles left out) is this session's choice, so that the job can end red after publishing, as the prompt asks. (3) If newer AIFS models cannot be fetched but older ones are cached, the live run goes on with those; the rows and the page say which month. (4) From this computer, some IPv4 connections to IEM fail at random and each costs 120 s. The dry run was stopped and started again with IPv6 tried first, outside the repo. `--reproduce` is offline and not affected. (5) The blend's files add about 1,460 cycles a year at 114 kB packed, about 170 MB a year, to MLwx-live.
- **F189.10 SHA-256.** `session144_aifs_base.csv` `1179c27ac4eb9d262d672d71eda700ddd6ec0cb0ff5f188428f431b550c6e33a`; `session144_aifs_base.csv.meta.txt` `e548e57c9507f70bf1b1df3b601ee540f19dbe94714c58e261f4c0e9864caad0`; `session144_gate/bar.csv` `ce270b1862908fa0aff26283c0ed3dd030aee52dea33031fef6dbaccf53419cc`; `session144_gate/verdicts.csv` `0e01777f6ae92d2d48504f64a78df5b6c7c373852c75ec3d7e643e7c9b18670a`; `session144_gate/daily_corrected.csv` `aaa1c6cf269ce082157132329e43c88022f41a2ce115ccc3bf765df1c9e5187c`; `session144_gate/comparison.txt` `207982a31b710ef377745b07322333c510b93b57cd45bedc3369b9738e6b245f`; `scripts/session144_aifs_base.py` `117249dff91d73661c6c74541549c57e3b47e11c0f8a3814a3d073af44bdf21d`; `scripts/session144_blend_score.py` `de5f31f9390fcd976a187bceff44ce5029fe471af23df8c5c1ec74166042f91b`; `scripts/session144_independent_check.py` `6f1e661f95eb03dcdea3a728e3bff7d9682cfbc2213122d24302da38221f8f03`.
- **F189.11 Not done.** No look was run, and `--score` was not run. Nothing was pushed or changed on GitHub.
