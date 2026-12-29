#!/usr/bin/env python3
"""Session 143, Step 4: the stage E blend against NBS, the NBM grid, MAV and ECMWF IFS (DECISIONS D139.8).

Offline and descriptive only (D107.2): spent data, no formal test, no average over airports, nothing changes because
of it. Cycles 2025-08-01T00 to 2026-07-31T18. The blend (A) was chosen on these same airports and this same year.

  Airports and sources: IFS at the six development airports; NBS, the NBM grid and MAV at KDSM, KRNO and KSFO.
  Competitor values: the committed data/processed/session113/ files only, read by session 114's own loader, with its
  pairing, units, height treatment, NBS later runs and daily maximum definitions unchanged (D108). For the two grid
  sources both position sets are read: `iem`, the airport's own position (the main reading), and `gfs`, GFS's point.
  Forecasts: the blend and the GFS curve from ../MLwx-stagee/screen_pred_<ICAO>.csv.gz.

  Gate, first: with the GFS curve, session 114's pairing and the `gfs` position, n and the competitor's MAE for 2025-26
  equal the committed hourly_<source>.csv and dailymax_<source>.csv, before any row is left out for the blend. The
  rows then lost because the blend has no value are counted.

Session 114's and session 142's scripts are imported after a SHA-256 check, never edited. Session 114's SET (which
position to read) is changed at run time only, as session 132 did. Outputs, each written once, in
data/processed/session143_comparisons/: gate.csv, comparisons.csv, meta.txt.
"""

import os
import sys

sys.dont_write_bytecode = True
os.environ.setdefault("MLWX_LIBOMP_PATH_SET", "1")     # skip session 86's process restart (D93.3)

import argparse  # noqa: E402
import hashlib  # noqa: E402
import math  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCRIPT = Path(__file__).resolve()
IMPORTED = {
    "session114_comparisons.py": "5ff60d328b2a0489de4173c989a5a9a8472b6bdb5ce6cc4c70d7bd543b2ddc52",
    "session142_fill_and_weights.py": "6990ae8695bfe54e4196965a57f8f5ef0376b960cf53a5226d6dace264c721dd",
}
for _name, _want in IMPORTED.items():
    if hashlib.sha256((HERE / _name).read_bytes()).hexdigest() != _want:
        raise SystemExit(f"STOP: scripts/{_name} is not the recorded version")
sys.path.insert(0, str(HERE))
import session114_comparisons as s114  # noqa: E402
import session142_fill_and_weights as M  # noqa: E402

E, s97, s112, s136 = M.E, M.s97, s114.s112, M.s136
say, stop = M.say, M.stop

OUT = ROOT / "data" / "processed" / "session143_comparisons"
S114_DIR = ROOT / "data" / "processed" / "session114_comparisons"
FILES = ("gate.csv", "comparisons.csv", "meta.txt")
YEAR = "2025-26"
US3 = ("KDSM", "KRNO", "KSFO")
PLAN = {"ifs": M.DEV, "nbs": US3, "nbm": US3, "mav": US3}
GRID = ("ifs", "nbm")                          # sources read at a position; NBS and MAV are station forecasts
OUTPUTS = ("hourly", "daily max")
GATE_COLS = ["source", "airport", "output", "position", "n", "committed_n", "competitor_mae", "committed_mae",
             "no_blend", "equal"]
COLS = ["source", "airport", "output", "position", "main_reading", "n", "mae_blend", "mae_gfs_curve", "mae_competitor",
        "mean_error_blend", "mean_error_gfs_curve", "mean_error_competitor", "margin_pct", "margin_lo", "margin_hi",
        "diff_c", "diff_lo", "diff_hi"]


def committed(src, output, icao):
    """(n, competitor MAE) of session 114's committed table for 2025-26."""
    name = ("hourly_" if output == "hourly" else "dailymax_") + src + ".csv"
    q = M.table_of(S114_DIR / name, ("icao", "test_year", "forecast"))[(icao, YEAR, "comp")]
    return int(q["n"]), q["mae"]


def mine(icao, ours):
    """{(cycle hour number, lead): (GFS curve, blend)} from the prediction file, checked equal to session 112's curve
    at every scored row of 2025-26, so that session 114's frame holds these same forecasts."""
    recs = M.read_pred(M.BIG / f"screen_pred_{icao}.csv.gz", M.SCREEN_SHA256[icao], M.SCREEN_COLS)
    by = {(s114.h_of(r["cycle"]), r["n"]): (r["G"], r["A"]) for r in recs}
    A = ours.A
    ix = [i for i in np.nonzero(ours.S)[0] if s114.TEST_YEAR[A["period"][i]] == YEAR]
    bad = sum(by.get((int(A["cycle"][i]), int(A["lead"][i])), (None,))[0] != A["curve"][i] for i in ix)
    if bad or not ix:
        stop(f"{icao}: the GFS curve differs from session 112's at {bad} of {len(ix)} scored rows")
    return by, ix


def hourly_rows(src, ours, comp, by, ix):
    """Every scored row of 2025-26 with a competitor value, as session 114 pairs them; A is None where no blend."""
    val, _, _ = s114.pair_hourly(src, ours, comp)
    A = ours.A
    out = []
    for i in ix:
        if math.isfinite(val[i]):
            g, a = by[(int(A["cycle"][i]), int(A["lead"][i]))]
            out.append({"cycle": s114.dt_of(int(A["cycle"][i])), "obs": float(A["obs"][i]), "comp": float(val[i]),
                        "G": g, "A": a})
    return out


