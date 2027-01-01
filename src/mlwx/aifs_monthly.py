"""The monthly AIFS refit, run in the private repo MLwx-models (DECISIONS D139.3, D140.4 to D140.7).

It gathers the rows and the observations of one refit, calls aifs_refit.refit, which fits exactly as before, and packs
the models and everything they were fitted from. It computes and prints no error, and no observation value.

    python -m mlwx.aifs_monthly --run --month YYYY-MM --base DIR --store DIR --live DIR --previous DIR|none --out DIR
    python -m mlwx.aifs_monthly --check-cycle YYYYMMDDHH --base DIR
    python -m mlwx.aifs_monthly --reproduce DIR --base DIR

Where the rows come from, for each cycle, in this order (D140.4):
  1. the base tables (scripts/session144_aifs_base.py): 49 airports, cycles 2025-02-26 00z to 2026-12-31 18z;
  2. --live: a clone of MLwx-live, the file its blend pass wrote for the cycle (aifs/YYYY/MM/aifs_YYYYMMDDHH.csv);
  3. --store: this repo's own file of the same form and name;
  4. a fetch of the cycle with the live tool's code, then written to the store, once.
A file that is there but is not right is an error (exit 1), never a gap.

Observations (D140.7): for rows valid up to 2026-07-31T23:00Z the base's, paired by the record's rule; from 2026-08-01
on, IEM's routine reports fetched fresh, one request per airport, paired by the live rule. The replies are kept.

When something is missing (D140.6): on day 1 of the month a cycle that cannot be got, or fails the guard, makes the run
fail; from day 2, or for a past month, the run goes on without it and lists it. Nothing is filled. Observations that
cannot be fetched always make the run fail. No cell may have fewer rows than in the month before.

Exit codes of --run: 0 written, nothing missing; 4 written, but cycles were left out; 2 not written, something could not
be fetched (try again); 3 not written, a cell has fewer rows than the month before; 1 an error. What was fetched stays
in the store in every case.
"""

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import io
import json
import os
import sys
import tarfile
import tempfile
import time
from pathlib import Path

from . import aifs, aifs_refit, baseline, blend, gfs, observations, prediction_log, runner, tables

# The SHA-256 of the base tables' manifest.txt (D98.2); a test checks it against data/processed/session144_aifs_base.csv.meta.txt.
BASE_MANIFEST_SHA256 = "d3d253b0c7e4ae3468390411a9a6a934069a0fb22b3ee43798ba3b2d8472438a"
OBS_FILE = "obs_base.csv.gz"
OBS_COLUMNS = ["airport", "valid_utc", "obs_c", "report_utc"]
LIVE_PAIRING_FROM = dt.datetime(2026, 8, 1)          # D140.7: rows valid from here on use the live pairing
IEM_FIRST_DAY = dt.date(2026, 7, 31)                 # one day earlier, for the reports just before midnight
DAY = dt.timedelta(days=1)
USER_AGENT = "python-urllib"                         # requests name no project
MODELS_TAR, INPUTS_TAR, NOTES = "aifs-models.tar", "aifs-inputs.tar", "notes.md"
CYCLE_COLUMNS = ["cycle_utc", "source", "file", "sha256", "reason"]
REQUEST_COLUMNS = ["airport", "station", "first_day", "last_day", "query", "fetched_utc", "file", "bytes", "sha256"]
WRITTEN, NOT_FETCHED, FEWER_ROWS, WRITTEN_WITH_GAPS = 0, 2, 3, 4


class Missing(Exception):
    """Something could not be fetched: nothing is published and the run is tried again."""


class FewerRows(Exception):
    """A cell has fewer rows than in the month before: nothing is published."""


def sha(data):
    return hashlib.sha256(data).hexdigest()


# ------------------------------------------------------------------ one cycle's rows, in the live tool's file form

def row_values(r, cycle):
    """One row of aifs.build_rows as text, as blend.issue_cycle writes it."""
    return [r["airport"], prediction_log.iso(cycle), str(r["lead"]), prediction_log.iso(r["valid"])] + [
        tables.fmt(r[c]) for c in aifs.ROW_COLUMNS[4:]]


def cycle_values(airports, rows, cycle):
    return [row_values(r, cycle) for a in airports for _, r in sorted(rows[a.icao].items())]


