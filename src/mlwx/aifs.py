"""The AIFS adapter: ECMWF's AIFS Single, fetched, checked and turned into model inputs (DECISIONS D139.2, D139.4).

Ported from scripts/session135_aifs_pull.py (index_select, check_message, point_values), scripts/session113_
comparison_pull.py (grid_signature) and scripts/session136_aifs_screen.py (features, version_label), which are the
reference and are never edited. Its settings are here, not in config.py, which is pinned (D125.4).

For one cycle it reads the .index of each step's file, then the needed GRIB2 messages by byte range, from Google's copy of
ECMWF's open data first and from ECMWF's own bucket on AWS if Google fails. Only the values at each airport's four grid
points are kept: the points and weights of its GFS table (D130.8).

The guard, as gfs.py's. Before a value is used, a message's name, level, units, run, valid time and grid are checked, and
the values must be finite at every airport. The grid must be one of the two geometries the archive has used; the points
are found on it by coordinates. Anything wrong in a message, a field or a grid raises gfs.GuardStop: the cycle has no
blend. A file not there yet, a network error or a short body raises gfs.FetchError: it is tried again (D139.4).

Nothing is filled: a cycle missing any message has no blend at all.

    python -m mlwx.aifs --build-constants --pulls ../MLwx-aifs-pull ../MLwx-aifs-pull2
        writes data/aifs_airports.csv and its meta file, once, from the pulls' step-0 surface geopotential.
"""

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import http.client
import json
import math
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import eccodes as ec
import numpy as np

from . import config, features as gfs_features, gfs

SOURCES = (("google", "https://storage.googleapis.com/ecmwf-open-data/"),
           ("aws", "https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com/"))
FOLDER = "aifs-single/0p25/oper"             # the operational folder only, never experimental (D130.9)
STEPS = tuple(range(6, 49, 6))               # AIFS's own steps (D130.5)
CYCLE_HOURS = (0, 6, 12, 18)
FIRST_CYCLE = dt.datetime(2025, 2, 26, 0)    # D130.9
V2_FIRST_CYCLE = dt.datetime(2026, 5, 12, 6)     # D131.5
HOUR = dt.timedelta(hours=1)

# param: (level type in the .index, level, typeOfLevel, level value, units). Session 135's EXPECT and UNITS.
FIELDS = {
    "2t": ("sfc", "sfc", "heightAboveGround", 2, "K"), "2d": ("sfc", "sfc", "heightAboveGround", 2, "K"),
    "tcc": ("sfc", "sfc", None, None, "%"), "10u": ("sfc", "sfc", "heightAboveGround", 10, "m s**-1"),
    "10v": ("sfc", "sfc", "heightAboveGround", 10, "m s**-1"), "t": ("pl", "850", "isobaricInhPa", 850, "K"),
    "msl": ("sfc", "sfc", None, None, "Pa"), "ssrd": ("sfc", "sfc", "surface", None, "J m**-2"),
}
STEP0 = ("msl", "ssrd")                      # at step 0 only these two are needed (D131.4)

# The two grid geometries of the archive (D131.2, D131.5): session 113's signature, and session 135's label for it.
SIGNATURE_KEYS = ("gridType", "Ni", "Nj", "Nx", "Ny", "latitudeOfFirstGridPointInDegrees",
                  "longitudeOfFirstGridPointInDegrees", "latitudeOfLastGridPointInDegrees",
                  "longitudeOfLastGridPointInDegrees", "iDirectionIncrementInDegrees", "jDirectionIncrementInDegrees",
                  "scanningMode", "radius")
_SIG = ("gridType=regular_ll|Ni=1440|Nj=721|Nx=1440|Ny=721|latitudeOfFirstGridPointInDegrees=90.0|"
        "longitudeOfFirstGridPointInDegrees={}|latitudeOfLastGridPointInDegrees=-90.0|longitudeOfLastGridPointInDegrees={}|"
        "iDirectionIncrementInDegrees=0.25|jDirectionIncrementInDegrees=0.25|scanningMode=0|radius=6371229")
GRIDS = {_SIG.format("180.0", "179.75"): "aifs_344b2a77", _SIG.format("0.0", "359.75"): "aifs_d0b88101"}

