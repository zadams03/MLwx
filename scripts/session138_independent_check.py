"""Session 138: an independent check of the AIFS look (D133.6).

Written from the rules alone (D132.3(d) to (f), D132.5, D132.6), without
opening the look script. It uses only the standard library and imports no
project script. It writes no files.

For each airport it makes four checks:
  1. rows: each predictions row has its table row, with equal inputs.
  2. persistence: recomputed from the table's own observations.
  3. curve: recomputed as baseline plus b (b is the running correction).
  4. bar: n, MAEs (mean absolute errors), margin, difference, pass or fail
     and verdict equal the stored bar file.

Usage:
  .venv/bin/python scripts/session138_independent_check.py --rehearse
  .venv/bin/python scripts/session138_independent_check.py --claim

Exit code: 0 all equal, 1 a difference, 2 refused.
"""

import argparse
import csv
import gzip
import hashlib
import io
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"
DEV_DIR = PROCESSED / "session136_aifs"
CLAIM_DIR = PROCESSED / "session137_aifs"
LOOK_DIR = PROCESSED / "session138_aifs"

DEV_AIRPORTS = ("EGLC", "LFPG", "KDSM", "YSDU", "KRNO", "KSFO")

# SHA-256 of each claim table, from F181.3.
CLAIM_SHA256 = {
    "EPWA": "6ddfdea3a281910f97c2135c3a94dc8d210b350d483f616567043281cd384ca2",
    "KATL": "f558198d0cfe636694547fe05d1048611c877d06b0829e0dde304483a95abda8",
    "KDAL": "7ca7337978cf052cea25bab8c964dedb4921a150fb4562424b73b8af1051d7ed",
    "RJTT": "03d989c135c9e78e29dffd336757fbf4b771058d7836ce719e8a320d2e7bd55e",
    "ZUUU": "13fa1ca28318d3b90bfbc7fed5228d400997e9a048d1890d76dc341db4631cdd",
    "SBGR": "60d0c17d8ddd972f27bd05eeffd342adda6ae5ff958de2f0c6d093caf4e0329b",
}

W = 0.02  # weight of the newest error in b
LOOK_START = datetime(2025, 8, 1, tzinfo=timezone.utc)
LOOK_END = datetime(2026, 8, 1, tzinfo=timezone.utc)  # first moment after it
LEADS = (6, 12, 18, 24, 30, 36, 42, 48)
TOLERANCE = 1e-9
HALVES = ("raw_aifs", "persistence")
MAX_EXAMPLES = 3


class Problem(Exception):
    """An input that cannot be checked at all."""


# ---------------------------------------------------------------- reading

def number(text):
    """A cell as a float. An empty cell means no value."""
    if text == "":
        return None
    try:
        value = float(text)
    except (TypeError, ValueError):
        raise Problem(f"not a number: {text!r}") from None
    if not math.isfinite(value):
        raise Problem(f"not a finite number: {text!r}")
    return value


def whole(text):
    """A cell as a whole number."""
    value = number(text)
    if value is None or value != int(value):
        raise Problem(f"not a whole number: {text!r}")
    return int(value)


def flag(text):
    """A cell as True or False. Both true/false and 1/0 are accepted."""
    low = str(text).strip().lower()
    if low in ("true", "1"):
        return True
    if low in ("false", "0"):
        return False
    raise Problem(f"not true or false: {text!r}")


def moment(text):
    """A UTC time such as 2025-08-01T00:00Z."""
    try:
        when = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        raise Problem(f"not a time: {text!r}") from None
    if when.tzinfo is None:
        raise Problem(f"time without a zone: {text!r}")
    return when


def parse_csv(data, name, needed):
    """Rows of a CSV given as bytes (gzip or plain)."""
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    reader = csv.DictReader(io.StringIO(data.decode("utf-8"), newline=""))
    missing = [c for c in needed if c not in (reader.fieldnames or [])]
    if missing:
        raise Problem(f"{name}: missing columns {missing}")
    return list(reader)


def read_bytes(path):
    try:
        return Path(path).read_bytes()
    except OSError as err:
        raise Problem(f"cannot read {path}: {err.strerror}") from None


