"""The monthly AIFS refit (DECISIONS D139.3), and the reader of its models.

Given a month, and per airport the AIFS input rows and the observations: one LightGBM model per airport, cycle hour and
lead (8 leads, 32 per airport), by baseline.fit, on every complete-case row valid before 00:00 UTC on the month's first
day, from cycle 2025-02-26 00z on. That is the claimed method's refit (SPEC 10.3). It computes and prints no error, so
no held-out year is spent (D104.8).

The floor (D139.3): a cell (one cycle hour and lead) with fewer than MIN_ROWS rows gets no model, and its airport no
blend that month. Such an airport is not fitted at all, and it and its short cells are listed.

Output, into a new folder named YYYY-MM: one pack per airport and cycle hour, counts.csv (every cell's rows), refit.json
(the month, the airports fitted and left out) and manifest.txt (SHA-256 and name of each of these files). The SHA-256 of
manifest.txt is the month's one identifier; every blend row cites it.

A cycle uses the newest month's models available whose first day is not after the cycle's start (models_for). A later
month's models would hold observations from after the forecast they serve (D139.3).
"""

import csv
import datetime as dt
import gzip
import hashlib
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import lightgbm as lgb
import numpy as np

from . import aifs, baseline, tables

MIN_ROWS = 365                      # D139.3: about a year of days
CELLS = tuple((h, n) for h in aifs.CYCLE_HOURS for n in aifs.STEPS)
COUNT_COLUMNS = ["airport", "cycle_hour", "lead", "rows", "enough"]
MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def month_start(month):
    """'YYYY-MM' as its first day, 00:00 UTC."""
    if not MONTH.match(month):
        raise ValueError(f"not a month: {month!r}")
    return dt.datetime.strptime(month, "%Y-%m")


def read_input_rows(paths):
    """{icao: [(cycle, lead, nine inputs)]} from files with aifs.ROW_COLUMNS (plain or gzipped): the blend pass's
    aifs/YYYY/MM files, or tables written the same way."""
    out = {}
    for p in paths:
        with (gzip.open(p, "rt", newline="") if str(p).endswith(".gz") else open(p, newline="")) as f:
            rd = csv.DictReader(f)
            if rd.fieldnames != aifs.ROW_COLUMNS:
                raise ValueError(f"{p}: not the AIFS input rows' columns")
            for r in rd:
                out.setdefault(r["airport"], []).append(
                    (tables.parse_time(r["cycle_utc"]), int(r["lead"]), [tables.fval(r[c]) for c in aifs.G15]))
    return out


def training_cells(rows, observed, month):
    """{(cycle hour, lead): [(nine inputs, temp, observation)]} in ascending cycle time: the complete-case rows valid
    before the month's first day, from aifs.FIRST_CYCLE on. rows: (cycle, lead, nine inputs); observed: {valid time:
    value or None}. A row twice is an error."""
    start, cells, seen = month_start(month), {k: [] for k in CELLS}, set()
    for cycle, lead, x in rows:
        if (cycle, lead) in seen:
            raise ValueError(f"cycle {cycle}, lead {lead} is there twice")
        seen.add((cycle, lead))
        valid = cycle + lead * aifs.HOUR
        if cycle < aifs.FIRST_CYCLE or not valid < start or any(v is None for v in x):
            continue
        obs = observed.get(valid)
        if obs is not None:
            cells[(cycle.hour, lead)].append((cycle, x, x[0], obs))
    return {k: [r[1:] for r in sorted(v, key=lambda r: r[0])] for k, v in cells.items()}


def short_cells(cells):
    return [k for k in CELLS if len(cells[k]) < MIN_ROWS]


def pack_name(icao, cycle_hour):
    return baseline.pack_name("aifs", icao, cycle_hour)


def fit_airport(icao, cells, month):
    """{file name: bytes} of one airport's four packs; {} if any cell is below the floor. Equal rows give equal bytes."""
    if short_cells(cells):
        return {}
    out = {}
    for h in aifs.CYCLE_HOURS:
        body = {"airport": icao, "cycle_hour": h, "month": month, "features": aifs.G15,
                "models": {str(n): baseline.fit(cells[(h, n)]).booster_.model_to_string() for n in aifs.STEPS}}
        raw = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("ascii")
        out[pack_name(icao, h)] = gzip.compress(raw, compresslevel=9, mtime=0)
    return out


