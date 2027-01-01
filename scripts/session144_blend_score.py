"""Session 144: the scoring script of the live blend's own test (DECISIONS D139.11, read as D140.10 says).

It adds no rule. It is written, gated and checked by an independent script in session 144, then frozen.
It has no network code.

    .venv/bin/python scripts/session144_blend_score.py --inventory LIVE_CLONE
    .venv/bin/python scripts/session144_blend_score.py --gate [--workdir DIR]
    .venv/bin/python scripts/session144_blend_score.py --score LIVE_CLONE --period A|B \
        --first-v17-cycle YYYYMMDDHH|none --first-blend-cycle YYYYMMDDHH

--inventory  what is in a clone of MLwx-live: the GFS log's checks (session 129's) and the blend files'
             (D140.10(b), (c)), with counts. No observation is read.
--gate       spent data only, a code check and never a result: made-up logs in MLwx-live's form, written by the
             live writers from stage E's prediction files, go through the same path as --score. The blend's bar
             must equal the recorded one of sessions 140 and 141, and with session 143's correction the daily
             maximum's MAE must equal session 143's. Writes data/processed/session144_gate/ once. --workdir keeps
             the made-up logs and observations in a new folder outside the repo, for the independent check.
--score      the look, once per period. NOT RUN IN SESSION 144. It refuses, before any error is computed, unless
             1. this script is committed and unchanged;
             2. data/processed/blend_test_period_<P>/ does not exist;
             3. the live test's look for the same period and the same v17 cycle is there and intact (session
                139's check), so its saved observations can be used (D139.11(e), D140.10(g));
             4. session 129's inventory passes on the clone;
             5. the blend files pass D140.10(a), (b) and (c);
             6. this run's own GFS rows and days equal the live test's at all 49 airports (session 139's
                row_differences).

Where each rule's code comes from. scripts/session129_live_score.py: periods, git history, the log reader, the
observation lookups, persistence and the days of D98.10 (score_airport), margins (D79.1), strict passes (D79.2) and
the refusal class. scripts/session139_range_score.py: the check of the live test's look, its saved observations and
the row comparison. Both are imported after their SHA-256 is checked. Written here: the reader of the blend's and
the maximum's files with its own copy of their columns, the checks of D140.10, the three outputs' rows and parts, the
counts of D139.11(h), the descriptive splits of (i), the claim lines of (f) and (g), and the gate.

Choices made here where the two entries leave the form open (none can change a verdict):
  1. Rows are put in ascending (cycle, lead) order and days in date order before anything is summed.
  2. A name under blend/ that is not a cycle's own blend_ or max_ file is a second file: reported, never scored.
     Every path under blend/ must still have been added once and never changed.
  3. A blend file of a cycle with no GFS log file stops the script, since its GFS values cannot be compared.
  4. The lead bands are 3 to 24 and 25 to 48, as in the live test and in stage E. A row's month is its cycle's.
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
    "session129_live_score.py": "0c12c621e8f48d2e218c444967030becec1d0136a377fad5ee306eb7aa30bf80",     # F172.2
    "session139_range_score.py": "e87392b0bcadb6de1ad04d396aae248289f352c5e1ed1624a268181eaffeacc3",    # F183
}
for _name, _want in IMPORTED_SHA256.items():
    if sha256_file(HERE / _name) != _want:
        raise SystemExit(f"STOP: scripts/{_name}'s SHA-256 is not the recorded value")
sys.path.insert(0, str(HERE))
import session129_live_score as s129  # noqa: E402
import session139_range_score as s139  # noqa: E402

import argparse  # noqa: E402
import collections  # noqa: E402
import csv  # noqa: E402
import datetime as dt  # noqa: E402
import gzip  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import statistics  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402

from mlwx import dailymax, prediction_log  # noqa: E402

s97, s106 = s129.s97, s129.s106
Refusal, stamp, cell_text = s129.Refusal, s129.stamp, s129.cell_text
HOUR, DAY = s129.HOUR, s129.DAY

# ------------------------------------------------------------------ constants

TWELVE = ("EGLC", "LFPG", "KDSM", "YSDU", "KRNO", "KSFO",
          "EHAM", "KMIA", "KSEA", "OEJN", "WSSS", "SAEZ")          # D139.11(b): the 12 of stage E
LEADS = s129.LEADS                                                  # 3 to 48
STEPS = tuple(range(6, 49, 6))                                      # the 6-hourly leads
CYCLE_HOURS = s129.CYCLE_HOURS
BLEND_COLUMNS = ["airport", "cycle_utc", "lead", "valid_utc", "raw_gfs", "gfs_curve", "raw_aifs", "aifs_baseline",
                 "aifs_b", "aifs_curve", "shift", "blend", "gfs_version", "aifs_version", "aifs_process",
                 "models_month", "models_sha256", "code_commit", "issued_utc"]
MAX_COLUMNS = ["airport", "cycle_utc", "local_date", "first_lead", "last_lead", "read_off", "b_max", "maximum",
               "issued_utc"]
BLEND_PATH = re.compile(r"^blend/(\d{4})/(\d{2})/(blend|max)_(\d{10})\.csv$")
STATE_PATH = "state/tracker_blend.json"
NO_REASON = "no reason in the blend's state file"
OUTPUTS = ("hourly", "daily", "6-hourly")
PARTS = {"hourly": ("raw_gfs", "gfs_curve", "persistence"), "daily": ("raw_gfs", "gfs_curve", "persistence"),
         "6-hourly": ("aifs_curve",)}
EXPECTED = {"hourly": 12, "daily": 10, "6-hourly": 7}               # D139.11(g): period A, the 12 airports

# --gate
GATE_DIR = ROOT / "data" / "processed" / "session144_gate"
GATE_LABEL = "CODE CHECK ON SPENT DATA (2025-26), NEVER A RESULT: every figure here is already on record."
PRED_DIR = ROOT.parent / "MLwx-stagee"
GATE_SETUPS = {
    "development": {     # data/processed/session140_stage_e/screen.meta.txt
        "EGLC": "436e4591059c5e62146327e61d39e799cededd0d0a229bd8e94a0b3f182ff77e",
        "LFPG": "1776a17e89f63e0408be9fff27102391e232483607ed4a309c109eca4d3d633e",
        "KDSM": "60e6aafde64190c4fde52ca12ff3ed59f4d17b76ed00ff73537131120d74d57a",
        "YSDU": "8e039e7895f50ed88333336a2eacba0ab3926b6dd6d5f51d0c843f6fadfea053",
        "KRNO": "2b380331d0df759173437860b5b6b84cec0942ba4bf1523cc816a3bbf5b37c1a",
        "KSFO": "df12a0aed13f7cd4e6118a64a7c1c4010c738a3c1f2aaabb230e09a56c686c78"},
    "claim": {           # data/processed/session141_stage_e/look.meta.txt
        "EHAM": "f29da548532c1e36ba49e692d785d23f55772f6d53474194fa11b388e897b45c",
        "KMIA": "22e0e6dacecab232d48e2afd9c1d90369796bb0242e288630aee30251868839a",
        "KSEA": "af75c28e53b3086f7d70eb931226a51c19568401f9590c373e7ec99ddc600c00",
        "OEJN": "60d1d8442a50bf72bdbcf9181779fd5985560df76aba97b0d82d4a449209d6e7",
        "WSSS": "265d0937e1f5ffefa4ba58917e319b5392047fcd57fc10981e162d314c7b0b64",
        "SAEZ": "201cef8689227cf53c8109368077ac4979bae6748888fb5e5dc4e3c445c3b913"},
}
GATE_FILES = {"development": "screen_pred_{}.csv.gz", "claim": "look_pred_{}.csv.gz"}
GATE_PRED_COLS = {"development": ("a_shift", "a_hourly"), "claim": ("shift", "blend")}     # the plain average, D136.14
GATE_BARS = {
    "development": (ROOT / "data" / "processed" / "session140_stage_e" / "gate_bar.csv",
                    "fd95b8ff1b81150e6574db8c06e613e53449432aaae4b559100cb62f9fd5e593"),
    "claim": (ROOT / "data" / "processed" / "session141_stage_e" / "look_bar.csv",
              "a5baf37e00c54d9a0ce0a6975dd73f368d65bcc5b06abf87fb0c0057f25122e0")}
S143_DIR = ROOT / "data" / "processed" / "session143_daily_max"
S143_DAYS_SHA256 = "ab934b4f19c761294cf7897b014bb816cb47e9dd23990c8fd3cad09a0974b93d"      # its meta.txt
S143_SCORES_SHA256 = "6eb7d29f1f262757f5afe24c251dbf8c8a862ea99c8d9456ca397a42e0a33198"    # its meta.txt
GATE_T0, GATE_T1 = dt.datetime(2025, 8, 1), dt.datetime(2026, 7, 31, 18)
GATE_LIMIT, GATE_LAST_VALID = s129.GATE_LIMIT, s129.GATE_LAST_VALID   # nothing valid from 2026-08-01 on is read
GATE_OBS_PIECES = ("2025-01-01_2025-12-31", "2026-01-01_2026-07-31")  # data/raw/iem_asos_<station>_<piece>_routine.csv
GATE_OBS_FROM = dt.datetime(2025, 7, 25)                              # early enough for every persistence value
GATE_ISSUE_AFTER = dt.timedelta(hours=8)

BRow = collections.namedtuple("BRow", "cycle lead raw_aifs aifs_curve blend issued version month")
BMax = collections.namedtuple("BMax", "read_off maximum issued")
Rec = collections.namedtuple("Rec", "cycle lead obs raw_gfs gfs_curve blend persistence raw_aifs aifs_curve version month")


# ------------------------------------------------------------------ the blend's files: reader and checks (D140.10)

def number(x):
    """None for an empty cell, else a finite float."""
    if x == "":
        return None
    v = float(x)
    if not math.isfinite(v):
        raise ValueError(x)
    return v


def cycle_of_path(path):
    """(kind, cycle) of blend/YYYY/MM/blend_YYYYMMDDHH.csv or max_ at its own path, or None."""
    m = BLEND_PATH.match(path)
    if not m or m.group(4)[:4] != m.group(1) or m.group(4)[4:6] != m.group(2):
        return None
    try:
        t = dt.datetime.strptime(m.group(4), "%Y%m%d%H")
    except ValueError:
        return None
    return (m.group(3), t) if t.hour in CYCLE_HOURS else None


def parse_blend_text(text, cycle, log_rows, airports):
    """One blend file against D140.10(c). log_rows: {(airport, lead): (raw GFS, GFS curve)} of the same cycle's GFS
    log file. airports: the test's; rows of any other airport are only counted. Returns ({airport: [BRow]}, rows of
    other airports, problems)."""
    rows, other, problems, seen = {}, 0, [], set()
    rd = csv.reader(io.StringIO(text))
    if next(rd, None) != BLEND_COLUMNS:
        return rows, other, ["its columns are not the blend file's"]
    for i, r in enumerate(rd, start=2):
        try:
            icao, cy, lead, valid = r[0], prediction_log.parse_time(r[1]), int(r[2]), prediction_log.parse_time(r[3])
            raw, curve = float(r[4]), float(r[5])
            raw_a, base, b, aifs_curve, shift, blend = (number(x) for x in r[6:12])
            _, version, _, month, _, _, issued = r[12:]
            issued = prediction_log.parse_time(issued)
            dt.datetime.strptime(month, "%Y-%m")
        except ValueError:
            problems.append(f"line {i} cannot be read as a blend row")
            continue
        if cy != cycle:
            problems.append(f"line {i} names another cycle")
        elif lead not in LEADS:
            problems.append(f"line {i} has lead {lead}")
        elif valid != cycle + lead * HOUR:
            problems.append(f"line {i}: the valid time is not cycle + lead")
        elif (icao, lead) in seen:
            problems.append(f"line {i} repeats {icao} lead {lead}")
        elif icao not in airports:
            seen.add((icao, lead))
            other += 1
        else:
            seen.add((icao, lead))
            if log_rows.get((icao, lead)) != (raw, curve):
                problems.append(f"line {i}: {icao} lead {lead}: raw GFS or the GFS curve differs from the GFS log")
            if len({base is None, b is None, aifs_curve is None}) != 1:
                problems.append(f"line {i}: {icao} lead {lead}: the AIFS numbers are not all given or all empty")
            elif base is not None and aifs_curve != base + b:
                problems.append(f"line {i}: {icao} lead {lead}: the AIFS curve is not baseline plus b")
            if (shift is None) != (blend is None):
                problems.append(f"line {i}: {icao} lead {lead}: a shift without a blend, or the other way round")
            elif blend is not None and blend != curve + shift:
                problems.append(f"line {i}: {icao} lead {lead}: the blend is not the GFS curve plus the shift")
            rows.setdefault(icao, []).append(
                BRow(cycle, lead, raw_a, aifs_curve, blend, issued, sys.intern(version), sys.intern(month)))
    return rows, other, problems


def parse_max_text(text, cycle, blend_rows, zones):
    """One maximum file against D140.10(c). blend_rows: the same cycle's, from parse_blend_text. zones: {airport: time
    zone} of the test. Returns ({(airport, local date): BMax}, problems). Only days of which this is D98.10(b)'s cycle
    are returned; every day is checked."""
    out, problems, seen = {}, [], set()
    rd = csv.reader(io.StringIO(text))
    if next(rd, None) != MAX_COLUMNS:
        return out, ["its columns are not the maximum file's"]
    curves = {ic: {cycle + r.lead * HOUR: r.blend for r in rs} for ic, rs in blend_rows.items()}
    for i, r in enumerate(rd, start=2):
        try:
            icao, cy, date, first, last, read_off, b_max, maximum, issued = r
            cy, issued, date = prediction_log.parse_time(cy), prediction_log.parse_time(issued), dt.date.fromisoformat(date)
            first, last, read_off, b_max, maximum = int(first), int(last), float(read_off), float(b_max), float(maximum)
        except ValueError:
            problems.append(f"line {i} cannot be read as a daily maximum")
            continue
        if cy != cycle:
            problems.append(f"line {i} names another cycle")
            continue
        if (icao, date) in seen:
            problems.append(f"line {i} repeats {icao} {date}")
            continue
        seen.add((icao, date))
        if icao not in zones:
            continue
        start, _, hours = dailymax.local_day(date, zones[icao])
        if (first, last) != (int((hours[0] - cycle) / HOUR), int((hours[-1] - cycle) / HOUR)):
            problems.append(f"line {i}: {icao} {date}: its leads are not the local day's")
        if dailymax.read_off(hours, curves.get(icao, {})) != read_off:
            problems.append(f"line {i}: {icao} {date}: the read-off is not the highest blend over the day's hours")
        if maximum != read_off + b_max:
            problems.append(f"line {i}: {icao} {date}: the maximum is not the read-off plus b_max")
        if dailymax.day_cycle(start) == cycle:
            out[(icao, date)] = BMax(read_off, maximum, issued)
    return out, problems


def blend_stops(blobs, events):
    """{cycle: [reason, ...]} from the stop list of every committed version of the blend's state file."""
    stops, unread = {}, 0
    for sha, status in events.get(STATE_PATH, []):
        if "D" in status:
            continue
        try:
            for s in json.loads(blobs.read(sha, STATE_PATH)).get("stops", []):
                c = dt.datetime.strptime(s["cycle"], prediction_log.TIME_FORMAT)
                if s["reason"] not in stops.setdefault(c, []):
                    stops[c].append(s["reason"])
        except (ValueError, KeyError, TypeError, AttributeError, s129.GitError):
            unread += 1
    return stops, unread