def table_from_bytes(data, name, icao):
    """The table's rows, keyed by (cycle, lead)."""
    needed = ("station", "cycle_utc", "lead", "valid_utc", "temp", "obs_tmpc",
              "persistence_c", "features_complete", "complete_case")
    table = {}
    for r in parse_csv(data, name, needed):
        if r["station"] != icao:
            raise Problem(f"{name}: a row for {r['station']!r}")
        key = (moment(r["cycle_utc"]), whole(r["lead"]))
        if key in table:
            raise Problem(f"{name}: two rows for {label(key)}")
        table[key] = {
            "valid": moment(r["valid_utc"]),
            "obs": number(r["obs_tmpc"]),
            "raw": number(r["temp"]),
            "persistence": number(r["persistence_c"]),
            "features_complete": flag(r["features_complete"]),
            "complete_case": flag(r["complete_case"]),
        }
    return table


def predictions_from_bytes(data, name, claim):
    """Predictions rows, as a list for each airport."""
    airport = "icao" if claim else "airport"
    baseline = "baseline" if claim else "incumbent"
    needed = [airport, "cycle_utc", "cycle_hour", "lead", "valid_utc",
              "obs_tmpc", "raw_aifs", baseline]
    if claim:
        needed += ["scored", "curve", "persistence"]
    by_airport = {}
    for r in parse_csv(data, name, needed):
        row = {
            "cycle": moment(r["cycle_utc"]),
            "hour": whole(r["cycle_hour"]),
            "lead": whole(r["lead"]),
            "valid": moment(r["valid_utc"]),
            "obs": number(r["obs_tmpc"]),
            "raw": number(r["raw_aifs"]),
            "baseline": number(r[baseline]),
            # The development file holds scored rows only.
            "scored": flag(r["scored"]) if claim else True,
        }
        if claim:
            row["curve"] = number(r["curve"])
            row["persistence"] = number(r["persistence"])
        by_airport.setdefault(r[airport], []).append(row)
    return by_airport


def label(key):
    cycle, lead = key
    return f"{cycle:%Y-%m-%dT%H:%MZ} lead {lead}"


# ------------------------------------------------------- the rules, worked out

def in_look(cycle):
    return LOOK_START <= cycle < LOOK_END


def persistence_source(cycle, valid):
    """The latest time before the cycle that is whole days before valid."""
    source = valid - timedelta(days=1)
    while source >= cycle:
        source -= timedelta(days=1)
    return source


def observations(table):
    """Observation at each valid time, and a list of any disagreements."""
    obs, bad = {}, []
    for key, t in table.items():
        if obs.setdefault(t["valid"], t["obs"]) != t["obs"]:
            bad.append(f"{label(key)}: two observations for one valid time")
    return obs, bad


def recompute_curve(rows):
    """Baseline plus b for each row, in the order given.

    One tracker per cycle hour and lead. An error (observation minus
    baseline) enters b only when its valid time is before the cycle of the
    row being forecast. Only a scored row with an observation has an error.
    """
    curve = [None] * len(rows)
    trackers = {}
    for i, r in enumerate(rows):
        trackers.setdefault((r["cycle"].hour, r["lead"]), []).append(i)
    for members in trackers.values():
        errors = sorted(
            (rows[i]["valid"], rows[i]["obs"] - rows[i]["baseline"])
            for i in members
            if rows[i]["scored"] and rows[i]["obs"] is not None
            and rows[i]["baseline"] is not None)
        b, used = 0.0, 0
        for i in sorted(members, key=lambda i: rows[i]["cycle"]):
            while used < len(errors) and errors[used][0] < rows[i]["cycle"]:
                b = (1.0 - W) * b + W * errors[used][1]
                used += 1
            if rows[i]["baseline"] is not None:
                curve[i] = rows[i]["baseline"] + b
    return curve


def score_half(triples):
    """One half of the bar, from (observation, curve, reference) values."""
    n = len(triples)
    if n == 0:
        return {"n": 0, "curve_mae": None, "other_mae": None,
                "margin_pct": None, "diff_c": None, "half_pass": False}
    curve_mae = math.fsum(abs(c - o) for o, c, _ in triples) / n
    other_mae = math.fsum(abs(x - o) for o, _, x in triples) / n
    margin = None
    if other_mae > 0:
        margin = 100.0 * (1.0 - curve_mae / other_mae)
    return {"n": n, "curve_mae": curve_mae, "other_mae": other_mae,
            "margin_pct": margin, "diff_c": other_mae - curve_mae,
            "half_pass": curve_mae < other_mae}


def score(rows, curve, persistence):
    """Both halves and the verdict for one airport."""
    common = [(r["obs"], c, r["raw"], p)
              for r, c, p in zip(rows, curve, persistence)
              if r["scored"] and r["lead"] in LEADS
              and None not in (r["obs"], c, r["raw"])]
    halves = {
        "raw_aifs": score_half([(o, c, x) for o, c, x, _ in common]),
        "persistence": score_half(
            [(o, c, p) for o, c, _, p in common if p is not None]),
    }
    passed = all(h["half_pass"] for h in halves.values())
    return halves, "PASS" if passed else "FAIL"


