#!/usr/bin/env python3
"""Session 140: stage E's lock (DECISIONS D136.9 to D136.12): the claim tables' builder and the look, on the method
session 140's screen chose (A, the plain average of the two corrected curves).

Offline: no network call. The look is run once, in session 141. Nothing here is tuned or chosen.

  --build-check         D136.12(a). Rebuilds session 136's six development tables from the first pull, and EGLC's
                        from the second pull; each must equal session 136's file byte for byte. Writes nothing.
  --gate                D136.12(b). The look's whole path at the six development airports (spent data: build-choice
                        figures, never results). The blend's hourly and 6-hourly MAEs must equal the screen's
                        exactly, and EXPECTED must follow D136.11's rule. Writes gate_* once; if they are there, it
                        checks that the same bytes come out and writes nothing.
  --hash-claim-inputs   D136.12(c), session 140 Step 8. Writes claim_inputs.csv once. Files are read as bytes only.
  --guard-check         D136.12(e). Shows every refusal on made-up files. Opens no claim file.
  --build-claim --confirm-build 141
                        SESSION 141 ONLY. The six claim airports' AIFS tables. Prints counts only for rows valid on
                        or after 2025-08-01.
  --pipeline-check      SESSION 141 ONLY. D132.9(c) on the claim tables: rows valid before 2025-08-01 only.
  --look --confirm-look 141
                        SESSION 141 ONLY. The look, run once (D136.10).

The core (scripts/session140_stage_e.py) is imported after a check of its SHA-256. Its guard for the development
airports stays; this script has its own guard for the six claim airports.
"""

import os
import sys

sys.dont_write_bytecode = True
os.environ.setdefault("MLWX_LIBOMP_PATH_SET", "1")

import argparse  # noqa: E402
import csv  # noqa: E402
import datetime as dt  # noqa: E402
import hashlib  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCRIPT = Path(__file__).resolve()
CORE = HERE / "session140_stage_e.py"
CORE_SHA256 = "51f0a6c50e1f4bd2abcfdf77a44d98462c3992a6cebc4a183ce69b3d997b57dc"
if hashlib.sha256(CORE.read_bytes()).hexdigest() != CORE_SHA256:
    raise SystemExit("STOP: scripts/session140_stage_e.py is not the recorded core script")
sys.path.insert(0, str(HERE))
import session140_stage_e as E  # noqa: E402

s136, s137 = E.s136, E.s137
s135 = s136.s135
say, iso, fmt, sha256_file = s136.say, s136.iso, s136.fmt, s136.sha256_file
Refusal, GuardError = s137.Refusal, s136.GuardError

# ------------------------------------------------------------------ what the screen fixed (F185)

CHOSEN = "A"                    # D136.7: the plain average
DAILY_IN_CLAIM = True           # D136.8
EXPECTED = {"hourly": 6, "daily": 6, "6-hourly": 4}   # D136.11: the least number of claim airports expected to pass
SCREEN_SCORES_SHA256 = "f79c5e046b8714365336e2a3e528ddb7ce0097eee6a4154d384d1730678f082c"
CLAIM_INPUTS_SHA256 = "208b7875f11c23e70e51d3900ae667aa85880d87a83ab6bb8d26e0c4995f5289"    # claim_inputs.csv, Step 8

CLAIM = ("EHAM", "KMIA", "KSEA", "OEJN", "WSSS", "SAEZ")     # D134.5, D136.10
CONFIRM = "141"
PULL1 = s136.PULL                                    # ../MLwx-aifs-pull
PULL2 = ROOT.parent / "MLwx-aifs-pull2"              # read only (D136.2)
GFS_TABLES = ROOT.parent / "MLwx-live-build" / "tables"
PROCESSED = ROOT / "data" / "processed"
AIRPORTS_CSV = PROCESSED / "session90_airports.csv"
POINTS_CSV = PROCESSED / "session91_pull_airports.csv"
NEW_TABLES_CSV = PROCESSED / "session111_new_tables.csv"
OUT = E.OUT
RECORD = OUT / "claim_inputs.csv"
OUT141 = PROCESSED / "session141_stage_e"
BIG = E.BIG
FROZEN_TEST = ROOT / "tests" / "test_frozen_scripts.py"
N_DAYS, N_INPUTS = 521, 3701                         # D136.2, session 140 Step 8
OBS_PIECES = ("2021-03-24_2021-12-31", "2022-01-01_2022-12-31", "2023-01-01_2023-12-31", "2024-01-01_2024-12-31",
              "2025-01-01_2025-12-31", "2026-01-01_2026-07-31")
VERDICTS = ("hourly", "daily", "6-hourly")
WINDOW = "2025-08-01 to 2026-07-31"


def guard_claim(icao):
    if icao not in CLAIM:
        raise GuardError(f"{icao} is not one of stage E's six claim airports (D134.5)")
    return icao


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


# ------------------------------------------------------------------ the bar (D136.10), on E.compute's records

def part(icao, verdict, name, rows, blend, other):
    """One part: the blend's MAE strictly below the other's on the same rows. A tie fails; no rows fails."""
    m, o = E.mae_of(rows, blend), E.mae_of(rows, other)
    pct, diff = s137.margin(m, o) if rows and o else (None, None)
    return {"icao": icao, "verdict": verdict, "part": name, "n": len(rows), "blend_mae": m, "other_mae": o,
            "margin_pct": pct, "diff_c": diff, "pass": s137.half_pass(m, o)}


