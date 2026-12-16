# Session 137: stage D locked on AIFS, the claim airports' tables, the look script and its gate

Model: Opus. Offline: no network call in this session.

This session records D132 (the lock) before any other edit, then builds the six claim airports' AIFS tables, writes the look script, gates it at the development airports, and leaves its look mode refusing until session 138. No claim airport row valid on or after 2025-08-01 is scored, and no error is computed on one.

## Read first

- `CLAUDE.md`, `STATUS.md` and the live `DECISIONS.md`, in full.
- SPEC sections 2.5, 5.2, 8.8 (the G table) and 9 in full (the template for section 10); in section 6, only the stage D bullet.
- Archived entries, by number only: D79.1, D79.2, D82.8, D88.5 to D88.7, D89.5, D89.6, D97.4 to D97.7, D98.7, D98.10, D100 (in full), D101.1 to D101.4, D107.3, D108.3, D116.10, D125.4.
- `scripts/session136_aifs_screen.py` in full. By the parts each step needs: `scripts/session106_claim_table.py` (how claim airports' observations are loaded through session 96's `load_obs`), `scripts/session106_claim_look.py` (persistence, observed maximum, margin, half pass, verdict, daily rows, refusals, `--guard-check`), `scripts/session114_comparisons.py` (`elevation_correction`, `station_elevations`), `tests/test_frozen_scripts.py`.

## Ground rules for this session

- The pull folder `../MLwx-aifs-pull` is read only.
- Claim airports (EPWA, KATL, KDAL, RJTT, ZUUU, SBGR): their tables are built in Step 3 and read by Step 4's pipeline check on rows valid before 2025-08-01 only. For rows valid on or after 2025-08-01 only counts are printed (rows, complete case, with an observation, with persistence). No model is fitted on, no forecast is made for, and no error, MAE or difference is computed or printed for any claim airport row valid on or after 2025-08-01. No observation value is printed.
- The other six record airports (EDDM, KORD, CYYZ, ZGSZ, ZUCK, NZWN) are not touched.
- Nothing valid after 2026-07-31T23:00Z is read. No existing script, frozen script or committed data file is edited (`tests/test_frozen_scripts.py` gains one entry in Step 9; nothing else in it changes). No em-dashes in new text.
- No refusal or guard compares a made-up date with the real run date (D131.12's lesson); any test that needs a clock pins it.
- Every score at the development airports is a build-choice score on spent data (SPEC 2.5, D131.10), never a result.

## Steps

### Step 0. Preflight
Check: HEAD is `53c7b4e`; `git status --porcelain` shows only `?? docs/sessions/session-137.md`; the suite gives 484 run, 1 skipped, 0 failures; SPEC 3.4's span is unchanged (STATUS gives its SHA-256); no D132 or F181 exists in either DECISIONS file; no `session137_*` file exists; each of session 136's six tables has the SHA-256 in `data/processed/session136_aifs/table.meta.txt`; `../MLwx-aifs-pull/meta.txt` and `verify.txt` exist. Stop on any failure.

### Step 1. Record D132
Copy the block between the two marker lines below into the end of DECISIONS.md with `sed`, before any other edit. Check it byte-equal with `diff` and `cmp`, and 0 em-dashes. Stop if not equal.

### Step 2. The table builder's gate (D132.9(a))
New script `scripts/session137_aifs_look.py`, mode `--build-check`. Its table builder takes an airport's positions, weights, station elevation and observation source as inputs (session 136's builder refuses claim airports, so it cannot be imported for them unchanged). Import session 136's other functions read only where you can. Build the six development tables into a temporary folder and compare each with session 136's file byte for byte. Stop on any difference.

### Step 3. The claim tables (D132.3(a), (b), D132.9(b))
Mode `--build-claim`. Build the six claim airports' tables to `data/processed/session137_aifs/aifs_claim_<ICAO>.csv.gz` with `table.meta.txt` holding every input's and output's SHA-256. Print per airport: the station elevation used, the number of distinct height sets per grid label (more than one stops the session), each grid label's elevation constant, and per version label the counts of rows, complete-case rows, rows with an observation and rows with persistence. Then hold the six tables' SHA-256 as constants in the look script (D98.2).

