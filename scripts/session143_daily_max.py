#!/usr/bin/env python3
"""Session 143, Step 3: does the blend's daily maximum get a running correction? (DECISIONS D139.7)

Offline: no network call, and no model is fitted. Every score here is on spent data: a build choice, never a result
(SPEC 2.5). No verdict of F186 changes. Run once; every output file is written once.

M is the blend's daily maximum read off its hourly curve (D98.10). The corrected maximum is M plus b. After each new
error e (observed maximum minus M), b = (1 - 0.02) b + 0.02 e. One tracker per airport, b = 0 at 2025-08-01, in
ascending local date. A forecast from cycle c uses only the errors of days whose last hour is valid before c.

  1. Gate, before any new score. The blend is rebuilt from the saved curves. At the six development airports its daily
     maximum's n and MAE equal screen_scores.csv's; at the six claim airports n, MAE and every day's maximum equal
     look_bar.csv's and look_days.csv's.
  2. The choice, D139.7(a): adopted only if, over the 12 airports, the mean MAE is more than 1 % lower, the MAE is
     lower at 8 or more airports, and the fold MAE is lower in at least 2 of 3 folds.
  3. Outputs in data/processed/session143_daily_max/: scores.csv, intervals.csv, days.csv, choice.txt, meta.txt.

It reads the twelve prediction files in ../MLwx-stagee/ (each checked by session 142's SHA-256 constants) and committed
files. Session 142's script is imported, never edited.
"""

import os
import sys

sys.dont_write_bytecode = True
os.environ.setdefault("MLWX_LIBOMP_PATH_SET", "1")     # skip session 86's process restart (D93.3)

import argparse  # noqa: E402
import csv  # noqa: E402
import hashlib  # noqa: E402
import time  # noqa: E402
from collections import defaultdict  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCRIPT = Path(__file__).resolve()
S142 = "session142_fill_and_weights.py"
S142_SHA256 = "6990ae8695bfe54e4196965a57f8f5ef0376b960cf53a5226d6dace264c721dd"      # F187.9
if hashlib.sha256((HERE / S142).read_bytes()).hexdigest() != S142_SHA256:
    raise SystemExit(f"STOP: scripts/{S142} is not the recorded version (F187.9)")
sys.path.insert(0, str(HERE))
import session142_fill_and_weights as M  # noqa: E402  (it checks session 140's script and what that imports)

E, s97, s104, s136 = M.E, M.s97, M.s104, M.s136
say, stop = M.say, M.stop

OUT = ROOT / "data" / "processed" / "session143_daily_max"
FILES = ("scores.csv", "intervals.csv", "days.csv", "choice.txt", "meta.txt")
DEV, CLAIM = M.DEV, M.CLAIM
ALL12 = DEV + CLAIM
W = 0.02                                 # D139.7, D99.5
MIN_CUT, MIN_AIRPORTS, MIN_FOLDS = 0.01, 8, 2      # D139.7(a)
KEYS = ("raw", "G", "A")                 # the common days of F185 and F186: observed maximum and these three


# ------------------------------------------------------------------ the correction (D139.7)

def corrected_days(days):
    """days: dicts with date, cycle, last (the day's last valid hour), obs (or None) and A (M, or None), in any order.
    Adds to each day b (the tracker when its forecast is made), M2 (M plus b), used (the errors behind b) and latest (the
    last hour of the newest day used). Returns the days whose newest error is not from before their cycle: it must be 0."""
    days = sorted(days, key=lambda r: r["date"])
    if any(not p["cycle"] < q["cycle"] or not p["last"] < q["last"] for p, q in zip(days, days[1:])):
        stop("the days are not in ascending order")
    b, used, latest, i = 0.0, 0, None, 0
    for r in days:
        while i < len(days) and days[i]["last"] < r["cycle"]:
            p = days[i]
            i += 1
            if p["obs"] is None or p["A"] is None:
                continue                                    # a missing day is skipped, never filled (D99.5)
            b = (1 - W) * b + W * (p["obs"] - p["A"])
            used += 1
            latest = p["last"]
        r["b"], r["used"], r["latest"] = b, used, latest
        r["M2"] = None if r["A"] is None else r["A"] + b
    return sum(r["latest"] is not None and not r["latest"] < r["cycle"] for r in days)


def rule(sets, order, need):
    """D139.7(a) on {airport: days}: session 140's D89.6 arithmetic, with `need` airports in place of 4."""
    t = E.d89_6(sets, "A", "M2", order=order)
    t["parts"] = (t["red"] > MIN_CUT, t["airports"] >= need, t["folds"] >= MIN_FOLDS)
    t["pass"] = all(t["parts"])
    return t


