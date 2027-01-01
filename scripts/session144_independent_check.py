"""Independent check of the live blend's scoring, on made-up logs.

What this is for. Another script scores the live blend's log files against
the locked bar (DECISIONS D139.11, read as D140.10 says). This script works
out the same numbers a second time, by its own route, and compares the two.

It was written from the rule text and the file forms only, without seeing the
scoring script, its tests or its results. It imports no project module.

What it does:
1. Reads the made-up GFS logs, blend files and observations of two setups
   (six airports each).
2. Checks the logged sums of D140.10(c). A difference stops the script before
   any observation is read.
3. Works out the days, the observed maxima and persistence itself (D98.10,
   D100.5), then the 84 rows of the bar and the 36 verdicts. It writes them as
   my_bar.csv and my_verdicts.csv.
4. Only then opens bar.csv and verdicts.csv and compares.

How to run it (one line; the folder names may have spaces, so quote them):
  PYTHONDONTWRITEBYTECODE=1 .venv/bin/python
      scripts/session144_independent_check.py LOGS COMPARE OUT
  LOGS     the folder of made-up logs (it holds development/ and claim/)
  COMPARE  the folder that holds bar.csv and verdicts.csv
  OUT      the folder to write my_bar.csv and my_verdicts.csv in

Exit code 0 means AGREE, 1 means DISAGREE or a failed check.
"""

import argparse
import csv
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

SETUPS = {
    "development": ["EGLC", "LFPG", "KDSM", "YSDU", "KRNO", "KSFO"],
    "claim": ["EHAM", "KMIA", "KSEA", "OEJN", "WSSS", "SAEZ"],
}
ZONE_FILE = (Path(__file__).resolve().parent.parent
             / "src" / "mlwx" / "data" / "gfs_airports.csv")

