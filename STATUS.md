# STATUS.md: where the project is right now

_This file is a snapshot, overwritten each session, kept to about 10 KB
(D133.7(f)). History of every earlier STATUS.md is in git._

_Last updated: 1 January 2027, after session 144._

---

## Where the project is right now

The end goal (D118.5): a live tool for ten or more airports that corrects
every GFS run into an hourly curve to 48 hours ahead, plus the daily
maximum. Version 1 is live and public. Stages A, C and D (on AIFS) are done.
Stage E's first step is done and written up in SPEC 11, RESULTS 7.7 and README
(F186, F187). Stages B and H are open. The live version of the blend is
designed, its 2026-27 test is locked (D139), and everything it needs is built,
gated and tried in a dry run (D140, F189). It is ready but not live: what it
still needs is the owner's steps of F189.

### What is live

- **MLwx-live (stage G), 49 airports.** Public repo zadams03/MLwx-live, page
  https://zadams03.github.io/MLwx-live/. Since 2026-12-31 (D140.2): MLwx-live
  `4786c95`, `MLWX_COMMIT` `546b11b` (session 143), with the 48-hour
  catch-up; `MODELS_TAG` `gfs-models-49` (in the private repo
  `zadams03/MLwx-models`, D127.2); schedule :15 and :40. It makes no blend.
- **The 8-in-10 ranges** are on that page at the 12 airports of D103.4,
  labelled "not yet verified" (D129.10). `src/mlwx/data/gfs_ranges.csv` is
  not changed before the range test's looks (D129.4).
- **The MOSMIX saver**, private repo `zadams03/MLwx-mosmix`, commit
  `09418d0`, running since 2026-11-14 (D124.2, D127.3). No test uses it.

### The live blend: ready, not live (D139, D140, F189, SPEC 11.9)

A second output at the 49 live airports: the logged corrected GFS curve and an
AIFS curve refit monthly, averaged, with the straight-line fill. Files of its
own under `blend/` and `aifs/`; on the page a third line and a "Blend max"
column, labelled as under test, with the month of the models used. If AIFS has
not come by 20 hours after the cycle starts, that cycle has no blend. Nothing
about it can change or stop today's curve (D140.8).

- Its daily maximum is the read-off plus a running correction, adopted on
  spent data (F188.2). Not a claim.
- **The monthly refit** (`src/mlwx/aifs_monthly.py`; workflow in
  `deploy/mlwx-models/`, for the private repo MLwx-models): 01:25, 07:25,
  13:25 and 19:25 UTC on days 1 to 3 of a month, and by hand. Its rules are in
  D140.4 to D140.7: where rows come from, which observation a row gets, day 1
  waits for a missing cycle and day 2 goes on without it, fewer rows than the
  month before is never published, and a published month is never changed.
- The base tables (2025-02-26 00z to 2026-12-31 18z) and the local fits of
  December and January are in `../MLwx-aifs-live-build/`. The local fits were
  for the dry run only: the live models are made on GitHub (D140.5).
- **Still needed, by the owner, one at a time (F189.8):** the base tables'
  Release, the refit workflow, January's refit there, `--reproduce` here
  (PASS, or nothing is deployed), the redeploy, and a look at the first blend
  cycle by counts only.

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
  change before its looks and the blend test's looks are done (D125.4,
  D140.11). The blend files' columns do not change before then either.
- **The range test** (D129.5 to D129.9, D134.7). Script
  `scripts/session139_range_score.py`, gated, independently checked and
  frozen (F183.2 to F183.4). For each period it runs after the live test's
  look, on the observations that look saved; if the rows differ it stops.
  `src/mlwx/ranges.py`, which it imports, is pinned until then (D136.14).
  What the look should know: F178.9.
