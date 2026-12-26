"""Session 139: the range test's scoring script (DECISIONS D129.5 to D129.9, D134.7).

It will judge the pre-registered test of the frozen 80 % ranges (src/mlwx/data/gfs_ranges.csv) on
MLwx-live's prediction log, as issued, at the 12 airports of D103.4, per period and output (the hourly
curve at leads 3 to 48, and the daily maximum read off the logged curve). It implements D129.5 to D129.8
with D134.7's readings and adds no rule. Once its gate has passed and it is committed it is not edited
(D62.3(a)); a fix goes in a new script that imports it (D116.10).

Modes (one per run):
  --gate
        Spent data only. (a) The scoring core reproduces session 133's winner_coverage.csv, cell by cell
        at full precision (24 rows; the pairs of session 133's tables.csv; that script's seed 133 and
        draw order). (b) The whole path on synthetic logs: session 129's build_synthetic_logs in a
        temporary git repository, its two gate setups, its inventory and score_airport, then this
        script's scoring with the frozen file, against a direct computation from session 112's prediction
        files and session 107's claim_days.csv. The figures of (b) are a CODE CHECK, NEVER A RESULT: the
        ranges were built from these same errors. Writes data/processed/session139_gate/, once.
  --score LIVE_CLONE --period A|B --first-v17-cycle YYYYMMDDHH|none
        The look (D129.9), once per period, after the live test's look for that period (D134.7(a)). This
        script has no network code: observations are the ones the live test's look saved. NOT RUN IN
        SESSION 139. It refuses, before any coverage or score is computed, unless all of these hold:
          1. this file is tracked by git and equal to its committed version (session 129's
             script_committed);
          2. gfs_ranges.csv has its SHA-256 (D129.4);
          3. the live test's look for the same period and the same --first-v17-cycle exists: its result
             folder with meta.txt, whose recorded SHA-256 its files equal, and its raw observation
             folder, whose files are the requests session 129 makes for this period and equal the
             SHA-256 in requests.csv;
          4. session 129's inventory passes on the clone;
          5. this run's own rows equal the live test's at the 12 airports: the hourly n per airport,
             cycle hour and lead (scores.csv), and the same local days with equal obs_max, raw_gfs_max,
             corrected_max and common (days.csv);
          6. data/processed/range_test_period_<P>/ does not exist (checked third, before the slow checks).

Where each rule's code comes from: scripts/session129_live_score.py (periods, inventory, score_airport,
the pairing of observations, count_rows, the refusal class) and scripts/session133_ranges.py
(interval_score, inside, day_coverage_interval, BANDS and, for gate (a) only, its loaders). Each is
imported after its SHA-256 is checked. Written here: the frozen pairs applied, the two parts, the margin,
the descriptive splits, the claim lines, the reload of saved observations, the refusals and the gate.

Readings fixed here before the gate was run (none can change a verdict):
  1. Rows and days are session 129's common set: a row has an observation (the log always has both
     forecasts); a day has `common` true. The range and the reference are scored on the same rows.
  2. The range is [centre + P10, centre + P90], added as session 133's apply_table does.
  3. The resampled day is the cycle's UTC date (hourly) or the local day (daily maximum), over the days
     that have at least one row, as session 133's day_coverage_interval does; fewer than 7 days are drawn
     as one block of all of them (session 112's block_weights).
  4. Rows are put in ascending (cycle, lead) order, days in date order, before anything is summed.
  5. The daily maximum has no single lead, so D129.8's lead bands are given for the hourly curve only.
     The split at the redeploy uses the row's cycle, or the day's cycle (D134.7(e)).
  6. The claim lines give the smallest margin and the nearest coverage interval per output. An airport
     with no rows has neither and is named as "no rows".
"""

import os
import sys

sys.dont_write_bytecode = True
os.environ.setdefault("MLWX_LIBOMP_PATH_SET", "1")     # lightgbm loads without the shim (D93.3)

import hashlib  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCRIPT = Path(__file__).resolve()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


