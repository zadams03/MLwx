# scripts/: the project's code

This folder holds all of the project's code, one script per job, named by the session that
wrote it. A reader will care most about the scripts behind the headline results. The tables
below list them by result. They include the one-look tests, the cross-validation that chose
how the hourly curve is built, the claim look, and the scripts that draw the figures. Some
scripts are **frozen**. Each carries a test whose rules were fixed in writing first, so it is
never edited: that way the test stays exactly as it was fixed. A test checks the SHA-256 (a
file fingerprint) of every frozen script. The map of sessions to scripts, and the scripts to
run only in a clone, are kept as an index for auditors, with their record numbers.

## How the scripts are named and run

A script named `sessionNN_*.py` was written in session NN. That session's prompt is
`session-NN.md` in [../docs/sessions/](../docs/sessions/), and its saved output is in
[../notes/](../notes/README.md). Run a script from the repo root with the project's own
Python:

```
.venv/bin/python scripts/<name>.py
```

The names and paths are kept as they are. The record (DECISIONS, SPEC and the saved outputs)
cites the scripts by path, and later scripts check earlier ones by SHA-256 before they import
them (for example, `session97_stagec_cv.py` checks `session62_reserved_confirm.py` against its
recorded fingerprint). Renaming or editing a script would break that chain.

## Scripts to run only in a clone

- `session63_join_equivalence_check.py` and
  `session63_wiring_scratch_check.py` rewrite their committed output
  files in `../notes/` each time they run:
  `session63-join-equivalence-check-output.txt` and
  `session63-wiring-scratch-check-output.txt`. Run them only in a
  temporary clone; the committed notes files are not edited (C11, D116.9).
- `session76b_check_a.py` and `session76b_check_b.py` are write-once:
  each stops if its two output files in `../data/rebuild/session76b/`
  already exist (`check_a_rno_decoded_values.csv`,
  `check_a_rno_compare.csv`, `check_b_ksfo_point_temps.csv` and
  `check_b_ksfo_monthly.csv`). To run them again, use a temporary clone,
  move those four committed files aside, run the checks, and compare each
  new file with its committed copy by `cmp` (D119.2, F168.5).

## Frozen scripts: never edited

| script | what it is | entry |
|---|---|---|
| `session39_sealed_test.py` | the richer method's sealed test (F94) | D62.3(a) |
| `session48_reserved_year.py` | the reserved-year guard (D51) | D62.3(a) |
| `session60_combine_design.py` | the pre-registered feature-combination sweep design (D57) | D62.3(a) |
| `session62_reserved_confirm.py` | the selected method's confirmation on the reserved year (F109) | D62.3(a) |
| `session77_ksfo_looks.py` | KSFO's two looks (F119) | D70.6 |
| `session86_forward_build.py` | the 2026-27 forward test's data build (F128) | D91.2 |
| `session87_forward_competitors.py` | the 2026-27 NBM and MOS fetch (F129) | D80.1, D91.2 |
| `session87_forward_score.py` | the 2026-27 scoring script (F129) | D80.1, D91.2 |
| `session129_live_score.py` | the live test's scoring script (F172); not yet run on live forecasts | D123.2, D125.4 |
| `session129_stageb_gate.py` | the wrapper that runs session 86's gate again (F172.7) | D123.5, D125.4 |
| `session137_aifs_look.py` | stage D's look on AIFS, run once in session 138 (F182) | D132.9 |
| `session139_range_score.py` | the 8-in-10 range test's scoring script (F183); not yet run on live forecasts | D129.9, D134.7 |
| `session140_stage_e.py` | stage E's core: the two corrected curves, the three ways to combine them, and the screen (F185) | D136.12 |
| `session140_stage_e_look.py` | stage E's claim table builder and look (F185); the look was run once, in session 141 (F186) | D136.10, D136.12 |
| `session140_independent_check.py` | the independent checker of stage E's look (F185) | D136.12(d) |

Some frozen scripts write to fixed, already-committed output files, so any
re-run must happen in a clean clone (D62.3, D62.6).

