# Session 138: the look on AIFS at the six claim airports, run once

Model: Opus. Offline: no network call in this session.

This session records D133, builds an independent checker and proves it on spent development data, runs stage D's look once (D132.4), checks the result with the checker, and records F182. The look's result stands whatever it is.

## Read first

- `STATUS.md` and the live `DECISIONS.md`, in full (D132 and F181 above all).
- SPEC sections 2 and 10.
- Archived entries, by number only: D79.1, D79.2, D98.2, D101.2 to D101.5, F150 (the form of a look's finding).
- `scripts/session137_aifs_look.py`: only its opening docstring, `look_refusals` and `run_look`.

## Ground rules for this session

- `scripts/session137_aifs_look.py` is run exactly once, in Step 3, with `--look --confirm-look 138`. No other mode of it is run, `--guard-check` included: that mode expects the script to be uncommitted, so it would now print a false `[BAD]` line.
- Until Step 3 has finished, no claim airport table (`data/processed/session137_aifs/aifs_claim_*`) is opened except to compute its SHA-256.
- No existing script, test, table or committed data file is edited. Nothing is tuned, diagnosed or followed up.
- Nothing valid after 2026-07-31T23:00Z is read or scored.
- No em-dashes in new text.

## Steps

### Step 0. Preflight
Stop on any failure. Check:
- HEAD is `d7025b1`; `git status --porcelain` shows only `?? docs/sessions/session-138.md`.
- The suite gives 513 run, 1 skipped, 0 failures.
- No D133 or F182 opening line exists in either DECISIONS file; nothing matches `data/processed/session138_*`, `scripts/session138_*` or `notes/session-138-*`.
- `scripts/session137_aifs_look.py` has SHA-256 `8d19aa89c4645f2f526581bc8b67b183a8910784c3d7759b3c1358f9b78906c8`; the six claim tables and `table.meta.txt` have F181.3's; the 36 `data/raw/iem_asos_*` files that `table.meta.txt` lists are present with the SHA-256 it gives (use `shasum`, not the look script).
- The versions are the gate's: Python 3.12.2, numpy 2.5.2, lightgbm 4.7.0.

### Step 1. Record D133
Copy the block between the two marker lines at the end of this prompt to the end of DECISIONS.md with `sed`, before any other edit (match the markers as whole lines; the markers are not copied). Check it byte-equal with `diff` and `cmp`, and 0 em-dashes. Stop if not equal.

### Step 2. The independent checker, before the look (D133.6)
Start one fresh agent. Give it only the text of this step, D132.3(d), (e) and (f), D132.5 and D132.6. It must not open the look script, session 136's script or either script's tests.

It writes `scripts/session138_independent_check.py`: standard library and numpy only, importing no project script. From a table and a predictions file it does this per airport:
1. Every predictions row has its table row (same cycle and lead) with equal observation, raw AIFS and persistence values. For the claim files, the predictions rows are exactly the table rows whose cycle is in the look and whose features are complete, and `scored` equals the table's `complete_case`.
2. Persistence recomputed from the table's own observations by D132.3(f) equals the table's `persistence_c`.
3. The curve recomputed as baseline plus b, by D132.3(d), from the stored baselines and observations. A row with no observation is corrected but never updates b.
4. On the scored rows: n, the curve's and the reference's MAE, the margin and the difference in degrees C for both halves, pass or fail per half, and the airport's verdict (D132.5, D132.6).

Two modes:
- `--rehearse`: spent development data. Tables `data/processed/session136_aifs/aifs_dev_<ICAO>.csv.gz`; predictions `structure_predictions.csv.gz` in the same folder (scored rows only; the baseline is the column `incumbent`; no curve column). The result must equal `data/processed/session137_aifs/gate_bar.csv`.
- `--claim`: the claim tables (SHA-256 checked first against F181.3's, held as constants) and `data/processed/session138_aifs/look_predictions.csv.gz` (columns `icao, cycle_utc, cycle_hour, lead, valid_utc, scored, obs_tmpc, raw_aifs, baseline, curve, persistence, version, gpi`; an empty cell means no value). It also compares its curve with the stored `curve` on every row. It refuses if the look's folder does not exist. It prints its own 12 margins and verdicts first, and only then opens `look_bar.csv` to compare.

Equality: counts, pass or fail and verdicts exactly; input values exactly; computed values within 1e-9. The script exits non-zero on any difference.

Check: `--rehearse` passes at all six development airports; a test in `tests/test_session138_check.py` shows on made-up rows that a row with no observation is corrected but does not update b, that an error valid at the cycle time itself is not used, and that a tie fails. `--claim` refuses. Fixes are allowed here until this passes. Then record the script's SHA-256 in the output file, and end the agent.

### Step 3. The look, once (D132.4, D133.2)
Run this once, with a tool timeout of 10 minutes (session 137's gate, the same work, took 46 s):

`caffeinate -i .venv/bin/python scripts/session137_aifs_look.py --look --confirm-look 138 > notes/session-138-look.txt 2>&1; echo "exit $?"`

Expected: exit 0; six files in `data/processed/session138_aifs/` (`look_bar.csv`, `look_days.csv`, `look_descriptive.csv`, `look_scores.csv`, `look_predictions.csv.gz`, `look.txt`); 11,644 predicted rows per airport; 364 days per airport, but 363 at SBGR (D133.1). Print `look.txt` in the conversation.

On any other exit code, or if the command is interrupted: D133.3. Stop and report what was printed and which files exist. Do not fix, edit or rerun. A count that differs from those above is reported at the top of the output file's summary; it is not a reason to rerun.

### Step 4. The independent check (D133.6)
Confirm the checker's SHA-256 is Step 2's, then run `--claim`, with its output in `notes/session-138-check.txt`. If it crashes on the form of the claim files, a fix is allowed; log it, and pass `--rehearse` again first. If it runs and disagrees with the look, change nothing: put both sets of numbers in the output file and stop before F182. The owner rules.

### Step 5. F182
Append F182 to DECISIONS.md, at most about 40 lines, in this order:
1. The smallest of the 12 margins, its airport and half, then the claim: "the AIFS curve passes at N of 6 new airports for AIFS, 2025-08-01 to 2026-07-31".
2. Whether D132.7's expectation was met.
3. A table: per airport, the verdict, and for each half n, the curve's MAE, the reference's MAE, the margin in percent and the difference in degrees C. Nothing is averaged across airports.
4. The independent check's outcome.
5. The daily maximum, labelled "6-hourly steps", descriptive, no verdict: per airport the curve's and raw AIFS's MAE and mean error, saying plainly where the curve is worse than raw AIFS.
6. Other descriptive figures only where they bear on a failing half or on the smallest margin, labelled descriptive. No cause is claimed.
7. D132.10's caveats, all of them.
8. SHA-256 of the six look files and of the checker.
9. Readings for the owner, and what was not done.

Copy numbers from `look_bar.csv` and `look_descriptive.csv` with a script or by `grep`, and check each one in F182 against its file.

## Scope list
May create: `scripts/session138_independent_check.py`, `tests/test_session138_check.py`, `data/processed/session138_aifs/` (by the look only), `notes/session-138-output.txt`, `notes/session-138-look.txt`, `notes/session-138-check.txt`.
May edit: `DECISIONS.md`, `DECISIONS-archive.md` (by the archive script only), `STATUS.md`, `scripts/README.md` and `tests/README.md` (one line each for the new files).
Nothing else. SPEC, RESULTS, README, ANALYSIS, CLAUDE and `docs/PROJECT-INSTRUCTIONS.md` are not touched.

## End-of-session steps
CLAUDE.md's, in full. Live index as D133.9. In STATUS:
- The stage D bullet gives the result as F182 leads with it, says the look is spent and not run again, and says SPEC, RESULTS and README do not hold it yet (session 139).
- The session order bullet follows D133.8.
- Session 137's readings are replaced by this session's; F181.8(3) stays, beside the claim airports' figures.
- Update the test count. Add nothing to the Project knowledge size history (D133.7(f)).
- It ends with: "**Next planning session:** Review session 138 and commit. Then plan session 139 (D133.8), collecting the owner's rulings for stage E's first step in one round."

Consistency-check findings go in the output file. Stop and wait for review. Do not commit.

## D133 (copy exactly; the lines between the markers)

<!-- D133 START -->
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
<!-- D133 END -->