IMPORTED_SHA256 = {
    "session129_live_score.py": "0c12c621e8f48d2e218c444967030becec1d0136a377fad5ee306eb7aa30bf80",   # F172.2
    "session133_ranges.py": "4bbe4ceaec5c72057bba0ad8f6f744b7a634016e6fcd935412db3436d28875b2",       # session 139, Step 0
}
for _name, _want in IMPORTED_SHA256.items():
    if sha256_file(HERE / _name) != _want:
        raise SystemExit(f"STOP: scripts/{_name}'s SHA-256 is not the recorded value")
sys.path.insert(0, str(HERE))
import session129_live_score as s129  # noqa: E402
import session133_ranges as s133  # noqa: E402

import argparse  # noqa: E402
import csv  # noqa: E402
import datetime as dt  # noqa: E402
import io  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402

from mlwx import observations, ranges  # noqa: E402

s97 = s129.s97
Refusal = s129.Refusal
stamp, cell_text = s129.stamp, s129.cell_text

# ------------------------------------------------------------------ constants

RANGES_SHA256 = "e8ab9438b390c3c45de0821c8823a98e2ffa9adc42d6a4f19b396af11e2c9eba"     # D129.4, F178
AIRPORTS = ("EGLC", "LFPG", "KDSM", "YSDU", "KRNO", "KSFO",
            "EDDM", "KORD", "CYYZ", "ZGSZ", "ZUCK", "NZWN")          # D103.4's order (D129.6, D134.7(b))
OUTPUTS = ("hourly", "daily_max")                       # the hourly curve first at each airport (D134.7(b))
BAND = (0.75, 0.85)                                     # D129.5(a)
SEED = 134                                              # D129.6, D134.7(b): one new generator per period
REDEPLOY = dt.datetime(2026, 11, 15, 18)                # D134.7(e), D130.2
CYCLE_HOURS = s129.CYCLE_HOURS
BANDS = s133.BANDS                                      # D129.8: 3 to 12, 13 to 24, 25 to 36, 37 to 48

GATE_DIR = ROOT / "data" / "processed" / "session139_gate"
S133_DIR = ROOT / "data" / "processed" / "session133_ranges"
S133_WINNERS_SHA256 = "ebe510ff0c26cd03ae2381b6ccccdfd8bad1aa27c16fd827a70239a11db59a0e"     # its meta.txt
S133_TABLES_SHA256 = "158ad14b3525a051f5ffd0a22297f82a539224c746b565a4c52b4b9ddf0b5caa"      # its meta.txt
GATE_LABEL = ("CODE CHECK, NEVER A RESULT: the ranges were built from these same errors, so their coverage "
              "and scores here say nothing about new data.")

VERDICT_COLS = ["icao", "period", "output", "n", "days", "coverage", "ci_low", "ci_high", "part_a", "mean_width",
                "interval_score", "reference_interval_score", "margin_pct", "part_b", "verdict"]
DESC_COLS = ["icao", "period", "output", "split", "value", "kind", "n", "coverage", "mean_width", "interval_score"]


# ------------------------------------------------------------------ the scoring core (D129.5, D134.7)

def part_a(ci_low, ci_high):
    """D129.5(a): the 95 % interval overlaps 0.75 to 0.85, ends included."""
    return ci_high >= BAND[0] and ci_low <= BAND[1]


def part_b(score, reference):
    """D129.5(b): strictly lower than the reference's, at full precision; a tie fails."""
    return score < reference


def margin_pct(score, reference):
    """D134.7(c)."""
    return 100.0 * (1.0 - score / reference)


def interval_slack(ci_low, ci_high):
    """D134.7(c): the smallest of (upper end - 0.75) and (0.85 - lower end); negative is a failure."""
    return min(ci_high - BAND[0], BAND[1] - ci_low)


def figures(y, centre, pair):
    """(n, coverage, mean width, mean interval score) of [centre + P10, centre + P90] on these rows."""
    if len(y) == 0:
        return 0, None, None, None
    lo, hi = centre + pair[0], centre + pair[1]
    return (len(y), float(np.mean(s133.inside(lo, hi, y))), float(np.mean(hi - lo)),
            float(np.mean(s133.interval_score(lo, hi, y))))


