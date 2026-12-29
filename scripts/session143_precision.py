#!/usr/bin/env python3
"""Session 143, Step 5: how coarse are ECMWF's AIFS files since 2026-10-20, and does it matter? (DECISIONS D139.6)

Modes:
  --probe   (network: Google first, AWS second) For nine cycles from July to December 2026, at steps 6, 24 and 48, reads
            the messages of the eight live parameters and records only how each is packed: bitsPerValue,
            binaryScaleFactor, decimalScaleFactor, packing type, length and generatingProcessIdentifier. The step
            between two neighbouring stored values is 2^binaryScaleFactor x 10^(-decimalScaleFactor). No data value is
            decoded, printed or kept. Writes probe.csv and steps.csv (the largest step per parameter, before and after).
  --effect  (offline, spent data, the six development airports) Rounds every AIFS point value used by the test rows of
            2025-08 to 2026-07 to the nearest multiple of the after-change step, leaves every training row as it is, and
            runs D136.3(b)'s AIFS curve and the blend again. Gate first: the same path with no rounding reproduces the
            saved curve at every row and screen_scores.csv's MAEs exactly. Writes effect.csv and effect.txt.

It describes; it decides nothing, except that a rise of more than 1 % in the blend's average hourly MAE stops the blend
from going live before an owner's ruling (D139.6). Every output is written once, in
data/processed/session143_precision/. No value valid on or after 2026-08-01 is scored, printed or kept.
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
import json  # noqa: E402
import time  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCRIPT = Path(__file__).resolve()
S142 = "session142_fill_and_weights.py"
S142_SHA256 = "6990ae8695bfe54e4196965a57f8f5ef0376b960cf53a5226d6dace264c721dd"      # F187.9
if hashlib.sha256((HERE / S142).read_bytes()).hexdigest() != S142_SHA256:
    raise SystemExit(f"STOP: scripts/{S142} is not the recorded version (F187.9)")
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
import session142_fill_and_weights as M  # noqa: E402
from mlwx import gfs  # noqa: E402  (its HTTP client only)

E, s97, s136, s137 = M.E, M.s97, M.s136, M.E.s137
say, stop = M.say, M.stop

OUT = ROOT / "data" / "processed" / "session143_precision"
SOURCES = (("google", "https://storage.googleapis.com/ecmwf-open-data/"),
           ("aws", "https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com/"))
CHANGE = dt.datetime(2026, 10, 20)                      # D139.6: ECMWF's stated date
CYCLES = tuple(dt.datetime(2026, m, d, h) for m, d, h in (
    (7, 15, 0), (10, 10, 0), (10, 10, 12), (10, 19, 12), (10, 21, 0), (10, 25, 0), (10, 25, 12), (12, 15, 0), (12, 15, 12)))
STEPS = (6, 24, 48)
PARAMS = (("2t", "sfc"), ("2d", "sfc"), ("tcc", "sfc"), ("10u", "sfc"), ("10v", "sfc"), ("t", "850"), ("msl", "sfc"),
          ("ssrd", "sfc"))
PROBE_COLS = ["cycle", "step", "param", "level", "period", "source", "bitsPerValue", "binaryScaleFactor",
              "decimalScaleFactor", "packingType", "length", "generatingProcessIdentifier", "step_size"]
STEP_COLS = ["param", "level", "units", "messages_before", "largest_step_before", "bits_before", "messages_after",
             "largest_step_after", "bits_after"]
UNITS = {"2t": "K", "2d": "K", "tcc": "%", "10u": "m/s", "10v": "m/s", "t": "K", "msl": "Pa", "ssrd": "J/m2"}
RISE = 1.0                                              # per cent, D139.6


# ------------------------------------------------------------------ --probe

def step_size(binary, decimal):
    """The distance between two neighbouring values a GRIB message can hold."""
    return 2.0 ** binary * 10.0 ** (-decimal)


def from_sources(http, path, *args):
    """The body of one file or byte range, Google first, then AWS, and which served it."""
    why = []
    for name, base in SOURCES:
        try:
            return http.get(base + path, *args), name
        except gfs.FetchError as e:
            why.append(str(e))
    stop("neither source has it: " + "; ".join(why))


def packing_of(data):
    """The packing keys of one message. The data section is not decoded."""
    import eccodes as ec
    gid = ec.codes_new_from_message(data)
    try:
        out = {k: ec.codes_get_long(gid, k) for k in ("bitsPerValue", "binaryScaleFactor", "decimalScaleFactor",
                                                      "generatingProcessIdentifier", "dataDate", "dataTime", "endStep")}
        out["shortName"], out["packingType"] = ec.codes_get_string(gid, "shortName"), ec.codes_get_string(gid, "packingType")
        return out
    finally:
        ec.codes_release(gid)


def probe_file(http, cycle, step):
    path = f"{cycle:%Y%m%d}/{cycle:%H}z/aifs-single/0p25/oper/{cycle:%Y%m%d%H}0000-{step}h-oper-fc"
    text, _ = from_sources(http, path + ".index", "idx")
    lines = [json.loads(x) for x in text.decode("ascii").splitlines() if x.strip().startswith("{")]
    rows = []
    for param, level in PARAMS:
        hit = [x for x in lines if x.get("param") == param and (x.get("levtype") == "sfc" if level == "sfc" else
                                                                x.get("levtype") == "pl" and str(x.get("levelist")) == level)]
        if len(hit) != 1:
            stop(f"{path}: {len(hit)} index lines for {param}")
        a, n = int(hit[0]["_offset"]), int(hit[0]["_length"])
        body, src = from_sources(http, path + ".grib2", "message", f"{a}-{a + n - 1}", n)
        k = packing_of(body)
        if (k["shortName"], k["dataDate"], k["dataTime"], k["endStep"]) != (param, int(f"{cycle:%Y%m%d}"), cycle.hour * 100, step):
            stop(f"{path} {param}: the message is {k}")
        rows.append([s136.iso(cycle), step, param, level, "after" if cycle >= CHANGE else "before", src, k["bitsPerValue"],
                     k["binaryScaleFactor"], k["decimalScaleFactor"], k["packingType"], n,
                     k["generatingProcessIdentifier"], repr(step_size(k["binaryScaleFactor"], k["decimalScaleFactor"]))])
    return rows


def largest_steps(rows):
    """Per parameter and period: the number of messages, the largest step and the range of bits per value."""
    out = []
    for param, level in PARAMS:
        line = [param, level, UNITS[param]]
        for period in ("before", "after"):
            sel = [r for r in rows if r[2] == param and r[4] == period]
            bits = sorted({r[6] for r in sel})
            line += [len(sel), repr(max(float(r[12]) for r in sel)), "-".join(str(b) for b in dict.fromkeys((bits[0], bits[-1])))]
        out.append(line)
    return out


def run_probe():
    t = time.time()
    if (OUT / "probe.csv").exists():
        stop("probe.csv is already there, never overwritten")
    http = gfs.Http(timeout=60, retries=3)
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda q: probe_file(http, *q), [(c, s) for c in CYCLES for s in STEPS]))
    rows = [r for q in res for r in q]
    steps = largest_steps(rows)
    s136.write_new(OUT / "probe.csv", s136.csv_bytes(PROBE_COLS, rows))
    s136.write_new(OUT / "steps.csv", s136.csv_bytes(STEP_COLS, steps))
    say(f"PROBE: {len(rows)} messages, served by {dict(Counter(r[5] for r in rows))}; {http.bytes / 1e6:.0f} MB; "
        f"{time.time() - t:.0f} s. Packing keys only; no data value decoded.")
    say(f"generatingProcessIdentifier by period: {sorted({(r[4], r[11]) for r in rows})}; packing "
        f"{sorted({(r[4], r[9]) for r in rows})}")
    for r in steps:
        say(f"  {r[0]:5s} {r[2]:5s} largest step before {float(r[4]):.6g} ({r[5]} bits), after {float(r[7]):.6g} ({r[8]} bits)")
    for p in ("before", "after"):
        say(f"  mean message length {p}: {np.mean([r[10] for r in rows if r[4] == p]):,.0f} bytes")
    return 0


# ------------------------------------------------------------------ --effect

def rounded(values, step):
    """The four point values at the nearest multiple of the step."""
    return [float(np.rint(v / step) * step) for v in values]


def after_steps():
    with open(OUT / "steps.csv", newline="") as f:
        return {r["param"]: float(r["largest_step_after"]) for r in csv.DictReader(f)}


def fit_both(rows, xr):
    """D132.3(c) once, with two predictions of every test row: from its own inputs and from the rounded ones. rows:
    session 137's dict rows; xr: {(cycle, lead): the rounded nine inputs}. The models are the same for both, because no
    training row is rounded. Returns (baseline, baseline from rounded inputs)."""
    plain, rough = {}, {}
    ends = list(s137.MONTHS[1:]) + [s137.LOOK_END]
    for m0, m1 in zip(s137.MONTHS, ends):
        for h in s136.CYCLE_HOURS:
            for n in s136.LEADS:
                cell = sorted((r for r in rows[(h, n)]), key=lambda r: r["cycle"])
                tr = [(r["x"], r["raw"], r["obs"]) for r in cell if r["cc"] and r["valid"] < m0]
                te = [r for r in cell if r["fc"] and m0 <= r["cycle"] < m1]
                if not te:
                    continue
                both = [(r["x"], r["raw"], None) for r in te]
                both += [(xr[(r["cycle"], n)], xr[(r["cycle"], n)][0], None) for r in te]
                fcs = s97.fit_predict(tr, both)
                for i, r in enumerate(te):
                    plain[(r["cycle"], n)], rough[(r["cycle"], n)] = fcs[i], fcs[i + len(te)]
    return plain, rough


def one_airport(icao):
    steps = after_steps()
    table = s136.OUT / f"aifs_dev_{icao}.csv.gz"
    rows = s137.read_table(table, icao, s137.DEV_TABLE_SHA256[icao])
    with gzip.open(table, "rt", newline="") as f:
        elev = {(s136.ptime(r["cycle_utc"]), int(r["lead"])): float(r["elevation_c"]) for r in csv.DictReader(f)}
    w = np.array([p[2] for p in s136.s135.draw_mod.points_of(
        {r["icao"]: r for r in s136.s135.draw_mod.read_csv(s136.s135.S91_TABLE)}[icao])])
    pv, pr = defaultdict(dict), defaultdict(dict)
    for (c, s, p), v in s136.load_values(icao).items():
        c = s136.ptime(c)
        if c >= E.T0 and p in steps:
            pv[c][(s, p)], pr[c][(s, p)] = v, rounded(v, steps[p])
    s96, _ = s136.imports_for_table()
    xr, moved = {}, defaultdict(list)
    for r in rows:
        k = (r["cycle"], r["n"])
        if not E.in_test(r["cycle"]) or not r["fc"]:
            continue
        a, b = (s136.features(q[r["cycle"]], w, elev[k], r["n"], r["valid"], s96.s86.year_fraction)[0] for q in (pv, pr))
        if [a[c] for c in s136.G15_AIFS] != r["x"]:
            stop(f"GATE FAIL at {icao} {k}: the rebuilt inputs are not the saved table's")
        xr[k] = [b[c] for c in s136.G15_AIFS]
        for c in s136.G15_AIFS:
            moved[c].append(abs(b[c] - a[c]))
    cells = defaultdict(list)
    for r in rows:
        cells[(r["h"], r["n"])].append(r)
    base, rough = fit_both(cells, xr)
    test = [r for r in rows if E.in_test(r["cycle"])]
    recs = M.read_pred(M.BIG / f"screen_pred_{icao}.csv.gz", M.SCREEN_SHA256[icao], M.SCREEN_COLS)
    g = {(r["cycle"], r["n"]): r["G"] for r in recs if r["G"] is not None}
    out = {}
    for tag, b in (("0", base), ("1", rough)):
        curve = E.correct_cells(test, b)
        six = {k: E.plain_average(g[k], v) for k, v in curve.items() if k in g}
        hourly = E.hourly_blend(g, six)
        for r in recs:
            k = (r["cycle"], r["n"])
            r["F" + tag], r["A6" + tag], r["A" + tag] = curve.get(k), six.get(k), hourly.get(k, (None, None))[1]
    M.same(recs, (("F0", "F"), ("A60", "A6"), ("A0", "A")), icao)
    want = M.table_of(M.IN140 / "screen_scores.csv", ("set", "airport", "fold", "method"))
    sets = {"6-hourly": E.common([r for r in recs if r["n"] in E.STEPS], ("G", "F", "A6", "B6", "C6")),
            "hourly": E.common(recs, ("raw", "G", "A", "B", "C")),
            "daily": E.common(M.day_rows(M.TZ[icao], recs, ("raw", "G", "A", "A0", "A1")), ("raw", "G", "A"))}
    for where, name, key in (("6-hourly", "aifs_curve", "F"), ("6-hourly", "A", "A6"), ("hourly", "A", "A"), ("daily", "A", "A")):
        q = want[(where, icao, "all", name)]
        if (len(sets[where]), repr(E.mae_of(sets[where], key + "0"))) != (int(q["n"]), q["mae"]):
            stop(f"GATE FAIL at {icao}, {where}, {name}")
        out[(where, name)] = (len(sets[where]), E.mae_of(sets[where], key + "0"), E.mae_of(sets[where], key + "1"))
    return icao, out, {c: (float(np.mean(v)), float(max(v))) for c, v in moved.items()}


def run_effect():
    t = time.time()
    for n in ("effect.csv", "effect.txt"):
        if (OUT / n).exists():
            stop(f"{n} is already there, never overwritten")
    with ProcessPoolExecutor(6) as ex:
        res = list(ex.map(one_airport, M.DEV))
    L = [f"Session 143 --effect (D139.6), {s136.now_utc()}; python {sys.version.split()[0]}, numpy {np.__version__}",
         "DESCRIBED ON SPENT DATA, never a result (SPEC 2.5).",
         "GATE: PASS at 6 of 6 airports. With no rounding, the inputs equal the saved tables' at every test row, the AIFS "
         "curve and the blend equal the saved ones at every row, and the MAEs equal screen_scores.csv's exactly.",
         "steps used: " + "; ".join(f"{p} {s:.6g} {UNITS[p]}" for p, s in after_steps().items()),
         "MAE without rounding, with rounding, change:"]
    rows = []
    for (where, name), label in ((("6-hourly", "aifs_curve"), "AIFS curve, 6-hourly"), (("hourly", "A"), "blend, hourly"),
                                 (("daily", "A"), "blend, daily maximum"), (("6-hourly", "A"), "blend, 6-hourly")):
        for icao, out, _ in res:
            n, a, b = out[(where, name)]
            rows.append([icao, label, n, repr(a), repr(b), repr(100 * (b / a - 1))])
            L.append(f"  {label}, {icao}: n {n}; {a:.4f}, {b:.4f}, {100 * (b / a - 1):+.3f} %")
    a, b = (sum(o[("hourly", "A")][i] for _, o, _ in res) / len(res) for i in (1, 2))
    rise = 100 * (b / a - 1)
    L.append(f"THE BLEND'S AVERAGE HOURLY MAE OVER THE SIX AIRPORTS: {a:.4f} to {b:.4f}, {rise:+.3f} % (the line is +{RISE} %)")
    L.append("ACTION NEEDED: the blend does not go live before an owner's ruling (D139.6)" if rise > RISE else
             "Below the line of D139.6: it decides nothing")
    L.append("mean and largest change of each input, over the six airports: " + "; ".join(
        f"{c} {np.mean([m[c][0] for _, _, m in res]):.3g}, {max(m[c][1] for _, _, m in res):.3g}" for c in s136.G15_AIFS))
    s136.write_new(OUT / "effect.csv", s136.csv_bytes(["airport", "output", "n", "mae_as_saved", "mae_rounded", "change_pct"], rows))
    L += [f"script scripts/{SCRIPT.name} sha256 {s136.sha256_file(SCRIPT)}", f"probe.csv sha256 {s136.sha256_file(OUT / 'probe.csv')}",
          f"steps.csv sha256 {s136.sha256_file(OUT / 'steps.csv')}", f"effect.csv sha256 {s136.sha256_file(OUT / 'effect.csv')}"]
    s136.write_new(OUT / "effect.txt", ("\n".join(L) + "\n").encode("ascii"))
    for x in L:
        say(x)
    say(f"run time {time.time() - t:.0f} s")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--probe", action="store_true")
    g.add_argument("--effect", action="store_true")
    a = ap.parse_args(argv)
    return run_probe() if a.probe else run_effect()


if __name__ == "__main__":
    sys.exit(main())
