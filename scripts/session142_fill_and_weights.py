#!/usr/bin/env python3
"""Session 142: two other ways to fill the hours between the 6-hourly steps, and learned weights against the plain
average (DECISIONS D138).

Offline: no network call, and no model is fitted. Every score here is on spent data: a build choice or a description,
never a result (SPEC 2.5). No verdict of F186 changes.

Two modes, never both at once, each run once:

  --dev     Step 5, the six development airports. Gate: B and the straight line recomputed from the saved curves
            equal session 140's saved values and scores exactly. Then D138.3: S against L, then W against whichever
            is left, by D89.6; the descriptive figures; the intervals.
  --claim   Step 6, the six claim airports of stage E. Gate: the straight line and the blend's scores and daily
            maxima equal session 141's exactly. Then D138.4 (B against A) and D138.5 (the blend against the AIFS
            curve), with intervals; and, only if --dev chose S or W, that fill against L (D138.3(e)).
            Refuses unless --dev's outputs are there with the SHA-256 in dev.meta.txt.

Names: G the GFS curve; F the AIFS curve; A the plain average; B learned weights (D136.5(b)). x(a) is A's shift at
step a: A minus G. The fills, all on A and all equal at the 6-hourly steps:
  L   the straight line (D136.4(b))
  S   a smooth curve through the steps (D138.3(b))
  W   learned neighbour weights (D138.3(c))

It reads only the twelve prediction files in ../MLwx-stagee/ (SHA-256 held below and checked before a file is opened)
and committed files in data/processed/session140_stage_e/ and session141_stage_e/. It writes only to
data/processed/session142_stage_e/. Session 140's functions are imported, never edited.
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
from collections import defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCRIPT = Path(__file__).resolve()
STAGE_E = "session140_stage_e.py"
STAGE_E_SHA256 = "51f0a6c50e1f4bd2abcfdf77a44d98462c3992a6cebc4a183ce69b3d997b57dc"     # F185.9
if hashlib.sha256((HERE / STAGE_E).read_bytes()).hexdigest() != STAGE_E_SHA256:
    raise SystemExit(f"STOP: scripts/{STAGE_E} is not the frozen version (F185.9)")
sys.path.insert(0, str(HERE))
import session140_stage_e as E  # noqa: E402  (it checks the SHA-256 of what it imports)

s97, s104, s106, s136 = E.s97, E.s104, E.s106, E.s136
say = s136.say

BIG = ROOT.parent / "MLwx-stagee"
IN140 = ROOT / "data" / "processed" / "session140_stage_e"
IN141 = ROOT / "data" / "processed" / "session141_stage_e"
OUT = ROOT / "data" / "processed" / "session142_stage_e"
DEV_FILES = ("dev_scores.csv", "dev_intervals.csv", "dev_choice.txt", "dev.meta.txt")
CLAIM_FILES = ("claim_scores.csv", "claim_intervals.csv", "claim_summary.txt", "claim.meta.txt")

SCREEN_SHA256 = {        # data/processed/session140_stage_e/screen.meta.txt
    "EGLC": "436e4591059c5e62146327e61d39e799cededd0d0a229bd8e94a0b3f182ff77e",
    "LFPG": "1776a17e89f63e0408be9fff27102391e232483607ed4a309c109eca4d3d633e",
    "KDSM": "60e6aafde64190c4fde52ca12ff3ed59f4d17b76ed00ff73537131120d74d57a",
    "YSDU": "8e039e7895f50ed88333336a2eacba0ab3926b6dd6d5f51d0c843f6fadfea053",
    "KRNO": "2b380331d0df759173437860b5b6b84cec0942ba4bf1523cc816a3bbf5b37c1a",
    "KSFO": "df12a0aed13f7cd4e6118a64a7c1c4010c738a3c1f2aaabb230e09a56c686c78",
}
LOOK_SHA256 = {          # data/processed/session141_stage_e/look.meta.txt
    "EHAM": "f29da548532c1e36ba49e692d785d23f55772f6d53474194fa11b388e897b45c",
    "KMIA": "22e0e6dacecab232d48e2afd9c1d90369796bb0242e288630aee30251868839a",
    "KSEA": "af75c28e53b3086f7d70eb931226a51c19568401f9590c373e7ec99ddc600c00",
    "OEJN": "60d1d8442a50bf72bdbcf9181779fd5985560df76aba97b0d82d4a449209d6e7",
    "WSSS": "265d0937e1f5ffefa4ba58917e319b5392047fcd57fc10981e162d314c7b0b64",
    "SAEZ": "201cef8689227cf53c8109368077ac4979bae6748888fb5e5dc4e3c445c3b913",
}
DEV, CLAIM = tuple(SCREEN_SHA256), tuple(LOOK_SHA256)
TZ = {                   # src/mlwx/data/gfs_airports.csv; checked by the test
    "EGLC": "Europe/London", "LFPG": "Europe/Paris", "KDSM": "America/Chicago", "YSDU": "Australia/Sydney",
    "KRNO": "America/Los_Angeles", "KSFO": "America/Los_Angeles", "EHAM": "Europe/Amsterdam",
    "KMIA": "America/New_York", "KSEA": "America/Los_Angeles", "OEJN": "Asia/Riyadh", "WSSS": "Asia/Singapore",
    "SAEZ": "America/Argentina/Buenos_Aires",
}
N_HOURLY, N_SIX = 400532, 69608          # F185.2, six development airports together
PRIOR_K = 120                            # D138.3(c): D136.5(b)'s, 30 days of 4 cycles
FILLS = ("L", "S", "W")

BLOCK, N_BLOCKS, N_DATES, N_RESAMPLES, SEED = 14, 27, 365, 10_000, 142     # D138.6
DATE0 = E.T0.date()

SCREEN_COLS = {"obs": "obs", "raw": "raw_gfs", "G": "gfs_curve", "F": "aifs_curve", "w": "weight_b",
               "A6": "a_6hourly", "B6": "b_6hourly", "C6": "c_6hourly", "A_shift": "a_shift", "A": "a_hourly",
               "B": "b_hourly", "C": "c_hourly"}
LOOK_COLS = {"obs": "obs", "raw": "raw_gfs", "G": "gfs_curve", "F": "aifs_curve", "A6": "blend_6hourly",
             "A_shift": "shift", "A": "blend"}


def stop(msg):
    raise SystemExit(f"STOP: {msg}")


# ------------------------------------------------------------------ the fills (D138.3)

def s_shift(n, shifts):
    """S: the smooth curve's shift at lead n from {step: x}; None exactly where the straight line has none."""
    need = E.steps_needed(n)
    if any(shifts.get(s) is None for s in need):
        return None
    if len(need) == 1:
        return shifts[need[0]]
    a, b = need
    xa, xb, before, after = shifts[a], shifts[b], shifts.get(a - 6), shifts.get(b + 6)
    ma = xb - xa if before is None else (xb - before) / 2
    mb = xb - xa if after is None else (after - xa) / 2
    t = (n - a) / 6
    return ((2 * t**3 - 3 * t**2 + 1) * xa + (t**3 - 2 * t**2 + t) * ma
            + (3 * t**2 - 2 * t**3) * xb + (t**3 - t**2) * mb)


