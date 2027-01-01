"""Session 144: the base tables of the monthly AIFS refit (DECISIONS D140.4, D140.7).

Offline. It builds, for the 49 live airports, every AIFS input row from cycle 2025-02-26 00z to 2026-12-31 18z (leads 6
to 48 every 6 hours), from the values the three pulls saved, with the live tool's own feature code (aifs.features and the
airport's elevation constants, as aifs.build_rows), and the observation of every valid hour up to 2026-07-31T23:00Z, from
the committed raw IEM files by the record's pairing. Cycles before 2026-07-30 00z come from the first or the second pull,
whichever holds the airport; later ones from the third. Nothing is filled: a cycle or row that cannot be made is listed.

Modes:
  --build   writes ../MLwx-aifs-live-build/base/ (rows/, obs_base.csv.gz, manifest.txt), data/processed/
            session144_aifs_base.csv and its meta file, each once
  --gate    (a) the saved AIFS tables of the 12 stage E airports against the base; (b) 2026-07 refitted at EGLC and EHAM
            from the base, against the saved baselines; (c) the smallest cell of a refit at 2026-08-01

No observation valid from 2026-08-01 on is read, and no error is computed (D139.11(k)). Only counts and hashes are printed.
"""

import argparse
import csv
import datetime as dt
import gzip
import os
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mlwx import aifs, aifs_monthly as monthly, aifs_refit, baseline, config, observations, tables  # noqa: E402

BESIDE = ROOT.parent
PULLS = (BESIDE / "MLwx-aifs-pull", BESIDE / "MLwx-aifs-pull2")     # read only
PULL3 = BESIDE / "MLwx-aifs-pull3"                                  # read only from this session's Step 3 on (D140.3)
OUT = BESIDE / "MLwx-aifs-live-build" / "base"
PROCESSED = ROOT / "data" / "processed"
SUMMARY = PROCESSED / "session144_aifs_base.csv"
SUMMARY_COLS = ["airport", "file", "rows", "first_cycle", "last_cycle", "sha256"]
FIRST, LAST = aifs.FIRST_CYCLE, dt.datetime(2026, 12, 31, 18)
PULL3_FROM = dt.datetime(2026, 7, 30)
LAST_OBS = dt.datetime(2026, 7, 31, 23)
OBS_PIECES = ("2025-01-01_2025-12-31", "2026-01-01_2026-07-31")
EXPECTED_ROWS = 21568                                               # 674 days, 2,696 cycles, 8 leads (planning chat)
DEV = ("EGLC", "LFPG", "KDSM", "YSDU", "KRNO", "KSFO")
CLAIM = ("EHAM", "KMIA", "KSEA", "OEJN", "WSSS", "SAEZ")
SAVED_ROWS = 199632                                                 # F188.1


def read_gz(path):
    with gzip.open(path, "rt", newline="") as f:
        return list(csv.DictReader(f))


def all_cycles():
    n = int((LAST - FIRST) / (6 * aifs.HOUR)) + 1
    return [FIRST + k * 6 * aifs.HOUR for k in range(n)]


def first_pull_of(icao):
    have = [p for p in PULLS if any(p.glob(f"*/aifs_{icao}.csv.gz"))]
    if not have:
        raise SystemExit(f"stop: {icao} is in neither the first nor the second pull")
    return have[0]


def pulled_cycles(icao):
    """{cycle: aifs.CycleValues with this airport only}, from the finished chunks. A message held twice must have equal
    values."""
    by = {}
    for pull, third in ((first_pull_of(icao), False), (PULL3, True)):
        for done in sorted(pull.glob("*/done.txt")):
            path = done.parent / f"aifs_{icao}.csv.gz"
            if not path.exists():
                continue
            man = {r["msg"]: r for r in read_gz(done.parent / "manifest.csv.gz")}
            for r in read_gz(path):
                c = tables.parse_time(r["cycle"])
                if (c >= PULL3_FROM) != third:
                    continue
                cv = by.setdefault(c, aifs.CycleValues(c, {}, {}, None))
                k, m = (int(r["step"]), r["param"]), man[r["msg"]]
                four = [float(r[f"v{j}"]) for j in range(1, 5)]
                if k in cv.values and (cv.values[k][icao], cv.process[k]) != (four, m["generatingProcessIdentifier"]):
                    raise SystemExit(f"stop: {icao} {c} {k}: held twice with different values")
                if cv.grid not in (None, m["grid"]):
                    raise SystemExit(f"stop: {icao} {c}: one cycle on two grids")
                cv.values[k], cv.process[k], cv.grid = {icao: four}, m["generatingProcessIdentifier"], m["grid"]
    return by


