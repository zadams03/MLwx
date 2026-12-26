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
- D131: F179 accepted, the owner's AIFS pull, the feature mapping, the version label, stage D's screening rules, and a stage H candidate.
- D132: F180 accepted, and stage D locked on AIFS with its claim pre-registered on the six claim airports.
- D133: F181 accepted, the look on AIFS and its rules, an independent check, the workflow rules of 2026-12-26, and the next sessions.
- F182: session 138's finding (stage D's look on AIFS: 6 of 6 new airports pass, and the independent check).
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

## 2026-12-15: Session 136 decision: F179 accepted, the owner's AIFS pull, the feature mapping, the version label, stage D's screening rules, and a stage H candidate (owner, planning chat)

**D131. Owner decisions, planning chat (after session 135's commit and the owner's AIFS pull): F179 accepted; the pull recorded and checked; how AIFS's fields map onto `B+D,L,R,T`; the rule labelling each cycle v1 or v2; the AIFS development table; the screening at the six development airports, every rule fixed before any score; a named stage H candidate; stage B's expired guard self-tests; and Live index changes.** Written at the start of session 136, before any other edit. No AIFS value at a claim airport (D130.7) has been read except by the pull's own checks, and no value valid on or after 2026-08-01 has been read or scored.

- **D131.1 F179 accepted,** with its readings. One correction from the full pull's manifests (planning chat, metadata only): `generatingProcessIdentifier` is 5 from 2026-05-12 06z, not from 2026-05-13 00z as STATUS put F179.8(3). The second grid geometry is used for the four cycles 2026-05-12 06z to 2026-05-13 00z.
- **D131.2 The owner's pull (D130.9), run by hand from MLwx at `cdca22c` into `../MLwx-aifs-pull`.** Runs 1 and 2: `--pull --months 2025-02..2026-07 --workers 8`. Run 1 (ended 2026-11-20 05:42Z; 33,370 s; 85,298 requests; 53.2 GB) finished 2026-01, 2026-02 and 2026-04 to 2026-07; run 2 (42,459 s; 83,422 requests; 53.7 GB) added 2025-03 and 2025-04. The other months failed whole under ECMWF's throttling (F179.8(1), (2)) and left folders with no `done.txt`. Run 3, the owner's switch to day chunks on the planning chat's advice (a script option; the method unchanged): `--pull --days 2025-02-26..2025-02-28,2025-05-01..2025-12-31,2026-03-01..2026-03-31 --workers 4`; 21,480 s; 103,686 requests; 66.8 GB; no failed chunks. The folder therefore mixes month and day chunks, against F179.8(2)'s one form per folder; D131.3's checks across chunks take that reading's place. `--verify` (2026-11-21T16:19:50Z): PASS; 287 chunks (8 months, 279 days); 170,564 messages planned and kept; 0 message gaps and 0 value gaps; 3,070,152 rows; 122,514,142,183 bytes of messages; saved as `verify.txt`. Two position files, for grid geometries `344b2a77` and `d0b88101`. Lesson: for a throttled ECMWF pull, use day chunks from the start.
- **D131.3 The check across chunks (session 136), on keys and metadata only.** (a) The folders with `done.txt` are exactly the 287 chunks `meta.txt` lists; any other folder is listed and holds no rows file. (b) The cycles are exactly the 2,084 from 2025-02-26 00z to 2026-07-31 18z, each in exactly one chunk. (c) Each cycle has 82 messages (nine fields at nine steps, plus `z` at step 0) less those valid after 2026-07-31T23:00Z, 170,564 in total, with no (cycle, step, parameter, level) twice across all manifests. (d) Each airport file set has 170,564 rows, no key twice, each row's `msg` in a manifest, and v1 to v4 finite. (e) Every message's grid label is one of the two position files'. Any failure stops the session.
- **D131.4 The feature mapping (owner's ruling, D130.9).** The columns and order of SPEC 8.8 G15. `B`, `D` and `L` as GFS's, from AIFS's own `2t`, `2d`, `tcc` (in %, as issued), `10u`, `10v` and `t` at 850 hPa, with D88.5's arithmetic and rounding and SPEC 8.1's floor on `D`. `T` becomes `pressure_tendency_6h_hpa`: `msl` at step N minus at step N - 6, same cycle, in hPa, rounded as D88.5(c); at lead 6 it uses step 0. `R` becomes `dswrf_6h_wm2`: the mean downward shortwave over the 6 h ending at the valid time, (`ssrd`(N) - `ssrd`(N - 6)) / 21,600 s in W m-2, from the stored values (step 0's included, never assumed zero). Both stand at `T`'s and `R`'s places in G15. A constant rescaling (for example to a 3 h figure) leaves every LightGBM split unchanged, so none is applied. The mapping is ruled, not screened. `sp` is pulled but not used.
- **D131.5 The version label.** ECMWF states that AIFS Single v2 began with the 06 UTC run of 2026-05-12 (planning-chat web check, 2026-12-05). Label: `v2` for cycles from 2026-05-12 06z, `v1` before. Each row also carries its messages' `generatingProcessIdentifier` and grid label, so the change from 3 to 4 on 2025-08-28 stays visible. Session 136 checks that the archive agrees: every message before that cycle has identifier 3 or 4, every one from it has 5, and the second geometry occurs only in 2026-05-12 06z to 2026-05-13 00z. A disagreement stops the session. The label describes; it splits nothing (D130.4).
- **D131.6 The AIFS development table, at the six development airports only.** Every cycle of the pull; leads 6 to 48 every 6 hours; positions as D130.8; temperature with D108.3's elevation treatment as session 114 computed it for AIFS; the observation by D88.7; complete case as D88.6 (a row needs every G15 column, and an observation to be scored); season terms by the record's `year_fraction`. Also kept per row: raw AIFS temperature (elevation-treated), persistence (SPEC 9.5: the latest observation at the valid time's hour of day already observed when the cycle starts), the version label, process identifier and grid label. Gates: (a) raw `2t` equals session 113's stored AIFS values in every bit on every shared (airport, cycle, step); (b) the elevation-treated temperature equals session 114's AIFS values wherever a committed file holds them (if none does in a comparable form, this is reported and (a) and (c) stand); (c) D131.4's arithmetic shown by hand on three rows per airport in the output file.
- **D131.7 The screening protocol (D72.8, D130.10): the claim's procedure rehearsed at the development airports.** Test rows: cycles from 2025-08-01 00z to 2026-07-31 18z, leads 6 to 48, valid on or before 2026-07-31T23:00Z. Each calendar month's test rows are predicted by models fitted on all rows valid before 00:00 UTC on that month's first day, from 2025-02-26 on (an expanding window, D130.4). The record's LightGBM settings and SPEC 8.8 G14, G17, G19 and G20 unchanged. Drift correction: D97.4's w = 0.02; one tracker per airport, cycle hour and lead; b = 0 at 2025-08-01; updated in ascending valid time by the baseline's scored test errors, with D97.6's no look-ahead; never reset at a monthly refit. Metric: per airport, one MAE pooled over the test rows, cycle hours and leads 6 to 48, on the common row set where every compared method has a value (D89.5); headline the unweighted mean of the six airports; three folds of test months, 2025-08 to 2025-11, 2025-12 to 2026-03 and 2026-04 to 2026-07. Decisions by D89.6, applied identically everywhere (D89.8).
- **D131.8 First build choice: the structure.** Incumbent: D88.4's, one model per airport, cycle hour and lead (32 per airport per refit). Challenger: D94.3's alternative A at leads 6 to 48 (one model per airport and lead, the cycle hour as an input in D94.4's form). Both without the drift correction. D89.6 decides; a tie keeps the incumbent. Tested because the first refits train on about 155 rows per model.
- **D131.9 The screen.** The AIFS curve is D131.8's chosen structure plus D131.7's drift correction (D100.2's method). It earns its place (D72.8) if it beats raw AIFS under all three parts of D89.6. If it does, session 137 locks it. If not, AIFS does not go to the lock and the owner rules at the review. Descriptive, used by no rule: persistence; the baseline without the correction; MAE by lead, cycle hour, fold and version label; mean error (observation minus forecast) per airport.
- **D131.10 Not a claim.** Every score in session 136 is a build-choice score (SPEC 2.5) on the development airports' spent AIFS data (D107.3), never quoted as a result. The claim airports are scored only at the look (D130.5).
- **D131.11 A named stage H candidate (owner).** Named, not opened: ranges that widen on uncertain days, with ensemble spread (GEFS, or AIFS-ENS, archived from 2025-07-02) as an input. A challenger to D129's frozen ranges, with its own pre-registered test; D129.4's file and the range test are unchanged. Opened by its own entry. A test on 2026-27 must be pre-registered before any 2026-27 row is scored. It replaces STATUS's "GEFS ranges as a challenger" line.
- **D131.12 Stage B's guard self-tests have expired with the calendar.** Session 136's first run stopped at its preflight: 4 tests failed (`test_session131_stageb.ScoreSwap.test_guard_check_passes_through`, and `test_stageb_rules.GuardChecks.test_three_guard_checks_exit_0` for `session86_forward_build.py`, `session87_forward_competitors.py` and `session87_forward_score.py`). Each `--guard-check` tries a made-up first v17 cycle of 2026-11-15 against the real run date, a case meant to be refused only while the run date was before 2026-11-18. From 2026-11-18 the guard rightly allows it, so the self-test prints that case as `[BAD]` and exits non-zero. The guard used by `--build` and `--score` (`validate_build_request` and its counterparts, with the real date) is unchanged and correct, and `--guard-check` is a separate self-test mode that no build or score path calls. Ruling: the frozen scripts are not edited (D116.10). From now on, `--guard-check` run by hand is expected to print this one `[BAD]` case. The two test files run each `--guard-check` in-process with the scripts' clock pinned at 2026-11-17 (the last date the record ran them), patching only the clock the script reads its run date from; with the pin, each must return 0 as before. Each test also calls the guard directly at the real date with a first v17 cycle in the future and checks that it refuses. No other test changes.
- **D131.13 Next sessions.** 137: the lock, if D131.9 passes. 138: the look, run once. Opus.
- **D131.14 Live index.** Removed (archived): F179, accepted (D131.1) and restated where needed in D131.2. Added: D131 and F180 (F180 when it is written). After session 136: D93, D103, D105, D118, D130, D131, F180.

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

## 2026-12-26: Session 138 decision: F181 accepted, the look on AIFS and its rules, an independent check, and the workflow rules (owner, planning chat)

**D133. Owner decisions, planning chat (after session 137's commit): F181 accepted, with one correction; the look on AIFS, run once; what happens if it stops; what stands; how it is reported; an independent check; the workflow rules agreed on 2026-12-26; the next sessions; and Live index changes.** Written at the start of session 138, before any other edit and before the look. No claim airport row valid on or after 2025-08-01 has been scored, and no value valid on or after 2026-08-01 has been read or scored.

- **D133.1 F181 accepted,** with its readings (F181.8). One correction to F181.8(4), from the planning chat's run of the look script's calendar functions on dates only: the look has 364 local days at five claim airports and 363 at SBGR, where both edge days drop (2025-08-01, whose cycle is 2025-07-31 18z, and 2026-07-31, whose last hour is after 23:00Z). This touches only the descriptive daily maximum (D132.8(a)).
- **D133.2 The look (D132.4).** Run once, in session 138, with `--look --confirm-look 138` and the script unchanged. No other mode of the look script is run in session 138.
- **D133.3 If it stops.** On an error, a refusal or an interruption, session 138 stops and reports what was printed and which files exist. It does not fix, edit or rerun anything (as D101.3). Whether and how the look may be run again is the owner's decision, in a new entry that says what was seen.
- **D133.4 What stands.** After any score has been printed or written, no method, bar, rule, script or table is changed (as D101.2). The claim is stated as "N of 6" whatever N is. No diagnosis or follow-up test is made in session 138.
- **D133.5 Reporting.** As D132.5 to D132.8 and D132.10: F182 leads with the smallest of the 12 margins, says whether D132.7's expectation was met, labels the daily maximum "6-hourly steps" and descriptive, and carries D132.10's caveats.
- **D133.6 The independent check (owner's choice of depth).** Before the look, a fresh agent that has not read the look script writes a checker from D132's text alone and proves it on session 136's spent development data against session 137's `gate_bar.csv`. After the look, the checker re-derives from the claim tables and the look's saved baselines: the inputs, persistence, the drift correction, the 12 margins and the verdicts. It fits no model, so it does not test the monthly fits; those rest on D132.9(d)'s gate. It is not a second look: it scores the same rows of the same look and cannot change the verdict. A disagreement stops the session before F182, and the owner rules.
- **D133.7 Workflow rules (owner, 2026-12-26; they amend D93.6 to D93.16 only where they differ).**
  (a) A session runs to the next hard stop, not to the end of one task. The hard stops are: a lock must be committed before its look; a look runs alone; a ruling that could not be made in advance.
  (b) A stage normally takes two sessions. A: the previous stage's write-up, then build, screen and lock, with the lock written in advance using conditional rules. B: the look, alone.
  (c) Before writing a session, the planning chat collects every ruling it could need in one round of questions, and writes the branches into its D entry.
  (d) Inside a session a failed check still stops it, and so does any unforeseen reading that would change a lock rule. Otherwise it runs through to one review at the end.
  (e) A session that feeds a claim ends with an independent check: a fresh agent that sees only the code and the output re-derives the key numbers. It does not replace the owner's review of a claim's result.
  (f) STATUS is capped at about 10 KB, current state only. Its Project knowledge size history is dropped; git holds it.
  (g) Unchanged: one look, locks before looks, nothing tuned on held-out data, the archive and size checks, and Opus for design and fitting.
- **D133.8 Next sessions.** 139: the AIFS result folded into SPEC, RESULTS and README; the range test's scoring script written and gated (D129.9); D133.7 put into `docs/PROJECT-INSTRUCTIONS.md` and `CLAUDE.md`; STATUS trimmed to D133.7(f); then stage E's first step built, screened and locked (D121.2), with the owner's rulings collected beforehand. 140: stage E's look. A GFS v17 Service Change Notice goes ahead of these.
- **D133.9 Live index.** Removed (archived): F181, accepted (D133.1); its hashes are held in the look script and its tests. Added: D133 and F182 (F182 when it is written). After session 138: D93, D103, D105, D118, D131, D132, D133, F182.

---

## 2026-12-26: Session 138 finding: stage D's look on AIFS at the six claim airports

**F182. Smallest of the 12 margins: +5.310 % (+0.0579 degrees C), SBGR, against raw AIFS. The AIFS curve passes at 6 of 6 new airports for AIFS, 2025-08-01 to 2026-07-31. D133 was recorded first; the look (D132.4) was run once, with `--look --confirm-look 138`, the script unchanged, and finished without error. Full output: `notes/session-138-output.txt`, `notes/session-138-look.txt` and `notes/session-138-check.txt`. Run 2026-12-26 14:52:12 to 14:53:06 UTC, offline. Python 3.12.2, numpy 2.5.2, lightgbm 4.7.0.**

- **F182.1 Expectation.** D132.7's expectation (the hourly curve passes at all six claim airports) was met: all 12 bar halves pass.
- **F182.2 Verdicts and margins.** Leads 6 to 48, 6-hourly steps, pooled over cycle hours; MAE in degrees C; margin 100 x (1 - MAE(curve) / MAE(reference)). Nothing is averaged across airports.

| Airport | Verdict | Reference | n | Curve MAE | Reference MAE | Margin % | Difference C |
|---|---|---|---|---|---|---|---|
| EPWA | PASS | raw AIFS | 11,644 | 0.9363 | 1.0064 | +6.962 | +0.0701 |
| EPWA | PASS | persistence | 11,644 | 0.9363 | 3.1469 | +70.246 | +2.2106 |
| KATL | PASS | raw AIFS | 11,620 | 0.9141 | 1.5192 | +39.828 | +0.6051 |
| KATL | PASS | persistence | 11,596 | 0.9144 | 3.4257 | +73.308 | +2.5113 |
| KDAL | PASS | raw AIFS | 11,588 | 0.9256 | 1.1803 | +21.576 | +0.2546 |
| KDAL | PASS | persistence | 11,532 | 0.9263 | 3.6623 | +74.709 | +2.7361 |
| RJTT | PASS | raw AIFS | 11,644 | 0.8259 | 0.9577 | +13.757 | +0.1317 |
| RJTT | PASS | persistence | 11,644 | 0.8259 | 2.3849 | +65.369 | +1.5590 |
| ZUUU | PASS | raw AIFS | 11,644 | 1.0181 | 1.1261 | +9.591 | +0.1080 |
| ZUUU | PASS | persistence | 11,644 | 1.0181 | 2.3720 | +57.078 | +1.3539 |
| SBGR | PASS | raw AIFS | 11,644 | 1.0320 | 1.0899 | +5.310 | +0.0579 |
| SBGR | PASS | persistence | 11,644 | 1.0320 | 2.6574 | +61.166 | +1.6254 |

- **F182.3 The independent check (D133.6): agrees.** A fresh agent wrote `scripts/session138_independent_check.py` before the look from D132's text; it reports that it did not open the look script. Its `--rehearse` equals `gate_bar.csv` at 6 of 6 development airports. After the look, unchanged, its `--claim` passed on its first run: the inputs, persistence and the drift correction equal on 11,644 rows at each airport, and the 12 margins and 6 verdicts equal `look_bar.csv`. It fits no model, so it does not test the monthly fits (D132.9(d) does).
- **F182.4 The daily maximum ("6-hourly steps"), descriptive, no verdict.** MAE (mean error, observation minus forecast), the curve against raw AIFS, on the common days: EPWA 0.9636 (+0.7126) against 0.9123 (+0.7266), 363 days; KATL 1.5484 (+1.4058) against 2.0653 (+2.0112), 363 days; KDAL 1.6745 (+1.5115) against 1.5332 (+1.4069), 363 days; RJTT 1.0594 (+0.7403) against 1.1399 (+0.7363), 364 days; ZUUU 1.3735 (+1.0413) against 1.5428 (+1.2023), 364 days; SBGR 1.3652 (+0.9368) against 1.6973 (+1.4511), 363 days. **The curve's MAE is worse (higher) than raw AIFS's at EPWA and KDAL.** The curve's maximum runs low on average at all six.
- **F182.5 The smallest margin, descriptive.** At SBGR raw AIFS's hourly mean error was +0.2275 C, the smallest in size of the six airports'. The curve's MAE there was 1.0320, and the baseline's without the drift correction 1.0315. By fold, the curve against raw AIFS: 2025-08 to 2025-11 1.0408 against 1.0911; 2025-12 to 2026-03 1.0786 against 1.1440; 2026-04 to 2026-07 0.9764 against 1.0345. No cause is claimed.
- **F182.6 Caveats (D132.10).** The first refits train on about 155 rows per model (F180.5). v2 covers only 2026-05-12 to 2026-07-31, so its lower error is not separated from the season (F180.8(4)). In 108 cycles a row's messages carry the mixed process identifier "3+4" (F180.8(1)). The elevation constants come from AIFS's own terrain and differ from GFS's (F180.8(3)). RJTT has sea in its grid box. Positions are GFS's grid points and weights (D130.8). The claim airports' observations to 2026-07-31 were used to fit the GFS product models (D130.6). Build choices were made on six other airports. One year and one look. The MAE at 6-hourly steps is not comparable with stage C's leads 3 to 48.
- **F182.7 SHA-256.** `look_bar.csv` `481a9f9da843623befee39685b87a9bf4b2ce788798d81b850420e06c5f6b322`; `look_days.csv` `e03e9ca3e62cc44180f47fcff32f7c504745475ee8ed51323b57747dee86d0cc`; `look_descriptive.csv` `3a9fceee236b2fcf9af77065ba5437499d51fa315a50ff9eb557c9f649b7bde7`; `look_scores.csv` `ac20ae58ef15ae775b57dd8d64b07b498fbc0bf231ae1d9bbc958711b713f7f8`; `look_predictions.csv.gz` `642517e46983dce2b9710bb616b455866aebec8d62cdf3dbb7ecc861f3dd608f`; `look.txt` `8183ec1b8c5aa1f17b64e0ec2d7ea917edf699b205eb1d3e7d4c3d60bd633124` (all in `data/processed/session138_aifs/`); `scripts/session138_independent_check.py` `d0b4d5c782c1f4cacf2ebd82f71fc551a25d77c6c7618a73971ba52fae9f8d32`; the look script, unchanged, `8d19aa89c4645f2f526581bc8b67b183a8910784c3d7759b3c1358f9b78906c8`.
- **F182.8 Readings for the owner.** (1) The counts were as expected: 11,644 predicted rows per airport; 364 days, 363 at SBGR (D133.1). Rows with no observation, predicted and never scored: KATL 24, KDAL 56, none elsewhere. (2) The look is spent and is not run again (D132.4). (3) The rule for updating b is not written out in D132.3(d), which cites D97.4 to D97.7; the checker's author took b = 0.98 b + 0.02 x error, and the rehearsal and the look both agree with it. (4) The citation test fails from Step 1 until this entry, on D133's forward citation of F182, as in earlier sessions (D132.1).
- **F182.9 Not done.** No SPEC, RESULTS, README or ANALYSIS edit (session 139, D133.8); no diagnosis or follow-up test; no other mode of the look script run; nothing valid after 2026-07-31T23:00Z read or scored; no network call; no commit.