def w_change(k, s11, s12, s22, r1, r2):
    """D138.3(c): the changes (p, q) to the straight line's two weights, from k past errors' sums."""
    if k == 0 or s11 == 0 or s22 == 0:
        return 0.0, 0.0
    g = 1 + PRIOR_K / k
    a, d = g * s11, g * s22
    det = a * d - s12 * s12
    return (r1 * d - s12 * r2) / det, (a * r2 - s12 * r1) / det


def w_change_one(k, s11, r1):
    """D138.3(c) at leads 3 to 5: one weight, on lead 6's shift."""
    return 0.0 if k == 0 or s11 == 0 else r1 / ((1 + PRIOR_K / k) * s11)


def w_weights(n, rows):
    """W's weights at one airport and one lead that is not a step, the four cycle hours together. rows: (cycle, valid,
    obs or None, G, x(a), x(b)), every one with both shifts (at leads 3 to 5 x(a) is lead 6's shift and x(b) None).
    A row's weights use the rows with an observation valid strictly before its cycle. Returns {cycle: (u, v)}."""
    one = n < 6
    u0 = 1.0 if one else 1 - (n % 6) / 6
    v0 = None if one else (n % 6) / 6
    rows = sorted(rows, key=lambda r: r[0])
    if any(not E.in_test(r[0]) for r in rows):
        stop("a weight row's cycle is outside the test year")
    past = [r for r in rows if r[2] is not None]          # one lead, so valid order is cycle order
    out, i, k, s11, s12, s22, r1, r2 = {}, 0, 0, 0.0, 0.0, 0.0, 0.0, 0.0
    for cycle, *_ in rows:
        while i < len(past) and past[i][1] < cycle:
            _, _, o, g, xa, xb = past[i]
            if one:
                r1 += (o - g - xa) * xa
            else:
                r = o - g - (u0 * xa + v0 * xb)
                r1 += r * xa
                r2 += r * xb
                s12 += xa * xb
                s22 += xb * xb
            s11 += xa * xa
            k += 1
            i += 1
        if one:
            out[cycle] = (u0 + w_change_one(k, s11, r1), None)
        else:
            p, q = w_change(k, s11, s12, s22, r1, r2)
            out[cycle] = (u0 + p, v0 + q)
    return out


