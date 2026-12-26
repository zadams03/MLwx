"""Session 139: stage E's six claim airports (DECISIONS D134.5).

Modes, each run once (the files are written with mode "x"):

  --eligible   The 30 pool airports: session 135's pool (the 37 airports of F153.6 less LFPB) less the
               six of its draw.csv. Per airport: the two observation percentages, copied from session
               135's eligibility.csv; and the count of complete-case rows valid before
               2025-08-01T00:00Z in each of the 184 cells (cycle hours 0, 6, 12, 18 by leads 3 to 48) of
               its two GFS tables in ../MLwx-live-build/tables/. Eligible: both percentages at least 90,
               and every cell at least 1,200. Writes data/processed/session139_draw/eligibility.csv and
               its meta file.
  --draw       Session 135's `draw` function, unchanged, with random.Random(20261226). Writes draw.csv
               and its meta file, which records the draw as printed.

Counts only (D104.8, D134.5(b)): of each table row only the columns cycle_hour, lead, valid_utc and
complete_case are used; no temperature, observation or error is read as a value. Each table's SHA-256 is
checked first against data/processed/session111_new_tables.csv, whose own SHA-256 is checked through
mlwx.records. Session 135's draw script is imported read only after its SHA-256 is checked.

No em-dashes in any text here (D76.6).
"""

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import multiprocessing
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
S135_SHA256 = "600c80f9741c3a8a9c983605b492933894fd112d2d696ef5c79e0e4e79fe924b"      # session 139, Step 0
if hashlib.sha256((SCRIPTS / "session135_aifs_draw.py").read_bytes()).hexdigest() != S135_SHA256:
    raise SystemExit("stop: scripts/session135_aifs_draw.py's SHA-256 is not the recorded value")
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "src"))
import session135_aifs_draw as d135  # noqa: E402

from mlwx import records  # noqa: E402

OUT = ROOT / "data" / "processed" / "session139_draw"
ELIG, DRAW = OUT / "eligibility.csv", OUT / "draw.csv"
S135_ELIG_SHA256 = "44f3115aa45a67540790e3a6922c762c9fcb0e35a4729c71ce8bbaf14d45743c"  # session 139, Step 0
S135_DRAW_SHA256 = "4db7d1743b2375b2dc5a3629b0f565d73c2ceb17737a7e0a3019cac56b863f13"  # session 139, Step 0
TABLES = ROOT.parent / "MLwx-live-build" / "tables"

SEED = 20261226                                         # D134.5(d)
CUTOFF = "2025-08-01T00:00Z"                            # D134.5(b); times are zero-padded, so text order is time order
MIN_ROWS = 1200                                         # D104.7, D134.5(b)
MIN_PCT = 90.0                                          # D130.7(b)
CELLS = [(h, n) for h in (0, 6, 12, 18) for n in range(3, 49)]        # the 184 cells
WORKERS = 4
ELIG_COLS = ["icao", "stratum", "pct_window", "pct_year", "smallest_cell_rows", "smallest_cell", "largest_cell_rows",
             "cells_below_1200", "obs_ok", "cells_ok", "eligible", "reason"]


def pool():
    """D134.5(a): the 30 airports, sorted, with session 135's eligibility rows."""
    for p, want in ((d135.ELIG, S135_ELIG_SHA256), (d135.DRAW, S135_DRAW_SHA256)):
        if d135.sha256_file(p) != want:
            raise SystemExit(f"stop: {p}'s SHA-256 is not the recorded value")
    airports, n_pass, _ = d135.pool()
    drawn = [r["icao"] for r in d135.read_csv(d135.DRAW)]
    out = [a for a in airports if a not in drawn]
    if n_pass != 37 or len(drawn) != 6 or len(out) != 30:
        raise SystemExit(f"stop: {n_pass} onboarded, {len(drawn)} drawn, pool {len(out)}: not 37, 6 and 30")
    return out, {r["icao"]: r for r in d135.read_csv(d135.ELIG)}


def count_table(path, cutoff=CUTOFF):
    """{(cycle hour, lead): complete-case rows valid before the cutoff}, from four columns only."""
    out = Counter()
    with gzip.open(path, "rt", newline="") as f:
        rd = csv.reader(f)
        head = next(rd)
        ch, ld, va, cc = (head.index(c) for c in ("cycle_hour", "lead", "valid_utc", "complete_case"))
        for r in rd:
            if r[cc] not in ("true", "false") or len(r[va]) != len(cutoff):
                raise SystemExit(f"stop: {Path(path).name}: unexpected complete_case or valid_utc text")
            if r[cc] == "true" and r[va] < cutoff:
                out[(int(r[ch]), int(r[ld]))] += 1
    return out


def count_airport(job):
    """One airport's 184 counts from its two tables, each checked against its recorded SHA-256."""
    icao, files = job
    total = Counter()
    for name, want in files:
        if d135.sha256_file(TABLES / name) != want:
            raise SystemExit(f"stop: {name}'s SHA-256 is not session 111's")
        total += count_table(TABLES / name)
    return icao, {c: total[c] for c in CELLS}


def judge(pct_window, pct_year, cells):
    """D134.5(b). Returns (obs_ok, cells_ok, reason)."""
    low = [c for c in CELLS if cells[c] < MIN_ROWS]
    reasons = [f"{k} {v:.2f} < 90" for k, v in (("window", pct_window), ("year", pct_year)) if v < MIN_PCT]
    obs_ok = not reasons
    if low:
        reasons.append(f"{len(low)} of 184 cells below {MIN_ROWS}")
    return obs_ok, not low, "; ".join(reasons)


