# Session 141: stage E's look at the six claim airports, run once

Model: Opus. Offline: no network call in this session.

This session records D137, builds the six claim airports' AIFS tables with the committed builder, runs the pipeline check, runs stage E's look once (D136.10), checks it with the independent checker, and records F186. The look's result stands whatever it is.

## Read first

- `STATUS.md` and the live `DECISIONS.md`, in full (D136 and F185 above all).
- SPEC sections 2 and 11.
- Archived entries, by number only: D79.1, D79.2, D101.1 to D101.5, D133.3, D133.4, F182 (the form of a look's finding).
- `scripts/session140_stage_e_look.py`: the opening docstring, `refusals`, `run_build_claim`, `run_pipeline_check` and `run_look`. `scripts/session140_independent_check.py`: the opening docstring, `compare_columns` and `run`.

## Ground rules for this session

- **Four commands, in this order, each run once (D136.12(f)):** Steps 2, 3, 4 and 5. No other mode of either script is run: no `--gate`, `--build-check`, `--guard-check`, `--hash-claim-inputs` or `--rehearse`. (The test suite's own in-process refusal tests are fine.)
- Run each of the four alone, never chained after another command. Read its own exit code before going on.
- If any of them errors, refuses or is interrupted, stop (D133.3): report what was printed and which files exist. Do not fix, edit, delete or rerun anything. Step 5 has one ruled exception (D137.2).
- No script, test, table or committed data file is edited. All three session 140 scripts are frozen, the checker included. Nothing is tuned, diagnosed or followed up (D133.4).
- No method but A is scored at the claim airports, in any form (D136.10(e), D137.4).
- Until Step 4 has finished, no claim airport value valid on or after 2025-08-01 is printed or looked at. Counts and hashes only.
- Nothing valid after 2026-07-31T23:00Z is read or scored.
- `../MLwx-aifs-pull`, `../MLwx-aifs-pull2`, `../MLwx-live-build` and `../MLwx-stagec` are read only. Session 139's `--verify` is not run.
- Save no file of your own in `data/processed/session141_stage_e/` or `../MLwx-stagee/`: the scripts refuse if they find one. Logs go in `notes/`.
- No em-dashes in new text.

## Steps

### Step 0. Preflight
Stop on any failure. Check:
- HEAD is `7b86356c22c1416417664ae31bcfa62505c06af9`; `git status --porcelain` shows only `?? docs/sessions/session-141.md`.
- The suite gives 629 run, 1 skipped, 0 failures.
- No D137 or F186 opening line in either DECISIONS file. `data/processed/session141_stage_e` does not exist; nothing matches `../MLwx-stagee/look*` or `notes/session-141-*`.
- SHA-256 (use `shasum -a 256`): the three session 140 scripts and `claim_inputs.csv` equal F185.9's values. The four `gate_*.csv` files in `data/processed/session140_stage_e/` equal `gate.meta.txt`'s.
- The versions are the gate's: Python 3.12.2, numpy 2.5.2, lightgbm 4.7.0.
- SPEC 3.4's span is unchanged (STATUS gives its SHA-256).

### Step 1. Record D137
Copy the block between the two marker lines at the end of this prompt to the end of DECISIONS.md with `sed`, before any other edit (match the markers as whole lines; the markers are not copied; the block's first line is empty and is copied too). Check it byte-equal with `diff` and `cmp`, and 0 em-dashes. Stop if not equal.

### Step 2. The claim tables, once
With a tool timeout of 10 minutes:

`caffeinate -i .venv/bin/python scripts/session140_stage_e_look.py --build-claim --confirm-build 141 > notes/session-141-build.txt 2>&1; echo "exit $?"`

Expected: exit 0; six tables and `table.meta.txt` in `data/processed/session141_stage_e/`; at every airport 16,636 rows, 4,956 of them valid before 2025-08-01 and 11,680 from it; other observation 0, hours absent 0, test rows with no GFS row 0. Print the log.
A row count that differs, or a test row with no GFS row, on exit 0: stop before Step 3 and report. Any empty column the log lists is reported, not a reason to stop.

### Step 3. The pipeline check, once
`.venv/bin/python scripts/session140_stage_e_look.py --pipeline-check > notes/session-141-pipeline.txt 2>&1; echo "exit $?"`

Expected: exit 0 and `PIPELINE-CHECK: PASS`. Print the log. Nothing is chosen or changed from its figures. On a FAIL, stop.

### Step 4. The look, once
With a tool timeout of 10 minutes (the gate, the same work, took 82 s):

`caffeinate -i .venv/bin/python scripts/session140_stage_e_look.py --look --confirm-look 141 > notes/session-141-look.txt 2>&1; echo "exit $?"`

Expected: exit 0; `look_bar.csv`, `look_verdicts.csv`, `look_days.csv`, `look_descriptive.csv` and `look.meta.txt` in `data/processed/session141_stage_e/`; six `look_pred_<ICAO>.csv.gz` in `../MLwx-stagee/`; 42 bar rows; 18 verdicts. Print the log.
Expected counts: D137.3. A count that differs from them is reported at the top of the output file's summary; it is not a reason to rerun.

### Step 5. The independent check, once
Confirm the checker's SHA-256 is still F185.9's, then:

`.venv/bin/python scripts/session140_independent_check.py --claim > notes/session-141-check.txt 2>&1; echo "exit $?"`

Print the log. Three outcomes:
- **Exit 0, `INDEPENDENT CHECK: PASS`,** 42 of 42 bar rows, 18 of 18 verdicts: go on.
- **Exit 1, and D137.2's exception holds in full:** go on, and record it in F186. Show that it holds with a short read-only command (not a saved script) that lists the rows in question from `../MLwx-stagee/look_pred_<ICAO>.csv.gz`.
- **Anything else,** a crash included: stop before F186. Put both sets of numbers in the output file. The owner rules.

### Step 6. F186
Append F186 to DECISIONS.md, at most about 40 lines, in this order:
1. For each of the three verdicts (hourly curve, daily maximum, 6-hourly steps): its smallest margin, with the airport and the part, then its sentence from D136.10(d) with its N. The hourly curve comes first. The three are counted separately, and nothing is averaged across airports.
2. Whether each of D136.11's expectations was met: 6 of 6, 6 of 6, at least 4 of 6.
3. A table with one row per airport and verdict (18 rows): PASS or FAIL, n, the blend's MAE, and for each part the reference's MAE, the margin in percent and the difference in degrees C. Persistence has its own n and the blend's MAE on its rows is in `look_bar.csv`: say so, and give persistence's n where it differs.
4. The independent check's outcome, in its own numbers, and that it does not test the model fits (the gate does, F185.5).
5. Descriptive figures (D136.10(e)), labelled so, only these: the mean errors of the blend and the GFS curve per airport, hourly and daily maximum; the blend's MAE at the 6-hourly leads and between them; and, for a failing part or a verdict's smallest margin, its folds. No cause is claimed.
6. Rows and days counted and dropped, by reason, against D137.3.
7. D136.13's caveats, all of them.
8. SHA-256, in full: the six claim tables, `table.meta.txt`, the four look CSV files, `look.meta.txt`. The six prediction files' are in `look.meta.txt`: say so.
9. Readings for the owner, and what was not done.

Copy numbers from `look_bar.csv`, `look_verdicts.csv` and `look_descriptive.csv` with a script or by `grep`, and check each number in F186 against its file.

### Step 7. The file lists
One line or row each:
- `scripts/README.md`: `session140_stage_e_look.py`'s row says the look was run once, in session 141 (F186); a "Session 141" bullet after session 140's (D137).
- `data/README.md`: a line for `session141_stage_e/`; the `MLwx-stagee/` paragraph also names `look.meta.txt`; the last table's `MLwx-stagee/` row gains D137 and F186.

## Scope list
May create: `data/processed/session141_stage_e/` and `../MLwx-stagee/look_pred_*.csv.gz` (by the frozen script only); `notes/session-141-output.txt`, `notes/session-141-build.txt`, `notes/session-141-pipeline.txt`, `notes/session-141-look.txt`, `notes/session-141-check.txt`.
May edit: `DECISIONS.md`, `DECISIONS-archive.md` (by the archive script only), `STATUS.md`, `scripts/README.md`, `data/README.md`.
Nothing else. SPEC, RESULTS, README, ANALYSIS, CLAUDE, `docs/PROJECT-INSTRUCTIONS.md`, `src/`, `deploy/`, `tests/` and every existing script are not touched.

## End-of-session steps
CLAUDE.md's, in full. Live index as D137.6. The citation test fails between Step 1 and F186, on D137's forward citation: that is expected (D132.1). In STATUS:
- Stage E's section gives the three results as F186 leads with them, says the look is spent and not run again, and says SPEC, RESULTS and README do not hold it yet (session 142). The build, look and checker commands go. Any use of the result carries D136.13's caveats.
- The open question on the checker (F185.10(4)) goes: ruled in D137.2.
- The session order follows D137.5. D137.4's comparison is listed there as descriptive, after its own entry.
- The top paragraph's words on stage E are updated. The other open questions stay.
- It ends with: "**Next planning session:** Review session 141 and commit. Then plan session 142 (D137.5), collecting the owner's rulings for the comparison of A and B (D137.4) in one round."

Consistency-check findings go in the output file. Stop and wait for review. Do not commit.

## D137 (copy exactly; the lines between the markers)

<!-- D137 START -->

---

## 2026-12-28: Session 141 decision: F185 accepted, the plain average kept, and stage E's look and its rules (owner, planning chat)

**D137. Owner decisions, planning chat (after session 140's commit): F185 accepted; what happens if the look and the checker differ on a row with incomplete GFS features; the counts expected; the plain average kept over learned weights, and a later comparison of the two; the next session; and Live index changes.** Written at the start of session 141, before any other edit, before any claim airport table is built and before the look. No claim airport row valid on or after 2025-08-01 has been scored by this work, and no value valid on or after 2026-08-01 has been read or scored.

- **D137.1 F185 accepted,** with its readings (F185.10). One note: `gate.meta.txt` names an earlier version of the look script (SHA-256 `e2dc9da9...`). The frozen version (`e4a55819...`) was run again on the gate and gave the same bytes in all 10 files (session 140's output, Step 10), so the gate stands for the frozen script. D136.10 to D136.13 govern the look, D133.3 what happens if anything stops, and D133.4 what stands once a score is printed. The checker is frozen too: if it crashes, it is not edited, and the session stops.
- **D137.2 F185.10(4) ruled: a test row with incomplete GFS features.** It is not expected: none of the 12 airports checked has such a row in 2025-26, and the claim airports' tables come from the same GFS pulls. If the checker does disagree, the session goes on only if all three hold: every disagreement it prints is in the column `shift`, as rows with a value on one side only; every one of those rows has no `gfs_curve` value in the look's predictions; and 42 of 42 bar rows and 18 of 18 verdicts agree. It is then recorded in F186 as this known difference. Any other disagreement stops the session before F186, and the owner rules.
- **D137.3 Checked by the planning chat before the look, by hashes and dates only (2026-12-28).** All 3,701 claim inputs have their recorded SHA-256. At each of the six airports the GFS tables hold exactly the 66,984 test rows at leads 3 to 48, no hour is absent from 2025-07-28 to 2026-07-31T23:00Z, and nothing is valid after it; AIFS has a temperature at 11,644 test rows and at 4,956 rows valid before 2025-08-01. So the look should show, per airport, 66,984 rows in the test year, 38 of them with no blend because of the end of the window (D136.4(c)), and 364 local days, 363 at SAEZ. One of those days has no blend maximum at EHAM and at OEJN, for the same reason. Missing observations lower the scored counts further.
- **D137.4 The plain average (A) is kept over learned weights (B) (owner, at session 140's review, 2026-12-28).** On the development airports' spent data B's hourly gain over A is 0.36 %, with a 95 % interval of -0.12 to +0.89, and all of it comes from KDSM: without KDSM, B is 0.30 % worse. At the 6-hourly steps alone B's gain is 1.77 %, +1.13 to +2.54. These are the planning chat's figures (two-week block bootstrap), also in `docs/commits/commit-140.txt`; they are build-choice figures, never results. **A later comparison:** after the look, in a later session with its own entry written before any of its scores, A and B are compared at the six claim airports too. It is descriptive: evidence for the live tool, never part of the claim, and it changes no verdict. The claim is about A only, so a live tool that used anything else would not carry it. It is not run in session 141, where D136.10(e) and D133.4 hold. An idea for the same session, not opened here: a better way than a straight line to fill the hours between the 6-hourly steps, since B's gain fades there.
- **D137.5 Next session.** 142: stage E's result folded into SPEC (11.7 and the stage E bullet), RESULTS and README; and, if the owner's rulings are collected beforehand, D137.4's comparison under its own entry. If session 141 stops, the owner rules first. A GFS v17 Service Change Notice goes ahead of it.
- **D137.6 Live index.** Removed (archived): D132 (stage D's lock; its look is spent, SPEC 10 restates it, and it stays binding from the archive) and F185 (accepted; its hashes are held in the tests and the look script). Added: D137 and F186 (F186 when it is written). After session 141: D93, D103, D105, D118, D134, D136, D137, F186.
<!-- D137 END -->
