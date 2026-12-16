#!/usr/bin/env python3
"""Session 137: stage D locked on AIFS (DECISIONS D132): the claim airports' AIFS tables, the look script and
its gate. The look itself (--look) is run once, in session 138, and refuses in session 137 (D132.9(e)).

Offline: no network call. Every score at the development airports is a build-choice score on spent data
(SPEC 2.5, D131.10), never a result.

Modes (docs/sessions/session-137.md):

  --build-check     Step 2, D132.9(a). This script's table builder (positions, weights, station elevation and
                    observation code as inputs) rebuilds session 136's six development tables into a temporary
                    folder; each must equal session 136's file byte for byte.
  --build-claim     Step 3, D132.3(a), (b), D132.9(b). The six claim airports' tables, written once to
                    data/processed/session137_aifs/aifs_claim_<ICAO>.csv.gz with table.meta.txt. Prints counts
                    only for rows valid on or after 2025-08-01, never a value.
  --pipeline-check  Step 4, D132.9(c). Claim airport rows valid before 2025-08-01 only: raw AIFS's mean error
                    and MAE at leads 6 to 24. Rows valid later are skipped on their valid time before any value
                    is read, and the statistic refuses any such row.
  --gate            Step 5, D132.9(d). The development airports only. The look's code path (monthly refits,
                    tracker, bar sets) on session 136's six tables reproduces screen_scores.csv exactly (every
                    cell's n and MAE). Then the bar and the daily maximum's descriptive figures, as a smoke test
                    on spent data, written to data/processed/session137_aifs/gate_*.csv.
  --guard-check     Step 6, D132.9(e). Shows each refusal of --look, with no claim table read.
  --look --confirm-look 138
                    The look (D132.4 to D132.8), at the six claim airports only. NOT RUN IN SESSION 137. Refuses
                    without the flag; with any airport list other than the six claim airports; if any
                    data/processed/session138_* exists; if this script is not committed and unchanged (its
                    SHA-256 equal to the one tests/test_frozen_scripts.py holds); and if any claim table's
                    SHA-256 differs from its constant. No refusal compares a date with the real date (D131.12).
                    Writes data/processed/session138_aifs/look_*.

The frozen method (D132.3): per claim airport, cycle hour and lead (6 to 48 every 6 hours), one LightGBM model
refit at the start of each month 2025-08 to 2026-07 on the complete-case rows valid before the month's first
day (from 2025-02-26 on), predicting the rows whose cycle is in that month; plus D97.4's tracker (w = 0.02, one
per airport, cycle hour and lead, b = 0 at 2025-08-01T00:00, updated in ascending valid time by the baseline's
own errors on scored rows valid before the forecast's cycle, never reset). Rows with every feature and no
observation are predicted and corrected, never scored (D98.7).

Imported read only: scripts/session136_aifs_screen.py (features, persistence_valid, terrain,
load_manifest_meta, version_label, the table columns, fmt, csv_bytes, gz_bytes, write_new, and its imports:
session 135's pull readers, session 96's load_obs and nearest_obs, session 114's elevation_correction and
station_elevations, session 104's local_day, day_cycle and usable_day, and through session 104, session 97's
fit_predict, mae and mean_error and session 103's track). Session 136's own builder refuses any airport outside
the six development airports, so the builder is written here with the airport's inputs as arguments and gated
against session 136's files (D132.9(a)).

No em-dashes in any text here (D76.6).
"""

import os
import sys

sys.dont_write_bytecode = True
os.environ.setdefault("MLWX_LIBOMP_PATH_SET", "1")     # skip session 86's process restart (D93.3)

import argparse  # noqa: E402
import bisect  # noqa: E402
import csv  # noqa: E402
import datetime as dt  # noqa: E402
import gzip  # noqa: E402
import hashlib  # noqa: E402
import shutil  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import session136_aifs_screen as s136  # noqa: E402

s135 = s136.s135
SCRIPT = Path(__file__).resolve()
PROCESSED = ROOT / "data" / "processed"
OUT = PROCESSED / "session137_aifs"
S136_OUT = s136.OUT
S136_SCRIPT_SHA256 = "bb1b9702f96a57bd484c9e2ef9135422ec6d5b413f1502a908a2c155133d295a"   # session 136's table.meta.txt
AIRPORTS_CSV = PROCESSED / "session90_airports.csv"
FROZEN_TEST = ROOT / "tests" / "test_frozen_scripts.py"

DEV = s136.DEV                                      # ICAO: observation code
CLAIM = ("EPWA", "KATL", "KDAL", "RJTT", "ZUUU", "SBGR")     # D130.7, D132.3
OTHER_RECORD = s136.OTHER_RECORD                    # never touched here
DEV_TZ = {"EGLC": "Europe/London", "LFPG": "Europe/Paris", "KDSM": "America/Chicago",
          "YSDU": "Australia/Sydney", "KRNO": "America/Los_Angeles", "KSFO": "America/Los_Angeles"}  # D98.10(a)

LIMIT = s136.LIMIT                                  # 2026-07-31T23:00 UTC
CUT = dt.datetime(2025, 8, 1)                       # D132.4: the look's first cycle; the pipeline check's cutoff
LOOK_END = dt.datetime(2026, 8, 1)                  # cycles before this
LEADS = s136.LEADS                                  # 6 to 48 every 6 hours
CYCLE_HOURS = s136.CYCLE_HOURS
MONTHS = s136.MONTHS                                # 2025-08 .. 2026-07
FOLDS = s136.FOLDS
W = 0.02                                            # D97.4
DAY = dt.timedelta(days=1)
HOUR = dt.timedelta(hours=1)
GROSS = 8.0                                         # D132.9(c): degrees C
LOOK_CONFIRM = "138"
LOOK_OUT = PROCESSED / "session138_aifs"
GPI_LEVELS = ("3", "4", "3+4", "5")                 # D132.8(b)

# D132.9(b): the six claim tables' SHA-256, as written by --build-claim (table.meta.txt), held here (D98.2).
CLAIM_TABLE_SHA256 = {
    "EPWA": "6ddfdea3a281910f97c2135c3a94dc8d210b350d483f616567043281cd384ca2",
    "KATL": "f558198d0cfe636694547fe05d1048611c877d06b0829e0dde304483a95abda8",
    "KDAL": "7ca7337978cf052cea25bab8c964dedb4921a150fb4562424b73b8af1051d7ed",
    "RJTT": "03d989c135c9e78e29dffd336757fbf4b771058d7836ce719e8a320d2e7bd55e",
    "ZUUU": "13fa1ca28318d3b90bfbc7fed5228d400997e9a048d1890d76dc341db4631cdd",
    "SBGR": "60d0c17d8ddd972f27bd05eeffd342adda6ae5ff958de2f0c6d093caf4e0329b",
}
CLAIM_META_SHA256 = "93b0ff9b1dd9b1ae3d26fd96fb859c9831f6fd3de7e82dc377b9d009067af805"   # data/processed/session137_aifs/table.meta.txt

