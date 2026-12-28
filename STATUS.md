# STATUS.md: where the project is right now

_This file is a snapshot, overwritten each session, kept to about 10 KB
(D133.7(f)). History of every earlier STATUS.md is in git._

_Last updated: 28 December 2026, after session 140._

---

## Where the project is right now

The end goal (D118.5): a live tool for ten or more airports that corrects
every GFS run into an hourly curve to 48 hours ahead, plus the daily
maximum. Version 1 is live and public. Stages A, C and D (on AIFS) are done;
stage E's first step is locked, its look not run; stages B and H are open.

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

### Stage D on AIFS: done

The AIFS curve passes at 6 of 6 new airports for AIFS, 2025-08-01 to
2026-07-31; the smallest margin is +5.310 %, at SBGR against raw AIFS (F182,
SPEC 10.7). The look is spent. Any use carries F182.6's caveats.

### Stage E: locked, its look not run (D134, D136, F185, SPEC 11)

- **The method:** the plain average, half and half, of the corrected GFS and
  corrected AIFS curves at the 6-hourly leads, spread to every hour from 3 to
  48 as a shift of the GFS curve. The daily maximum is read off it.
- **The screen (development airports, spent data, never a result).** The
  average beat both curves. Weights learned from past errors and AIFS values
  as extra GFS inputs were not adopted. The daily maximum is in the claim.
- **Claim airports, drawn once (D134.5): EHAM, KMIA, KSEA, OEJN, WSSS, SAEZ.**
  No table is built there yet and no value has been read by this work.
- **Expected (D136.11):** hourly curve 6 of 6; daily maximum 6 of 6; 6-hourly
  steps against the AIFS curve at least 4 of 6.
- **The second AIFS pull is accepted (D136.2).** `../MLwx-aifs-pull2` is read
  only, like `../MLwx-aifs-pull`. Session 139's `--verify` is not run again:
  it writes there. The pull is checked by the hashes in
  `data/processed/session140_stage_e/claim_inputs.csv` (3,701 files).
- **Scripts, frozen:** `scripts/session140_stage_e.py` (the core),
  `scripts/session140_stage_e_look.py` (table builder and look) and
  `scripts/session140_independent_check.py`. The first two must be committed
  before the look will run.
- **Session 141, in this order, each once (D136.12(f)):**
  `session140_stage_e_look.py --build-claim --confirm-build 141`, then
  `--pipeline-check`, then `--look --confirm-look 141`, then
  `session140_independent_check.py --claim`. If it stops, nothing is fixed or
  rerun without an owner's entry (D133.3).

### Session order (D136.15)

1. Session 140's review and commit.
2. Session 141: the claim tables, the pipeline check, the look, the
   independent check and the finding.

A GFS v17 Service Change Notice goes ahead of these. Later: stage F; a named
stage H candidate, ranges that widen on uncertain days (D131.11, not opened);
WeatherNext on hold (D107.4).

---

## Rules in force that are easy to miss

- **GFS v17 (D93.5, D93.15, D103.10).** A weekly scheduled task checks for
  the notice. Until the first operational v17 cycle is recorded in a
  DECISIONS entry, the config says v16. That cycle also ends period A
  (D105.5(e)). Cycles logged as v16 between the go-live and the redeploy are
  listed in that entry (D125.6).
- **No manual run of MLwx-live between :35 and :55 past the hour (D112.8).**
- **The outside scheduler (D125.7).** None is built. It is reopened, by a new
  entry, if any cycle is lost or any issue lag exceeds 18 h.
- **One expected `[BAD]` (D131.12).** Each of stage B's three
  `--guard-check` self-tests, run by hand, prints one `[BAD]` case (its
  made-up first v17 cycle, 2026-11-15, is now rightly allowed).
- **A change to a logged value or a model** is recorded in DECISIONS before
  it goes live (D105.5(k)).
- **SPEC 3.4's span** is now lines 259 to 290: 2,050 bytes, SHA-256
  `a02cbe9e03b52d881fab01c7ec3c9612effdaa5d049e97cd0e0ba369803e9ef9`. Every
  SPEC edit checks it is unchanged (D115.4).
- **Fifteen frozen scripts** are never edited
  (`tests/test_frozen_scripts.py`). SPEC 10's look and stage C's are not run
  again.
- **Tests (D116.2):** `.venv/bin/python -m unittest discover -s tests`;
  629 tests, about 70 s (one skipped when no YAML parser is installed).

---

## Open questions

- **ANALYSIS.md's Part 1 captions (F176, D128.1).** The NBM grid read at
  KSFO's own position turns the curve's lead there into a deficit. Whether
  the captions change is for the owner.
- **A checker mismatch that could stop session 141 (F185.10(4)).** Only if a
  claim airport has a test row with incomplete GFS features; the look and the
  checker treat that row's shift differently. The bar would not change. For
  the owner, before the look.
- **DWD's terms (F171.9).** They were read on a page that does not name
  MOSMIX. The reading (CC BY 4.0 with credit) is not confirmed with DWD.
- **Station guidance in stage E (D121.3).** Parked. Any use first needs an
  owner's ruling on the rule that every airport is treated the same (SPEC
  2.5).

---

## Next

**Next planning session:** Review session 140 and commit. Then plan session 141: the claim tables built by the committed builder, then stage E's look, once (D136.10, D136.15).