LAPSE_C_PER_KM = 7.429                       # SPEC 5.2, D108.3
G0 = 9.80665                                 # geopotential to metres (D108.3)
AIRPORTS_FILE = config.DATA / "aifs_airports.csv"

# The nine model inputs, SPEC 8.8 G15 with the two AIFS columns at R's and T's places (D131.4), then every column.
G15 = ["temp", "season_sin", "season_cos", "cloud_cover", "wind_speed_10m", "dewpoint_depression_t2m_floored",
       "lapse_rate_t2_t850", "dswrf_6h_wm2", "pressure_tendency_6h_hpa"]
FEATURE_COLS = ["temp", "temperature_grib_c", "t2m_raw", "cloud_cover", "wind_speed_10m", "dew_point_2m", "t850",
                "dewpoint_depression_t2m_floored", "lapse_rate_t2_t850", "dswrf_6h_wm2", "pressure_tendency_6h_hpa",
                "season_sin", "season_cos"]
ROW_COLUMNS = ["airport", "cycle_utc", "lead", "valid_utc"] + FEATURE_COLS + ["elevation_c", "version", "process", "grid"]


def version_label(cycle):
    """D131.5: v2 for cycles from 2026-05-12 06z, v1 before. A later version gets its own row by an owner's entry; the
    process identifier in each row shows a change at once (D139.5(c))."""
    return "v2" if cycle >= V2_FIRST_CYCLE else "v1"


def file_path(cycle, step):
    return f"{cycle:%Y%m%d}/{cycle:%H}z/{FOLDER}/{cycle:%Y%m%d%H}0000-{step}h-oper-fc"


def params_at(step):
    return STEP0 if step == 0 else tuple(FIELDS)


# ------------------------------------------------------------------ the airports

@dataclass(frozen=True)
class Airport:
    station: str
    icao: str
    time_zone: str
    points: tuple            # ((lat, lon), ...) of the four grid points, session 91's p1 to p4
    weights: tuple           # their bilinear weights, same order
    elevation: dict          # grid label: the constant added to 2 m temperature, degrees C (D132.3(b))


def load_airports(path=None):
    """The live airports with their AIFS elevation constants, in gfs_airports.csv's order."""
    with open(path or AIRPORTS_FILE, newline="") as f:
        rows = {r["icao"]: r for r in csv.DictReader(f)}
    airports = config.load_airports(config.GFS)
    if set(rows) != {a.icao for a in airports}:
        raise ValueError("aifs_airports.csv and gfs_airports.csv do not list the same airports")
    return [Airport(a.station, a.icao, a.time_zone, a.points, a.weights,
                    {lab: float(rows[a.icao][f"elevation_c_{lab}"]) for lab in GRIDS.values()}) for a in airports]


# ------------------------------------------------------------------ the .index and the guard

def index_select(text, cycle, step):
    """{param: (offset, length)} of the needed messages, from one file's .index. Exactly one line per field, with the
    run and step checked; anything else is a guard stop."""
    try:
        lines = [json.loads(x) for x in text.splitlines() if x.strip()]
    except ValueError as e:
        raise gfs.GuardStop(f"AIFS step {step}: unreadable index: {e}") from e
    out = {}
    for p in params_at(step):
        levtype, level = FIELDS[p][:2]
        hit = [x for x in lines if x.get("param") == p and x.get("levtype") == levtype
               and (levtype != "pl" or str(x.get("levelist")) == level)]
        if len(hit) != 1:
            raise gfs.GuardStop(f"AIFS step {step}: {len(hit)} index lines for {p}, expected 1")
        x = hit[0]
        if (str(x.get("date")), str(x.get("time")), str(x.get("step"))) != (f"{cycle:%Y%m%d}", f"{cycle:%H}00", str(step)):
            raise gfs.GuardStop(f"AIFS step {step} {p}: index line for {x.get('date')} {x.get('time')} step {x.get('step')}")
        out[p] = (int(x["_offset"]), int(x["_length"]))
    return out


def _get(gid, key):
    try:
        return ec.codes_get(gid, key)
    except ec.CodesInternalError:
        return None