def blend_inventory(repo, inv, airports, blobs):
    """D140.10(a), (b) and (c) with no observation. inv: session 129's inventory of the same clone, whose GFS log rows
    are compared. airports: session 129's Ap tuples. `passes` is False if a path under blend/ was changed or deleted, a
    cycle has one of its two files, or a number does not agree. What is only counted never fails it."""
    blobs.allowed.add("blend")
    commits, events = s129.history_events(repo)
    age = {sha: i for i, (sha, _) in enumerate(reversed(commits))}              # 0 is the oldest commit
    mine = {p: e for p, e in events.items() if p.startswith("blend/")}
    out = {"history_paths": len(mine),
           "not_write_once": sorted((p, "".join(f"[{s}]" for _, s in reversed(e))) for p, e in mine.items()
                                    if [s for _, s in e] != ["A"]),
           "aifs_changed": sorted(p for p, e in events.items() if p.startswith("aifs/") and [s for _, s in e] != ["A"]),
           "other_files": [], "problems": []}
    files, added = {"blend": {}, "max": {}}, {}
    for p, e in sorted(mine.items()):
        got = cycle_of_path(p)
        if got is None:
            m = s129.STAMP.search(p.rsplit("/", 1)[-1])
            out["other_files"].append((p, m.group(1) if m else ""))
            continue
        adds = [sha for sha, s in e if s == "A"]
        if not adds:
            out["problems"].append(f"{p}: no commit adds it")
            continue
        files[got[0]][got[1]] = (p, adds[-1])                                   # as first committed
        if got[0] == "blend":
            added[got[1]] = age[adds[-1]]
    for c in sorted(set(files["blend"]) ^ set(files["max"])):
        out["problems"].append(f"cycle {stamp(c)} has a {'blend' if c in files['blend'] else 'maximum'} file and not the other")
    out["first"] = min(added, default=None)
    out["first_in_history"] = min((c for c, a in added.items() if a == min(added.values())), default=None)

    zones = {a.icao: a.tz for a in airports}
    at = {ic: collections.defaultdict(list) for ic in zones}                    # the GFS log's rows by cycle
    for ic in zones:
        for i, r in enumerate(inv["rows"][ic]):
            at[ic][r[0]].append(i)
    rows, maxima, info, outside = {ic: [] for ic in zones}, {ic: {} for ic in zones}, {}, 0
    for c in sorted(files["blend"]):
        p, sha = files["blend"][c]
        if c not in inv["info"]:
            out["problems"].append(f"{p}: the GFS log has no file for its cycle")
            continue
        logged = {(ic, inv["rows"][ic][i][1]): (inv["rows"][ic][i][2], inv["rows"][ic][i][4])
                  for ic in zones for i in at[ic].get(c, ())}
        got, other, bad = parse_blend_text(blobs.read(sha, p).decode("utf-8", errors="replace"), c, logged, zones)
        outside += other
        found = [(p, bad)]
        if c in files["max"]:
            mp, msha = files["max"][c]
            days, bad = parse_max_text(blobs.read(msha, mp).decode("utf-8", errors="replace"), c, got, zones)
            found.append((mp, bad))
            for (ic, d), v in days.items():
                maxima[ic][(c, d)] = v
        for q, bad in found:
            out["problems"] += [f"{q}: {b}" for b in bad[:5]] + ([f"{q}: and {len(bad) - 5} more"] if len(bad) > 5 else [])
        for ic, rs in got.items():
            rows[ic] += sorted(rs, key=lambda r: r.lead)
        every = [r for rs in got.values() for r in rs]
        info[c] = {"airports": set(got), "issued": max((r.issued for r in every), default=None),
                   "months": sorted({r.month for r in every})}
    out.update(rows=rows, maxima=maxima, info=info, rows_outside=outside)
    out["stops"], out["state_unread"] = blend_stops(blobs, events)
    out["passes"] = not out["not_write_once"] and not out["problems"]
    return out