def three_parts(icao, verdict, rows, x):
    """D136.10 (a) and (b): raw GFS and the GFS curve on the common rows, persistence on those where it has a value."""
    both = E.common(rows, ("raw", "G", x))
    return [part(icao, verdict, "raw_gfs", both, x, "raw"), part(icao, verdict, "gfs_curve", both, x, "G"),
            part(icao, verdict, "persistence", [r for r in both if r["pers"] is not None], x, "pers")]


def bar(res, x=CHOSEN, daily_in_claim=DAILY_IN_CLAIM):
    """Every part of every verdict at one airport. With daily_in_claim false there is no daily verdict."""
    ic = res["icao"]
    out = three_parts(ic, "hourly", res["recs"], x)
    if daily_in_claim:
        out += three_parts(ic, "daily", res["days"], x)
    steps = E.common([r for r in res["recs"] if r["n"] in E.STEPS], (x + "6", "F"))
    return out + [part(ic, "6-hourly", "aifs_curve", steps, x + "6", "F")]


def verdicts_of(parts):
    """{verdict: {icao: PASS or FAIL}}; PASS needs every part."""
    out = defaultdict(dict)
    for p in parts:
        out[p["verdict"]][p["icao"]] = out[p["verdict"]].get(p["icao"], True) and p["pass"]
    return {v: {ic: "PASS" if ok else "FAIL" for ic, ok in d.items()} for v, d in out.items()}


def expectation(n_dev_pass):
    """D136.11: 6 of 6 if the verdict passes at 6 of 6 development airports, otherwise at least 4 of 6."""
    return 6 if n_dev_pass == 6 else 4


def expected_from(verdicts):
    return {v: expectation(sum(x == "PASS" for x in d.values())) for v, d in verdicts.items()}


def expect_text(n):
    return "6 of 6" if n == 6 else f"at least {n} of 6"


def claim_lines(parts, kind="new", expected=None):
    """D136.10(d): per verdict, the smallest margin first, then the claim's sentence, then the expectation."""
    L, vs = [], verdicts_of(parts)
    for v in VERDICTS:
        if v not in vs:
            continue
        mine = [p for p in parts if p["verdict"] == v]
        ranked = sorted((p for p in mine if p["margin_pct"] is not None), key=lambda p: p["margin_pct"])
        if ranked:
            p = ranked[0]
            L.append(f"{v}: smallest of the {len(mine)} margins: {p['icao']} against {p['part']}, "
                     f"{p['margin_pct']:+.3f} % ({p['diff_c']:+.4f} C)")
        L += [f"{v}: {p['icao']} against {p['part']}: no rows, so it fails" for p in mine if p["n"] == 0]
        n = sum(x == "PASS" for x in vs[v].values())
        if v == "6-hourly":
            L.append(f"it beats the corrected AIFS curve at {n} of 6, at 6-hourly steps")
        else:
            what = "hourly curve" if v == "hourly" else "daily maximum"
            L.append(f"the blend beats raw GFS, persistence and the corrected GFS curve at {n} of 6 {kind} airports, "
                     f"{what}, {WINDOW}")
        if expected is not None:
            L.append(f"{v}: expected {expect_text(expected[v])}: {'met' if n >= expected[v] else 'NOT met'}")
    return L


def bar_lines(parts):
    L, vs = [], verdicts_of(parts)
    for v in VERDICTS:
        for ic, x in vs.get(v, {}).items():
            bits = [f"{p['part']} n {p['n']}, no rows" if p["n"] == 0 else
                    f"{p['part']} n {p['n']}, {p['blend_mae']:.4f} against {p['other_mae']:.4f}, "
                    f"{p['margin_pct']:+.3f} % ({p['diff_c']:+.4f} C) {'pass' if p['pass'] else 'FAIL'}"
                    for p in parts if p["icao"] == ic and p["verdict"] == v]
            L.append(f"  {v} {ic} {x}: " + "; ".join(bits))
    return L


# ------------------------------------------------------------------ descriptive figures (D136.10(e))

