#!/usr/bin/env python3
"""Session 140: stage E's building blocks and its screen on development data (DECISIONS D136).

Offline: no network call. Every score here is a build-choice score on spent data (SPEC 2.5), never a result.

Modes, at the six development airports only (any other airport is refused in every mode):

  --gate      Step 3. (a) The GFS curve (D136.3(a)) equals ../MLwx-stagec/analysis112/pred_<ICAO>.csv.gz, period
              2025-26, baseline and curve, on every scored and extra row at full precision. (b) The AIFS curve
              (D136.3(b)): its baseline equals structure_predictions.csv.gz's incumbent column on every scored
              row, and every cell's n and MAE equal screen_scores.csv. (c) 38 hourly rows per airport have no
              blend because the later AIFS step lies after 2026-07-31T23:00Z (D136.4(c)); any other row with no
              blend is listed by reason. No blend is scored.
  --screen    Step 5. The three ways to combine (D136.5) and the descriptive run, D136.6's two row sets, D136.7's
              choice and D136.8's daily maximum. Writes ../MLwx-stagee/screen_pred_<ICAO>.csv.gz, then
              data/processed/session140_stage_e/screen*, each once.

The building blocks take their inputs as arguments, so that the look (scripts/session140_stage_e_look.py), which
has its own guard, runs the same code. Names used below:
  G   the GFS curve: SPEC 9.3 at leads 3 to 48, models trained once on rows valid before 2025-08-01T00:00.
  F   the AIFS curve: D132.3 (a) to (d), monthly refits, leads 6 to 48 every 6 hours.
  A   (G + F) / 2.   B   G + w (F - G), w learned from past errors.
  C   the GFS model with seven raw AIFS inputs, refit monthly, with its own drift correction.
  D   descriptive only: C without the seven AIFS inputs (D136.5(d)). No rule uses it.
A 6-hourly blend becomes an hourly one by D136.4: G plus a shift, linear in lead between the 6-hourly steps.

Imported read only, each after a check of its SHA-256: sessions 97, 104, 106, 136 and 137's scripts.
"""

import os
import sys

sys.dont_write_bytecode = True
os.environ.setdefault("MLWX_LIBOMP_PATH_SET", "1")     # skip session 86's process restart (D93.3)

import argparse  # noqa: E402
import csv  # noqa: E402
import datetime as dt  # noqa: E402
import gzip  # noqa: E402
import hashlib  # noqa: E402
import time  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCRIPT = Path(__file__).resolve()

IMPORTED = {     # checked before any of them is imported
    "session97_stagec_cv.py": "987ab6bacc3a4171710e4eb9b10e967108ede52fa572f4611413d24ac5631f91",
    "session104_curve_cv.py": "6dcd872791463bf58f6578da35e577441a444562b398385c775749bf5890d4cb",
    "session106_claim_look.py": "5e046acffc6eb28619d1883c8b93b6ff97bc3305addade56be5ab30af169281a",
    "session136_aifs_screen.py": "bb1b9702f96a57bd484c9e2ef9135422ec6d5b413f1502a908a2c155133d295a",
    "session137_aifs_look.py": "8d19aa89c4645f2f526581bc8b67b183a8910784c3d7759b3c1358f9b78906c8",
}


def check_imported(names=IMPORTED):
    for name, want in names.items():
        got = hashlib.sha256((HERE / name).read_bytes()).hexdigest()
        if got != want:
            raise SystemExit(f"STOP: scripts/{name} SHA-256 {got} is not the recorded {want}")


check_imported()
sys.path.insert(0, str(HERE))
import session97_stagec_cv as s97  # noqa: E402
import session104_curve_cv as s104  # noqa: E402
import session106_claim_look as s106  # noqa: E402
import session136_aifs_screen as s136  # noqa: E402
import session137_aifs_look as s137  # noqa: E402

OUT = ROOT / "data" / "processed" / "session140_stage_e"
BIG = ROOT.parent / "MLwx-stagee"
ANALYSIS112 = ROOT.parent / "MLwx-stagec" / "analysis112"
PRED112_SHA256 = {       # ../MLwx-stagec/analysis112/meta.txt
    "EGLC": "57754dbd9abd8c32aa506f76afca4dcdd282c555de4790bedec911565a2fa4a8",
    "LFPG": "1b3841523365c9c4d2631d257967fa567983e4a9473ac8554d9f71e40e3faffa",
    "KDSM": "08de86bdc63938d13a16ce9bc2391f0b705582562beace3019837bb041862d9e",
    "YSDU": "5061befa0e7f9138e9141b3266af4848ec4c01485c56834208c96bf6c6da4f23",
    "KRNO": "d2a49ecf2f2ea10aa0ed970a25e627525ab9d0eca06386ba80a82d3e8fabb2d8",
    "KSFO": "1a8707bcb1c16ffb0f523e3efe7933d1a0b7ad446ddce39cf918408bb599c777",
}
STRUCTURE = s136.OUT / "structure_predictions.csv.gz"