## Key scripts, by result

| script | what it does | entry |
|---|---|---|
| **Minimal method** | | |
| `session03_pull.py`, `session10_pull.py`, `session15_pull.py`, `session20_pull.py`, `session26_pull.py` | pull the full forecast (Open-Meteo) and observation (IEM) history at EGLC, LFPG, DSM, YSDU and RNO | F8, F22 to F26, F38 to F41, F57 to F59, F74 to F77 |
| `session04_model.py`, `session05_model.py`, `session11_model.py`, `session16_model.py`, `session22_model.py`, `session27_model.py` | join forecasts to observations, look at the bias and rehearse on the validation year (EGLC uses two scripts) | F14, F15, F27 to F29, F42 to F46, F60 to F63, F78 to F81 |
| `session07_test.py`, `session13_test.py`, `session18_test.py`, `session24_test.py`, `session29_test.py` | each airport's one-look sealed test | F16, F30, F47, F64, F82 |
| **Richer method (GRIB)** | | |
| `session37_grib_pull.py`, `session40_grib_pull.py` | byte-range pulls of the GFS GRIB2 fields, training window and sealed year | F90, F92 |
| `session37_decode.py`, `session40_decode.py` | decode the GRIB2 extracts to the airport's grid point | F90, SPEC 8.8 |
| `session37_elevation_fix.py` | fix the elevation (lapse-rate) constants | F90, D48.3 |
| `session38_join.py`, `session38_cv.py` | join the GRIB features to observations; blocked cross-validation | F91 |
| `session39_sealed_test.py` | the sealed test (frozen; written in session 39, its one look run in session 42) | F94 |
| **Selected-features method** | | |
| `session48_reserved_year.py` | reserve 2024-25 and guard it in code (frozen) | D51 |
| `session49_upper_air_pull.py`, `session51_moisture_pull.py`, `session53_pressure_pull.py`, `session55_radiation_pull.py`, `session57_precip_pull.py` | build and validate the five candidate feature families (E1 to E5) | F98 to F105 |
| `session50_e1_experiment.py`, `session52_e2_experiment.py`, `session54_e3_experiment.py`, `session56_e4_experiment.py`, `session58_e5_experiment.py` | test each family against the baseline on the non-reserved folds | F98 to F105, D52 to D56 |
| `session60_combine_design.py`, `session61_combine_sweep.py` | pre-register (frozen) and run the combination sweep | D57, F106 |
| `session63_reserved_year_build.py` | build the reserved year's feature rows | F107 |
| `session62_reserved_confirm.py` | the one look at the reserved year (frozen) | F109 |
| **KSFO** | | |
| `session76_verify.py`, `session76_grib_pull.py`, `session76_obs_om_pull.py`, `session76_build.py` | verify KSFO on contact, pull its data and build its tables | F116 |
| `session77_ksfo_rehearsal.py` | KSFO's rehearsal and column-order band | F118 |
| `session77_ksfo_looks.py` | KSFO's two looks (frozen) | F119 |
| **Stage A** | | |
| `session83_confidence_intervals.py` | 95% intervals for every result on record | F125 |
| `session85_nbm_mos_comparison.py` | the NBM and MOS comparison on the spent years | F127 |
| **Stage B (2026-27 forward test)** | | |
| `session81_freeze_forward_models.py` | build the training set, pass the gate and freeze the models | F122 |
| `session86_forward_build.py` | the data build (frozen; not yet run on 2026-27) | F128 |
| `session87_forward_competitors.py`, `session87_forward_score.py` | the NBM and MOS fetch and the scoring (frozen; not yet run on 2026-27) | F129 |
| **Stage C** | | |
| `session91_grib_pull.py` | the GRIB pull, run on GitHub Actions, with a whole-file fallback | F133, F136 |
| `session92_verify_chunk.py` | the 13-check verifier for one month of the pull | F134, F136 |
| `session95_check_release.py` | download and check all 65 months | F137 |
| `session96_stagec_table.py` | the development table and its gate | F138 |
| `session97_stagec_cv.py` | the cross-validation folds, the fitting-code gate and the baseline | F139 |
| **This README** | | |
| `session98b_figures.py` | draws the SVG figures in `../figures/` | F140 |
| `session108_figures.py` | draws stage C's two descriptive figures in `../figures/` from session 107's files | F150, D102.6 |
| `session127_readme_figures.py` | draws the five figures of the root README and RESULTS.md in `../figures/readme/` from committed result files only; modes `--gate` and `--draw` | D121.5 |