def score_cell(rng, X, pair, ref_pair):
    """One airport, period and output. X: arrays day, y, centre, ref_centre. With no rows both parts
    fail and nothing is drawn (D134.7(d))."""
    n, cov, width, score = figures(X["y"], X["centre"], pair)
    _, ref_cov, ref_width, ref_score = figures(X["y"], X["ref_centre"], ref_pair)
    out = {"n": n, "days": len(np.unique(X["day"])), "coverage": cov, "ci_low": None, "ci_high": None,
           "part_a": False, "mean_width": width, "interval_score": score, "reference_coverage": ref_cov,
           "reference_mean_width": ref_width, "reference_interval_score": ref_score, "margin_pct": None,
           "part_b": False}
    if n:
        ins = s133.inside(X["centre"] + pair[0], X["centre"] + pair[1], X["y"])
        out["ci_low"], out["ci_high"] = s133.day_coverage_interval(rng, X["day"], ins)
        out["part_a"] = part_a(out["ci_low"], out["ci_high"])
        out["part_b"] = part_b(score, ref_score)
        out["margin_pct"] = margin_pct(score, ref_score)
    out["verdict"] = "PASS" if out["part_a"] and out["part_b"] else "FAIL"
    return out


# ------------------------------------------------------------------ rows and days from session 129's results

def hourly_arrays(res, label):
    recs = sorted((r[1], n, r[2], r[3], r[5]) for (_, n), rows in res["hourly"].items() for r in rows if r[0] == label)
    return {"day": np.array([r[0].toordinal() for r in recs], dtype=int), "cycle": [r[0] for r in recs],
            "ch": np.array([r[0].hour for r in recs], dtype=int), "lead": np.array([r[1] for r in recs], dtype=int),
            "y": np.array([r[2] for r in recs], dtype=float), "ref_centre": np.array([r[3] for r in recs], dtype=float),
            "centre": np.array([r[4] for r in recs], dtype=float)}


def daily_arrays(res, label):
    days = sorted((d for d in res["days"] if d["look"] == label and d["common"]), key=lambda d: d["local_date"])
    return {"day": np.array([d["local_date"].toordinal() for d in days], dtype=int),
            "cycle": [d["cycle"] for d in days], "ch": np.array([d["cycle"].hour for d in days], dtype=int),
            "y": np.array([d["obs_max"] for d in days], dtype=float),
            "ref_centre": np.array([d["raw_gfs"] for d in days], dtype=float),
            "centre": np.array([d["curve"] for d in days], dtype=float)}


ARRAYS = {"hourly": hourly_arrays, "daily_max": daily_arrays}


def score_period(results, label, pairs, seed=SEED):
    """Every airport of one period, in the order given, the hourly curve before the daily maximum at
    each, with a new generator (D134.7(b)). Returns (verdict rows, descriptive rows)."""
    rng = np.random.default_rng(seed)
    rows, desc = [], []
    for res in results:
        for output in OUTPUTS:
            X = ARRAYS[output](res, label)
            pair, ref = pairs[(res["name"], output, "range")], pairs[(res["name"], output, "reference")]
            rows.append({"icao": res["name"], "period": label, "output": output, **score_cell(rng, X, pair, ref)})
            desc += descriptive(res["name"], label, output, X, pair, ref)
    return rows, desc


def descriptive(icao, label, output, X, pair, ref):
    """D129.8: never part of a verdict."""
    after = np.array([c >= REDEPLOY for c in X["cycle"]], dtype=bool)
    masks = [("all", "", np.ones(len(X["y"]), dtype=bool))]
    if output == "hourly":
        masks += [("lead_band", f"{a}-{b}", (X["lead"] >= a) & (X["lead"] <= b)) for a, b in BANDS]
    masks += [("cycle_hour", f"{h:02d}", X["ch"] == h) for h in CYCLE_HOURS]
    masks += [("redeploy", "before", ~after), ("redeploy", "after", after)]
    return [[icao, label, output, split, value, kind, *figures(X["y"][m], X[c][m], p)]
            for split, value, m in masks for kind, c, p in (("range", "centre", pair), ("reference", "ref_centre", ref))]