DEV = tuple(s136.DEV)                               # EGLC LFPG KDSM YSDU KRNO KSFO
LIMIT = s136.LIMIT                                  # 2026-07-31T23:00 UTC
T0 = dt.datetime(2025, 8, 1)                        # D136.3: the first test cycle; every tracker starts here
T1 = dt.datetime(2026, 8, 1)                        # test cycles are before this
LEADS = tuple(range(3, 49))
STEPS = tuple(range(6, 49, 6))
CYCLE_HOURS = s136.CYCLE_HOURS
FOLDS = s136.FOLDS                                  # D131.7
FOLD_LABELS = tuple(lab for lab, _ in FOLDS)
HOUR = dt.timedelta(hours=1)
DAY = dt.timedelta(days=1)
PRIOR_K = 120                                       # D136.5(b): 30 days of 4 cycles
PRIOR_W = 0.5
METHODS = ("A", "B", "C")
N_TEST_ROWS = 66984                                 # hourly test rows per airport, leads 3 to 48
N_NO_LATER_STEP = 38                                # D136.4(c)

say = s136.say
GuardError = s136.GuardError


def guard_dev(icao):
    """This script's guard: the six development airports, in every mode."""
    if icao not in DEV:
        raise GuardError(f"{icao} is not one of the six development airports; refused in every mode of this script")
    return icao


def in_test(cycle):
    return T0 <= cycle < T1


def fold_of(cycle):
    return s136.fold_of_month(s136.month_of(cycle))


# ------------------------------------------------------------------ the two curves (D136.3)

def correct_cells(rows, base):
    """The drift correction (D97.4 to D97.7, D98.7) by cell (cycle hour, lead). rows: dicts with cycle, h, n, obs,
    cc (scored: complete case with an observation). Returns {(cycle, lead): curve}. b = 0 at T0."""
    cells = defaultdict(list)
    for r in rows:
        if (r["cycle"], r["n"]) in base:
            cells[(r["h"], r["n"])].append(r)
    out = {}
    for (h, n), lst in cells.items():
        lst.sort(key=lambda r: r["cycle"])
        corr, _, latest = s137.track([(r["cycle"], n, r["obs"] if r["cc"] else None, base[(r["cycle"], n)])
                                      for r in lst])
        if any(lt is not None and not lt < r["cycle"] for lt, r in zip(latest, lst)):
            raise SystemExit(f"STOP: {h}z lead {n}: a correction used an error not before its cycle")
        for r, c in zip(lst, corr):
            out[(r["cycle"], n)] = c
    return out


def gfs_dicts(tuples):
    """s106.load_rows's tuples as the dicts used here (leads 3 to 48). fc: all nine columns; cc: with an
    observation too."""
    return [{"cycle": c, "valid": v, "h": h, "n": n, "x": x, "obs": obs, "raw": temp, "cc": complete,
             "fc": all(q is not None for q in x)}
            for c, v, h, n, complete, obs, temp, x in tuples if n in LEADS]


def gfs_curve(rows):
    """D136.3(a): one model per cycle hour and lead, trained once on the complete-case rows valid before T0,
    predicting every test row with complete features; then the correction. Returns (base, curve, training rows
    per model)."""
    train, test = defaultdict(list), defaultdict(list)
    for r in rows:
        if r["cc"] and r["valid"] < T0:
            train[(r["h"], r["n"])].append(r)
        elif r["fc"] and in_test(r["cycle"]):
            test[(r["h"], r["n"])].append(r)
    base, ntrain = {}, {}
    for h in CYCLE_HOURS:
        for n in LEADS:
            tr = sorted(train[(h, n)], key=lambda r: r["cycle"])
            te = sorted(test[(h, n)], key=lambda r: r["cycle"])
            ntrain[(h, n)] = len(tr)
            if not te:
                continue
            if not tr or max(r["valid"] for r in tr) >= T0:
                raise SystemExit(f"STOP: {h}z lead {n}: no training rows, or one not before {T0}")
            fcs = s97.fit_predict([(r["x"], r["raw"], r["obs"]) for r in tr],
                                  [(r["x"], r["raw"], r["obs"]) for r in te])
            base.update({(r["cycle"], n): f for r, f in zip(te, fcs)})
    return base, correct_cells([r for r in rows if in_test(r["cycle"])], base), ntrain


def monthly_curve(rows):
    """D132.3(c), (d): session 137's monthly refits on dict rows, then the correction. Used by F, C and D.
    Returns (base, curve, training rows per (month, cycle hour, lead))."""
    base, ntrain = s137.monthly_baseline(s97, rows)
    return base, correct_cells([r for r in rows if in_test(r["cycle"])], base), ntrain