def rule_lines(t, order, need):
    parts = [("no", "yes")[p] for p in t["parts"]]
    L = [f"  (a) mean MAE of {len(order)} airports: read-off {t['inc']!r}, corrected {t['ch']!r}; {100 * t['red']:+.4f} % lower "
         f"-> {parts[0]} (needs more than 1 %)",
         f"  (b) airports where the corrected MAE is lower: {t['airports']} of {len(order)} -> {parts[1]} (needs {need})"]
    L += [f"      {a}: {i:.4f}, {c:.4f}, {'lower' if c < i else 'not lower'}" for a, (i, c) in t["per"].items()]
    L.append(f"  (c) folds where it is lower: {t['folds']} of 3 -> {parts[2]} (needs {MIN_FOLDS})")
    return L + [f"      {f}: {i:.4f}, {c:.4f}, {'lower' if c < i else 'not lower'}" for f, (i, c) in t["fold_mae"].items()]


# ------------------------------------------------------------------ one airport: read, rebuild, gate, correct

def airport_days(a):
    """The airport's local days with the rebuilt blend's maximum, gated against the committed files."""
    dev = a in DEV
    path = M.BIG / f"{'screen' if dev else 'look'}_pred_{a}.csv.gz"
    recs = M.read_pred(path, (M.SCREEN_SHA256 if dev else M.LOOK_SHA256)[a], M.SCREEN_COLS if dev else M.LOOK_COLS)
    g = {(r["cycle"], r["n"]): r["G"] for r in recs if r["G"] is not None}
    a6 = {(r["cycle"], r["n"]): E.plain_average(r["G"], r["F"]) for r in recs
          if r["n"] in E.STEPS and r["G"] is not None and r["F"] is not None}
    line = E.hourly_blend(g, a6)
    for r in recs:
        r["A_new"] = line.get((r["cycle"], r["n"]), (None, None))[1]
    M.same(recs, (("A_new", "A"),), a)
    days = M.day_rows(M.TZ[a], recs, KEYS)
    rows = E.common(days, KEYS)
    n, mae = len(rows), repr(E.mae_of(rows, "A"))
    if dev:
        q = M.table_of(M.IN140 / "screen_scores.csv", ("set", "airport", "fold", "method"))[("daily", a, "all", "A")]
        want = (int(q["n"]), q["mae"])
    else:
        q = M.table_of(M.IN141 / "look_bar.csv", ("icao", "verdict", "part"))[(a, "daily", "gfs_curve")]
        want = (int(q["n"]), q["blend_mae"])
        with open(M.IN141 / "look_days.csv", newline="") as f:
            saved = [(x["local_date"],) + tuple(float(x[c]) if x[c] else None for c in ("obs_max", "blend_max"))
                     for x in csv.DictReader(f) if x["icao"] == a]
        if [(str(r["date"]), r["obs"], r["A"]) for r in days] != saved:
            stop(f"GATE FAIL at {a}: the daily maxima are not look_days.csv's")
    if (n, mae) != want:
        stop(f"GATE FAIL at {a}: n {n}, MAE {mae}, committed {want}")
    for r in days:
        r["last"] = s104.local_day(r["date"], M.TZ[a])[2][-1]
    return a, days


# ------------------------------------------------------------------ the run

SCORE_COLS = ["airport", "group", "fold", "n", "mae_read_off", "mae_corrected", "mean_error_read_off", "mean_error_corrected"]
DAY_COLS = ["airport", "local_date", "cycle_utc", "fold", "read_off", "b", "errors_used", "corrected", "observed", "scored"]