def grid_label(gid):
    """The label of the message's grid geometry; a geometry that is not one of the two known ones is a guard stop."""
    sig = "|".join(f"{k}={v}" for k, v in ((k, _get(gid, k)) for k in SIGNATURE_KEYS) if v is not None)
    if sig not in GRIDS:
        raise gfs.GuardStop(f"AIFS grid not known: {sig}")
    return GRIDS[sig]


def check_message(gid, param, cycle, step):
    """Session 135's checks of a decoded message, before any value is read. Returns (grid label, process identifier)."""
    _, _, level_type, level, units = FIELDS[param]
    valid = cycle + step * HOUR
    want = {"shortName": param, "units": units, "dataDate": int(f"{cycle:%Y%m%d}"), "dataTime": cycle.hour * 100,
            "validityDate": int(f"{valid:%Y%m%d}"), "validityTime": valid.hour * 100}
    if level_type is not None:
        want["typeOfLevel"] = level_type
    if level is not None:
        want["level"] = level
    wrong = [f"{k} {_get(gid, k)}, expected {v}" for k, v in want.items() if _get(gid, k) != v]
    if wrong:
        raise gfs.GuardStop(f"AIFS {param} step {step}: " + "; ".join(wrong))
    return grid_label(gid), str(_get(gid, "generatingProcessIdentifier"))


_positions = {}
_ec_lock = threading.Lock()


def positions(gid, label, airports):
    """The index of every airport's four points on this grid, found by coordinates and checked against the message's own
    coordinates. Worked out once per grid and airport list."""
    key = (label, tuple(a.icao for a in airports))
    if key not in _positions:
        lats, lons = ec.codes_get_array(gid, "latitudes"), ec.codes_get_array(gid, "longitudes")
        lon0 = float(lons[0]) % 360.0
        out = []
        for a in airports:
            idx = []
            for lat, lon in a.points:
                k = round((90.0 - lat) / 0.25) * 1440 + round(((lon - lon0) % 360.0) / 0.25) % 1440
                if float(lats[k]) != lat or float(lons[k]) % 360.0 != lon % 360.0:
                    raise gfs.GuardStop(f"AIFS grid {label}: {a.icao}'s point {lat}, {lon} is not on it")
                idx.append(k)
            out.append(idx)
        _positions[key] = out
    return _positions[key]


def read_message(data, param, cycle, step, airports):
    """One message's checked values: ({icao: four values}, grid label, process identifier)."""
    with _ec_lock:
        try:
            gid = ec.codes_new_from_message(data)
        except Exception as e:  # noqa: BLE001  (an eccodes error on a message is a guard failure)
            raise gfs.GuardStop(f"AIFS {param} step {step}: the message could not be opened: {e!r}") from e
        try:
            label, process = check_message(gid, param, cycle, step)
            pos = positions(gid, label, airports)
            values, missing = ec.codes_get_values(gid), ec.codes_get_double(gid, "missingValue")
        except gfs.GuardStop:
            raise
        except Exception as e:  # noqa: BLE001
            raise gfs.GuardStop(f"AIFS {param} step {step}: the message could not be read: {e!r}") from e
        finally:
            ec.codes_release(gid)
    out = {}
    for a, idx in zip(airports, pos):
        four = [float(values[k]) for k in idx]
        if any(not math.isfinite(v) or v == missing for v in four):
            raise gfs.GuardStop(f"AIFS {param} step {step}: missing or non-finite value at {a.icao}")
        out[a.icao] = four
    return out, label, process


# ------------------------------------------------------------------ the fetch