# session 136's six development tables and the screen's scores (session 136's table.meta.txt, F180.3)
DEV_TABLE_SHA256 = {
    "EGLC": "49a4c6ba54020ce8edf1fa03d9e7b5d4046049a65563827aca9c62147acb2345",
    "LFPG": "75dba2fa01ae79b30f95918d0a0f7316bc9d86679bce71068eb18b90ae82e31d",
    "KDSM": "b7d1e9574e5697904fa28ae8f6c535ec029f3323f790be64dd2153b79a345d61",
    "YSDU": "353cb1a5b78fc4c9b82048961ac050f65eeffdd264b77dcb24cae1f3b1285cab",
    "KRNO": "86b07b5f375d37aada3cda20a924559febc1e1d7b0c154b40ea5dd988158d35b",
    "KSFO": "3bfa5c184082fd19ce004b62aa8d63a0f985f02bf581a6d31c44316f8589a92a",
}
SCREEN_SCORES = S136_OUT / "screen_scores.csv"
SCREEN_SCORES_SHA256 = "3e066c7a439a224a3122c99405bf67f7221e1798e046a2948e3b95bac37b0dcb"   # as committed at 53c7b4e


class GuardError(Exception):
    """A guard fired: the run stops."""


class Refusal(Exception):
    """--look refused. Nothing was read but what the refusal names."""


say = s136.say
now_utc = s136.now_utc
sha256_file = s136.sha256_file
ptime, iso, fmt, fval = s136.ptime, s136.iso, s136.fmt, s136.fval


def versions():
    import lightgbm
    return f"python {sys.version.split()[0]}, numpy {np.__version__}, lightgbm {lightgbm.__version__}"


# ------------------------------------------------------------------ pure rules (tests/test_session137_aifs_lock.py)

def persistence_k(cycle, valid):
    """D132.3(f), D100.5: the smallest whole number of days k with valid - 24k hours before the cycle."""
    k = 1
    while not valid - k * DAY < cycle:
        k += 1
    return k


def hourly_persistence(cycle, valid, obs_at):
    """D132.3(f): the observation at valid - 24k hours; None if missing (no older value is used)."""
    return obs_at.get(valid - persistence_k(cycle, valid) * DAY)


def margin(m, b):
    """D132.5, D79.1: 100 x (1 - MAE(curve) / MAE(reference)), and the difference in degrees C."""
    return 100.0 * (1.0 - m / b), b - m


def half_pass(m, b):
    """D132.5, D79.2: strictly lower at full precision; a tie fails; a half with no rows does not pass."""
    if m is None or b is None:
        return False
    return m < b


def verdict(raw_half, pers_half):
    """D132.6: PASS if both halves pass, otherwise FAIL (one look, so no SPLIT)."""
    return "PASS" if (raw_half and pers_half) else "FAIL"


def mae(e):
    return float(np.mean(np.abs(np.asarray(e, dtype=float)))) if e else None


def mean_error(e):
    return float(np.mean(np.asarray(e, dtype=float))) if e else None


def day_steps(hours):
    """D132.8(a): the 6-hourly valid times (00, 06, 12, 18 UTC) inside the local day's whole hours."""
    return [h for h in hours if h.hour % 6 == 0]


def step_max(values):
    """D132.8(a): the highest of the day's step values; None if any step has no value."""
    if not values or any(v is None for v in values):
        return None
    return max(values)


def guard_pre_cut(valid):
    """D132.9(c): the pipeline check reads only rows valid before 2025-08-01T00:00."""
    if not valid < CUT:
        raise GuardError(f"a claim airport row valid at {valid} (on or after {CUT}) is refused by the pipeline check")
    return valid


def pipeline_stats(rows):
    """D132.9(c): (n, mean error, MAE) of raw AIFS on rows (valid, obs, raw); refuses any row valid from CUT."""
    e = []
    for valid, obs, raw in rows:
        guard_pre_cut(valid)
        e.append(obs - raw)
    return len(e), mean_error(e), mae(e)


def track(rows, w=W):
    """D132.3(d): session 103's track (D97.4 to D97.6), with rows that have no observation corrected but never
    queued (D98.7). rows: (cycle, lead, obs or None, baseline), ascending cycle. Returns per row the corrected
    forecast, the errors used and the latest valid time used. On rows that all have an observation it is
    session 103's arithmetic step for step (checked by --gate)."""
    b = 0.0
    pending = []
    used, latest = 0, None
    corrected, n_used, latest_used = [], [], []
    prev = None
    for cycle, lead, obs, fc in rows:
        if prev is not None and not prev < cycle:
            raise SystemExit("STOP: tracker rows are not in ascending cycle time")
        prev = cycle
        while pending and pending[0][0] < cycle:
            valid, e = pending.pop(0)
            b = (1 - w) * b + w * e
            used += 1
            latest = valid
        corrected.append(fc + b)
        n_used.append(used)
        latest_used.append(latest)
        if obs is not None:
            bisect.insort(pending, (cycle + dt.timedelta(hours=lead), obs - fc))
    return corrected, n_used, latest_used


# ------------------------------------------------------------------ airports

def guard_build_airport(icao):
    if icao not in DEV and icao not in CLAIM:
        raise GuardError(f"{icao} is neither a development nor a claim airport of stage D; refused")
    return icao


def guard_dev(icao):
    if icao not in DEV:
        raise GuardError(f"{icao} is not a development airport; --gate runs on the six development airports only")
    return icao


def guard_claim(icao):
    if icao not in CLAIM:
        raise GuardError(f"{icao} is not a claim airport of stage D (D130.7)")
    return icao


def claim_inputs():
    """{icao: (observation code, station elevation m, time zone)} from session90_airports.csv (D132.3(b))."""
    with open(AIRPORTS_CSV, newline="") as f:
        a90 = {r["icao"]: r for r in csv.DictReader(f)}
    return {ic: (a90[ic]["iem_id"], float(a90[ic]["elevation_m"]), a90[ic]["time_zone"]) for ic in CLAIM}


def check_claim_points(pts91):
    """The four grid points and weights of session 91's pull table equal session 90's, at each claim airport."""
    with open(AIRPORTS_CSV, newline="") as f:
        a90 = {r["icao"]: r for r in csv.DictReader(f)}
    for ic in CLAIM:
        r = a90[ic]
        s90 = sorted((float(r[f"grid{k}_lat"]), float(r[f"grid{k}_lon"]) % 360.0, float(r[f"grid{k}_weight"]))
                     for k in (1, 2, 3, 4))
        s91 = sorted((p[0], p[1] % 360.0, p[2]) for p in pts91[ic])
        if s90 != s91:
            raise SystemExit(f"STOP: {ic}'s grid points or weights differ between session 90's and session 91's tables")


# ------------------------------------------------------------------ the table builder (D132.3(a), (b); D132.9(a))

def load_values(icao):
    """{(cycle str, step, param): [v1..v4]} for one airport of stage D, every chunk (session 136's load_values,
    with the airport guard widened to the claim airports)."""
    guard_build_airport(icao)
    vals = {}
    for d in s136.done_chunks().values():
        for r in s135.read_gz(d / f"aifs_{icao}.csv.gz"):
            if r["airport"] != icao:
                raise SystemExit(f"STOP: {d.name}/aifs_{icao}.csv.gz holds a row for {r['airport']}")
            s136.guard_valid(ptime(r["valid_utc"]))
            k = (r["cycle"], int(r["step"]), r["param"])
            if k in vals:
                raise SystemExit(f"STOP: {icao} {k} twice")
            vals[k] = [float(r[f"v{j}"]) for j in range(1, 5)]
    return vals