def shifts_of(recs):
    """{cycle: {step: x}}: A's shift at each 6-hourly step where A and the GFS curve both have a value (D136.4(a))."""
    out = defaultdict(dict)
    for r in recs:
        if r["n"] % 6 == 0 and r["A6"] is not None and r["G"] is not None:
            out[r["cycle"]][r["n"]] = r["A6"] - r["G"]
    return out


def add_fills(recs, which):
    """Adds the hourly blend under each named fill to every record: "L", "S", "W". Returns W's weights by
    (cycle, lead). Stops if a fill has a value where the straight line has none, or the reverse."""
    x = shifts_of(recs)
    weights = {}
    if "W" in which:
        by = defaultdict(list)
        for r in recs:
            need = E.steps_needed(r["n"])
            s = x.get(r["cycle"], {})
            if r["n"] % 6 and r["G"] is not None and all(q in s for q in need):
                by[r["n"]].append((r["cycle"], r["valid"], r["obs"], r["G"], s[need[0]],
                                   s[need[1]] if len(need) == 2 else None))
        weights = {(c, n): uv for n, rows in by.items() for c, uv in w_weights(n, rows).items()}
    for r in recs:
        s, n, k = x.get(r["cycle"], {}), r["n"], (r["cycle"], r["n"])
        line = None if r["G"] is None else E.shift_at(n, s)
        for m in which:
            if m == "L":
                v = line
            elif m == "S":
                v = None if r["G"] is None else s_shift(n, s)
            elif n % 6 == 0:
                v = line
            elif k in weights:
                need = E.steps_needed(n)
                u, w = weights[k]
                v = u * s[need[0]] + (w * s[need[1]] if len(need) == 2 else 0.0)
            else:
                v = None
            if (v is None) != (line is None) or (n % 6 == 0 and v != line):
                stop(f"fill {m} at {k} does not have the straight line's rows or steps")
            r[m] = None if v is None else r["G"] + v
    return weights


def add_b(recs):
    """D136.5(b), from the two saved curves and the observations: weight, 6-hourly and hourly values, under the keys
    "w_new", "B6_new", "B_shift_new" and "B_new"."""
    by, g, b6 = defaultdict(list), {(r["cycle"], r["n"]): r["G"] for r in recs if r["G"] is not None}, {}
    for r in recs:
        if r["n"] in E.STEPS and r["G"] is not None and r["F"] is not None:
            by[r["n"]].append((r["cycle"], r["valid"], r["obs"], r["G"], r["F"]))
    w = {(c, n): v for n, rows in by.items() for c, v in E.learned_weights(rows).items()}
    for n, rows in by.items():
        for c, _, _, gv, fv in rows:
            b6[(c, n)] = gv + w[(c, n)] * (fv - gv)
    hourly = E.hourly_blend(g, b6)
    for r in recs:
        k = (r["cycle"], r["n"])
        r["w_new"], r["B6_new"] = w.get(k), b6.get(k)
        r["B_shift_new"], r["B_new"] = hourly.get(k, (None, None))


# ------------------------------------------------------------------ the daily maximum (D98.10)

def day_rows(tz, recs, methods):
    """D98.10 (a) to (e) on the test year, without persistence: one row per local day whose cycle is a test cycle and
    whose last hour is valid by E.LIMIT. A method's maximum is None if any of its hours has no value."""
    fc = {(r["cycle"], r["n"]): r for r in recs}
    obs = {}
    for r in recs:
        if obs.setdefault(r["valid"], r["obs"]) != r["obs"]:
            stop(f"two observations for the valid time {r['valid']}")
    out, d = [], E.T0.date() - E.DAY
    while d <= E.T1.date():
        _, _, hours = s104.local_day(d, tz)
        c = s104.day_cycle(hours[0])
        if E.in_test(c) and hours[-1] <= E.LIMIT:
            leads = [int((h - c) / E.HOUR) for h in hours]
            if min(leads) < 4 or max(leads) > 33 or any(h not in obs for h in hours):
                stop(f"{d}: leads {leads[0]} to {leads[-1]}, or an hour not in the file")
            row = {"date": d, "cycle": c, "fold": E.fold_of(c), "obs": s106.observed_max(d, tz, obs)}
            for m in methods:
                v = [fc[(c, n)][m] if (c, n) in fc else None for n in leads]
                row[m] = None if any(q is None for q in v) else max(v)
            out.append(row)
        d += E.DAY
    return out


# ------------------------------------------------------------------ the intervals (D138.6)

def resampled_dates():
    """The 10,000 resamples of 365 date numbers, from a fresh generator each time."""
    first = np.random.default_rng(SEED).integers(0, N_DATES - BLOCK + 1, size=(N_RESAMPLES, N_BLOCKS))
    return (first[:, :, None] + np.arange(BLOCK)).reshape(N_RESAMPLES, -1)[:, :N_DATES]