def _job(args):
    icao, rows, observed, month = args
    cells = training_cells(rows, observed, month)
    return icao, {k: len(v) for k, v in cells.items()}, fit_airport(icao, cells, month)


def refit(month, data, out_root, jobs=1, log=print):
    """Fit one month. data: {icao: (rows, observed)} as training_cells takes them. Writes out_root/<month>, which must
    not exist. Returns (the manifest's SHA-256, airports fitted, {airport left out: its short cells})."""
    month_start(month)
    out = Path(out_root) / month
    out.mkdir(parents=True)                         # an existing folder is an error: nothing is written over
    work = [(icao, rows, observed, month) for icao, (rows, observed) in data.items()]
    if jobs == 1:
        done = [_job(w) for w in work]
    else:
        with ProcessPoolExecutor(jobs) as ex:
            done = list(ex.map(_job, work))
    files, fitted, left_out, lines = {}, [], {}, [",".join(COUNT_COLUMNS)]
    for icao, counts, packs in done:
        lines += [f"{icao},{h},{n},{counts[(h, n)]},{tables.fmt(counts[(h, n)] >= MIN_ROWS)}" for h, n in CELLS]
        files.update(packs)
        if packs:
            fitted.append(icao)
        else:
            left_out[icao] = [f"{h:02d}z lead {n}: {counts[(h, n)]} rows" for h, n in CELLS if counts[(h, n)] < MIN_ROWS]
    files["counts.csv"] = ("\n".join(lines) + "\n").encode("ascii")
    files["refit.json"] = (json.dumps({"month": month, "min_rows": MIN_ROWS, "fitted": fitted, "left_out": left_out},
                                      indent=1, sort_keys=True) + "\n").encode("ascii")
    for name, body in files.items():
        tables.write_new_file(out / name, body)
    text = baseline.manifest_text({name: hashlib.sha256(body).hexdigest() for name, body in files.items()})
    tables.write_new_file(out / baseline.MANIFEST_NAME, text.encode("ascii"))
    sha = baseline.manifest_sha256(text)
    log(f"AIFS refit {month}: {len(fitted)} airports fitted, {len(CELLS)} models each; manifest SHA-256 {sha}")
    for icao, why in left_out.items():
        log(f"  {icao}: no models, {len(why)} cells below {MIN_ROWS} rows, first {why[0]}")
    return sha, fitted, left_out


# ------------------------------------------------------------------ reading a month's models

class MonthModels:
    """One month's models, checked against their manifest."""

    def __init__(self, folder):
        self.folder = Path(folder)
        text = (self.folder / baseline.MANIFEST_NAME).read_text()
        self.manifest_sha = baseline.manifest_sha256(text)
        self.entries = {name: sha for sha, name in (line.split("  ", 1) for line in text.splitlines())}
        info = json.loads(self._read("refit.json"))
        self.month, self.fitted, self.left_out = info["month"], set(info["fitted"]), info["left_out"]
        if self.month != self.folder.name:
            raise ValueError(f"{self.folder}: refit.json is for {self.month}")
        self._boosters = {}

    def _read(self, name):
        body = (self.folder / name).read_bytes()
        if hashlib.sha256(body).hexdigest() != self.entries.get(name):
            raise ValueError(f"{self.folder / name}: SHA-256 differs from the manifest")
        return body

    def baseline(self, icao, cycle_hour, lead, x, temp):
        """The baseline forecast: temp plus the model's output for the nine inputs x."""
        key = (icao, cycle_hour)
        if key not in self._boosters:
            body = json.loads(gzip.decompress(self._read(pack_name(icao, cycle_hour))).decode("ascii"))
            if (body["airport"], body["cycle_hour"], body["month"], body["features"]) != (icao, cycle_hour, self.month, aifs.G15):
                raise ValueError(f"{pack_name(icao, cycle_hour)}: not the expected airport, cycle hour, month or inputs")
            self._boosters[key] = {int(n): lgb.Booster(model_str=s) for n, s in body["models"].items()}
        return temp + float(self._boosters[key][lead].predict(np.array([x], dtype=float))[0])


def models_for(models_root, cycle):
    """The newest month's models under models_root whose first day is not after the cycle's start, or None."""
    months = [p.name for p in Path(models_root).iterdir() if MONTH.match(p.name) and (p / baseline.MANIFEST_NAME).exists()]
    usable = [m for m in months if month_start(m) <= cycle]
    return MonthModels(Path(models_root) / max(usable)) if usable else None