def descriptive(res, x=CHOSEN):
    """[(airport, set, cut, level, method or reason, n, MAE, mean error)]; never part of the bar."""
    ic, out = res["icao"], []
    cuts = [("all", "all", lambda r: True), ("leads", "3-24", lambda r: r["n"] <= 24),
            ("leads", "25-48", lambda r: r["n"] >= 25), ("hours", "6-hourly leads", lambda r: r["n"] % 6 == 0),
            ("hours", "between them", lambda r: r["n"] % 6 != 0)]
    cuts += [("cycle_hour", str(h), (lambda h: lambda r: r["h"] == h)(h)) for h in E.CYCLE_HOURS]
    cuts += [("version", v, (lambda v: lambda r: r["version"] == v)(v)) for v in ("v1", "v2")]
    folds = [("fold", f, (lambda f: lambda r: r["fold"] == f)(f)) for f in E.FOLD_LABELS]

    def add(label, rows, keys, use):
        for cut, level, f in use:
            sel = [r for r in rows if f(r)]
            for k, name in keys:
                e = [r["obs"] - r[k] for r in sel if r[k] is not None]
                if e:
                    out.append([ic, label, cut, level, name, len(e), E.s97.mae(e), E.s97.mean_error(e)])

    trio = [("raw", "raw_gfs"), ("G", "gfs_curve"), (x, "blend"), ("pers", "persistence")]
    add("hourly", E.common(res["recs"], ("raw", "G", x)), trio, cuts + folds)
    add("6-hourly", E.common([r for r in res["recs"] if r["n"] in E.STEPS], (x + "6", "F")),
        [("araw", "raw_aifs"), ("F", "aifs_curve"), ("G", "gfs_curve"), (x + "6", "blend")],
        [c for c in cuts if c[0] != "hours"] + folds)
    add("daily", E.common(res["days"], ("raw", "G", x)), trio, cuts[:1] + folds)
    rows = Counter("in the test year" for _ in res["recs"])
    rows.update("no observation" for r in res["recs"] if r["obs"] is None)
    rows.update(f"no blend: {r['why']}" for r in res["recs"] if r["why"])
    rows.update("no persistence" for r in res["recs"] if r["pers"] is None)
    days = Counter({f"dropped: {k}": v for k, v in res["drops"].items()})
    days["in the test year"] = len(res["days"])
    for k, why in (("obs", "no usable observed maximum"), ("raw", "no raw GFS maximum"), ("G", "no GFS curve maximum"),
                   (x, "no blend maximum"), ("pers", "no persistence maximum")):
        days[why] = sum(d[k] is None for d in res["days"])
    for label, c in (("rows_counted", rows), ("days_counted", days)):
        out += [[ic, label, "", "", k, v, None, None] for k, v in sorted(c.items())]
    for m, name in (("G", "gfs_curve"), ("F", "aifs_curve")):
        v = list(res["ntrain"][m].values())
        out.append([ic, "training_rows_per_model", "least", "", name, min(v), None, None])
        out.append([ic, "training_rows_per_model", "most", "", name, max(v), None, None])
    return out


BAR_COLS = ["icao", "verdict", "part", "n", "blend_mae", "other_mae", "margin_pct", "diff_c", "pass"]
VERDICT_COLS = ["icao", "verdict", "result"]
DAY_COLS = ["icao", "local_date", "cycle_utc", "fold", "hours", "usable_hours", "obs_max", "raw_gfs_max",
            "gfs_curve_max", "blend_max", "persistence_date", "persistence_max"]
DESC_COLS = ["icao", "set", "cut", "level", "method_or_reason", "n", "mae", "mean_error"]
PRED_COLS = ["cycle_utc", "cycle_hour", "lead", "valid_utc", "obs", "raw_gfs", "gfs_baseline", "gfs_curve",
             "raw_aifs", "aifs_baseline", "aifs_curve", "blend_6hourly", "shift", "blend", "persistence"]


def look_airport(inp):
    """The look's whole path at one airport: the core's curves and blend, then the days."""
    res = E.compute(inp, (CHOSEN,))
    res["days"], res["drops"] = E.daily_rows(res["tz"], res["obs"], res["recs"], ("raw", "G", CHOSEN))
    del res["obs"], res["aifs"]
    return res


def result_files(results, prefix):
    """{path: bytes} of every output of a run, and the parts of the bar."""
    x = CHOSEN
    parts = [p for r in results for p in bar(r)]
    folder = OUT if prefix == "gate" else OUT141
    vs = verdicts_of(parts)
    files = {
        folder / f"{prefix}_bar.csv": s136.csv_bytes(BAR_COLS, [[fmt(p[c]) for c in BAR_COLS] for p in parts]),
        folder / f"{prefix}_verdicts.csv": s136.csv_bytes(VERDICT_COLS, [[ic, v, r] for v in vs
                                                                         for ic, r in vs[v].items()]),
        folder / f"{prefix}_days.csv": s136.csv_bytes(DAY_COLS, [
            [r["icao"], d["date"].isoformat(), iso(d["cycle"]), d["fold"], d["hours"], d["usable"]]
            + [fmt(d[k]) for k in ("obs", "raw", "G", x)] + [d["pers_date"].isoformat(), fmt(d["pers"])]
            for r in results for d in r["days"]]),
        folder / f"{prefix}_descriptive.csv": s136.csv_bytes(DESC_COLS, [[fmt(v) for v in row] for r in results
                                                                         for row in descriptive(r)]),
    }
    keys = ["obs", "raw", "gbase", "G", "araw", "fbase", "F", x + "6", x + "_shift", x, "pers"]
    for r in results:
        files[BIG / f"{prefix}_pred_{r['icao']}.csv.gz"] = E.pred_bytes(r["recs"], PRED_COLS, keys)
    return files, parts


def rel(path):
    return os.path.relpath(path, ROOT)


def meta_bytes(title, files):
    L = [f"{title}, {s136.now_utc()}; {s137.versions()}", f"script scripts/{SCRIPT.name} sha256 {sha256_file(SCRIPT)}",
         f"core scripts/{CORE.name} sha256 {CORE_SHA256}", f"method {CHOSEN}; daily maximum in the claim {DAILY_IN_CLAIM}",
         "outputs:"]
    L += [f"  {rel(p)} sha256 {hashlib.sha256(b).hexdigest()}" for p, b in files.items()]
    return ("\n".join(L) + "\n").encode("ascii")