# ------------------------------------------------------------- the checks

def close(a, b):
    if a is None or b is None:
        return a is b
    return abs(a - b) <= TOLERANCE


def check_rows(rows, table, claim):
    """Check 1. Returns the differences found."""
    bad, seen = [], set()
    names = ("obs", "raw", "persistence") if claim else ("obs", "raw")
    for r in rows:
        key = (r["cycle"], r["lead"])
        if key in seen:
            bad.append(f"{label(key)}: two predictions rows")
        seen.add(key)
        if not in_look(r["cycle"]):
            bad.append(f"{label(key)}: cycle is outside the look")
        if (r["hour"] != r["cycle"].hour
                or r["valid"] != r["cycle"] + timedelta(hours=r["lead"])):
            bad.append(f"{label(key)}: cycle hour or valid time is wrong")
        t = table.get(key)
        if t is None:
            bad.append(f"{label(key)}: no table row")
            continue
        if t["valid"] != r["valid"]:
            bad.append(f"{label(key)}: valid time differs from the table")
        for name in names:
            if r[name] != t[name]:
                bad.append(f"{label(key)}: {name} {r[name]}, table {t[name]}")
        if r["scored"] != t["complete_case"]:
            bad.append(f"{label(key)}: scored {r['scored']}, "
                       f"table complete_case {t['complete_case']}")
        if r["scored"] and r["obs"] is None:
            bad.append(f"{label(key)}: scored without an observation")
    if claim:
        due = {k for k, t in table.items()
               if in_look(k[0]) and t["features_complete"]}
        bad += [f"{label(k)}: table row not in predictions"
                for k in sorted(due - seen)]
        bad += [f"{label(k)}: predicted, but features not complete"
                for k in sorted((seen - due) & set(table))]
    return bad


def check_persistence(rows, table):
    """Check 2. Returns the recomputed values and the differences found."""
    obs, bad = observations(table)
    values = []
    for r in rows:
        key = (r["cycle"], r["lead"])
        p = obs.get(persistence_source(r["cycle"], r["valid"]))
        values.append(p)
        if key in table and table[key]["persistence"] != p:
            bad.append(f"{label(key)}: recomputed {p}, "
                       f"table {table[key]['persistence']}")
    return values, bad


def check_curve(rows, curve):
    """Check 3, against the stored curve."""
    return [f"{label((r['cycle'], r['lead']))}: recomputed {c}, "
            f"stored {r['curve']}"
            for r, c in zip(rows, curve) if not close(c, r["curve"])]


def check_bar(results, data, name):
    """Check 4. Returns the differences found for each airport."""
    columns = ("n", "curve_mae", "other_mae", "margin_pct", "diff_c")
    stored = {}
    bad = {icao: [] for icao in results}
    for r in parse_csv(data, name,
                       ("icao", "half") + columns + ("half_pass", "verdict")):
        key = (r["icao"], r["half"])
        if r["icao"] not in results or r["half"] not in HALVES:
            raise Problem(f"{name}: unexpected row {key}")
        if key in stored:
            raise Problem(f"{name}: two rows for {key}")
        stored[key] = r
    for icao, (halves, verdict) in results.items():
        for half in HALVES:
            s = stored.get((icao, half))
            if s is None:
                bad[icao].append(f"{half}: no stored row")
                continue
            mine = halves[half]
            for c in columns:
                value = number(s[c])
                same = value == mine[c] if c == "n" else close(value, mine[c])
                if not same:
                    bad[icao].append(f"{half} {c}: mine {mine[c]}, "
                                     f"stored {s[c] or 'empty'}")
            if flag(s["half_pass"]) != mine["half_pass"]:
                bad[icao].append(f"{half}: pass or fail differs")
            if s["verdict"] != verdict:
                bad[icao].append(f"{half}: verdict mine {verdict}, "
                                 f"stored {s['verdict']}")
    return bad


# --------------------------------------------------------------- printing

def report(name, bad, compared):
    print(f"  {name}: {'FAIL' if bad else 'PASS'}, {compared}"
          + (f", {len(bad)} differences" if bad else ""))
    for line in bad[:MAX_EXAMPLES]:
        print(f"    {line}")
    return not bad


def show(value, form):
    return "none" if value is None else format(value, form)