def run_eligible():
    if ELIG.exists():
        raise SystemExit(f"stop: {ELIG} exists; eligibility is written once")
    airports, s135 = pool()
    new = records.new_tables()
    jobs = []
    for a in airports:
        mine = sorted(v for k, v in new.items() if k[0] == a)
        if len(mine) != 2:
            raise SystemExit(f"stop: {a} does not have two recorded tables")
        jobs.append((a, mine))
    with multiprocessing.Pool(WORKERS) as p:
        counts = dict(p.map(count_airport, jobs, chunksize=1))
    print(f"== --eligible: pool {len(airports)} airports")
    rows = []
    for a in airports:
        e, cells = s135[a], counts[a]
        obs_ok, cells_ok, why = judge(float(e["pct_window"]), float(e["pct_year"]), cells)
        small = min(CELLS, key=lambda c: cells[c])
        rows.append([a, e["stratum"], e["pct_window"], e["pct_year"], cells[small], f"{small[0]:02d}z lead {small[1]}",
                     max(cells.values()), sum(v < MIN_ROWS for v in cells.values()), int(obs_ok), int(cells_ok),
                     int(obs_ok and cells_ok), why])
        print(f"  {a:5s} {e['stratum']:14s} window {e['pct_window']} year {e['pct_year']} smallest cell "
              f"{cells[small]} {'eligible' if obs_ok and cells_ok else 'NOT ELIGIBLE: ' + why}")
    off_grid = [a for a in airports if s135[a]["grid_ok"] != "1"]
    per = {s: sum(1 for r in rows if r[1] == s and r[10]) for s, _ in d135.STRATA}
    data = d135.csv_bytes(ELIG_COLS, rows)
    OUT.mkdir(parents=True, exist_ok=True)
    d135.write_new(ELIG, data)
    meta = ["eligibility.csv: D134.5(b) for stage E's 30 pool airports (D134.5(a)). Counts only.",
            f"written {dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ} by scripts/session139_stage_e_draw.py --eligible",
            f"sha256 {hashlib.sha256(data).hexdigest()}", f"rows {len(rows)}", f"python {sys.version.split()[0]}",
            f"script sha256 {d135.sha256_file(__file__)}", f"session 135 draw script (imported) sha256 {S135_SHA256}",
            f"input {d135.ELIG.relative_to(ROOT)} sha256 {S135_ELIG_SHA256}",
            f"input {d135.DRAW.relative_to(ROOT)} sha256 {S135_DRAW_SHA256}",
            f"input {records.NEW_TABLES_FILE.relative_to(ROOT)} sha256 {d135.sha256_file(records.NEW_TABLES_FILE)}",
            f"input ../MLwx-live-build/tables/: {2 * len(jobs)} files, each equal to its sha256 in that list",
            "columns used of each table: cycle_hour, lead, valid_utc, complete_case",
            f"eligible: pct_window >= 90 and pct_year >= 90 and each of 184 cells >= {MIN_ROWS} complete-case rows valid "
            f"before {CUTOFF}",
            f"airports off AIFS's grid in session 135's check: {off_grid or 'none'}",
            "eligible per stratum: " + ", ".join(f"{s} {n}" for s, n in per.items())]
    d135.write_new(OUT / "eligibility.csv.meta.txt", ("\n".join(meta) + "\n").encode())
    print(f"eligible per stratum: {per}; off AIFS's grid: {off_grid or 'none'}")


def run_draw():
    if DRAW.exists():
        raise SystemExit(f"stop: {DRAW} exists; the draw runs once (D134.5(d))")
    rows = d135.read_csv(ELIG)
    if len(rows) != 30:
        raise SystemExit(f"stop: eligibility.csv has {len(rows)} rows")
    lines = []

    def log(s):
        print(s, flush=True)
        lines.append(s)

    print("== --draw (D134.5(c), (d)), run once")
    drawn = d135.draw(rows, SEED, log)
    log(f"STAGE E'S CLAIM AIRPORTS ({len(drawn)}): {[a for a, _, _ in drawn]}")
    used = set(d135.RECORD12) | {r["icao"] for r in d135.read_csv(d135.DRAW)}
    if len(drawn) != 6 or len(used) != 18 or used & {a for a, _, _ in drawn}:
        raise SystemExit("stop: not six airports outside the 18 already used for AIFS")
    data = d135.csv_bytes(d135.DRAW_COLS, [[k, a, s, h] for k, (a, s, h) in enumerate(drawn, start=1)])
    d135.write_new(DRAW, data)
    meta = ["draw.csv: stage E's six claim airports (D134.5(c), (d)).",
            f"written {dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ} by scripts/session139_stage_e_draw.py --draw",
            f"sha256 {hashlib.sha256(data).hexdigest()}", f"python {sys.version.split()[0]}",
            f"random.Random({SEED}), one generator; strata {d135.STRATA}; session 135's draw function, unchanged",
            f"script sha256 {d135.sha256_file(__file__)}", f"session 135 draw script (imported) sha256 {S135_SHA256}",
            f"input {ELIG.relative_to(ROOT)} sha256 {d135.sha256_file(ELIG)}", "the draw as printed:"]
    d135.write_new(OUT / "draw.csv.meta.txt", ("\n".join(meta + ["  " + s for s in lines]) + "\n").encode())


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--eligible", action="store_true")
    g.add_argument("--draw", action="store_true")
    run_eligible() if ap.parse_args().eligible else run_draw()


if __name__ == "__main__":
    main()