def period_counts(binv, inv, first, last):
    """D139.11(h), by cycle: GFS log cycles of the period with no blend, by reason; issue lag; older months' models."""
    logged = [c for c in sorted(inv["info"]) if first is not None and last is not None and first <= c <= last]
    have = [c for c in logged if c in binv["info"]]
    return {"logged": logged, "with_blend": have,
            "without": [(c, binv["stops"].get(c, [NO_REASON])) for c in logged if c not in binv["info"]],
            "lags": [(c, (binv["info"][c]["issued"] - c) / HOUR) for c in have if binv["info"][c]["issued"]],
            "older": [(c, m) for c in have for m in binv["info"][c]["months"] if m < f"{c:%Y-%m}"],
            "later": [(c, m) for c in have for m in binv["info"][c]["months"] if m > f"{c:%Y-%m}"]}


def blend_lines(binv, pc, full=False):
    out = [f"paths under blend/ in the history: {binv['history_paths']}; cycles with a blend file: {len(binv['info'])}; "
           f"first {stamp(binv['first']) if binv['first'] else 'none'}",
           f"write-once (every path under blend/ added once, never changed or deleted): "
           f"{'PASS' if not binv['not_write_once'] else 'FAIL'} ({len(binv['not_write_once'])} paths fail)"]
    out += [f"  NOT WRITE-ONCE: {p} events {e}" for p, e in binv["not_write_once"][:20]]
    out += [f"  other file under blend/, reported and never scored: {p}" + (f" (a second file for cycle {s})" if s else "")
            for p, s in binv["other_files"][:20]]
    out.append(f"pairs, GFS values and sums (D140.10(b), (c)): {'PASS' if not binv['problems'] else 'FAIL'} "
               f"({len(binv['problems'])} problems)")
    out += [f"  PROBLEM: {p}" for p in binv["problems"][:20]]
    out.append(f"files under aifs/ changed after they were added (reported, not scored): {len(binv['aifs_changed'])}")
    out += [f"  changed: {p}" for p in binv["aifs_changed"][:20]]
    out.append(f"rows of airports not in this test: {binv['rows_outside']}; unreadable versions of the blend's state file: "
               f"{binv['state_unread']}")
    if pc["logged"]:
        out.append(f"cycles {stamp(pc['logged'][0])} to {stamp(pc['logged'][-1])}: with a GFS log file {len(pc['logged'])}, "
                   f"with a blend {len(pc['with_blend'])}, without {len(pc['without'])}")
        for r, n in collections.Counter(r for _, rs in pc["without"] for r in rs).most_common():
            out.append(f"  no blend, reason: {n} x {r}")
    if pc["lags"]:
        v = [x for _, x in pc["lags"]]
        out.append(f"blend issue lag in hours: median {statistics.median(v):.2f}, maximum {max(v):.2f}")
    out.append(f"cycles that used an older month's AIFS models: {len(pc['older'])}; a later month's: {len(pc['later'])}")
    if full:
        out += [f"    no blend {stamp(c)}: {'; '.join(rs)}" for c, rs in pc["without"]]
        out += [f"    blend lag {stamp(c)} {x:.2f} h" for c, x in pc["lags"]]
        out += [f"    models of {m} at {stamp(c)}" for c, m in pc["older"] + pc["later"]]
    out.append(f"BLEND INVENTORY: {'PASS' if binv['passes'] else 'FAIL'}")
    return out