# Every time is held as a whole number of hours since 1970-01-01T00 UTC.
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def to_hour(moment):
    seconds = (moment - EPOCH).total_seconds()
    if seconds % 3600:
        raise ValueError(f"not a whole hour: {moment}")
    return int(seconds // 3600)


def utc(*parts):
    return to_hour(datetime(*parts, tzinfo=timezone.utc))


FIRST_CYCLE = utc(2025, 8, 1, 0)
LAST_CYCLE = utc(2026, 7, 31, 18)
LAST_VALID = utc(2026, 7, 31, 23)
SUM_TOLERANCE = 1e-9      # degrees C, for the logged sums
COMPARE_TOLERANCE = 1e-9  # for the comparison of the two sets of results

HOUR_CACHE = {}


def parse_hour(text):
    """Turn 'YYYY-MM-DDTHH:MMZ' into an hour number."""
    if text not in HOUR_CACHE:
        moment = datetime.strptime(text, "%Y-%m-%dT%H:%MZ")
        HOUR_CACHE[text] = to_hour(moment.replace(tzinfo=timezone.utc))
    return HOUR_CACHE[text]


def number(text):
    """Empty means no value."""
    if text == "":
        return None
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(f"not a finite number: {text}")
    return value


def read_rows(path):
    with open(path, newline="") as handle:
        yield from csv.DictReader(handle)


def read_zones():
    return {row["icao"]: ZoneInfo(row["time_zone"])
            for row in read_rows(ZONE_FILE)}


# ---------------------------------------------------------------- the logs

def cycle_files(folder, prefix):
    """Every file of one kind, by the cycle in its name."""
    found = {}
    for path in sorted(folder.glob(f"*/*/{prefix}_*.csv")):
        moment = datetime.strptime(path.stem[len(prefix) + 1:], "%Y%m%d%H")
        found[to_hour(moment.replace(tzinfo=timezone.utc))] = path
    return found


def load_forecasts(path, cycle, columns):
    """Read one cycle's file: (airport, lead) to the named columns."""
    table = {}
    for row in read_rows(path):
        lead = int(row["lead"])
        if parse_hour(row["cycle_utc"]) != cycle:
            raise ValueError(f"{path.name}: wrong cycle")
        if parse_hour(row["valid_utc"]) != cycle + lead:
            raise ValueError(f"{path.name}: valid time is not cycle + lead")
        key = (row["airport"], lead)
        if key in table:
            raise ValueError(f"{path.name}: {key} is there twice")
        table[key] = [number(row[name]) for name in columns]
    return table


class SumCheck:
    """Counts the checks of D140.10(c) and keeps what failed."""

    def __init__(self):
        self.done = 0
        self.inexact = 0
        self.largest = 0.0
        self.failures = []

    def same(self, what, left, right, tolerance):
        self.done += 1
        if left is None and right is None:
            return
        if left is None or right is None:
            self.failures.append(f"{what}: {left} against {right}")
            return
        gap = abs(left - right)
        self.inexact += gap > 0
        self.largest = max(self.largest, gap)
        if gap > tolerance:
            self.failures.append(f"{what}: {left} against {right}")


def day_hours(day, zone):
    """Every whole UTC hour of a local day, as (first, last)."""
    start = datetime(day.year, day.month, day.day, tzinfo=zone)
    after = day + timedelta(days=1)
    end = datetime(after.year, after.month, after.day, tzinfo=zone)
    return (to_hour(start.astimezone(timezone.utc)),
            to_hour(end.astimezone(timezone.utc)) - 1)


def load_setup(folder, airports, zones):
    """Read one setup's logs and check the logged sums. No observation."""
    gfs_files = cycle_files(folder / "b_max_0" / "log", "gfs")
    blend_files = cycle_files(folder / "b_max_0" / "blend", "blend")
    max_files = cycle_files(folder / "b_max_0" / "blend", "max")
    if set(blend_files) != set(max_files):
        raise ValueError("a cycle has one kind of blend file, not both")
    period = range(FIRST_CYCLE, LAST_CYCLE + 1, 6)
    for name, files in (("GFS", gfs_files), ("blend", blend_files)):
        outside = [c for c in files if c not in period]
        if outside:
            raise ValueError(f"{len(outside)} {name} cycles out of period")

    check = SumCheck()
    gfs = {}      # (airport, cycle, lead) to (raw GFS, GFS curve)
    blend = {}    # (airport, cycle, lead) to (blend, AIFS curve)
    maxima = {}   # (airport, cycle, local date) to the logged maximum
    names = ["raw_gfs", "gfs_curve", "aifs_baseline", "aifs_b",
             "aifs_curve", "shift", "blend"]

    for cycle, path in gfs_files.items():
        for (airport, lead), pair in load_forecasts(
                path, cycle, ["raw_gfs", "corrected"]).items():
            gfs[airport, cycle, lead] = pair

    for cycle, path in blend_files.items():
        for (airport, lead), values in load_forecasts(
                path, cycle, names).items():
            raw, curve, base, b, aifs, shift, mixed = values
            where = f"{airport} {path.stem} lead {lead}"
            log_raw, log_curve = gfs.get((airport, cycle, lead), (None, None))
            check.same(f"{where} raw GFS", raw, log_raw, 0.0)
            check.same(f"{where} GFS curve", curve, log_curve, 0.0)
            total = None if base is None or b is None else base + b
            check.same(f"{where} AIFS curve", aifs, total, SUM_TOLERANCE)
            total = None if curve is None or shift is None else curve + shift
            check.same(f"{where} blend", mixed, total, SUM_TOLERANCE)
            blend[airport, cycle, lead] = (mixed, aifs)

    for cycle, path in max_files.items():
        for row in read_rows(path):
            airport, day = row["airport"], date.fromisoformat(row["local_date"])
            where = f"{airport} {path.stem} {day}"
            if parse_hour(row["cycle_utc"]) != cycle:
                raise ValueError(f"{where}: wrong cycle")
            if (airport, cycle, day) in maxima:
                raise ValueError(f"{where}: there twice")
            first, last = day_hours(day, zones[airport])
            check.same(f"{where} first lead", int(row["first_lead"]),
                       first - cycle, 0)
            check.same(f"{where} last lead", int(row["last_lead"]),
                       last - cycle, 0)
            read_off, b_max = number(row["read_off"]), number(row["b_max"])
            maximum = number(row["maximum"])
            own = highest([blend.get((airport, cycle, hour - cycle),
                                     (None, None))[0]
                           for hour in range(first, last + 1)])
            check.same(f"{where} read-off", read_off, own, SUM_TOLERANCE)
            total = (None if read_off is None or b_max is None
                     else read_off + b_max)
            check.same(f"{where} maximum", maximum, total, SUM_TOLERANCE)
            maxima[airport, cycle, day] = maximum

    counts = {"GFS cycles": len(gfs_files), "blend cycles": len(blend_files),
              "cycles in the period": len(period), "blend rows": len(blend),
              "logged maxima": len(maxima)}
    return gfs, blend, maxima, check, counts


def highest(values):
    """The highest value, or None if any one is missing (D98.10(c))."""
    if not values or any(value is None for value in values):
        return None
    return max(values)


# -------------------------------------------------------- the observations

def load_observations(path):
    return {parse_hour(row["valid_utc"]): number(row["obs_c"])
            for row in read_rows(path)}


def observed_maximum(obs, first, last):
    """D98.10(a): usable if at most two of the day's hours are missing."""
    there = [obs[hour] for hour in range(first, last + 1)
             if obs.get(hour) is not None]
    if len(there) < (last - first + 1) - 2:
        return None
    return max(there)


def hourly_persistence(obs, valid, cycle):
    """D100.5: the observation k whole days back, the first before c."""
    hour = valid - 24
    while hour >= cycle:
        hour -= 24
    return obs.get(hour)


def daily_persistence(obs, day, cycle, zone):
    """D100.5: the latest local day whose last hour is valid before c."""
    earlier = day
    while True:
        earlier -= timedelta(days=1)
        first, last = day_hours(earlier, zone)
        if last < cycle:
            return observed_maximum(obs, first, last)


def day_cycle(first_hour):
    """D98.10(b): the latest 6-hourly cycle c with c + 4 hours <= s."""
    return (first_hour - 4) // 6 * 6


# ---------------------------------------------------------------- the bar

def part_row(airport, setup, verdict, part, rows):
    """One row of the bar. Each item is (observed, blend, the other)."""
    row = {"icao": airport, "period": setup, "verdict": verdict,
           "part": part, "n": len(rows), "blend_mae": "", "other_mae": "",
           "margin_pct": "", "diff_c": "", "pass": "false"}
    if rows:
        ours = math.fsum(abs(o - f) for o, f, _ in rows) / len(rows)
        other = math.fsum(abs(o - g) for o, _, g in rows) / len(rows)
        row.update(blend_mae=ours, other_mae=other, diff_c=other - ours,
                   margin_pct=100 * (1 - ours / other) if other else "")
        row["pass"] = "true" if ours < other else "false"  # a tie fails
    return row


def three_parts(airport, setup, verdict, common):
    """Items are (observed, blend, raw GFS, GFS curve, persistence)."""
    return [
        part_row(airport, setup, verdict, "raw_gfs",
                 [(o, f, raw) for o, f, raw, _, _ in common]),
        part_row(airport, setup, verdict, "gfs_curve",
                 [(o, f, curve) for o, f, _, curve, _ in common]),
        part_row(airport, setup, verdict, "persistence",
                 [(o, f, p) for o, f, _, _, p in common if p is not None]),
    ]


def score_airport(airport, setup, gfs, blend, maxima, obs, zone):
    nothing = (None, None)
    hourly, sixes = [], []
    for cycle in range(FIRST_CYCLE, LAST_CYCLE + 1, 6):
        for lead in range(3, 49):
            valid = cycle + lead
            seen = obs.get(valid)
            if valid > LAST_VALID or seen is None:
                continue
            mixed, aifs = blend.get((airport, cycle, lead), nothing)
            raw, curve = gfs.get((airport, cycle, lead), nothing)
            if None not in (mixed, raw, curve):
                hourly.append((seen, mixed, raw, curve,
                               hourly_persistence(obs, valid, cycle)))
            if lead % 6 == 0 and mixed is not None and aifs is not None:
                sixes.append((seen, mixed, aifs))

    daily = []
    days = {"days in the period": 0, "no usable observed maximum": 0,
            "no logged blend maximum": 0, "no GFS maximum": 0}
    day = date(2025, 7, 30)
    while day <= date(2026, 8, 2):
        first, last = day_hours(day, zone)
        cycle = day_cycle(first)
        if cycle >= FIRST_CYCLE and last <= LAST_VALID:
            hours = [gfs.get((airport, cycle, hour - cycle), nothing)
                     for hour in range(first, last + 1)]
            raw = highest([pair[0] for pair in hours])
            curve = highest([pair[1] for pair in hours])
            mixed = maxima.get((airport, cycle, day))
            seen = observed_maximum(obs, first, last)
            days["days in the period"] += 1
            days["no usable observed maximum"] += seen is None
            days["no logged blend maximum"] += mixed is None
            days["no GFS maximum"] += raw is None or curve is None
            if None not in (seen, mixed, raw, curve):
                daily.append((seen, mixed, raw, curve,
                              daily_persistence(obs, day, cycle, zone)))
        day += timedelta(days=1)

    rows = three_parts(airport, setup, "hourly", hourly)
    rows += three_parts(airport, setup, "daily", daily)
    rows.append(part_row(airport, setup, "6-hourly", "aifs_curve", sixes))
    return rows, days


def run_setup(job):
    """Everything for one setup, in its own process."""
    logs, setup = job
    folder = Path(logs) / setup
    zones = read_zones()
    gfs, blend, maxima, check, counts = load_setup(
        folder, SETUPS[setup], zones)
    result = {"setup": setup, "counts": counts, "checks": check.done,
              "inexact": check.inexact, "largest": check.largest,
              "failures": check.failures, "rows": [], "days": {}}
    if check.failures:
        return result  # stops here: no observation has been read
    for airport in SETUPS[setup]:
        obs = load_observations(folder / "observations" / f"obs_{airport}.csv")
        rows, days = score_airport(airport, setup, gfs, blend, maxima, obs,
                                   zones[airport])
        result["rows"] += rows
        result["days"][airport] = days
    return result


def make_verdicts(bar):
    """PASS needs every part (SPEC 11.5)."""
    parts = {}
    for row in bar:
        key = (row["icao"], row["period"], row["verdict"])
        parts.setdefault(key, []).append(row["pass"] == "true")
    return [{"icao": icao, "period": period, "verdict": verdict,
             "result": "PASS" if all(passed) else "FAIL"}
            for (icao, period, verdict), passed in parts.items()]


def write_csv(path, rows):
    with open(path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({name: repr(value) if isinstance(value, float)
                             else value for name, value in row.items()})


def compute(logs, out):
    """Steps 1 to 3. True if the two files were written."""
    good = True
    bar = []
    with ProcessPoolExecutor(max_workers=2) as pool:
        for result in pool.map(run_setup, [(logs, name) for name in SETUPS]):
            print(f"{result['setup']}: {result['counts']}")
            print(f"  logged sums: {result['checks']} checked, "
                  f"{result['inexact']} not exact, largest difference "
                  f"{result['largest']:.3g}, {len(result['failures'])} failed")
            for line in result["failures"][:10]:
                print("   ", line)
            for airport, days in result["days"].items():
                print(f"  {airport} {days}")
            good = good and not result["failures"]
            bar += result["rows"]
    if not good:
        print("STOPPED: the logged sums do not hold")
        return False
    verdicts = make_verdicts(bar)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "my_bar.csv", bar)
    write_csv(out / "my_verdicts.csv", verdicts)
    print(f"written: {len(bar)} rows of the bar, {len(verdicts)} verdicts")
    return len(bar) == 84 and len(verdicts) == 36


# --------------------------------------------------------- the comparison

def keyed(path, names, problems):
    table = {}
    for row in read_rows(path):
        key = tuple(row[name] for name in names)
        if key in table:
            problems.append(f"{path.name}: {key} is there twice")
        table[key] = row
    return table


def compare(out, folder):
    """Step 4. Reads both pairs of files back and compares every cell."""
    problems = []
    rows = cells = equal = 0
    largest = 0.0
    keys = ["icao", "period", "verdict"]
    jobs = [("bar.csv", keys + ["part"], ["n", "pass"],
             ["blend_mae", "other_mae", "margin_pct", "diff_c"]),
            ("verdicts.csv", keys, ["result"], [])]
    for name, key_names, exact, close in jobs:
        mine = keyed(out / f"my_{name}", key_names, problems)
        theirs = keyed(folder / name, key_names, problems)
        for key in sorted(set(mine) ^ set(theirs)):
            side = "mine" if key in mine else "theirs"
            problems.append(f"{name}: {key} is only in {side}")
        for key in mine:
            if key not in theirs:
                continue
            rows += 1
            for column in exact + close:
                left, right = mine[key][column], theirs[key][column]
                cells += 1
                same = left == right
                if column in close and left != "" and right != "":
                    gap = abs(float(left) - float(right))
                    if not math.isnan(gap):
                        largest = max(largest, gap)
                    same = gap <= COMPARE_TOLERANCE
                equal += same
                if not same:
                    problems.append(f"{name}: {key} {column}: "
                                    f"mine {left}, theirs {right}")
    print(f"rows compared: {rows} (84 + 36 = 120 expected)")
    print(f"cells equal: {equal} of {cells}")
    print(f"largest difference: {largest:.3g}")
    print(f"disagreements: {len(problems)}")
    for line in problems:
        print("  ", line)
    return not problems and rows == 120


def main():
    parser = argparse.ArgumentParser(
        description="Independent check of the live blend's scoring.")
    parser.add_argument("logs", type=Path)
    parser.add_argument("compare", type=Path)
    parser.add_argument("out", type=Path)
    options = parser.parse_args()
    began = time.time()
    good = compute(options.logs, options.out)
    print(f"compute time: {time.time() - began:.0f} s")
    if good:
        good = compare(options.out, options.compare)
    print("AGREE" if good else "DISAGREE")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