def build_table(icao, obs_code, station_m, weights, s96, s114, meta):
    """One airport's table rows (lists in session 136's TABLE_COLS), with the airport's inputs as arguments.
    Session 136's build_table line for line otherwise. Returns (rows, tally, reasons, terrain, constants)."""
    guard_build_airport(icao)
    vals = load_values(icao)
    w = np.array(weights)
    if abs(w.sum() - 1.0) > 1e-9:
        raise SystemExit(f"STOP: {icao} weights sum to {w.sum()}")
    terr = s136.terrain(icao, vals, meta, w)
    for lab, (_, nd, _) in terr.items():
        if nd != 1:
            raise SystemExit(f"STOP: {icao} grid label {lab} has {nd} distinct height sets (D132.3(b))")
    corr = {lab: s114.elevation_correction(float(w @ np.array(h)), station_m) for lab, (h, _, _) in terr.items()}
    times, ovals, _, ostats = s96.load_obs(obs_code)
    ostats["ties"] = 0
    cache = {}
    by_cycle = defaultdict(dict)
    for (c, s, p), v in vals.items():
        by_cycle[c][(s, p)] = v
    rows, tally, reasons = [], Counter(), Counter()
    for cs in sorted(by_cycle):
        cycle = ptime(cs)
        pv = by_cycle[cs]
        for n in LEADS:
            valid = cycle + dt.timedelta(hours=n)
            if valid > LIMIT:
                continue
            if (n, "2t") not in pv:
                reasons["no 2t message at the lead"] += 1
                continue
            labs = {meta[(cs, s, p)][1] for (s, p) in pv}
            if len(labs) != 1:
                raise SystemExit(f"STOP: {icao} {cs}: grid labels {labs}")
            grid = labs.pop()
            used = [(n + off, p) for needs in s136.NEEDS.values() for off, p in needs if (n + off, p) in pv]
            gpi = "+".join(sorted({meta[(cs, s, p)][0] for s, p in used}))
            c_el = corr[grid]
            out, why = s136.features(pv, w, c_el, n, valid, s96.s86.year_fraction)
            for col, r in why.items():
                reasons[f"{col}: {r}"] += 1
            o, o_time = s96.nearest_obs(times, ovals, valid, cache, ostats)
            pvt = s136.persistence_valid(cycle, valid)
            pers, _ = s96.nearest_obs(times, ovals, pvt, cache, ostats)
            fc = all(out[c] is not None for c in s136.G15_AIFS)
            cc = fc and o is not None
            v = s136.version_label(cycle)
            part = "from" if valid >= CUT else "before"
            for key, inc in (("rows", 1), ("complete_case", cc), ("with_obs", o is not None),
                             ("with_persistence", pers is not None), ("features_complete", fc)):
                tally[(v, part, key)] += inc
            rows.append([icao, cs, cycle.hour, n, iso(valid)] + [out[c] for c in s136.FEATURE_COLS]
                        + [c_el, o, None if o_time is None else iso(o_time), pers, iso(pvt), fc, cc,
                           v, gpi, grid])
    return rows, tally, reasons, terr, corr


def table_bytes(rows):
    return s136.gz_bytes(s136.csv_bytes(s136.TABLE_COLS, [[fmt(v) for v in r] for r in rows]))


def imports_for_table():
    return s136.imports_for_table()        # checks session 96's SHA-256 (F138)


def run_build_check(_args):
    t0 = time.time()
    say(f"SESSION 137 --build-check (offline), start {now_utc()}; {versions()}")
    if sha256_file(HERE / "session136_aifs_screen.py") != S136_SCRIPT_SHA256:
        raise SystemExit("STOP: scripts/session136_aifs_screen.py is not the script that built session 136's tables")
    s136.check_s135()
    s96, s114 = imports_for_table()
    meta = s136.load_manifest_meta()
    _, pts91, _ = s135.load_airports()
    stn = s114.station_elevations()
    tmp = Path(tempfile.mkdtemp(prefix="session137_build_check_"))
    ok = True
    try:
        for icao in DEV:
            t = time.time()
            rows, *_ = build_table(icao, DEV[icao], stn[icao]["station_m"], [p[2] for p in pts91[icao]], s96, s114,
                                   meta)
            p = tmp / f"aifs_dev_{icao}.csv.gz"
            p.write_bytes(table_bytes(rows))
            ref = S136_OUT / f"aifs_dev_{icao}.csv.gz"
            same = p.read_bytes() == ref.read_bytes()
            ok &= same and sha256_file(ref) == DEV_TABLE_SHA256[icao]
            say(f"  {icao}: {len(rows)} rows; rebuilt SHA-256 {sha256_file(p)}; session 136's {sha256_file(ref)}; "
                f"byte for byte equal: {same} ({time.time() - t:.0f} s)")
    finally:
        shutil.rmtree(tmp)
    say(f"temporary folder removed: {not tmp.exists()}")
    say(f"BUILD-CHECK: {'PASS' if ok else 'FAIL'} ({time.time() - t0:.0f} s)")
    return 0 if ok else 1


def claim_path(icao):
    return OUT / f"aifs_claim_{guard_claim(icao)}.csv.gz"


def run_build_claim(_args):
    t0 = time.time()
    say(f"SESSION 137 --build-claim (offline; counts only for rows valid on or after {CUT:%Y-%m-%d}), "
        f"start {now_utc()}; {versions()}")
    s136.check_s135()
    for icao in CLAIM:
        if claim_path(icao).exists():
            raise SystemExit(f"STOP: {claim_path(icao)} already exists")
    if (OUT / "table.meta.txt").exists():
        raise SystemExit("STOP: table.meta.txt already exists")
    s96, s114 = imports_for_table()
    meta = s136.load_manifest_meta()
    _, pts91, _ = s135.load_airports()
    check_claim_points(pts91)
    inputs = claim_inputs()
    out_sha, L = {}, []
    for icao in CLAIM:
        t = time.time()
        code, stn, tz = inputs[icao]
        rows, tally, reasons, terr, corr = build_table(icao, code, stn, [p[2] for p in pts91[icao]], s96, s114, meta)
        data = table_bytes(rows)
        s136.write_new(claim_path(icao), data)
        out_sha[icao] = hashlib.sha256(data).hexdigest()
        L.append(f"{icao} (observations {code}, time zone {tz}): station elevation {stn} m (session90_airports.csv "
                 f"elevation_m); {len(rows)} rows; written in {time.time() - t:.0f} s")
        for lab, (h, nd, nc) in sorted(terr.items()):
            L.append(f"  grid label {lab}: {nc} step-0 z messages, distinct height sets {nd}; elevation constant "
                     f"{corr[lab]:+.4f} C")
        L.append(f"  empty columns by reason: {dict(reasons) or 'none'}")
        for v in ("v1", "v2"):
            for part, label in (("before", f"valid before {CUT:%Y-%m-%d}"), ("from", f"valid from {CUT:%Y-%m-%d}")):
                g = {k: tally[(v, part, k)] for k in ("rows", "complete_case", "with_obs", "with_persistence",
                                                      "features_complete")}
                if g["rows"]:
                    L.append(f"  {v}, {label}: rows {g['rows']}, complete case {g['complete_case']}, with an "
                             f"observation {g['with_obs']}, with persistence {g['with_persistence']}, every G15 "
                             f"column {g['features_complete']}")
        del rows
    write_claim_meta(out_sha, inputs)
    for x in L:
        say(x)
    say("SHA-256 of the six claim tables (to be held as constants, D98.2):")
    for icao in CLAIM:
        say(f"  {icao} {out_sha[icao]}")
    say(f"  table.meta.txt {sha256_file(OUT / 'table.meta.txt')}")
    say(f"BUILD-CLAIM done ({time.time() - t0:.0f} s)")
    return 0


