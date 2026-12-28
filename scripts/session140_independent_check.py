"""Independent check of stage E's bar: the gate (--rehearse) or the look (--claim).

Written from the text of DECISIONS D136 (with D79.1, D82.8, D97.4 to D97.7, D98.10 and D100.5),
without opening the project's scripts. It fits no model and writes no file. From the saved
predictions (raw forecasts and baselines only) and the tables' observations it works out again both
drift corrections, the 6-hourly blend (method A, the plain average), the shift, the hourly blend,
persistence, the daily maxima, the bar and the verdicts. Then it compares them with the saved ones.

How to run it, from the repo root:
    .venv/bin/python scripts/session140_independent_check.py --rehearse   (six development airports)
    .venv/bin/python scripts/session140_independent_check.py --claim      (six claim airports)
Exit code: 0 if everything agrees, 1 if anything disagrees, 2 if an input file is not there.
"""

import argparse
import csv
import gzip
import math
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent

MODES = {
    "rehearse": {
        "airports": {
            "EGLC": "Europe/London", "LFPG": "Europe/Paris", "KDSM": "America/Chicago",
            "YSDU": "Australia/Sydney", "KRNO": "America/Los_Angeles", "KSFO": "America/Los_Angeles",
        },
        "pred": "../MLwx-stagee/gate_pred_{}.csv.gz",
        "tables": ("../MLwx-stagec/stagec_dev_{}.csv.gz", "../MLwx-stagec/stagec_dev_f025_048_{}.csv.gz"),
        "bar": "data/processed/session140_stage_e/gate_bar.csv",
        "verdicts": "data/processed/session140_stage_e/gate_verdicts.csv",
    },
    "claim": {
        "airports": {
            "EHAM": "Europe/Amsterdam", "KMIA": "America/New_York", "KSEA": "America/Los_Angeles",
            "OEJN": "Asia/Riyadh", "WSSS": "Asia/Singapore", "SAEZ": "America/Argentina/Buenos_Aires",
        },
        "pred": "../MLwx-stagee/look_pred_{}.csv.gz",
        "tables": ("../MLwx-live-build/tables/onboard_f000_024_{}.csv.gz",
                   "../MLwx-live-build/tables/onboard_f025_048_{}.csv.gz"),
        "bar": "data/processed/session141_stage_e/look_bar.csv",
        "verdicts": "data/processed/session141_stage_e/look_verdicts.csv",
    },
}

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)
WEIGHT = 0.02      # D97.4
TOLERANCE = 1e-9
LEADS = range(3, 49)
STEPS = range(6, 49, 6)
PARTS = {
    "hourly": ("raw_gfs", "gfs_curve", "persistence"),
    "daily": ("raw_gfs", "gfs_curve", "persistence"),
    "6-hourly": ("aifs_curve",),
}
BAR_NUMBERS = ("blend_mae", "other_mae", "margin_pct", "diff_c")
SAVED = ("obs", "gfs_curve", "aifs_curve", "blend_6hourly", "shift", "blend", "persistence")


class Stop(Exception):
    """An input breaks a rule, so nothing can be derived from it."""