# ------------------------------------------------------------------ the three ways to combine (D136.5)

NAN = float("nan")


def aifs_inputs(gfs_temp, aifs_x):
    """D136.5(c): the seven AIFS inputs of one row. aifs_x: the AIFS row's nine columns in G15's order, or None if
    there is no AIFS row (all seven missing). A missing value is NaN, never filled."""
    if aifs_x is None:
        return [NAN] * 7
    first = NAN if aifs_x[0] is None else round(aifs_x[0] - gfs_temp, 3)
    return [first] + [NAN if v is None else v for v in aifs_x[3:9]]


def rows_with_aifs(gfs_rows, aifs_rows, extra=True):
    """The rows of method C (extra=True: nine GFS and seven AIFS inputs) or of D (extra=False: the nine only), at the
    6-hourly leads. The two have the same rows: a test row (fc) needs all 16 inputs in both; a training row (cc) needs
    only GFS's nine and an observation, so a row with no AIFS row is kept."""
    by = {(r["cycle"], r["n"]): r["x"] for r in aifs_rows}
    out = []
    for r in gfs_rows:
        if r["n"] not in STEPS or not r["fc"]:
            continue
        seven = aifs_inputs(r["raw"], by.get((r["cycle"], r["n"])))
        out.append(dict(r, x=r["x"] + seven if extra else r["x"], fc=all(v == v for v in seven)))
    return out


def plain_average(g, f):
    return (g + f) / 2


def past_weight(k, s_ed, s_dd):
    """D136.5(b): the weight from k past errors with sum(e d) and sum(d d)."""
    w_past = PRIOR_W if k == 0 or s_dd == 0 else min(1.0, max(0.0, s_ed / s_dd))
    return (PRIOR_K * PRIOR_W + k * w_past) / (PRIOR_K + k)


def learned_weights(rows):
    """One lead's weights, the four cycle hours together. rows: (cycle, valid, obs or None, G, F). A row's weight
    uses the rows with an observation valid strictly before its cycle, from T0 on. Returns {cycle: w}."""
    rows = sorted(rows, key=lambda r: r[0])
    if any(not in_test(r[0]) for r in rows):
        raise SystemExit("STOP: a weight row's cycle is outside the test year")
    out, i, k, s_ed, s_dd = {}, 0, 0, 0.0, 0.0
    past = [r for r in rows if r[2] is not None]          # one lead, so valid order is cycle order
    for cycle, _, _, _, _ in rows:
        while i < len(past) and past[i][1] < cycle:
            _, _, o, g, f = past[i]
            d = f - g
            s_ed += (o - g) * d
            s_dd += d * d
            k += 1
            i += 1
        out[cycle] = past_weight(k, s_ed, s_dd)
    return out


# ------------------------------------------------------------------ from 6-hourly to hourly (D136.4)

