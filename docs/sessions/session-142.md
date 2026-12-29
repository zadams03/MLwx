# Session 142: stage E written up, two other hourly fills, and learned weights against the plain average

Model: Opus. Offline: no network call in this session.

This session records D138; writes stage E's result (F186) into SPEC, RESULTS and README; tries two other ways to fill the hours between the 6-hourly steps, on the development airports; compares the plain average (A) with learned weights (B) at the six claim airports; and records F187. Everything scored here is on spent data. None of it is a claim, and no verdict of F186 changes.

## Read first

- `STATUS.md` and the live `DECISIONS.md`, in full.
- SPEC sections 1, 2, 6 and 11.
- Archived entries, by number only: D89.6, D98.10, F185.
- `RESULTS.md` sections 1, 7.6, 11 and 12 and the sources table; `README.md` from "Headline results" to the end.
- `scripts/session140_stage_e.py`: the opening docstring, and from `past_weight` to `daily_gate`. The file header lines of `screen_scores.csv` and `look_descriptive.csv`.

## Ground rules for this session

- The look is spent and not run again. No mode of any session 140 script is run. The new script may import `scripts/session140_stage_e.py`'s functions; it edits nothing.
- No model is fitted. The new script reads only: `../MLwx-stagee/screen_pred_<ICAO>.csv.gz` (six), `../MLwx-stagee/look_pred_<ICAO>.csv.gz` (six), and committed files in `data/processed/session140_stage_e/` and `data/processed/session141_stage_e/`. `../MLwx-stagee/` is read only.
- Order: Step 5 (development airports) finishes before Step 6 opens any `look_pred` file. S and W are never scored at a claim airport unless Step 5 chose one of them, and then only that one.
- Only what D138 names is tried. Nothing is tuned, added or followed up after a score.
- Nothing valid after 2026-07-31T23:00Z is read or scored.
- If Step 4, 5 or 6 stops, the document edits of Steps 2 and 3 stand, nothing is worked around, and the session goes to its end steps with F187 saying what stopped.
- No em-dashes in new text.

## Steps