def main(argv=None):
    argparse.ArgumentParser(description=__doc__.split("\n")[0]).parse_args(argv)
    t, start = time.time(), s136.now_utc()
    there = [n for n in FILES if (OUT / n).exists()]
    if there:
        stop(f"already there, never overwritten: {there}")
    with ProcessPoolExecutor(6) as ex:                      # the gate runs at every airport before any new score
        days = dict(ex.map(airport_days, ALL12))
    L = [f"Session 143, the blend's daily maximum (D139.7), {start}",
         "A BUILD CHOICE ON SPENT DATA, never a result (SPEC 2.5). F186's verdicts stand.", "",
         "GATE: PASS at 12 of 12 airports. The rebuilt blend equals the saved one at every row; its daily maximum's n and "
         "MAE equal screen_scores.csv's (6) and look_bar.csv's (6), and every day's maximum equals look_days.csv's."]
    say(L[-1])
    late = {a: corrected_days(days[a]) for a in ALL12}
    if any(late.values()):
        stop(f"errors used from a day whose last hour is not before the cycle: {late}")
    sets = {a: E.common(days[a], KEYS) for a in ALL12}
    t12 = rule(sets, ALL12, MIN_AIRPORTS)
    head = M.interval([sets[a] for a in ALL12], "A", "M2")
    S = [f"Days whose b uses an error from a day whose last hour is not before the cycle: {sum(late.values())}.", "",
         "THE RULE (D139.7(a)), 12 airports; MAE of the daily maximum, degrees C: read-off, then corrected"]
    S += rule_lines(t12, ALL12, MIN_AIRPORTS)
    S += [f"  interval of the headline, deciding nothing: {head['diff_c']:+.4f} C [{head['diff_lo']:+.4f}, "
          f"{head['diff_hi']:+.4f}]; {head['margin_pct']:+.3f} % [{head['margin_lo']:+.3f}, {head['margin_hi']:+.3f}]", "",
          "OUTCOME: " + ("ADOPTED: live daily maxima are the read-off plus b" if t12["pass"] else
                         "NOT ADOPTED: live daily maxima are the read-off"), "",
          "DESCRIPTIVE, deciding nothing: the same three figures for each group of six"]
    ivals = [M.interval_row("D139.7: the rule", "daily", "headline of twelve", "read_off", "corrected", head)]
    for name, order in (("six development airports", DEV), ("six claim airports", CLAIM)):
        q = rule(sets, order, 4)
        S.append(f"  {name}: mean MAE {100 * q['red']:+.4f} % lower ({q['inc']:.4f} to {q['ch']:.4f}); lower at "
                 f"{q['airports']} of 6 airports; lower in {q['folds']} of 3 folds")
    S += ["", "PER AIRPORT: n; mean error (observed minus forecast) read-off, corrected; margin with its 95 % interval; "
              "b at the last day"]
    scores, day_out = [], []
    for a in ALL12:
        rows, grp = sets[a], "development" if a in DEV else "claim"
        for fold in ("all",) + E.FOLD_LABELS:
            sel = [r for r in rows if fold in ("all", r["fold"])]
            e = {m: [r["obs"] - r[m] for r in sel] for m in ("A", "M2")}
            scores.append([a, grp, fold, len(sel)] + [repr(f(e[m])) for f in (s97.mae, s97.mean_error) for m in ("A", "M2")])
        iv = M.interval([rows], "A", "M2")
        ivals.append(M.interval_row("descriptive", "daily", a, "read_off", "corrected", iv))
        me = [s97.mean_error([r["obs"] - r[m] for r in rows]) for m in ("A", "M2")]
        S.append(f"  {a}: {len(rows)}; {me[0]:+.3f}, {me[1]:+.3f}; {iv['margin_pct']:+.2f} % [{iv['margin_lo']:+.2f}, "
                 f"{iv['margin_hi']:+.2f}]; {days[a][-1]['b']:+.3f}")
        ids = {id(r) for r in rows}
        day_out += [[a, str(r["date"]), s136.iso(r["cycle"]), r["fold"], s136.fmt(r["A"]), repr(r["b"]), r["used"],
                     s136.fmt(r["M2"]), s136.fmt(r["obs"]), s136.fmt(id(r) in ids)] for r in days[a]]
    files = {"scores.csv": s136.csv_bytes(SCORE_COLS, scores), "intervals.csv": s136.csv_bytes(M.INTERVAL_COLS, ivals),
             "days.csv": s136.csv_bytes(DAY_COLS, day_out), "choice.txt": ("\n".join(L + S) + "\n").encode("ascii")}
    meta = [f"Session 143 daily maximum (D139.7), {start}; python {sys.version.split()[0]}; numpy {np.__version__}",
            f"script scripts/{SCRIPT.name} sha256 {s136.sha256_file(SCRIPT)}", f"imported scripts/{S142} sha256 {S142_SHA256}",
            f"imported scripts/{M.STAGE_E} sha256 {M.STAGE_E_SHA256}", "inputs:"]
    meta += [f"  ../MLwx-stagee/screen_pred_{a}.csv.gz sha256 {h}" for a, h in M.SCREEN_SHA256.items()]
    meta += [f"  ../MLwx-stagee/look_pred_{a}.csv.gz sha256 {h}" for a, h in M.LOOK_SHA256.items()]
    meta += [f"  {p.relative_to(ROOT)} sha256 {s136.sha256_file(p)}" for p in
             (M.IN140 / "screen_scores.csv", M.IN141 / "look_bar.csv", M.IN141 / "look_days.csv")]
    meta += ["outputs:"] + [f"  data/processed/session143_daily_max/{k} sha256 {hashlib.sha256(v).hexdigest()}"
                            for k, v in files.items()]
    files["meta.txt"] = ("\n".join(meta) + "\n").encode("ascii")
    for name, data in files.items():
        s136.write_new(OUT / name, data)
    for x in S:
        say(x)
    say(f"run time {time.time() - t:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