def write_claim_meta(out_sha, inputs):
    lines = [f"Session 137 AIFS claim tables (D132.3(a), (b), D132.9(b)), written {now_utc()}",
             versions(),
             f"script scripts/session137_aifs_look.py sha256 {sha256_file(SCRIPT)} (before its constants were set)"]
    for s in ("session136_aifs_screen.py", "session135_aifs_pull.py", "session135_aifs_draw.py",
              "session96_stagec_table.py", "session86_forward_build.py", "session114_comparisons.py",
              "session113_comparison_pull.py", "session112_analysis.py"):
        lines.append(f"imported scripts/{s} sha256 {sha256_file(HERE / s)}")
    lines.append(f"columns: {','.join(s136.TABLE_COLS)}")
    lines.append(f"G15 for AIFS (D131.4, D132.1): {','.join(s136.G15_AIFS)}")
    lines.append("outputs:")
    lines += [f"  data/processed/session137_aifs/aifs_claim_{k}.csv.gz sha256 {v}" for k, v in out_sha.items()]
    lines.append("inputs (the pull folder ../MLwx-aifs-pull, read only; claim airports' rows and every manifest):")
    lines.append(f"  meta.txt sha256 {sha256_file(s136.PULL / 'meta.txt')}")
    lines.append(f"  verify.txt sha256 {sha256_file(s136.PULL / 'verify.txt')}")
    for p in sorted(s136.PULL.glob("positions_*.csv")):
        lines.append(f"  {p.name} sha256 {sha256_file(p)}")
    for name, d in s136.done_chunks().items():
        for f in ["manifest.csv.gz"] + [f"aifs_{a}.csv.gz" for a in CLAIM]:
            lines.append(f"  {name}/{f} sha256 {sha256_file(d / f)}")
    for p in ("data/processed/session91_pull_airports.csv", "data/processed/session135_draw/draw.csv",
              "data/processed/session90_airports.csv"):
        lines.append(f"  {p} sha256 {sha256_file(ROOT / p)}")
    import session96_stagec_table as s96
    for icao in CLAIM:
        for f in s96.obs_files(inputs[icao][0]):
            lines.append(f"  {f.relative_to(ROOT)} sha256 {sha256_file(f)}")
    s136.write_new(OUT / "table.meta.txt", ("\n".join(lines) + "\n").encode("ascii"))


# ------------------------------------------------------------------ reading a table

def read_table(path, icao, want_sha, before=None):
    """A table's rows as dicts, after its SHA-256 check. With `before`, rows valid at or after it are skipped on
    their valid time before any other column is read."""
    got = sha256_file(path)
    if want_sha is None or got != want_sha:
        raise SystemExit(f"STOP: {path.name} SHA-256 {got} is not its constant {want_sha}")
    out = []
    with gzip.open(path, "rt", newline="") as f:
        rd = csv.reader(f)
        head = next(rd)
        if head != s136.TABLE_COLS:
            raise SystemExit(f"STOP: {path.name} header")
        ix = {c: i for i, c in enumerate(head)}
        gi = [ix[c] for c in s136.G15_AIFS]
        for r in rd:
            valid = s136.guard_valid(ptime(r[ix["valid_utc"]]))
            if before is not None and not valid < before:
                continue
            if r[ix["station"]] != icao:
                raise SystemExit(f"STOP: {path.name} holds a row for {r[ix['station']]}")
            x = [fval(r[i]) for i in gi]
            obs = fval(r[ix["obs_tmpc"]])
            fc = r[ix["features_complete"]] == "true"
            cc = r[ix["complete_case"]] == "true"
            if fc != all(v is not None for v in x) or cc != (fc and obs is not None):
                raise SystemExit(f"STOP: {path.name} features_complete or complete_case disagrees with its columns")
            out.append({"cycle": ptime(r[ix["cycle_utc"]]), "valid": valid, "h": int(r[ix["cycle_hour"]]),
                        "n": int(r[ix["lead"]]), "x": x, "obs": obs, "raw": fval(r[ix["temperature_grib_c"]]),
                        "fc": fc, "cc": cc, "pers": fval(r[ix["persistence_c"]]), "version": r[ix["version"]],
                        "gpi": r[ix["gpi"]]})
    return out


# ------------------------------------------------------------------ Step 4: --pipeline-check

def run_pipeline_check(_args):
    say(f"SESSION 137 --pipeline-check (offline): claim airport rows valid before {CUT:%Y-%m-%dT%H:%M} only; raw "
        f"AIFS at leads 6 to 24, complete-case rows. Nothing is chosen or changed from these figures (D132.9(c)).")
    ok = True
    for icao in CLAIM:
        rows = read_table(claim_path(icao), icao, CLAIM_TABLE_SHA256[icao], before=CUT)
        sel = [(r["valid"], r["obs"], r["raw"]) for r in rows if r["cc"] and 6 <= r["n"] <= 24]
        n, me, m = pipeline_stats(sel)
        gross = abs(me) > GROSS or m > GROSS
        ok &= not gross
        last = max(r["valid"] for r in rows)
        say(f"  {icao}: n {n}; raw AIFS mean error (observation minus forecast) {me:+.4f} C; MAE {m:.4f} C; "
            f"latest valid time read {iso(last)}; gross (above {GROSS} C in size): {'YES' if gross else 'no'}")
    say(f"PIPELINE-CHECK: {'PASS (no gross value)' if ok else 'FAIL (a gross value: stop)'}")
    return 0 if ok else 1


# ------------------------------------------------------------------ the look's code path (D132.3(c), (d))

def monthly_baseline(s97, rows):
    """D132.3(c): for each month 2025-08 to 2026-07, one model per cycle hour and lead fitted on the
    complete-case rows valid before the month's first day (ascending cycle time, G19), predicting every row
    with all G15 columns whose cycle is in the month. Returns ({(cycle, lead): baseline}, training counts
    {(month, h, n): rows})."""
    base, ntrain = {}, {}
    for i, m0 in enumerate(MONTHS):
        m1 = MONTHS[i + 1] if i + 1 < len(MONTHS) else LOOK_END
        train = {(h, n): [] for h in CYCLE_HOURS for n in LEADS}
        test = {(h, n): [] for h in CYCLE_HOURS for n in LEADS}
        for r in rows:
            k = (r["h"], r["n"])
            if r["cc"] and r["valid"] < m0:
                train[k].append(r)
            elif r["fc"] and m0 <= r["cycle"] < m1:
                test[k].append(r)
        for k in train:
            train[k].sort(key=lambda r: r["cycle"])
            test[k].sort(key=lambda r: r["cycle"])
            ntrain[(m0,) + k] = len(train[k])
            if not test[k]:
                continue
            if not train[k]:
                raise SystemExit(f"STOP: no training rows at {k} for {m0:%Y-%m}")
            if max(r["valid"] for r in train[k]) >= m0:
                raise SystemExit("STOP: a training row is valid at or after its month's start")
            fcs = s97.fit_predict([(r["x"], r["raw"], r["obs"]) for r in train[k]],
                                  [(r["x"], r["raw"], r["obs"]) for r in test[k]])
            for r, f in zip(test[k], fcs):
                base[(r["cycle"], r["n"])] = f
    return base, ntrain