def date_number(row):
    """An hourly or 6-hourly row belongs to its cycle's UTC date, a daily maximum to its local date."""
    d = (row["date"] if "date" in row else row["cycle"].date()) - DATE0
    if not 0 <= d.days < N_DATES:
        stop(f"a row outside the 365 dates: {row.get('date', row['cycle'])}")
    return d.days


def resampled_maes(rows, m, dates, idx):
    """The MAE of method m in each resample, over the resample's rows."""
    err = np.abs(np.array([r["obs"] - r[m] for r in rows]))
    total = np.bincount(dates, weights=err, minlength=N_DATES)
    count = np.bincount(dates, minlength=N_DATES)
    return total[idx].sum(axis=1) / count[idx].sum(axis=1)


def interval(sets, ref, ch):
    """Method ch against ref. sets: a list of row lists, one per airport; with more than one, the MAEs are the
    unweighted means over them, on the same dates (D89.6's headline). Returns the two MAEs, the difference (ref minus
    ch: above zero means ch is better), the percent margin, and the 95 % ends of both."""
    idx = resampled_dates()
    mr, mc = [], []
    for rows in sets:
        dates = np.array([date_number(r) for r in rows])
        mr.append(resampled_maes(rows, ref, dates, idx))
        mc.append(resampled_maes(rows, ch, dates, idx))
    r, c = np.mean(mr, axis=0), np.mean(mc, axis=0)
    pr = sum(E.mae_of(rows, ref) for rows in sets) / len(sets)
    pc = sum(E.mae_of(rows, ch) for rows in sets) / len(sets)
    lo, hi = np.percentile(r - c, [2.5, 97.5])
    mlo, mhi = np.percentile(100 * (1 - c / r), [2.5, 97.5])
    return {"n": sum(map(len, sets)), "ref_mae": pr, "ch_mae": pc, "diff_c": pr - pc, "diff_lo": float(lo),
            "diff_hi": float(hi), "margin_pct": 100 * (1 - pc / pr), "margin_lo": float(mlo), "margin_hi": float(mhi)}


INTERVAL_COLS = ["comparison", "set", "airport", "reference", "challenger", "n", "ref_mae", "ch_mae", "diff_c",
                 "diff_lo", "diff_hi", "margin_pct", "margin_lo", "margin_hi"]
HEADLINE = "headline of six (D89.6)"


def interval_row(label, where, airport, ref, ch, t):
    return [label, where, airport, ref, ch] + [s136.fmt(t[k]) for k in INTERVAL_COLS[5:]]


def interval_line(airport, ref, ch, t):
    return (f"  {airport}: n {t['n']}; {ref} {t['ref_mae']:.4f}, {ch} {t['ch_mae']:.4f}; difference {t['diff_c']:+.4f} C "
            f"[{t['diff_lo']:+.4f}, {t['diff_hi']:+.4f}]; margin {t['margin_pct']:+.3f} % "
            f"[{t['margin_lo']:+.3f}, {t['margin_hi']:+.3f}]")


# ------------------------------------------------------------------ reading, writing and refusing

def read_pred(path, sha, cols):
    """One prediction file as records, in file order. Its SHA-256 is checked before it is opened as a table."""
    got = s136.sha256_file(path)
    if got != sha:
        stop(f"{path} SHA-256 {got} is not the recorded {sha}")
    out = []
    with gzip.open(path, "rt", newline="") as f:
        for q in csv.DictReader(f):
            cycle, n = dt.datetime.fromisoformat(q["cycle_utc"][:-1]), int(q["lead"])
            r = {"cycle": cycle, "h": int(q["cycle_hour"]), "n": n, "fold": E.fold_of(cycle),
                 "valid": dt.datetime.fromisoformat(q["valid_utc"][:-1])}
            if r["valid"] != cycle + n * E.HOUR or r["valid"] > E.LIMIT or not E.in_test(cycle):
                stop(f"{path}: a row with cycle {cycle}, lead {n}")
            for k, c in cols.items():
                r[k] = float(q[c]) if q[c] != "" else None
            out.append(r)
    if len(out) != E.N_TEST_ROWS:
        stop(f"{path}: {len(out)} rows, not {E.N_TEST_ROWS}")
    return out


def refuse_existing(names):
    there = [n for n in names if (OUT / n).exists()]
    if there:
        stop(f"already there, never overwritten: {there}")