class Http:
    """gfs.Http's retry policy, for one source: network errors, 429, 5xx and a short or broken body are tried again with
    a growing wait; anything else, a 404 included (a file not there yet), is a FetchError at once. It names no project in
    its requests."""

    def __init__(self, tries, timeout, sleep=time.sleep):
        self.tries, self.timeout, self.sleep, self.bytes = tries, timeout, sleep, 0
        self._lock = threading.Lock()

    def get(self, url, kind, byte_range=None, expected_len=None):
        last = None
        for attempt in range(self.tries):
            if attempt:
                self.sleep(2.0 ** attempt)
            try:
                req = urllib.request.Request(url, headers={"Range": f"bytes={byte_range}"} if byte_range else {})
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    status, body = r.status, r.read()
            except urllib.error.HTTPError as e:
                last = f"HTTP {e.code}"
                if e.code == 429 or e.code >= 500:
                    continue
                break
            except (OSError, http.client.HTTPException) as e:        # URLError and timeouts are OSErrors
                last = f"network error {e!r}"
                continue
            if status != (206 if byte_range else 200):
                last = f"HTTP {status}"
                break
            if expected_len is not None and len(body) != expected_len:
                last = f"short body, {len(body)} of {expected_len} bytes"
                continue
            if kind == "message" and (body[:4] != b"GRIB" or body[-4:] != b"7777"):
                last = "broken body (no GRIB or 7777 marker)"
                continue
            with self._lock:
                self.bytes += len(body)
            return body
        raise gfs.FetchError(f"{url} {byte_range or ''}: {last}")


class Sources:
    """The two copies of the archive. Google is tried twice, then AWS up to four times."""

    def __init__(self, https=None):
        self.https = https or {"google": Http(tries=2, timeout=30), "aws": Http(tries=4, timeout=60)}
        self.served = Counter()          # messages, by source
        self._lock = threading.Lock()

    def get(self, path, kind, byte_range=None, expected_len=None):
        if f"/{FOLDER}/" not in path:
            raise ValueError(f"not the operational AIFS Single folder: {path}")
        why = []
        for name, base in SOURCES:
            try:
                body = self.https[name].get(base + path, kind, byte_range, expected_len)
            except gfs.FetchError as e:
                why.append(f"{name}: {e}")
                continue
            if kind == "message":
                with self._lock:
                    self.served[name] += 1
            return body
        raise gfs.FetchError("AIFS: " + "; ".join(why))

    @property
    def bytes(self):
        return sum(h.bytes for h in self.https.values())


class CycleValues:
    """One cycle: values[(step, param)] = {icao: four values}; process[(step, param)]; the grid label."""

    def __init__(self, cycle, values, process, grid):
        self.cycle, self.values, self.process, self.grid = cycle, values, process, grid

    def of(self, icao):
        return {k: v[icao] for k, v in self.values.items()}


def fetch_cycle(airports, cycle, sources=None, workers=8):
    """Every message of one cycle, checked. Raises gfs.GuardStop or gfs.FetchError; on either, nothing is returned."""
    if cycle < FIRST_CYCLE or cycle.hour not in CYCLE_HOURS or cycle.minute:
        raise ValueError(f"not an AIFS cycle: {cycle}")
    sources = sources or Sources()
    stopped = threading.Event()

    def guarded(fn, *args):
        """After the first failure the rest of the cycle is not fetched."""
        if stopped.is_set():
            return None
        try:
            return fn(*args)
        except (gfs.GuardStop, gfs.FetchError) as e:
            stopped.set()
            return e

    def index(step):
        try:
            text = sources.get(file_path(cycle, step) + ".index", "idx").decode("ascii")
        except UnicodeDecodeError as e:
            raise gfs.GuardStop(f"AIFS step {step}: unreadable index: {e}") from e
        return [(step, p, off, n) for p, (off, n) in index_select(text, cycle, step).items()]

    def message(step, param, off, n):
        data = sources.get(file_path(cycle, step) + ".grib2", "message", f"{off}-{off + n - 1}", n)
        return (step, param), read_message(data, param, cycle, step, airports)

    def all_of(ex, fn, jobs):
        res = list(ex.map(lambda j: guarded(fn, *j), jobs))
        errors = [r for r in res if isinstance(r, Exception)]
        if errors:       # a guard failure outranks a fetch error: it will not go away by trying again (gfs.py)
            raise ([e for e in errors if isinstance(e, gfs.GuardStop)] or errors)[0]
        return res

    with ThreadPoolExecutor(max_workers=workers) as ex:
        plans = all_of(ex, index, [(STEPS[-1],)])            # the last step arrives last: a cheap check first
        plans += all_of(ex, index, [(s,) for s in (0,) + STEPS[:-1]])
        got = dict(all_of(ex, message, [job for plan in plans for job in plan]))
    labels = {label for _, label, _ in got.values()}
    if len(labels) != 1:
        raise gfs.GuardStop(f"AIFS: one cycle on several grids: {sorted(labels)}")
    return CycleValues(cycle, {k: v for k, (v, _, _) in got.items()}, {k: p for k, (_, _, p) in got.items()}, labels.pop())