def run_core(s97, icao, rows, obs_code, tzname, s96, log=say):
    """The look's code path at one airport: baseline, curve, records, days. Returns a result dict."""
    t = time.time()
    base, ntrain = monthly_baseline(s97, rows)
    look = [r for r in rows if CUT <= r["cycle"] < LOOK_END]
    cells = defaultdict(list)
    for r in look:
        if r["fc"]:
            cells[(r["h"], r["n"])].append(r)
    recs, n_late = [], 0
    for (h, n), lst in cells.items():
        lst.sort(key=lambda r: r["cycle"])
        corr, n_used, latest = track([(r["cycle"], n, r["obs"] if r["cc"] else None, base[(r["cycle"], n)])
                                      for r in lst])
        n_late += sum(lt is not None and not lt < r["cycle"] for lt, r in zip(latest, lst))
        for r, c in zip(lst, corr):
            recs.append(dict(r, base=base[(r["cycle"], n)], curve=c, month=s136.month_of(r["cycle"])))
    if n_late:
        raise SystemExit(f"STOP: {icao}: {n_late} tracker rows used an error valid at or after their cycle")
    recs.sort(key=lambda r: (r["cycle"], r["n"]))
    # rows counted and dropped by reason (D132.8(b))
    rc = Counter()
    for r in look:
        rc["rows in the look"] += 1
        if not r["fc"]:
            rc["dropped: a G15 column empty"] += 1
        elif r["obs"] is None:
            rc["predicted, not scored: no observation"] += 1
        else:
            rc["scored (complete case)"] += 1
            if r["pers"] is None:
                rc["scored, no persistence"] += 1
    days, dc = daily(icao, recs, rows, obs_code, tzname, s96)
    log(f"  {icao}: {len(recs)} predicted rows, {rc['scored (complete case)']} scored; {len(days)} days "
        f"({time.time() - t:.0f} s)")
    return {"icao": icao, "recs": recs, "ntrain": ntrain, "row_counts": rc, "days": days, "day_counts": dc}


def daily(icao, recs, rows, obs_code, tzname, s96):
    """D132.8(a): the daily maximum at 6-hourly steps, descriptive only. Days and cycles by D98.10(a) to (c) in
    the airport's own time zone; truth the observed maximum (D82.8) from the hourly pairing (D88.7);
    persistence the observed maximum of the latest local day whose last hour is valid before the cycle."""
    import session104_curve_cv as s104
    times, ovals, _, ostats = s96.load_obs(obs_code)
    ostats["ties"] = 0
    cache = {}

    def obs_at(h):
        return s96.nearest_obs(times, ovals, h, cache, ostats)[0]

    # the table's observations must be the same pairing (a check, no value printed)
    bad = sum(1 for r in rows if r["obs"] != obs_at(r["valid"]))
    if bad:
        raise SystemExit(f"STOP: {icao}: {bad} table observations differ from the hourly pairing")

    def observed_max(d):
        _, _, hours = s104.local_day(d, tzname)
        usable = [v for v in (obs_at(h) for h in hours) if v is not None]
        return (max(usable) if s104.usable_day(len(hours), len(usable)) else None), len(hours), len(usable)

    fc = {(r["cycle"], r["n"]): r for r in recs}
    raw = {(r["cycle"], r["n"]): r["raw"] for r in rows}
    out, counts = [], Counter()
    d = CUT.date() - DAY
    while d <= LIMIT.date():
        s, e, hours = s104.local_day(d, tzname)
        c = s104.day_cycle(s)
        if not CUT <= c < LOOK_END:
            if CUT.date() <= d:
                counts["dropped: cycle outside the look"] += 1
            d += DAY
            continue
        if hours[-1] > LIMIT:
            counts["dropped: last hour after 2026-07-31T23:00"] += 1
            d += DAY
            continue
        steps = day_steps(hours)
        leads = [int((h - c) / HOUR) for h in steps]
        if min(leads) < 6 or max(leads) > 48:
            raise SystemExit(f"STOP: {icao} {d}: leads {leads}")
        counts[f"days with {len(steps)} steps"] += 1
        o, nh, nu = observed_max(d)
        cm = step_max([fc[(c, n)]["curve"] if (c, n) in fc else None for n in leads])
        bm = step_max([fc[(c, n)]["base"] if (c, n) in fc else None for n in leads])
        rm = step_max([raw.get((c, n)) for n in leads])
        pd_ = d - DAY
        while not s104.local_day(pd_, tzname)[2][-1] < c:
            pd_ -= DAY
        pm = observed_max(pd_)[0]
        row = {"local_date": d, "cycle": c, "steps": len(steps), "first_lead": leads[0], "last_lead": leads[-1],
               "hours": nh, "usable_hours": nu, "obs_max": o, "curve_max": cm, "baseline_max": bm, "raw_max": rm,
               "pers_date": pd_, "pers_max": pm}
        row["common"] = o is not None and cm is not None and rm is not None
        row["pers_subset"] = row["common"] and pm is not None
        for key, val in (("no usable observed maximum", o), ("no curve maximum (a step missing)", cm),
                         ("no raw AIFS maximum (a step missing)", rm), ("no persistence maximum", pm)):
            if val is None:
                counts[f"days with {key}"] += 1
        counts["common days"] += row["common"]
        counts["persistence subset days"] += row["pers_subset"]
        out.append(row)
        d += DAY
    return out, counts


# ------------------------------------------------------------------ bar, scores and descriptive figures

def bar(res):
    """D132.5: the two halves at one airport, on the look's scored rows at leads 6 to 48."""
    common = [r for r in res["recs"] if r["cc"] and r["curve"] is not None and r["raw"] is not None]
    sub = [r for r in common if r["pers"] is not None]
    halves = []
    for half, rows, ref in (("raw_aifs", common, "raw"), ("persistence", sub, "pers")):
        mc = mae([r["obs"] - r["curve"] for r in rows])
        mr = mae([r["obs"] - r[ref] for r in rows])
        mg = margin(mc, mr) if rows else (None, None)
        halves.append({"icao": res["icao"], "half": half, "n": len(rows), "curve_mae": mc, "other_mae": mr,
                       "margin_pct": mg[0], "diff_c": mg[1], "pass": half_pass(mc, mr)})
    v = verdict(halves[0]["pass"], halves[1]["pass"])
    for x in halves:
        x["verdict"] = v
    return halves


def cell_scores(res):
    """Per (month, cycle hour, lead, method): n, MAE and mean error on scored rows in ascending cycle time
    (persistence on the rows where it has a value), the form of session 136's screen_scores.csv."""
    errs = defaultdict(list)
    for r in sorted(res["recs"], key=lambda r: (r["h"], r["n"], r["cycle"])):
        if not r["cc"]:
            continue
        for meth, f in (("raw_aifs", r["raw"]), ("baseline", r["base"]), ("curve", r["curve"]),
                        ("persistence", r["pers"])):
            if f is not None:
                errs[(r["month"], r["h"], r["n"], meth)].append(r["obs"] - f)
    out = []
    for m in MONTHS:
        for h in CYCLE_HOURS:
            for n in LEADS:
                for meth in ("raw_aifs", "baseline", "curve", "persistence"):
                    e = errs.get((m, h, n, meth), [])
                    out.append([res["icao"], f"{m:%Y-%m}", s136.fold_of_month(m), h, n, meth, len(e),
                                repr(mae(e)) if e else "", repr(mean_error(e)) if e else ""])
    return out


