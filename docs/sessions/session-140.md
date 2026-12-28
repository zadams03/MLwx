# Session 140: stage E screened on development data, and locked if a blend wins

Model: Opus. Offline: no network call in this session.

This session records D136 before any other edit. It then builds three ways of combining the corrected GFS curve and the corrected AIFS curve, screens them on the six development airports' spent data, and applies D136's rules. If one is chosen, it locks stage E: the table builder, the look script and an independent checker are written, proved on spent data and frozen. The look is session 141. If none is chosen, there is no lock and no look script (D136.7). No value at the six claim airports is read.

## Read first

- `CLAUDE.md`, `STATUS.md` and the live `DECISIONS.md`, in full.
- SPEC sections 2.5, 5.2, 8.8 (the G table), 9 and 10 in full; in section 6, the stage D and stage E bullets and the closing note.
- Archived entries, by number only: D79.1, D79.2, D82.8, D88.5 to D88.7, D89.3, D89.5, D89.6, D97.4 to D97.7, D98.2, D98.7, D98.10, D100.5, D101.1, D116.10, D130.8, D131.4 to D131.9, D133.3, D133.4, F155.2, F180.4 to F180.6.
- `scripts/session137_aifs_look.py` in full. By the parts each step needs: `scripts/session136_aifs_screen.py` (`d89_6`, `d89_lines`, `terrain`, `features`), `scripts/session104_curve_cv.py` (`score_part`, `correct`, `split_rows_leads`, the day functions), `scripts/session106_claim_look.py` (`load_rows`, `tables_of`, the persistence functions, `daily_rows`, `margin`), `scripts/session97_stagec_cv.py` (`fit_predict`), `tests/test_frozen_scripts.py`, `tests/test_pinned_files.py`.

## Ground rules for this session

- **The claim airports (EHAM, KMIA, KSEA, OEJN, WSSS, SAEZ).** Their files are hashed as bytes in Step 8 and never opened: no row, count or value of theirs is read, in `../MLwx-aifs-pull2`, `../MLwx-live-build/tables` or `data/raw`. No table is built and no model is fitted there.
- The other airports already used for a claim (EDDM, KORD, CYYZ, ZGSZ, ZUCK, NZWN, EPWA, KATL, KDAL, RJTT, ZUUU, SBGR) are not touched.
- `../MLwx-aifs-pull`, `../MLwx-aifs-pull2`, `../MLwx-stagec` and `../MLwx-live-build` are read only. Session 139's `--verify` is not run: it writes into `../MLwx-aifs-pull2` (D136.2).
- Nothing valid after 2026-07-31T23:00Z is read. No existing script or committed data file is edited (D116.10). A new script checks the SHA-256 of every script of this repo it imports directly.
- Every score is a build-choice score on spent data (SPEC 2.5), never a result. D136's rules decide; nothing is tuned, and no method, weight, field or setting outside D136 is tried.
- Large prediction files go to the new folder `../MLwx-stagee/`, with their SHA-256 in a meta file committed in the repo. Every output file is written once and never overwritten.
- No em-dashes in new text. No guard compares a made-up date with the real date (D131.12).
- Never run a write-once step in a command chain after a test or a check: run the check alone, read its own exit code (not that of a pipe or `tail`), then run the step (F183.9(3)).

## Steps

### Step 0. Preflight
HEAD is `a0ea2523c7026b0c028ee120cc4396231710c810`; `git status --porcelain` shows only `?? docs/sessions/session-140.md`; the suite gives 574 run, 1 skipped, 0 failures; SPEC 3.4's span is unchanged (STATUS gives its SHA-256); no opening line of D136 or F185 in either DECISIONS file; no `session140_*` file under `scripts/` or `data/processed/`, and no `../MLwx-stagee`; `../MLwx-aifs-pull2/verify.txt` ends with `VERIFY PASS` and says 2,084 of 2,084 cycles; the six development prediction files in `../MLwx-stagec/analysis112/` have the SHA-256 its `meta.txt` gives; session 136's six development tables have the SHA-256 session 137's script holds. Stop on any failure.

