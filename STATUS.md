# STATUS.md: where the project is right now

_This file is a snapshot, overwritten each session, kept to about 10 KB
(D133.7(f)). History of every earlier STATUS.md is in git._

_Last updated: 29 December 2026, after session 143._

---

## Where the project is right now

The end goal (D118.5): a live tool for ten or more airports that corrects
every GFS run into an hourly curve to 48 hours ahead, plus the daily
maximum. Version 1 is live and public. Stages A, C and D (on AIFS) are done.
Stage E's first step is done and written up in SPEC 11, RESULTS 7.7 and README
(F186, F187). Stages B and H are open. The live version of the blend is
designed, its 2026-27 test is locked (D139), and its code is built and gated
(F188). It is not live yet.

### What is live

- **MLwx-live (stage G), 49 airports.** Public repo zadams03/MLwx-live, page
  https://zadams03.github.io/MLwx-live/. Deployed 2026-11-16 (D130.2):
  MLwx-live `afc970b`, `MLWX_COMMIT` `9f22ade` (session 134), `MODELS_TAG`
  `gfs-models-49` (in the private repo `zadams03/MLwx-models`, D127.2),
  schedule :15 and :40.
- **The 8-in-10 ranges** are on that page at the 12 airports of D103.4,
  labelled "not yet verified" (D129.10). `src/mlwx/data/gfs_ranges.csv` is
  not changed before the range test's looks (D129.4).
- **The MOSMIX saver**, private repo `zadams03/MLwx-mosmix`, commit
  `09418d0`, running since 2026-11-14 (D124.2, D127.3). No test uses it.

- **MLwx-live runs session 134's code.** Session 143's code (the 48-hour
  catch-up and the blend pass) goes live only at the owner's redeploy.

### The live blend: built, not live (D139, F188, SPEC 11.9)

A second output at the 49 live airports: the logged corrected GFS curve and an
AIFS curve refit monthly, averaged, with the straight-line fill. Files of its
own under `blend/` and `aifs/`; on the page a third line and a "Blend max"
column, labelled as under test. If AIFS has not come by 20 hours after the
cycle starts, that cycle has no blend. The runner makes it only when given
`--aifs-models`; without it every output is as before.

- Its daily maximum is the read-off plus a running correction, adopted on
  spent data (F188.2): 3.14 % lower MAE over the 12 airports of stage E, lower
  at 8 of 12, which is exactly the number the rule needs. Not a claim.
- Still needed before it can run: the AIFS data since 2026-07-30, the training
  tables, the first refit, the refit workflow and the template (session 144).

### Pre-registered tests still to be scored

No 2026-27 value has been scored. No accuracy figure is computed or shown
before a test's look (D103.2, D105.6). Each period is scored once, after it
ends. Period A ends at the last cycle before GFS v17, or on 2027-07-31.

- **Stage B, the 2026-27 GFS forward test** (D73, D77.6, D79). Models
  frozen; hold rule D73.8. How to run it: D125.5 and F174. In order:
  session 86's `--build`, accepted only if
  `scripts/session131_stageb_build_check.py` says PASS; session 87's
  competitor fetch, its `--gate` first; then
  `scripts/session131_stageb_score.py`.
- **The live test** (D105.5). Script `scripts/session129_live_score.py`,
  gated and frozen (D123, F172). It waits 7 days after a period's last
  valid hour. The seven files pinned by `tests/test_pinned_files.py` do not
  change before both looks (D125.4).
- **The range test** (D129.5 to D129.9, D134.7). Script
  `scripts/session139_range_score.py`, gated, independently checked and
  frozen (F183.2 to F183.4). For each period it runs after the live test's
  look, on the observations that look saved; if the rows differ it stops.
  `src/mlwx/ranges.py`, which it imports, is pinned until then (D136.14).
  What the look should know: F178.9.
- **The live blend's test** (D139.11, SPEC 11.9). Runs after the live test's
  look for the same period, on the observations that look saved. It scores the
  blend as issued, from its first live cycle, at the 12 airports of stage E and
  the other 37 separately. Its script is written, gated, checked and committed
  in session 144, before any 2026-27 look is run in any test. Until then
  nobody computes an error from the blend's files.

### Stage D on AIFS: done

The AIFS curve passes at 6 of 6 new airports for AIFS, 2025-08-01 to
2026-07-31; the smallest margin is +5.310 %, at SBGR against raw AIFS (F182,
SPEC 10.7). The look is spent. Any use carries F182.6's caveats.

### Stage E: its first step is done (F186, SPEC 11.7)

The blend is the plain average of the corrected GFS and corrected AIFS curves
at the 6-hourly leads, spread to every hour by a straight line. Three results
at six new airports, 2025-08-01 to 2026-07-31, counted separately:

