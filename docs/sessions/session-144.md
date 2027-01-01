# Session 144: the live blend's training tables, monthly refit, template, dry run, and its test's scoring script, frozen

Model: Opus. Network: Steps 3 (one day's pull), 5 (gate c), 6 (IEM and, if needed, AIFS) and 8 (dry run). Everything else is offline.

This session makes the live blend ready to deploy. It records D140, finishes the AIFS pull to 31 December 2026, builds the base training tables for 49 airports, writes the monthly refit and its workflow for the private repo MLwx-models, fits January 2027 locally, updates MLwx-live's template, does a dry run, and writes, gates, independently checks and freezes the scoring script of D139.11's test. Nothing is deployed, and no 2026-27 value is scored.

## Read first

- `STATUS.md` and the live `DECISIONS.md`, in full.
- SPEC sections 2, 10.2, 10.3 and 11.
- Archived entries, by number only: D79.1, D79.2, D88.7, D98.10, D100.5, D117.5, D123.2 to D123.4, D125.2 to D125.4, D126.3, D134.7, D136.3, D136.4, D136.10, D136.12(d), F152.7, F183.2, F183.3.
- `src/mlwx/`: `aifs.py`, `aifs_refit.py`, `blend.py`, `runner.py`, `observations.py`, `tables.py` in full; `page.py`, `baseline.py`, `dailymax.py`, `prediction_log.py` and `records.py` as needed.
- `scripts/session143_aifs_backfill.py` (docstring, `pull`, `run_verify`); `scripts/session129_live_score.py` and `scripts/session139_range_score.py` in full before Step 9; `scripts/session140_stage_e_look.py` (how the bar and its observations are built) and `scripts/session142_fill_and_weights.py` (`read_pred`, `day_rows`) by function.
- `tests/test_live_blend.py` (the hand-run gates), `tests/test_live_template.py`, `tests/test_pinned_files.py`, `tests/test_frozen_scripts.py`, and in `tests/test_mosmix_saver.py` the class `TestWorkflow`.
- `deploy/mlwx-live/` and `deploy/mlwx-mosmix/.github/workflows/save.yml`.

## Ground rules for this session

- No value valid on or after 2026-08-01 is scored: no error, bias or MAE of any forecast, by any script, test or by hand. Steps 6 and 8 fetch observations from 2026-27 only as the frozen method needs them: to fit models and to move the trackers (D139.3). Never print an observation, a tracker's b or a difference between a forecast and an observation from that time. Counts, hashes and row totals may be printed.
- The seven pinned files and `src/mlwx/ranges.py` do not change. The fifteen frozen scripts are not edited, and no look is run. Existing scripts are imported after a SHA-256 check, never edited.
- `../MLwx-aifs-pull`, `../MLwx-aifs-pull2`, `../MLwx-stagee`, `../MLwx-stagec` and `../MLwx-live-build` are read only. `../MLwx-aifs-pull3` is written only in Step 3. `../MLwx-live`, `../MLwx-mosmix` and everything on GitHub are not written at all.
- Nothing is chosen on a score. The method is D139's and SPEC 11.3's, unchanged.
- No em-dashes in new text.

## Steps

### Step 0. Preflight
Stop on any failure. Check:
- HEAD is `546b11b0eaef870ada3bdcb35c572f9dacc19273`; `git status --porcelain` shows only `?? docs/sessions/session-144.md`.
- The suite gives 701 run, 1 skipped, 0 failures.
- No D140 or F189 opening line in either DECISIONS file. No `data/processed/session144_*`, no `deploy/mlwx-models` and no `../MLwx-aifs-live-build` exist.
- In `../MLwx-aifs-pull3`, `meta.txt` and `verify.txt` have the SHA-256 in D140.3, and there are 154 finished days.
- The twelve `../MLwx-stagee` files `screen_pred_*` and `look_pred_*` have the SHA-256 held in `scripts/session142_fill_and_weights.py`.
- SPEC lines 262 to 293 (section 3.4's span): 2,050 bytes, SHA-256 `a02cbe9e03b52d881fab01c7ec3c9612effdaa5d049e97cd0e0ba369803e9ef9`.
- Python 3.12.2, numpy 2.5.2, lightgbm 4.7.0.

### Step 1. Record D140
Copy the block between the two marker lines at the end of this prompt to the end of DECISIONS.md with `sed`, before any other edit (match the markers as whole lines; the markers are not copied; the block's first line is empty and is copied too). Check it byte-equal with `diff` and `cmp`, and 0 em-dashes. Stop if not equal.

### Step 2. Small edits
Quoted text is copied as given, wrapped at about 78 characters.
1. SPEC 11.9, at its end: "How the monthly refit gets its rows and observations, and what happens when some are missing, is in DECISIONS D140.4 to D140.7; how the test reads the logged files is in D140.10."
2. `docs/PROJECT-INSTRUCTIONS.md` section 8, a new last bullet: "**Redeploys.** For every redeploy the planning chat gives Zac each changed deploy file (`live.yml`, `refit.yml` and the like) whole, with its `SET-AT-DEPLOY` values filled in, ready to paste, never as single lines. It parses the file as YAML first. Steps are given one at a time (D140.9)."
3. `tests/test_mosmix_saver.py`: PyYAML reads the key `on` as True. Make `test_parses_as_yaml_if_a_parser_is_installed` accept either key. Check it with PyYAML installed by `pip install --target` into a folder under `$TMPDIR`, put on `PYTHONPATH` for that run only; the project's `.venv` does not change. Without PyYAML it still skips.
4. `tests/test_pinned_files.py`: the docstring says the files stay pinned until the looks of D139.11's test are done too (D140.11). No hash changes.

Check: section 3.4's span is unchanged (lines and SHA-256). `git diff --stat` shows only the intended files.

### Step 3. The pull to 31 December
Run `.venv/bin/python scripts/session143_aifs_backfill.py --pull --days 2026-12-31 --workers 8 --outdir ../MLwx-aifs-pull3`, then `--verify` with the same `--outdir`. Check: VERIFY PASS, 155 days, 50,840 messages, no gap. Record the new SHA-256 of `meta.txt` and `verify.txt`. If the day cannot be fetched, stop.

### Step 4. The base tables
New `scripts/session144_aifs_base.py`, offline, writing once to `../MLwx-aifs-live-build/base/` (outside the repo).
- **Rows:** for each of the 49 airports, `rows/aifs_<ICAO>.csv.gz` with `aifs.ROW_COLUMNS`, every cycle from 2025-02-26 00z to 2026-12-31 18z and leads 6 to 48 every 6 hours, built with `aifs.features` and the airport's elevation constant, exactly as `aifs.build_rows` makes a live row. Cycles before 2026-07-30 00z come from the first or second pull, whichever holds the airport; later ones from the third. Deterministic gzip, as `tables.table_bytes`.
- **Observations:** `obs_base.csv.gz` (airport, valid_utc, obs_c, report_utc), every valid hour the rows need up to 2026-07-31T23:00Z, from the committed raw IEM files by the record's pairing (`ReportSet(live=False)`), empty where there is none.
- **`manifest.txt`** (SHA-256 and name of each file), and `data/processed/session144_aifs_base.csv` (airport, file, rows, first and last cycle, SHA-256) with a meta file naming the three pulls' `meta.txt` and `verify.txt` SHA-256. The manifest's SHA-256 is held as a constant in `src/mlwx/aifs_monthly.py` (Step 5) and checked by a test (D98.2).
- **Expected:** 674 days, 2,696 cycles and 21,568 rows per airport, 1,056,832 in all (planning-chat count, from dates only). Report any cycle or row not there; a difference that is not explained stops the session.
- **Gates.** (a) At the 12 stage E airports, every row of the saved AIFS tables (199,632) equals the base table's in every shared column, and so does every observation. (b) `aifs_refit` on the base tables, read back from disk, gives for month 2026-07 at EGLC and EHAM the saved baselines at every row (956 each). (c) The smallest cell for a refit at 2026-08-01 is 366 at RCSS and at least 495 at the other 48.

### Step 5. The monthly refit
New `src/mlwx/aifs_monthly.py`, run as `python -m mlwx.aifs_monthly`. It changes nothing in how `aifs_refit` fits. Modes:
- **`--run --month YYYY-MM --base DIR --store DIR --live DIR --previous DIR|none --out DIR`** (D140.4 to D140.7).
  1. Check the base against its manifest constant.
  2. List every cycle after the base's last one that has a lead-6 row valid before the month's first day. For each, in this order: the live tool's file `aifs/YYYY/MM/aifs_*.csv` in `--live`; the store's file of the same name in `--store`; a fetch with `aifs.fetch_cycle` and `aifs.build_rows`, then written once into the store in the live tool's own file form. A file must have the right columns, one cycle, and 49 airports with 8 leads each; otherwise it is an error, not a gap.
  3. Observations from 2026-08-01 on: fetched fresh from IEM, one request per airport, from 2026-07-31 to the month's first day, each reply checked for its header (`runner.check_iem_reply`) and paired by the live rule. Earlier ones from the base. The replies are saved unchanged.
  4. A cycle that cannot be fetched, or that fails the guard: on day 1 of the month the run fails (exit 2, nothing published, what was fetched stays in the store); from day 2, or for a past month, it goes on without it and lists it with its reason.
  5. Fit with `aifs_refit.refit`. If `--previous` holds the month before, no cell may have fewer rows than it had then: otherwise exit 3 and nothing is published.
  6. Write, for publishing: `aifs-models.tar` (the folder `YYYY-MM/`), `aifs-inputs.tar` (the IEM replies with a `requests.csv`, the rows used after the base, and `cycles.csv`: each cycle after the base, where its rows came from, SHA-256, or why it is missing) and `notes.md` (month, models' manifest SHA-256, base manifest SHA-256, code commit, airports fitted and left out, the smallest cell, missing cycles). No observation value and no error in the printed output or the notes.
- **`--check-cycle YYYYMMDDHH --base DIR`:** fetch that cycle as the live tool does and compare its rows with the base's at 49 airports, every column. Prints counts, the source served, bytes, seconds and PASS or FAIL.
- **`--reproduce DIR --base DIR`:** from a downloaded pair of tars and the base, offline: fit the month again from the saved inputs and compare. Exact: `counts.csv` equal, and every pack's uncompressed contents equal (gzip's own bytes may differ between machines). Prints PASS or FAIL. Tests must include a changed input and a changed model that make it FAIL.

New `deploy/mlwx-models/`: `.github/workflows/refit.yml`, `README.md`, `requirements.txt` (the same pins as MLwx-live's) and `.gitignore`. The workflow:
- Schedule `25 1,7,13,19 1-3 * *`, and by hand with two inputs: `month` (default: the current UTC month) and `check_cycle` (default `2026123100`; empty to skip; scheduled runs skip it).
- Its first step ends the job in success if the Release `aifs-models-<month>` is already there, before anything is installed. A Release is never overwritten or deleted.
- `MLWX_COMMIT: "SET-AT-DEPLOY"`, the same action majors and Python version as `live.yml`, one run at a time, `contents: write`, this repo's own `github.token`, no new secret. MLwx and MLwx-live are public and cloned read only, MLwx-live at depth 1.
- It downloads the base (Release `aifs-base-2026-12`, asset `aifs-base.tar`) and the month before's models if there are any; runs `--check-cycle` if given; runs `--run`; commits and pushes new store files under `aifs/` whatever the outcome; and only on success makes the Release with both tars and the notes in one `gh release create`. If cycles were left out, the job is made to fail after publishing, so the owner is told.
- Tests in a new `tests/test_aifs_monthly.py`, offline and on made-up values: the source order, a cycle in two places, the day 1 and day 2 rules, a guard failure, a wrong file, the fewer-rows rule, both failing cases of `--reproduce`, no row valid on or after the month's first day used, and the workflow's text and shell steps in the way `test_live_template.py` does it. All three workflow templates are parsed as YAML if a parser is installed.
- **Gates.** (a) With a temporary copy of the base cut after the cycles of 2026-05-31 (rows only, its own manifest), and the cycles of June 2026 given as live files and store files made from the real pull rows, a run for 2026-07 at EGLC and EHAM gives the same models as Step 4 (b)'s. Its observations are all in the base, so it asks IEM for nothing. (b) `--reproduce` on its output: PASS. (c) Network: `--check-cycle 2026123100` PASS at 49 airports.

### Step 6. December 2026 and January 2027, fitted locally
Run `--run --month 2026-12` with the base, an empty store, a fresh clone of MLwx-live in `$TMPDIR` and no previous month, then `--run --month 2027-01` with December as the previous month, into `../MLwx-aifs-live-build/2026-12-local/` and `2027-01-local/`; then `--reproduce` on January's. December's is needed because the dry run's first cycles are from December, and a cycle never gets a later month's models. Counts only. Check, for each: 49 airports fitted, no cell below 365, no missing cycle, and the base covers every cycle needed. Report the smallest cells, time and size. Both sets are for the dry run only: the live ones are made on GitHub (D140.5), from January on. Also pack `../MLwx-aifs-live-build/aifs-base.tar` for the owner, and give its size and SHA-256.

### Step 7. MLwx-live's template and page
Edit `deploy/mlwx-live/` (`live.yml`, `README.md`, `.gitignore`) and `tests/test_live_template.py`.
1. **Models.** New steps find the newest two Releases named `aifs-models-YYYY-MM`, not later than the current UTC month, in `MODELS_REPO` with the read-only token, and put both months in `aifs-models/`, cached, with an older cache as the fallback. Two months, because a cycle of the last day of a month can be issued after the next one's models are there. These steps never fail the job and never stop the runner: `aifs-models/` is always made, and the runner is always called with `--aifs-models aifs-models`. With an empty folder the GFS pass works as before and the run ends red (exit code 4).
2. **The skip step.** A change of only `last_run.at` in `state/tracker_gfs.json`, in `state/tracker_blend.json` or in both commits nothing and publishes nothing. Anything else, a new `tracker_blend.json` included, does.
3. **The commit step** also adds `blend/` and `aifs/` if they are there. `.gitignore` gets `aifs-models/`.
4. **The failure step** names exit code 4 (an unexpected error in the blend; today's curve was issued).
5. **The header comment and README:** the blend, its files and columns, its state file, the models' months, late or missing AIFS, and that it is under test with no accuracy figure. Keep the two `SET-AT-DEPLOY` lines exactly as they are.
6. **The page** (`blend.page_view`, `page.py`): the blend's note also says which month's AIFS models were used, and says so plainly if it is not the cycle's own month. Nothing else on the page changes. Without a blend the page stays byte-equal to today's.

Tests: the skip step on all combinations of the two state files; the commit step in a temporary git repo with and without the new folders; the finding of the two months on made-up lists (none, one, many, a later month, other tags); an empty `aifs-models/` leaves the GFS files byte-equal and gives 4.

### Step 8. Dry run
In `$TMPDIR`, with a fresh clone of MLwx-live reset to its newest commit that is at least 42 hours old. Nothing is pushed.
- Run `python -m mlwx.runner` as the workflow does, with `../MLwx-live-build/models-49` and Step 6's two months of models in one folder, at seven values of `--now` 6 hours apart, the last one the current time. So the blend starts at one cycle and goes on for more than a day, and its trackers get their first errors. Each cycle uses its own month's models.
- Check: each run's exit code is 0 or 2; the blend's files have 49 airports, 46 leads, the 8 AIFS steps filled and no empty blend value; every `maximum` is `read_off` plus `b_max`; `gfs_curve` equals the GFS log's `corrected`; no error was used whose observation is not from before its cycle; a further run at the same time makes nothing new. For every cycle also in the public log, `raw_gfs` and `baseline` are equal at every row.
- Run the template's own skip and commit steps on the result in that clone, without the push.
- Look at the page: save one screenshot of an airport with the blend to `$TMPDIR` and check the third line, the column, the labels and the models' month.
- Report the time per blend cycle, IEM requests, and the size per cycle of the new files, plain and packed by git.
- No value is printed. If the newest AIFS cycle is not there yet, waiting (exit code 2) is the right outcome, and it is reported.

### Step 9. The test's scoring script (D139.11, D140.10)
New `scripts/session144_blend_score.py`. It implements D139.11 with D140.10's readings and adds no rule. It imports sessions 129's and 139's scripts after a SHA-256 check and uses their periods, history check, log reader, observations, persistence, margins, saved-look check and refusals; it has no network code. Blend and maximum files are read by its own reader, with its own copy of their columns (a test checks that they equal `blend.py`'s).
- **Modes:** `--inventory LIVE_CLONE` (D139.11(a) and (h), no observation); `--gate`; `--score LIVE_CLONE --period A|B --first-v17-cycle YYYYMMDDHH|none --first-blend-cycle YYYYMMDDHH`, which writes `data/processed/blend_test_period_<P>/` once. `--score` is not run in this session.
- **It refuses,** before any score, unless: the script is committed and unchanged; the live test's look for the same period and the same v17 cycle is there and intact (session 139's check); session 129's inventory passes; the blend files pass D140.10(b) and (c); this run's GFS rows and days equal the live test's at all 49 airports (session 139's `row_differences`); and its output folder does not exist.
- **Gate, spent data only** (a code check, never a result). Made-up logs in MLwx-live's form, written by the live writers into a temporary git repo, from the twelve `../MLwx-stagee` prediction files, in two setups of six airports each, for the cycles of 2025-08-01 to 2026-07-31. (a) With `b_max` 0: every n, MAE, margin and pass equals `data/processed/session140_stage_e/gate_bar.csv` and `data/processed/session141_stage_e/look_bar.csv`, 42 rows each, at full precision. (b) With session 143's `b` (`session143_daily_max/days.csv`): the blend's daily n and MAE equal `scores.csv`'s `mae_corrected` at 12 of 12. Output to `data/processed/session144_gate/`, labelled as a code check.
- **Tests,** `tests/test_session144_blend_score.py`, on made-up files: a changed, deleted or second blend file; a blend file without its maximum file; a `gfs_curve` that differs from the log; a cycle with no blend, with and without a reason; an airport with no models; an airport with no rows; a tie; an older month's models; both periods around a made-up v17 cycle; each refusal.
- **Independent check (D133.7(e)).** Start a fresh agent. Give it only: D139.11 and D140.10, SPEC 11.3 and 11.5, D98.10 and D100.5, the file forms, and the paths of the gate's made-up logs and observations. It does not see the scoring script or its output. It writes `scripts/session144_independent_check.py`, which works out the 84 bar rows and 36 verdicts itself and only then compares them with the gate's files. Agreement: every n and pass equal, every other number within 1e-9. A disagreement stops the session at this step.
- **Freeze.** Both scripts' SHA-256 go into `tests/test_frozen_scripts.py` (seventeen). After that they are not edited.

### Step 10. F189 and records
- F189, at most about 40 lines. It opens by saying that nothing in it is a claim and that no 2026-27 value was scored. Then: the pull's last day and its new SHA-256; the base tables and gates; the refit and its gates; January's local fit in counts; the template; the dry run; the scoring script, its gate and the independent check; **the owner's steps** (below); what was not tested; readings for the owner; SHA-256 of the committed data files and new scripts; what was not done.
- **The owner's steps,** in F189, each with what to expect: (1) in MLwx-models, a Release `aifs-base-2026-12` with `aifs-base.tar`, its SHA-256 checked; (2) the files of `deploy/mlwx-models/` copied there, with `MLWX_COMMIT` set; (3) the refit run by hand for 2027-01, with its cycle check; (4) both tars downloaded, and `--reproduce` run here: it must say PASS, or nothing is redeployed (D140.5); (5) MLwx-live redeployed from the whole template; (6) the first blend cycle looked at, by counts and labels only.
- `scripts/README.md`, `data/README.md` and the template's README entries for what is new.

## Scope list
May create: `scripts/session144_aifs_base.py`, `scripts/session144_blend_score.py`, `scripts/session144_independent_check.py`, `src/mlwx/aifs_monthly.py`, `deploy/mlwx-models/` (four files), `tests/test_aifs_monthly.py`, `tests/test_session144_blend_score.py`, `data/processed/session144_aifs_base.csv` and its meta file, `data/processed/session144_gate/`, `notes/session-144-output.txt`. Outside the repo: `../MLwx-aifs-live-build/`, and Step 3's day in `../MLwx-aifs-pull3`.
May edit: `src/mlwx/blend.py` (`page_view` only), `src/mlwx/page.py`, `deploy/mlwx-live/README.md`, `.gitignore` and `.github/workflows/live.yml`, `tests/test_live_template.py`, `tests/test_live_blend.py` (only for the page's new text), `tests/test_mosmix_saver.py`, `tests/test_pinned_files.py` (docstring), `tests/test_frozen_scripts.py`, `SPEC.md` (11.9), `docs/PROJECT-INSTRUCTIONS.md` (section 8), `DECISIONS.md`, `DECISIONS-archive.md` (by the archive script only), `STATUS.md`, `scripts/README.md`, `data/README.md`.
Nothing else. If a fix to `aifs.py`, `aifs_refit.py`, `runner.py` or the rest of `blend.py` turns out to be needed, stop and report it.

If Step 9 stops, finish Step 10 and the end steps, and say so first in F189: the blend is then not redeployed. If Step 4, 5, 6, 7 or 8 stops, go on with Steps 9 and 10 only, and say first in F189 that the blend is not redeployed.

## End-of-session steps
CLAUDE.md's, in full. Live index as D140.13. The citation test fails between Step 1 and F189, on D140's forward citation: that is expected. In STATUS:
- What is live: MLwx-live `4786c95` with `MLWX_COMMIT` `546b11b`, since 2026-12-31, with the 48-hour catch-up. The blend is ready but not live, and what it still needs is the owner's steps of F189.
- The scheduler line: after that redeploy the question is reopened only if another cycle is lost (D139.9).
- "Pre-registered tests": the blend test's script is written, gated, checked and frozen; its look runs after the live test's look for the same period. The pinned files stay until its looks too.
- Seventeen frozen scripts; the new test count; section 3.4's line numbers.
- The monthly refit: its schedule, and its rules in D140.4 to D140.7.
- It ends with: "**Next planning session:** Review session 144 and commit. Then the owner's steps of F189, one at a time: the base tables, the refit workflow, January's refit and its check, and the redeploy with the blend. Then plan session 145: record the redeploy and the first blend cycle, and open stage H's named candidate (D131.11)."

Consistency-check findings go in the output file. Stop and wait for review. Do not commit.

## D140 (copy exactly; the lines between the markers)

<!-- D140 START -->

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
<!-- D140 END -->