# ------------------------------------------------------------------ periods (D139.11(c))

def parse_first_blend(text):
    if text is None or not re.fullmatch(r"\d{10}", text):
        raise Refusal(f"--first-blend-cycle must be YYYYMMDDHH; got {text!r}")
    try:
        t = dt.datetime.strptime(text, "%Y%m%d%H")
    except ValueError:
        raise Refusal(f"--first-blend-cycle {text!r} is not a date and hour") from None
    if t.hour not in CYCLE_HOURS or t > s129.WINDOW_LAST_CYCLE:
        raise Refusal(f"--first-blend-cycle {text} is not a cycle of the window (D139.11(c))")
    return t


def blend_setup(live, first_blend):
    """The live test's setup of the same period, from the first blend cycle on, in D139.11(b)'s two groups."""
    if live.last_cycle < first_blend:
        raise Refusal(f"period {live.label} ends at {stamp(live.last_cycle)}, before the first blend cycle "
                      f"{stamp(first_blend)}: only period B exists (D139.11(c))")
    by = {a.icao: a for a in live.airports}
    order = list(TWELVE) + [ic for ic in by if ic not in TWELVE]
    aps = [by[ic]._replace(group="12" if ic in TWELVE else "37", start=max(by[ic].start, first_blend)) for ic in order]
    return live._replace(airports=aps, recorded_starts={})


# ------------------------------------------------------------------ rows, days and the bar (D139.11(d), D140.10(d), (e))

def join_airport(ap, res, rows, maxima, setup, info):
    """One airport's rows and days. res: session 129's score_airport for the same airport and setup (its rows hold the
    observation, the GFS log's values and persistence; its days are D98.10's). Nothing is filled or dropped without a
    count."""
    gfs = {(r[1], lead): r for (_, lead), rs in res["hourly"].items() for r in rs}
    counts, late, recs = collections.Counter(), collections.Counter(), []
    for b in rows:
        if not ap.start <= b.cycle <= setup.last_cycle:
            counts["blend rows outside the period"] += 1
            continue
        counts["blend rows in the period"] += 1
        valid = b.cycle + b.lead * HOUR
        if b.issued > valid:
            late[b.lead] += 1
        if b.blend is None:
            counts["rows with an empty blend"] += 1
        if valid > setup.last_valid:
            counts["blend rows valid after the last valid hour (not used)"] += 1
            continue
        g = gfs.get((b.cycle, b.lead))
        if g is None:
            counts["blend rows with no observation"] += 1
            continue
        recs.append(Rec(b.cycle, b.lead, g[2], g[3], g[5], b.blend, g[6], b.raw_aifs, b.aifs_curve, b.version, b.month))
    recs.sort(key=lambda r: (r.cycle, r.lead))
    counts["cycles with a blend file and no blend for this airport (no models)"] = sum(
        ap.start <= c <= setup.last_cycle and ap.icao not in d["airports"] for c, d in info.items())
    days = []
    for d in res["days"]:
        m = maxima.get((d["cycle"], d["local_date"]))
        start = dailymax.local_day(d["local_date"], ap.tz)[0]
        row = {**d, "gfs_curve": d["curve"], "blend": m.maximum if m else None, "read_off": m.read_off if m else None,
               "blend_reason": "" if m else "no blend file for the day's cycle" if d["cycle"] not in info
               else "no maximum for the day in its cycle's file", "blend_after_start": bool(m) and m.issued > start}
        row["common"] = all(row[k] is not None for k in ("obs_max", "raw_gfs", "gfs_curve", "blend"))
        counts["local days in the period"] += 1
        counts["days with no usable observed maximum"] += row["obs_max"] is None
        counts["days with no blend maximum"] += m is None
        counts["days with no raw GFS or GFS curve maximum"] += row["raw_gfs"] is None or row["gfs_curve"] is None
        counts["days whose blend was issued after the day began"] += row["blend_after_start"]
        counts["days scored"] += row["common"]
        days.append(row)
    days.sort(key=lambda d: d["local_date"])
    joined = {"icao": ap.icao, "group": ap.group, "recs": recs, "days": days, "counts": counts, "late": late}
    for output in OUTPUTS:
        counts[f"{output} rows scored"] = len(common_rows(joined, output))
    return joined