def descriptive(res):
    """D132.8(b) on the bar's common rows, and D132.8(a)'s daily maximum: rows (airport, cut, level, method, n,
    MAE, mean error)."""
    common = [r for r in res["recs"] if r["cc"]]
    cuts = [("all", "all", lambda r: True),
            ("leads", "6-24", lambda r: r["n"] <= 24), ("leads", "30-48", lambda r: r["n"] >= 30)]
    cuts += [("cycle_hour", str(h), (lambda h: lambda r: r["h"] == h)(h)) for h in CYCLE_HOURS]
    cuts += [("fold", lab, (lambda ms: lambda r: r["month"] in ms)(ms)) for lab, ms in FOLDS]
    cuts += [("version", v, (lambda v: lambda r: r["version"] == v)(v)) for v in ("v1", "v2")]
    cuts += [("gpi", g, (lambda g: lambda r: r["gpi"] == g)(g)) for g in GPI_LEVELS]
    out = []
    for cut, level, f in cuts:
        sel = [r for r in common if f(r)]
        for meth, key in (("raw_aifs", "raw"), ("baseline", "base"), ("curve", "curve"), ("persistence", "pers")):
            e = [r["obs"] - r[key] for r in sel if r[key] is not None]
            out.append([res["icao"], f"hourly_{cut}", level, meth, len(e), mae(e), mean_error(e)])
    days = [d for d in res["days"] if d["common"]]
    for meth, key in (("raw_aifs", "raw_max"), ("baseline", "baseline_max"), ("curve", "curve_max")):
        e = [d["obs_max"] - d[key] for d in days if d[key] is not None]
        out.append([res["icao"], "daily_max_6_hourly_steps", "common days", meth, len(e), mae(e), mean_error(e)])
    sub = [d for d in res["days"] if d["pers_subset"]]
    for meth, key in (("curve", "curve_max"), ("persistence", "pers_max")):
        e = [d["obs_max"] - d[key] for d in sub]
        out.append([res["icao"], "daily_max_6_hourly_steps", "persistence subset", meth, len(e), mae(e),
                    mean_error(e)])
    for which, m0 in (("first refit", MONTHS[0]), ("last refit", MONTHS[-1])):
        ns = [v for k, v in res["ntrain"].items() if k[0] == m0]
        out.append([res["icao"], "training_rows_per_model", which, "baseline", len(ns), min(ns), max(ns)])
    for k, v in sorted(res["row_counts"].items()):
        out.append([res["icao"], "rows_counted", k, "", v, "", ""])
    for k, v in sorted(res["day_counts"].items()):
        out.append([res["icao"], "days_counted", k, "", v, "", ""])
    return out


BAR_COLS = ["icao", "half", "n", "curve_mae", "other_mae", "margin_pct", "diff_c", "half_pass", "verdict"]
DESC_COLS = ["icao", "cut", "level", "method", "n", "mae_or_min", "mean_error_or_max"]
DAY_COLS = ["icao", "local_date", "cycle", "steps", "first_lead", "last_lead", "hours", "usable_hours", "obs_max",
            "raw_max", "baseline_max", "curve_max", "persistence_date", "persistence_max", "common",
            "persistence_subset"]
PRED_COLS = ["icao", "cycle_utc", "cycle_hour", "lead", "valid_utc", "scored", "obs_tmpc", "raw_aifs", "baseline",
             "curve", "persistence", "version", "gpi"]


def opt(v):
    return "" if v is None else fmt(v)


def bar_lines(bars, label):
    """The bar per airport and the smallest of the 12 margins (D132.5, D132.6, D79.1)."""
    L = [label]
    by = defaultdict(list)
    for x in bars:
        by[x["icao"]].append(x)
    for ic, hs in by.items():
        parts = []
        for x in hs:
            if x["n"] == 0:
                parts.append(f"{x['half']}: no rows, FAIL")
            else:
                parts.append(f"{x['half']}: n {x['n']}, curve {x['curve_mae']:.4f} against {x['other_mae']:.4f}, "
                             f"margin {x['margin_pct']:+.3f} % ({x['diff_c']:+.4f} C), "
                             f"{'pass' if x['pass'] else 'FAIL'}")
        L.append(f"  {ic}: {hs[0]['verdict']}; " + "; ".join(parts))
    norows = [x for x in bars if x["n"] == 0]
    ranked = sorted((x for x in bars if x["n"]), key=lambda x: x["margin_pct"])
    if norows:
        L.append("  no rows (does not pass): " + ", ".join(f"{x['icao']} {x['half']}" for x in norows))
    if ranked:
        x = ranked[0]
        L.append(f"  smallest of the {len(bars)} margins: {x['icao']}, {x['half']} half, {x['margin_pct']:+.3f} % "
                 f"({x['diff_c']:+.4f} C)")
    n_pass = sum(1 for ic, hs in by.items() if hs[0]["verdict"] == "PASS")
    L.append(f"  the AIFS curve passes at {n_pass} of {len(by)} airports")
    return L, n_pass


def write_results(results, folder, prefix, with_scores):
    """Write the bar, the days, the descriptive figures (and for the look, the cell scores and the rows)."""
    bars = [x for res in results for x in bar(res)]
    files = {}
    files[f"{prefix}bar.csv"] = s136.csv_bytes(BAR_COLS, [[x["icao"], x["half"], x["n"], opt(x["curve_mae"]),
                                                            opt(x["other_mae"]), opt(x["margin_pct"]),
                                                            opt(x["diff_c"]), fmt(x["pass"]), x["verdict"]]
                                                           for x in bars])
    files[f"{prefix}days.csv"] = s136.csv_bytes(DAY_COLS, [[res["icao"], d["local_date"].isoformat(), iso(d["cycle"]),
                                                            d["steps"], d["first_lead"], d["last_lead"], d["hours"],
                                                            d["usable_hours"], opt(d["obs_max"]), opt(d["raw_max"]),
                                                            opt(d["baseline_max"]), opt(d["curve_max"]),
                                                            d["pers_date"].isoformat(), opt(d["pers_max"]),
                                                            fmt(d["common"]), fmt(d["pers_subset"])]
                                                           for res in results for d in res["days"]])
    files[f"{prefix}descriptive.csv"] = s136.csv_bytes(DESC_COLS, [[opt(v) if not isinstance(v, str) else v
                                                                    for v in row]
                                                                   for res in results for row in descriptive(res)])
    if with_scores:
        files[f"{prefix}scores.csv"] = s136.csv_bytes(s136.SCORE_COLS, [row for res in results
                                                                         for row in cell_scores(res)])
        files[f"{prefix}predictions.csv.gz"] = s136.gz_bytes(s136.csv_bytes(PRED_COLS, [
            [res["icao"], iso(r["cycle"]), r["h"], r["n"], iso(r["valid"]), fmt(r["cc"]), opt(r["obs"]),
             opt(r["raw"]), opt(r["base"]), opt(r["curve"]), opt(r["pers"]), r["version"], r["gpi"]]
            for res in results for r in res["recs"]]))
    for name in files:
        if (folder / name).exists():
            raise SystemExit(f"STOP: {folder / name} already exists")
    for name, data in files.items():
        s136.write_new(folder / name, data)
    return bars, files


