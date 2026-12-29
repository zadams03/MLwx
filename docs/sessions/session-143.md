# Session 143: the live blend designed, its 2026-27 test locked, and its code built and gated

Model: Opus. Network: only in Steps 5 (`--probe`), 6 (gate c) and 10 (test days). Everything else is offline.

This session records D139, which locks the live blend's own test on 2026-27. It chooses, on spent data, whether the blend's daily maximum gets a running correction. It compares the blend with other forecasts on spent data, measures the effect of a change in ECMWF's file precision, builds the live blend's code, and writes the script for the owner's AIFS pull. Nothing goes live in this session, and no 2026-27 value is scored.

## Read first

- `STATUS.md` and the live `DECISIONS.md`, in full.
- SPEC sections 2, 6, 10 and 11.
- Archived entries, by number only: D73.8, D89.6, D98.10, D99.5, D100.5, D104.8, D125.2 to D125.7, D129.9, D131.4, D131.5, D132.3, D136.3 to D136.5(a), F148.5, F179.8, F184.
- `src/mlwx/`: `runner.py`, `gfs.py`, `baseline.py`, `tracker.py`, `state.py`, `dailymax.py`, `prediction_log.py`, `observations.py` and `page.py` in full; `config.py` and `refit.py` as needed.
- `tests/test_pinned_files.py`. In `tests/test_live.py`, the fake fetchers and the catch-up test.
- Scripts, by function only: `session135_aifs_pull.py` (`index_select`, `check_message`, `positions_for`, `point_values`, `do_message`, `run_chunk`, `verify`); `session136_aifs_screen.py` (`features`, `terrain`, `build_table`); `session139b_aifs_pull.py` (`from_google`, `source_get`, `replaced`, `pull`); `session140_stage_e.py` (from `monthly_curve` to `daily_rows`); `session142_fill_and_weights.py` (`read_pred`, `day_rows`, `resampled_dates` to `interval`, `run_dev`); `session114_comparisons.py` (how `ours` and `comp` are built, `on_schedule`, `pair_hourly`, `comp_day`).

## Ground rules for this session

- No value valid on or after 2026-08-01 is scored: no error, bias or MAE of any forecast, by any script, test or by hand. Steps 5, 6 and 10 read forecast files from 2026-27; they use headers, counts, hashes and stored values only. No observation valid on or after 2026-08-01 is fetched or read.
- `log/`, `obs/`, `state/` and the page of MLwx-live are not opened.
- The seven pinned files and `src/mlwx/ranges.py` do not change (`tests/test_pinned_files.py`). The fifteen frozen scripts are not edited, and no look is run again. Existing scripts are imported after a SHA-256 check, never edited.
- `../MLwx-aifs-pull`, `../MLwx-aifs-pull2`, `../MLwx-stagee`, `../MLwx-stagec` and `../MLwx-live-build` are read only. Session 139's `--verify` is not run on `../MLwx-aifs-pull2`.
- Only what D139 names is tried. Nothing is tuned, added or followed up after a score.
- If Step 3, 4 or 5 stops, report it and go on with Steps 6 to 10: they do not depend on it, except that Step 8 needs Step 3's choice. If Step 6, 7 or 8 fails its gate, the live code is not finished: stop building, do Step 10 and the end steps, and say so first in F188.
- No em-dashes in new text.

## Steps

