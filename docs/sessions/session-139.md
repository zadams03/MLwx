# Session 139: the AIFS write-up, the range test's scoring script, the workflow rules, and stage E's claim airports and AIFS pull

Model: Opus. Network: Step 7's test chunk only (ECMWF open data, about 0.5 GB).

This session records D134, writes stage D's AIFS result into SPEC, RESULTS and README, puts D133.7's workflow rules into the two rule files, writes and gates the range test's scoring script (D129.9), draws stage E's six claim airports, builds and tests the second AIFS pull, and trims STATUS. No model is fitted. Stage E's screen and lock are session 140's.

## Read first

- `STATUS.md` and the live `DECISIONS.md`, in full.
- SPEC sections 1, 2, 6 (the roadmap stages only) and 10.
- Archived entries, by number only: D82.7(d), D104.7, D128.5, D129, D130.2, D130.7 to D130.9, F172.3, F172.4, F177.11, F178.2, F178.9, F179.4 to F179.8.
- `docs/PROJECT-INSTRUCTIONS.md` sections 6, 7 and 11.
- The opening docstrings of `scripts/session129_live_score.py`, `scripts/session133_ranges.py`, `scripts/session135_aifs_draw.py` and `scripts/session135_aifs_pull.py`; then the functions each step names.

## Ground rules for this session

- No existing script is edited. New code goes in new files that import the old ones after checking their SHA-256 (D116.10).
- Nothing valid after 2026-07-31T23:00Z is read or scored. MLwx-live is not cloned or opened. `--score` is not run, in session 129's script or in the new one.
- At the 37 airports of F153.6, only counts of rows are read: no temperature, no error (D104.8).
- `../MLwx-aifs-pull`, `../MLwx-live-build` and `../MLwx-stagec` are read only.
- No em-dashes in new text.
- A failed check stops the session (D133.7(d)), except where a step says otherwise.

## Steps