def desc_lines(results):
    L = ["Descriptive (D132.8; no bar, no verdict). Per airport: hourly MAE (mean error, observation minus "
         "forecast) for raw AIFS, the baseline without b and the curve; the daily maximum at 6-hourly steps."]
    for res in results:
        d = {(r[1], r[2], r[3]): r for r in descriptive(res)}

        def g(cut, level, meth):
            r = d.get((cut, level, meth))
            return "n/a" if r is None or r[5] is None else f"{r[5]:.4f} ({r[6]:+.4f}, n {r[4]})"

        L.append(f"  {res['icao']}: hourly raw {g('hourly_all', 'all', 'raw_aifs')}; baseline "
                 f"{g('hourly_all', 'all', 'baseline')}; curve {g('hourly_all', 'all', 'curve')}")
        L.append(f"    leads 6-24 curve {g('hourly_leads', '6-24', 'curve')}, raw {g('hourly_leads', '6-24', 'raw_aifs')}"
                 f"; leads 30-48 curve {g('hourly_leads', '30-48', 'curve')}, raw "
                 f"{g('hourly_leads', '30-48', 'raw_aifs')}")
        L.append(f"    daily maximum (6-hourly steps), common days: curve "
                 f"{g('daily_max_6_hourly_steps', 'common days', 'curve')}; raw AIFS "
                 f"{g('daily_max_6_hourly_steps', 'common days', 'raw_aifs')}; persistence subset: persistence "
                 f"{g('daily_max_6_hourly_steps', 'persistence subset', 'persistence')}, curve "
                 f"{g('daily_max_6_hourly_steps', 'persistence subset', 'curve')}")
        tr = {r[2]: r for r in descriptive(res) if r[1] == "training_rows_per_model"}
        L.append(f"    training rows per model: first refit {tr['first refit'][5]} to {tr['first refit'][6]}, last "
                 f"{tr['last refit'][5]} to {tr['last refit'][6]}; rows: {dict(sorted(res['row_counts'].items()))}")
        L.append(f"    days: {dict(sorted(res['day_counts'].items()))}")
    return L


# ------------------------------------------------------------------ Step 5: --gate

def run_gate(args):
    t0 = time.time()
    names = [guard_dev(a) for a in (args.airports or list(DEV))]
    if names != list(DEV):
        raise GuardError("--gate runs on all six development airports, in order")
    say(f"SESSION 137 --gate (offline), start {now_utc()}; {versions()}. BUILD-CHOICE SCORES ON SPENT DATA, "
        f"NEVER RESULTS (SPEC 2.5, D131.10).")
    if sha256_file(SCREEN_SCORES) != screen_sha():
        raise SystemExit("STOP: screen_scores.csv is not session 136's")
    for p in ("gate_bar.csv", "gate_days.csv", "gate_descriptive.csv"):
        if (OUT / p).exists():
            raise SystemExit(f"STOP: {OUT / p} already exists")
    s104, s103, s97, _ = s136.imports_for_fit()
    s96, _ = imports_for_table()
    rec = {}
    with open(SCREEN_SCORES, newline="") as f:
        for r in csv.DictReader(f):
            rec[(r["airport"], r["test_month"], r["cycle_hour"], r["lead"], r["method"])] = r
    results, eq, tot, track_same, track_cells = [], 0, 0, True, 0
    for icao in DEV:
        rows = read_table(S136_OUT / f"aifs_dev_{icao}.csv.gz", icao, DEV_TABLE_SHA256[icao])
        res = run_core(s97, icao, rows, DEV[icao], DEV_TZ[icao], s96)
        results.append(res)
        # 1. every cell of session 136's screen_scores.csv: n, MAE and mean error at full precision
        for row in cell_scores(res):
            k = (row[0], row[1], str(row[3]), str(row[4]), row[5])
            r = rec.get(k)
            tot += 1
            eq += r is not None and (str(row[6]), row[7], row[8]) == (r["n"], r["mae"], r["mean_error"])
        # 2. this script's track equals session 103's on the scored rows of every cell
        cells = defaultdict(list)
        for r in res["recs"]:
            if r["cc"]:
                cells[(r["h"], r["n"])].append(r)
        for (h, n), lst in cells.items():
            lst.sort(key=lambda r: r["cycle"])
            a = s103.track([(r["cycle"], n, r["obs"], r["base"]) for r in lst], w=W)[0]
            track_same &= a == [r["curve"] for r in lst]
            track_cells += 1
    g1 = eq == tot == len(rec)
    say(f"1. screen_scores.csv reproduced: {eq} of {tot} cells equal in n, MAE and mean error at full precision; "
        f"session 136's file has {len(rec)} cells: {'PASS' if g1 else 'FAIL'}")
    say(f"2. this script's tracker equals session 103's track on the scored rows of {track_cells} cells (it also "
        f"corrects rows with no observation without queuing them): {'PASS' if track_same else 'FAIL'}")
    ok = g1 and track_same
    if not ok:
        say("GATE: FAIL (nothing written)")
        return 1
    bars, files = write_results(results, OUT, "gate_", with_scores=False)
    L, n_pass = bar_lines(bars, "3. Smoke test on spent data, descriptive only (development airports, 2025-08 to "
                                "2026-07): the bar of D132.5")
    L += desc_lines(results)
    for x in L:
        say(x)
    for name in files:
        say(f"wrote data/processed/session137_aifs/{name}: SHA-256 {sha256_file(OUT / name)}")
    say(f"GATE: PASS ({time.time() - t0:.0f} s)")
    return 0


def screen_sha():
    return SCREEN_SCORES_SHA256


# ------------------------------------------------------------------ Step 6: --look's refusals and --guard-check

class LookEnv:
    """What --look's refusals read: the script and its repository, the frozen value, the tables and their
    constants, and the processed folder where no session138_* may exist. The real one, or a synthetic one for
    --guard-check and the tests."""

    def __init__(self, script, repo, frozen_sha, tables, processed):
        self.script, self.repo, self.frozen_sha = Path(script), Path(repo), frozen_sha
        self.tables, self.processed = tables, Path(processed)