# ------------------------------------------------------------------ the features (D131.4)

def features(pv, weights, elevation, lead, valid):
    """The columns of one row from the four-point values {(step, param): four}. Session 136's arithmetic, rounding and
    order, bit for bit. Every message is there (fetch_cycle), so no column can be empty."""
    w = np.asarray(weights, dtype=float)

    def ip(step, param):
        return float(w @ np.asarray(pv[(step, param)], dtype=float))

    out = {}
    temp = round((ip(lead, "2t") - 273.15) + elevation, 3)                  # SPEC 8.8 G4: rounded after the constant
    out["temp"] = out["temperature_grib_c"] = temp
    out["t2m_raw"] = round(temp - elevation, 3)
    out["cloud_cover"] = round(ip(lead, "tcc"), 3)                          # %, as issued
    out["wind_speed_10m"] = round(((ip(lead, "10u") ** 2 + ip(lead, "10v") ** 2) ** 0.5) * 3.6, 3)
    out["dew_point_2m"] = round(ip(lead, "2d") - 273.15, 3)
    out["t850"] = round(ip(lead, "t") - 273.15, 3)
    out["dewpoint_depression_t2m_floored"] = max(round(out["t2m_raw"] - (ip(lead, "2d") - 273.15), 3), 0.0)
    out["lapse_rate_t2_t850"] = round(out["t2m_raw"] - (ip(lead, "t") - 273.15), 3)
    out["dswrf_6h_wm2"] = round((ip(lead, "ssrd") - ip(lead - 6, "ssrd")) / 21600.0, 3)      # mean over the 6 h before
    out["pressure_tendency_6h_hpa"] = round(round(ip(lead, "msl") / 100.0, 3) - round(ip(lead - 6, "msl") / 100.0, 3), 3)
    yf = gfs_features.year_fraction(valid.date())
    out["season_sin"], out["season_cos"] = math.sin(2 * math.pi * yf), math.cos(2 * math.pi * yf)
    bad = [c for c, v in out.items() if not math.isfinite(v)]
    if bad:
        raise gfs.GuardStop(f"AIFS lead {lead}: non-finite {', '.join(bad)}")
    return out


def row_messages(lead):
    """The (step, param) pairs one row is made from (D131.5)."""
    return [(lead, p) for p in FIELDS] + [(lead - 6, p) for p in STEP0]


def build_rows(airports, cv):
    """{icao: {lead: row}} of one cycle, each row with ROW_COLUMNS' values (times as datetimes)."""
    out = {}
    for a in airports:
        pv, elev = cv.of(a.icao), a.elevation[cv.grid]
        out[a.icao] = {}
        for n in STEPS:
            valid = cv.cycle + n * HOUR
            row = {"airport": a.icao, "cycle": cv.cycle, "lead": n, "valid": valid}
            row.update(features(pv, a.weights, elev, n, valid))
            row.update(elevation_c=elev, version=version_label(cv.cycle), grid=cv.grid,
                       process="+".join(sorted({cv.process[k] for k in row_messages(n)})))
            out[a.icao][n] = row
    return out


def vector(row):
    """The nine model inputs in G15's order."""
    return [row[c] for c in G15]


# ------------------------------------------------------------------ the elevation constants (D132.3(b), D108.3)

def elevation_constant(terrain_m, station_m):
    return round(LAPSE_C_PER_KM * (terrain_m - station_m) / 1000.0, 4)


def station_elevations(root):
    """{icao: (metres, source file)}, D108.3: the elevation GFS's own adjustment uses at the development airports, and
    IEM's elevation (session90_airports.csv) at every other one."""
    out = {}
    dev = {a.station: a.icao for a in config.load_airports(config.GFS) if a.role == "development"}
    with open(root / "data/processed/session90_airports.csv", newline="") as f:
        for r in csv.DictReader(f):
            out[r["icao"]] = (float(r["elevation_m"]), "data/processed/session90_airports.csv")
    for name in ("data/raw/diagnostics/session37/session37_elevation_correction_params.csv",
                 "data/raw/diagnostics/session76/session76_elevation_correction_params.csv"):
        with open(root / name, newline="") as f:
            for r in csv.DictReader(f):
                out[dev[r["station"]]] = (float(r["om_grid_elev_m"]), name)
    return out