def common_rows(joined, output):
    """The rows every part of an output uses (persistence: those of them where it has a value), as (observation,
    {method: value}, the row)."""
    if output == "hourly":
        return [(r.obs, {"blend": r.blend, "raw_gfs": r.raw_gfs, "gfs_curve": r.gfs_curve, "persistence": r.persistence,
                         "raw_aifs": r.raw_aifs, "aifs_curve": r.aifs_curve}, r)
                for r in joined["recs"] if r.blend is not None]
    if output == "6-hourly":
        return [(r.obs, {"blend": r.blend, "aifs_curve": r.aifs_curve, "raw_aifs": r.raw_aifs, "gfs_curve": r.gfs_curve}, r)
                for r in joined["recs"] if r.lead in STEPS and r.blend is not None and r.aifs_curve is not None]
    return [(d["obs_max"], {k: d[k] for k in ("blend", "raw_gfs", "gfs_curve", "persistence", "read_off")}, d)
            for d in joined["days"] if d["common"]]


def errors(rows, method):
    return [o - v[method] for o, v, _ in rows]


def bar_rows(joined, label):
    """D139.11(d) at one airport: each part compares the same rows on both sides; strictly lower at full precision; no
    rows fails. An output passes only if all its parts do."""
    out = []
    for output in OUTPUTS:
        rows, parts = common_rows(joined, output), []
        for name in PARTS[output]:
            use = [r for r in rows if r[1][name] is not None]
            m, o = (s106.mae_or_none(errors(use, k)) for k in ("blend", name))
            pct, diff = s106.margin(m, o) if use and o else (None, None)
            parts.append({"icao": joined["icao"], "group": joined["group"], "period": label, "verdict": output,
                          "part": name, "n": len(use), "blend_mae": m, "other_mae": o, "margin_pct": pct, "diff_c": diff,
                          "pass": s106.half_pass(m, o)})
        ok = all(p["pass"] for p in parts)
        out += [{**p, "result": "PASS" if ok else "FAIL"} for p in parts]
    return out


def descriptive_rows(joined, label):
    """D139.11(i): never part of the bar."""
    out, head = [], [joined["icao"], joined["group"], label]

    def add(output, split, value, rows, methods):
        for m in methods:
            e = errors([r for r in rows if r[1][m] is not None], m)
            if e:
                out.append(head + [output, split, value, m, len(e), s97.mae(e), s97.mean_error(e)])

    sets = {"hourly": ("raw_gfs", "gfs_curve", "blend", "persistence"),
            "6-hourly": ("raw_aifs", "aifs_curve", "gfs_curve", "blend"),
            "daily": ("raw_gfs", "gfs_curve", "blend", "read_off", "persistence")}
    for output, methods in sets.items():
        rows = common_rows(joined, output)
        cycle = (lambda r: r[2]["cycle"]) if output == "daily" else (lambda r: r[2].cycle)
        add(output, "all", "", rows, methods)
        for h in CYCLE_HOURS:
            add(output, "cycle_hour", f"{h:02d}", [r for r in rows if cycle(r).hour == h], methods)
        for month in sorted({f"{cycle(r):%Y-%m}" for r in rows}):
            add(output, "month", month, [r for r in rows if f"{cycle(r):%Y-%m}" == month], methods)
        if output == "daily":
            continue
        for band, leads in (("3-24", s129.LEADS_A), ("25-48", s129.LEADS_B)):
            add(output, "leads", band, [r for r in rows if r[2].lead in leads], methods)
        for v in sorted({r[2].version for r in rows}):
            add(output, "aifs_version", v, [r for r in rows if r[2].version == v], methods)
        if output == "hourly":
            add(output, "hours", "6-hourly leads", [r for r in rows if r[2].lead in STEPS], methods)
            add(output, "hours", "between them", [r for r in rows if r[2].lead not in STEPS], methods)
    return out


def claim_lines(bars, label, dates):
    """D139.11(f), (g): per output and group, led by the smallest margin. Nothing is averaged across airports."""
    out, met = [], {}
    for output in OUTPUTS:
        for g in dict.fromkeys(r["group"] for r in bars):
            rs = [r for r in bars if r["verdict"] == output and r["group"] == g]
            airports = list(dict.fromkeys(r["icao"] for r in rs))
            n = len({r["icao"] for r in rs if r["result"] == "PASS"})
            known = [r for r in rs if r["margin_pct"] is not None]
            line = f"period {label} ({dates}), {output}: "
            if known:
                s = min(known, key=lambda r: r["margin_pct"])
                line += (f"smallest margin {s['margin_pct']:+.3f} % ({s['diff_c']:+.4f} degrees C), {s['icao']} against "
                         f"{s['part']}; ")
            if output == "6-hourly":
                line += f"it beats the live AIFS curve at {n} of {len(airports)} airports, at 6-hourly steps"
            else:
                what = "hourly curve" if output == "hourly" else "daily maximum"
                line += (f"the live blend beats raw GFS, persistence and the live GFS curve at {n} of {len(airports)} "
                         f"airports, as issued, {what}")
            bad = [ic for ic in airports if any(r["result"] == "FAIL" for r in rs if r["icao"] == ic)]
            line += f"; FAIL: {', '.join(bad)}" if bad else ""
            none = [f"{r['icao']} against {r['part']}" for r in rs if r["n"] == 0]
            line += f"; no rows, so it fails: {', '.join(none)}" if none else ""
            out.append(line)
            if g == "12":
                met[output] = n
    if label == "A" and met:
        for output, n in met.items():
            want = EXPECTED[output]
            out.append(f"expectation (D139.11(g)), {output}, the 12 airports: {'' if want == 12 else 'at least '}{want} of 12: "
                       f"{'MET' if n >= want else 'NOT MET'}")
    else:
        out.append(f"expectation (D139.11(g)): none was stated for period {label}")
    return out


def score_all(joined, label):
    bars, desc = [], []
    for j in joined:
        bars += bar_rows(j, label)
        desc += descriptive_rows(j, label)
    return bars, desc


BAR_COLS = ["icao", "group", "period", "verdict", "part", "n", "blend_mae", "other_mae", "margin_pct", "diff_c", "pass"]
VERDICT_COLS = ["icao", "group", "period", "verdict", "result"]
DAY_COLS = ["icao", "group", "period", "local_date", "cycle_utc", "hours", "usable_hours", "obs_max", "raw_gfs_max",
            "gfs_curve_max", "blend_read_off", "blend_max", "blend_reason", "persistence_date", "persistence_max", "scored",
            "blend_issued_after_day_start"]
DESC_COLS = ["icao", "group", "period", "output", "split", "value", "method", "n", "mae", "mean_error"]


def table(columns, rows):
    return s97.csv_text(columns, [[cell_text(v) for v in r] for r in rows])