def airport_rows(icao):
    """(icao, table bytes, rows, first cycle, last cycle, missing)."""
    a = next(x for x in aifs.load_airports() if x.icao == icao)
    pulled, lines, missing, used = pulled_cycles(icao), [",".join(aifs.ROW_COLUMNS)], [], []
    for c in all_cycles():
        cv = pulled.get(c)
        gaps = [n for n in aifs.STEPS if cv is None or any(k not in cv.values for k in aifs.row_messages(n))]
        if gaps:
            missing.append(f"{icao} {tables.iso(c)}: leads {gaps}")
            if len(gaps) < len(aifs.STEPS):
                raise SystemExit(f"stop: {icao} {c}: some leads only; no rule for it")
            continue
        rows = aifs.build_rows([a], cv)[icao]
        lines += [",".join(monthly.row_values(r, c)) for _, r in sorted(rows.items())]
        used.append(c)
    return icao, tables.table_bytes(lines), len(lines) - 1, min(used), max(used), missing


def raw_obs_path(station, piece):
    return ROOT / "data" / "raw" / f"iem_asos_{station}_{piece}_routine.csv"


def airport_obs(icao):
    """(icao, lines, valid hours, hours without an observation). The record's pairing (ReportSet(live=False))."""
    a = next(x for x in config.load_airports(config.GFS) if x.icao == icao)
    reports = []
    for piece in OBS_PIECES:
        reports += observations.parse_reports(raw_obs_path(a.station, piece).read_text(), a.station, observations.new_stats())
    obs = observations.ReportSet(reports)
    valids = sorted({v for c in all_cycles() for v in (c + n * aifs.HOUR for n in aifs.STEPS) if v <= LAST_OBS})
    lines, empty = [], 0
    for v in valids:
        o, t = obs.nearest(v)
        empty += o is None
        lines.append(f"{icao},{tables.iso(v)},{tables.fmt(o)},{'' if t is None else tables.iso(t)}")
    return icao, lines, len(valids), empty


def build():
    for p in (OUT, SUMMARY, Path(str(SUMMARY) + ".meta.txt")):
        if p.exists():
            raise SystemExit(f"stop: {p} is already there; it is written once")
    t, airports = time.time(), config.load_airports(config.GFS)
    icaos = [a.icao for a in airports]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        res = list(ex.map(airport_rows, icaos))
        obs = list(ex.map(airport_obs, icaos))
    missing = [m for r in res for m in r[5]]
    total = sum(r[2] for r in res)
    print(f"cycles {len(all_cycles())}, days {len({c.date() for c in all_cycles()})}; rows per airport "
          f"{sorted({r[2] for r in res})}, in all {total:,}; cycles or rows not there: {len(missing)}")
    for m in missing[:20]:
        print("  " + m)
    if missing or any(r[2] != EXPECTED_ROWS for r in res):
        raise SystemExit("stop: not the expected rows; nothing was written")
    (OUT / "rows").mkdir(parents=True)
    files = {monthly.rows_file(r[0]): r[1] for r in res}
    files[monthly.OBS_FILE] = tables.table_bytes([",".join(monthly.OBS_COLUMNS)] + [x for o in obs for x in o[1]])
    for name, body in files.items():
        tables.write_new_file(OUT / name, body)
    text = baseline.manifest_text({n: tables.sha256_bytes(b) for n, b in files.items()})
    tables.write_new_file(OUT / baseline.MANIFEST_NAME, text.encode("ascii"))
    sha = baseline.manifest_sha256(text)
    n_obs, n_empty = sum(o[2] for o in obs), sum(o[3] for o in obs)
    rows = [[r[0], monthly.rows_file(r[0]), r[2], tables.iso(r[3]), tables.iso(r[4]), tables.sha256_bytes(r[1])] for r in res]
    rows.append(["all", monthly.OBS_FILE, n_obs, "", "", tables.sha256_bytes(files[monthly.OBS_FILE])])
    body = monthly.csv_bytes(SUMMARY_COLS, rows)
    tables.write_new_file(SUMMARY, body)
    meta = ["session144_aifs_base.csv: the files of the base tables of the monthly AIFS refit (DECISIONS D140.4), in "
            "../MLwx-aifs-live-build/base/, outside the repo",
            f"by scripts/session144_aifs_base.py --build, SHA-256 {tables.sha256_file(__file__)}",
            f"written {dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%MZ}",
            f"manifest.txt sha256 {sha}",
            f"rows: cycles {tables.iso(FIRST)} to {tables.iso(LAST)}, leads 6 to 48 every 6 hours; cycles before "
            f"{tables.iso(PULL3_FROM)} from the first or the second pull, whichever holds the airport, later ones from the third",
            f"observations: {n_obs} airport and hour pairs, {n_empty} of them empty; valid up to {tables.iso(LAST_OBS)}; the "
            "record's pairing; the row 'all' of the csv counts them in its rows column",
            f"session144_aifs_base.csv sha256 {tables.sha256_bytes(body)}"]
    for p in (*PULLS, PULL3):
        meta.append(f"input ../{p.name} (read only): meta.txt sha256 {tables.sha256_file(p / 'meta.txt')}, verify.txt sha256 "
                    f"{tables.sha256_file(p / 'verify.txt')}")
    meta += [f"input data/raw/{p.name} sha256 {tables.sha256_file(p)}"
             for a in airports for p in (raw_obs_path(a.station, q) for q in OBS_PIECES)]
    tables.write_new_file(Path(str(SUMMARY) + ".meta.txt"), ("\n".join(meta) + "\n").encode("ascii"))
    size = sum(len(b) for b in files.values())
    print(f"wrote {len(files)} files and manifest.txt, {size / 1e6:.1f} MB; manifest SHA-256 {sha}")
    print(f"observations: {n_obs:,} airport and hour pairs, {n_empty:,} empty ({time.time() - t:.0f} s)")