def parse_cycle(data, cycle, airports, name):
    """{icao: [(cycle, lead, nine inputs)]} of one cycle's file. Anything not as the live tool writes it is an error."""
    rd = csv.DictReader(io.StringIO(data.decode("ascii"), newline=""))
    if rd.fieldnames != aifs.ROW_COLUMNS:
        raise ValueError(f"{name}: not the AIFS input rows' columns")
    out, seen = {a.icao: [] for a in airports}, []
    for r in rd:
        if r["cycle_utc"] != prediction_log.iso(cycle):
            raise ValueError(f"{name}: a row of cycle {r['cycle_utc']}")
        lead = int(r["lead"])
        if r["valid_utc"] != prediction_log.iso(cycle + lead * aifs.HOUR):
            raise ValueError(f"{name}: lead {lead} is valid at {r['valid_utc']}")
        x = [tables.fval(r[c]) for c in aifs.G15]
        if not all(tables.isfinite(v) for v in x):
            raise ValueError(f"{name}: {r['airport']} lead {lead} has an empty or non-finite input")
        seen.append((r["airport"], lead))
        out.setdefault(r["airport"], []).append((cycle, lead, x))
    if sorted(seen) != sorted((a.icao, n) for a in airports for n in aifs.STEPS):
        raise ValueError(f"{name}: {len(seen)} rows, not {len(airports)} airports with {len(aifs.STEPS)} leads each")
    return out


def fetch_rows(airports, cycle, fetch_aifs):
    rows = aifs.build_rows(airports, fetch_aifs(airports, cycle))
    if any(set(r) != set(aifs.STEPS) for r in rows.values()):
        raise gfs.GuardStop("AIFS: a step is missing")
    return rows


# ------------------------------------------------------------------ the base tables

def rows_file(icao):
    return f"rows/aifs_{icao}.csv.gz"


class Base:
    """The base tables, checked against their manifest, and the manifest against the recorded SHA-256."""

    def __init__(self, folder, expected=None):
        self.folder, self.expected = Path(folder), expected or BASE_MANIFEST_SHA256
        text = (self.folder / baseline.MANIFEST_NAME).read_text()
        self.manifest_sha = baseline.manifest_sha256(text)
        if self.manifest_sha != self.expected:
            raise ValueError(f"the base's manifest SHA-256 {self.manifest_sha} is not the recorded {self.expected}")
        for line in text.splitlines():
            want, name = line.split("  ", 1)
            if tables.sha256_file(self.folder / name) != want:
                raise ValueError(f"the base's {name}: SHA-256 differs from the manifest")

    def rows(self, icaos):
        """{icao: [(cycle, lead, nine inputs)]}."""
        out = aifs_refit.read_input_rows([self.folder / rows_file(i) for i in icaos])
        if set(out) != set(icaos):
            raise ValueError("the base does not hold exactly the airports asked for")
        return out

    def observed(self, icaos):
        """{icao: {valid: observation or None}}, all valid before LIVE_PAIRING_FROM."""
        out = {i: {} for i in icaos}
        with gzip.open(self.folder / OBS_FILE, "rt", newline="") as f:
            rd = csv.DictReader(f)
            if rd.fieldnames != OBS_COLUMNS:
                raise ValueError(f"{OBS_FILE}: not the expected columns")
            for r in rd:
                if r["airport"] in out:
                    out[r["airport"]][tables.parse_time(r["valid_utc"])] = tables.fval(r["obs_c"])
        if any(v >= LIVE_PAIRING_FROM for o in out.values() for v in o):
            raise ValueError(f"{OBS_FILE}: an observation from {LIVE_PAIRING_FROM:%Y-%m-%d} on")
        return out

    def cycle_lines(self, icao, cycle):
        """The airport's rows of one cycle, as text."""
        start = f"{icao},{prediction_log.iso(cycle)},"
        with gzip.open(self.folder / rows_file(icao), "rt", newline="") as f:
            return [line.rstrip("\n") for line in f if line.startswith(start)]


# ------------------------------------------------------------------ what a refit is fitted from

def cycles_after(last, month):
    """Every cycle after `last` with a lead-6 row valid before the month's first day."""
    start, out, c = aifs_refit.month_start(month), [], last + 6 * aifs.HOUR
    while c + aifs.STEPS[0] * aifs.HOUR < start:
        out.append(c)
        c += 6 * aifs.HOUR
    return out