def result_files(joined, bars, desc, label):
    verdicts = dict.fromkeys((r["icao"], r["group"], label, r["verdict"], r["result"]) for r in bars)
    days = [[j["icao"], j["group"], label, d["local_date"].isoformat(), stamp(d["cycle"]), d["hours"], d["usable_hours"],
             d["obs_max"], d["raw_gfs"], d["gfs_curve"], d["read_off"], d["blend"], d["blend_reason"],
             d["pers_date"].isoformat(), d["persistence"], d["common"], d["blend_after_start"]]
            for j in joined for d in j["days"]]
    counts = [[j["icao"], j["group"], label, k, "", v] for j in joined for k, v in j["counts"].items()]
    counts += [[j["icao"], j["group"], label, "blend rows issued after their valid time", n, v]
               for j in joined for n, v in sorted(j["late"].items())]
    return {"bar.csv": table(BAR_COLS, [[r[c] for c in BAR_COLS] for r in bars]),
            "verdicts.csv": table(VERDICT_COLS, verdicts),
            "days.csv": table(DAY_COLS, days),
            "counts.csv": table(["icao", "group", "period", "count", "lead", "n"], counts),
            "descriptive.csv": table(DESC_COLS, desc)}


# ------------------------------------------------------------------ --inventory

def run_inventory(repo):
    print(f"SESSION 144 --inventory (no observation is read), {stamp(s129.now_utc())}; clone {repo}")
    setup = s129.live_setup("so far", None)
    blobs = s129.Blobs(repo)
    try:
        inv = s129.inventory(repo, setup, blobs)
        binv = blend_inventory(repo, inv, setup.airports, blobs)
    finally:
        blobs.close()
    print("\n".join(s129.inventory_lines(inv, setup)))
    print("\n".join(blend_lines(binv, period_counts(binv, inv, binv["first"], inv["last_cycle"]))))
    return 0 if inv["passes"] and binv["passes"] else 1


# ------------------------------------------------------------------ --score (the look; not run in session 144)

def out_dir_for(out_root, period):
    return Path(out_root) / "data" / "processed" / f"blend_test_period_{period}"


def check_first(binv, first_blend):
    """D140.10(a)."""
    if binv["first"] != first_blend or binv["first_in_history"] != first_blend:
        raise Refusal(f"--first-blend-cycle is {stamp(first_blend)}, but the history's first blend file is of "
                      f"{stamp(binv['first_in_history']) if binv['first_in_history'] else 'no cycle'} and its earliest cycle "
                      f"is {stamp(binv['first']) if binv['first'] else 'none'} (D140.10(a))")


def run_score(args, out_root=ROOT, script=SCRIPT, repo_root=ROOT):
    t0, started = time.time(), stamp(s129.now_utc())
    sha = s129.script_committed(script, repo_root)                                          # 1
    live = s129.live_setup(args.period, s129.parse_v17(args.first_v17_cycle))
    first_blend = parse_first_blend(args.first_blend_cycle)
    setup = blend_setup(live, first_blend)
    label = setup.label
    out_dir = out_dir_for(out_root, label)
    if out_dir.exists():                                                                    # 2
        raise Refusal(f"{out_dir} already exists; each look is run once (D139.11(k))")
    live_dir, raw_dir = s129.score_dirs(out_root, label)
    used = s139.check_live_look(live_dir, raw_dir, live, args.first_v17_cycle)              # 3
    repo = Path(args.score)
    blobs = s129.Blobs(repo)
    try:
        inv = s129.inventory(repo, live, blobs)                                             # 4
        if not inv["passes"]:
            print("\n".join(s129.inventory_lines(inv, live)))
            raise Refusal("session 129's inventory fails on the clone (D105.5(a))")
        binv = blend_inventory(repo, inv, live.airports, blobs)                             # 5
    finally:
        blobs.close()
    first = max(first_blend, min(a.start for a in setup.airports))
    pc = period_counts(binv, inv, first, setup.last_cycle)
    print(f"SESSION 144 --score, period {label}, start {started}; script SHA-256 {sha}")
    print("\n".join(s129.inventory_lines(inv, live) + blend_lines(binv, pc)))
    if not binv["passes"]:
        raise Refusal("the blend's files fail D140.10(b) or (c); no observation was read")
    check_first(binv, first_blend)

    obs = s139.saved_observations(raw_dir, live, icaos=tuple(a.icao for a in live.airports))
    logged, diffs, joined = set(inv["info"]), [], []
    for a in live.airports:                                                                 # 6
        diffs += s139.row_differences([s129.score_airport(a, inv["rows"][a.icao], obs[a.icao], live, logged)],
                                      live_dir, label)
    if diffs:
        raise Refusal(f"the GFS rows differ from the live test's in {len(diffs)} places (D139.11(e)), first: {diffs[:3]}")
    for a in setup.airports:
        res = s129.score_airport(a, inv["rows"][a.icao], obs[a.icao], setup, logged)
        joined.append(join_airport(a, res, binv["rows"][a.icao], binv["maxima"][a.icao], setup, binv["info"]))

    bars, desc = score_all(joined, label)
    dates = f"cycles {stamp(first)} to {stamp(setup.last_cycle)}"
    lines = claim_lines(bars, label, dates)
    files = result_files(joined, bars, desc, label)
    files["inventory.txt"] = "\n".join(s129.inventory_lines(inv, live, full=True) + blend_lines(binv, pc, full=True)) + "\n"
    out_dir.mkdir(parents=True)
    for name, text in files.items():
        s97.write_new(out_dir / name, text)
    meta = [f"Session 144's blend scoring script, --score, period {label} (DECISIONS D139.11, D140.10).",
            f"run: {started} to {stamp(s129.now_utc())}; {s106.versions()}",
            f"script SHA-256 {sha}; clone HEAD {inv['head']}; --first-v17-cycle {args.first_v17_cycle}; "
            f"--first-blend-cycle {args.first_blend_cycle}",
            f"period {label}: {dates}; last valid hour {stamp(s129.period_last_valid(setup))}", "the claim:"]
    meta += ["  " + x for x in lines] + ["inputs:"]
    meta += [f"  scripts/{n} sha256 {h}" for n, h in IMPORTED_SHA256.items()]
    meta += [f"  {p.relative_to(out_root)} sha256 {h}" for p, h in used.items()]
    meta += ["files:"] + [f"  {n} sha256 {sha256_file(out_dir / n)}" for n in files]
    s97.write_new(out_dir / "meta.txt", "\n".join(meta) + "\n")
    print("\nTHE LIVE BLEND'S TEST (DECISIONS D139.11), RUN ONCE PER PERIOD.")
    print("\n".join(lines))
    print(f"wrote {out_dir}; run time {time.time() - t0:.0f} s")
    return 0


# ------------------------------------------------------------------ --gate (spent data only)

def gate_predictions(name, icao, pred_dir=PRED_DIR):
    """One of stage E's prediction files, at its recorded SHA-256, as {cycle: [row]}."""
    shift, blend = GATE_PRED_COLS[name]
    out = {}
    for r in s129.read_gz(Path(pred_dir) / GATE_FILES[name].format(icao), GATE_SETUPS[name][icao]):
        cycle, valid, lead = s129.gate_time(r["cycle_utc"]), s129.gate_time(r["valid_utc"]), int(r["lead"])
        if valid != cycle + lead * HOUR or not GATE_T0 <= cycle <= GATE_T1:
            raise SystemExit(f"STOP: {icao}: a prediction row of cycle {cycle}, lead {lead}")
        out.setdefault(cycle, []).append({
            "lead": lead, "valid": valid, "obs": s97.fval(r["obs"]), "raw_gfs": float(r["raw_gfs"]),
            "baseline": float(r["gfs_baseline"]), "gfs_curve": float(r["gfs_curve"]),
            **{k: number(r[c]) for k, c in (("raw_aifs", "raw_aifs"), ("aifs_baseline", "aifs_baseline"),
                                            ("aifs_curve", "aifs_curve"), ("shift", shift), ("blend", blend))}})
    return out