### Step 0. Preflight
Stop on any failure. Check:
- HEAD is `c338d1a9c548db6d8998e6f1ecb104f350567e42`; `git status --porcelain` shows only `?? docs/sessions/session-142.md`.
- The suite gives 629 run, 1 skipped, 0 failures.
- No D138 or F187 opening line in either DECISIONS file. `data/processed/session142_stage_e` does not exist.
- The six `screen_pred` files have the SHA-256 in `screen.meta.txt`, and the six `look_pred` files those in `look.meta.txt` (read as bytes only).
- SPEC lines 259 to 290 (section 3.4's span): 2,050 bytes, SHA-256 `a02cbe9e03b52d881fab01c7ec3c9612effdaa5d049e97cd0e0ba369803e9ef9`.
- Python 3.12.2, numpy 2.5.2.

### Step 1. Record D138
Copy the block between the two marker lines at the end of this prompt to the end of DECISIONS.md with `sed`, before any other edit (match the markers as whole lines; the markers are not copied; the block's first line is empty and is copied too). Check it byte-equal with `diff` and `cmp`, and 0 em-dashes. Stop if not equal.

### Step 2. SPEC
Wrap at about 78 characters, as the file does. The text in quotes is copied as given.

1. Section 1, after "(section 10.7; DECISIONS D132, F182).": add "Stage E's claim, on the two corrected models combined, was run at six more: Amsterdam Schiphol (EHAM), Miami (KMIA), Seattle-Tacoma (KSEA), Jeddah (OEJN), Singapore Changi (WSSS) and Buenos Aires Ezeiza (SAEZ) (section 11.7; DECISIONS D134.5, F186)."
2. Section 6, the stage E bullet: replace "Its first step is locked, with its claim on six new airports; the look has not been run. Its design is section 11." with "Its first step was locked and its claim run once, on six new airports. The blend beats raw GFS, persistence and the corrected GFS curve at 6 of 6, for the hourly curve and for the daily maximum. At 6-hourly steps it beats the corrected AIFS curve at 4 of 6 (DECISIONS F186). Its design and result are section 11. Next is a live version of the blend beside today's curve (DECISIONS D138.8)."
3. A new 11.7 at the end of section 11:

"**11.7 The result (DECISIONS F186).** The look was run once, in session 141, and is spent. There are three verdicts, each counted separately; all three expectations were met.
- **Hourly curve: 6 of 6.** The blend beats raw GFS, persistence and the corrected GFS curve at 6 of 6 new airports, 2025-08-01 to 2026-07-31. The smallest margin is +5.883 % (+0.0469 degrees C), at OEJN against the GFS curve.
- **Daily maximum: 6 of 6.** The blend beats the same three at 6 of 6. The smallest margin is +5.355 % (+0.0547 degrees C), at OEJN against the GFS curve.
- **6-hourly steps: 4 of 6.** The blend beats the corrected AIFS curve at 4 of 6. It is worse at SAEZ (-0.606 %, -0.0070 degrees C) and at KMIA (-0.239 %, -0.0018). At least 4 were expected, so none was to spare. At WSSS it is better by only +0.402 % (+0.0034)."

Then this table:

| airport | hourly, over the GFS curve | daily maximum, over the GFS curve | 6-hourly, over the AIFS curve |
|---|---|---|---|
| EHAM | +9.710 | +12.869 | +4.922 |
| KMIA | +9.328 | +8.987 | -0.239 (fails) |
| KSEA | +9.742 | +18.734 | +6.023 |
| OEJN | +5.883 | +5.355 | +9.558 |
| WSSS | +7.217 | +13.005 | +0.402 |
| SAEZ | +11.502 | +21.240 | -0.606 (fails) |

Then: "Margins are in percent. Those over raw GFS and persistence are larger in every case (DECISIONS F186.2). So the blend is clearly better than corrected GFS alone at these airports, while its gain over corrected AIFS alone, at AIFS's own steps, is small or absent at three of the six. An independent checker, written before the look, re-derived the 42 parts of the bar and the 18 verdicts; it does not test the model fits (DECISIONS F186.3). Described only, not part of the bar: the blend's daily maximum runs low on average at all six airports, by 0.08 to 0.49 degrees C (DECISIONS F186.4). The caveats of 11.6 go with any use of this result."

Check: every number equals `look_bar.csv` or `look_descriptive.csv` at the decimals shown; "larger in every case" is true of all 12 airport and output pairs; section 3.4's span has its byte count and SHA-256 at its new line numbers, which go in STATUS.

### Step 3. RESULTS, README and the file lists
RESULTS and README are for people: plain words, no D, F or SPEC numbers in the running text, each number listed in the closing sources table. No new figure. Airports are named in words, with the code once.

RESULTS.md:
- "The story in one page": a sixth item for the combined forecast, and the two sentences that count the parts of the story brought up to date.
- A new section 7.7, "The two corrected forecasts combined". In this order: what was combined and how (half and half every 6 hours, the hours between filled by a straight line, the daily maximum read off the hourly curve); how it was tested (six new airports drawn by a rule, rules fixed first, one look, one year); the three results, each led by its smallest margin, with **4 of 6 stated as plainly as the two 6 of 6s**, Miami and Buenos Aires named as the two failures, and the expectation for each; a table of all 42 margins with the 18 verdicts; one sentence on what it means (clearly better than corrected GFS alone; little or no gain over corrected AIFS alone at three of six, at AIFS's own steps); the separate check and what it did not test; the caveats.
- The caveats in 7.7 are SPEC 11.6's, all of them, in plain words.
- Section 11: the combined result rests on one look at one year, now used. Section 12: "Done" gains the combined forecast; "Next" becomes (1) a live version of the combined forecast, shown beside today's curve, with fixed rules for refitting and for a weather model that changes version, and its own test written down first; (2) ranges that widen on uncertain days. The version 17 rule stays first.
- The sources table: rows for all of it.

README.md:
- "Headline results": a short subsection after AIFS's: the three counts, the smallest margin of each, 4 of 6 and its two failures by name, and the one-year caveat.
- "Limitations": the sea-in-the-grid-box line also names Jeddah and Singapore, for the combined test.
- "What comes next": as RESULTS section 12, shorter. The sources table: rows for the new numbers.
- "Data credits", the ECMWF bullet: the folder list gains `data/processed/session141_stage_e/`. The rest of that section stays byte-equal.

data/README.md:
- `session140_stage_e/`'s line: "the SHA-256 of every file the claim test will read" becomes "the SHA-256 of every file the claim test read".
- A line for `session142_stage_e/`, saying its figures are never results.

scripts/README.md: a "Session 142" bullet.

Check: every new number is in F186 or the committed file named beside it in the sources table; no D, F or SPEC number in new running text; relative links resolve; the credits section's diff is that addition only.

### Step 4. The script and its tests
Create `scripts/session142_fill_and_weights.py` and `tests/test_session142.py`. The script has two modes, `--dev` and `--claim`, and no way to run both at once.
- The twelve prediction files' SHA-256 are held as constants, checked before a file is opened, and a test checks them against the two meta files.
- Each mode refuses if any of its outputs exists. `--claim` refuses unless `--dev`'s outputs exist with the SHA-256 in their meta file; it reads the chosen fill from them.
- Reuse session 140's functions where they fit: `learned_weights`, `hourly_blend`, `shift_at`, `steps_needed`, `common`, `d89_6`. S and W are new functions.
- The daily maximum is read off a curve by D98.10 with `session104_curve_cv.py`'s `local_day` and `day_cycle` and `session106_claim_look.py`'s `observed_max`. `daily_rows` is not used: it needs observations from before the test year for persistence.

Tests, on made-up numbers, offline:
- S equals the straight line when the shifts lie on a line; with shifts 0, 1, 0 at leads 6, 12, 18 and none after, S at lead 9 is 0.625 (the straight line gives 0.5); at the steps S is the shift itself; S has a value at exactly the leads where the straight line has one.
- W with no past errors is the straight line; at leads 3 to 5 W's weight equals 1 + (k / (k + 120)) x (sum(e x) / sum(x x) - 1); a past error valid at or after the cycle changes nothing.
- The bootstrap gives a zero-width interval when both methods have the same errors, and the same numbers twice.
- The refusals above.

Check: the new tests pass, and so does the whole suite.

### Step 5. The fills, on the development airports, once
**Gate first (stop on any difference, before S or W is computed).** From `screen_pred` files alone: B's weights, 6-hourly and hourly values recomputed from the two curves and the observations equal the saved `weight_b`, `b_6hourly` and `b_hourly` at every row; the straight line recomputed equals `a_shift` and `a_hourly` at every row; the MAEs of A and B equal `screen_scores.csv`'s, unrounded, on the hourly set (400,532 rows), the 6-hourly set (69,608) and, for A, the daily maximum.

Then the comparisons of D138.3, its descriptive figures and its intervals. Outputs in `data/processed/session142_stage_e/`: `dev_scores.csv`, `dev_intervals.csv`, `dev_choice.txt` (the comparisons and the fill chosen) and `dev.meta.txt` (script, input and output SHA-256).

Print the gate, the comparisons and the choice.

### Step 6. A against B at the claim airports, once
**Gate first (stop on any difference, before B is scored).** From `look_pred` files: the straight line recomputed equals `shift` and `blend` at every row; the blend's MAEs equal `look_bar.csv`'s at all 18 airport and verdict pairs, unrounded, on the main rows (n as F186.2); the daily maxima of the observation, the GFS curve and the blend equal `look_days.csv`'s.

Then D138.4's comparison and intervals and, only if Step 5 chose S or W, D138.3(e)'s figures for it. Outputs beside Step 5's: `claim_scores.csv`, `claim_intervals.csv`, `claim_summary.txt`, `claim.meta.txt`.

Print the gate, the comparison and the rule's outcome.

### Step 7. F187, then its two places in the documents
Append F187 to DECISIONS.md, at most about 40 lines: the opening line says that nothing in it is a claim and that F186's verdicts stand; the gates; the fills (headline, airports and folds for each comparison, the choice, per-airport MAEs, the daily maximum, intervals); A against B (per airport and output: both MAEs, the difference, the interval; the rule's three parts and its outcome under D138.4(c)); the six intervals of D138.5; readings for the owner; the committed files' SHA-256; what was not done. A headline over airports is given only as a part of D89.6's rule and labelled so. No cause is claimed.

Then:
- SPEC 11.8, "After the look (DECISIONS D138, F187)", at most 14 lines: the two fills and what was chosen; A against B and what the rule says; the six intervals over the AIFS curve in one sentence; and that all of it is described on spent data, changes no verdict, and is not a claim.
- RESULTS 7.7: one short closing paragraph with the same three points in plain words, labelled a description, with its sources rows. README gets none of it.

Check each number against its file. Section 3.4's span once more.

## Scope list
May create: `scripts/session142_fill_and_weights.py`, `tests/test_session142.py`, `data/processed/session142_stage_e/` (the eight files above), `notes/session-142-output.txt`.
May edit: `DECISIONS.md`, `DECISIONS-archive.md` (by the archive script only), `STATUS.md`, `SPEC.md`, `RESULTS.md`, `README.md`, `scripts/README.md`, `data/README.md`.
Nothing else. ANALYSIS, CLAUDE, `docs/PROJECT-INSTRUCTIONS.md`, `src/`, `deploy/` and every existing script and test are not touched.

## End-of-session steps
CLAUDE.md's, in full. Live index as D138.9. The citation test fails between Step 1 and F187, on D138's forward citation: that is expected. In STATUS:
- The top paragraph: stage E's first step is done and written up. Stage E's section becomes as short as stage D's: the three results, that the look is spent, F187's two outcomes, and that any use carries SPEC 11.6's caveats.
- The session order becomes D138.8's. The entry on ranges that widen on uncertain days (D131.11) stays under "Later"; stage F's line says its refit and version rules are settled with the live blend's design.
- "Rules in force" gains: a live blend's test must be pre-registered before any 2026-27 value is scored (SPEC 2.5, D138.8(c)). Section 3.4's new line numbers and the new test count are given.
- It ends with: "**Next planning session:** Review session 142 and commit. Then plan session 143 (D138.8), the live blend's design, collecting the owner's rulings in one round."

Consistency-check findings go in the output file. Stop and wait for review. Do not commit.

## D138 (copy exactly; the lines between the markers)

<!-- D138 START -->

---

## 2026-12-28: Session 142 decision: F186 accepted, two other hourly fills, learned weights against the plain average, and what follows stage E (owner, planning chat)

**D138. Owner decisions, planning chat (after session 141's commit): F186 accepted; two other ways to fill the hours between the 6-hourly steps, chosen on the development airports; the comparison of the plain average (A) and learned weights (B) at the six claim airports (D137.4) and what it decides; intervals for the blend's margins over the AIFS curve; what follows stage E; and Live index changes.** Written at the start of session 142, before any other edit and before any of these scores. All of it is on spent data: build choices and descriptions, never results (SPEC 2.5). No verdict of F186 changes, and no value valid on or after 2026-08-01 has been read or scored.

- **D138.1 F186 accepted,** with its readings (F186.9).
- **D138.2 What the planning chat had seen when these rules were written.** Session 140's committed development figures: A's MAE is 17.6 % below the GFS curve's at the 6-hourly leads and 10.4 % below it between them, and B's gain over A is 1.77 % at those leads and 0.09 % between them (from `screen_descriptive.csv`, headline of six). F186.4's figures for A at the claim airports. No score of S or W anywhere, and none of B at a claim airport.
- **D138.3 The hours between the steps (owner, 2026-12-28).** The 6-hourly blend is A throughout, so all fills are equal at leads 6, 12, ..., 48. x(a) is A's shift at step a (D136.4(a)).
  (a) **L, the straight line,** D136.4(b), is the method to beat.
  (b) **S, a smooth curve.** Between steps a and b = a + 6, with t = (n - a) / 6, the shift is (2t^3 - 3t^2 + 1) x(a) + (t^3 - 2t^2 + t) m(a) + (3t^2 - 2t^3) x(b) + (t^3 - t^2) m(b). The slope at a step is half the difference between the steps either side: m(a) = (x(b) - x(a - 6)) / 2 and m(b) = (x(b + 6) - x(a)) / 2. Where the outer step has no shift, or there is none (before 6, after 48), that slope is x(b) - x(a). At leads 3 to 5 it is lead 6's shift. So S has a value exactly where L has one.
  (c) **W, learned neighbour weights.** Between steps, the shift is u x(a) + v x(b), one pair per airport and lead, the four cycle hours together, starting at the straight line's u0 = 1 - t and v0 = t. For the forecast from cycle c, the past errors are all rows of that airport and lead, from cycle 2025-08-01T00 on, whose valid time is before c and which have an observation, a GFS curve value and both shifts. With r = observation - GFS curve - (u0 x(a) + v0 x(b)), k their number and g = 1 + 120 / k, the changes p and q solve g S11 p + S12 q = R1 and S12 p + g S22 q = R2, where S11, S12 and S22 are the sums of x(a)x(a), x(a)x(b) and x(b)x(b), and R1 and R2 those of r x(a) and r x(b). Then u = u0 + p and v = v0 + q. If k, S11 or S22 is 0, p and q are 0. At leads 3 to 5 there is one weight, on lead 6's shift, starting at 1: p = R1 / (g S11). The 120 is D136.5(b)'s, 30 days of 4 cycles. No weight is clipped.
  (d) **The choice,** by D89.6 on D136.6's hourly set at the six development airports: S against L; then W against whichever is left. The one left at the end is the fill the live blend's design starts from. No other fill is tried.
  (e) Descriptive, deciding nothing: the MAE between the steps, at leads 3 to 5, and at leads 3 to 24 and 25 to 48; the daily maximum of each (D98.10), against L's; W's weights by lead. If S or W is chosen, and only then, it is scored against L at the six claim airports too, hourly and daily maximum: a description that cannot undo the choice. The claim (F186) is about L only, so a live tool using another fill would not carry it.
- **D138.4 A against B at the six claim airports (D137.4; owner, 2026-12-28).**
  (a) Both use L between the steps, so A is the blend of F186. B is D136.5(b) unchanged, computed from the look's saved curves. No model is fitted.
  (b) Reported per airport: the MAE of each, the difference and its interval, on the hourly rows and the days of F186's main verdicts (observation, raw GFS, the GFS curve, A and B all present) and on the 6-hourly rows (observation and both curves present); and B's weights by lead.
  (c) What it decides: D89.6 is applied to B against A on the hourly rows, with these six airports in place of the development ones. If B fails, learned weights are dropped and the live blend uses A. If B passes, the owner rules at the live blend's design. B is never adopted by this rule alone.
- **D138.5 Intervals for the blend's six margins over the AIFS curve (F186.9(2)).** For D136.10(c)'s rows, the margin and the difference in degrees C with an interval each. The verdicts stand at 4 of 6 whatever the intervals show, and no write-up counts them in another way.
- **D138.6 The intervals.** 95 %, by a moving-block bootstrap: blocks of 14 consecutive dates, 10,000 resamples, over the 365 dates 2025-08-01 to 2026-07-31. An hourly or 6-hourly row belongs to its cycle's UTC date, a daily maximum to its local date; a date with no row counts nothing. Each resample joins 27 blocks, their first dates drawn evenly from the 352 possible ones, and keeps the first 365 dates. Each interval starts a fresh `numpy.random.default_rng(142)` and draws all first dates at once, as a 10,000 by 27 array. For each resample the two MAEs are taken over its rows; the ends are the 2.5 and 97.5 percentiles (numpy's default) of the difference and of the percent margin. The headline of a D89.6 comparison gets one too, with the same dates at all six airports. They describe luck within one year, not change between years, and decide nothing.
- **D138.7 No independent agent.** The session feeds no claim (D133.7(e)). Its two gates reproduce the saved figures exactly, and the planning chat recomputes the new ones at the review.
- **D138.8 What follows stage E (owner, 2026-12-28).** Session 143 opens the live blend.
  (a) It is a second output of the live tool, logged separately and shown beside today's curve. The logged `corrected` value does not change, so the live test (D105.5) and the range test (D129.5) go on untouched.
  (b) Stage F's rules for refits and for version changes, for GFS and AIFS, are settled in the same design: the claimed method refits AIFS monthly, while the live tool does not retrain (D103.5).
  (c) A test of the live blend on 2026-27 is pre-registered in that work. By SPEC 2.5 this must be committed before any 2026-27 value is scored in any test. If another test's look falls due first, the owner rules.
  (d) Then stage H's named candidate (D131.11). A GFS v17 Service Change Notice goes ahead of all of it.
- **D138.9 Live index.** Removed (archived): D134, D136 and D137 (stage E's rulings, lock and look; the look is spent and SPEC 11 restates them; D134.7's range test readings stay binding from the archive and are held in the frozen script) and F186 (accepted; SPEC 11.7). Added: D138 and F187 (F187 when it is written). After session 142: D93, D103, D105, D118, D138, F187.
<!-- D138 END -->