def last_cycle(rows):
    return max(c for per in rows.values() for c, _, _ in per)


def month_before(month):
    return f"{aifs_refit.month_start(month) - DAY:%Y-%m}"


def assemble(month, base_rows, base_obs, files, replies, airports):
    """{icao: (rows, observed)} for aifs_refit.refit. files: {cycle: parse_cycle's output} of the cycles after the base;
    replies: {icao: IEM's reply}. An airport whose reply is needed and not there is an error."""
    start, out = aifs_refit.month_start(month), {}
    for a in airports:
        rows = base_rows[a.icao] + [r for c in sorted(files) for r in files[c][a.icao]]
        late = sorted({c + n * aifs.HOUR for c, n, _ in rows if LIVE_PAIRING_FROM <= c + n * aifs.HOUR < start})
        observed = dict(base_obs[a.icao])
        if late:
            reports = observations.ReportSet.from_text(replies[a.icao], a.station, live=True)
            observed.update({v: reports.nearest(v)[0] for v in late})
        out[a.icao] = (rows, observed)
    return out


def gather_cycles(cycles, airports, live, store, now, month, fetch_aifs, log):
    """The rows of every cycle after the base, in D140.4's order. Returns ({cycle: (bytes, parsed)}, [cycles.csv rows]).
    Raises Missing on day 1 if any cycle could not be got; the others are fetched and stored first."""
    got, listed, missing = {}, [], []
    for c in cycles:
        name = str(blend.aifs_path(".", c))
        source = next((s for s, root in (("live", live), ("store", store)) if blend.aifs_path(root, c).exists()), None)
        reason = ""
        if source is None:
            try:
                rows = fetch_rows(airports, c, fetch_aifs)
                prediction_log.write_once(blend.aifs_path(store, c), aifs.ROW_COLUMNS, cycle_values(airports, rows, c))
                source = "fetched"
            except (gfs.GuardStop, gfs.FetchError) as e:
                reason = f"{'guard stop' if isinstance(e, gfs.GuardStop) else 'fetch problem'}: {e}"
        if source is None:
            missing.append(c)
            listed.append([prediction_log.iso(c), "missing", "", "", reason])
            log(f"  cycle {c:%Y-%m-%dT%H}z could not be got: {reason}")
            continue
        data = blend.aifs_path(live if source == "live" else store, c).read_bytes()
        got[c] = (data, parse_cycle(data, c, airports, f"{source} {name}"))
        listed.append([prediction_log.iso(c), source, name, sha(data), ""])
    n = {s: sum(r[1] == s for r in listed) for s in ("live", "store", "fetched", "missing")}
    log(f"cycles after the base: {len(cycles)}; from MLwx-live {n['live']}, from the store {n['store']}, fetched now "
        f"{n['fetched']}, missing {n['missing']}")
    if missing and now < aifs_refit.month_start(month) + DAY:
        raise Missing(f"{len(missing)} cycle(s) could not be got on day 1 of the month; the run is tried again")
    return got, listed


def gather_observations(month, airports, fetch_obs, clock, log):
    """IEM's replies for the days from 2026-07-31 to the month's first day. Returns ({icao: text}, [requests.csv rows])."""
    start = aifs_refit.month_start(month)
    if start <= LIVE_PAIRING_FROM:
        log("observations: all in the base; IEM was asked for nothing")
        return {}, []
    replies, listed = {}, []
    for a in airports:
        try:
            text = fetch_obs(a.station, IEM_FIRST_DAY, start.date())
            runner.check_iem_reply(text, a.station)
        except observations.ObsFetchError as e:
            raise Missing(f"observations: {e}") from e
        data = text.encode("utf-8")
        replies[a.icao] = text
        listed.append([a.icao, a.station, IEM_FIRST_DAY.isoformat(), start.date().isoformat(),
                       observations.iem_query(a.station, IEM_FIRST_DAY, start.date()), f"{clock():%Y-%m-%dT%H:%MZ}",
                       f"iem/{a.icao}.csv", len(data), sha(data)])
    log(f"observations: {len(replies)} IEM requests, {sum(r[7] for r in listed) / 1e6:.1f} MB")
    return replies, listed


# ------------------------------------------------------------------ files