# ------------------------------------------------------------------ the gates

def saved_path(icao):
    return (PROCESSED / "session136_aifs" / f"aifs_dev_{icao}.csv.gz" if icao in DEV else
            PROCESSED / "session141_stage_e" / f"aifs_claim_{icao}.csv.gz")


def gate_a(icao):
    """(icao, saved rows, rows equal in every shared column, observations equal)."""
    base = {(r["cycle_utc"], r["lead"]): r for r in read_gz(OUT / monthly.rows_file(icao))}
    obs = {r["valid_utc"]: r for r in read_gz(OUT / monthly.OBS_FILE) if r["airport"] == icao}
    n = same = obs_same = 0
    saved = read_gz(saved_path(icao))
    shared = [c for c in saved[0] if c in aifs.ROW_COLUMNS]
    if len(shared) != len(aifs.ROW_COLUMNS) - 2 or "gpi" not in saved[0]:     # airport is "station" there, process is "gpi"
        raise SystemExit(f"stop: {icao}: {len(shared)} shared columns")
    for r in saved:
        b, o = base[(r["cycle_utc"], r["lead"])], obs[r["valid_utc"]]
        n += 1
        same += all(b[c] == r[c] for c in shared) and b["process"] == r["gpi"]
        obs_same += (o["obs_c"], o["report_utc"]) == (r["obs_tmpc"], r["obs_time_utc"])
    return icao, n, same, obs_same


def saved_baselines(icao, month):
    path = BESIDE / "MLwx-stagee" / f"{'screen' if icao in DEV else 'look'}_pred_{icao}.csv.gz"
    return {(tables.parse_time(r["cycle_utc"]), int(r["lead"])): float(r["aifs_baseline"]) for r in read_gz(path)
            if r["cycle_utc"].startswith(month) and r["aifs_baseline"] != ""}


def compare_baselines(models, icao, rows, want):
    """(rows, rows equal to the saved baselines)."""
    x = {(c, n): v for c, n, v in rows}
    return len(want), sum(models.baseline(icao, c.hour, n, x[(c, n)], x[(c, n)][0]) == v for (c, n), v in want.items())


def gate():
    ok, t = True, time.time()
    base = monthly.Base(OUT)
    print(f"base checked against its manifest {base.manifest_sha}")
    with ProcessPoolExecutor(6) as ex:
        res = list(ex.map(gate_a, DEV + CLAIM))
    for icao, n, same, obs_same in res:
        print(f"  (a) {icao}: saved rows {n}, equal in every shared column {same}, observations equal {obs_same}")
    good = sum(r[1] for r in res) == SAVED_ROWS and all(r[1] == r[2] == r[3] for r in res)
    print(f"GATE (a): {sum(r[1] for r in res):,} rows at {len(res)} airports: {'PASS' if good else 'FAIL'}")
    ok &= good
    two = ("EGLC", "EHAM")
    rows, observed = base.rows(two), base.observed(two)
    good = True
    with tempfile.TemporaryDirectory() as tmp:
        aifs_refit.refit("2026-07", {i: (rows[i], observed[i]) for i in two}, tmp, log=lambda x: print("  (b) " + x))
        models = aifs_refit.MonthModels(Path(tmp) / "2026-07")
        for i in two:
            n, same = compare_baselines(models, i, rows[i], saved_baselines(i, "2026-07"))
            good &= n == same == 956
            print(f"  (b) {i}: saved baselines of 2026-07 {n}, equal {same}")
    print(f"GATE (b): {'PASS' if good else 'FAIL'}")
    ok &= good
    icaos = [a.icao for a in aifs.load_airports()]
    rows, observed = base.rows(icaos), base.observed(icaos)
    low = sorted((min(map(len, aifs_refit.training_cells(rows[i], observed[i], "2026-08").values())), i) for i in icaos)
    good = low[0] == (366, "RCSS") and low[1][0] >= 495 and len(low) == 49
    print(f"GATE (c): smallest cell of a refit at 2026-08-01: {low[0][0]} at {low[0][1]}, then {low[1][0]} at {low[1][1]}: "
          f"{'PASS' if good else 'FAIL'}")
    ok &= good
    print(f"GATES {'PASS' if ok else 'FAIL'} ({time.time() - t:.0f} s)")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="The base tables of the monthly AIFS refit: build them once, or run the gates.")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--build", action="store_true")
    g.add_argument("--gate", action="store_true")
    a = ap.parse_args(argv)
    return gate() if a.gate else build()


if __name__ == "__main__":
    sys.exit(main())