### Step 1. Record D136
Copy the block between the two marker lines at the end of this prompt to the end of DECISIONS.md with `sed`, before any other edit (match the markers as whole lines; the markers are not copied; the block's first line is empty and is copied too). Check it byte-equal with `diff` and `cmp`, and 0 em-dashes.

### Step 2. Small fixes (D136.14)
(a) In README's Limitations and RESULTS section 11, the bullet "**GFS version 16 only.**": in both files replace "All the data is from version 16." with "All the GFS data is from version 16." Nothing else on those lines changes. RESULTS 7.5's "All data is GFS version 16" is about stage C, is true, and stays.
(b) In `tests/test_pinned_files.py`, add a second dictionary for the range test with `src/mlwx/ranges.py` at `096ddaae6cd5143ebd59d1e458fb946e7599cd7856289b2194008d284d2fe067` and a test for it, citing D136.14. The seven files and their tests do not change.

### Step 3. The core script and its gates
New `scripts/session140_stage_e.py`: the building blocks that both the screen and the look will use, on inputs given as arguments, with a guard that refuses every airport outside the six development airports in every mode of this script. Mode `--gate`, development airports only:
- (a) The GFS curve (D136.3(a)) from stage C's tables equals `../MLwx-stagec/analysis112/pred_<ICAO>.csv.gz`, period 2025-26, `baseline` and `curve`, on every scored and extra row, at full precision. Expected: 66,984 rows per airport less those with incomplete features.
- (b) The AIFS curve (D136.3(b)) from session 136's tables: its baseline equals the `incumbent` column of `structure_predictions.csv.gz` on every scored row, and every cell's n and MAE equal `screen_scores.csv`.
- (c) The end of the window: exactly 38 hourly rows per airport have no blend because the later AIFS step lies after 2026-07-31T23:00Z (D136.4(c)). List any other row with no blend, by reason.
Stop on any difference.

### Step 4. Tests of the core, before any blend is scored
New `tests/test_session140_stage_e.py`, on made-up values: the shift at leads 3 to 5, at a 6-hourly lead, between two, and with one of its two steps missing (no value); the learned weight with no past error (one half), against a hand calculation with a few errors, held within 0 and 1, pooled over cycle hours, and an error valid exactly at the cycle not used; the AIFS inputs missing before 2025-02-26 and the temperature input being AIFS minus GFS; no training row valid at or after its month's start; D89.6 at its edges (exactly 1 percent fails, a tie at an airport does not count as lower); each branch of D136.7, one case each, including both challengers passing and none passing; the daily maximum's gate; the airport guard. Run the whole suite. Stop on a failure.

### Step 5. The screen (D136.5 to D136.8)
Mode `--screen`. Compute the three methods and the descriptive run at the six development airports, write the predictions to `../MLwx-stagee/screen_pred_<ICAO>.csv.gz`, then score. Print and write to `data/processed/session140_stage_e/` (`screen.txt`, `screen_scores.csv`, `screen_descriptive.csv`, `screen.meta.txt`): the row counts of both sets, each D89.6 comparison that D136.7 needs with its three parts, the branch taken, the chosen method or "none", and the daily maximum's comparison. Comparisons that D136.7 does not use are printed too, labelled descriptive.

### Step 6. The branch
- **None chosen:** skip Steps 7 to 11. In Step 12 edit SPEC's stage E bullet only. Write F185 and go to the end-of-session steps. Do not suggest or try a fourth method; readings for the owner go in F185.
- **One chosen:** go on. Its name and the daily maximum's outcome become constants in the look script.

### Step 7. The look script (D136.9 to D136.12)
New `scripts/session140_stage_e_look.py`, importing the core script after its SHA-256 check. The core's development-airport guard stays; the look script has its own guard for the six claim airports. Modes:
- `--build-check` (D136.12(a)): development tables rebuilt from the first pull equal session 136's six byte for byte, and EGLC's rebuilt from `../MLwx-aifs-pull2` equals session 136's EGLC table byte for byte.
- `--gate` (D136.12(b)): the look's whole path at the six development airports; the chosen method's hourly and 6-hourly MAEs equal Step 5's exactly. Writes the bar, verdicts, days and descriptive figures to `data/processed/session140_stage_e/gate_*`, and its predictions to `../MLwx-stagee/gate_pred_<ICAO>.csv.gz` with every column the checker needs: cycle, lead, valid time, observation, raw GFS, the GFS baseline and curve, the AIFS baseline and curve, the chosen method's own baseline and curve if it is C, the weight if it is B, the 6-hourly blend, the shift, the blend, and hourly persistence.
- `--build-claim --confirm-build 141`, `--pipeline-check` and `--look --confirm-look 141`: written now, run in session 141 only.
- `--guard-check`: shows every refusal of D136.12(e), with no claim file opened.
The expectation for each verdict (D136.11) is worked out from the gate's own verdicts and held as a constant, with a test that it follows D136.11's rule.

### Step 8. The claim inputs, by hash only (D136.12(c))
Write `data/processed/session140_stage_e/claim_inputs.csv` (path, bytes, sha256), reading files as bytes: from `../MLwx-aifs-pull2`, `meta.txt`, `verify.txt`, the two positions files, and for each of the 521 days `manifest.csv.gz` and the six claim airports' `aifs_<ICAO>.csv.gz` (3,651 files); the 12 `onboard_*` tables of the six airports, each equal to its value in `data/processed/session111_new_tables.csv`; the 36 `data/raw/iem_asos_<id>_*_routine.csv` files of the six airports (ids from `session90_airports.csv`: EHAM, MIA, SEA, OEJN, WSSS, SAEZ); `session90_airports.csv` and `session91_pull_airports.csv`. Expected: 3,701 files. The look script holds this file's SHA-256 as a constant. Stop on a missing file or a different count.

### Step 9. Tests of the look
New `tests/test_session140_look.py`, on made-up values: each part of each verdict (strictly lower passes, a tie fails, no rows fails as "no rows"); the main verdict needing all three parts; margins; the claim's three sentences; the expectation rule at 6 of 6 and below; persistence as D100.5 at every lead 3 to 48; the daily maximum left out of the claim when its gate failed; each refusal, in-process, without real data. Then run `--guard-check`, and run `--look` and `--build-claim` once each without their flags: both must refuse before opening any claim file and write nothing. Run the whole suite.

### Step 10. Freeze
When the core and the look script are final, add both SHA-256 to `tests/test_frozen_scripts.py`, citing D136.12(e), and correct its count and docstring. Run the whole suite. Neither script changes after this. If Step 11 shows a fault in one of them, stop and report.

### Step 11. The independent checker (D136.12(d))
Start one fresh agent. Give it only: D136.3 to D136.6 and D136.9 to D136.11; the texts of D97.4 to D97.7, D98.10, D100.5 and D82.8; the name of the chosen method; the paths and column names of `gate_pred_<ICAO>.csv.gz`, of stage C's development tables, and of the gate's bar and verdict files (their names and columns, not their contents). It must not open any script of this repo. With the standard library and numpy it writes `scripts/session140_independent_check.py`, modes `--rehearse` (development airports) and `--claim` (session 141's files; it refuses if they are not there). From the saved baselines and the tables' observations it re-derives: both drift corrections, the learned weights if used, the shift and its interpolation, hourly persistence, the observed and forecast daily maxima, every MAE, margin and part, and the verdicts. It fits no model. Then run `--rehearse` and compare with the gate's files: counts and verdicts equal, the rest within 1e-9. A disagreement stops the session; never edit its numbers. Then add its SHA-256 to `tests/test_frozen_scripts.py` as well (fifteen in all).

### Step 12. SPEC
If locked: write section 11, "Stage E: corrected GFS and corrected AIFS combined (locked)", after section 10, in section 10's plain style, about 45 to 60 lines, citing DECISIONS by number: 11.1 what it forecasts, 11.2 data, 11.3 the method (the chosen one only), 11.4 how it was chosen (build choices, never results), 11.5 the claim test with its verdicts and expectations, 11.6 caveats (D136.13). No result. Give stage E's bullet status sentences and name section 11 in section 6's closing note. If not locked: status sentences in the bullet only. SPEC 3.4's span stays unchanged.

### Step 13. F185
At most about 40 lines: the gates; the screen (both row counts, each comparison D136.7 used, the branch and the choice); the daily maximum's outcome; the look script's gate and the development airports' verdicts, labelled as build-choice figures; the expectations that follow; the refusals; the independent check; every new script's SHA-256 and that of `claim_inputs.csv`, in full; readings for the owner; what was not done.

## Scope list
May create: `scripts/session140_stage_e.py`, `scripts/session140_stage_e_look.py`, `scripts/session140_independent_check.py`, `tests/test_session140_stage_e.py`, `tests/test_session140_look.py`, files under `data/processed/session140_stage_e/`, `notes/session-140-output.txt`; outside the repo, files under `../MLwx-stagee/`.
May edit: `DECISIONS.md`, `DECISIONS-archive.md` (by the archive script only), `STATUS.md`, `SPEC.md` (section 11, the stage E bullet and section 6's closing note only), `README.md` and `RESULTS.md` (the one sentence each of Step 2), `tests/test_pinned_files.py` (Step 2), `tests/test_frozen_scripts.py` (Steps 10 and 11), `scripts/README.md`, `tests/README.md` and `data/README.md` (the lines for the new files).
Nothing else. ANALYSIS, CLAUDE, `docs/PROJECT-INSTRUCTIONS.md`, `src/` and `deploy/` are not touched.

## End-of-session steps
CLAUDE.md's, in full. Live index as D136.16. STATUS overwritten as a current-only snapshot, about 10 KB at most:
- Stage E's section says the second pull is accepted and `../MLwx-aifs-pull2` is read only, and gives the screen's outcome. The pull's commands go. If locked, it names the chosen method, the scripts and the look (session 141, run once).
- The open question "All the data is from version 16" goes. The tests' count, the frozen scripts' count and the pinned files are updated.
- It ends, if locked, with: "**Next planning session:** Review session 140 and commit. Then plan session 141: the claim tables built by the committed builder, then stage E's look, once (D136.10, D136.15)." If not locked, with: "**Next planning session:** Review session 140 and commit. Then the owner rules on stage E's next step (D136.7)."

Consistency-check findings go in the output file. Stop and wait for review. Do not commit.

## D136 (copy exactly; the lines between the markers)

<!-- D136 START -->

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
<!-- D136 END -->