- Hourly curve: 6 of 6; smallest margin +5.883 %, at OEJN against the GFS
  curve.
- Daily maximum: 6 of 6; smallest margin +5.355 %, at OEJN against the GFS
  curve.
- 6-hourly steps, against the AIFS curve: 4 of 6; smallest margin -0.606 %, at
  SAEZ. KMIA fails too.

The look is spent. Any use carries SPEC 11.6's caveats. Since then, on spent
data and not claims: the straight line and the plain average stay (F187, SPEC
11.8), and ANALYSIS 4.3 compares the blend with NBS, the NBM grid, MAV and
ECMWF IFS (F188.4).

`../MLwx-aifs-pull` and `../MLwx-aifs-pull2` are read only. Session 139's
`--verify` is not run again: it writes there.

### Session order (D139.10)

1. Session 143's review and commit.
2. The owner's redeploy, for the 48-hour catch-up (D139.9), and the owner's
   AIFS pull for all 49 airports from 2026-07-30: about 2 hours, 29 GB
   downloaded. The two commands are in F188.7.
3. Session 144: the training tables, the first refit, the refit workflow, the
   template, a dry run, and the blend test's scoring script, gated and frozen.
4. The owner's redeploy with the blend, recorded in the next DECISIONS entry.

A GFS v17 Service Change Notice goes ahead of these. Later: stage H's named
candidate, ranges that widen on uncertain days (D131.11, not opened);
WeatherNext on hold (D107.4).

---

## Rules in force that are easy to miss

- **GFS v17 (D93.5, D93.15, D103.10).** A weekly scheduled task checks for
  the notice. Until the first operational v17 cycle is recorded in a
  DECISIONS entry, the config says v16. That cycle also ends period A
  (D105.5(e)). Cycles logged as v16 between the go-live and the redeploy are
  listed in that entry (D125.6).
- **No manual run of MLwx-live between :35 and :55 past the hour (D112.8).**
- **The outside scheduler (D125.7, D139.9).** Its rule has fired: cycle
  2026-12-02 00z was lost, and 8 of 249 cycles were issued more than 18 h after they started.
  The answer is a 48-hour catch-up, live only after the owner's redeploy. After
  that redeploy the question is reopened, by a new entry, only if another cycle
  is lost.
- **One expected `[BAD]` (D131.12).** Each of stage B's three
  `--guard-check` self-tests, run by hand, prints one `[BAD]` case (its
  made-up first v17 cycle, 2026-11-15, is now rightly allowed).
- **The live blend's test is pre-registered, in D139.11,** locked at session
  143's commit, before any 2026-27 value is scored in any test.
- **AIFS version, refit and late-data rules:** D139.3 to D139.5. A cell with
  fewer than 365 training rows gets no model, and its airport no blend that
  month. RCSS has 366 for a refit at 2026-08-01.
- **AIFS files are coarser since 2026-10-20** (temperatures in steps of 0.25 K,
  were 0.03). On spent data the blend's MAE changes by +0.013 % (F188.3).
- **A change to a logged value or a model** is recorded in DECISIONS before
  it goes live (D105.5(k)).
- **SPEC 3.4's span** is now lines 262 to 293: 2,050 bytes, SHA-256
  `a02cbe9e03b52d881fab01c7ec3c9612effdaa5d049e97cd0e0ba369803e9ef9`. Every
  SPEC edit checks it is unchanged (D115.4).
- **Fifteen frozen scripts** are never edited
  (`tests/test_frozen_scripts.py`). Stage C's, D's and E's looks are not
  run again.
- **Tests (D116.2):** `.venv/bin/python -m unittest discover -s tests`;
  701 tests (one skipped when no YAML parser is installed). Gates that
  read the pulls or the network are run by hand: `tests/test_live_blend.py`.

---

## Open questions

- **AIFS from GitHub Actions is untested** (D139.10), and so is the fallback
  to ECMWF's AWS bucket on the network: it answered 503 on 2026-12-29 (F188.6).
- **The daily maximum's correction** passed with none to spare, and most of its
  gain is at KMIA and WSSS (F188.8). The 2026-27 test judges it.
- **ANALYSIS.md's Part 1 captions (F176, D128.1).** The NBM grid read at
  KSFO's own position turns the curve's lead there into a deficit. Whether
  the captions change is for the owner.
- **DWD's terms (F171.9).** They were read on a page that does not name
  MOSMIX. The reading (CC BY 4.0 with credit) is not confirmed with DWD.
- **Station guidance in stage E (D121.3).** Parked. Any use first needs an
  owner's ruling on the rule that every airport is treated the same (SPEC
  2.5).

---

## Next

**Next planning session:** Review session 143 and commit. Then the owner's redeploy (D139.9) and AIFS pull (D139.10), and plan session 144: tables, first refit, refit workflow, template, dry run and the test's scoring script.