def claim_lines(rows, label):
    """D129.6 and D134.7(c), (d), then D129.7's expectation. Nothing is averaged across airports."""
    out = []
    for output in OUTPUTS:
        rs = [r for r in rows if r["output"] == output]
        known = [r for r in rs if r["n"]]
        line = f"period {label}, {output}: "
        if known:
            s = min(known, key=lambda r: r["margin_pct"])
            k = min(known, key=lambda r: interval_slack(r["ci_low"], r["ci_high"]))
            line += (f"smallest margin in part (b) {s['margin_pct']:+.3f} %, {s['icao']}; coverage interval nearest to "
                     f"falling outside 0.75 to 0.85: {k['icao']}, [{k['ci_low']:.4f}, {k['ci_high']:.4f}], room "
                     f"{interval_slack(k['ci_low'], k['ci_high']):+.4f}; ")
        line += f"passes at {sum(r['verdict'] == 'PASS' for r in rs)} of {len(rs)} airports, as issued live"
        for part in ("part_a", "part_b"):
            bad = [r["icao"] for r in rs if not r[part]]
            line += f"; {part} fails at {', '.join(bad)}" if bad else ""
        none = [r["icao"] for r in rs if not r["n"]]
        line += f"; no rows: {', '.join(none)}" if none else ""
        out.append(line)
    if label == "A":
        met = len(rows) == len(AIRPORTS) * len(OUTPUTS) and all(r["part_b"] for r in rows)
        out.append("expectation (D129.7): part (b) passes at all 12 airports in period A, for both outputs: "
                   f"{'MET' if met else 'NOT MET'}; none was stated for part (a)")
    else:
        out.append(f"expectation (D129.7): none was stated for period {label}")
    return out


def load_pairs(path=None):
    """The frozen pairs, only at the recorded SHA-256 (D129.4), or a refusal."""
    path = Path(ranges.RANGES_FILE if path is None else path)
    pairs = ranges.load(path, RANGES_SHA256)
    want = {(ic, o, k) for ic in AIRPORTS for o in OUTPUTS for k in ("range", "reference")}
    if pairs is None or set(pairs) != want:
        raise Refusal(f"{path} is missing or does not have the recorded SHA-256 (D129.4)")
    return pairs


# ------------------------------------------------------------------ the live test's look (D134.7(a))

def read_csv_bytes(path):
    return list(csv.DictReader(io.StringIO(Path(path).read_bytes().decode("utf-8"), newline="")))


def check_live_look(live_dir, raw_dir, setup, v17_text):
    """Refusal 3. Returns {input path: SHA-256} of every file of the live test's look that is used."""
    meta_path, req_path = live_dir / "meta.txt", raw_dir / "requests.csv"
    if not meta_path.is_file() or not req_path.is_file():
        raise Refusal(f"the live test's look for period {setup.label} is missing: {meta_path} or {req_path} "
                      "(D134.7(a))")
    meta = meta_path.read_text()
    m = re.search(r"^script SHA-256 ([0-9a-f]{64}); clone HEAD \S+; --first-v17-cycle (\S+)$", meta, re.M)
    if not m or m.group(1) != IMPORTED_SHA256["session129_live_score.py"] \
            or f"--score, period {setup.label} " not in meta.split("\n", 1)[0]:
        raise Refusal(f"{meta_path} is not a record of session 129's look for period {setup.label}")
    if m.group(2) != v17_text:
        raise Refusal(f"the live test's look used --first-v17-cycle {m.group(2)}, not {v17_text} (D134.7(a))")
    used = {meta_path: sha256_file(meta_path), req_path: sha256_file(req_path)}
    recorded = dict(re.findall(r"^  (\S+) sha256 ([0-9a-f]{64})$", meta, re.M))
    for name in ("scores.csv", "days.csv"):
        p = live_dir / name
        if not p.is_file() or sha256_file(p) != recorded.get(name):
            raise Refusal(f"{p} is missing or differs from the SHA-256 in the live test's meta.txt")
        used[p] = recorded[name]
    req = read_csv_bytes(req_path)
    last_day = (s129.period_last_valid(setup) + s129.DAY).date()
    want = [(a.icao, a.station, d0.isoformat(), d1.isoformat()) for a in setup.airports
            for d0, d1 in s129.month_chunks((a.start - s129.OBS_LEAD_IN).date(), last_day)]
    if sorted((r["icao"], r["station"], r["first_day"], r["last_day"]) for r in req) != sorted(want):
        raise Refusal(f"{req_path} does not list the requests of period {setup.label}")
    for r in req:
        p = raw_dir / r["file"]
        if not p.is_file() or sha256_file(p) != r["sha256"]:
            raise Refusal(f"raw observation file {p} is missing or differs from requests.csv")
        used[p] = r["sha256"]
    return used


