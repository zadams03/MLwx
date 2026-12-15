#!/usr/bin/env python3
"""Session 136: the AIFS pull checked, the AIFS development table, and stage D's
screening at the six development airports (DECISIONS D131).

Offline: no network call. Build-choice scores only, never results (SPEC 2.5,
D131.10).

Modes (docs/sessions/session-136.md):

  --check-pull  Step 2. D131.3 (a) to (e) and D131.5's checks on the owner's
                pull folder, on keys and metadata only (plus a finite check of
                v1 to v4). Writes data/processed/session136_aifs/pull_check.txt.
  --table       Step 3. The development table of D131.4 and D131.6 at the six
                development airports; gates (a) to (c). Writes
                aifs_dev_<ICAO>.csv.gz, table_gates.txt and table.meta.txt.
  --gate        Step 4. The fitting code reproduces session 104's 2025-26 fold
                at EGLC (GFS) exactly; unit checks of the monthly windowing and
                the tracker on the AIFS table. Writes gate.txt.
  --structure   Step 5. D131.8: the incumbent (one model per airport, cycle
                hour and lead) against alternative A (one model per airport and
                lead, cycle hour as an input) under D131.7 and D89.6. Writes
                structure_predictions.csv.gz, structure_scores.csv and
                structure_choice.txt.
  --screen      Step 6. D131.9: the chosen structure plus the drift correction
                (the AIFS curve) against raw AIFS under D89.6, and the
                descriptive figures. Writes screen_scores.csv,
                screen_descriptive.csv and screen.txt.

Guards: every mode except --check-pull refuses any airport outside the six
development airports (EGLC, LFPG, KDSM, YSDU, KRNO, KSFO); no row valid after
2026-07-31T23:00 UTC is read; the pull folder is only read; every output file
is new (an existing one stops the run).

Imported read only: scripts/session135_aifs_pull.py (the pull's plan rules,
guards and readers; its SHA-256 is checked against the pull's meta.txt),
scripts/session96_stagec_table.py (load_obs and nearest_obs, D88.7),
scripts/session114_comparisons.py (station_elevations and
elevation_correction, D108.3), scripts/session104_curve_cv.py and through it
sessions 97, 100 and 103 (fit_predict, fit_pooled, track, mae, mean_error,
the GFS table loaders and LGB_PARAMS). lightgbm is used only through session
97's fit_predict (D93.3).

No em-dashes in any text here (D76.6).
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
import io  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import time  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import session135_aifs_pull as s135  # noqa: E402

PULL = ROOT.parent / "MLwx-aifs-pull"                       # the owner's pull (D131.2), read only
OUT = ROOT / "data" / "processed" / "session136_aifs"
S135_SCRIPT_SHA256 = "93db4bb8f083cac02107ea95233f3e44912af5512eac4f8e5ed76463fa5ad6a9"   # the pull's meta.txt
S96_SCRIPT_SHA256 = "40b63d006a3de4b4b796476c6b2408700bc9200a508feda804a187531b666eee"    # F138
S104_SCORES = ROOT / "data" / "processed" / "session104_curve_cv_scores.csv"

# The airports (D130.7, D103.4). Only DEV is ever tabled, paired, fitted or scored.
DEV = {"EGLC": "EGLC", "LFPG": "LFPG", "KDSM": "DSM", "YSDU": "YSDU", "KRNO": "RNO", "KSFO": "SFO"}  # ICAO: obs code
CLAIM = ("EPWA", "KATL", "KDAL", "RJTT", "ZUUU", "SBGR")
OTHER_RECORD = ("EDDM", "KORD", "CYYZ", "ZGSZ", "ZUCK", "NZWN")

LIMIT = s135.LIMIT                                          # 2026-07-31T23:00 UTC
N_CHUNKS = 287                                              # D131.2
N_CYCLES = 2084                                             # D131.3(b)
N_MESSAGES = 170564                                         # D131.3(c)
MSG_PER_CYCLE = 82                                          # nine fields at nine steps, plus z at step 0
LABELS = ("aifs_344b2a77", "aifs_d0b88101")                 # D131.2: the two position files
SECOND_GRID = "aifs_d0b88101"                               # first longitude 0 (F179.8(4))
SECOND_GRID_CYCLES = (dt.datetime(2026, 5, 12, 6), dt.datetime(2026, 5, 13, 0))   # D131.5: first and last
V2_FIRST_CYCLE = dt.datetime(2026, 5, 12, 6)                # D131.5
GPI4_FROM = dt.datetime(2025, 8, 28, 0)                     # D131.5: 3 then 4 (visible, not a rule)

LEADS = tuple(range(6, 49, 6))                              # D131.6: leads 6 to 48 every 6 hours
CYCLE_HOURS = (0, 6, 12, 18)
TEST_FIRST = dt.datetime(2025, 8, 1)                        # D131.7
TEST_END = dt.datetime(2026, 8, 1)
MONTHS = [dt.datetime(2025 + (7 + k) // 12, (7 + k) % 12 + 1, 1) for k in range(12)]       # 2025-08 .. 2026-07
FOLDS = [("2025-08..2025-11", MONTHS[0:4]), ("2025-12..2026-03", MONTHS[4:8]), ("2026-04..2026-07", MONTHS[8:12])]
W = 0.02                                                    # D97.4
DAY = dt.timedelta(days=1)

G15_AIFS = ["temp", "season_sin", "season_cos", "cloud_cover", "wind_speed_10m",
            "dewpoint_depression_t2m_floored", "lapse_rate_t2_t850", "dswrf_6h_wm2", "pressure_tendency_6h_hpa"]
NEEDS = {  # the (step offset, param) each column needs; offset -6 means step N - 6 of the same cycle
    "temp": [(0, "2t")], "temperature_grib_c": [(0, "2t")], "t2m_raw": [(0, "2t")],
    "cloud_cover": [(0, "tcc")], "wind_speed_10m": [(0, "10u"), (0, "10v")],
    "dew_point_2m": [(0, "2d")], "t850": [(0, "t")],
    "dewpoint_depression_t2m_floored": [(0, "2t"), (0, "2d")], "lapse_rate_t2_t850": [(0, "2t"), (0, "t")],
    "dswrf_6h_wm2": [(0, "ssrd"), (-6, "ssrd")], "pressure_tendency_6h_hpa": [(0, "msl"), (-6, "msl")],
    "season_sin": [], "season_cos": [],
}
FEATURE_COLS = list(NEEDS)
TABLE_COLS = (["station", "cycle_utc", "cycle_hour", "lead", "valid_utc"] + FEATURE_COLS
              + ["elevation_c", "obs_tmpc", "obs_time_utc", "persistence_c", "persistence_valid_utc",
                 "features_complete", "complete_case", "version", "gpi", "grid"])


class GuardError(Exception):
    """A guard fired: the run stops before anything is read or written."""


# ------------------------------------------------------------------ small helpers

def say(*a):
    print(*a, flush=True)


def now_utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def ptime(s):
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%MZ")


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%MZ")


def guard_airport(icao):
    """Only the six development airports are tabled, paired, fitted or scored."""
    if icao not in DEV:
        raise GuardError(f"{icao} is not a development airport; refused (D131.6)")
    return icao


def guard_valid(t):
    if t > LIMIT:
        raise GuardError(f"valid time {t} is after {LIMIT}")
    return t


def write_new(path, data):
    """Write-once: stops if the file exists."""
    path = Path(path)
    if path.exists():
        raise SystemExit(f"STOP: {path} already exists; not overwriting it")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".partial")
    tmp.unlink(missing_ok=True)
    with open(tmp, "xb") as f:
        f.write(data)
    os.link(tmp, path)
    tmp.unlink()


def csv_bytes(cols, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(cols)
    w.writerows(rows)
    return buf.getvalue().encode("ascii")


def gz_bytes(b):
    return gzip.compress(b, compresslevel=9, mtime=0)


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return repr(v)
    return str(v)


def fval(s):
    return float(s) if s != "" else None


def version_label(cycle):
    """D131.5: v2 for cycles from 2026-05-12 06z, v1 before."""
    return "v2" if cycle >= V2_FIRST_CYCLE else "v1"


def month_of(cycle):
    return dt.datetime(cycle.year, cycle.month, 1)


def fold_of_month(m):
    for label, ms in FOLDS:
        if m in ms:
            return label
    return None


def done_chunks():
    """{name: folder} for the folders with done.txt (the pull's own reader)."""
    return s135.load_chunks(PULL)


def check_s135():
    got = sha256_file(HERE / "session135_aifs_pull.py")
    if got != S135_SCRIPT_SHA256:
        raise SystemExit(f"STOP: scripts/session135_aifs_pull.py SHA-256 {got} is not the pull's")


# ------------------------------------------------------------------ Step 2: --check-pull (D131.3, D131.5)

def check_pull():
    """Returns (ok, lines). Keys and metadata only, plus finite v1 to v4."""
    check_s135()
    L, ok = [], True

    def res(name, good, text):
        nonlocal ok
        ok &= bool(good)
        L.append(f"{name}: {'PASS' if good else 'FAIL'}: {text}")

    meta = (PULL / "meta.txt").read_text()
    sha = re.search(r"^script sha256 ([0-9a-f]{64})$", meta, re.M).group(1)
    res("meta script SHA-256", sha == S135_SCRIPT_SHA256, sha)
    listed = re.search(r"^chunks: (.*)$", meta, re.M).group(1).split()
    folders = sorted(p for p in PULL.iterdir() if p.is_dir())
    with_done = [p.name for p in folders if (p / "done.txt").exists()]
    others = [p for p in folders if not (p / "done.txt").exists()]
    res("(a) folders with done.txt are meta.txt's chunks",
        sorted(with_done) == sorted(listed) and len(listed) == N_CHUNKS and len(set(listed)) == len(listed),
        f"{len(with_done)} folders with done.txt, {len(listed)} chunks in meta.txt "
        f"({sum(len(n) == 7 for n in listed)} months, {sum(len(n) == 10 for n in listed)} days)")
    rows_in_others = []
    for p in others:
        files = sorted(x.name for x in p.iterdir())
        L.append(f"    folder without done.txt: {p.name}: {', '.join(files) or 'empty'}")
        rows_in_others += [f"{p.name}/{f}" for f in files if f.startswith("aifs_")]
    res("(a) folders without done.txt hold no rows file", not rows_in_others,
        f"{len(others)} folders: {' '.join(p.name for p in others)}; rows files in them: {rows_in_others or 'none'}")

    # manifests: (b), (c), (e), D131.5
    chunks = done_chunks()
    cyc_chunk = defaultdict(set)
    per_cycle = Counter()
    keys, dup_keys = set(), 0
    msg_key = {}                     # (chunk, msg) -> key
    bad_name, bad_grid, bad_guard = 0, Counter(), 0
    gpi_by_cycle = defaultdict(set)
    grid_by_cycle = defaultdict(set)
    n_man = 0
    for name, d in chunks.items():
        for r in s135.read_gz(d / "manifest.csv.gz"):
            n_man += 1
            c = ptime(r["cycle"])
            try:
                s135.guard_cycle(c)
                s135.guard_valid(ptime(r["valid_utc"]))
            except s135.GuardError:
                bad_guard += 1
            if not r["cycle"].startswith(name):
                bad_name += 1
            k = (r["cycle"], int(r["step"]), r["param"], r["level"])
            dup_keys += k in keys
            keys.add(k)
            msg_key[(name, r["msg"])] = k
            cyc_chunk[r["cycle"]].add(name)
            per_cycle[r["cycle"]] += 1
            if r["grid"] not in LABELS:
                bad_grid[r["grid"]] += 1
            gpi_by_cycle[c].add(r["generatingProcessIdentifier"])
            grid_by_cycle[c].add(r["grid"])
    want = {iso(c): c for c in s135.all_cycles()}
    expect = {k: sum(len(s135.fields_for(s)) for s in s135.steps_kept(c)) for k, c in want.items()}
    multi = [c for c, s in cyc_chunk.items() if len(s) > 1]
    res("(b) cycles", set(cyc_chunk) == set(want) and len(want) == N_CYCLES and not multi and not bad_name,
        f"{len(cyc_chunk)} cycles in the manifests, {len(want)} expected (2025-02-26 00z to 2026-07-31 18z); "
        f"in more than one chunk: {len(multi)}; cycle outside its chunk's name: {bad_name}")
    wrong = [c for c in want if per_cycle.get(c, 0) != expect[c]]
    short = Counter(v for v in expect.values())
    res("(c) messages per cycle", not wrong and sum(expect.values()) == N_MESSAGES == n_man and dup_keys == 0
        and bad_guard == 0,
        f"{n_man} messages; expected {sum(expect.values())} (cycles by expected count: {dict(sorted(short.items()))}; "
        f"{MSG_PER_CYCLE} for a full cycle); cycles with another count: {len(wrong)}; (cycle, step, param, level) "
        f"twice: {dup_keys}; guard failures: {bad_guard}")
    res("(e) grid labels", not bad_grid, f"labels outside {LABELS}: {dict(bad_grid) or 'none'}; "
        f"position files present: {sorted(p.name for p in PULL.glob('positions_*.csv'))}")
    pos_files = sorted(p.stem[len("positions_"):] for p in PULL.glob("positions_*.csv"))
    res("(e) the two position files", pos_files == sorted(LABELS), f"{pos_files}")

    # D131.5: process identifier and grid label
    before = [c for c in gpi_by_cycle if c < V2_FIRST_CYCLE]
    after = [c for c in gpi_by_cycle if c >= V2_FIRST_CYCLE]
    gpi_before = Counter(g for c in before for g in gpi_by_cycle[c])
    gpi_after = Counter(g for c in after for g in gpi_by_cycle[c])
    mixed = [c for c, g in gpi_by_cycle.items() if len(g) > 1]
    res("D131.5 identifier before 2026-05-12 06z is 3 or 4", set(gpi_before) <= {"3", "4"},
        f"cycles {len(before)}; identifiers (cycle count) {dict(sorted(gpi_before.items()))}")
    res("D131.5 identifier from 2026-05-12 06z is 5", set(gpi_after) == {"5"},
        f"cycles {len(after)}; identifiers (cycle count) {dict(sorted(gpi_after.items()))}")
    first4 = min((c for c in before if "4" in gpi_by_cycle[c]), default=None)
    last3 = max((c for c in before if "3" in gpi_by_cycle[c]), default=None)
    L.append(f"    identifier 3 to 4 (visible, not a rule): last cycle with 3 {last3}, first with 4 {first4}; "
             f"4 from {GPI4_FROM} on every cycle before v2: "
             f"{all(gpi_by_cycle[c] == {'4'} for c in before if c >= GPI4_FROM)}; cycles holding two identifiers: "
             f"{len(mixed)}")
    second = sorted(c for c, g in grid_by_cycle.items() if SECOND_GRID in g)
    mixed_g = [c for c, g in grid_by_cycle.items() if len(g) > 1]
    inside = all(SECOND_GRID_CYCLES[0] <= c <= SECOND_GRID_CYCLES[1] for c in second)
    res("D131.5 second geometry only in 2026-05-12 06z to 2026-05-13 00z", inside and bool(second),
        f"cycles on {SECOND_GRID}: {', '.join(iso(c) for c in second)}; cycles with two labels: {len(mixed_g)}")

    # (d) every airport's rows
    airports = list(s135.RECORD12) + [a for a in CLAIM]
    for a in airports:
        n, dup, not_in_man, key_ne, nonfinite, gbad = 0, 0, 0, 0, 0, 0
        seen = set()
        for name, d in chunks.items():
            for r in s135.read_gz(d / f"aifs_{a}.csv.gz"):
                n += 1
                try:
                    guard_valid(ptime(r["valid_utc"]))
                    s135.guard_cycle(ptime(r["cycle"]))
                except (GuardError, s135.GuardError):
                    gbad += 1
                k = (r["cycle"], int(r["step"]), r["param"], r["level"])
                dup += k in seen
                seen.add(k)
                mk = msg_key.get((name, r["msg"]))
                not_in_man += mk is None
                key_ne += mk is not None and mk != k
                nonfinite += not all(math.isfinite(float(r[f"v{j}"])) for j in range(1, 5))
                if r["airport"] != a:
                    gbad += 1
        res(f"(d) {a}", n == N_MESSAGES and not (dup or not_in_man or key_ne or nonfinite or gbad),
            f"rows {n}; key twice {dup}; msg not in its chunk's manifest {not_in_man}; key differs from the "
            f"manifest's {key_ne}; non-finite v1 to v4 {nonfinite}; guard or airport failures {gbad}")
    return ok, L


def run_check_pull(_args):
    t = time.time()
    say(f"SESSION 136 --check-pull (offline; keys and metadata only), start {now_utc()}; pull {PULL}")
    ok, L = check_pull()
    text = (f"Session 136 --check-pull (D131.3, D131.5), run {now_utc()}\npull folder: {PULL}\n"
            + "\n".join(L) + f"\nCHECK-PULL: {'PASS' if ok else 'FAIL'}\n")
    write_new(OUT / "pull_check.txt", text.encode("ascii"))
    for x in L:
        say(x)
    say(f"CHECK-PULL: {'PASS' if ok else 'FAIL'} ({time.time() - t:.0f} s)")
    return 0 if ok else 1


# ------------------------------------------------------------------ Step 3: the table (D131.4, D131.6)

def interp(w, v):
    """The four point values with session 91's bilinear weights, as session 114 does (w @ v)."""
    return float(w @ np.asarray(v, dtype=float))


def features(pv, w, corr, lead, valid, year_fraction):
    """D131.4: the columns of one row from the interpolated inputs. pv maps (step, param) to the four
    stored values, in session 91's p1..p4 order; corr is the elevation constant (degrees C). Returns
    ({column: value or None}, {column: reason}). Nothing is filled."""
    out, why = {}, {}
    cache = {}

    def ip(step, param):
        if (step, param) not in cache:
            cache[(step, param)] = interp(w, pv[(step, param)])
        return cache[(step, param)]

    for col, needs in NEEDS.items():
        missing = [(lead + off, p) for off, p in needs if (lead + off, p) not in pv]
        if missing:
            out[col], why[col] = None, f"no message {missing[0]}"
    if "temp" not in why:
        tg = round((ip(lead, "2t") - 273.15) + corr, 3)                     # SPEC 8.8 G4: rounded after the constant
        out["temp"] = out["temperature_grib_c"] = tg
        out["t2m_raw"] = round(tg - corr, 3)                                # G4
    if "cloud_cover" not in why:
        out["cloud_cover"] = round(ip(lead, "tcc"), 3)                      # %, as issued
    if "wind_speed_10m" not in why:
        out["wind_speed_10m"] = round(((ip(lead, "10u") ** 2 + ip(lead, "10v") ** 2) ** 0.5) * 3.6, 3)
    if "dew_point_2m" not in why:
        out["dew_point_2m"] = round(ip(lead, "2d") - 273.15, 3)            # G7
    if "t850" not in why:
        out["t850"] = round(ip(lead, "t") - 273.15, 3)                     # G7
    if "dewpoint_depression_t2m_floored" not in why:
        dd = round(out["t2m_raw"] - (ip(lead, "2d") - 273.15), 3)          # G7: full-precision dew point
        out["dewpoint_depression_t2m_floored"] = max(dd, 0.0)               # SPEC 8.1's floor
    if "lapse_rate_t2_t850" not in why:
        out["lapse_rate_t2_t850"] = round(out["t2m_raw"] - (ip(lead, "t") - 273.15), 3)   # before elevation
    if "dswrf_6h_wm2" not in why:                                           # D131.4: mean over (N - 6, N]
        out["dswrf_6h_wm2"] = round((ip(lead, "ssrd") - ip(lead - 6, "ssrd")) / 21600.0, 3)
    if "pressure_tendency_6h_hpa" not in why:                               # D131.4, D88.5(c): two rounded pressures
        out["pressure_tendency_6h_hpa"] = round(round(ip(lead, "msl") / 100.0, 3)
                                                - round(ip(lead - 6, "msl") / 100.0, 3), 3)
    yf = year_fraction(valid.date())
    out["season_sin"] = math.sin(2 * math.pi * yf)
    out["season_cos"] = math.cos(2 * math.pi * yf)
    for c, v in out.items():
        if v is not None and not math.isfinite(v):
            raise SystemExit(f"STOP: non-finite {c} at {valid}")
    return out, why


def persistence_valid(cycle, valid):
    """SPEC 9.5, D100.5: valid - 24k hours for the smallest whole k with that time before the cycle."""
    k = 1
    while not valid - k * DAY < cycle:
        k += 1
    return valid - k * DAY


def load_manifest_meta():
    """{(cycle, step, param): (gpi, grid)} from every chunk's manifest (metadata only)."""
    meta = {}
    for d in done_chunks().values():
        for r in s135.read_gz(d / "manifest.csv.gz"):
            meta[(r["cycle"], int(r["step"]), r["param"])] = (r["generatingProcessIdentifier"], r["grid"])
    return meta


def load_values(icao):
    """{(cycle str, step, param): [v1..v4]} for one development airport, every chunk."""
    guard_airport(icao)
    vals = {}
    for d in done_chunks().values():
        for r in s135.read_gz(d / f"aifs_{icao}.csv.gz"):
            if r["airport"] != icao:
                raise SystemExit(f"STOP: {d.name}/aifs_{icao}.csv.gz holds a row for {r['airport']}")
            guard_valid(ptime(r["valid_utc"]))
            k = (r["cycle"], int(r["step"]), r["param"])
            if k in vals:
                raise SystemExit(f"STOP: {icao} {k} twice")
            vals[k] = [float(r[f"v{j}"]) for j in range(1, 5)]
    return vals


def terrain(icao, vals, meta, w):
    """D108.3 for AIFS: surface geopotential / 9.80665 at each grid label, from the pull's step-0 z.
    Returns {label: (heights h1..h4, distinct sets seen, cycles)}."""
    by = defaultdict(list)
    for (c, s, p), v in vals.items():
        if p == "z" and s == 0:
            by[meta[(c, s, p)][1]].append((c, tuple(x / 9.80665 for x in v)))
    out = {}
    for lab, lst in by.items():
        lst.sort()
        out[lab] = (lst[0][1], len({h for _, h in lst}), len(lst))
    return out


def build_table(icao, s96, s114, meta, pts91):
    """One airport's table rows (as lists of TABLE_COLS) and its tallies."""
    guard_airport(icao)
    code = DEV[icao]
    vals = load_values(icao)
    w = np.array([p[2] for p in pts91[icao]])
    if abs(w.sum() - 1.0) > 1e-9:
        raise SystemExit(f"STOP: {icao} weights sum to {w.sum()}")
    stn = s114.station_elevations()[icao]["station_m"]
    terr = terrain(icao, vals, meta, w)
    corr = {lab: s114.elevation_correction(float(w @ np.array(h)), stn) for lab, (h, _, _) in terr.items()}
    times, ovals, _, ostats = s96.load_obs(code)
    ostats["ties"] = 0
    cache = {}
    by_cycle = defaultdict(dict)
    for (c, s, p), v in vals.items():
        by_cycle[c][(s, p)] = v
    rows, tally = [], Counter()
    reasons = Counter()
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
            # D131.5: the identifiers of the row's own messages (step N's fields, step N - 6's msl and ssrd);
            # in 2025-07-31 06z to 2025-08-27 00z one cycle's messages can carry both 3 and 4 (step 0's ssrd and tcc)
            used = [(n + off, p) for needs in NEEDS.values() for off, p in needs if (n + off, p) in pv]
            gpi = "+".join(sorted({meta[(cs, s, p)][0] for s, p in used}))
            c_el = corr[grid]
            out, why = features(pv, w, c_el, n, valid, s96.s86.year_fraction)
            for col, r in why.items():
                reasons[f"{col}: {r}"] += 1
            o, o_time = s96.nearest_obs(times, ovals, valid, cache, ostats)
            pvt = persistence_valid(cycle, valid)
            pers, _ = s96.nearest_obs(times, ovals, pvt, cache, ostats)
            fc = all(out[c] is not None for c in G15_AIFS)
            cc = fc and o is not None
            tally[(version_label(cycle), "rows")] += 1
            tally[(version_label(cycle), "complete_case")] += cc
            tally[(version_label(cycle), "with_obs")] += o is not None
            tally[(version_label(cycle), "features_complete")] += fc
            rows.append([icao, cs, cycle.hour, n, iso(valid)] + [out[c] for c in FEATURE_COLS]
                        + [c_el, o, None if o_time is None else iso(o_time), pers, iso(pvt), fc, cc,
                           version_label(cycle), gpi, grid])
    return rows, tally, reasons, terr, corr, stn, ostats, vals


def table_path(icao):
    return OUT / f"aifs_dev_{guard_airport(icao)}.csv.gz"


def imports_for_table():
    if sha256_file(HERE / "session96_stagec_table.py") != S96_SCRIPT_SHA256:
        raise SystemExit("STOP: scripts/session96_stagec_table.py's SHA-256 is not F138's")
    import session96_stagec_table as s96
    import session114_comparisons as s114
    return s96, s114


def gate_a_table(L):
    """D131.6(a): session 135's own gate (a), on the whole pull: raw 2t equal to session 113's stored
    values in every bit on every shared (airport, cycle, step), at the six development airports."""
    if list(s135.DEV6) != list(DEV):
        raise SystemExit("STOP: session 135's DEV6 is not the six development airports")
    sub = []
    ok = s135.gate_a(PULL, sub)
    L.extend("  " + x for x in sub)
    return ok


def gate_b_table(L, s114, built):
    """D131.6(b): no committed file holds session 114's elevation-treated AIFS values row by row (its
    committed AIFS files are MAE and skill summaries), so this is reported, and (a) and (c) stand. As a
    descriptive cross-check, session 114's own loader (Comp) is run on session 113's committed values and
    compared with this table's unrounded elevation-treated temperature on every shared (cycle, step)."""
    out = {}
    for icao, (unr, corr) in built.items():
        comp = s114.Comp("aifs", icao)
        n = eq = 0
        maxd = 0.0
        for (c_h, v_h), v in comp.hv.items():
            k = (c_h, v_h)
            if k in unr:
                n += 1
                eq += unr[k] == v
                maxd = max(maxd, abs(unr[k] - v))
        e114 = sorted({round(e[0], 4) for e in comp.elev_detail.values()})
        out[icao] = (n, eq, maxd)
        L.append(f"  (b) {icao}: session 114's computation on session 113's values: {n} shared (cycle, step), "
                 f"{eq} equal in every bit, largest difference {maxd!r} C; elevation constant here "
                 f"{sorted(set(corr.values()))}, session 114's {e114}")
    return out


def gate_c_lines(icao, vals, pts91, s114, rows_by_key, k_rows):
    """D131.6(c): D131.4's arithmetic shown by hand on given rows: the stored inputs, the interpolation
    as an explicit sum, and each column recomputed in plain Python and compared with the table."""
    guard_airport(icao)
    w = [p[2] for p in pts91[icao]]
    stn = s114.station_elevations()[icao]["station_m"]
    L, ok = [], True
    for key in k_rows:
        r = rows_by_key[key]
        cs, n = key
        cycle = ptime(cs)
        grid = r["grid"]
        hz_pts = [x / 9.80665 for x in vals[(cs, 0, "z")]]

        def ip(step, p):
            v = vals[(cs, step, p)]
            return w[0] * v[0] + w[1] * v[1] + w[2] * v[2] + w[3] * v[3]

        hz = w[0] * hz_pts[0] + w[1] * hz_pts[1] + w[2] * hz_pts[2] + w[3] * hz_pts[3]
        corr = round(7.429 * (hz - stn) / 1000.0, 4)
        t2 = ip(n, "2t")
        tg = round(t2 - 273.15 + corr, 3)
        raw = round(tg - corr, 3)
        d2, t85 = ip(n, "2d"), ip(n, "t")
        dd = max(round(raw - (d2 - 273.15), 3), 0.0)
        lap = round(raw - (t85 - 273.15), 3)
        s1, s0 = ip(n, "ssrd"), ip(n - 6, "ssrd")
        rr = round((s1 - s0) / 21600.0, 3)
        m1, m0 = ip(n, "msl"), ip(n - 6, "msl")
        tt = round(round(m1 / 100.0, 3) - round(m0 / 100.0, 3), 3)
        u, v = ip(n, "10u"), ip(n, "10v")
        ws = round(math.sqrt(u * u + v * v) * 3.6, 3)
        cc = round(ip(n, "tcc"), 3)
        mine = {"temperature_grib_c": tg, "t2m_raw": raw, "dewpoint_depression_t2m_floored": dd,
                "lapse_rate_t2_t850": lap, "dswrf_6h_wm2": rr, "pressure_tendency_6h_hpa": tt,
                "wind_speed_10m": ws, "cloud_cover": cc, "elevation_c": corr}
        same = {c: abs(float(r[c]) - x) < 5e-4 for c, x in mine.items()}
        ok &= all(same.values())
        L.append(f"  (c) {icao} cycle {cs} lead {n} (valid {r['valid_utc']}, grid {grid}, version {r['version']}):")
        L.append(f"      weights {w}; terrain z/9.80665 {[round(h, 3) for h in hz_pts]} m -> {hz:.3f} m; "
                 f"station {stn} m; constant 7.429 x ({hz:.3f} - {stn}) / 1000 = {corr}")
        L.append(f"      2t {t2:.4f} K -> {t2 - 273.15:.4f} C + {corr} = {tg}; t2m_raw {tg} - {corr} = {raw}")
        L.append(f"      2d {d2:.4f} K: D = max(round({raw} - {d2 - 273.15:.4f}, 3), 0) = {dd}; "
                 f"t850 {t85:.4f} K: L = {raw} - {t85 - 273.15:.4f} = {lap}")
        L.append(f"      ssrd step {n} {s1:.1f}, step {n - 6} {s0:.1f} J m-2: R = ({s1:.1f} - {s0:.1f}) / 21600 = {rr} W m-2")
        L.append(f"      msl step {n} {m1:.2f}, step {n - 6} {m0:.2f} Pa: T = {round(m1 / 100.0, 3)} - "
                 f"{round(m0 / 100.0, 3)} = {tt} hPa; wind ({u:.3f}, {v:.3f}) m/s -> {ws} km/h; tcc {cc} %")
        L.append(f"      table: " + ", ".join(f"{c} {r[c]}" for c in mine) + f"; all equal: {all(same.values())}")
    return ok, L


def run_table(_args):
    check_s135()
    t0 = time.time()
    say(f"SESSION 136 --table (offline), start {now_utc()}")
    s96, s114 = imports_for_table()
    for icao in DEV:
        if table_path(icao).exists():
            raise SystemExit(f"STOP: {table_path(icao)} already exists")
    meta = load_manifest_meta()
    _, pts91, _ = s135.load_airports()
    L = [f"Session 136 --table (D131.4, D131.6), run {now_utc()}"]
    tallies, built_unr = {}, {}
    s113_terr = {}
    for r in s135.draw_mod.read_csv(s114.S113 / "aifs_terrain.csv"):
        if r["airport"] in DEV and r["position_set"] == "gfs" and r["h1_m"] != "":
            s113_terr[(r["airport"], r["grid"].replace("aifs_0p25_", "aifs_"))] = \
                tuple(float(r[f"h{k}_m"]) for k in range(1, 5))
    out_sha, Lc_all, ok_c_all = {}, [], True
    ix = {c: i for i, c in enumerate(TABLE_COLS)}
    for icao in DEV:
        t = time.time()
        rows, tally, reasons, terr, corr, stn, ostats, vals = build_table(icao, s96, s114, meta, pts91)
        data = gz_bytes(csv_bytes(TABLE_COLS, [[fmt(v) for v in r] for r in rows]))
        write_new(table_path(icao), data)
        out_sha[table_path(icao).name] = hashlib.sha256(data).hexdigest()
        tallies[icao] = tally
        for lab, (h, nd, nc) in sorted(terr.items()):
            eq113 = s113_terr.get((icao, lab))
            L.append(f"  {icao} terrain {lab}: {nc} step-0 z messages, distinct height sets {nd}; heights equal to "
                     f"session 113's aifs_terrain.csv in every bit: {eq113 == h if eq113 else 'not held there'}; "
                     f"station {stn} m; elevation constant {corr[lab]} C")
        L.append(f"  {icao} empty columns by reason: {dict(reasons) or 'none'}; observation reports: rows "
                 f"{ostats['rows']}, no temperature {ostats['no_temp']}, repeated times {ostats['duplicates']}, "
                 f"ties {ostats['ties']}")
        # the unrounded elevation-treated temperature, for gate (b)'s cross-check
        w = np.array([p[2] for p in pts91[icao]])
        unr = {}
        for r in rows:
            cyc, n = ptime(r[1]), r[3]
            val = float(w @ np.array(vals[(r[1], n, "2t")])) - 273.15
            val += r[ix["elevation_c"]]
            unr[(s114.h_of(cyc), s114.h_of(cyc + dt.timedelta(hours=n)))] = val
        built_unr[icao] = (unr, corr)
        # gate (c) rows: the first complete row (lead 6 of the first cycle uses step 0), one mid-way, the first v2
        by_key = {(r[1], r[3]): {c: fmt(r[i]) for c, i in ix.items()} for r in rows}
        cand = [r for r in rows if r[ix["features_complete"]]]
        picks = [cand[0], cand[len(cand) // 2], [r for r in cand if r[ix["version"]] == "v2"][0]]
        ok_c, Lc = gate_c_lines(icao, vals, pts91, s114, by_key, [(r[1], r[3]) for r in picks])
        ok_c_all &= ok_c
        Lc_all += Lc
        del vals, rows, by_key, cand
        say(f"  {icao}: written in {time.time() - t:.0f} s")
    L.append("Rows per airport and version label: rows, complete-case rows (every G15 column and an observation), "
             "rows with an observation, rows with every G15 column")
    for icao in DEV:
        for v in ("v1", "v2", "all"):
            vs = ("v1", "v2") if v == "all" else (v,)
            g = {k: sum(tallies[icao][(x, k)] for x in vs) for k in ("rows", "complete_case", "with_obs",
                                                                    "features_complete")}
            L.append(f"  {icao} {v}: rows {g['rows']}, complete case {g['complete_case']}, with an observation "
                     f"{g['with_obs']}, every G15 column {g['features_complete']}")
    # gates
    say("gate (a): session 135's gate (a) on the whole pull")
    La = []
    ok_a = gate_a_table(La)
    L.append(f"Gate (a) (D131.6(a)): raw 2t equal to session 113's stored values: {'PASS' if ok_a else 'FAIL'}")
    L.extend(La)
    Lb = []
    gate_b_table(Lb, s114, built_unr)
    L.append("Gate (b) (D131.6(b)): no committed file holds session 114's elevation-treated AIFS values row by row "
             "(session 114's committed AIFS files are MAE, skill and day-count summaries): reported; (a) and (c) "
             "stand. Descriptive cross-check against session 114's own computation:")
    L.extend(Lb)
    L.append("Gate (c) (D131.6(c)): D131.4's arithmetic by hand, three rows per airport")
    L.extend(Lc_all)
    L.append(f"Gate (c): {'PASS' if ok_c_all else 'FAIL'}")
    write_new(OUT / "table_gates.txt", ("\n".join(L) + "\n").encode("ascii"))
    write_table_meta(out_sha)
    for x in L:
        if not x.startswith("      "):
            say(x)
    say(f"TABLE: gate (a) {'PASS' if ok_a else 'FAIL'}; gate (c) {'PASS' if ok_c_all else 'FAIL'} "
        f"({time.time() - t0:.0f} s)")
    return 0 if (ok_a and ok_c_all) else 1


def write_table_meta(out_sha):
    import lightgbm
    lines = [f"Session 136 AIFS development table (D131.4, D131.6), written {now_utc()}",
             f"python {sys.version.split()[0]}, numpy {np.__version__}, lightgbm {lightgbm.__version__}",
             f"script scripts/session136_aifs_screen.py sha256 {sha256_file(Path(__file__))}"]
    for s in ("session135_aifs_pull.py", "session135_aifs_draw.py", "session96_stagec_table.py",
              "session86_forward_build.py", "session114_comparisons.py", "session113_comparison_pull.py",
              "session112_analysis.py"):
        lines.append(f"imported scripts/{s} sha256 {sha256_file(HERE / s)}")
    lines.append(f"columns: {','.join(TABLE_COLS)}")
    lines.append(f"G15 for AIFS (D131.4): {','.join(G15_AIFS)}")
    lines.append("outputs:")
    lines += [f"  data/processed/session136_aifs/{k} sha256 {v}" for k, v in sorted(out_sha.items())]
    lines.append("inputs (the pull folder ../MLwx-aifs-pull, read only; development airports' rows and every manifest):")
    lines.append(f"  meta.txt sha256 {sha256_file(PULL / 'meta.txt')}")
    lines.append(f"  verify.txt sha256 {sha256_file(PULL / 'verify.txt')}")
    for p in sorted(PULL.glob("positions_*.csv")):
        lines.append(f"  {p.name} sha256 {sha256_file(p)}")
    for name, d in done_chunks().items():
        for f in ["manifest.csv.gz"] + [f"aifs_{a}.csv.gz" for a in DEV]:
            lines.append(f"  {name}/{f} sha256 {sha256_file(d / f)}")
    for p in ("data/processed/session91_pull_airports.csv", "data/processed/session135_draw/draw.csv",
              "data/processed/session113/aifs_terrain.csv",
              "data/raw/diagnostics/session37/session37_elevation_correction_params.csv",
              "data/raw/diagnostics/session76/session76_elevation_correction_params.csv"):
        lines.append(f"  {p} sha256 {sha256_file(ROOT / p)}")
    import session96_stagec_table as s96
    for code in DEV.values():
        for f in s96.obs_files(code):
            lines.append(f"  {f.relative_to(ROOT)} sha256 {sha256_file(f)}")
    write_new(OUT / "table.meta.txt", ("\n".join(lines) + "\n").encode("ascii"))


# ------------------------------------------------------------------ the table for fitting

def table_meta_sha():
    out = {}
    for line in (OUT / "table.meta.txt").read_text().splitlines():
        m = re.match(r"  data/processed/session136_aifs/(aifs_dev_\w+\.csv\.gz) sha256 ([0-9a-f]{64})$", line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def load_aifs_table(icao):
    """Rows as session 97's tuples (cycle, valid, cycle_hour, lead, complete, obs, temp, x), plus a dict of
    the descriptive columns per (cycle, lead). Checks the SHA-256 against table.meta.txt first."""
    p = table_path(icao)
    want = table_meta_sha().get(p.name)
    got = sha256_file(p)
    if got != want:
        raise SystemExit(f"STOP: {p.name} SHA-256 {got} is not table.meta.txt's {want}")
    rows, extra = [], {}
    with gzip.open(p, "rt", newline="") as f:
        rd = csv.reader(f)
        head = next(rd)
        if head != TABLE_COLS:
            raise SystemExit(f"STOP: {p.name} header")
        ix = {c: i for i, c in enumerate(head)}
        gi = [ix[c] for c in G15_AIFS]
        for r in rd:
            if r[ix["station"]] != icao:
                raise SystemExit(f"STOP: {p.name} holds a row for {r[ix['station']]}")
            valid = guard_valid(ptime(r[ix["valid_utc"]]))
            cycle = ptime(r[ix["cycle_utc"]])
            lead = int(r[ix["lead"]])
            x = [fval(r[i]) for i in gi]
            obs = fval(r[ix["obs_tmpc"]])
            complete = r[ix["complete_case"]] == "true"
            if complete != (all(v is not None for v in x) and obs is not None):
                raise SystemExit(f"STOP: {p.name} complete_case disagrees with its columns")
            temp = x[0]
            rows.append((cycle, valid, int(r[ix["cycle_hour"]]), lead, complete, obs, temp, x))
            extra[(cycle, lead)] = {"persistence": fval(r[ix["persistence_c"]]), "version": r[ix["version"]],
                                    "raw": fval(r[ix["temperature_grib_c"]])}
    return rows, extra


# ------------------------------------------------------------------ fitting (D131.7)

def imports_for_fit():
    import session104_curve_cv as s104            # checks sessions 97, 100 and 103's SHA-256 on import
    return s104, s104.s103, s104.s97, s104.s100


def month_split(rows, m0, m1, leads):
    """D131.7: training rows are the complete-case rows valid before m0; test rows the complete-case rows
    whose cycle is in [m0, m1). Per (cycle hour, lead) cell, each in ascending cycle time (G19). Rows are
    returned as (cycle, x, temp, obs)."""
    train = {(h, n): [] for h in CYCLE_HOURS for n in leads}
    test = {(h, n): [] for h in CYCLE_HOURS for n in leads}
    for cycle, valid, h, n, complete, obs, temp, x in rows:
        if not complete or n not in leads:
            continue
        if valid < m0:
            train[(h, n)].append((cycle, x, temp, obs))
        elif m0 <= cycle < m1:
            test[(h, n)].append((cycle, x, temp, obs))
    for d in (train, test):
        for k in d:
            d[k].sort(key=lambda r: r[0])
    return train, test


def fit_incumbent(s97, train, test, leads):
    """D88.4: one model per cycle hour and lead. {(h, n): forecasts for test[(h, n)]}."""
    out = {}
    for h in CYCLE_HOURS:
        for n in leads:
            tr, te = train[(h, n)], test[(h, n)]
            if not te:
                out[(h, n)] = []
                continue
            if not tr:
                raise SystemExit(f"STOP: no training rows at {h}z lead {n}")
            out[(h, n)] = s97.fit_predict([(r[1], r[2], r[3]) for r in tr], [(r[1], r[2], r[3]) for r in te])
    return out


def fit_alt_a(s100, train, test, leads):
    """D94.3's alternative A: one model per lead over the four cycle hours, G15 then cycle_hour (D94.4),
    by session 100's own fit_pooled."""
    out = {}
    timer = Counter()
    for n in leads:
        cells = [(h, n) for h in CYCLE_HOURS]
        if not any(test[k] for k in cells):
            out.update({k: [] for k in cells})
            continue
        res, _ = s100.fit_pooled(cells, train, test, lambda h, n: [float(h)], timer, "A")
        for k in cells:
            cyc, fc = res[k]
            if cyc != [r[0] for r in test[k]]:
                raise SystemExit(f"STOP: alternative A's rows differ at {k}")
            out[k] = fc
    return out


def monthly_forecasts(s97, s100, rows, structures, leads=LEADS):
    """Every test month: refit on all rows valid before the month's start and predict its test rows.
    Returns {(month, h, n): {"cycles", "obs", "raw", <structure>: forecasts}}, and training counts."""
    cells, ntrain = {}, []
    for i, m0 in enumerate(MONTHS):
        m1 = MONTHS[i + 1] if i + 1 < len(MONTHS) else TEST_END
        train, test = month_split(rows, m0, m1, leads)
        latest = max((r[0] + dt.timedelta(hours=k[1]) for k in train for r in train[k]), default=None)
        for k, tr in train.items():
            ntrain.append((m0, k, len(tr)))
        fcs = {}
        if "incumbent" in structures:
            fcs["incumbent"] = fit_incumbent(s97, train, test, leads)
        if "alt_a" in structures:
            fcs["alt_a"] = fit_alt_a(s100, train, test, leads)
        for k, te in test.items():
            c = {"cycles": [r[0] for r in te], "obs": [r[3] for r in te], "raw": [r[2] for r in te],
                 "latest_train_valid": latest}
            for s, f in fcs.items():
                c[s] = f[k]
            cells[(m0,) + k] = c
    return cells, ntrain


def curve_for_cell(s103, cycles, lead, obs, base):
    """D131.7: one tracker per airport, cycle hour and lead over the whole test year (b = 0 at its first
    row, never reset at a monthly refit), session 103's track unchanged: updated by the baseline's own
    errors in ascending valid time, each used only for forecasts from cycles after its valid time.
    Returns (corrected, errors used, latest valid used)."""
    corr, n_used, latest, _ = s103.track([(c, lead, o, f) for c, o, f in zip(cycles, obs, base)], w=W)
    return corr, n_used, latest


# ------------------------------------------------------------------ scores and D89.6

def pooled_mae(s97, errs, icao, meth, months=None, hours=None, leads=None):
    e = []
    for m in MONTHS:
        if months is not None and m not in months:
            continue
        for h in CYCLE_HOURS:
            if hours is not None and h not in hours:
                continue
            for n in LEADS:
                if leads is not None and n not in leads:
                    continue
                e.extend(errs.get((icao, m, h, n, meth), []))
    return (s97.mae(e) if e else float("nan")), len(e), (s97.mean_error(e) if e else float("nan"))


def headline(s97, errs, meth, months=None, hours=None, leads=None):
    return sum(pooled_mae(s97, errs, a, meth, months, hours, leads)[0] for a in DEV) / len(DEV)


def d89_6(s97, errs, inc, ch):
    """D89.6 with D131.7's folds: (a) headline lower by more than 1 %; (b) lower at 4 or more of 6 airports;
    (c) fold-level lower in at least 2 of 3 folds. A tie keeps the incumbent."""
    hi, hc = headline(s97, errs, inc), headline(s97, errs, ch)
    red = (hi - hc) / hi
    per = {a: (pooled_mae(s97, errs, a, inc)[0], pooled_mae(s97, errs, a, ch)[0]) for a in DEV}
    airports = sum(c < i for i, c in per.values())
    fl = {label: (headline(s97, errs, inc, ms), headline(s97, errs, ch, ms)) for label, ms in FOLDS}
    folds = sum(c < i for i, c in fl.values())
    parts = (red > 0.01, airports >= 4, folds >= 2)
    return {"inc": hi, "ch": hc, "red": red, "airports": airports, "per": per, "folds": folds, "fold_mae": fl,
            "parts": parts, "pass": all(parts)}


def d89_lines(t, inc, ch):
    L = [f"  headline (unweighted mean of six airport MAEs): {inc} {t['inc']!r}, {ch} {t['ch']!r}; reduction "
         f"{100 * t['red']:.4f} % -> part (a) {'yes' if t['parts'][0] else 'no'} (needs more than 1 %)"]
    L.append(f"  airports where {ch} is lower: {t['airports']} of 6 -> part (b) {'yes' if t['parts'][1] else 'no'}"
             f" (needs 4)")
    for a, (i, c) in t["per"].items():
        L.append(f"    {a}: {inc} {i:.4f}, {ch} {c:.4f}, {'lower' if c < i else 'not lower'}")
    L.append(f"  folds where {ch} is lower: {t['folds']} of 3 -> part (c) {'yes' if t['parts'][2] else 'no'} (needs 2)")
    for label, (i, c) in t["fold_mae"].items():
        L.append(f"    {label}: {inc} {i:.4f}, {ch} {c:.4f}, {'lower' if c < i else 'not lower'}")
    L.append(f"  D89.6: {'all three parts hold' if t['pass'] else 'not all three parts hold'}")
    return L


def score_rows(errs, methods, s97):
    rows = []
    for a in DEV:
        for m in MONTHS:
            for h in CYCLE_HOURS:
                for n in LEADS:
                    for meth in methods:
                        e = errs.get((a, m, h, n, meth), [])
                        rows.append([a, f"{m:%Y-%m}", fold_of_month(m), h, n, meth, len(e),
                                     repr(s97.mae(e)) if e else "", repr(s97.mean_error(e)) if e else ""])
    return rows


SCORE_COLS = ["airport", "test_month", "fold", "cycle_hour", "lead", "method", "n", "mae", "mean_error"]


# ------------------------------------------------------------------ Step 4: --gate

def run_gate(_args):
    t0 = time.time()
    say(f"SESSION 136 --gate (offline), start {now_utc()}")
    s104, s103, s97, s100 = imports_for_fit()
    L = [f"Session 136 --gate, run {now_utc()}", f"LGB_PARAMS {s97.LGB_PARAMS}; w {W}"]
    ok = True
    # 1. Session 104's 2025-26 fold at EGLC, GFS, leads 3 to 48, with this script's fitting code.
    st = "EGLC"
    rows = s97.load_table(st) + s104.load_table25(st, s104.table25_hashes()[st])
    label, f0, f1 = [f for f in s104.FOLDS if f[0] == "2025-26"][0]
    leads_gfs = s104.LEADS_ALL
    train, test = month_split(rows, f0, f1, leads_gfs)
    # D89.3's fold: training rows valid before T0, test rows with T0 <= cycle < T1 (month_split's rule).
    fc = fit_incumbent(s97, train, test, leads_gfs)
    rec = {}
    with open(S104_SCORES, newline="") as f:
        for r in csv.DictReader(f):
            if r["station"] == st and r["fold"] == label:
                rec[(int(r["cycle_hour"]), int(r["lead"]), r["method"])] = (int(r["n"]), float(r["mae"]))
    eq = tot = 0
    for (h, n), te in test.items():
        cyc, obs, raw = [r[0] for r in te], [r[3] for r in te], [r[2] for r in te]
        curve, _, _ = curve_for_cell(s103, cyc, n, obs, fc[(h, n)])
        for meth, f in (("raw_gfs", raw), ("baseline", fc[(h, n)]), ("curve", curve)):
            e = [o - x for o, x in zip(obs, f)]
            got = (len(e), s97.mae(e))
            tot += 1
            eq += got == rec.get((h, n, meth))
    g1 = eq == tot == len(rec) == 3 * 4 * len(leads_gfs)
    ok &= g1
    L.append(f"1. session 104's {label} fold at {st} (GFS, leads 3 to 48): cells equal in n and MAE (raw_gfs, "
             f"baseline, curve) {eq} of {tot}; session 104's file has {len(rec)}: {'PASS' if g1 else 'FAIL'}")
    say(L[-1])
    # 2. The monthly windowing and the tracker on the AIFS table (no fit; the raw forecast stands in).
    nbad_train = nbad_test = nbad_track = n_rows = n_cells = 0
    reset_free = True
    for icao in DEV:
        arows, _ = load_aifs_table(icao)
        per_cell = defaultdict(list)
        vmap = {(c, n): v for c, v, h, n, *_ in arows}
        for i, m0 in enumerate(MONTHS):
            m1 = MONTHS[i + 1] if i + 1 < len(MONTHS) else TEST_END
            tr, te = month_split(arows, m0, m1, LEADS)
            for (h, n), lst in tr.items():
                nbad_train += sum(not vmap[(r[0], n)] < m0 for r in lst)
            for (h, n), lst in te.items():
                nbad_test += sum(not m0 <= r[0] < m1 for r in lst)
                per_cell[(h, n)].extend(lst)
        for (h, n), lst in per_cell.items():
            lst.sort(key=lambda r: r[0])
            corr, n_used, latest = curve_for_cell(s103, [r[0] for r in lst], n, [r[3] for r in lst],
                                                  [r[2] for r in lst])
            n_cells += 1
            n_rows += len(lst)
            nbad_track += sum(lt is not None and not lt < r[0] for lt, r in zip(latest, lst))
            # never reset: errors used never fall back from one row to the next, also across months
            reset_free &= all(n_used[i] <= n_used[i + 1] for i in range(len(n_used) - 1))
    g2 = nbad_train == 0 and nbad_test == 0 and nbad_track == 0 and reset_free
    ok &= g2
    L.append(f"2. monthly windowing on the AIFS table (6 airports, 12 months): training rows valid at or after their "
             f"month's start {nbad_train}; test rows outside their month {nbad_test}; tracker rows {n_rows} in "
             f"{n_cells} cells, using an error valid at or after the forecast's cycle {nbad_track}; errors-used "
             f"count never falls (no reset at a refit): {reset_free}: {'PASS' if g2 else 'FAIL'}")
    say(L[-1])
    L.append(f"GATE: {'PASS' if ok else 'FAIL'} ({time.time() - t0:.0f} s)")
    write_new(OUT / "gate.txt", ("\n".join(L) + "\n").encode("ascii"))
    say(L[-1])
    return 0 if ok else 1


# ------------------------------------------------------------------ Step 5: --structure

PRED_COLS = ["airport", "cycle_utc", "cycle_hour", "lead", "valid_utc", "test_month", "obs_tmpc", "raw_aifs",
             "incumbent", "alt_a"]


def run_structure(_args):
    t0 = time.time()
    for p in ("structure_predictions.csv.gz", "structure_scores.csv", "structure_choice.txt"):
        if (OUT / p).exists():
            raise SystemExit(f"STOP: {OUT / p} already exists")
    say(f"SESSION 136 --structure (offline), start {now_utc()}. BUILD-CHOICE SCORES, NOT RESULTS (SPEC 2.5).")
    s104, s103, s97, s100 = imports_for_fit()
    errs, pred = {}, []
    L = [f"Session 136 --structure (D131.7, D131.8), run {now_utc()}. Build-choice scores, never results.",
         f"LGB_PARAMS {s97.LGB_PARAMS}"]
    fits = Counter()
    for icao in DEV:
        t = time.time()
        rows, _ = load_aifs_table(icao)
        cells, ntrain = monthly_forecasts(s97, s100, rows, ("incumbent", "alt_a"))
        fits["incumbent"] += sum(1 for k, c in cells.items() if c["cycles"])
        fits["alt_a"] += len({(k[0], k[2]) for k, c in cells.items() if c["cycles"]})
        first = [n for m, k, n in ntrain if m == MONTHS[0]]
        L.append(f"  {icao}: training rows per incumbent model at the first refit (2025-08) {min(first)} to "
                 f"{max(first)}; at the last (2026-07) "
                 f"{min(n for m, k, n in ntrain if m == MONTHS[-1])} to {max(n for m, k, n in ntrain if m == MONTHS[-1])}")
        for (m, h, n), c in cells.items():
            if c["latest_train_valid"] is not None and not c["latest_train_valid"] < m:
                raise SystemExit("STOP: a training row is valid at or after its month's start")
            for meth, key in (("raw_aifs", "raw"), ("incumbent", "incumbent"), ("alt_a", "alt_a")):
                errs[(icao, m, h, n, meth)] = [o - f for o, f in zip(c["obs"], c[key])]
            for i, cyc in enumerate(c["cycles"]):
                pred.append([icao, iso(cyc), h, n, iso(cyc + dt.timedelta(hours=n)), f"{m:%Y-%m}", repr(c["obs"][i]),
                             repr(c["raw"][i]), repr(c["incumbent"][i]), repr(c["alt_a"][i])])
        say(f"  {icao}: {time.time() - t:.0f} s")
    pred.sort(key=lambda r: (list(DEV).index(r[0]), r[1], r[3]))
    t = d89_6(s97, errs, "incumbent", "alt_a")
    choice = "alt_a" if t["pass"] else "incumbent"
    L.append(f"fits: incumbent {fits['incumbent']}, alternative A {fits['alt_a']}")
    L.append("Per airport (pooled over the test months, cycle hours and leads 6 to 48), n and MAE:")
    for a in DEV:
        r = {m: pooled_mae(s97, errs, a, m) for m in ("raw_aifs", "incumbent", "alt_a")}
        L.append(f"  {a}: n {r['incumbent'][1]}; raw AIFS {r['raw_aifs'][0]:.4f}; incumbent {r['incumbent'][0]:.4f}; "
                 f"alternative A {r['alt_a'][0]:.4f}")
    L.append("D89.6, incumbent (D88.4's structure) against alternative A:")
    L += d89_lines(t, "incumbent", "alt_a")
    L.append(f"STRUCTURE CHOICE (D131.8): {choice}" + (" (a tie or a failed part keeps the incumbent)"
                                                       if choice == "incumbent" else ""))
    write_new(OUT / "structure_predictions.csv.gz", gz_bytes(csv_bytes(PRED_COLS, pred)))
    write_new(OUT / "structure_scores.csv", csv_bytes(SCORE_COLS, score_rows(errs, ("raw_aifs", "incumbent", "alt_a"),
                                                                             s97)))
    write_new(OUT / "structure_choice.txt", ("\n".join(L) + f"\nchoice: {choice}\n"
                                             + f"predictions sha256 {sha256_file(OUT / 'structure_predictions.csv.gz')}\n"
                                             ).encode("ascii"))
    for x in L:
        say(x)
    say(f"STRUCTURE: {choice} ({time.time() - t0:.0f} s)")
    return 0


# ------------------------------------------------------------------ Step 6: --screen

def run_screen(_args):
    t0 = time.time()
    for p in ("screen_scores.csv", "screen_descriptive.csv", "screen.txt"):
        if (OUT / p).exists():
            raise SystemExit(f"STOP: {OUT / p} already exists")
    say(f"SESSION 136 --screen (offline), start {now_utc()}. BUILD-CHOICE SCORES, NOT RESULTS (SPEC 2.5).")
    s104, s103, s97, s100 = imports_for_fit()
    text = (OUT / "structure_choice.txt").read_text()
    choice = re.search(r"^choice: (\w+)$", text, re.M).group(1)
    want = re.search(r"^predictions sha256 ([0-9a-f]{64})$", text, re.M).group(1)
    pp = OUT / "structure_predictions.csv.gz"
    if sha256_file(pp) != want:
        raise SystemExit("STOP: structure_predictions.csv.gz is not the one --structure wrote")
    by_cell = defaultdict(list)
    with gzip.open(pp, "rt", newline="") as f:
        for r in csv.DictReader(f):
            a = guard_airport(r["airport"])
            cyc = ptime(r["cycle_utc"])
            guard_valid(ptime(r["valid_utc"]))
            by_cell[(a, int(r["cycle_hour"]), int(r["lead"]))].append(
                (cyc, float(r["obs_tmpc"]), float(r["raw_aifs"]), float(r[choice])))
    extra = {a: load_aifs_table(a)[1] for a in DEV}
    errs = {}
    desc_rows = defaultdict(list)      # (icao, key) -> errors, for the descriptive cuts
    nb, nlat = 0, 0
    for (a, h, n), lst in by_cell.items():
        lst.sort(key=lambda r: r[0])
        cyc = [r[0] for r in lst]
        obs = [r[1] for r in lst]
        base = [r[3] for r in lst]
        curve, n_used, latest = curve_for_cell(s103, cyc, n, obs, base)
        nlat += sum(lt is not None and not lt < c for lt, c in zip(latest, cyc))
        nb += 1
        for i, c in enumerate(cyc):
            m = month_of(c)
            ex = extra[a][(c, n)]
            if ex["raw"] != lst[i][2]:
                raise SystemExit(f"STOP: raw AIFS differs between the table and the predictions at {a} {c} {n}")
            vals = {"raw_aifs": lst[i][2], "baseline": base[i], "curve": curve[i], "persistence": ex["persistence"]}
            for meth, f in vals.items():
                if f is None:
                    continue
                e = obs[i] - f
                errs.setdefault((a, m, h, n, meth), []).append(e)
                for key in (("lead", n), ("cycle_hour", h), ("fold", fold_of_month(m)), ("version", ex["version"])):
                    desc_rows[(a, key, meth)].append(e)
    if nlat:
        raise SystemExit(f"STOP: {nlat} tracker rows used an error valid at or after their cycle")
    L = [f"Session 136 --screen (D131.7, D131.9), run {now_utc()}. Build-choice scores, never results.",
         f"the AIFS curve: {choice} (D131.8's choice) plus D131.7's drift correction (w {W}); {nb} trackers"]
    t = d89_6(s97, errs, "raw_aifs", "curve")
    L.append("Per airport (pooled over the test months, cycle hours and leads 6 to 48), common rows (raw AIFS and the "
             "curve both exist on every complete-case test row):")
    for a in DEV:
        r = {m: pooled_mae(s97, errs, a, m) for m in ("raw_aifs", "baseline", "curve", "persistence")}
        L.append(f"  {a}: n {r['curve'][1]}; raw AIFS {r['raw_aifs'][0]:.4f}; baseline {r['baseline'][0]:.4f}; "
                 f"curve {r['curve'][0]:.4f}; persistence {r['persistence'][0]:.4f} (n {r['persistence'][1]})")
    L.append("D89.6, raw AIFS (incumbent) against the AIFS curve (challenger):")
    L += d89_lines(t, "raw_aifs", "curve")
    verdict = "PASS: the AIFS curve earns its place (D131.9)" if t["pass"] else \
        "NOT PASSED: AIFS does not go to the lock; the owner rules (D131.9)"
    L.append(f"SCREEN: {verdict}")
    # descriptive (D131.9; used by no rule)
    L.append("Descriptive (used by no rule): headline per method, and the unweighted mean of six airport MAEs by cut")
    for meth in ("raw_aifs", "baseline", "curve", "persistence"):
        L.append(f"  headline {meth}: {headline(s97, errs, meth):.4f}")
    drows = []
    for (a, key, meth), e in sorted(desc_rows.items(), key=lambda x: (list(DEV).index(x[0][0]), str(x[0][1]), x[0][2])):
        drows.append([a, key[0], key[1], meth, len(e), repr(s97.mae(e)), repr(s97.mean_error(e))])
    cuts = [("lead", LEADS), ("cycle_hour", CYCLE_HOURS), ("fold", [f[0] for f in FOLDS]), ("version", ("v1", "v2"))]
    for kind, levels in cuts:
        for lev in levels:
            parts = []
            for meth in ("raw_aifs", "baseline", "curve", "persistence"):
                ms = [s97.mae(desc_rows[(a, (kind, lev), meth)]) for a in DEV if desc_rows.get((a, (kind, lev), meth))]
                parts.append(f"{meth} {sum(ms) / len(ms):.4f}" if len(ms) == 6 else f"{meth} n/a")
            L.append(f"  {kind} {lev}: " + "; ".join(parts))
    L.append("  mean error (observation minus forecast) per airport, all test rows:")
    for a in DEV:
        L.append(f"    {a}: " + "; ".join(f"{meth} {pooled_mae(s97, errs, a, meth)[2]:+.4f}"
                                          for meth in ("raw_aifs", "baseline", "curve", "persistence")))
    write_new(OUT / "screen_scores.csv", csv_bytes(SCORE_COLS, score_rows(errs, ("raw_aifs", "baseline", "curve",
                                                                                "persistence"), s97)))
    write_new(OUT / "screen_descriptive.csv", csv_bytes(["airport", "cut", "level", "method", "n", "mae", "mean_error"],
                                                        drows))
    write_new(OUT / "screen.txt", ("\n".join(L) + "\n").encode("ascii"))
    for x in L:
        say(x)
    say(f"SCREEN done ({time.time() - t0:.0f} s)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    for m in ("--check-pull", "--table", "--gate", "--structure", "--screen"):
        g.add_argument(m, action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.check_pull:
            return run_check_pull(a)
        if a.table:
            return run_table(a)
        if a.gate:
            return run_gate(a)
        if a.structure:
            return run_structure(a)
        return run_screen(a)
    except (GuardError, s135.GuardError) as e:
        say(f"GUARD STOP: {e}")
        return 3


if __name__ == "__main__":
    sys.exit(main())