def daily_rows(src, ours, comp, by, txn):
    """D98.10's days of 2025-26 that session 114 pairs (for NBS, only versions whose TXN window was found)."""
    out = []
    for r in s114.daily_records(src, ours, comp, "scored"):
        if s114.TEST_YEAR[r["period"]] != YEAR or not s114.is_paired_day(r):
            continue
        if src == "nbs" and txn.get(r["version"], {}).get("status") != "definition found":
            continue
        c = s114.h_of(r["cycle"])
        v = [by.get((c, h - c), (None, None)) for h in s114.day_hours(ours, r["date"])]
        top = [None if any(x[k] is None for x in v) else max(x[k] for x in v) for k in (0, 1)]
        if top[0] != r["curve"]:
            stop(f"{ours.ic} {r['date']}: the GFS curve's maximum differs from session 114's")
        out.append({"date": r["date"], "obs": float(r["obs_max"]), "comp": float(r["comp"]), "G": top[0], "A": top[1]})
    return out


def one_airport(icao):
    """Gate rows and result rows of one airport, every source."""
    ours = s114.Ours(icao)
    by, ix = mine(icao, ours)
    gates, rows_out = [], []
    for src, airports in PLAN.items():
        if icao not in airports:
            continue
        txn = s114.txn_status() if src == "nbs" else None
        for pos in (("gfs", "iem") if src in GRID else ("station",)):
            if src in GRID:
                s114.SET = dict(s114.SET, **{icao: pos})
            comp = s114.Comp(src, icao)
            if not comp.hv:
                stop(f"{src} {icao}: no value at the position set {pos}")
            for output in OUTPUTS:
                rows = (hourly_rows(src, ours, comp, by, ix) if output == "hourly" else
                        daily_rows(src, ours, comp, by, txn))
                e = np.array([r["obs"] - r["comp"] for r in rows])
                n, mae, lost = len(rows), repr(float(s112.metrics(e)["mae"])), sum(r["A"] is None for r in rows)
                if pos != "iem":                       # the committed tables are at GFS's point, or a station forecast
                    want = committed(src, output, icao)
                    gates.append([src, icao, output, pos, n, want[0], mae, want[1], lost,
                                  "true" if (n, mae) == want else "false"])
                kept = [r for r in rows if r["A"] is not None]
                err = {m: [r["obs"] - r[m] for r in kept] for m in ("A", "G", "comp")}
                iv = M.interval([kept], "comp", "A")
                rows_out.append([src, icao, output, pos, "true" if pos != "gfs" else "false", len(kept)]
                                + [repr(f(err[m])) for f in (s97.mae, s97.mean_error) for m in ("A", "G", "comp")]
                                + [repr(iv[k]) for k in COLS[12:]])
    return gates, rows_out


def main(argv=None):
    argparse.ArgumentParser(description=__doc__.split("\n")[0]).parse_args(argv)
    t, start = time.time(), s136.now_utc()
    there = [n for n in FILES if (OUT / n).exists()]
    if there:
        stop(f"already there, never overwritten: {there}")
    with ProcessPoolExecutor(6) as ex:
        res = list(ex.map(one_airport, M.DEV))
    order = {s: i for i, s in enumerate(PLAN)}
    key = lambda r: (order[r[0]], M.DEV.index(r[1]), OUTPUTS.index(r[2]), r[3] == "gfs")  # noqa: E731
    gates = sorted((g for q, _ in res for g in q), key=key)
    rows = sorted((r for _, q in res for r in q), key=key)
    bad = [g for g in gates if g[-1] != "true"]
    say(f"GATE: {'FAIL' if bad else 'PASS'}: n and the competitor's MAE equal session 114's committed 2025-26 rows at "
        f"{len(gates) - len(bad)} of {len(gates)} source, airport and output triples; rows then left out because the blend "
        f"has no value: {sum(g[8] for g in gates)}")
    if bad:
        for g in bad:
            say("  " + str(g))
        stop("the gate failed; nothing is written")
    files = {"gate.csv": s136.csv_bytes(GATE_COLS, gates), "comparisons.csv": s136.csv_bytes(COLS, rows)}
    s113 = []
    for src, airports in PLAN.items():
        for a in airports:
            name = f"{src}_{a}.csv.gz"
            s113.append(f"  data/processed/session113/{name} sha256 {s136.sha256_file(s114.S113 / name)}")
    meta = [f"Session 143 comparisons (D139.8), {start}; descriptive, spent data; {s114.versions_text()}",
            f"script scripts/{SCRIPT.name} sha256 {s136.sha256_file(SCRIPT)}"]
    meta += [f"imported scripts/{k} sha256 {v}" for k, v in IMPORTED.items()] + ["inputs:"] + s113
    meta += [f"  ../MLwx-stagee/screen_pred_{a}.csv.gz sha256 {h}" for a, h in M.SCREEN_SHA256.items()]
    meta += ["  ../MLwx-stagec/analysis112/ (session 112's rows and observations, SHA-256 checked by its loader)", "outputs:"]
    meta += [f"  data/processed/session143_comparisons/{k} sha256 {hashlib.sha256(v).hexdigest()}" for k, v in files.items()]
    files["meta.txt"] = ("\n".join(meta) + "\n").encode("ascii")
    for name, data in files.items():
        s136.write_new(OUT / name, data)
    say("DESCRIPTIVE, spent data. source airport output position: n; MAE blend, GFS curve, competitor; mean errors; margin")
    for r in rows:
        v = [float(x) for x in r[6:15]]
        say(f"  {r[0]} {r[1]} {r[2]} {r[3]}: {r[5]}; {v[0]:.3f}, {v[1]:.3f}, {v[2]:.3f}; {v[3]:+.2f}, {v[4]:+.2f}, "
            f"{v[5]:+.2f}; {v[6]:+.1f} % [{v[7]:+.1f}, {v[8]:+.1f}]")
    say(f"run time {time.time() - t:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