def chosen_fill():
    """--claim's condition: --dev's outputs exist with the SHA-256 in dev.meta.txt. Returns the fill they chose."""
    missing = [n for n in DEV_FILES if not (OUT / n).exists()]
    if missing:
        stop(f"--claim runs only after --dev; missing {missing}")
    meta = (OUT / "dev.meta.txt").read_text(encoding="ascii")
    for n in DEV_FILES[:3]:
        if f"{n} sha256 {s136.sha256_file(OUT / n)}\n" not in meta:
            stop(f"{n} does not have the SHA-256 in dev.meta.txt")
    lines = [x for x in (OUT / "dev_choice.txt").read_text(encoding="ascii").splitlines()
             if x.startswith("CHOSEN FILL: ")]
    fill = lines[0].split(": ")[1] if len(lines) == 1 else None
    if fill not in FILLS:
        stop("dev_choice.txt does not name one chosen fill")
    return fill


def write_all(files, meta_name, inputs, start, t):
    for name, data in files.items():
        s136.write_new(OUT / name, data)
    meta = [f"Session 142 {meta_name.split('.')[0]} (D138), {start}; python {sys.version.split()[0]}; numpy "
            f"{np.__version__}; run time {time.time() - t:.0f} s", f"script scripts/{SCRIPT.name} sha256 "
            f"{s136.sha256_file(SCRIPT)}", f"imported scripts/{STAGE_E} sha256 {STAGE_E_SHA256}"]
    meta += [f"imported scripts/{k} sha256 {v}" for k, v in E.IMPORTED.items()]
    meta += ["inputs:"] + [f"  {p} sha256 {h}" for p, h in inputs]
    meta += ["outputs:"] + [f"  data/processed/session142_stage_e/{k} sha256 {hashlib.sha256(v).hexdigest()}"
                            for k, v in files.items()]
    s136.write_new(OUT / meta_name, ("\n".join(meta) + "\n").encode("ascii"))


# ------------------------------------------------------------------ tables

CUTS = [("all", "all", lambda r: True)] + [("fold", f, (lambda f: lambda r: r["fold"] == f)(f)) for f in E.FOLD_LABELS]
LEAD_CUTS = [("hours", "6-hourly steps", lambda r: r["n"] % 6 == 0),
             ("hours", "between two steps, leads 7 to 47", lambda r: r["n"] % 6 != 0 and r["n"] > 6),
             ("hours", "leads 3 to 5", lambda r: r["n"] < 6),
             ("hours", "all hours that are not steps", lambda r: r["n"] % 6 != 0),
             ("leads", "3-24", lambda r: r["n"] <= 24), ("leads", "25-48", lambda r: r["n"] >= 25)]
SCORE_COLS = ["set", "airport", "cut", "level", "method", "n", "mae", "mean_error", "weight_mean", "weight_last"]


def score_rows(where, sets, methods, cuts):
    """methods: {record key: name in the file}."""
    out = []
    for a, rows in sets.items():
        for cut, level, f in cuts:
            sel = [r for r in rows if f(r)]
            for m, name in methods.items():
                e = [r["obs"] - r[m] for r in sel]
                out.append([where, a, cut, level, name, len(e), repr(s97.mae(e)) if e else "",
                            repr(s97.mean_error(e)) if e else "", "", ""])
    return out


def weight_rows(where, airport, by_lead):
    """by_lead: {(lead, name): weights in cycle order}."""
    return [[where, airport, "lead", n, name, len(v), "", "", repr(sum(v) / len(v)), repr(v[-1])]
            for (n, name), v in sorted(by_lead.items())]


def w_by_lead(weights):
    out = defaultdict(list)
    for (_, n), (u, v) in sorted(weights.items()):
        out[(n, "W: u, on the step before" if v is not None else "W: the one weight, on lead 6")].append(u)
        if v is not None:
            out[(n, "W: v, on the step after")].append(v)
    return out


def table_of(path, keys):
    with open(path, newline="") as f:
        return {tuple(r[k] for k in keys): r for r in csv.DictReader(f)}


# ------------------------------------------------------------------ Step 5: --dev

def same(recs, pairs, icao):
    """Every (recomputed key, saved key) pair equal at every row, None included; stops otherwise."""
    for new, old in pairs:
        bad = sum(r[new] != r[old] for r in recs)
        if bad:
            stop(f"GATE FAIL at {icao}: {new} differs from the saved {old} at {bad} rows")


def gate_scores(where, sets, methods, want):
    for a, rows in sets.items():
        for m, name in methods.items():
            q = want[(where, a, "all", name)]
            if len(rows) != int(q["n"]) or repr(E.mae_of(rows, m)) != q["mae"]:
                stop(f"GATE FAIL at {a}, {where}, {name}: n {len(rows)}, MAE {E.mae_of(rows, m)!r}, saved {q}")