def csv_bytes(columns, rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(columns)
    w.writerows(rows)
    return buf.getvalue().encode("utf-8")


def csv_rows(data, columns, name):
    rd = csv.DictReader(io.StringIO(data.decode("utf-8"), newline=""))
    if rd.fieldnames != columns:
        raise ValueError(f"{name}: not the expected columns")
    return list(rd)


def tar_bytes(files):
    """{name: bytes} as a tar: equal content gives equal bytes."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.USTAR_FORMAT) as t:
        for name, data in sorted(files.items()):
            info = tarfile.TarInfo(name)
            info.size, info.mode = len(data), 0o644
            t.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def read_tar(path):
    """{name: bytes}, read into memory: nothing is unpacked onto the disk."""
    with tarfile.open(path) as t:
        return {m.name: t.extractfile(m).read() for m in t.getmembers() if m.isfile()}


def read_counts(data):
    return {(r["airport"], int(r["cycle_hour"]), int(r["lead"])): int(r["rows"])
            for r in csv_rows(data, aifs_refit.COUNT_COLUMNS, "counts.csv")}


def check_previous(previous, month, counts, log):
    """D140.6: no cell may have fewer rows than in the month before, if its models are there."""
    before = month_before(month)
    folder = None if previous is None else Path(previous) / before
    if folder is None or not folder.exists():
        log(f"the month before ({before}): no models given, so its row counts are not compared")
        return
    old = read_counts(aifs_refit.MonthModels(folder)._read("counts.csv"))
    fewer = [f"{k[0]} {k[1]:02d}z lead {k[2]}: {counts.get(k, 0)}, was {n}" for k, n in old.items() if counts.get(k, 0) < n]
    if fewer:
        raise FewerRows(f"{len(fewer)} cells have fewer rows than in {before}; first {fewer[0]}")
    log(f"the month before ({before}): none of its {len(old)} cells has fewer rows now")


def notes_text(month, manifest_sha, base_sha, commit, fitted, left_out, counts, missing, n_after):
    low = min(counts.items(), key=lambda q: (q[1], q[0]))
    lines = [f"AIFS models for {month}, refit by `python -m mlwx.aifs_monthly` (DECISIONS D139.3, D140.4 to D140.7).", "",
             f"- Models' manifest SHA-256: `{manifest_sha}`", f"- Base tables' manifest SHA-256: `{base_sha}`",
             f"- MLwx commit: `{commit}`",
             f"- Airports fitted: {len(fitted)}. Left out (a cell below {aifs_refit.MIN_ROWS} rows): "
             f"{', '.join(left_out) or 'none'}.",
             f"- Smallest cell: {low[1]} rows ({low[0][0]}, {low[0][1]:02d}z, lead {low[0][2]}).",
             f"- Cycles after the base tables: {n_after}. Missing, so not used and not filled: {len(missing) or 'none'}."]
    lines += [f"  - {c}: {why}" for c, why in missing]
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ the three modes

def run(month, base, store, live, previous, out, now=None, fetch_aifs=None, fetch_obs=None, icaos=None, expected_base=None,
        commit=None, jobs=1, log=print):
    """One month's refit. icaos: fit only these (a gate); every cycle file is still checked at all 49. Returns the exit
    code, WRITTEN or WRITTEN_WITH_GAPS; raises Missing or FewerRows, with nothing written to `out`."""
    clock = (lambda: now) if now else runner.utc_now
    now, start, out = clock(), aifs_refit.month_start(month), Path(out)
    if now < start:
        raise ValueError(f"{month} has not begun")
    if any((out / n).exists() for n in (MODELS_TAR, INPUTS_TAR, NOTES)):
        raise FileExistsError(f"{out} already holds a refit")
    airports = aifs.load_airports()
    fit = [a for a in airports if icaos is None or a.icao in icaos]
    tables_ = Base(base, expected_base)
    base_rows = tables_.rows([a.icao for a in fit])
    last = last_cycle(base_rows)
    log(f"base: manifest SHA-256 {tables_.manifest_sha}; {sum(map(len, base_rows.values()))} rows at {len(fit)} airports, "
        f"last cycle {last:%Y-%m-%dT%H}z")
    got, cycles = gather_cycles(cycles_after(last, month), airports, live, store, now, month,
                                fetch_aifs or aifs.fetch_cycle, log)
    replies, requests = gather_observations(month, fit, fetch_obs or observations.fetch_reports, clock, log)
    data = assemble(month, base_rows, tables_.observed([a.icao for a in fit]), {c: p for c, (_, p) in got.items()}, replies, fit)
    with tempfile.TemporaryDirectory() as tmp:
        manifest_sha, fitted, left_out = aifs_refit.refit(month, data, tmp, jobs=jobs, log=log)
        models = {f"{month}/{p.name}": p.read_bytes() for p in (Path(tmp) / month).iterdir()}
    counts = read_counts(models[f"{month}/counts.csv"])
    check_previous(previous, month, counts, log)
    inputs = {"cycles.csv": csv_bytes(CYCLE_COLUMNS, cycles), "requests.csv": csv_bytes(REQUEST_COLUMNS, requests)}
    inputs.update({str(blend.aifs_path(".", c)): d for c, (d, _) in got.items()})
    inputs.update({f"iem/{i}.csv": t.encode("utf-8") for i, t in replies.items()})
    missing = [(r[0], r[4]) for r in cycles if r[1] == "missing"]
    notes = notes_text(month, manifest_sha, tables_.manifest_sha, commit or runner.code_commit(), fitted, left_out, counts,
                       missing, len(cycles))
    out.mkdir(parents=True, exist_ok=True)
    for name, body in ((MODELS_TAR, tar_bytes(models)), (INPUTS_TAR, tar_bytes(inputs)), (NOTES, notes.encode("utf-8"))):
        tables.write_new_file(out / name, body)
        log(f"wrote {name}: {len(body) / 1e6:.1f} MB, SHA-256 {sha(body)}")
    log(notes)
    return WRITTEN_WITH_GAPS if missing else WRITTEN


def check_cycle(cycle, base, fetch_aifs=None, expected_base=None, log=print):
    """Fetch one cycle the base holds, as the live tool does, and compare every column at every airport. True if equal."""
    tables_, airports, t = Base(base, expected_base), aifs.load_airports(), time.time()
    sources = aifs.Sources()
    rows = fetch_rows(airports, cycle, fetch_aifs or (lambda a, c: aifs.fetch_cycle(a, c, sources)))
    took, n, same, n_base = time.time() - t, 0, 0, 0
    for a in airports:
        want = tables_.cycle_lines(a.icao, cycle)
        n_base += len(want)
        for k, (_, r) in enumerate(sorted(rows[a.icao].items())):
            n += 1
            same += k < len(want) and ",".join(row_values(r, cycle)) == want[k]
    ok = n == same == n_base == len(airports) * len(aifs.STEPS)
    log(f"cycle {cycle:%Y-%m-%dT%H}z fetched: {n} rows at {len(airports)} airports, {len(aifs.ROW_COLUMNS)} columns; the base has "
        f"{n_base}; equal in every column {same}; messages served {dict(sources.served)}, {sources.bytes / 1e6:.1f} MB, {took:.0f} s")
    log(f"CHECK-CYCLE {'PASS' if ok else 'FAIL'}")
    return ok


def reproduce(folder, base, expected_base=None, jobs=1, log=print):
    """Fit a published month again from its saved inputs and the base, offline, and compare. True if everything that must
    be equal is: counts.csv, refit.json, and every pack's uncompressed contents."""
    folder, bad = Path(folder), []
    models, inputs = read_tar(folder / MODELS_TAR), read_tar(folder / INPUTS_TAR)
    months = {n.split("/")[0] for n in models}
    if len(months) != 1:
        raise ValueError(f"{MODELS_TAR} holds {sorted(months)}, not one month")
    month = months.pop()
    mine = {n.split("/", 1)[1]: d for n, d in models.items()}
    entries = dict(reversed(line.split("  ", 1)) for line in mine[baseline.MANIFEST_NAME].decode("ascii").splitlines())
    bad += [f"{n}: not as its own manifest says" for n in sorted(set(mine) - {baseline.MANIFEST_NAME} | set(entries))
            if n not in mine or sha(mine[n]) != entries.get(n)]
    icaos = {k[0] for k in read_counts(mine["counts.csv"])}
    airports = aifs.load_airports()
    fit = [a for a in airports if a.icao in icaos]
    tables_ = Base(base, expected_base)
    base_rows = tables_.rows([a.icao for a in fit])
    cycles = csv_rows(inputs["cycles.csv"], CYCLE_COLUMNS, "cycles.csv")
    requests = csv_rows(inputs["requests.csv"], REQUEST_COLUMNS, "requests.csv")
    if [r["cycle_utc"] for r in cycles] != [prediction_log.iso(c) for c in cycles_after(last_cycle(base_rows), month)]:
        bad.append("cycles.csv does not list every cycle after the base once")
    bad += [f"{r['file']}: not the bytes the refit used" for r in cycles + requests
            if r["file"] and sha(inputs.get(r["file"], b"")) != r["sha256"]]
    files = {}
    for r in cycles:
        if r["source"] != "missing":
            c = tables.parse_time(r["cycle_utc"])
            files[c] = parse_cycle(inputs[r["file"]], c, airports, r["file"])
    replies = {r["airport"]: inputs[r["file"]].decode("utf-8") for r in requests}
    data = assemble(month, base_rows, tables_.observed([a.icao for a in fit]), files, replies, fit)
    with tempfile.TemporaryDirectory() as tmp:
        manifest_sha, _, _ = aifs_refit.refit(month, data, tmp, jobs=jobs, log=lambda *_: None)
        again = {p.name: p.read_bytes() for p in (Path(tmp) / month).iterdir()}
    if set(again) != set(mine):
        bad.append(f"the refit gives {len(again)} files, the tar holds {len(mine)}")
    packs = same = 0
    for name in sorted(set(again) & set(mine) - {baseline.MANIFEST_NAME}):
        if name.endswith(".json.gz"):
            packs += 1
            equal = gzip.decompress(again[name]) == gzip.decompress(mine[name])
            same += equal
        else:
            equal = again[name] == mine[name]
        if not equal:
            bad.append(f"{name} differs")
    log(f"reproduce {month}: {len(fit)} airports, {len(files)} cycles after the base, {len(replies)} IEM replies; model packs "
        f"{packs}, equal in contents {same}; counts.csv equal {again['counts.csv'] == mine['counts.csv']}")
    log(f"manifest SHA-256: in the tar {sha(mine[baseline.MANIFEST_NAME])}, here {manifest_sha} (may differ: gzip's own bytes)")
    for x in bad[:20]:
        log(f"  {x}")
    log(f"REPRODUCE {'FAIL' if bad else 'PASS'}")
    return not bad


def main(argv=None):
    ap = argparse.ArgumentParser(description="The monthly AIFS refit: run it, check one fetched cycle, or repeat a month.")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--run", action="store_true")
    g.add_argument("--check-cycle", metavar="YYYYMMDDHH")
    g.add_argument("--reproduce", metavar="DIR", help="folder with a month's aifs-models.tar and aifs-inputs.tar")
    ap.add_argument("--base", required=True, help="folder of the base tables")
    ap.add_argument("--month", help="--run: YYYY-MM")
    ap.add_argument("--store", help="--run: folder that holds aifs/ (this repo); fetched cycles are added to it")
    ap.add_argument("--live", help="--run: a clone of MLwx-live, read only")
    ap.add_argument("--previous", help="--run: folder that holds the month before's models (YYYY-MM/), or none")
    ap.add_argument("--out", help="--run: where the two tars and the notes go")
    a = ap.parse_args(argv)
    jobs = os.cpu_count() or 1
    observations.USER_AGENT = USER_AGENT          # this process only; observations.py is pinned (D125.4)
    if a.check_cycle:
        return 0 if check_cycle(dt.datetime.strptime(a.check_cycle, "%Y%m%d%H"), a.base) else 1
    if a.reproduce:
        return 0 if reproduce(a.reproduce, a.base, jobs=jobs) else 1
    needed = ("month", "store", "live", "previous", "out")
    if any(getattr(a, k) is None for k in needed):
        ap.error("--run needs " + ", ".join("--" + k for k in needed))
    try:
        return run(a.month, a.base, a.store, a.live, None if a.previous == "none" else a.previous, a.out, jobs=jobs)
    except Missing as e:
        print(f"NOTHING WRITTEN: {e}")
        return NOT_FETCHED
    except FewerRows as e:
        print(f"NOTHING WRITTEN: {e}")
        return FEWER_ROWS


if __name__ == "__main__":
    sys.exit(main())