def desc_lines(results):
    L = ["Descriptive (D136.10(e)), never part of the bar: MAE (mean error, observation minus forecast)"]
    for r in results:
        d = {tuple(row[1:5]): row for row in descriptive(r)}

        def g(label, cut, level, m):
            q = d.get((label, cut, level, m))
            return "none" if q is None else f"{q[6]:.4f} ({q[7]:+.4f})"
        L.append(f"  {r['icao']}: hourly raw {g('hourly', 'all', 'all', 'raw_gfs')}, GFS curve "
                 f"{g('hourly', 'all', 'all', 'gfs_curve')}, blend {g('hourly', 'all', 'all', 'blend')}; blend at "
                 f"6-hourly leads {g('hourly', 'hours', '6-hourly leads', 'blend')}, between "
                 f"{g('hourly', 'hours', 'between them', 'blend')}; daily blend {g('daily', 'all', 'all', 'blend')}")
        L.append("    counted: " + "; ".join(f"{q[1][:4]} {q[4]} {q[5]}" for q in descriptive(r)
                                             if q[1] in ("rows_counted", "days_counted")))
    return L


# ------------------------------------------------------------------ the claim tables' builder (D136.12(a))

def load_values(pull, icao):
    """{(cycle, step, param): [v1..v4]} of one airport from every finished chunk of a pull folder (session 137's
    load_values with the folder as an argument)."""
    vals = {}
    for d in s135.load_chunks(pull).values():
        for r in s135.read_gz(d / f"aifs_{icao}.csv.gz"):
            if r["airport"] != icao:
                raise SystemExit(f"STOP: {d.name}/aifs_{icao}.csv.gz holds a row for {r['airport']}")
            s136.guard_valid(s136.ptime(r["valid_utc"]))
            k = (r["cycle"], int(r["step"]), r["param"])
            if k in vals:
                raise SystemExit(f"STOP: {icao} {k} twice")
            vals[k] = [float(r[f"v{j}"]) for j in range(1, 5)]
    return vals


def load_meta(pull):
    """{(cycle, step, param): (process identifier, grid label)} from every finished chunk's manifest."""
    return {(r["cycle"], int(r["step"]), r["param"]): (r["generatingProcessIdentifier"], r["grid"])
            for d in s135.load_chunks(pull).values() for r in s135.read_gz(d / "manifest.csv.gz")}


def build_table(pull, icao, obs_code, station_m, weights):
    """One airport's table rows in session 136's TABLE_COLS: session 137's build_table line for line, with the pull
    folder as an argument. Returns (rows, tally, empty columns by reason, elevation constants)."""
    if icao not in CLAIM:
        E.guard_dev(icao)
    s96, s114 = s136.imports_for_table()
    meta, vals, w = load_meta(pull), load_values(pull, icao), np.array(weights)
    if abs(w.sum() - 1.0) > 1e-9:
        raise SystemExit(f"STOP: {icao} weights sum to {w.sum()}")
    terr = s136.terrain(icao, vals, meta, w)
    if any(nd != 1 for _, nd, _ in terr.values()):
        raise SystemExit(f"STOP: {icao}: a grid label has more than one height set (D132.3(b))")
    corr = {lab: s114.elevation_correction(float(w @ np.array(h)), station_m) for lab, (h, _, _) in terr.items()}
    times, ovals, _, ostats = s96.load_obs(obs_code)
    ostats["ties"] = 0
    cache, by_cycle, rows, tally, reasons = {}, defaultdict(dict), [], Counter(), Counter()
    for (c, s, p), v in vals.items():
        by_cycle[c][(s, p)] = v
    for cs in sorted(by_cycle):
        cycle, pv = s136.ptime(cs), by_cycle[cs]
        for n in E.STEPS:
            valid = cycle + n * E.HOUR
            if valid > E.LIMIT:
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
            out, why = s136.features(pv, w, corr[grid], n, valid, s96.s86.year_fraction)
            reasons.update(f"{col}: {r}" for col, r in why.items())
            o, o_time = s96.nearest_obs(times, ovals, valid, cache, ostats)
            pvt = s136.persistence_valid(cycle, valid)
            pers, _ = s96.nearest_obs(times, ovals, pvt, cache, ostats)
            fc = all(out[c] is not None for c in s136.G15_AIFS)
            cc = fc and o is not None
            half = "from" if valid >= E.T0 else "before"
            for key, inc in (("rows", 1), ("every column", fc), ("with an observation", o is not None),
                             ("complete case", cc), ("with persistence", pers is not None)):
                tally[(half, key)] += inc
            rows.append([icao, cs, cycle.hour, n, iso(valid)] + [out[c] for c in s136.FEATURE_COLS]
                        + [corr[grid], o, None if o_time is None else iso(o_time), pers, iso(pvt), fc, cc,
                           s136.version_label(cycle), gpi, grid])
    return rows, tally, reasons, corr


def points_of(icao):
    row = {r["icao"]: r for r in read_csv(POINTS_CSV)}[icao]
    return s135.draw_mod.points_of(row)


def build_check_one(job):
    pull, icao = job
    s136.check_s135()
    _, s114 = s136.imports_for_table()
    rows, *_ = build_table(pull, E.guard_dev(icao), s136.DEV[icao], s114.station_elevations()[icao]["station_m"],
                           [p[2] for p in points_of(icao)])
    data, ref = s137.table_bytes(rows), s136.OUT / f"aifs_dev_{icao}.csv.gz"
    same = data == ref.read_bytes() and hashlib.sha256(data).hexdigest() == s137.DEV_TABLE_SHA256[icao]
    return same, f"  {icao} from ../{pull.name}: {len(rows)} rows; byte for byte equal to session 136's: {same}"