def saved_observations(raw_dir, setup, icaos=AIRPORTS):
    """The live test's saved IEM files, reloaded exactly as session 129's fetch_observations builds its
    lookups from the fetched text: requests.csv's order, one ReportSet(live=True) per airport."""
    req = read_csv_bytes(Path(raw_dir) / "requests.csv")
    out = {}
    for a in setup.airports:
        if a.icao not in icaos:
            continue
        reports, stats = [], observations.new_stats()
        for r in req:
            if r["icao"] == a.icao:
                text = (Path(raw_dir) / r["file"]).read_bytes().decode("utf-8")
                reports += observations.parse_reports(text, a.station, stats)
        out[a.icao] = s129.ObsLookup(observations.ReportSet(reports, stats, live=True), setup.last_valid)
    return out


def row_differences(results, live_dir, label):
    """Refusal 5: this run's rows against the live test's scores.csv and days.csv at the 12 airports."""
    diffs = []
    names = {r["name"] for r in results}
    want = {(r["icao"], int(r["cycle_hour"]), int(r["lead"])): int(r["n"])
            for r in read_csv_bytes(live_dir / "scores.csv")
            if r["icao"] in names and r["output"] == "hourly" and r["method"] == "raw_gfs" and r["row_set"] == "common"
            and r["period"] == label}
    have = {(res["name"], h, n): sum(r[0] == label for r in rows)
            for res in results for (h, n), rows in res["hourly"].items()}
    diffs += [f"hourly n {k}: here {have.get(k)}, live test {want.get(k)}" for k in sorted(set(want) | set(have))
              if want.get(k) != have.get(k)]
    cols = ("obs_max", "raw_gfs_max", "corrected_max", "common")
    want = {(r["icao"], r["local_date"]): tuple(r[c] for c in cols) for r in read_csv_bytes(live_dir / "days.csv")
            if r["icao"] in names and r["period"] == label}
    have = {(res["name"], d["local_date"].isoformat()): tuple(cell_text(d[k]) for k in
                                                              ("obs_max", "raw_gfs", "curve", "common"))
            for res in results for d in res["days"]}
    diffs += [f"day {k}: here {have.get(k)}, live test {want.get(k)}" for k in sorted(set(want) | set(have))
              if want.get(k) != have.get(k)]
    return diffs


def out_dir_for(out_root, period):
    return Path(out_root) / "data" / "processed" / f"range_test_period_{period}"


# ------------------------------------------------------------------ --score (the look; not run in session 139)