## Everything else

- **Sessions 01 to 33:** per-airport checks, pulls, models and sealed tests
  for the minimal method, then the richer-features probe, scout and
  cross-validation on Open-Meteo data (F85 to F87).
- **Sessions 36 to 42:** building and checking the GRIB pipeline, and
  checks around the richer method's sealed test (F89 to F94).
- **Sessions 46 to 47:** a multi-year backtest of the frozen recipes (F96)
  and a probe of which further GRIB fields exist (F97).
- **Sessions 48 to 63:** the feature-selection programme (D51 to D58, F98
  to F109).
- **Sessions 70 to 75:** audit follow-ups (D62), a clean-room rebuild of
  F109 at RNO and its triage (D64, D65, F112 to F114), and how much column
  order alone moves a fit (F115).
- **Sessions 76 to 77:** KSFO (F116 to F119).
- **Sessions 81 to 90:** stages A and B, the source and competitor probes
  (F123, F124, F130) and stage C's scoping and airport check (F131, F132).
- **Sessions 91 to 98b:** stage C's pull, checks, table and
  cross-validation (F133 to F139), and this README's figures (F140).
- **Sessions 100 to 106:** stage C's build choices by cross-validation
  (the model structure, the drift tracker, the curve and the daily
  maximum), the table for forecast hours 25 to 48, and the claim
  airports' tables and look (F150).
- **Session 108:** the stage C figures in the root README and RESULTS.md.
- **Session 109:** gates that check the live tool's code
  (`../src/mlwx/`) against stage C's tables and scores (D103).
- **Sessions 112 to 119:** the descriptive analysis in `../ANALYSIS.md`
  and its comparisons with other forecasts (F155, F157, F160, F162), the
  comparison pull (session 113), the observation checks (F158, F159) and
  an audit of the live runs (session 118, F161).
- **Sessions 120 to 123:** the project health check: two audits (F163,
  F164) and fixes (F165, F166).
- **Session 131:** three scripts that get stage B (the 2026-27 forward
  test) ready without editing its frozen scripts:
  `session131_stageb_build_check.py` says whether a build may be kept (no
  day lost to a network failure), `session131_stageb_score.py` runs the
  frozen scoring script with its recorded model fingerprints held as
  constants, and `session131_stageb_rehearsal.py` tries the build's own
  path on a spent fortnight and compares it with the training set (D125.5,
  D125.8).
- **Session 132:** Gates C and D run again on the 12 record airports
  (`session132_gates_cd.py`), AIFS and the NBM grid read at the airport's
  own position (`session132_iem_rows.py`), and whether the curve's
  correction predicts GFS's next run (`session132_revision.py`) (D127).
- **Session 133:** stage H's first build choice: candidate ways to put a
  central 80 % range around each forecast, compared on the six development
  airports by a rule fixed beforehand (`session133_ranges.py`) (D128).
- **Session 134:** the chosen ranges frozen at the 12 airports, with a
  raw-GFS reference, into `../src/mlwx/data/gfs_ranges.csv`, written once
  after a gate (`session134_freeze_ranges.py`) (D129).
- **Session 135:** stage D opened on AIFS: six new claim airports drawn by
  a rule fixed beforehand (`session135_aifs_draw.py`), and the AIFS pull
  for 18 airports, built and gated on a test chunk; the full pull is run
  by hand (`session135_aifs_pull.py`) (D130).