### Step 0. Preflight
Check:
- HEAD is `0a02548`; `git status --porcelain` shows only `?? docs/sessions/session-139.md`.
- The suite gives 525 run, 1 skipped, 0 failures.
- No D134 or F183 opening line in either DECISIONS file; nothing matches `data/processed/session139_*`, `scripts/session139_*` or `notes/session-139-*`.
- SHA-256: `scripts/session129_live_score.py` `0c12c621e8f48d2e218c444967030becec1d0136a377fad5ee306eb7aa30bf80`; `scripts/session133_ranges.py` `4bbe4ceaec5c72057bba0ad8f6f744b7a634016e6fcd935412db3436d28875b2`; `scripts/session135_aifs_draw.py` `600c80f9741c3a8a9c983605b492933894fd112d2d696ef5c79e0e4e79fe924b`; `scripts/session135_aifs_pull.py` `93db4bb8f083cac02107ea95233f3e44912af5512eac4f8e5ed76463fa5ad6a9`; `src/mlwx/data/gfs_ranges.csv` `e8ab9438b390c3c45de0821c8823a98e2ffa9adc42d6a4f19b396af11e2c9eba`; `data/processed/session135_draw/eligibility.csv` `44f3115aa45a67540790e3a6922c762c9fcb0e35a4729c71ce8bbaf14d45743c`; `draw.csv` in the same folder `4db7d1743b2375b2dc5a3629b0f565d73c2ceb17737a7e0a3019cac56b863f13`.
- SPEC lines 256 to 287 (section 3.4's span): 2,050 bytes, SHA-256 `a02cbe9e03b52d881fab01c7ec3c9612effdaa5d049e97cd0e0ba369803e9ef9`.

### Step 1. Record D134
Copy the block between the two marker lines at the end of this prompt to the end of DECISIONS.md with `sed`, before any other edit (match the markers as whole lines; the markers are not copied; the block's first line is empty, and that line is copied too). Check it byte-equal with `diff` and `cmp`, and 0 em-dashes.

### Step 2. SPEC
Make these edits and no others. Wrap lines as the file does.

1. Section 1, at the end of the paragraph "Stage C's claim was run at six further airports", before the sentence on the live product, add: "Stage D's claim on ECMWF AIFS was run at six more: Warsaw (EPWA), Atlanta (KATL), Dallas Love Field (KDAL), Tokyo Haneda (RJTT), Chengdu (ZUUU) and Sao Paulo Guarulhos (SBGR) (section 10.7; DECISIONS D132, F182)."
2. Section 6, stage D's bullet: replace "Stage D on AIFS is locked (DECISIONS D132); its design is section 10. The look is run once, in session 138." with "Stage D on AIFS was locked (DECISIONS D132) and its claim passed: the AIFS curve passes at 6 of 6 new airports for AIFS (DECISIONS F182). Its design and result are section 10."
3. Section 6, stage E's bullet: add "Opened in DECISIONS D134, with corrected GFS and corrected AIFS only; NBM is not in its first step. It gets a section of its own at its lock."
4. After 10.6, add section 10.7:

"**10.7 The result (DECISIONS F182).** The look was run once, in session 138, and is spent. The AIFS curve passes at 6 of 6 new airports for AIFS, 2025-08-01 to 2026-07-31, as expected. The smallest of the 12 margins is +5.310 % (+0.0579 degrees C), at SBGR against raw AIFS. Margins in percent, against raw AIFS and against persistence: EPWA +6.962 and +70.246; KATL +39.828 and +73.308; KDAL +21.576 and +74.709; RJTT +13.757 and +65.369; ZUUU +9.591 and +57.078; SBGR +5.310 and +61.166. An independent checker, written before the look, re-derived the 12 margins and 6 verdicts; it does not test the monthly fits (DECISIONS F182.3). Described only, not part of the bar: the daily maximum read from the four 6-hourly steps runs low at all six airports, and its MAE is higher than raw AIFS's at EPWA and KDAL (DECISIONS F182.4); the drift correction leaves the hourly MAE very slightly higher than the baseline's at EPWA, ZUUU and SBGR."

Check: every number equals `data/processed/session138_aifs/look_bar.csv` or `look_descriptive.csv` at the decimals shown; section 3.4's span has its SHA-256 and byte count.

### Step 3. RESULTS and README
Both are for people (D121.4): plain words, no D, F or SPEC numbers in the running text, each number listed in the closing "Where these numbers come from" table. No new figure.

RESULTS.md:
- "The story in one page": a fifth item for the AIFS result.
- A new section 7.6, "The same idea on a second weather model: AIFS". Existing sections are not renumbered. It says, in this order: what AIFS is; what was corrected and at which hours (6 to 48 hours ahead, every 6 hours); how it was tested (six new airports drawn by a rule, rules fixed first, one look, one year, models refitted each month on earlier data only); the result, leading with the smallest margin; a table of the 12 margins with the verdicts; the caveats.
- The caveats in 7.6: one year and one look; the first months' models had only about 155 examples each; AIFS changed version on 12 May 2026, inside the year; Tokyo has sea in its grid box; these airports' observations had already been used to fit the live GFS models, so they are new for AIFS only; the daily maximum from four values a day runs low and is not claimed, and at Warsaw and Dallas it is worse than AIFS's own; the errors cannot be compared with section 7.3's, which cover every hour.
- Section 10: retitle to "three tests still to come", and add the range test in one short paragraph: what the 8-in-10 ranges are, that they are shown at 12 airports and labelled not yet verified, that the test is pre-registered, and its two parts (D129.5). No coverage or score is given. Update every link or mention of the old title.
- Section 11: say that the AIFS result rests on one year.
- Section 12: rewrite the list as of now. Done: the MOSMIX saver (running since 14 November 2026), the three small items, the ranges on GFS, AIFS corrected on its own. Next: combining corrected GFS and corrected AIFS, tested at new airports (D134.3); then a plan for weather models that change version; WeatherNext on hold. The GFS version 17 rule stays first.

README.md:
- "Headline results": a short subsection on AIFS after the hourly curve's, with the pass count, the smallest margin first, the range of margins, and the one-year caveat.
- "The live tool": one bullet on the ranges, "not yet verified".
- "What comes next": as RESULTS section 12, shorter.
- "Data credits", the ECMWF bullet: add that AIFS values at airports' grid points, and tables made from them, are also committed in `data/processed/session135_pull_test/` and `session136_aifs/`, `session137_aifs/`, `session138_aifs/`, used for the corrected AIFS forecasts; the features derived from them are changes made by this project. The rest of the credits section stays byte-equal.

Check: every new number is found in F182 or the entry named beside it in the sources table; no D, F or SPEC number in new running text; relative links resolve; the credits section's diff is that addition only.

### Step 4. The workflow rules (D134.8)
`docs/PROJECT-INSTRUCTIONS.md`:
1. Section 6, end: add "**Size (D133.7(f)).** STATUS is capped at about 10 KB. It holds no history of Project knowledge sizes."
2. Section 7, after the bullet on scope: add "- **Read the independent check** (D133.7(e)) where the session feeds a claim. It does not replace this review."
3. Section 11, after the first bullet: add these bullets:
   - "**Run to the next hard stop (D133.7(a), (b)).** The hard stops are: a lock must be committed before its look; a look runs alone; a ruling that could not be made in advance. A stage normally takes two sessions: write-up, build, screen and lock; then the look. A long data pull between them can add one."
   - "**One round of questions (D133.7(c)).** Before writing a session, collect every ruling it could need, and write the branches into its D entry."
   - "**Inside a session (D133.7(d)).** A failed check stops it, and so does an unforeseen reading that would change a lock rule. Otherwise it runs through to one review."
   - "**Independent check (D133.7(e)).** A session that feeds a claim ends with a fresh agent that sees only the code and the output and re-derives the key numbers. For a look, the checker is written and proved on spent data before the look, not after."
   - "**Before a look,** check its input hashes and day counts in a clone, by hashes and dates only."
   - "**The D block** in a session prompt begins with an empty line before its first `---`. Without it the archive file loses its last newline and a record test fails."

`CLAUDE.md`:
1. "Guardrails inside a session", the "Stop on failure" bullet: add at its end "Also stop at an unforeseen reading that would change a lock rule (D133.7(d)). Otherwise run through to the end-of-session steps."
2. The same list, a new last bullet: "**Independent check (D133.7(e)).** Where the prompt asks for one, start a fresh agent, give it only what the prompt names, and report its result as it stands. Never edit its numbers. A disagreement stops the session."
3. "End of every session", item 2: add "Keep it to about 10 KB (D133.7(f))."
4. "Writing DECISIONS entries", the D entry bullet: add "The block's first line is empty and is copied too."

Check: `git diff` of the two files shows these additions only.

### Step 5. The range test's scoring script (D129.5 to D129.9, D134.7)
Write `scripts/session139_range_score.py`, importing session 129's script and session 133's `interval_score`, `inside` and `day_coverage_interval`, each after its SHA-256 check. It implements D129.5 to D129.8 with D134.7's readings and adds no rule. A choice that neither settles is written in the docstring before the gate is run; if it could change a verdict, stop and ask.

Modes:
- `--gate`: spent data only (below). Writes `data/processed/session139_gate/`.
- `--score LIVE_CLONE --period A|B --first-v17-cycle YYYYMMDDHH|none`: the look. It has no network code. It refuses, before computing any coverage or score, unless all hold:
  1. the script is committed and unchanged (session 129's `script_committed`);
  2. `gfs_ranges.csv` has its SHA-256;
  3. the live test's look for the same period and the same `--first-v17-cycle` exists (`data/processed/live_test_period_<P>/` with its `meta.txt`, and its raw observation folder), and each raw file's SHA-256 equals `requests.csv`'s;
  4. session 129's inventory passes on the clone;
  5. its own rows equal the live test's at the 12 airports: hourly n per airport, cycle hour and lead equal to `scores.csv`, and every day's `obs_max`, `raw_gfs_max`, `corrected_max` and `common` equal to `days.csv`;
  6. no output folder `data/processed/range_test_period_<P>/` exists.

Outputs of `--score`: verdicts (one row per airport and output: n, days, coverage, interval, part (a), interval score, reference's score, margin in percent, part (b), verdict), the descriptive table (D129.8), counts, `meta.txt` with every input and output SHA-256, and the claim lines of D129.6 with D129.7's expectation met or not.

The gate, both parts needed:
- (a) The scoring core reproduces session 133's `winner_coverage.csv`: 24 rows (T1 and M1 at the six development airports, 2024-25 and 2025-26), with the pairs of session 133's `tables.csv` and that script's own seed and order (133). Every cell of n, days, coverage, interval, mean width, interval score and the raw twin's columns is equal at full precision.
- (b) The whole path on synthetic logs: session 129's `build_synthetic_logs` in a temporary git repository, its two gate setups, its `score_airport`, then this script's scoring with the frozen file. At the six claim airports, both looks and both outputs, n, coverage, mean width and interval score for the range and the reference equal a direct computation from session 112's prediction files and session 107's `claim_days.csv`. Label these figures: the ranges were built from these same errors, so they are a code check, never a result.

Tests, `tests/test_session139_range_score.py`, on made-up data: an observation exactly on a limit is inside; each side's penalty; part (a) at exactly 0.75 and 0.85 (both pass) and just outside; a tie in part (b) fails; no rows fails both parts and draws nothing; fewer than 7 days; the draw order of D134.7(b); each of the six refusals; the saved observation files reload to the same values as session 129's own fetch function gives with a made-up fetcher.

Add the script to `tests/test_frozen_scripts.py` (twelve scripts), with its SHA-256 taken after the gate passes. After that it is not edited.

**The independent check.** Start one fresh agent. Give it only: D128.5, D129.2, D129.3 and D129.5; the paths of session 112's prediction files, session 107's days file and `gfs_ranges.csv` with their columns; and the names of gate (b)'s output files without their contents. It must not open any script of this repo. Outside the repo, with standard library and numpy, it computes n, coverage and the mean interval score for the range and the reference at the six claim airports, per look and output (24 cells each), and prints them. Then the main session compares them with gate (b)'s: n equal, the rest within 1e-9. A disagreement stops the session.

### Step 6. Stage E's claim airports (D134.5)
Write `scripts/session139_stage_e_draw.py`, importing session 135's draw script.
- `--eligible`: for the 30 pool airports, the two observation percentages copied from session 135's `eligibility.csv`, and the count of complete-case rows valid before 2025-08-01T00:00Z in each of the 184 cells (4 cycle hours by leads 3 to 48) of its two GFS tables in `../MLwx-live-build/tables/`. Each table's SHA-256 is checked first against `data/processed/session111_new_tables.csv`. Only the cycle, lead, valid time and complete-case columns are used. Writes `data/processed/session139_draw/eligibility.csv` and its meta file.
- `--draw`: session 135's `draw` function, unchanged, with the seed of D134.5(d), once. Writes `draw.csv` and its meta file, which records the draw as printed. A second run stops.

Check: 30 airports in the pool; every eligible airport's smallest cell is printed; six airports drawn; none of them among the 18 already used for AIFS.

### Step 7. The second AIFS pull (D134.6)
Write `scripts/session139_aifs_pull.py`, importing session 135's pull script and replacing at run time only its airport list, its airport guard, its meta file text and its planning. The fetch, the checks and the file forms are unchanged.
- Airports: the 31 of D134.6 plus EGLC as the control, 32 in all.
- Planning: each day's plan is built from the first pull's `plan.csv.gz` files (month or day chunks), with no network call. The plans together must hold exactly the 170,564 messages of the first pull's manifests, each once.
- `--pull [--days ...] [--workers N] --outdir DIR`: day chunks only; the default is every day of D130.9 and 4 workers. Finished days are skipped.
- `--verify --outdir DIR`: session 135's `verify`, and: every message's SHA-256 equals the first pull's; every EGLC value equals the first pull's in every bit; which of the 2,084 cycles are present and which are missing. It says PASS only when all are present; `--partial` checks what is there.

Test chunk: `--pull --days 2025-03-01,2026-05-12 --workers 4` into a folder under `$TMPDIR` (the second day holds the second grid geometry), then `--verify --partial`. Expected: 8 cycles, 656 messages, 0 gaps, 20,992 rows. If ECMWF throttles the fetch (HTTP 503), try again up to three times over at most an hour. If it still fails, report that the pull script is not gated and carry on with Step 8: the owner's full pull then waits.

Tests, `tests/test_session139_pull.py`, offline: the airport list; the guard refuses any other list; the plan split loses and repeats nothing; a changed message SHA-256 or a changed EGLC value fails `--verify`; no URL outside session 135's guard.

Print the owner's command for the full pull, with `caffeinate -i` and `--outdir ../MLwx-aifs-pull2`, and its expected transfer, time and disk size worked out from the first pull's `pull_log.txt`. The session does not run it.

### Step 8. F183
Append F183, at most about 40 lines: the write-up done; the range script, its SHA-256 and its gate's outcome, with no coverage figure quoted as a result; stage E's eligible airports by stratum, any airport left out and why, and the six drawn; the pull script's gate, its SHA-256 and the owner's command; the independent check's outcome; the readings; what was not done.

## Scope list
May create: `scripts/session139_range_score.py`, `scripts/session139_stage_e_draw.py`, `scripts/session139_aifs_pull.py`, `tests/test_session139_range_score.py`, `tests/test_session139_pull.py`, `tests/test_session139_draw.py`, `data/processed/session139_gate/`, `data/processed/session139_draw/`, `notes/session-139-output.txt`.
May edit: `SPEC.md`, `RESULTS.md`, `README.md`, `CLAUDE.md`, `docs/PROJECT-INSTRUCTIONS.md`, `STATUS.md`, `DECISIONS.md`, `DECISIONS-archive.md` (by the archive script only), `tests/test_frozen_scripts.py`, `scripts/README.md`, `tests/README.md` and `data/README.md` (rows for the new files; in `scripts/README.md`'s frozen table also the missing rows for session 129's two scripts and session 137's look script).
Nothing else. `ANALYSIS.md`, `src/`, `deploy/` and every existing script are not touched.

## End-of-session steps
CLAUDE.md's, in full. Live index as D134.10.

STATUS is rewritten to about 10 KB, at most 11,000 bytes (D133.7(f)):
- It keeps: what is live and at which commits; the pre-registered tests still to be scored (stage B, the live test, the range test), each with its script and its hold rule; stage D's result in two lines; stage E's rulings by pointer to D134; the drawn airports; the owner's pull and its command; the session order; GFS v17; the hand rules in force (no manual live run between :35 and :55, D112.8; the scheduler's reopening rule, D125.7; the one expected `[BAD]`, D131.12); open questions still open.
- It drops: the Project knowledge size history, accepted readings, and finished work.
- Before anything is dropped, list each dropped item in the output file with the D or F entry, SPEC section or file that holds it. An item held nowhere else is not dropped: it stays, or goes into F183.
- It ends with: "**Next planning session:** Review session 139 and commit, then start the owner's AIFS pull. Then plan session 140 (stage E's screen and lock, D134), which can run while the pull does."

Consistency-check findings go in the output file. Stop and wait for review. Do not commit.

## D134 (copy exactly; the lines between the markers)

<!-- D134 START -->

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
<!-- D134 END -->