def build_constants(pulls, out_path, root):
    """aifs_airports.csv, from the step-0 geopotential in the pulls: per grid, the first cycle's heights, as session 136.
    Written once. Returns the most distinct height sets seen at one airport and grid (1 when the terrain never moves)."""
    airports = config.load_airports(config.GFS)
    station = station_elevations(root)
    heights, used = defaultdict(dict), []
    for pull in map(Path, pulls):
        for done in sorted(pull.glob("*/done.txt")):
            with gzip.open(done.parent / "manifest.csv.gz", "rt", newline="") as f:
                grid = {r["msg"]: r["grid"] for r in csv.DictReader(f) if r["param"] == "z"}
            for a in airports:
                p = done.parent / f"aifs_{a.icao}.csv.gz"
                if not p.exists():
                    continue
                with gzip.open(p, "rt", newline="") as f:
                    for r in csv.DictReader(f):
                        if r["param"] == "z" and int(r["step"]) == 0:
                            four = tuple(float(r[f"v{k}"]) / G0 for k in range(1, 5))
                            heights[(a.icao, grid[r["msg"]])][r["cycle"]] = four
        used.append(pull)
    labels, rows, most = list(GRIDS.values()), [], 0
    for a in airports:
        w, terrain, const = np.array(a.weights), [], []
        for lab in labels:
            sets = heights[(a.icao, lab)]
            most = max(most, len(set(sets.values())))
            hz = float(w @ np.array(sets[min(sets)]))
            terrain.append(repr(hz))
            const.append(repr(elevation_constant(hz, station[a.icao][0])))
        rows.append([a.icao, repr(station[a.icao][0]), station[a.icao][1]] + terrain + const)
    cols = (["icao", "station_elevation_m", "station_elevation_source"] + [f"terrain_m_{x}" for x in labels]
            + [f"elevation_c_{x}" for x in labels])
    text = "\n".join(",".join(r) for r in [cols] + rows) + "\n"
    with open(out_path, "x", newline="") as f:
        f.write(text)
    meta = ["aifs_airports.csv: AIFS's own terrain and the elevation constant at the 49 live airports (DECISIONS D139.2)",
            "by python -m mlwx.aifs --build-constants (session 143)",
            "terrain: step-0 surface geopotential / 9.80665 at the airport's four points, bilinear weights; the first cycle "
            "on each grid (D132.3(b))",
            "constant: 7.429 degrees C per km x (terrain - station elevation), 4 decimals (D108.3)",
            f"most distinct sets of heights at one airport and grid: {most}"]
    meta += [f"input ../{p.name} (read only): meta.txt sha256 {hashlib.sha256((p / 'meta.txt').read_bytes()).hexdigest()}, "
             f"verify.txt sha256 {hashlib.sha256((p / 'verify.txt').read_bytes()).hexdigest()}" for p in used]
    meta += [f"input {n} sha256 {hashlib.sha256((root / n).read_bytes()).hexdigest()}" for n in sorted({s for _, s in station.values()})]
    meta.append(f"aifs_airports.csv sha256 {hashlib.sha256(text.encode()).hexdigest()}")
    with open(str(out_path) + ".meta.txt", "x") as f:
        f.write("\n".join(meta) + "\n")
    return most


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the AIFS elevation constants of the live airports, once.")
    ap.add_argument("--build-constants", action="store_true", required=True)
    ap.add_argument("--pulls", nargs="+", required=True, help="the AIFS pull folders (read only)")
    ap.add_argument("--out", default=str(AIRPORTS_FILE))
    a = ap.parse_args(argv)
    most = build_constants(a.pulls, a.out, Path(__file__).resolve().parents[2])
    print(f"wrote {a.out} and its meta file; most distinct height sets at one airport and grid: {most}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