- **Session 136:** the owner's AIFS pull checked, the AIFS table built at the six development airports, and AIFS's correction screened there (`session136_aifs_screen.py`) (D131).
- **Session 137:** stage D locked on AIFS: the six claim airports' AIFS tables built, and the look script written, gated at the development airports and frozen; its look runs once, later (`session137_aifs_look.py`) (D132).
- **Session 138:** stage D's look on AIFS, run once with session 137's script, and an independent check of it: the inputs, persistence, the drift correction, the margins and the verdicts worked out again by code written without sight of the look script (`session138_independent_check.py`) (D133).
- **Session 139:** the range test's scoring script, written, gated on spent data and frozen; its looks run later (`session139_range_score.py`); stage E's six claim airports drawn by a rule fixed beforehand (`session139_stage_e_draw.py`); and a second AIFS pull, for the 31 other live airports, built and tested on two days, with the full pull run by hand (`session139_aifs_pull.py`) (D134).
- **Session 139b:** a faster way to finish the second AIFS pull: the same messages from Google's copy of ECMWF's open data first, from AWS if that fails, each saved as it arrives (`session139b_aifs_pull.py`) (D135).
- **Session 140:** stage E screened and locked: three ways to combine the corrected GFS and corrected AIFS curves, compared at the six development airports, with the plain average chosen (`session140_stage_e.py`); the claim tables' builder and the look script, gated and frozen, to be run once later (`session140_stage_e_look.py`); and a checker written separately from the rules' text (`session140_independent_check.py`) (D136).
- **Session 141:** no new script: session 140's builder made stage E's six claim tables, then its look and its independent checker were each run once (D137, F186).
- **Session 142:** two other ways to fill the hours between the combined forecast's 6-hourly steps, compared at the six development airports, and learned weights against the plain average at the six claim airports, all on spent data and never a result (`session142_fill_and_weights.py`) (D138, F187).
- **Session 143:** whether the combined forecast's daily maximum gets a running correction, chosen on spent data and never a result (`session143_daily_max.py`); the combined forecast against NBS, the NBM grid, MAV and ECMWF IFS on data already held, descriptive only (`session143_comparisons.py`); how coarsely ECMWF packs its AIFS files since 20 October 2026 and what that does (`session143_precision.py`); and the AIFS pull from 30 July 2026 on for all 49 live airports, the full run being the owner's (`session143_aifs_backfill.py`) (D139, F188).
- **Session 144:** the live blend's AIFS training rows for 49 airports, built once from the three AIFS pulls (`session144_aifs_base.py`); the scoring script of the live blend's own 2026-27 test, written, gated on spent data and frozen, its looks run later (`session144_blend_score.py`); and a checker of it written separately from the rules' text (`session144_independent_check.py`) (D140, F189). The monthly AIFS refit is in the package (`../src/mlwx/aifs_monthly.py`) and its workflow in `../deploy/mlwx-models/`.
- `../src/mlwx/`: the live tool's package (D103.3). It also holds the
  airport onboarding and refit of sessions 110 and 111.
- `archive_decisions.py`: standing tool. Moves every DECISIONS entry outside the Live index to the archive and checks citations (D93.8). Run at the end of every session.

The GitHub Actions workflow (`../.github/workflows/stagec-grib-pull.yml`)
runs `session91_grib_pull.py` and `session92_verify_chunk.py`. The live tool's
workflow template is `../deploy/mlwx-live/.github/workflows/live.yml`; it runs
in zadams03/MLwx-live, not here (D105.9).

## Where these facts come from

"D" numbers are entries in [../DECISIONS.md](../DECISIONS.md) or its
[archive](../DECISIONS-archive.md). The map and the section on scripts to run only in a clone
above keep their own record numbers, as an index for auditors.

| fact in the opening sections | where it is recorded |
|---|---|
| Scripts are never renamed or edited, because the record cites them by path and later scripts check earlier ones | D91.2 |
| `session97_stagec_cv.py` checks `session62_reserved_confirm.py` against its recorded fingerprint | D70.2 |