### Step 0. Preflight
Stop on any failure. Check:
- HEAD is `0dd681c56dd4d89dcf72543208e6c0ac120c6aff`; `git status --porcelain` shows only `?? docs/sessions/session-143.md`.
- The suite gives 657 run, 1 skipped, 0 failures.
- No D139 or F188 opening line in either DECISIONS file. No `data/processed/session143_*` folder and no `../MLwx-aifs-pull3` exist.
- The twelve `../MLwx-stagee` prediction files (`screen_pred_*` and `look_pred_*`) have the SHA-256 held in `scripts/session142_fill_and_weights.py`.
- SPEC lines 262 to 293 (section 3.4's span): 2,050 bytes, SHA-256 `a02cbe9e03b52d881fab01c7ec3c9612effdaa5d049e97cd0e0ba369803e9ef9`.
- Python 3.12.2, numpy 2.5.2, lightgbm 4.7.0.

### Step 1. Record D139
Copy the block between the two marker lines at the end of this prompt to the end of DECISIONS.md with `sed`, before any other edit (match the markers as whole lines; the markers are not copied; the block's first line is empty and is copied too). Check it byte-equal with `diff` and `cmp`, and 0 em-dashes. Stop if not equal.

### Step 2. SPEC
Wrap at about 78 characters. Quoted text is copied as given.
1. Section 6, the stage E bullet: replace "Next is a live version of the blend beside today's curve (DECISIONS D138.8)." with "A live version of the blend, beside today's curve, is designed in DECISIONS D139, and its own test on 2026-27 is pre-registered there (11.9)."
2. Section 6, the stage F bullet: add at its end "Its rules for GFS and AIFS are in DECISIONS D139.3 and D139.5."
3. A new 11.9 at the end of section 11: "**11.9 The live blend and its 2026-27 test (pre-registered, DECISIONS D139).** The live blend is 11.3's method at the 49 live airports: the logged corrected GFS curve, whose models stay frozen, and an AIFS curve refit monthly. It is a second output, logged separately; today's curve does not change. If AIFS has not come by 20 hours after a cycle starts, that cycle has no blend: nothing is filled. The test scores the blend as issued, from its first live cycle to 2027-07-31, in two periods split at the first operational GFS v17 cycle, with 11.5's three verdicts per airport. The GFS curve and the AIFS curve in the bar are the logged ones. It is reported for two groups: the 12 airports of stage E (six development, six claim) and the other 37. Expected before v17, at the 12: hourly curve 12 of 12; daily maximum at least 10; 6-hourly steps at least 7. Nothing is expected at the 37 or after v17. No accuracy figure is computed before its look."

Check: section 3.4's span is unchanged (its line numbers too, or give the new ones). `git diff --stat` shows only the intended files.

### Step 3. The daily maximum's running correction (D139.7)
New script `scripts/session143_daily_max.py`, offline, no model fitted, writing each file once to `data/processed/session143_daily_max/`. It imports session 142's script after a SHA-256 check (`6990ae8695bfe54e4196965a57f8f5ef0376b960cf53a5226d6dace264c721dd`).
1. **Gate, before any new score.** The blend's daily maximum, rebuilt from the prediction files: at the six development airports its n and MAE equal `screen_scores.csv`'s; at the six claim airports n, MAE and every day's maximum equal `look_bar.csv`'s and `look_days.csv`'s. Exact. A mismatch stops this step.
2. **The correction and the choice,** exactly as D139.7. Report the count of errors used from a day whose last hour is not before the cycle: it must be 0. Check the tracker by hand on five made-up days in a test.
3. **Outputs:** `scores.csv` (per airport, all and per fold: n, both MAEs, both mean errors), `intervals.csv` (D138.6's method through session 142's functions, per airport and for the headline of 12; they decide nothing), `days.csv` (per airport and day: read-off, b, corrected, observed), `choice.txt` (the three parts and the outcome), `meta.txt` (inputs, SHA-256, versions).
4. In the output file, show the rule's three parts for the 12 airports, and, labelled descriptive, the same three figures for the six development and the six claim airports separately.

### Step 4. The blend against other forecasts (D139.8)
New script `scripts/session143_comparisons.py`, offline, writing to `data/processed/session143_comparisons/`. Description only.
- Airports and sources: IFS at the six development airports; NBS, the NBM grid and MAV at KDSM, KRNO and KSFO. Data: the committed `data/processed/session113/` files only.
- Year: cycles 2025-08-01T00 to 2026-07-31T18. Forecasts: the blend (A) and the GFS curve, from `screen_pred_*`.
- Pairing, units, height treatment, NBS's later runs and the daily maximum definitions: session 114's, unchanged (D108). For the NBM grid and IFS, give both position sets, `gfs` and `iem` (ANALYSIS 4.1 shows why); for a table's main reading use `iem`, the airport's own position. If a source has no `iem` set at an airport, say so.
- **Gate:** with the GFS curve, session 114's own pairing and the `gfs` position, n and the competitor's MAE for 2025-26 equal the committed `hourly_<source>.csv` and `dailymax_<source>.csv` rows. If the scored rows differ only because the blend has no value on some, gate on the rows without the blend, then restrict. A mismatch that is not explained by a counted row stops this step.
- Report per airport, source and output, on rows where the blend, the GFS curve and the competitor all have a value: n, the three MAEs, the three mean errors, and the blend's margin over the competitor with D138.6's interval. No formal test and no average over airports.
- ANALYSIS.md: a new "### 4.3 The stage E blend against NBS, the NBM grid, MAV and ECMWF IFS (descriptive)" at the end of Part 4: the question, the rows, one table, and at most 15 lines of reading. It says that the blend was chosen on these same airports and this same year, so the figures flatter it; that it has one year only; that NBS has one more hour of data (D108.4(a)); and that nothing changes because of it. `data/README.md` gets the new folders.

### Step 5. ECMWF's file precision since 2026-10-20 (D139.6)
New script `scripts/session143_precision.py`, writing to `data/processed/session143_precision/`.
1. `--probe` (network, Google first, AWS second). For cycles 2026-07-15 00z, 2026-10-10 00z and 12z, 2026-10-19 12z, 2026-10-21 00z, 2026-10-25 00z and 12z, and 2026-12-15 00z and 12z, at steps 6, 24 and 48: fetch the messages of the eight live parameters (`2t`, `2d`, `tcc`, `10u`, `10v`, `t` at 850 hPa, `msl`, `ssrd`) and record only `bitsPerValue`, `binaryScaleFactor`, `decimalScaleFactor`, packing type, message length and `generatingProcessIdentifier`. The step size is 2^binaryScaleFactor x 10^(-decimalScaleFactor). No data value is printed or kept. Save `probe.csv`, then the largest step per parameter before and after the change.
2. `--effect` (offline, spent data, development airports only). Round every AIFS point value used by the test rows to the nearest multiple of the after-change step from `probe.csv`; leave the training rows as they are; run D136.3(b)'s AIFS curve and the blend again. **Gate first:** the same path with no rounding reproduces `screen_scores.csv`'s MAEs of the AIFS curve and of A exactly. Report per airport: the MAEs of the AIFS curve (6-hourly) and of the blend (hourly, daily maximum), with and without rounding.
3. It decides nothing. If the average hourly MAE of the blend over the six airports rises by more than 1 %, F188 leads with it as ACTION NEEDED and says the blend does not go live before an owner's ruling.

### Step 6. The live AIFS adapter
New `src/mlwx/aifs.py`, with its own settings (`config.py` is pinned) and `src/mlwx/data/aifs_airports.csv`.
- **Fetch:** the `.index` of each step, then messages by byte range, Google first and AWS second. Per cycle: `2t`, `2d`, `tcc`, `10u`, `10v`, `t` 850, `msl` and `ssrd` at steps 6 to 48, and `msl` and `ssrd` at step 0. Only `aifs-single/0p25/oper/`. Only the values at each airport's four points are kept.
- **Guard:** session 135's `check_message` tests, ported, and finite values at every airport. Grid points are found by coordinates; both known grid geometries work, and a third raises the guard. A wrong message, field or grid raises `gfs.GuardStop`. A missing file, a network error or a short body raises `gfs.FetchError`.
- **Features:** a port of session 136's `features`, equal in every bit. Elevation constants per airport and grid label by D132.3(b) and D108.3, held at 4 decimals, computed once from the two pulls' step-0 `z` and written to `aifs_airports.csv` with a meta file; the version label by D131.5.
- **Gates.** (a) The constants at the 12 stage E airports equal the ones in the saved tables. (b) Offline: features from the pulls' stored values equal the saved AIFS tables at the 12 airports, every row and column. (c) Network: live fetches of 2026-03-10 00z (first grid) and 2026-05-12 12z (second grid) give the pulls' four-point values at all 49 airports and the same features at the 12. (d) Live fetch of the newest complete cycle: time taken, bytes, source served, guard passed. No value printed.

### Step 7. The monthly refit
New `src/mlwx/aifs_refit.py`: given a month, tables and observations, one model per airport, cycle hour and lead (8 leads, 32 per airport) with `baseline.fit`, on every complete-case row valid before 00:00 UTC on the month's first day, from 2025-02-26 on (D139.3). A cell with fewer than 365 rows gets no model, and its airport no blend that month; both are listed. The floor is one named constant, checked by a test on made-up rows (364 refused, 365 fitted). Output: one pack per airport and cycle hour, a manifest, the month, the row counts, and the manifest's SHA-256. It computes and prints no error.
- Counts only, from the pulls and the committed observations: for a refit at 2026-08-01, the smallest cell's row count at each of the 49 airports. The planning chat counted 366 at RCSS and at least 495 at the other 48; list any airport below 365.
- **Gate:** for test month 2026-07 (its cells are above the floor), at EGLC and EHAM, the baselines from its models equal the saved AIFS baselines in `screen_pred_EGLC` and `look_pred_EHAM` at every row of that month. Exact.
- Report the time and the size for these two airports, and the estimate for 49.

### Step 8. The blend in the runner
New `src/mlwx/blend.py`; edits to `runner.py` and `page.py`.
- **Order.** The GFS pass runs first and is unchanged. Then the blend pass takes each cycle that has a GFS log file, is newer than the newest blend file, and started in the past 48 hours, in time order. If no blend file exists yet, it starts at the newest GFS-logged cycle.
- **Method,** D139.2: the AIFS baseline from the month's models plus its tracker (`tracker.advance`, weight 0.02, b = 0 at the first blend cycle, never reset at a refit); `corrected` from the GFS log file; the average, the shift and the hourly blend by D136.4; the daily maximum by `dailymax.days_inside` and `read_off`, plus Step 3's correction if it was chosen. IEM replies already fetched in the same run are used again, not fetched twice.
- **Late or missing AIFS,** D139.4: wait and try again at each run; later blend cycles wait behind; final at 20 hours; a guard failure is final at once. The reason goes in `state/tracker_blend.json`. Never a filled value.
- **Files,** each written once with `prediction_log.write_once`, in folders of their own, never under `log/` or `obs/`, because the frozen scoring script checks every file under `log/`:
  - `blend/YYYY/MM/blend_YYYYMMDDHH.csv`: airport, cycle_utc, lead, valid_utc, raw_gfs, gfs_curve, raw_aifs, aifs_baseline, aifs_b, aifs_curve, shift, blend, gfs_version, aifs_version, aifs_process, models_month, models_sha256, code_commit, issued_utc. The AIFS columns are empty at leads that are not AIFS steps.
  - `blend/YYYY/MM/max_YYYYMMDDHH.csv`: airport, cycle_utc, local_date, first_lead, last_lead, read_off, b_max, maximum, issued_utc. If Step 3 chose no correction, `b_max` is 0.
  - `aifs/YYYY/MM/aifs_YYYYMMDDHH.csv`: the feature rows, for later refits.
- **Safety.** With no AIFS models folder given, the blend pass prints one line and does nothing, and every output, the page included, is byte-equal to today's. Any failure of the blend pass is caught after the GFS outputs are written: a guard stop or a give-up returns exit code 3, an unexpected error 4, and a wait 2, unless the GFS pass already gave a failing code.
- **The page.** Where a blend exists for the latest cycle, a third line on the chart and a "Blend max" column, labelled "GFS and AIFS blend (under test)". Where it does not, one status line says why. No accuracy figure. The 8-in-10 ranges stay with today's curve and are said to belong to it.
- **Gates.** (a) Replay at EGLC, EHAM and SAEZ: feed `blend.py`'s live step the saved GFS curve, AIFS baselines and observations, cycle by cycle over the test year. The AIFS curve, the shift, the blend, the daily read-off and, if chosen, `b_max` equal the saved values and Step 3's `days.csv` at every row. Exact; the 38 rows with no later step are the only ones without a blend. (b) With the fake fetchers of `tests/test_live.py`: the GFS log, snapshot and state files are byte-equal with and without the blend pass, including when the blend pass waits, stops or raises. (c) `tests/test_pinned_files.py` passes unchanged.

### Step 9. The 48-hour catch-up (D139.9)
In `runner.py`, `CATCH_UP` becomes 48 hours, with its comments and the docstring. `GIVE_UP_AFTER` stays 20 hours and `LOOKBACK` 7 days. Correct the "past 24 hours" sentences in the template's comments and README where they describe the catch-up. A new test repeats the lost case: runs at 02:28 on day 1 and 01:03 on day 2, with cycle 00z of day 1 between them, now issues it. The template's steps do not change in this session.

### Step 10. The AIFS pull since the last one (D139.10)
New `scripts/session143_aifs_backfill.py`, on session 135's and 139b's functions through run-time replacement, as session 139b did.
- All 49 live airports in one pass; the same fields, steps, message checks and file forms; day chunks; Google first, then AWS; each message saved as it passes, so a stopped run resumes.
- Cycles from 2026-07-30 00z to the last UTC day whose four cycles are complete, or `--days`. A guard refuses earlier cycles. The first pulls left out steps valid after 2026-07-31T23:00 for the cycles of 30 and 31 July; this one has them.
- There is no earlier SHA-256 to match, except for the shared messages of 30 and 31 July, which must equal the first pull's. Every other message needs its length from the `.index` and the message checks. A message neither source has fails the day.
- `--verify`: planned equals kept, no gap, no key twice, 49 airports complete per message, the shared SHA-256 equal, and at EGLC the shared values equal the first pull's.
- **Test:** `--pull --days 2026-07-30,2026-10-25` and `--verify --partial` in a folder under `$TMPDIR`. Report speed and the estimate for the full pull. The full pull is the owner's.
- Write the owner's two commands into F188, in the form `caffeinate -i .venv/bin/python scripts/session143_aifs_backfill.py --pull --workers 8 --outdir ../MLwx-aifs-pull3`, then `--verify`.

### Step 11. Tests, F188 and SPEC
- Tests: `tests/test_session143.py` (Steps 3 to 5 and 10, on made-up values) and `tests/test_live_blend.py` (Steps 6 to 8), offline.
- F188, at most about 40 lines. It opens by saying that nothing in it is a claim and that no 2026-27 value was scored. Then: each gate; the daily maximum (the rule's three parts, the outcome, per airport MAE and mean error); the precision change (steps before and after, the effect); the comparisons in at most six lines, pointing to ANALYSIS 4.3; the live code and what was not tested; the pull's commands and estimate; readings for the owner; SHA-256 of the committed data files and the new scripts; what was not done.
- SPEC 11.9: add one sentence with Step 3's outcome: "The daily maximum is the read-off plus a running correction (weight 0.02), chosen on spent data at the 12 airports of stage E (DECISIONS F188); 11.7's claim is about the read-off." or "The daily maximum is the read-off, as in 11.3; a running correction was tried on spent data and not adopted (DECISIONS F188)."

## Scope list
May create: `scripts/session143_daily_max.py`, `scripts/session143_comparisons.py`, `scripts/session143_precision.py`, `scripts/session143_aifs_backfill.py`, `src/mlwx/aifs.py`, `src/mlwx/aifs_refit.py`, `src/mlwx/blend.py`, `src/mlwx/data/aifs_airports.csv` and its meta file, `tests/test_session143.py`, `tests/test_live_blend.py`, `data/processed/session143_daily_max/`, `data/processed/session143_comparisons/`, `data/processed/session143_precision/`, `notes/session-143-output.txt`.
May edit: `src/mlwx/runner.py`, `src/mlwx/page.py`, `tests/test_live.py` and `tests/test_live_template.py` (only where the catch-up or the page's new input requires it), `deploy/mlwx-live/README.md` and the comments of `deploy/mlwx-live/.github/workflows/live.yml` (Step 9), `ANALYSIS.md` (4.3 only), `SPEC.md`, `DECISIONS.md`, `DECISIONS-archive.md` (by the archive script only), `STATUS.md`, `scripts/README.md`, `data/README.md`.
Nothing else.

## End-of-session steps
CLAUDE.md's, in full. Live index as D139.12. The citation test fails between Step 1 and F188, on D139's forward citation: that is expected. In STATUS:
- "Pre-registered tests" gains the live blend's test (D139.11), which runs after the live test's look for the same period.
- The scheduler line: D125.7's rule has fired; D139.9 answers it with a 48-hour catch-up, live only after the owner's redeploy.
- The rule that the blend's test must be pre-registered is replaced by: it is, in D139.
- The new test count, section 3.4's line numbers, and that AIFS files are coarser since 2026-10-20.
- The session order becomes D139.10's.
- It ends with: "**Next planning session:** Review session 143 and commit. Then the owner's redeploy (D139.9) and AIFS pull (D139.10), and plan session 144: tables, first refit, refit workflow, template, dry run and the test's scoring script."

Consistency-check findings go in the output file. Stop and wait for review. Do not commit.

## D139 (copy exactly; the lines between the markers)

<!-- D139 START -->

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
<!-- D139 END -->