def run_dev():
    t, start = time.time(), s136.now_utc()
    refuse_existing(DEV_FILES)
    recs = {a: read_pred(BIG / f"screen_pred_{a}.csv.gz", SCREEN_SHA256[a], SCREEN_COLS) for a in DEV}
    # the gate, before S or W is computed
    for a in DEV:
        add_b(recs[a])
        hourly = E.hourly_blend({(r["cycle"], r["n"]): r["G"] for r in recs[a] if r["G"] is not None},
                                {(r["cycle"], r["n"]): E.plain_average(r["G"], r["F"]) for r in recs[a]
                                 if r["n"] in E.STEPS and r["G"] is not None and r["F"] is not None})
        for r in recs[a]:
            r["A_shift_new"], r["A_new"] = hourly.get((r["cycle"], r["n"]), (None, None))
        same(recs[a], (("w_new", "w"), ("B6_new", "B6"), ("B_new", "B"), ("A_shift_new", "A_shift"),
                       ("A_new", "A")), a)
    hourly = {a: E.common(recs[a], ("raw", "G", "A", "B", "C")) for a in DEV}
    six = {a: E.common([r for r in recs[a] if r["n"] in E.STEPS], ("G", "F", "A6", "B6", "C6")) for a in DEV}
    n_h, n_s = sum(map(len, hourly.values())), sum(map(len, six.values()))
    if (n_h, n_s) != (N_HOURLY, N_SIX):
        stop(f"GATE FAIL: {n_h} hourly and {n_s} 6-hourly rows, not {N_HOURLY} and {N_SIX}")
    want = table_of(IN140 / "screen_scores.csv", ("set", "airport", "fold", "method"))
    days_a = {a: E.common(day_rows(TZ[a], recs[a], ("raw", "G", "A")), ("raw", "G", "A")) for a in DEV}
    gate_scores("hourly", hourly, {"A": "A", "B": "B"}, want)
    gate_scores("6-hourly", six, {"A6": "A", "B6": "B"}, want)
    gate_scores("daily", days_a, {"A": "A"}, want)
    L = [f"Session 142 --dev (D138.3), {start}", "BUILD-CHOICE SCORES ON SPENT DATA, never results (SPEC 2.5).", "",
         f"GATE: PASS at 6 of 6 airports. B's weights, 6-hourly and hourly values and the straight line equal the "
         f"saved ones at every row; the MAEs of A and B equal screen_scores.csv's on {n_h} hourly and {n_s} 6-hourly "
         f"rows, and A's on the daily maximum."]
    say(L[-1])

    # D138.3: the three fills
    weights = {a: add_fills(recs[a], FILLS) for a in DEV}
    for a in DEV:
        same(recs[a], (("L", "A"),), a)
        if any(r[m] is None for r in hourly[a] for m in FILLS):
            stop(f"{a}: a fill has no value on a row of the hourly set")
    ivals, left, choice = [], "L", []
    for ch in ("S", "W"):
        res = E.d89_6(hourly, left, ch, order=DEV)
        head = interval([hourly[a] for a in DEV], left, ch)
        ivals.append(interval_row("D89.6: the choice", "hourly", HEADLINE, left, ch, head))
        choice += ["", f"{ch} against {left}, hourly set (D89.6)"] + s136.d89_lines(res, left, ch)
        choice += [f"  headline interval: difference {head['diff_c']:+.4f} C [{head['diff_lo']:+.4f}, "
                   f"{head['diff_hi']:+.4f}]; margin {head['margin_pct']:+.3f} % [{head['margin_lo']:+.3f}, "
                   f"{head['margin_hi']:+.3f}]", "  per airport, with 95 % intervals:"]
        for a in DEV:
            iv = interval([hourly[a]], left, ch)
            ivals.append(interval_row("D89.6: the choice", "hourly", a, left, ch, iv))
            choice.append(interval_line(a, left, ch, iv))
        choice.append(f"  left after this comparison: {ch if res['pass'] else left}")
        left = ch if res["pass"] else left
    choice += ["", f"CHOSEN FILL: {left}"]

    # D138.3(e), descriptive
    days = {a: E.common(day_rows(TZ[a], recs[a], ("raw", "G") + FILLS), ("raw", "G") + FILLS) for a in DEV}
    names = {"raw": "raw_gfs", "G": "gfs_curve", "L": "L", "S": "S", "W": "W"}
    choice += ["", "DESCRIPTIVE, deciding nothing (D138.3(e)). MAE per airport: L, S, W"]
    for _, level, f in LEAD_CUTS:
        choice.append(f"  {level}: " + "; ".join(
            f"{a} " + ", ".join(f"{E.mae_of([r for r in hourly[a] if f(r)], m):.4f}" for m in FILLS) for a in DEV))
    for ch in ("S", "W"):
        choice.append(f"  daily maximum, {ch} against L:")
        for a in DEV:
            iv = interval([days[a]], "L", ch)
            ivals.append(interval_row("descriptive", "daily", a, "L", ch, iv))
            choice.append("  " + interval_line(a, "L", ch, iv))
    scores = score_rows("hourly", hourly, names, CUTS + LEAD_CUTS) + score_rows("daily", days, names, CUTS)
    for a in DEV:
        scores += weight_rows("weights_w", a, w_by_lead(weights[a]))
    files = {"dev_scores.csv": s136.csv_bytes(SCORE_COLS, scores),
             "dev_intervals.csv": s136.csv_bytes(INTERVAL_COLS, ivals),
             "dev_choice.txt": ("\n".join(L + choice) + "\n").encode("ascii")}
    write_all(files, "dev.meta.txt", [(f"../MLwx-stagee/screen_pred_{a}.csv.gz", SCREEN_SHA256[a]) for a in DEV]
              + [(f"data/processed/session140_stage_e/{n}", s136.sha256_file(IN140 / n)) for n in
                 ("screen_scores.csv",)], start, t)
    for x in choice:
        say(x)
    say(f"run time {time.time() - t:.0f} s")
    return 0