### Step 4. The pipeline check (D132.9(c))
Mode `--pipeline-check`, on claim airport rows valid before 2025-08-01 only (it refuses any later row). Print per airport raw AIFS's mean error and MAE at leads 6 to 24. Stop only on a gross value (either above 8 degrees C in size). Nothing is chosen or changed from these figures.

### Step 5. The look script's gate (D132.9(d))
Mode `--gate`, development airports only. The look's code path (monthly refits, tracker, bar sets) run on session 136's six tables must reproduce `data/processed/session136_aifs/screen_scores.csv` exactly: every cell's n and MAE at full precision. Then, as a smoke test on spent data, descriptive only: the bar (both halves, per airport) and the daily-maximum descriptive figures (D132.8(a)) at the development airports, written to `data/processed/session137_aifs/gate_*.csv`. Stop on any difference from session 136's scores.

### Step 6. The refusals (D132.9(e))
Mode `--guard-check` shows each refusal of `--look`: without `--confirm-look 138`; with any development airport; with a table whose SHA-256 differs from its constant; with uncommitted changes to the script; with an existing `session138_*` output. Then run `--look` once without the flag and confirm it refuses before reading any table and writes nothing. Do not run `--look` with the flag.

### Step 7. Tests
New `tests/test_session137_aifs_lock.py`, on made-up values: persistence's k at every lead 6 to 48 (1 at 6 to 18, 2 at 24 to 42, 3 at 48) and no older value used; a half's pass (strictly lower), a tie failing, a half with no rows failing as "no rows"; the verdict (PASS only if both halves pass); the margin; the daily maximum from four 6-hourly steps, with a missing step giving no value; `R` rounded to 3 decimals; the pipeline check refusing a row valid at 2025-08-01T00:00; the airport guards; the look's refusals (in-process, without real data). Run the whole suite.

### Step 8. SPEC (D132.11)
Write SPEC section 10, "Stage D: AIFS corrected on its own (locked)", after section 9, in section 9's plain style, about 40 to 55 lines, citing DECISIONS by number: 10.1 what it forecasts, 10.2 data and the feature mapping, 10.3 the method, 10.4 how it was chosen (F180.5, F180.6, build choices never results), 10.5 the claim test (D132.4 to D132.7), 10.6 caveats (D132.10). No result. Give stage D's bullet in SPEC 6 status sentences: opened on AIFS (D130), screened (D131, F180), locked (D132), the look in session 138. Check SPEC 3.4's span is unchanged afterwards.

### Step 9. The frozen script entry and F181
When the look script is final, add its SHA-256 to `tests/test_frozen_scripts.py` with a comment citing D132.9(e), and run the whole suite. Then write F181: what was done, every check with its numbers, the claim airports' constants and counts, the pipeline check, the gate, the refusals, the look script's SHA-256 and the six claim tables' SHA-256 (in full), readings for the owner, and what was not done.

## Scope list
May create: `scripts/session137_aifs_look.py`, `tests/test_session137_aifs_lock.py`, files under `data/processed/session137_aifs/`, `notes/session-137-output.txt`.
May edit: `DECISIONS.md`, `DECISIONS-archive.md` (by the archive script only), `STATUS.md`, `SPEC.md` (section 10 and the stage D bullet only), `tests/test_frozen_scripts.py` (one entry), `scripts/README.md` and `tests/README.md` (one line each for the new files).
Nothing else. RESULTS, README, ANALYSIS, CLAUDE and `docs/PROJECT-INSTRUCTIONS.md` are not touched.

## End-of-session steps
CLAUDE.md's, in full. Live index as D132.13. STATUS overwritten as a current-only snapshot. Its stage D bullet says stage D is locked on AIFS (D132), names the look script and its SHA-256, and says the look is session 138, run once. Replace the "Readings from session 136" open question with this session's readings (keep any of session 136's still open). Add the session's new files to the Project knowledge size bullet. Update the Tests carried item's count and the frozen scripts count (eleven). STATUS ends with: "**Next planning session:** Review session 137 and commit. Then plan session 138, the look on AIFS at the six claim airports, run once (D132.4, D132.12)." Consistency-check findings go in the output file. Stop and wait for review. Do not commit.

## D132 (copy exactly; the lines between the markers)

<!-- D132 START -->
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
<!-- D132 END -->