def run_build_check(args):
    t = time.time()
    say(f"SESSION 140 --build-check (offline), {s136.now_utc()}; {s137.versions()}")
    res = E.in_parallel(build_check_one, [(PULL1, a) for a in E.DEV] + [(PULL2, "EGLC")], args.workers)
    for _, line in res:
        say(line)
    ok = all(s for s, _ in res)
    say(f"BUILD-CHECK: {'PASS' if ok else 'FAIL'} ({time.time() - t:.0f} s)")
    return 0 if ok else 1


# ------------------------------------------------------------------ --gate (D136.12(b))

def screen_equal(parts):
    """The blend's hourly and 6-hourly n and MAE against screen_scores.csv: (equal, compared)."""
    if sha256_file(OUT / "screen_scores.csv") != SCREEN_SCORES_SHA256:
        raise SystemExit("STOP: screen_scores.csv is not the screen's")
    want = {(r["airport"], r["set"]): (int(r["n"]), float(r["mae"])) for r in read_csv(OUT / "screen_scores.csv")
            if r["fold"] == "all" and r["method"] == CHOSEN}
    got = {(p["icao"], p["verdict"]): (p["n"], p["blend_mae"]) for p in parts
           if p["part"] in ("raw_gfs", "aifs_curve")}
    return sum(got.get(k) == v for k, v in want.items()), len(want)


def run_gate(args):
    t = time.time()
    say(f"SESSION 140 --gate (offline), {s136.now_utc()}; {s137.versions()}. BUILD-CHOICE FIGURES ON SPENT DATA, never "
        f"results (SPEC 2.5).")
    results = E.in_parallel(look_airport, [E.dev_inputs(a) for a in E.DEV], args.workers)
    files, parts = result_files(results, "gate")
    eq, n = screen_equal(parts)
    say(f"1. the blend's n and MAE equal the screen's (hourly, daily and 6-hourly): {eq} of {n}")
    rule = expected_from(verdicts_of(parts))
    say(f"2. D136.11's rule on these verdicts gives {rule}; EXPECTED holds {EXPECTED}")
    for x in bar_lines(parts) + claim_lines(parts, "development") + desc_lines(results):
        say(x)
    if not (eq == n == 18 and rule == EXPECTED):
        say("GATE: FAIL (nothing written)")
        return 1
    there = [p for p in files if p.exists()]
    if there:
        ok = len(there) == len(files) and all(p.read_bytes() == b for p, b in files.items())
        say(f"3. gate files were there: {len(there)} of {len(files)}; the same bytes came out: {ok}; nothing written")
    else:
        ok = True
        for p, b in files.items():
            s136.write_new(p, b)
        s136.write_new(OUT / "gate.meta.txt", meta_bytes("Session 140 --gate, development airports", files))
        say(f"3. wrote {len(files)} files and gate.meta.txt")
    say(f"GATE: {'PASS' if ok else 'FAIL'} ({time.time() - t:.0f} s)")
    return 0 if ok else 1


# ------------------------------------------------------------------ the claim inputs, by hash (D136.12(c))

def claim_airports():
    """{icao: session90_airports.csv's row} of the six (metadata: id, elevation, time zone, grid points)."""
    rows = {r["icao"]: r for r in read_csv(AIRPORTS_CSV)}
    return {ic: rows[ic] for ic in CLAIM}


def gfs_table_files(icao):
    guard_claim(icao)
    return [GFS_TABLES / f"onboard_{hs}_{icao}.csv.gz" for hs in ("f000_024", "f025_048")]


def claim_input_paths():
    """Every file of D136.12(c), by name only."""
    days = list(s135.load_chunks(PULL2).values())
    if len(days) != N_DAYS:
        raise SystemExit(f"STOP: {len(days)} finished days, not {N_DAYS}")
    out = [PULL2 / "meta.txt", PULL2 / "verify.txt"] + sorted(PULL2.glob("positions_*.csv"))
    out += [d / f for d in days for f in ["manifest.csv.gz"] + [f"aifs_{a}.csv.gz" for a in CLAIM]]
    out += [p for a in CLAIM for p in gfs_table_files(a)]
    out += [ROOT / "data" / "raw" / f"iem_asos_{r['iem_id']}_{piece}_routine.csv"
            for r in claim_airports().values() for piece in OBS_PIECES]
    return out + [AIRPORTS_CSV, POINTS_CSV]


def run_hash_claim_inputs(_args):
    paths = claim_input_paths()
    missing = [rel(p) for p in paths if not p.is_file()]
    if missing or len(paths) != N_INPUTS or len(set(paths)) != N_INPUTS:
        raise SystemExit(f"STOP: {len(paths)} files, {N_INPUTS} expected; missing {missing[:5]}")
    rows = [[rel(p), p.stat().st_size, sha256_file(p)] for p in paths]
    want = {r["file"]: r["sha256"] for r in read_csv(NEW_TABLES_CSV)}
    got = {Path(p).name: h for p, _, h in rows}
    same = sum(got[p.name] == want[p.name] for a in CLAIM for p in gfs_table_files(a))
    say(f"files {len(rows)}; the 12 GFS tables equal to session111_new_tables.csv: {same}")
    if same != 12:
        raise SystemExit("STOP: a GFS table differs from session111_new_tables.csv")
    data = s136.csv_bytes(["path", "bytes", "sha256"], rows)
    s136.write_new(RECORD, data)
    say(f"wrote {rel(RECORD)}: SHA-256 {hashlib.sha256(data).hexdigest()}; bytes hashed {sum(r[1] for r in rows)}")
    return 0