def print_results(results):
    print("Own results (margin in %, difference in degrees C)")
    print("  icao half             n curve_mae other_mae   margin"
          "    diff half verdict")
    for icao, (halves, verdict) in results.items():
        for half in HALVES:
            h = halves[half]
            word = "pass" if h["half_pass"] else "fail"
            if h["n"] == 0:
                word = "fail (no rows)"
            print(f"  {icao} {half:<11}{h['n']:>7}"
                  f" {show(h['curve_mae'], '.6f'):>9}"
                  f" {show(h['other_mae'], '.6f'):>9}"
                  f" {show(h['margin_pct'], '+.3f'):>8}"
                  f" {show(h['diff_c'], '+.4f'):>7} {word} {verdict}")
    margins = [(h["margin_pct"], icao, half)
               for icao, (halves, _) in results.items()
               for half, h in halves.items() if h["margin_pct"] is not None]
    if margins:
        m, icao, half = min(margins)
        print(f"  smallest margin: {m:+.3f} % ({icao}, {half})")
    passes = sum(verdict == "PASS" for _, verdict in results.values())
    print(f"  passes at {passes} of {len(results)} airports", flush=True)


def run(airports, tables, predictions, claim, bar_path):
    """All checks. The stored bar is opened only after the own results."""
    ok = True
    extra = sorted(set(predictions) - set(airports))
    if extra:
        print(f"FAIL: predictions for other airports: {extra}")
        ok = False
    results = {}
    for icao in airports:
        rows, table = predictions.get(icao, []), tables[icao]
        blank = sum(r["obs"] is None for r in rows)
        print(f"{icao}: {len(rows)} predictions rows, {blank} with no "
              "observation")
        ok &= report("1 rows", check_rows(rows, table, claim),
                     f"{len(rows)} rows compared")
        persistence, bad = check_persistence(rows, table)
        ok &= report("2 persistence", bad, f"{len(rows)} rows compared")
        curve = recompute_curve(rows)
        if claim:
            ok &= report("3 curve", check_curve(rows, curve),
                         f"{len(rows)} rows compared")
        else:
            print(f"  3 curve: {len(rows)} rows recomputed, none stored to "
                  "compare (check 4 tests it)")
        results[icao] = score(rows, curve, persistence)
    print_results(results)
    print(f"Check 4, against {bar_path.name}")
    differences = check_bar(results, read_bytes(bar_path), bar_path.name)
    for icao, bad in differences.items():
        n = results[icao][0]["raw_aifs"]["n"]
        ok &= report(f"4 bar {icao}", bad, f"2 halves compared, n {n}")
    return bool(ok)


def rehearse():
    tables = {}
    for icao in DEV_AIRPORTS:
        path = DEV_DIR / f"aifs_dev_{icao}.csv.gz"
        tables[icao] = table_from_bytes(read_bytes(path), path.name, icao)
    path = DEV_DIR / "structure_predictions.csv.gz"
    predictions = predictions_from_bytes(read_bytes(path), path.name, False)
    return run(DEV_AIRPORTS, tables, predictions, False,
               CLAIM_DIR / "gate_bar.csv")


def claim_check():
    # The caller has already made sure that the look's folder exists.
    contents = {}
    for icao, expected in CLAIM_SHA256.items():
        path = CLAIM_DIR / f"aifs_claim_{icao}.csv.gz"
        contents[icao] = read_bytes(path)
        if hashlib.sha256(contents[icao]).hexdigest() != expected:
            raise Problem(f"{path.name}: SHA-256 is not F181.3's")
    print(f"SHA-256 of the claim tables: PASS, {len(contents)} files")
    tables = {icao: table_from_bytes(data, f"aifs_claim_{icao}", icao)
              for icao, data in contents.items()}
    path = LOOK_DIR / "look_predictions.csv.gz"
    predictions = predictions_from_bytes(read_bytes(path), path.name, True)
    return run(tuple(CLAIM_SHA256), tables, predictions, True,
               LOOK_DIR / "look_bar.csv")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Independent look check")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--rehearse", action="store_true")
    mode.add_argument("--claim", action="store_true")
    args = parser.parse_args(argv)
    if args.claim and not LOOK_DIR.is_dir():
        print(f"REFUSED: {LOOK_DIR.name} does not exist, so the look has "
              "not been run. No claim table was opened.")
        return 2
    try:
        ok = claim_check() if args.claim else rehearse()
    except Problem as err:
        print(f"FAIL: {err}")
        ok = False
    print(f"OVERALL: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