def gate_observations(icao, station, pred):
    """{valid: observation or None} from the committed IEM files by the record's pairing (session 129's rule for spent
    data), checked against the prediction file's own observations."""
    from mlwx import observations
    reports = []
    for piece in GATE_OBS_PIECES:
        text = (ROOT / "data" / "raw" / f"iem_asos_{station}_{piece}_routine.csv").read_text()
        reports += observations.parse_reports(text, station, observations.new_stats())
    pairs = observations.ReportSet(reports)
    out, t = {}, GATE_OBS_FROM
    while t <= GATE_LAST_VALID:
        out[t] = pairs.nearest(t)[0]
        t += HOUR
    bad = sum(out[r["valid"]] != r["obs"] for rows in pred.values() for r in rows)
    if bad:
        raise SystemExit(f"STOP: {icao}: {bad} observations differ from the prediction file's")
    return out


def split_sum(total, base):
    """b such that base + b is exactly `total` in floating point, as the live files always hold; None if there is none
    next to total - base."""
    b = total - base
    for c in (b, math.nextafter(b, math.inf), math.nextafter(b, -math.inf)):
        if base + c == total:
            return c
    return None


def write_gate_logs(repo, preds, zones, b_by_day):
    """Made-up files in MLwx-live's form, by the live writers: a GFS log file per cycle and, where the cycle has a
    blend, its blend file and its maximum file. b_by_day: {(airport, cycle): b_max}, 0 where not given. Returns counts."""
    from mlwx import aifs, blend, tables
    sha = hashlib.sha256(b"session 144 made-up models").hexdigest()
    commit = hashlib.sha1(b"session 144 made-up code").hexdigest()
    n = collections.Counter()
    for cycle in sorted({c for p in preds.values() for c in p}):
        issued, log_rows, out, out_max = cycle + GATE_ISSUE_AFTER, [], [], []
        for ic, p in preds.items():
            rows = p.get(cycle, [])
            for r in rows:
                log_rows.append({"airport": ic, "cycle": cycle, "lead": r["lead"], "valid": r["valid"], "raw_gfs": r["raw_gfs"],
                                 "baseline": r["baseline"], "b": r["gfs_curve"] - r["baseline"], "corrected": r["gfs_curve"],
                                 "gfs_version": "v16", "model_sha256": sha, "code_commit": commit, "issued": issued})
            if all(r["blend"] is None for r in rows):
                continue
            for r in rows:
                base, b = r["aifs_baseline"], None
                if r["aifs_curve"] is not None:
                    b = split_sum(r["aifs_curve"], base)
                    if b is None:                       # no b gives the curve: split it as 0 plus the curve
                        base, b = 0.0, r["aifs_curve"]
                        n["AIFS curves with a made-up split"] += 1
                out.append([ic, prediction_log.iso(cycle), str(r["lead"]), prediction_log.iso(r["valid"]), repr(r["raw_gfs"]),
                            repr(r["gfs_curve"])] + [tables.fmt(v) for v in (r["raw_aifs"], base if b is not None else None, b,
                                                                            r["aifs_curve"], r["shift"], r["blend"])]
                           + ["v16", aifs.version_label(cycle), "made-up", f"{cycle:%Y-%m}", sha, commit,
                              prediction_log.iso(issued)])
            curve, b_max = {r["valid"]: r["blend"] for r in rows}, b_by_day.get((ic, cycle), 0.0)
            for d, hours in dailymax.days_inside(cycle, zones[ic]):
                m = dailymax.read_off(hours, curve)
                if m is not None:
                    out_max.append([ic, prediction_log.iso(cycle), d.isoformat(), str(int((hours[0] - cycle) / HOUR)),
                                    str(int((hours[-1] - cycle) / HOUR)), repr(m), repr(b_max), repr(m + b_max),
                                    prediction_log.iso(issued)])
        prediction_log.write_log(prediction_log.log_path(repo, s129.MODEL, cycle), log_rows)
        n["GFS log files"] += 1
        n["GFS log rows"] += len(log_rows)
        if out:
            prediction_log.write_once(blend.max_path(repo, cycle), blend.MAX_COLUMNS, out_max)
            prediction_log.write_once(blend.blend_path(repo, cycle), blend.COLUMNS, out)
            n["blend files"] += 1
            n["blend rows"] += len(out)
            n["daily maxima"] += len(out_max)
    s129.git(repo, "init", "-q")
    s129.git(repo, "add", "log", "blend")
    s129.git(repo, "-c", "user.name=session 144 gate", "-c", "user.email=gate@example.invalid", "commit", "-q", "-m",
             "made-up logs (session 144 gate)")
    return dict(n)


def s143_corrections():
    """({(airport, cycle): b}, {airport: (n, MAE corrected)}) from session 143's files."""
    days = csv.DictReader(io.StringIO(s139.checked_text(S143_DIR / "days.csv", S143_DAYS_SHA256)))
    b = {}
    for r in days:
        key = (r["airport"], s129.gate_time(r["cycle_utc"]))
        if b.setdefault(key, float(r["b"])) != float(r["b"]):
            raise SystemExit(f"STOP: session 143 has two corrections for {key}")
    scores = csv.DictReader(io.StringIO(s139.checked_text(S143_DIR / "scores.csv", S143_SCORES_SHA256)))
    return b, {r["airport"]: (r["n"], r["mae_corrected"]) for r in scores if r["fold"] == "all"}