# ------------------------------------------------------------------ the refusals (D136.12(e))

class Env:
    """What the refusals read. The real one, or a made-up one for --guard-check and the tests."""

    def __init__(self, repo, scripts, record, record_sha, n_inputs, out, big):
        self.repo, self.scripts, self.record, self.record_sha = Path(repo), scripts, Path(record), record_sha
        self.n_inputs, self.out, self.big = n_inputs, Path(out), Path(big)

    def table(self, icao):
        return self.out / f"aifs_claim_{guard_claim(icao)}.csv.gz"

    @property
    def table_meta(self):
        return self.out / "table.meta.txt"


def frozen_values():
    import importlib.util
    spec = importlib.util.spec_from_file_location("frozen_scripts_values", FROZEN_TEST)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.FROZEN_SHA256


def real_env():
    frozen = frozen_values()
    return Env(ROOT, [(p, frozen.get(p.name)) for p in (CORE, SCRIPT)], RECORD, CLAIM_INPUTS_SHA256, N_INPUTS, OUT141,
               BIG)


def record_rows(env):
    """The recorded inputs, after a check of the record's own SHA-256."""
    got = sha256_file(env.record) if env.record.is_file() else None
    if env.record_sha is None or got != env.record_sha:
        raise Refusal(f"the claim inputs' record has SHA-256 {got}, not its constant {env.record_sha}")
    rows = read_csv(env.record)
    if len(rows) != env.n_inputs:
        raise Refusal(f"the claim inputs' record has {len(rows)} files, not {env.n_inputs}")
    return rows


def table_shas(env):
    """{icao: SHA-256} from the builder's own meta file."""
    if not env.table_meta.is_file():
        raise Refusal("the claim tables' meta file is not there: --build-claim has not been run")
    out = {}
    for line in env.table_meta.read_text().splitlines():
        w = line.split()
        if len(w) == 4 and w[0] == "table" and w[2] == "sha256":
            out[w[1]] = w[3]
    if set(out) != set(CLAIM):
        raise Refusal(f"the claim tables' meta file names {sorted(out)}")
    return out


def check_tables(env):
    for ic, want in table_shas(env).items():
        got = sha256_file(env.table(ic)) if env.table(ic).is_file() else None
        if got != want:
            raise Refusal(f"{ic}'s table has SHA-256 {got}, not its meta file's {want}")


def refusals(mode, confirm, airports, env):
    """D136.12(e), in this order; claim files are hashed last, and only when everything else is in order."""
    if confirm != CONFIRM:
        flag = "--confirm-look" if mode == "look" else "--confirm-build"
        raise Refusal(f"--{'look' if mode == 'look' else 'build-claim'} needs {flag} {CONFIRM}; got {confirm!r}")
    if sorted(airports) != sorted(CLAIM):
        raise Refusal(f"only the six claim airports, all six, once: {list(CLAIM)}; got {list(airports)}")
    there = sorted(env.out.glob("look*" if mode == "look" else "*")) + sorted(env.big.glob("look*"))
    if there:
        raise Refusal(f"an output is already there: {[p.name for p in there][:4]}")
    for path, frozen in env.scripts:
        sha = s137.script_committed(path, env.repo)
        if frozen is None or sha != frozen:
            raise Refusal(f"{Path(path).name} has SHA-256 {sha}, not the {frozen} tests/test_frozen_scripts.py holds")
    if mode == "look":
        table_shas(env)
    for r in record_rows(env):
        p = env.repo / r["path"]
        got = sha256_file(p) if p.is_file() else None
        if got != r["sha256"]:
            raise Refusal(f"the claim input {r['path']} has SHA-256 {got}, not the recorded {r['sha256']}")
    if mode == "look":
        check_tables(env)


def synthetic_env(base):
    """Made-up files on which nothing is refused, until one thing is changed."""
    base = Path(base)
    repo, out, big = base / "repo", base / "out", base / "big"
    for d in (repo, out, big):
        d.mkdir(parents=True)

    def git(*a):
        subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)
    for name in ("core.py", "look.py"):
        (repo / name).write_text(f"# stand-in {name}\n")
    git("init", "-q")
    git("add", "core.py", "look.py")
    git("-c", "user.name=guard check", "-c", "user.email=guard@example.invalid", "-c", "commit.gpgsign=false",
        "commit", "-q", "-m", "stand-in")
    (repo / "input.bin").write_bytes(b"made-up input\n")
    record = base / "claim_inputs.csv"
    record.write_bytes(s136.csv_bytes(["path", "bytes", "sha256"],
                                      [["input.bin", 14, sha256_file(repo / "input.bin")]]))
    env = Env(repo, [(repo / n, sha256_file(repo / n)) for n in ("core.py", "look.py")], record, sha256_file(record), 1,
              out, big)
    return env


def add_tables(env):
    for ic in CLAIM:
        env.table(ic).write_bytes(f"made-up table {ic}\n".encode())
    env.table_meta.write_text("".join(f"table {ic} sha256 {sha256_file(env.table(ic))}\n" for ic in CLAIM))
    return env