def frozen_value():
    """This script's SHA-256 as tests/test_frozen_scripts.py holds it (None if it holds none)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("frozen_scripts_test_values", FROZEN_TEST)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.FROZEN_SHA256.get(SCRIPT.name)


def real_env():
    return LookEnv(SCRIPT, ROOT, frozen_value(), {ic: (claim_path(ic), CLAIM_TABLE_SHA256[ic]) for ic in CLAIM},
                   PROCESSED)


def script_committed(script, repo):
    """D132.9(e): the script is tracked by git and equal to its committed version; returns its SHA-256."""
    rel = str(Path(script).resolve().relative_to(Path(repo).resolve()))
    if subprocess.run(["git", "-C", str(repo), "ls-files", "--error-unmatch", "--", rel],
                      capture_output=True).returncode != 0:
        raise Refusal(f"{rel} is not committed (D132.9(e))")
    if subprocess.run(["git", "-C", str(repo), "diff", "--quiet", "HEAD", "--", rel]).returncode != 0:
        raise Refusal(f"{rel} has uncommitted changes (D132.9(e))")
    return sha256_file(script)


def look_refusals(confirm, airports, env):
    """D132.9(e), in this order; the tables are hashed last and read by nothing else here."""
    if confirm != LOOK_CONFIRM:
        raise Refusal(f"--look needs --confirm-look {LOOK_CONFIRM} (D132.4, D132.9(e)); got {confirm!r}")
    names = list(airports) if airports else list(CLAIM)
    bad = [a for a in names if a not in CLAIM]
    if bad:
        raise Refusal(f"--look runs on the claim airports only (D132.9(e)); refused: {bad}")
    if sorted(names) != sorted(CLAIM) or len(names) != len(CLAIM):
        raise Refusal(f"--look runs once at all six claim airports (D132.4); got {names}")
    there = sorted(p.name for p in env.processed.glob("session138_*"))
    if there:
        raise Refusal(f"a session138_* output already exists: {there}")
    sha = script_committed(env.script, env.repo)
    if env.frozen_sha is None or sha != env.frozen_sha:
        raise Refusal(f"the script's SHA-256 {sha} is not the one tests/test_frozen_scripts.py holds "
                      f"({env.frozen_sha})")
    for ic in CLAIM:
        path, want = env.tables[ic]
        got = sha256_file(path) if Path(path).exists() else None
        if want is None or got != want:
            raise Refusal(f"{ic}'s table SHA-256 {got} is not its constant {want} (D132.9(b))")
    return [a for a in CLAIM]


def synthetic_env(base):
    """A throwaway git repository with a committed stand-in script, its frozen value, six stand-in tables with
    their constants, and an empty processed folder: every refusal passes until one thing is changed."""
    base = Path(base)
    repo = base / "repo"
    repo.mkdir(parents=True)
    script = repo / "look.py"
    script.write_text("# stand-in for the look script\n")

    def git(*a):
        subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)

    git("init", "-q")
    git("add", "look.py")
    git("-c", "user.name=session 137 guard check", "-c", "user.email=guard@example.invalid", "commit", "-q",
        "-m", "stand-in")
    tables = {}
    for ic in CLAIM:
        p = base / f"table_{ic}.bin"
        p.write_bytes(f"stand-in table {ic}\n".encode())
        tables[ic] = (p, sha256_file(p))
    processed = base / "processed"
    processed.mkdir()
    return LookEnv(script, repo, sha256_file(script), tables, processed)


def guard_cases(base):
    """(label, confirm, airports, env, expected refusal text) for each refusal; the last is the control."""
    cases = []
    real = real_env()
    cases.append(("--look without --confirm-look (real files)", None, None, real, "needs --confirm-look"))
    cases.append(("--look --confirm-look 137 (wrong session; real files)", "137", None, real, "needs --confirm-look"))
    cases.append(("--look --confirm-look 138 with a development airport (KDSM; real files)", LOOK_CONFIRM,
                  ["KDSM"] + list(CLAIM[1:]), real, "claim airports only"))
    cases.append(("--look --confirm-look 138 with the six claim airports (real files, session 137: the script is "
                  "not committed)", LOOK_CONFIRM, None, real, "not committed"))
    e = synthetic_env(Path(base) / "a")
    p, want = e.tables["KATL"]
    e.tables["KATL"] = (p, "0" * 64)
    cases.append(("a table whose SHA-256 differs from its constant (synthetic)", LOOK_CONFIRM, None, e,
                  "table SHA-256"))
    e = synthetic_env(Path(base) / "b")
    e.script.write_text("# stand-in for the look script, changed after its commit\n")
    cases.append(("uncommitted changes to the script (synthetic)", LOOK_CONFIRM, None, e, "uncommitted changes"))
    e = synthetic_env(Path(base) / "c")
    e.frozen_sha = "f" * 64
    cases.append(("a script whose SHA-256 is not the frozen value (synthetic)", LOOK_CONFIRM, None, e,
                  "is not the one tests/test_frozen_scripts.py holds"))
    e = synthetic_env(Path(base) / "d")
    (e.processed / "session138_aifs").mkdir()
    cases.append(("an existing session138_* output (synthetic)", LOOK_CONFIRM, None, e, "already exists"))
    e = synthetic_env(Path(base) / "e")
    cases.append(("control: nothing changed (synthetic; must not be refused)", LOOK_CONFIRM, None, e, None))
    return cases


def run_guard_check(_args):
    say(f"SESSION 137 --guard-check (offline; no claim table read), {now_utc()}")
    tmp = Path(tempfile.mkdtemp(prefix="session137_guard_"))
    ok = True
    try:
        for label, confirm, airports, env, expect in guard_cases(tmp):
            try:
                look_refusals(confirm, airports, env)
                good = expect is None
                say(f"  {'[ok] ' if good else '[BAD]'} not refused: {label}")
            except Refusal as e:
                good = expect is not None and expect in str(e)
                say(f"  {'[ok] ' if good else '[BAD]'} refused: {label}: {e}")
            ok &= good
    finally:
        shutil.rmtree(tmp)
    present = sorted(p.name for p in PROCESSED.glob("session138_*"))
    say(f"session138_* outputs present: {present or 'none'}; temporary folder removed: {not tmp.exists()}")
    say(f"GUARD-CHECK: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


# ------------------------------------------------------------------ --look (session 138 only)

def run_look(args, env=None):
    names = look_refusals(args.confirm_look, args.airports, env or real_env())
    t0 = time.time()
    say(f"SESSION 138 --look (offline), start {now_utc()}; {versions()}")
    say("STAGE D'S CLAIM LOOK ON AIFS (DECISIONS D132), RUN ONCE.")
    if CLAIM_META_SHA256 is None or sha256_file(OUT / "table.meta.txt") != CLAIM_META_SHA256:
        raise SystemExit("STOP: the claim tables' table.meta.txt is not the one recorded")
    meta_text = (OUT / "table.meta.txt").read_text()
    s104, s103, s97, _ = s136.imports_for_fit()
    s96, _ = imports_for_table()
    inputs = claim_inputs()
    for icao in names:
        for f in s96.obs_files(inputs[icao][0]):
            if f"  {f.relative_to(ROOT)} sha256 {sha256_file(f)}" not in meta_text:
                raise SystemExit(f"STOP: {f.name} differs from the claim tables' record")
    results = []
    for icao in names:
        rows = read_table(claim_path(icao), icao, CLAIM_TABLE_SHA256[icao])
        code, _, tz = inputs[icao]
        results.append(run_core(s97, icao, rows, code, tz, s96))
    LOOK_OUT.mkdir(parents=False, exist_ok=False)
    bars, files = write_results(results, LOOK_OUT, "look_", with_scores=True)
    L, n_pass = bar_lines(bars, "STAGE D LOOK ON AIFS (D132.5, D132.6): the hourly curve at leads 6 to 48 against "
                                "raw AIFS and persistence, per airport, cycles 2025-08-01T00 to 2026-07-31T18.")
    L.append(f"CLAIM (D132.6): the AIFS curve passes at {n_pass} of 6 new airports for AIFS, 2025-08-01 to 2026-07-31")
    L.append(f"EXPECTATION (D132.7, all six pass): {'met' if n_pass == 6 else 'not met'}")
    L += desc_lines(results)
    text = "\n".join(L) + "\n"
    s136.write_new(LOOK_OUT / "look.txt", text.encode("ascii"))
    for x in L:
        say(x)
    for name in list(files) + ["look.txt"]:
        say(f"wrote data/processed/session138_aifs/{name}: SHA-256 {sha256_file(LOOK_OUT / name)}")
    say(f"end {now_utc()}; run time {time.time() - t0:.0f} s")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    for m in ("--build-check", "--build-claim", "--pipeline-check", "--gate", "--guard-check", "--look"):
        g.add_argument(m, action="store_true")
    ap.add_argument("--confirm-look", default=None)
    ap.add_argument("--airports", nargs="*", default=None)
    a = ap.parse_args(argv)
    try:
        if a.build_check:
            return run_build_check(a)
        if a.build_claim:
            return run_build_claim(a)
        if a.pipeline_check:
            return run_pipeline_check(a)
        if a.gate:
            return run_gate(a)
        if a.guard_check:
            return run_guard_check(a)
        return run_look(a)
    except Refusal as e:
        say(f"REFUSED: {e}")
        return 2
    except (GuardError, s136.GuardError, s135.GuardError) as e:
        say(f"GUARD STOP: {e}")
        return 3


if __name__ == "__main__":
    sys.exit(main())