def gate_one(job):
    """One setup of six airports, through the same path as --score, with b_max 0 and then with session 143's b."""
    name, work = job
    aps = {a.icao: a for a in s129.live_airports()}
    order = list(GATE_SETUPS[name])
    setup = s129.Setup(name, [s129.Ap(ic, aps[ic].station, aps[ic].tz, "12", GATE_T0) for ic in order], GATE_T1,
                       GATE_LAST_VALID, {})
    zones = {a.icao: a.tz for a in setup.airports}
    preds = {ic: gate_predictions(name, ic) for ic in order}
    base = Path(work) / name
    (base / "observations").mkdir(parents=True)
    obs = {}
    for a in setup.airports:
        by = gate_observations(a.icao, a.station, preds[a.icao])
        s97.write_new(base / "observations" / f"obs_{a.icao}.csv",
                      table(["valid_utc", "obs_c"], [[stamp(v), o] for v, o in by.items()]))
        obs[a.icao] = s129.TableObs(by, GATE_LIMIT)
    out = {"name": name, "lines": []}
    for variant, b in (("b_max_0", {}), ("b_max_session143", s143_corrections()[0])):
        repo = base / variant
        repo.mkdir()
        made = write_gate_logs(repo, preds, zones, b)
        blobs = s129.Blobs(repo)
        try:
            inv = s129.inventory(repo, setup, blobs)
            binv = blend_inventory(repo, inv, setup.airports, blobs)
        finally:
            blobs.close()
        pc = period_counts(binv, inv, GATE_T0, GATE_T1)
        out["lines"] += [f"{name}, {variant}: made-up files: {made}"] + ["  " + x for x in blend_lines(binv, pc)]
        if not inv["passes"] or not binv["passes"]:
            raise SystemExit(f"STOP: {name}, {variant}: the made-up logs fail an inventory: "
                             f"{(inv['problems'] + binv['problems'])[:5]}")
        check_first(binv, GATE_T0)
        logged, joined = set(inv["info"]), []
        for a in setup.airports:
            res = s129.score_airport(a, inv["rows"][a.icao], obs[a.icao], setup, logged)
            joined.append(join_airport(a, res, binv["rows"][a.icao], binv["maxima"][a.icao], setup, binv["info"]))
        out[variant] = score_all(joined, name)[0]
        out[variant + "_files"] = result_files(joined, out[variant], [], name)
    return out


def run_gate(workdir=None):
    t0 = time.time()
    print(f"SESSION 144 --gate, start {stamp(s129.now_utc())}; {s106.versions()}\n{GATE_LABEL}")
    if GATE_DIR.exists():
        raise Refusal(f"{GATE_DIR} already exists; the gate does not overwrite it")
    if workdir is None:
        work = Path(tempfile.mkdtemp(prefix="session144_gate_"))
    else:
        work = Path(workdir).resolve()
        work.mkdir(parents=True)                         # a new folder, never one that is there
    if ROOT == work or ROOT in work.resolve().parents:
        raise SystemExit("STOP: the working folder is inside the repo")
    try:
        with ProcessPoolExecutor(2) as ex:
            got = list(ex.map(gate_one, [(name, str(work)) for name in GATE_SETUPS]))
    finally:
        if workdir is None:
            shutil.rmtree(work, ignore_errors=True)
    lines, ok_a, bars = [], True, []
    for g in got:
        path, sha = GATE_BARS[g["name"]]
        recorded = s139.checked_text(path, sha)
        columns = recorded.split("\n", 1)[0].split(",")
        mine = table(columns, [[r[c] for c in columns] for r in g["b_max_0"]])
        compared, equal, diffs, n_rec, n_got = s129.compare_csv(g["name"], recorded, mine, ["icao", "verdict", "part"])
        good = not diffs and n_rec == n_got == 42
        ok_a = ok_a and good
        lines.append(f"GATE (a), {g['name']}: {'PASS' if good else 'FAIL'}: {path.relative_to(ROOT)}: rows {n_rec} recorded, "
                     f"{n_got} recomputed; cells compared {compared}, equal {equal}; whole file byte-equal: {mine == recorded}")
        lines += [f"  DIFFERENT: {d}" for d in diffs[:20]]
        bars += g["b_max_0"]
    want, daily, equal_b = s143_corrections()[1], [], 0
    for g in got:
        for r in g["b_max_session143"]:
            if (r["verdict"], r["part"]) == ("daily", "raw_gfs"):
                n, mae = want[r["icao"]]
                same = (str(r["n"]), s97.fmt(r["blend_mae"])) == (n, mae)
                equal_b += same
                daily.append([r["icao"], r["n"], r["blend_mae"], n, mae, same])
    ok_b = equal_b == len(daily) == 12
    lines.append(f"GATE (b): {'PASS' if ok_b else 'FAIL'}: with session 143's b, the blend's daily n and MAE equal its "
                 f"mae_corrected at {equal_b} of {len(daily)} airports")
    files = {"bar.csv": table(BAR_COLS, [[r[c] for c in BAR_COLS] for r in bars]),
             "verdicts.csv": table(VERDICT_COLS, dict.fromkeys((r["icao"], r["group"], r["period"], r["verdict"], r["result"])
                                                               for r in bars)),
             "daily_corrected.csv": table(["icao", "n", "blend_mae", "recorded_n", "recorded_mae_corrected", "equal"], daily)}
    GATE_DIR.mkdir(parents=True)
    for name, text in files.items():
        s97.write_new(GATE_DIR / name, text)
    text = ["Session 144's gate of scripts/session144_blend_score.py (DECISIONS D139.11, D140.10).", GATE_LABEL,
            f"run {stamp(s129.now_utc())}; script SHA-256 {sha256_file(SCRIPT)}; {s106.versions()}",
            *(f"imported scripts/{n} sha256 {h}" for n, h in IMPORTED_SHA256.items()),
            *(f"input ../MLwx-stagee/{GATE_FILES[s].format(ic)} sha256 {h}" for s, d in GATE_SETUPS.items() for ic, h in d.items()),
            "", *lines, "", *(x for g in got for x in g["lines"]), "files:",
            *(f"  {n} sha256 {sha256_file(GATE_DIR / n)}" for n in files)]
    s97.write_new(GATE_DIR / "comparison.txt", "\n".join(text) + "\n")
    print("\n".join(lines))
    print(f"wrote {GATE_DIR.relative_to(ROOT)} ({len(files) + 1} files)"
          + (f"; made-up logs and observations kept in {work}" if workdir else "") + f"; run time {time.time() - t0:.0f} s")
    return 0 if ok_a and ok_b else 1


# ------------------------------------------------------------------ entry point

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--inventory", metavar="LIVE_CLONE", help="a clone of MLwx-live; no observation is read")
    g.add_argument("--gate", action="store_true", help="spent data and made-up logs only")
    g.add_argument("--score", metavar="LIVE_CLONE", help="the look (D139.11(k)); needs the three options below")
    ap.add_argument("--period", choices=("A", "B"))
    ap.add_argument("--first-v17-cycle", help="YYYYMMDDHH from a DECISIONS entry (D103.10), or none")
    ap.add_argument("--first-blend-cycle", help="YYYYMMDDHH, recorded in DECISIONS (D140.10(a))")
    ap.add_argument("--workdir", help="--gate: keep the made-up logs in this new folder outside the repo")
    a = ap.parse_args(argv)
    try:
        if a.inventory:
            return run_inventory(a.inventory)
        if a.gate:
            return run_gate(a.workdir)
        if a.period is None or a.first_v17_cycle is None or a.first_blend_cycle is None:
            raise Refusal("--score needs --period, --first-v17-cycle and --first-blend-cycle")
        return run_score(a)
    except Refusal as e:
        print(f"REFUSED: {e}")
        return 2
    except s129.GitError as e:
        print(f"STOP: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