def guard_cases(folder):
    """(label, mode, confirm, airports, env, text the refusal must hold; None if nothing is refused)."""
    folder, cases, k = Path(folder), [], [0]

    def fresh(mode):
        k[0] += 1
        env = synthetic_env(folder / f"case{k[0]}")
        return add_tables(env) if mode == "look" else env

    def case(label, mode, text, change=None, confirm=CONFIRM, airports=CLAIM):
        env = fresh(mode)
        if change:
            change(env)
        cases.append((label, mode, confirm, airports, env, text))

    def unfreeze(i):
        return lambda e: e.scripts.__setitem__(i, (e.scripts[i][0], "0" * 64))

    def edit(i):
        return lambda e: Path(e.scripts[i][0]).write_text("# changed\n")

    def untracked(e):
        p = e.repo / "new.py"
        p.write_text("# not committed\n")
        e.scripts[1] = (p, sha256_file(p))

    for mode in ("build", "look"):
        case("no flag", mode, "needs --confirm-", confirm=None)
        case("another session's flag", mode, "needs --confirm-", confirm="140")
        case("a development airport", mode, "only the six claim airports", airports=("EGLC",) + CLAIM[1:])
        case("an airport used for another claim", mode, "only the six claim airports", airports=CLAIM + ("EPWA",))
        case("five of the six airports", mode, "only the six claim airports", airports=CLAIM[:5])
        case("the core script is not the frozen one", mode, "tests/test_frozen_scripts.py holds", unfreeze(0))
        case("the look script is not the frozen one", mode, "tests/test_frozen_scripts.py holds", unfreeze(1))
        case("the core script has uncommitted changes", mode, "uncommitted changes", edit(0))
        case("the look script has uncommitted changes", mode, "uncommitted changes", edit(1))
        case("a script is not committed", mode, "is not committed", untracked)
        case("the inputs' record changed", mode, "not its constant", lambda e: e.record.write_text("path\n"))
        case("a claim input changed", mode, "not the recorded",
             lambda e: (e.repo / "input.bin").write_bytes(b"changed\n"))
        case("a claim input is missing", mode, "not the recorded", lambda e: (e.repo / "input.bin").unlink())
        case("a prediction file of the look is there", mode, "already there",
             lambda e: (e.big / "look_pred_EHAM.csv.gz").write_bytes(b""))
    case("a claim table is there", "build", "already there", lambda e: e.table("EHAM").write_bytes(b""))
    case("an output of the look is there", "look", "already there", lambda e: (e.out / "look_bar.csv").write_bytes(b""))
    case("no claim table has been built", "look", "has not been run", lambda e: e.table_meta.unlink())
    case("a claim table changed", "look", "not its meta file's", lambda e: e.table("WSSS").write_bytes(b"x"))
    case("nothing changed (control)", "build", None)
    case("nothing changed (control)", "look", None)
    return cases


def run_guard_cases():
    """[(label, mode, right or not, message)]."""
    out = []
    with tempfile.TemporaryDirectory(prefix="session140_guard_") as tmp:
        for label, mode, confirm, airports, env, text in guard_cases(tmp):
            try:
                refusals(mode, confirm, airports, env)
                msg = None
            except Refusal as e:
                msg = str(e)
            out.append((label, mode, msg is None if text is None else msg is not None and text in msg, msg))
    return out


def run_guard_check(_args):
    say("SESSION 140 --guard-check: made-up files only; no claim file is opened")
    res = run_guard_cases()
    for label, mode, ok, msg in res:
        say(f"  [{'ok' if ok else 'BAD'}] {mode}: {label}: {'refused: ' + msg[:110] if msg else 'not refused'}")
    ok = all(r[2] for r in res)
    say(f"GUARD-CHECK: {'PASS' if ok else 'FAIL'}, {len(res)} cases")
    return 0 if ok else 1


# ------------------------------------------------------------------ SESSION 141 ONLY: the claim tables

def claim_inp(icao, env, shas):
    """E.compute's inputs at one claim airport."""
    r = claim_airports()[guard_claim(icao)]
    want = {Path(q["path"]).name: q["sha256"] for q in record_rows(env)}
    files = [(p, want[p.name], leads) for p, leads in zip(gfs_table_files(icao), (range(0, 25), range(25, 49)))]
    return {"icao": icao, "station": r["iem_id"], "tz": r["time_zone"], "gfs": files,
            "aifs": (env.table(icao), shas[icao])}


def build_claim_one(icao):
    """One claim airport's table, and counts for its check against the GFS tables. No value is returned but the
    elevation constants."""
    s136.check_s135()
    r = claim_airports()[guard_claim(icao)]
    s90 = sorted((float(r[f"grid{k}_lat"]), float(r[f"grid{k}_lon"]) % 360.0, float(r[f"grid{k}_weight"]))
                 for k in (1, 2, 3, 4))
    pts = points_of(icao)
    if s90 != sorted((p[0], p[1] % 360.0, p[2]) for p in pts):
        raise SystemExit(f"STOP: {icao}'s grid points differ between sessions 90 and 91's tables")
    rows, tally, reasons, corr = build_table(PULL2, icao, r["iem_id"], float(r["elevation_m"]), [p[2] for p in pts])
    inp = claim_inp(icao, real_env(), {icao: None})
    tuples = [q for path, sha, leads in inp["gfs"] for q in E.s106.load_rows(path, sha, inp["station"], leads)]
    obs = E.obs_by_valid(tuples)
    i = s136.TABLE_COLS.index("obs_tmpc")
    differ = sum(q[i] != obs.get(s136.ptime(q[4])) for q in rows)
    hours = int((E.LIMIT - (E.T0 - 4 * E.DAY)) / E.HOUR) + 1
    absent = sum(E.T0 - 4 * E.DAY + k * E.HOUR not in obs for k in range(hours))
    gkeys = {(q[0], q[3]) for q in tuples}
    alone = sum((s136.ptime(q[1]), q[3]) not in gkeys for q in rows if s136.ptime(q[1]) >= E.T0)
    return s137.table_bytes(rows), len(rows), dict(tally), dict(reasons), corr, (differ, absent, alone)