# ------------------------------------------------------------------ Step 6: --claim

def run_claim():
    t, start = time.time(), s136.now_utc()
    refuse_existing(CLAIM_FILES)
    fill = chosen_fill()
    recs = {a: read_pred(BIG / f"look_pred_{a}.csv.gz", LOOK_SHA256[a], LOOK_COLS) for a in CLAIM}
    # the gate, before B is computed or scored
    bar = table_of(IN141 / "look_bar.csv", ("icao", "verdict", "part"))
    saved = defaultdict(list)
    with open(IN141 / "look_days.csv", newline="") as f:
        for q in csv.DictReader(f):
            saved[q["icao"]].append((q["local_date"],) + tuple(float(q[c]) if q[c] else None for c in (
                "obs_max", "gfs_curve_max", "blend_max")))
    for a in CLAIM:
        g = {(r["cycle"], r["n"]): r["G"] for r in recs[a] if r["G"] is not None}
        a6 = {(r["cycle"], r["n"]): E.plain_average(r["G"], r["F"]) for r in recs[a]
              if r["n"] in E.STEPS and r["G"] is not None and r["F"] is not None}
        line = E.hourly_blend(g, a6)
        for r in recs[a]:
            k = (r["cycle"], r["n"])
            r["A6_new"] = a6.get(k)
            r["A_shift_new"], r["A_new"] = line.get(k, (None, None))
        same(recs[a], (("A6_new", "A6"), ("A_shift_new", "A_shift"), ("A_new", "A")), a)
        d = day_rows(TZ[a], recs[a], ("raw", "G", "A"))
        if [(str(q["date"]), q["obs"], q["G"], q["A"]) for q in d] != saved[a]:
            stop(f"GATE FAIL at {a}: the daily maxima are not look_days.csv's")
        for verdict, part, rows, m in (
                ("hourly", "gfs_curve", E.common(recs[a], ("raw", "G", "A")), "A"),
                ("daily", "gfs_curve", E.common(d, ("raw", "G", "A")), "A"),
                ("6-hourly", "aifs_curve", E.common(recs[a], ("F", "A6")), "A6")):
            q = bar[(a, verdict, part)]
            if len(rows) != int(q["n"]) or repr(E.mae_of(rows, m)) != q["blend_mae"]:
                stop(f"GATE FAIL at {a}, {verdict}: n {len(rows)}, MAE {E.mae_of(rows, m)!r}, saved {q}")
    L = [f"Session 142 --claim (D138.4, D138.5), {start}",
         "DESCRIBED ON SPENT DATA, never a claim (SPEC 2.5). F186's verdicts stand.", "",
         "GATE: PASS at 6 of 6 airports. The straight line equals the saved shift and blend at every row; the blend's n "
         "and MAE equal look_bar.csv's at 18 of 18 airport and verdict pairs; the daily maxima equal look_days.csv's."]
    say(L[-1])

    # D138.4: B against A
    keys = ("raw", "G", "A", "B")
    extra = (fill,) if fill != "L" else ()
    fill_w = {}
    for a in CLAIM:
        add_b(recs[a])
        for r in recs[a]:
            r["B6"], r["B"] = r["B6_new"], r["B_new"]
            if (r["B"] is None) != (r["A"] is None):
                stop(f"{a}: A and B do not have the same rows")
        if extra:
            fill_w[a] = add_fills(recs[a], ("L",) + extra)
            same(recs[a], (("L", "A"),), a)
    hourly = {a: E.common(recs[a], keys) for a in CLAIM}
    six = {a: E.common([r for r in recs[a] if r["n"] in E.STEPS], ("G", "F", "A6", "B6")) for a in CLAIM}
    days = {a: E.common(day_rows(TZ[a], recs[a], keys + extra), keys) for a in CLAIM}
    for a in CLAIM:
        n = tuple(int(bar[(a, v, p)]["n"]) for v, p in (("hourly", "gfs_curve"), ("daily", "gfs_curve"),
                                                       ("6-hourly", "aifs_curve")))
        if (len(hourly[a]), len(days[a]), len(six[a])) != n:
            stop(f"{a}: the rows are not those of F186's verdicts")
    ivals, S = [], []
    for where, sets, ref, ch in (("hourly", hourly, "A", "B"), ("daily", days, "A", "B"),
                                 ("6-hourly", six, "A6", "B6")):
        S += ["", f"B against A, {where} (D138.4(b)); above zero means B is better"]
        for a in CLAIM:
            iv = interval([sets[a]], ref, ch)
            ivals.append(interval_row("D138.4: B against A", where, a, "A", "B", iv))
            S.append(interval_line(a, "A", "B", iv))
    res = E.d89_6(hourly, "A", "B", order=CLAIM)
    head = interval([hourly[a] for a in CLAIM], "A", "B")
    ivals.append(interval_row("D138.4(c): D89.6", "hourly", HEADLINE, "A", "B", head))
    S += ["", "D138.4(c): D89.6 applied to B against A on the hourly rows"] + s136.d89_lines(res, "A", "B")
    S += [f"  headline interval: difference {head['diff_c']:+.4f} C [{head['diff_lo']:+.4f}, {head['diff_hi']:+.4f}]; "
          f"margin {head['margin_pct']:+.3f} % [{head['margin_lo']:+.3f}, {head['margin_hi']:+.3f}]",
          "RULE'S OUTCOME: " + ("B passes; the owner rules at the live blend's design" if res["pass"] else
                                "B fails; learned weights are dropped and the live blend uses A")]
    S += ["", "D138.5: the blend against the AIFS curve, 6-hourly steps; the verdicts stand at 4 of 6"]
    for a in CLAIM:
        iv = interval([six[a]], "F", "A6")
        ivals.append(interval_row("D138.5: the blend against the AIFS curve", "6-hourly", a, "aifs_curve", "blend", iv))
        S.append(interval_line(a, "aifs_curve", "blend", iv))
    names = {"raw": "raw_gfs", "G": "gfs_curve", "A": "A", "B": "B"}
    scores = []
    if extra:
        S += ["", f"D138.3(e): the chosen fill {fill} against L; a description that cannot undo the choice"]
        for where, sets in (("hourly", hourly), ("daily", days)):
            S.append(f"  {where}:")
            for a in CLAIM:
                iv = interval([sets[a]], "A", fill)
                ivals.append(interval_row("D138.3(e): the chosen fill", where, a, "L", fill, iv))
                S.append("  " + interval_line(a, "L", fill, iv))
        names[fill] = fill
    else:
        S += ["", "The chosen fill is L: S and W are not scored at the claim airports (D138.3(e))"]
    scores += score_rows("hourly", hourly, names, CUTS + LEAD_CUTS) + score_rows("daily", days, names, CUTS)
    scores += score_rows("6-hourly", six, {"G": "gfs_curve", "F": "aifs_curve", "A6": "A", "B6": "B"}, CUTS)
    S += ["", "B's weights by lead, mean over the year (last value)"]
    for a in CLAIM:
        by = defaultdict(list)
        for r in recs[a]:
            if r["w_new"] is not None:
                by[(r["n"], "B: w")].append(r["w_new"])
        scores += weight_rows("weights_b", a, by)
        S.append(f"  {a}: " + ", ".join(f"{n} h {sum(v) / len(v):.2f} ({v[-1]:.2f})" for (n, _), v in sorted(by.items())))
        if fill == "W":
            scores += weight_rows("weights_w", a, w_by_lead(fill_w[a]))
    files = {"claim_scores.csv": s136.csv_bytes(SCORE_COLS, scores),
             "claim_intervals.csv": s136.csv_bytes(INTERVAL_COLS, ivals),
             "claim_summary.txt": ("\n".join(L + S) + "\n").encode("ascii")}
    write_all(files, "claim.meta.txt", [(f"../MLwx-stagee/look_pred_{a}.csv.gz", LOOK_SHA256[a]) for a in CLAIM]
              + [(f"data/processed/session141_stage_e/{n}", s136.sha256_file(IN141 / n)) for n in
                 ("look_bar.csv", "look_days.csv")]
              + [(f"data/processed/session142_stage_e/{n}", s136.sha256_file(OUT / n)) for n in DEV_FILES], start, t)
    for x in S:
        say(x)
    say(f"run time {time.time() - t:.0f} s")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Two other hourly fills, and learned weights against the plain average (D138)")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dev", action="store_true", help="Step 5, the development airports, once")
    g.add_argument("--claim", action="store_true", help="Step 6, the claim airports, once, after --dev")
    args = ap.parse_args(argv)
    return run_dev() if args.dev else run_claim()


if __name__ == "__main__":
    sys.exit(main())