- **The live blend's test** (D139.11, SPEC 11.9). Runs after the live test's
  look for the same period, on the observations that look saved. It scores the
  blend as issued, from its first live cycle, at the 12 airports of stage E and
  the other 37 separately. Script `scripts/session144_blend_score.py`, gated,
  independently checked and frozen (F189.6). It needs the live test's look,
  the first v17 cycle and the first blend cycle, both recorded in DECISIONS
  (D140.10(a)). Nobody computes an error from the blend's files before a look.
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

`../MLwx-aifs-pull`, `../MLwx-aifs-pull2` and `../MLwx-aifs-pull3` (2026-07-30
to 2026-12-31, complete) are read only. Session 139's `--verify` is not run
again: it writes there.

### Session order (D140.12)

1. Session 144's review and commit.
2. The owner's steps of F189.8, ending in the redeploy with the blend.
3. Session 145: the redeploy and the first blend cycle recorded, and stage H's
   named candidate opened.

A GFS v17 Service Change Notice goes ahead of these. Stage H's named candidate
is ranges that widen on uncertain days (D131.11, not opened). WeatherNext is
on hold (D107.4).

---

## Rules in force that are easy to miss

- **GFS v17 (D93.5, D93.15, D103.10).** A weekly scheduled task checks for
  the notice. Until the first operational v17 cycle is recorded in a
  DECISIONS entry, the config says v16. That cycle also ends period A
  (D105.5(e)). Cycles logged as v16 between the go-live and the redeploy are
  listed in that entry (D125.6).
- **No manual run of MLwx-live between :35 and :55 past the hour (D112.8).**
- **The outside scheduler (D125.7, D139.9).** Closed by the 48-hour catch-up,
  live since 2026-12-31 (D140.2). The question is reopened, by a new entry,
  only if another cycle is lost.
- **One expected `[BAD]` (D131.12).** Each of stage B's three
  `--guard-check` self-tests, run by hand, prints one `[BAD]` case (its
  made-up first v17 cycle, 2026-11-15, is now rightly allowed).
- **The live blend's test is pre-registered, in D139.11,** locked at session
  143's commit, before any 2026-27 value is scored in any test.
- **AIFS version, refit and late-data rules:** D139.3 to D139.5, D140.4 to
  D140.7. A cell with fewer than 365 training rows gets no model, and its
  airport no blend that month. For January 2027 the smallest has 518 (RCSS).
- **Deploy files are given to the owner whole,** parsed as YAML first (D140.9).
- **AIFS files are coarser since 2026-10-20** (temperatures in steps of 0.25 K,
  were 0.03). On spent data the blend's MAE changes by +0.013 % (F188.3).
- **A change to a logged value or a model** is recorded in DECISIONS before
  it goes live (D105.5(k)).
- **SPEC 3.4's span** is now lines 262 to 293: 2,050 bytes, SHA-256
  `a02cbe9e03b52d881fab01c7ec3c9612effdaa5d049e97cd0e0ba369803e9ef9`. Every
  SPEC edit checks it is unchanged (D115.4).
- **Seventeen frozen scripts** are never edited
  (`tests/test_frozen_scripts.py`). Stage C's, D's and E's looks are not
  run again.
- **Tests (D116.2):** `.venv/bin/python -m unittest discover -s tests`;
  776 tests (two skipped when no YAML parser is installed). Gates that read the pulls or the network are run
  by hand: `tests/test_live_blend.py --gate`, `tests/test_aifs_monthly.py
  --gate`.

---

## Open questions

- **AIFS from GitHub Actions is untested** until the owner's first refit run
  there, which fetches one cycle and compares it (D140.5). The fallback to
  ECMWF's AWS bucket is untested on the network too (F188.6).
- **IEM from the owner's computer:** some IPv4 connections fail at random and
  each costs 120 s (F189.9). Only local runs that fetch are slowed.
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

**Next planning session:** Review session 144 and commit. Then the owner's steps of F189, one at a time: the base tables, the refit workflow, January's refit and its check, and the redeploy with the blend. Then plan session 145: record the redeploy and the first blend cycle, and open stage H's named candidate (D131.11).