def run_build_claim(args):
    env = real_env()
    refusals("build", args.confirm_build, args.airports or CLAIM, env)
    t = time.time()
    say(f"SESSION 141 --build-claim (offline), {s136.now_utc()}; {s137.versions()}; counts only for rows valid on or "
        f"after {E.T0:%Y-%m-%d}")
    built = dict(zip(CLAIM, E.in_parallel(build_claim_one, CLAIM, args.workers)))
    ok = True
    for ic, (data, n, tally, reasons, corr, (differ, absent, alone)) in built.items():
        say(f"  {ic}: {n} rows; elevation constants {corr}; empty columns {reasons or 'none'}")
        for half in ("before", "from"):
            say(f"    valid {half} {E.T0:%Y-%m-%d}: " + ", ".join(f"{k} {v}" for (h, k), v in tally.items() if h == half))
        say(f"    against the GFS tables: other observation {differ}; hours absent {absent}; test rows with no GFS row "
            f"{alone}")
        ok &= differ == absent == 0
    if not ok:
        raise SystemExit("STOP: the AIFS and GFS tables disagree on an observation, or an hour is absent; nothing "
                         "written")
    L = [f"Session 141 claim AIFS tables (D136.12(f)), {s136.now_utc()}; {s137.versions()}",
         f"script scripts/{SCRIPT.name} sha256 {sha256_file(SCRIPT)}",
         f"claim inputs {rel(RECORD)} sha256 {CLAIM_INPUTS_SHA256}"]
    for ic, (data, *_) in built.items():
        s136.write_new(env.table(ic), data)
        L.append(f"table {ic} sha256 {hashlib.sha256(data).hexdigest()}")
        say(f"  {L[-1]}")
    s136.write_new(env.table_meta, ("\n".join(L) + "\n").encode("ascii"))
    say(f"BUILD-CLAIM: done ({time.time() - t:.0f} s); table.meta.txt SHA-256 {sha256_file(env.table_meta)}")
    return 0


def run_pipeline_check(_args):
    env = real_env()
    check_tables(env)
    shas = table_shas(env)
    say(f"SESSION 141 --pipeline-check (D132.9(c)): rows valid before {E.T0:%Y-%m-%d} only; nothing is chosen from it")
    ok = True
    for ic in CLAIM:
        rows = s137.read_table(env.table(ic), ic, shas[ic], before=E.T0)
        n, me, m = s137.pipeline_stats([(r["valid"], r["obs"], r["raw"]) for r in rows if r["cc"] and r["n"] <= 24])
        gross = abs(me) > s137.GROSS or m > s137.GROSS
        ok &= not gross
        say(f"  {ic}: raw AIFS, leads 6 to 24: n {n}, mean error {me:+.4f} C, MAE {m:.4f} C{'; GROSS' if gross else ''}")
    say(f"PIPELINE-CHECK: {'PASS' if ok else 'FAIL: stop'}")
    return 0 if ok else 1


# ------------------------------------------------------------------ SESSION 141 ONLY: the look

def run_look(args):
    env = real_env()
    refusals("look", args.confirm_look, args.airports or CLAIM, env)
    t = time.time()
    say(f"SESSION 141 --look (D136.10), run once, {s136.now_utc()}; {s137.versions()}")
    shas = table_shas(env)
    results = E.in_parallel(look_airport, [claim_inp(ic, env, shas) for ic in CLAIM], args.workers)
    files, parts = result_files(results, "look")
    for p, b in files.items():
        s136.write_new(p, b)
    s136.write_new(OUT141 / "look.meta.txt", meta_bytes("Session 141 --look, stage E's claim airports", files))
    for x in claim_lines(parts, "new", EXPECTED) + bar_lines(parts) + desc_lines(results):
        say(x)
    say(f"LOOK: done, spent ({time.time() - t:.0f} s)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage E's claim tables and look (D136)")
    g = ap.add_mutually_exclusive_group(required=True)
    modes = {"build-check": run_build_check, "gate": run_gate, "hash-claim-inputs": run_hash_claim_inputs,
             "guard-check": run_guard_check, "build-claim": run_build_claim, "pipeline-check": run_pipeline_check,
             "look": run_look}
    for m in modes:
        g.add_argument(f"--{m}", dest="mode", action="store_const", const=m)
    ap.add_argument("--confirm-build")
    ap.add_argument("--confirm-look")
    ap.add_argument("--airports", nargs="+")
    ap.add_argument("--workers", type=int, default=5)
    args = ap.parse_args(argv)
    if args.airports and args.mode not in ("build-claim", "look"):
        ap.error("--airports is read by --build-claim and --look only")
    try:
        return modes[args.mode](args)
    except Refusal as e:
        say(f"REFUSED: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