def run_score(args, out_root=ROOT, script=SCRIPT, repo_root=ROOT, ranges_file=None):
    t0 = time.time()
    started = stamp(s129.now_utc())
    sha = s129.script_committed(script, repo_root)                                         # 1
    pairs = load_pairs(ranges_file)                                                         # 2
    setup = s129.live_setup(args.period, s129.parse_v17(args.first_v17_cycle))
    out_dir = out_dir_for(out_root, setup.label)
    if out_dir.exists():                                                                    # 6
        raise Refusal(f"{out_dir} already exists; each look is run once (D129.9)")
    live_dir, raw_dir = s129.score_dirs(out_root, setup.label)
    used = check_live_look(live_dir, raw_dir, setup, args.first_v17_cycle)                  # 3
    repo = Path(args.score)
    blobs = s129.Blobs(repo)
    try:
        inv = s129.inventory(repo, setup, blobs)                                            # 4
    finally:
        blobs.close()
    print(f"SESSION 139 --score, period {setup.label}, start {started}; script SHA-256 {sha}")
    print("\n".join(s129.inventory_lines(inv, setup)))
    if not inv["passes"]:
        raise Refusal("session 129's inventory fails on the clone (D105.5(a))")
    by_icao = {a.icao: a for a in setup.airports}
    obs = saved_observations(raw_dir, setup)
    results = [s129.score_airport(by_icao[ic], inv["rows"][ic], obs[ic], setup, set(inv["info"])) for ic in AIRPORTS]
    diffs = row_differences(results, live_dir, setup.label)                                 # 5
    if diffs:
        raise Refusal(f"the rows differ from the live test's in {len(diffs)} places (D134.7(a)), first: {diffs[:3]}")

    rows, desc = score_period(results, setup.label, pairs)
    lines = claim_lines(rows, setup.label)
    files = {
        "verdicts.csv": s97.csv_text(VERDICT_COLS, [[cell_text(r[c]) for c in VERDICT_COLS] for r in rows]),
        "descriptive.csv": s97.csv_text(DESC_COLS, [[cell_text(v) for v in r] for r in desc]),
        "counts.csv": s97.csv_text(["icao", "group", "period", "count", "lead", "n"],
                                   [[cell_text(v) for v in r] for r in s129.count_rows(results, setup.label)]),
    }
    out_dir.mkdir(parents=True)
    for name, text in files.items():
        s97.write_new(out_dir / name, text)
    rfile = Path(ranges.RANGES_FILE if ranges_file is None else ranges_file)
    meta = [f"Session 139's range scoring script, --score, period {setup.label} (DECISIONS D129.5 to D129.9, D134.7).",
            f"run: {started} to {stamp(s129.now_utc())}; {s133.versions()}",
            f"script SHA-256 {sha}; clone HEAD {inv['head']}; --first-v17-cycle {args.first_v17_cycle}",
            f"period {setup.label}: cycles to {stamp(setup.last_cycle)}; last valid hour "
            f"{stamp(s129.period_last_valid(setup))}; seed {SEED}; resamples {s133.REPS}", "the claim:"]
    meta += ["  " + x for x in lines] + ["inputs:"]
    meta += [f"  scripts/{n} sha256 {h}" for n, h in IMPORTED_SHA256.items()]
    meta += [f"  {rfile.name} sha256 {RANGES_SHA256}"]
    meta += [f"  {p.relative_to(out_root)} sha256 {h}" for p, h in used.items()]
    meta += ["files:"] + [f"  {n} sha256 {sha256_file(out_dir / n)}" for n in files]
    s97.write_new(out_dir / "meta.txt", "\n".join(meta) + "\n")
    print("\nTHE RANGE TEST (DECISIONS D129.5), RUN ONCE PER PERIOD.")
    print("\n".join(lines))
    print(f"wrote {out_dir}; run time {time.time() - t0:.0f} s")
    return 0


# ------------------------------------------------------------------ --gate (spent data only)

def checked_text(path, want):
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != want:
        raise SystemExit(f"STOP: {path} does not have its recorded SHA-256")
    return data.decode("utf-8")