def steps_needed(n):
    """D136.4(b): the 6-hourly steps the shift at lead n depends on."""
    if n < 6:
        return (6,)
    a = 6 * (n // 6)
    return (a,) if n == a else (a, a + 6)


def shift_at(n, shifts):
    """The shift at lead n from {step: shift}; None if a step it needs is missing (never filled)."""
    need = steps_needed(n)
    if any(shifts.get(s) is None for s in need):
        return None
    if len(need) == 1:
        return shifts[need[0]]
    a, b = need
    return shifts[a] + (shifts[b] - shifts[a]) * (n - a) / 6


def hourly_blend(g, blend6):
    """{(cycle, lead): (shift, G + shift)} at every (cycle, lead) with a G value whose shift exists."""
    shifts = defaultdict(dict)
    for (c, n), b in blend6.items():
        if (c, n) in g:
            shifts[c][n] = b - g[(c, n)]
    out = {}
    for (c, n), v in g.items():
        s = shift_at(n, shifts.get(c, {}))
        if s is not None:
            out[(c, n)] = (s, v + s)
    return out


def why_no_blend(cycle, n, g, f):
    """Why a row has no hourly blend (None if it has one). The end of the window comes first (D136.4(c))."""
    need = steps_needed(n)
    if any(cycle + s * HOUR > LIMIT for s in need):
        return "a step it needs is valid after 2026-07-31T23:00"
    if (cycle, n) not in g:
        return "no GFS curve at the row"
    if any((cycle, s) not in g for s in need):
        return "no GFS curve at a step it needs"
    if any((cycle, s) not in f for s in need):
        return "no AIFS curve at a step it needs"
    return None


# ------------------------------------------------------------------ one airport

def obs_by_valid(tuples):
    out = {}
    for r in tuples:
        if out.setdefault(r[1], r[5]) != r[5]:
            raise SystemExit(f"STOP: two observations for the valid time {r[1]}")
    return out


def load_inputs(inp):
    """inp: icao, station, tz, gfs [(path, sha256, leads)], aifs (path, sha256). Every file's SHA-256 is checked."""
    tuples = [r for path, sha, leads in inp["gfs"] for r in s106.load_rows(path, sha, inp["station"], leads)]
    gfs = gfs_dicts(tuples)
    aifs = s137.read_table(inp["aifs"][0], inp["icao"], inp["aifs"][1])
    obs = obs_by_valid(tuples)
    bad = sum(r["obs"] != obs.get(r["valid"]) for r in aifs)
    if bad:
        raise SystemExit(f"STOP: {inp['icao']}: {bad} AIFS rows have another observation than the GFS table")
    return gfs, aifs, obs


def compute(inp, methods):
    """Everything at one airport: the two curves, the named methods' 6-hourly and hourly blends, and one record per
    hourly test row, in (cycle, lead) order. Nothing is scored here."""
    t = time.time()
    gfs, aifs, obs = load_inputs(inp)
    gb, g, ng = gfs_curve(gfs)
    fb, f, nf = monthly_curve(aifs)
    raw_a = {(r["cycle"], r["n"]): r for r in aifs if in_test(r["cycle"])}
    both = [k for k in g if k in f]
    six, extra, weights, ntrain = {}, {}, {}, {"G": ng, "F": nf}
    for m in methods:
        if m == "A":
            six[m] = {k: plain_average(g[k], f[k]) for k in both}
        elif m == "B":
            by = defaultdict(list)
            for c, n in both:
                by[n].append((c, c + n * HOUR, obs[c + n * HOUR], g[(c, n)], f[(c, n)]))
            weights = {(c, n): w for n, lst in by.items() for c, w in learned_weights(lst).items()}
            six[m] = {k: g[k] + weights[k] * (f[k] - g[k]) for k in both}
        elif m in ("C", "D"):
            b, cur, ntrain[m] = monthly_curve(rows_with_aifs(gfs, aifs, extra=m == "C"))
            six[m], extra[m] = cur, b
        else:
            raise SystemExit(f"STOP: no method {m}")
    hourly = {m: hourly_blend(g, six[m]) for m in methods}
    recs = []
    for r in gfs:
        if not in_test(r["cycle"]):
            continue
        k = (r["cycle"], r["n"])
        a = raw_a.get(k)
        rec = {"cycle": r["cycle"], "h": r["h"], "n": r["n"], "valid": r["valid"], "fold": fold_of(r["cycle"]),
               "obs": r["obs"], "raw": r["raw"], "gbase": gb.get(k), "G": g.get(k),
               "araw": a["raw"] if a else None, "version": s136.version_label(r["cycle"]),
               "fbase": fb.get(k), "F": f.get(k), "w": weights.get(k),
               "pers": s106.hourly_persistence(r["cycle"], r["valid"], obs), "why": why_no_blend(*k, g, f)}
        for m in methods:
            s = hourly[m].get(k)
            rec[m + "6"], rec[m + "_shift"], rec[m] = six[m].get(k), s and s[0], s and s[1]
            if m in extra:
                rec[m + "_base"] = extra[m].get(k)
        recs.append(rec)
    recs.sort(key=lambda r: (r["cycle"], r["n"]))
    keys = {(r["cycle"], r["n"]) for r in recs}
    return {"icao": inp["icao"], "tz": inp["tz"], "recs": recs, "obs": obs, "ntrain": ntrain, "aifs": raw_a,
            "aifs_only": sum(k not in keys for k in f), "secs": time.time() - t}


# ------------------------------------------------------------------ the daily maximum (D98.10, D100.5)

def daily_rows(tz, obs, recs, methods):
    """D98.10 (a) to (e) on the test year: one row per local day whose cycle is a test cycle and whose last hour is
    valid by LIMIT, with the observed maximum, each method's maximum (None if any hour has no value) and D100.5's
    daily persistence. methods: record keys. Returns (rows, days dropped by reason)."""
    fc = {(r["cycle"], r["n"]): r for r in recs}
    rows, drops = [], Counter()
    d = T0.date() - DAY
    while d <= T1.date():
        _, _, hours = s104.local_day(d, tz)
        c = s104.day_cycle(hours[0])
        if not in_test(c):
            if T0.date() <= d < T1.date():
                drops["cycle outside the test year"] += 1
        elif hours[-1] > LIMIT:
            drops["last hour after 2026-07-31T23:00"] += 1
        else:
            leads = [int((h - c) / HOUR) for h in hours]
            if min(leads) < 4 or max(leads) > 33 or any(h not in obs for h in hours):
                raise SystemExit(f"STOP: {d}: leads {leads[0]} to {leads[-1]}, or an hour not in the table")
            row = {"date": d, "cycle": c, "fold": fold_of(c), "hours": len(hours),
                   "usable": sum(obs[h] is not None for h in hours), "obs": s106.observed_max(d, tz, obs)}
            for m in methods:
                v = [fc[(c, n)][m] if (c, n) in fc else None for n in leads]
                row[m] = None if any(q is None for q in v) else max(v)
            row["pers_date"], row["pers"] = s106.daily_persistence(d, c, tz, obs)
            rows.append(row)
        d += DAY
    return rows, drops


# ------------------------------------------------------------------ scores and D89.6

def mae_of(rows, m):
    """MAE of key m over rows in their given order; None with no rows."""
    return s97.mae([r["obs"] - r[m] for r in rows]) if rows else None


def common(rows, keys):
    """The rows with an observation where every key has a value."""
    return [r for r in rows if r["obs"] is not None and all(r[k] is not None for k in keys)]


def d89_6(sets, inc, ch, order=DEV):
    """D89.6 on {icao: rows}, each row with obs, fold and both methods' values. The three parts, all strict."""
    def head(m, fold=None):
        return sum(mae_of([r for r in sets[a] if fold in (None, r["fold"])], m) for a in order) / len(order)

    hi, hc = head(inc), head(ch)
    red = (hi - hc) / hi
    per = {a: (mae_of(sets[a], inc), mae_of(sets[a], ch)) for a in order}
    fl = {lab: (head(inc, lab), head(ch, lab)) for lab in FOLD_LABELS}
    airports, folds = sum(c < i for i, c in per.values()), sum(c < i for i, c in fl.values())
    parts = (red > 0.01, airports >= 4, folds >= 2)
    return {"inc": hi, "ch": hc, "red": red, "airports": airports, "per": per, "folds": folds, "fold_mae": fl,
            "parts": parts, "pass": all(parts)}


def daily_gate(days, method):
    """D136.8: the method's daily maximum against the GFS curve's by D89.6, on the days where the observed maximum, raw
    GFS's, the GFS curve's and the method's all exist. Its "pass" puts the daily maximum in the claim."""
    sets = {a: common(rows, ("raw", "G", method)) for a, rows in days.items()}
    return sets, d89_6(sets, "G", method)


def choose(beats_both, beats):
    """D136.7. beats_both(x): x beats G on the hourly set and F on the 6-hourly set. beats(x, y): x beats y on the
    hourly set. Returns (the chosen method or None, what each step did)."""
    left, steps = None, []
    for i, x in enumerate(METHODS, 1):
        if left is None:
            ok, against = beats_both(x), "both curves"
        else:
            ok, against = beats(x, left), left
        steps.append((i, x, against, ok))
        if ok:
            left = x
    return left, steps


# ------------------------------------------------------------------ the development airports' inputs

def dev_inputs(icao):
    guard_dev(icao)
    st = {v: k for k, v in s106.DEV_ICAO.items()}[icao]
    station, tz, files = s106.tables_of(st)
    return {"icao": icao, "station": station, "tz": tz, "gfs": files,
            "aifs": (s136.OUT / f"aifs_dev_{icao}.csv.gz", s137.DEV_TABLE_SHA256[icao])}


def in_parallel(fn, items, workers):
    """fn over items, one process each. LightGBM runs on one thread (n_jobs=1), so no figure depends on this."""
    if workers == 1:
        return [fn(x) for x in items]
    with ProcessPoolExecutor(workers) as ex:
        return list(ex.map(fn, items))


# ------------------------------------------------------------------ Step 3: --gate

def gate_airport(icao):
    res = compute(dev_inputs(icao), ("A",))
    recs = {(r["cycle"], r["n"]): r for r in res["recs"]}
    L, ok = [], True
    # (a) the GFS curve
    path = ANALYSIS112 / f"pred_{icao}.csv.gz"
    if s136.sha256_file(path) != PRED112_SHA256[icao]:
        raise SystemExit(f"STOP: {path} is not session 112's")
    n = same = 0
    with gzip.open(path, "rt", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["period"] == "2025-26" and r["status"] in ("scored", "extra"):
                q = recs.get((s136.ptime(r["cycle_utc"]), int(r["lead"])))
                n += 1
                same += q is not None and (q["gbase"], q["G"]) == (float(r["baseline"]), float(r["curve"]))
    mine = sum(r["G"] is not None for r in res["recs"])
    a_ok = n == same == mine and len(recs) == N_TEST_ROWS
    L.append(f"(a) GFS curve: test rows {len(recs)}, with incomplete features {len(recs) - mine}, predicted {mine}; "
             f"session 112's rows {n}, baseline and curve both equal {same}: {'PASS' if a_ok else 'FAIL'}")
    # (b) the AIFS curve
    n = same = 0
    with gzip.open(STRUCTURE, "rt", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["airport"] == icao:
                q = recs.get((s136.ptime(r["cycle_utc"]), int(r["lead"])))
                n += 1
                same += q is not None and q["fbase"] == float(r["incumbent"])
    arecs = [dict(r, base=recs[k]["fbase"], curve=recs[k]["F"], month=s136.month_of(r["cycle"]))
             for k, r in res["aifs"].items() if r["fc"]]
    want = {}
    with open(s137.SCREEN_SCORES, newline="") as fh:
        for r in csv.DictReader(fh):
            if r["airport"] == icao:
                want[(r["test_month"], r["cycle_hour"], r["lead"], r["method"])] = (r["n"], r["mae"])
    got = {(r[1], str(r[3]), str(r[4]), r[5]): (str(r[6]), r[7])
           for r in s137.cell_scores({"icao": icao, "recs": arecs})}
    cells = sum(got.get(k) == v for k, v in want.items())
    n_scored = sum(r["cc"] for r in arecs)
    b_ok = n == same == n_scored and cells == len(want) == len(got)
    L.append(f"(b) AIFS curve: scored rows {n_scored}; session 136's {n}, baseline equal {same}; cells with equal n "
             f"and MAE {cells} of {len(want)}: {'PASS' if b_ok else 'FAIL'}")
    # (c) rows with no blend
    why = Counter(r["why"] for r in res["recs"] if r["why"])
    end = why.pop("a step it needs is valid after 2026-07-31T23:00", 0)
    agree = all((r["A"] is None) == (r["why"] is not None) for r in res["recs"])
    c_ok = end == N_NO_LATER_STEP and agree and res["aifs_only"] == 0
    L.append(f"(c) no blend because a step is valid after 2026-07-31T23:00: {end}; for another reason: "
             f"{dict(why) or 'none'}; every other row has one: {agree}; AIFS rows with no GFS row "
             f"{res['aifs_only']}: {'PASS' if c_ok else 'FAIL'}")
    others = [r for r in res["recs"] if r["why"] and "valid after" not in r["why"]]
    L += [f"      {s136.iso(r['cycle'])} lead {r['n']}: {r['why']}" for r in others]
    ok = a_ok and b_ok and c_ok
    return ok, L, res["secs"]


def run_gate(args):
    t = time.time()
    say(f"SESSION 140 --gate (offline), {s136.now_utc()}; {s137.versions()}; script SHA-256 "
        f"{s136.sha256_file(SCRIPT)}")
    if s136.sha256_file(s137.SCREEN_SCORES) != s137.SCREEN_SCORES_SHA256:
        raise SystemExit("STOP: screen_scores.csv is not session 136's")
    ok = True
    for icao, (good, L, secs) in zip(args.airports, in_parallel(gate_airport, args.airports, args.workers)):
        ok &= good
        say(f"{icao} ({secs:.0f} s)")
        for x in L:
            say("  " + x)
    say(f"GATE: {'PASS' if ok else 'FAIL'} at {len(args.airports)} airports ({time.time() - t:.0f} s)")
    return 0 if ok else 1


# ------------------------------------------------------------------ Step 5: --screen

HOURLY_KEYS = ("raw", "G", "A", "B", "C")
SIX_KEYS = ("G", "F", "A6", "B6", "C6")
NAMES = {"raw": "raw_gfs", "G": "gfs_curve", "F": "aifs_curve", "araw": "raw_aifs"}
PRED_COLS = ["cycle_utc", "cycle_hour", "lead", "valid_utc", "obs", "raw_gfs", "gfs_baseline", "gfs_curve",
             "raw_aifs", "aifs_baseline", "aifs_curve", "weight_b", "a_6hourly", "b_6hourly", "c_baseline",
             "c_6hourly", "d_baseline", "d_6hourly", "a_shift", "a_hourly", "b_shift", "b_hourly", "c_shift",
             "c_hourly", "d_shift", "d_hourly"]
PRED_KEYS = ["obs", "raw", "gbase", "G", "araw", "fbase", "F", "w", "A6", "B6", "C_base", "C6", "D_base", "D6",
             "A_shift", "A", "B_shift", "B", "C_shift", "C", "D_shift", "D"]


def pred_bytes(recs, cols, keys):
    return s136.gz_bytes(s136.csv_bytes(cols, [[s136.iso(r["cycle"]), r["h"], r["n"], s136.iso(r["valid"])]
                                               + [s136.fmt(r[k]) for k in keys] for r in recs]))


def screen_airport(icao):
    res = compute(dev_inputs(icao), ("A", "B", "C", "D"))
    if any((r["C6"] is None) != (r["D6"] is None) for r in res["recs"]):
        raise SystemExit(f"STOP: {icao}: C and D do not have the same rows")
    res["days"], res["drops"] = daily_rows(res["tz"], res["obs"], res["recs"], ("raw", "G", "A", "B", "C"))
    data = pred_bytes(res["recs"], PRED_COLS, PRED_KEYS)
    s136.write_new(BIG / f"screen_pred_{guard_dev(icao)}.csv.gz", data)
    res["sha"] = hashlib.sha256(data).hexdigest()
    del res["obs"], res["aifs"]
    return res


def score_table(sets, keys):
    """[(airport, fold or 'all', method, n, MAE, mean error)]."""
    out = []
    for a, rows in sets.items():
        for lab in ("all",) + FOLD_LABELS:
            sel = [r for r in rows if lab in ("all", r["fold"])]
            for m in keys:
                e = [r["obs"] - r[m] for r in sel]
                out.append([a, lab, NAMES.get(m, m[0]), len(e), repr(s97.mae(e)) if e else "",
                            repr(s97.mean_error(e)) if e else ""])
    return out


def descriptive_table(hourly, six, results):
    out = []
    bands = [("leads", "3-24", lambda r: r["n"] <= 24), ("leads", "25-48", lambda r: r["n"] >= 25),
             ("hours", "6-hourly leads", lambda r: r["n"] % 6 == 0),
             ("hours", "between them", lambda r: r["n"] % 6 != 0)]
    bands += [("cycle_hour", str(h), (lambda h: lambda r: r["h"] == h)(h)) for h in CYCLE_HOURS]
    bands += [("version", v, (lambda v: lambda r: r["version"] == v)(v)) for v in ("v1", "v2")]
    bands = [("all", "all", lambda r: True)] + bands
    for label, sets, keys in (("hourly", hourly, HOURLY_KEYS + ("D",)),
                              ("6-hourly", six, ("raw", "araw") + SIX_KEYS + ("D6",))):
        for a, rows in sets.items():
            for cut, level, f in bands:
                sel = [r for r in rows if f(r)]
                for m in keys:
                    e = [r["obs"] - r[m] for r in sel]
                    if e:
                        out.append([label, a, cut, level, NAMES.get(m, m[0]), len(e), repr(s97.mae(e)),
                                    repr(s97.mean_error(e))])
    for res in results:
        for n in STEPS:
            w = [r["w"] for r in res["recs"] if r["n"] == n and r["w"] is not None]
            out.append(["weight_b", res["icao"], "lead", str(n), "mean, then last", len(w), repr(sum(w) / len(w)),
                        repr(w[-1])])
        for m in ("G", "F", "C"):
            v = list(res["ntrain"][m].values())
            out.append(["training_rows", res["icao"], "per model", "least, then most", NAMES.get(m, m), len(v),
                        str(min(v)), str(max(v))])
    return out


def run_screen(args):
    t = time.time()
    if tuple(args.airports) != DEV:
        raise GuardError("--screen runs at all six development airports, in order")
    outs = [OUT / x for x in ("screen.txt", "screen_scores.csv", "screen_descriptive.csv", "screen.meta.txt")]
    there = [p for p in outs + [BIG / f"screen_pred_{a}.csv.gz" for a in DEV] if p.exists()]
    if there:
        raise SystemExit(f"STOP: already there, never overwritten: {there}")
    start = s136.now_utc()
    results = in_parallel(screen_airport, DEV, args.workers)
    hourly = {r["icao"]: common(r["recs"], HOURLY_KEYS) for r in results}
    six = {r["icao"]: common([q for q in r["recs"] if q["n"] in STEPS], SIX_KEYS) for r in results}
    L = [f"Session 140 --screen (D136.5 to D136.8), {start}; {s137.versions()}",
         "BUILD-CHOICE SCORES ON SPENT DATA, never results (SPEC 2.5).", "", "Row counts (D136.6):"]
    for r in results:
        a = r["icao"]
        L.append(f"  {a}: test rows {len(r['recs'])}; hourly set {len(hourly[a])}; 6-hourly set {len(six[a])}")
    L.append(f"  six airports: hourly set {sum(map(len, hourly.values()))}; 6-hourly set "
             f"{sum(map(len, six.values()))}")
    cache = {}

    def comp(ch, inc):
        """X against G or another method on the hourly set; X against F on the 6-hourly set."""
        if (ch, inc) not in cache:
            cache[(ch, inc)] = d89_6(six, "F", ch + "6") if inc == "F" else d89_6(hourly, inc, ch)
        return cache[(ch, inc)]

    used = []

    def beats_both(x):
        used.extend([(x, "G"), (x, "F")])
        return comp(x, "G")["pass"] and comp(x, "F")["pass"]

    def beats(x, y):
        used.append((x, y))
        return comp(x, y)["pass"]

    chosen, steps = choose(beats_both, beats)
    pairs = [(x, y) for x in METHODS for y in ("G", "F")] + [("B", "A"), ("C", "A"), ("C", "B")]
    for title, want in (("COMPARISONS D136.7 USED", True), ("DESCRIPTIVE: comparisons D136.7 did not use", False)):
        L += ["", title]
        for x, y in pairs:
            if ((x, y) in used) == want:
                where = "6-hourly set" if y == "F" else "hourly set"
                L.append(f"{x} against {NAMES.get(y, y)}, {where}{'' if want else ' (descriptive)'}")
                L += s136.d89_lines(comp(x, y), NAMES.get(y, y), x)
    L += ["", "THE CHOICE (D136.7)"]
    L += [f"  ({i}) {x} against {ag}: {'yes, ' + x + ' is the method left' if ok else 'no'}" for i, x, ag, ok in steps]
    L.append(f"  CHOSEN: {chosen or 'none'}")
    L += ["", "THE DAILY MAXIMUM (D136.8)"]
    if chosen:
        days, dc = daily_gate({r["icao"]: r["days"] for r in results}, chosen)
        for r in results:
            L.append(f"  {r['icao']}: days in the window {len(r['days'])}, compared {len(days[r['icao']])}; without "
                     f"an observed maximum {sum(d['obs'] is None for d in r['days'])}, without a blend maximum "
                     f"{sum(d[chosen] is None for d in r['days'])}; dropped {dict(r['drops'])}")
        L.append(f"{chosen} against gfs_curve, daily maximum")
        L += s136.d89_lines(dc, "gfs_curve", chosen)
        L.append(f"  DAILY MAXIMUM IN THE CLAIM: {'yes' if dc['pass'] else 'no'}")
    else:
        L.append("  not compared: no method is chosen")
    desc = descriptive_table(hourly, six, results)
    L += ["", "DESCRIPTIVE: C and D (C without the seven AIFS inputs, D136.5(d)), headline MAE"]
    for lab, sets, keys in (("hourly set", hourly, ("raw", "G", "A", "B", "C", "D")),
                            ("6-hourly set", six, ("raw", "araw", "G", "F", "A6", "B6", "C6", "D6"))):
        L.append(f"  {lab}: " + ", ".join(f"{NAMES.get(m, m[0])} {sum(mae_of(sets[a], m) for a in DEV) / 6:.4f}"
                                          for m in keys))
    L.append(f"run time {time.time() - t:.0f} s")
    scores = [["hourly"] + r for r in score_table(hourly, HOURLY_KEYS)] \
        + [["6-hourly"] + r for r in score_table(six, SIX_KEYS)]
    if chosen:
        scores += [["daily"] + r for r in score_table(days, ("raw", "G", chosen))]
    files = {"screen.txt": ("\n".join(L) + "\n").encode("ascii"),
             "screen_scores.csv": s136.csv_bytes(["set", "airport", "fold", "method", "n", "mae", "mean_error"],
                                                 scores),
             "screen_descriptive.csv": s136.csv_bytes(["set", "airport", "cut", "level", "method", "n", "mae",
                                                       "mean_error"], desc)}
    for name, data in files.items():
        s136.write_new(OUT / name, data)
    meta = [f"Session 140 screen (D136.5 to D136.8), {start}; {s137.versions()}",
            f"script scripts/{SCRIPT.name} sha256 {s136.sha256_file(SCRIPT)}"]
    meta += [f"imported scripts/{k} sha256 {v}" for k, v in IMPORTED.items()]
    meta.append("inputs:")
    for a in DEV:
        inp = dev_inputs(a)
        meta += [f"  {p.name} sha256 {h}" for p, h in [(p, h) for p, h, _ in inp["gfs"]] + [inp["aifs"]]]
    meta.append("outputs:")
    meta += [f"  data/processed/session140_stage_e/{k} sha256 {hashlib.sha256(v).hexdigest()}"
             for k, v in files.items()]
    meta += [f"  ../MLwx-stagee/screen_pred_{r['icao']}.csv.gz rows {len(r['recs'])} sha256 {r['sha']}"
             for r in results]
    s136.write_new(OUT / "screen.meta.txt", ("\n".join(meta) + "\n").encode("ascii"))
    for x in L:
        say(x)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage E's screen (D136), development airports only")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--gate", action="store_true")
    g.add_argument("--screen", action="store_true")
    ap.add_argument("--airports", nargs="+", default=list(DEV))
    ap.add_argument("--workers", type=int, default=5)
    args = ap.parse_args(argv)
    for a in args.airports:
        guard_dev(a)
    return run_gate(args) if args.gate else run_screen(args)


if __name__ == "__main__":
    sys.exit(main())