def to_hour(text):
    """A time such as 2025-08-01T00:00Z as whole hours since 1970. All times here are such numbers."""
    seconds = (datetime.strptime(text, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc) - EPOCH).total_seconds()
    if seconds % 3600:
        raise Stop(f"not a whole hour: {text}")
    return int(seconds // 3600)


def number(text):
    """A number, or None if the field is empty."""
    if text == "":
        return None
    value = float(text)
    if not math.isfinite(value):
        raise Stop(f"not a finite number: {text}")
    return value


T0 = to_hour("2025-08-01T00:00Z")            # first test cycle
LAST_CYCLE = to_hour("2026-07-31T18:00Z")
LAST_VALID = to_hour("2026-07-31T23:00Z")    # nothing valid after this is used
TABLE_FROM = to_hour("2025-07-20T00:00Z")    # older rows are not needed


# ---------------------------------------------------------------- reading

def read_predictions(path):
    """{(cycle, lead): row}, each row a dict of numbers or None."""
    rows = {}
    names = ("raw_gfs", "gfs_baseline", "raw_aifs", "aifs_baseline") + SAVED
    with gzip.open(path, "rt", newline="") as handle:
        for line in csv.DictReader(handle):
            cycle, lead, valid = to_hour(line["cycle_utc"]), int(line["lead"]), to_hour(line["valid_utc"])
            where = f"{path.name} cycle {line['cycle_utc']} lead {lead}"
            if valid != cycle + lead or int(line["cycle_hour"]) != cycle % 24:
                raise Stop(f"{where}: its times do not fit together")
            if lead not in LEADS or cycle % 6 or not T0 <= cycle <= LAST_CYCLE or valid > LAST_VALID:
                raise Stop(f"{where}: not a test row")
            if (cycle, lead) in rows:
                raise Stop(f"{where}: there twice")
            row = {name: number(line[name]) for name in names}
            if lead % 6 and (row["raw_aifs"] is not None or row["aifs_baseline"] is not None):
                raise Stop(f"{where}: an AIFS value between the 6-hourly steps")
            rows[cycle, lead] = row
    return rows


def read_tables(paths):
    """The observation at each valid hour (None if empty), and the test rows the tables hold."""
    seen, test_rows, hours = {}, set(), {}
    for path in paths:
        with gzip.open(path, "rt", newline="") as handle:
            reader = csv.reader(handle)
            header = next(reader)
            i_cycle, i_lead, i_valid, i_obs = (
                header.index(name) for name in ("cycle_utc", "lead", "valid_utc", "obs_tmpc"))
            for line in reader:
                text = line[i_valid]
                if text < "2025-07-20":
                    continue
                valid = hours.get(text)
                if valid is None:
                    valid = hours[text] = to_hour(text)
                if not TABLE_FROM <= valid <= LAST_VALID:
                    continue
                obs = number(line[i_obs])
                if seen.setdefault(valid, obs) != obs:
                    raise Stop(f"{path.name}: two different observations at {text}")
                lead = int(line[i_lead])
                cycle = valid - lead
                if to_hour(line[i_cycle]) != cycle:
                    raise Stop(f"{path.name}: cycle and lead do not give {text}")
                if lead in LEADS and T0 <= cycle <= LAST_CYCLE:
                    test_rows.add((cycle, lead))
    return seen, test_rows


# ---------------------------------------------------------------- curves and blend

def drift_corrected(baseline, obs):
    """D97: baseline plus b, one tracker per cycle hour and lead.

    baseline is {(cycle, lead): value or None}. The forecast from cycle c uses only errors valid
    before c. A row with no observation is corrected but gives no error.
    """
    cells = defaultdict(list)
    for (cycle, lead), value in baseline.items():
        if value is not None:
            cells[cycle % 24, lead].append((cycle, value))
    curve = {}
    for (_, lead), items in cells.items():
        items.sort()
        b, next_error = 0.0, 0
        for cycle, value in items:
            # Take in, in time order, every error of this cell that is valid before this cycle.
            while items[next_error][0] + lead < cycle:
                past_cycle, past_value = items[next_error]
                past_obs = obs.get(past_cycle + lead)
                if past_obs is not None:
                    b = (1 - WEIGHT) * b + WEIGHT * (past_obs - past_value)
                next_error += 1
            curve[cycle, lead] = value + b
    return curve


def six_hourly_blend(gfs, aifs):
    """D136.5(a): the plain average, at the 6-hourly leads where both curves have a value."""
    return {key: (gfs[key] + aifs[key]) / 2 for key in aifs if key in gfs and key[1] in STEPS}


def hourly_shift(keys, gfs, blend6):
    """D136.4: the shift at every hourly row, left out where a step it needs is missing."""
    at_step = {key: blend6[key] - gfs[key] for key in blend6}
    shift = {}
    for cycle, lead in keys:
        if lead <= 6 or lead % 6 == 0:
            value = at_step.get((cycle, max(lead, 6)))
        else:
            low = lead - lead % 6
            first, second = at_step.get((cycle, low)), at_step.get((cycle, low + 6))
            value = None
            if first is not None and second is not None:
                value = first + (second - first) * (lead - low) / 6
        if value is not None:
            shift[cycle, lead] = value
    return shift


def hourly_persistence(keys, obs):
    """D100.5: the observation at v - 24k hours, k the smallest that is before the cycle."""
    result = {}
    for cycle, lead in keys:
        k = 1
        while cycle + lead - 24 * k >= cycle:
            k += 1
        value = obs.get(cycle + lead - 24 * k)
        if value is not None:
            result[cycle, lead] = value
    return result


# ---------------------------------------------------------------- daily maximum

def local_days(zone_name):
    """[(date, [UTC hours])] for every whole local day from 2025-07-20 to the last valid hour."""
    zone = ZoneInfo(zone_name)
    days = defaultdict(list)
    # Two days more at each end, so that the days at the ends can be seen to be cut and left out.
    for hour in range(TABLE_FROM - 48, LAST_VALID + 49):
        days[(EPOCH + hour * HOUR).astimezone(zone).date()].append(hour)
    return [(day, hours) for day, hours in sorted(days.items())
            if hours[0] >= TABLE_FROM and hours[-1] <= LAST_VALID]


def observed_maximum(hours, obs):
    """D82.8: the highest hourly value, or None if more than 2 hours of the day are missing."""
    values = [obs[hour] for hour in hours if obs.get(hour) is not None]
    return max(values) if values and len(values) >= len(hours) - 2 else None


def daily_rows(zone_name, obs, methods):
    """D98.10: one row per day used, and a count of the days left out by reason."""
    days = local_days(zone_name)
    maxima = [observed_maximum(hours, obs) for _, hours in days]
    rows, counts = [], defaultdict(int)
    for index, (day, hours) in enumerate(days):
        cycle = (hours[0] - 4) // 6 * 6      # latest 00, 06, 12 or 18 UTC cycle with c + 4 <= start
        if cycle < T0:
            counts["before the first cycle"] += 1
            continue
        forecasts = {}
        for name, values in methods.items():
            hourly = [values.get((cycle, hour - cycle)) for hour in hours]
            forecasts[name] = None if None in hourly else max(hourly)
        if maxima[index] is None:
            counts["no observed maximum"] += 1
            continue
        if None in forecasts.values():
            counts["a forecast maximum missing"] += 1
            continue
        # The latest local day whose last hour is before the cycle; no older day stands in for it.
        earlier = [i for i in range(index) if days[i][1][-1] < cycle]
        forecasts["persistence"] = maxima[earlier[-1]] if earlier else None
        forecasts["obs"] = maxima[index]
        rows.append(forecasts)
        counts["used"] += 1
    return rows, dict(counts)


# ---------------------------------------------------------------- the bar

def bar_row(rows, other):
    """One part of the bar, on the rows where the other method has a value."""
    rows = [row for row in rows if row[other] is not None]
    if not rows:
        return {"n": 0, "blend_mae": None, "other_mae": None, "margin_pct": None, "diff_c": None, "pass": False}
    blend = math.fsum(abs(row["obs"] - row["blend"]) for row in rows) / len(rows)
    rival = math.fsum(abs(row["obs"] - row[other]) for row in rows) / len(rows)
    return {
        "n": len(rows), "blend_mae": blend, "other_mae": rival,
        "margin_pct": 100 * (1 - blend / rival) if rival else None,
        "diff_c": rival - blend, "pass": blend < rival,
    }


def derive(zone_name, predictions, obs):
    """All the derived columns, the bar rows, the verdicts and the day counts of one airport."""
    raw = {key: row["raw_gfs"] for key, row in predictions.items()}
    gfs = drift_corrected({key: row["gfs_baseline"] for key, row in predictions.items()}, obs)
    aifs = drift_corrected({key: row["aifs_baseline"] for key, row in predictions.items()}, obs)
    blend6 = six_hourly_blend(gfs, aifs)
    # A shift is added only where the GFS curve has a value. The shift itself does not need one.
    shift = hourly_shift(predictions, gfs, blend6)
    blend = {key: gfs[key] + shift[key] for key in shift if key in gfs}
    persistence = hourly_persistence(predictions, obs)
    observed = {(cycle, lead): obs.get(cycle + lead) for cycle, lead in predictions}
    derived = {"obs": observed, "gfs_curve": gfs, "aifs_curve": aifs, "blend_6hourly": blend6,
               "shift": shift, "blend": blend, "persistence": persistence}

    hourly = [{"obs": observed[key], "raw_gfs": raw[key], "gfs_curve": gfs[key], "blend": blend[key],
               "persistence": persistence.get(key)}
              for key in predictions if observed[key] is not None and raw[key] is not None and key in blend]
    six = [{"obs": observed[key], "aifs_curve": aifs[key], "blend": blend[key]}
           for key in predictions
           if key[1] in STEPS and observed[key] is not None and key in blend and key in aifs]
    daily, day_counts = daily_rows(zone_name, obs, {"raw_gfs": raw, "gfs_curve": gfs, "blend": blend})

    sets = {"hourly": hourly, "daily": daily, "6-hourly": six}
    bar = {(verdict, part): bar_row(sets[verdict], part) for verdict in PARTS for part in PARTS[verdict]}
    verdicts = {verdict: "PASS" if all(bar[verdict, part]["pass"] for part in parts) else "FAIL"
                for verdict, parts in PARTS.items()}
    return derived, bar, verdicts, day_counts


def compare_columns(predictions, derived):
    """{column: (largest difference, rows with a value on one side only)}."""
    result = {}
    for name in SAVED:
        largest, one_sided = 0.0, 0
        for key, row in predictions.items():
            mine, saved = derived[name].get(key), row[name]
            if (mine is None) != (saved is None):
                one_sided += 1
            elif mine is not None:
                largest = max(largest, abs(mine - saved))
        result[name] = (largest, one_sided)
    return result


def check_airport(icao, zone_name, prediction_path, table_paths):
    """Everything for one airport, in its own process."""
    try:
        predictions = read_predictions(prediction_path)
        obs, table_rows = read_tables(table_paths)
        derived, bar, verdicts, day_counts = derive(zone_name, predictions, obs)
    except Stop as problem:
        return {"icao": icao, "stop": str(problem)}
    return {
        "icao": icao, "stop": None, "rows": len(predictions), "blend_rows": len(derived["blend"]),
        "columns": compare_columns(predictions, derived), "bar": bar, "verdicts": verdicts, "days": day_counts,
        "only_table": len(table_rows - predictions.keys()), "only_pred": len(predictions.keys() - table_rows),
    }


# ---------------------------------------------------------------- comparison

def read_keyed(path, key_names, problems):
    """{key: line} of a small CSV file. A key that is there twice is a disagreement."""
    lines = {}
    with open(path, newline="") as handle:
        for line in csv.DictReader(handle):
            key = tuple(line[name] for name in key_names)
            if key in lines:
                problems.append(f"{path.name}: {key} is there twice")
            lines[key] = line
    return lines


def compare_bar(mine, path, problems):
    """Returns (rows that agree, largest difference in any number)."""
    saved = read_keyed(path, ("icao", "verdict", "part"), problems)
    agree, largest = 0, 0.0
    for key, row in mine.items():
        if key not in saved:
            problems.append(f"{path.name}: {key} is missing")
            continue
        line, wrong = saved[key], []
        if line["n"] != str(row["n"]):
            wrong.append(f"n derived {row['n']}, saved {line['n']}")
        if line["pass"] != str(row["pass"]).lower():
            wrong.append(f"pass derived {str(row['pass']).lower()}, saved {line['pass']}")
        for name in BAR_NUMBERS:
            try:
                value = number(line[name])
            except (Stop, ValueError):
                wrong.append(f"{name} saved as {line[name]!r}, not a number")
                continue
            if value is not None and row[name] is not None:
                difference = abs(value - row[name])
                largest = max(largest, difference)
                if difference <= TOLERANCE:
                    continue
            elif value is None and row[name] is None:
                continue
            wrong.append(f"{name} derived {row[name]}, saved {value}")
        if wrong:
            problems.append(f"{path.name}: {key}: " + "; ".join(wrong))
        else:
            agree += 1
    problems.extend(f"{path.name}: {key} was not expected" for key in saved if key not in mine)
    return agree, largest


def compare_verdicts(mine, path, problems):
    """Returns the number of verdicts that agree."""
    saved = read_keyed(path, ("icao", "verdict"), problems)
    agree = 0
    for key, result in mine.items():
        got = saved[key]["result"] if key in saved else "missing"
        if got == result:
            agree += 1
        else:
            problems.append(f"{path.name}: {key}: derived {result}, saved {got}")
    problems.extend(f"{path.name}: {key} was not expected" for key in saved if key not in mine)
    return agree


def report_airport(result, problems):
    """Print one airport's summary and note its disagreements."""
    icao = result["icao"]
    if result["stop"]:
        print(f"{icao}: STOPPED: {result['stop']}")
        problems.append(f"{icao}: stopped: {result['stop']}")
        return
    print(f"{icao}: {result['rows']} rows, {result['blend_rows']} with a blend; days: "
          + ", ".join(f"{count} {reason}" for reason, count in sorted(result["days"].items())))
    print("    largest difference (rows with a value on one side only): "
          + ", ".join(f"{name} {big:.1e} ({odd})" for name, (big, odd) in result["columns"].items()))
    for name, (big, odd) in result["columns"].items():
        if big > TOLERANCE:
            problems.append(f"{icao}: column {name}: largest difference {big}")
        if odd:
            problems.append(f"{icao}: column {name}: {odd} rows have a value on one side only")
    for name, text in (("only_table", "tables but not in the predictions"),
                       ("only_pred", "predictions but not in the tables")):
        if result[name]:
            problems.append(f"{icao}: {result[name]} test rows are in the {text}")


def run(airports, prediction_paths, table_paths, bar_path, verdict_path):
    """Derive, compare and print. Returns the exit code."""
    needed = [*prediction_paths.values(), *(p for pair in table_paths.values() for p in pair), bar_path, verdict_path]
    missing = [path for path in needed if not path.is_file()]
    if missing:
        print("REFUSED: these input files are not there:")
        for path in missing:
            print(f"  {path}")
        return 2

    problems = []
    with ProcessPoolExecutor(max_workers=5) as pool:
        jobs = [pool.submit(check_airport, icao, zone, prediction_paths[icao], table_paths[icao])
                for icao, zone in airports.items()]
        results = [job.result() for job in jobs]
    for result in results:
        report_airport(result, problems)

    done = [result for result in results if not result["stop"]]
    bar = {(r["icao"], *key): row for r in done for key, row in r["bar"].items()}
    verdicts = {(r["icao"], verdict): value for r in done for verdict, value in r["verdicts"].items()}
    bar_agree, largest = compare_bar(bar, bar_path, problems)
    verdict_agree = compare_verdicts(verdicts, verdict_path, problems)
    print(f"bar rows agreeing: {bar_agree} of {7 * len(airports)}")
    print(f"verdicts agreeing: {verdict_agree} of {3 * len(airports)}")
    print(f"largest difference in any bar number: {largest:.1e}")
    for problem in problems:
        print(f"DISAGREEMENT: {problem}")
    print("INDEPENDENT CHECK: " + ("FAIL" if problems else "PASS"))
    return 1 if problems else 0


def main():
    parser = argparse.ArgumentParser(description="Independent check of stage E's bar.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--rehearse", action="store_true", help="the six development airports")
    group.add_argument("--claim", action="store_true", help="the six claim airports")
    mode = MODES["claim" if parser.parse_args().claim else "rehearse"]
    airports = mode["airports"]
    return run(airports,
               {icao: ROOT / mode["pred"].format(icao) for icao in airports},
               {icao: tuple(ROOT / name.format(icao) for name in mode["tables"]) for icao in airports},
               ROOT / mode["bar"], ROOT / mode["verdicts"])


if __name__ == "__main__":
    sys.exit(main())