def gate_a():
    """The core against session 133's winner_coverage.csv. Returns (comparison, recomputed text)."""
    recorded = checked_text(S133_DIR / "winner_coverage.csv", S133_WINNERS_SHA256)
    tables = {(r["candidate"], r["airport"], r["scoring_period"]): (float(r["p10"]), float(r["p90"]))
              for r in csv.DictReader(io.StringIO(checked_text(S133_DIR / "tables.csv", S133_TABLES_SHA256)))
              if r["cell"] == "all"}
    daily = s133.load_daily()
    data = {"hourly": {ic: s133.load_hourly(ic)[0] for ic in s133.DEV}, "daily_max": daily}
    rng = np.random.default_rng(s133.SEED)
    out = []
    for output, cand, twin in (("hourly", "T1", "RT1"), ("daily_max", "M1", "RM1")):
        for ic in s133.DEV:
            for p in s133.SCORING:
                H = data[output][ic]
                m = H["period"] == p
                X = {"day": H["day"][m], "y": H["obs"][m], "centre": H["curve"][m], "ref_centre": H["raw"][m]}
                c = score_cell(rng, X, tables[(cand, ic, p)], tables[(twin, ic, p)])
                out.append([output, cand, ic, p, c["n"], c["days"], c["coverage"], c["ci_low"], c["ci_high"],
                            c["ci_low"] <= s133.NOMINAL <= c["ci_high"], c["mean_width"], c["interval_score"], twin,
                            c["reference_coverage"], c["reference_mean_width"], c["reference_interval_score"]])
    text = s97.csv_text(recorded.split("\n", 1)[0].split(","), [[s97.fmt(v) for v in r] for r in out])
    return s129.compare_csv("winner_coverage", recorded, text, ["output", "airport", "period"]), text, text == recorded


PATH_COLS = ["icao", "look", "output", "n", "coverage", "mean_width", "interval_score", "reference_coverage",
             "reference_mean_width", "reference_interval_score"]


def direct_figures(pairs):
    """Gate (b)'s other side: straight from session 112's prediction files (status scored) and session
    107's days file (common true), with the score written out again and no function of the path used."""
    days_text = checked_text(s129.s106.PROCESSED / "session107_claim_days.csv", s129.S107_DAYS_SHA256)
    days = list(csv.DictReader(io.StringIO(days_text)))
    out = {}
    for ic in s129.s106.CLAIM:
        pred = [r for r in s129.read_gz(s129.PRED_DIR / f"pred_{ic}.csv.gz", s129.GATE_PRED[ic])
                if r["status"] == "scored"]
        pred.sort(key=lambda r: (r["cycle_utc"], int(r["lead"])))
        for r in pred:
            s129.gate_time(r["valid_utc"])
        for look in ("A", "B"):
            hourly = [(r["obs"], r["curve"], r["raw_gfs"]) for r in pred if r["period"] == look]
            daily = sorted((r["local_date"], r["obs_max"], r["curve_max"], r["raw_gfs_max"]) for r in days
                           if r["icao"] == ic and r["look"] == look and r["common"] == "true")
            for output, got in (("hourly", hourly), ("daily_max", [d[1:] for d in daily])):
                y, curve, raw = np.array([[float(v) for v in r] for r in got]).T
                fig = []
                for centre, kind in ((curve, "range"), (raw, "reference")):
                    p10, p90 = pairs[(ic, output, kind)]
                    lo, hi = centre + p10, centre + p90
                    score = (hi - lo) + 10.0 * np.maximum(lo - y, 0.0) + 10.0 * np.maximum(y - hi, 0.0)
                    fig += [float(np.mean((y >= lo) & (y <= hi))), float(np.mean(hi - lo)), float(np.mean(score))]
                out[(ic, look, output)] = [len(got)] + fig
    return out


def gate_b(pairs, log=print):
    """The whole path on synthetic logs. Returns (path rows, differences, cells compared)."""
    tmp = Path(tempfile.mkdtemp(prefix="session139_gate_"))
    if ROOT in tmp.resolve().parents:
        raise SystemExit("STOP: the temporary folder is inside the repo")
    rows = []
    try:
        repo = tmp / "synthetic-live"
        repo.mkdir()
        s129.build_synthetic_logs(repo, log)
        obs = {ic: s129.TableObs({s129.gate_time(r["valid_utc"]): s97.fval(r["obs"]) for r in
                                  s129.read_gz(s129.PRED_DIR / f"obs_{ic}.csv.gz", s129.GATE_OBS[ic])}, s129.GATE_LIMIT)
               for ic in s129.s106.CLAIM}
        for look, t0, t1 in s129.s106.LOOKS:
            setup = s129.gate_setup(look, t0, t1)
            inv = s129.inventory(repo, setup)
            if not inv["passes"]:
                raise SystemExit("STOP: the inventory of the synthetic logs fails")
            results = [s129.score_airport(a, inv["rows"][a.icao], obs[a.icao], setup, set(inv["info"]))
                       for a in setup.airports]
            rows += score_period(results, look, pairs)[0]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    direct = direct_figures(pairs)
    diffs, compared = [], 0
    for r in rows:
        want = direct.pop((r["icao"], r["period"], r["output"]))
        for c, w in zip(PATH_COLS[3:], want):
            compared += 1
            if r[c] != w:
                diffs.append(f"{r['icao']} {r['period']} {r['output']} {c}: path {r[c]!r}, direct {w!r}")
    diffs += [f"{k}: not scored by the path" for k in direct]
    return rows, diffs, compared


def run_gate():
    t0 = time.time()
    print(f"SESSION 139 --gate (spent data and synthetic logs only), start {stamp(s129.now_utc())}; {s133.versions()}")
    print(GATE_LABEL)
    if GATE_DIR.exists():
        raise Refusal(f"{GATE_DIR} already exists; the gate does not overwrite it")
    pairs = load_pairs()
    (compared, equal, diffs, n_rec, n_got), text_a, same = gate_a()
    ok_a = not diffs and n_rec == n_got == 24
    line_a = (f"GATE (a): {'PASS' if ok_a else 'FAIL'}: session 133's winner_coverage.csv, rows {n_rec} recorded, {n_got} "
              f"recomputed; cells compared {compared}, equal {equal}; whole file byte-equal: {same}")
    print(line_a, flush=True)
    rows, diffs_b, cells = gate_b(pairs)
    ok_b = not diffs_b and len(rows) == 24
    line_b = (f"GATE (b): {'PASS' if ok_b else 'FAIL'}: the whole path on synthetic logs against the direct computation, "
              f"rows {len(rows)}, cells compared {cells}, different {len(diffs_b)}")
    print(line_b)
    path_text = s97.csv_text(PATH_COLS, [[cell_text(r["period"] if c == "look" else r[c]) for c in PATH_COLS]
                                         for r in rows])
    GATE_DIR.mkdir(parents=True)
    s97.write_new(GATE_DIR / "winner_coverage_recomputed.csv", text_a)
    s97.write_new(GATE_DIR / "claim_path.csv", path_text)
    lines = ["Session 139's gate of scripts/session139_range_score.py (DECISIONS D129.9, D134.7).", GATE_LABEL,
             f"run {stamp(s129.now_utc())}; script SHA-256 {sha256_file(SCRIPT)}; {s133.versions()}",
             *(f"imported scripts/{n} sha256 {h}" for n, h in IMPORTED_SHA256.items()),
             f"gfs_ranges.csv sha256 {RANGES_SHA256}", "", line_a, line_b,
             *(f"DIFFERENT (a): {d}" for d in diffs[:100]), *(f"DIFFERENT (b): {d}" for d in diffs_b[:100]), "files:",
             *(f"  {n} sha256 {sha256_file(GATE_DIR / n)}" for n in ("winner_coverage_recomputed.csv", "claim_path.csv"))]
    s97.write_new(GATE_DIR / "comparison.txt", "\n".join(lines) + "\n")
    print(f"wrote {GATE_DIR.relative_to(ROOT)} (3 files); run time {time.time() - t0:.0f} s")
    return 0 if ok_a and ok_b else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--gate", action="store_true", help="spent data and synthetic logs only")
    g.add_argument("--score", metavar="LIVE_CLONE", help="the look (D129.9); needs --period and --first-v17-cycle")
    ap.add_argument("--period", choices=("A", "B"))
    ap.add_argument("--first-v17-cycle", help="YYYYMMDDHH from a DECISIONS entry (D103.10), or none")
    a = ap.parse_args(argv)
    try:
        if a.gate:
            return run_gate()
        if a.period is None or a.first_v17_cycle is None:
            raise Refusal("--score needs --period and --first-v17-cycle")
        return run_score(a)
    except Refusal as e:
        print(f"REFUSED: {e}")
        return 2
    except s129.GitError as e:
        print(f"STOP: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
