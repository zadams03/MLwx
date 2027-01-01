"""Stage E's live blend (DECISIONS D139, session 143): the AIFS adapter, the monthly refit and the blend pass.
The tests are offline, on made-up values, and write only to temporary folders.

Run from the repo root: .venv/bin/python -m unittest discover -s tests

The gates of session 143's Steps 6 to 8 are here too, but run only by hand, because they read the owner's pull and
prediction folders beside the repo (read only) or the network, and take longer:

    .venv/bin/python tests/test_live_blend.py --gate aifs-offline     Step 6 (a), (b)
    .venv/bin/python tests/test_live_blend.py --gate aifs-live        Step 6 (c), (d): network, headers and counts only
    .venv/bin/python tests/test_live_blend.py --gate refit            Step 7: the row counts, and 2026-07 refitted
    .venv/bin/python tests/test_live_blend.py --gate replay           Step 8 (a): a year, cycle by cycle, at 3 airports
"""

import argparse
import csv
import datetime as dt
import gzip
import io
import json
import math
import os
import random
import shutil
import sys
import tempfile
import time
import unittest
import urllib.error
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
os.environ.setdefault("MLWX_LIBOMP_PATH_SET", "1")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import eccodes as ec  # noqa: E402
import numpy as np  # noqa: E402

import test_live as live  # noqa: E402  (its fake fetchers and synthetic cycles)
from mlwx import (aifs, aifs_refit, baseline, blend, config, dailymax, gfs, observations, page,  # noqa: E402
                  prediction_log, runner, tables, tracker)
from mlwx import state as state_mod  # noqa: E402

HOUR = dt.timedelta(hours=1)
BESIDE = ROOT.parent
PULLS = (BESIDE / "MLwx-aifs-pull", BESIDE / "MLwx-aifs-pull2")
PROCESSED = ROOT / "data" / "processed"
DEV = ("EGLC", "LFPG", "KDSM", "YSDU", "KRNO", "KSFO")
CLAIM = ("EHAM", "KMIA", "KSEA", "OEJN", "WSSS", "SAEZ")

# ------------------------------------------------------------------ made-up AIFS data

AIRPORTS = aifs.load_airports()
SHORT_STEP = "RCSS"                      # the airport the fake models leave out
BASE = {"2t": 285.0, "2d": 280.0, "tcc": 40.0, "10u": 2.0, "10v": -1.0, "t": 280.0, "msl": 101300.0, "ssrd": 0.0}


def fake_values(cycle, seed=1):
    """An aifs.CycleValues with plausible values at every airport."""
    rng = random.Random(f"{seed}-{cycle:%Y%m%d%H}")
    values = {(n, p): {a.icao: [BASE[p] + (n * 40000.0 if p == "ssrd" else 0.0) + rng.uniform(-1, 1) for _ in range(4)]
                       for a in AIRPORTS} for n in (0,) + aifs.STEPS for p in aifs.params_at(n)}
    return aifs.CycleValues(cycle, values, dict.fromkeys(values, "5"), "aifs_344b2a77")


def fake_aifs(calls=None, fail=None):
    def fetch(airports, cycle):
        if calls is not None:
            calls.append(cycle)
        if fail and cycle in fail:
            raise fail[cycle]
        return fake_values(cycle)
    return fetch


def fake_obs(station, d1, d2):
    """One report an hour over the days asked for: a smooth made-up day, a little different at each station."""
    t = dt.datetime.combine(d1, dt.time())
    hours = [t + k * HOUR for k in range(24 * ((d2 - d1).days + 1))]
    return live.obs_text(station, [(h, 12.0 + 5 * math.sin((h.hour - 9) * math.pi / 12) + len(station) + ord(station[-1]) % 7)
                                   for h in hours])


class FakeMonth:
    month, manifest_sha = "2026-10", "cd" * 32
    fitted = {a.icao for a in AIRPORTS} - {SHORT_STEP}

    def baseline(self, icao, cycle_hour, lead, x, temp):
        return temp - 0.5 + 0.01 * lead


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="test_live_blend_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)


# ------------------------------------------------------------------ the adapter (Step 6)

def message(param, cycle, step, lon0=180.0, tweak=None, missing_at=None):
    """A GRIB2 message for one field on AIFS's grid, each value its own grid index over 1e6 above a base."""
    gid = ec.codes_grib_new_from_samples("regular_ll_sfc_grib2")
    try:
        level_type = aifs.FIELDS[param][2]
        keys = {"centre": "ecmf", "Ni": 1440, "Nj": 721, "latitudeOfFirstGridPointInDegrees": 90.0,
                "longitudeOfFirstGridPointInDegrees": lon0, "latitudeOfLastGridPointInDegrees": -90.0,
                "longitudeOfLastGridPointInDegrees": (lon0 - 0.25) % 360, "iDirectionIncrementInDegrees": 0.25,
                "jDirectionIncrementInDegrees": 0.25, "dataDate": int(f"{cycle:%Y%m%d}"), "dataTime": cycle.hour * 100,
                "stepUnits": 1}
        for k, v in keys.items():
            ec.codes_set(gid, k, v)
        ec.codes_set(gid, "shortName", param)
        if level_type == "isobaricInhPa":
            ec.codes_set(gid, "level", 850)
        ec.codes_set(gid, "stepRange" if param == "ssrd" else "endStep", f"0-{step}" if param == "ssrd" else step)
        for k, v in (tweak or {}).items():
            ec.codes_set(gid, k, v)
        vals = 1000.0 + np.arange(1440 * 721, dtype=float) / 1000.0
        if missing_at is not None:
            ec.codes_set(gid, "bitmapPresent", 1)
            vals[missing_at] = ec.codes_get_double(gid, "missingValue")
        ec.codes_set(gid, "bitsPerValue", 24)
        ec.codes_set_values(gid, vals)
        return ec.codes_get_message(gid)
    finally:
        ec.codes_release(gid)


def index_text(cycle, step, drop=(), twice=(), **change):
    lines, off = [], 0
    for p, (levtype, level, *_ ) in aifs.FIELDS.items():
        x = {"date": f"{cycle:%Y%m%d}", "time": f"{cycle:%H}00", "step": str(step), "levtype": levtype, "param": p,
             "_offset": off, "_length": 10, **change}
        if levtype == "pl":
            x["levelist"] = level
            lines.append(json.dumps(dict(x, levelist="500")))
        off += 10
        if p not in drop:
            lines += [json.dumps(x)] * (2 if p in twice else 1)
    return "\n".join(lines) + "\n"


class AifsAdapter(Case):
    C = dt.datetime(2026, 11, 3, 6)

    def test_index_select_finds_one_line_per_field(self):
        got = aifs.index_select(index_text(self.C, 12), self.C, 12)
        self.assertEqual(list(got), list(aifs.FIELDS))
        self.assertEqual(got["t"], (50, 10))
        self.assertEqual(set(aifs.index_select(index_text(self.C, 0), self.C, 0)), {"msl", "ssrd"})
        for text in (index_text(self.C, 12, drop=("2d",)), index_text(self.C, 12, twice=("2d",)), index_text(self.C, 18),
                     index_text(self.C, 12, date="20261102"), "not json\n"):
            with self.assertRaises(gfs.GuardStop):
                aifs.index_select(text, self.C, 12)

    def test_values_are_read_by_coordinates_on_both_grids(self):
        """The two geometries start at different longitudes; each airport's points are found on both."""
        a = next(x for x in AIRPORTS if x.icao == "EGLC")
        for lon0, label in ((180.0, "aifs_344b2a77"), (0.0, "aifs_d0b88101")):
            out, got, process = aifs.read_message(message("2t", self.C, 12, lon0), "2t", self.C, 12, AIRPORTS)
            self.assertEqual(got, label)
            self.assertEqual(set(out), {x.icao for x in AIRPORTS})
            for (lat, lon), v in zip(a.points, out["EGLC"]):
                k = round((90 - lat) / 0.25) * 1440 + round(((lon - lon0) % 360) / 0.25)
                self.assertAlmostEqual(v, 1000.0 + k / 1000.0, places=3)

    def test_a_wrong_message_field_grid_or_value_is_a_guard_stop(self):
        a = AIRPORTS[0]
        k = round((90 - a.points[0][0]) / 0.25) * 1440 + round(((a.points[0][1] - 180.0) % 360) / 0.25)
        bad = [("another field", "2d", self.C, 12, {}), ("another step", "2t", self.C, 18, {}),
               ("another run", "2t", self.C - 6 * HOUR, 12, {}), ("a third grid", "2t", self.C, 12, {"lon0": 90.0}),
               ("a missing value", "2t", self.C, 12, {"missing_at": k})]
        for name, param, cycle, step, kw in bad:
            with self.subTest(name), self.assertRaises(gfs.GuardStop):
                aifs.read_message(message(param, cycle, step, **kw), "2t", self.C, 12, AIRPORTS)
        with self.assertRaises(gfs.GuardStop):
            aifs.read_message(b"not a message", "2t", self.C, 12, AIRPORTS)

    def test_google_is_first_and_aws_second_and_only_the_operational_folder(self):
        seen = []

        class Http:
            bytes = 0

            def __init__(self, name, ok):
                self.name, self.ok = name, ok

            def get(self, url, kind, byte_range=None, expected_len=None):
                seen.append(self.name)
                if not self.ok:
                    raise gfs.FetchError("HTTP 404")
                return b"x"

        path = aifs.file_path(self.C, 6) + ".grib2"
        self.assertEqual(path, "20261103/06z/aifs-single/0p25/oper/20261103060000-6h-oper-fc.grib2")
        src = aifs.Sources({"google": Http("google", False), "aws": Http("aws", True)})
        src.get(path, "message", "0-0", 1)
        self.assertEqual((seen, dict(src.served)), (["google", "aws"], {"aws": 1}))
        with self.assertRaises(gfs.FetchError):
            aifs.Sources({"google": Http("google", False), "aws": Http("aws", False)}).get(path, "message")
        with self.assertRaises(ValueError):
            src.get(path.replace("oper/", "experimental/"), "message")

    def test_http_tries_again_only_what_can_get_better(self):
        class Reply(io.BytesIO):
            status = 206

        cases = [([urllib.error.HTTPError("u", 503, "", {}, None), b"GRIB7777"], b"GRIB7777", 2),
                 ([TimeoutError("slow"), b"GRIB", b"GRIB7777"], b"GRIB7777", 3), ([b"xxxxxxxx"] * 3, None, 3),
                 ([urllib.error.HTTPError("u", 404, "", {}, None)], None, 1)]
        for replies, want, calls in cases:
            seen = []

            def fake(req, timeout):
                seen.append(dict(req.header_items()))
                x = replies[len(seen) - 1]
                if isinstance(x, Exception):
                    raise x
                return Reply(x)

            with self.subTest(want=want, calls=calls), mock.patch("urllib.request.urlopen", fake):
                h = aifs.Http(tries=3, timeout=1, sleep=lambda _: None)
                if want is None:
                    with self.assertRaises(gfs.FetchError):
                        h.get("https://example.org/x", "message", "0-7", 8)
                else:
                    self.assertEqual(h.get("https://example.org/x", "message", "0-7", 8), want)
                self.assertEqual((len(seen), seen[0]), (calls, {"Range": "bytes=0-7"}))

    def test_features_hand_case(self):
        """Four equal points: the arithmetic can be done by hand."""
        pv = {(n, p): [v] * 4 for n, p, v in (
            (12, "2t", 283.15), (12, "2d", 280.15), (12, "tcc", 55.5), (12, "10u", 3.0), (12, "10v", 4.0), (12, "t", 275.15),
            (12, "msl", 101325.0), (6, "msl", 101225.0), (12, "ssrd", 4320000.0), (6, "ssrd", 2160000.0))}
        f = aifs.features(pv, [0.25] * 4, 0.5, 12, dt.datetime(2026, 7, 1))
        self.assertEqual({k: f[k] for k in ("temp", "t2m_raw", "cloud_cover", "wind_speed_10m", "dew_point_2m", "t850",
                                            "dewpoint_depression_t2m_floored", "lapse_rate_t2_t850", "dswrf_6h_wm2",
                                            "pressure_tendency_6h_hpa")},
                         {"temp": 10.5, "t2m_raw": 10.0, "cloud_cover": 55.5, "wind_speed_10m": 18.0, "dew_point_2m": 7.0,
                          "t850": 2.0, "dewpoint_depression_t2m_floored": 3.0, "lapse_rate_t2_t850": 8.0,
                          "dswrf_6h_wm2": 100.0, "pressure_tendency_6h_hpa": 1.0})
        self.assertAlmostEqual(f["season_sin"] ** 2 + f["season_cos"] ** 2, 1.0)
        self.assertEqual(aifs.vector(f), [f[c] for c in aifs.G15])
        self.assertEqual(aifs.elevation_constant(150.0, 50.0), 0.7429)

    def test_the_airport_file_covers_the_live_airports_and_version_labels(self):
        self.assertEqual([a.icao for a in AIRPORTS], [a.icao for a in config.load_airports(config.GFS)])
        self.assertTrue(all(set(a.elevation) == set(aifs.GRIDS.values()) for a in AIRPORTS))
        self.assertEqual((aifs.version_label(dt.datetime(2026, 5, 12, 0)), aifs.version_label(dt.datetime(2026, 5, 12, 6))),
                         ("v1", "v2"))
        meta = Path(str(aifs.AIRPORTS_FILE) + ".meta.txt").read_text()
        self.assertIn(f"aifs_airports.csv sha256 {tables.sha256_file(aifs.AIRPORTS_FILE)}", meta)


# ------------------------------------------------------------------ the refit (Step 7)

def made_up_rows(month, per_cell, seed=3):
    """`per_cell` days of AIFS rows and observations, every cell's last valid time before the month's first day."""
    rng, start = random.Random(seed), aifs_refit.month_start(month)
    rows, observed = [], {}
    for d in range(per_cell):
        for h in aifs.CYCLE_HOURS:
            c = start - (d + 3) * 24 * HOUR + h * HOUR
            for n in aifs.STEPS:
                x = [round(rng.uniform(-5, 25), 3) for _ in aifs.G15]
                rows.append((c, n, x))
                observed[c + n * HOUR] = round(x[0] + rng.uniform(-1, 1), 1)
    return rows, observed


class Refit(Case):
    def test_the_floor_refuses_364_rows_and_fits_365(self):
        self.assertEqual(aifs_refit.MIN_ROWS, 365)
        data = {"AAAA": made_up_rows("2026-12", 364), "BBBB": made_up_rows("2026-12", 365)}
        lines = []
        with mock.patch.object(baseline, "fit", side_effect=lambda cell: mock.Mock(
                booster_=mock.Mock(model_to_string=lambda: f"model of {len(cell)} rows"))) as fit:
            _, fitted, left_out = aifs_refit.refit("2026-12", data, self.tmp, log=lines.append)
        self.assertEqual((fitted, list(left_out), len(left_out["AAAA"])), (["BBBB"], ["AAAA"], 32))
        self.assertEqual(fit.call_count, 32)
        self.assertTrue(all(len(c.args[0]) == 365 for c in fit.call_args_list))
        self.assertEqual({p.name for p in (self.tmp / "2026-12").iterdir()},
                         {f"aifs_BBBB_{h:02d}z.json.gz" for h in aifs.CYCLE_HOURS} | {"counts.csv", "refit.json", "manifest.txt"})
        self.assertTrue(any("AAAA: no models" in x for x in lines))
        with self.assertRaises(FileExistsError):
            aifs_refit.refit("2026-12", data, self.tmp, log=lines.append)

    def test_only_complete_rows_valid_before_the_month_from_the_first_cycle_on(self):
        start = dt.datetime(2026, 12, 1)
        x = [1.0] * 9
        rows = [(start - 6 * HOUR, 6, x), (start - 12 * HOUR, 6, x), (start - 18 * HOUR, 6, x), (start - 24 * HOUR, 6, x[:8] + [None]),
                (aifs.FIRST_CYCLE - 24 * HOUR, 6, x), (aifs.FIRST_CYCLE, 6, x)]
        observed = {c + n * HOUR: 2.0 for c, n, _ in rows}
        observed[start - 12 * HOUR] = None
        cells = aifs_refit.training_cells(rows, observed, "2026-12")
        self.assertEqual({k: len(v) for k, v in cells.items() if v}, {(12, 6): 1, (0, 6): 1})
        with self.assertRaises(ValueError):
            aifs_refit.training_cells(rows + rows[:1], observed, "2026-12")

    def test_a_refit_is_deterministic_read_back_and_checked(self):
        rows, observed = made_up_rows("2026-12", 20)
        with mock.patch.object(aifs_refit, "MIN_ROWS", 20):
            a = aifs_refit.refit("2026-12", {"BBBB": (rows, observed)}, self.tmp / "a", log=lambda *_: None)
            b = aifs_refit.refit("2026-12", {"BBBB": (rows[::-1], observed)}, self.tmp / "b", log=lambda *_: None)
        self.assertEqual(a, b)
        models = aifs_refit.models_for(self.tmp / "a", dt.datetime(2026, 12, 1))
        self.assertEqual((models.month, models.manifest_sha, models.fitted), ("2026-12", a[0], {"BBBB"}))
        cells = aifs_refit.training_cells(rows, observed, "2026-12")
        want = baseline.fit(cells[(6, 12)])
        x = cells[(6, 12)][0][0]
        self.assertEqual(models.baseline("BBBB", 6, 12, x, x[0]), x[0] + float(want.predict(np.array([x]))[0]))
        pack = self.tmp / "a" / "2026-12" / "aifs_BBBB_06z.json.gz"
        pack.write_bytes(pack.read_bytes() + b"x")
        with self.assertRaises(ValueError):
            aifs_refit.models_for(self.tmp / "a", dt.datetime(2026, 12, 1)).baseline("BBBB", 6, 12, x, x[0])

    def test_a_cycle_never_gets_a_later_months_models(self):
        for m in ("2026-11", "2026-12", "2027-01"):
            (self.tmp / m).mkdir()
            (self.tmp / m / "manifest.txt").write_text("")
        with mock.patch.object(aifs_refit, "MonthModels", lambda folder: folder.name):
            got = [aifs_refit.models_for(self.tmp, c) for c in (dt.datetime(2026, 10, 31, 18), dt.datetime(2026, 11, 30, 18),
                                                               dt.datetime(2026, 12, 1), dt.datetime(2027, 3, 1))]
        self.assertEqual(got, [None, "2026-11", "2026-12", "2027-01"])


# ------------------------------------------------------------------ the method (Step 8)

class Method(Case):
    def test_shift_and_blend_equal_session_140s_and_nothing_is_filled(self):
        import session140_stage_e as s140
        rng, c = random.Random(5), dt.datetime(2026, 11, 1)
        for trial in range(20):
            g = {n: rng.uniform(-10, 30) for n in range(3, 49)}
            f = {n: rng.uniform(-10, 30) for n in aifs.STEPS if trial % 2 == 0 or n != 24}
            want = s140.hourly_blend({(c, n): v for n, v in g.items()}, {(c, n): s140.plain_average(g[n], v) for n, v in f.items()})
            got = blend.hourly_blend(g, f)
            self.assertEqual({(c, n): v for n, v in got.items() if v[1] is not None}, want)
            self.assertEqual(sorted(n for n, v in got.items() if v[1] is None), [] if trial % 2 == 0 else list(range(19, 30)))

    def test_hand_case(self):
        got = blend.hourly_blend({3: 10.0, 6: 10.0, 9: 10.0, 12: 10.0}, {6: 12.0, 12: 16.0})
        self.assertEqual(got, {3: (1.0, 11.0), 6: (1.0, 11.0), 9: (2.0, 12.0), 12: (3.0, 13.0)})

    def test_the_maximum_learns_a_day_only_once_it_is_over_and_only_once(self):
        state, c = state_mod.State("blend"), dt.datetime(2026, 11, 3, 0)
        hours = [dt.datetime(2026, 11, 2) + k * HOUR for k in range(24)]

        class Reports:
            def __init__(self, missing=0):
                self.missing = missing

            def nearest(self, t):
                return (None if t.hour < self.missing else 10.0 + (t.hour == 15)), None

        get = lambda missing: (lambda first, last: Reports(missing))  # noqa: E731
        self.assertEqual(blend.advance_trackers(state, "EGLC", hours[-1], {}, [(hours, 9.0)], get(0)), 0)    # its last hour
        self.assertEqual(blend.advance_trackers(state, "EGLC", c, {}, [(hours, 9.0)], get(3)), 0)     # three hours missing
        self.assertEqual(blend.advance_trackers(state, "EGLC", c, {}, [(hours, 9.0)], get(2)), 1)
        self.assertEqual(blend.max_cell(state, "EGLC").b, 0.02 * 2.0)
        self.assertEqual(blend.advance_trackers(state, "EGLC", c, {}, [(hours, 9.0)], get(0)), 0)

    def test_settings_are_the_records(self):
        self.assertEqual((tracker.W, runner.CATCH_UP, runner.GIVE_UP_AFTER, runner.LOOKBACK),
                         (0.02, 48 * HOUR, 20 * HOUR, 7 * 24 * HOUR))
        want = "airport, cycle_utc, lead, valid_utc, raw_gfs, gfs_curve, raw_aifs, aifs_baseline, aifs_b, aifs_curve, shift, " \
               "blend, gfs_version, aifs_version, aifs_process, models_month, models_sha256, code_commit, issued_utc"
        self.assertEqual(blend.COLUMNS, want.split(", "))
        self.assertEqual(blend.MAX_COLUMNS, "airport, cycle_utc, local_date, first_lead, last_lead, read_off, b_max, maximum, "
                                            "issued_utc".split(", "))


# ------------------------------------------------------------------ the pass in the runner (Step 8, gate (b); D139.4)

D1 = dt.datetime(2026, 10, 12)
RUNS = [D1 + dt.timedelta(hours=h, minutes=30) for h in (4, 16, 22, 28.5, 40, 52.5)]


def gfs_files(root):
    """{path: bytes} of everything the GFS pass writes, the page apart."""
    out = {str(p.relative_to(root)): p.read_bytes() for d in ("log", "obs") for p in (root / d).rglob("*") if p.is_file()}
    out["state"] = (root / "state" / "tracker_gfs.json").read_bytes()
    return out


def drive(root, now, blend_on=True, fetch_aifs=None, log=None, obs=None, **kw):
    with mock.patch.object(aifs_refit, "models_for", kw.pop("models_for", lambda folder, cycle: FakeMonth())):
        return runner.run(root, root / "models", now, commit="deadbeef", models=live.FakeModels(), fetch_gfs=live.fake_gfs(),
                          fetch_obs=obs or fake_obs, log=log or (lambda *_: None),
                          aifs_models=root / "aifs_models" if blend_on else None, fetch_aifs=fetch_aifs or fake_aifs(), **kw)


class PassCase(Case):
    """The same six runs without the blend pass, for the tests that compare files."""
    @classmethod
    def setUpClass(cls):
        cls.plain = Path(tempfile.mkdtemp(prefix="test_live_blend_plain_"))
        cls.addClassCleanup(shutil.rmtree, cls.plain, True)
        cls.states, cls.requests = [], []
        for now in RUNS:
            asked = []
            drive(cls.plain, now, blend_on=False, obs=lambda *a: asked.append(a) or fake_obs(*a))
            cls.requests.append(asked)
            cls.states.append(gfs_files(cls.plain))

    def same_as_plain(self, **kw):
        """The runs' results; the GFS files are compared after each run, and the IEM requests: the blend pass, which has
        the same days to look up, asks for nothing the GFS pass already has."""
        out = []
        for now, want, requests in zip(RUNS, self.states, self.requests):
            asked = []
            out.append(drive(self.tmp, now, obs=lambda *a: asked.append(a) or fake_obs(*a), **kw))
            self.assertEqual(asked, requests)
            self.assertEqual(gfs_files(self.tmp), want)
        return out


class PassWorking(PassCase):
    def test_the_gfs_files_are_the_same_and_the_blend_files_are_right(self):
        res = self.same_as_plain()
        self.assertFalse((self.plain / "blend").exists() or (self.plain / "aifs").exists())
        logged = sorted(prediction_log.logged_cycles(self.tmp, "gfs"))
        done = blend.blend_cycles(self.tmp)
        self.assertEqual(res[0]["blend"]["issued"], [D1])              # it starts at the newest GFS-logged cycle
        self.assertEqual(sorted(done), [c for c in logged if c >= D1])
        self.assertTrue(all(r["blend"]["error"] is None and not r["blend"]["stopped"] for r in res))
        cycle = max(done)
        rows, log = blend.read_blend(done[cycle]), {(r["airport"], r["lead"]): r for r in
                                                    prediction_log.read_log(prediction_log.logged_cycles(self.tmp, "gfs")[cycle])}
        self.assertEqual(len(rows), 48 * 46)
        self.assertNotIn(SHORT_STEP, {r["airport"] for r in rows})
        by = {}
        for r in rows:
            n, g = int(r["lead"]), log[(r["airport"], int(r["lead"]))]
            by.setdefault(r["airport"], {})[n] = r
            self.assertEqual((float(r["raw_gfs"]), float(r["gfs_curve"])), (g["raw_gfs"], g["corrected"]))
            self.assertEqual(float(r["blend"]), g["corrected"] + float(r["shift"]))
            self.assertEqual([r[k] == "" for k in ("raw_aifs", "aifs_baseline", "aifs_b", "aifs_curve")], [n % 6 != 0] * 4)
            self.assertEqual((r["aifs_version"], r["aifs_process"], r["models_month"], r["models_sha256"], r["code_commit"]),
                             ("v2", "5", "2026-10", "cd" * 32, "deadbeef"))
        r6 = by["EGLC"][6]
        self.assertEqual(float(r6["aifs_curve"]), float(r6["aifs_baseline"]) + float(r6["aifs_b"]))
        self.assertNotEqual(float(r6["aifs_b"]), 0.0)
        # the maxima: read off the blend, plus the airport's one b_max, which has learned a day by now
        maxima = blend.read_max(blend.max_path(self.tmp, cycle))
        zone = next(a.time_zone for a in AIRPORTS if a.icao == "EGLC")
        want = dailymax.daily_maxima(cycle, zone, {cycle + n * HOUR: float(r["blend"]) for n, r in by["EGLC"].items()})
        got = {dt.date.fromisoformat(r["local_date"]): r for r in maxima if r["airport"] == "EGLC"}
        self.assertEqual({d: float(r["read_off"]) for d, r in got.items()}, want)
        self.assertTrue(all(float(r["maximum"]) == float(r["read_off"]) + float(r["b_max"]) for r in maxima))
        self.assertTrue(all(len({r["b_max"] for r in maxima if r["airport"] == a.icao}) <= 1 for a in AIRPORTS))
        self.assertTrue(any(float(r["b_max"]) != 0.0 for r in maxima))
        # the input rows, for the refits, at every airport
        inputs = aifs_refit.read_input_rows([blend.aifs_path(self.tmp, cycle)])
        self.assertEqual({k: len(v) for k, v in inputs.items()}, {a.icao: 8 for a in AIRPORTS})
        self.assertEqual(inputs["EGLC"][0][2], aifs.vector(aifs.build_rows(AIRPORTS, fake_values(cycle))["EGLC"][6]))
        # the page
        text = (self.tmp / "site" / "index.html").read_text()
        self.assertEqual(text.count('<polyline class="blend"'), 48)
        self.assertEqual(text.count("Blend max, "), 48)
        self.assertIn("GFS and AIFS blend (under test)", text)
        self.assertIn("ranges belong to the corrected GFS curve, not to the blend", text)
        self.assertEqual(text.count("The AIFS part uses the models fitted for 2026-10."), 1)
        self.assertEqual(text.count("No blend here this month"), 1)
        for word in ("mae", "skill", "improvement", "better than", "percent"):
            self.assertNotIn(word, text.split("</style>")[1].lower())
        self.assertNotIn("%", text.split("</style>")[1])


class PageMonth(Case):
    """D140.8: the page's note names the month of the AIFS models, and says so plainly if it is not the cycle's own."""

    def page(self, month):
        models = FakeMonth()
        models.month = month
        drive(self.tmp, RUNS[0], latest_only=True, models_for=lambda folder, cycle: models)
        return (self.tmp / "site" / "index.html").read_text()

    def test_own_month_and_an_older_one(self):
        own = self.page("2026-10")
        self.assertIn("The AIFS part uses the models fitted for 2026-10.", own)
        shutil.rmtree(self.tmp)
        old = self.page("2026-09")
        note = "The AIFS part uses the models fitted for 2026-09, not 2026-10, this cycle&#x27;s own month: that month&#x27;s " \
               "models were not there yet when the blend was made."
        self.assertEqual(old.count(note), 1)
        self.assertEqual(old.replace(note, "The AIFS part uses the models fitted for 2026-10."), own)     # nothing else changes


class PassFailing(PassCase):
    def test_a_waiting_blend_changes_no_gfs_file(self):
        fail = {c: gfs.FetchError("HTTP 404") for c in (D1 + k * 6 * HOUR for k in range(-8, 12))}
        res = self.same_as_plain(fetch_aifs=fake_aifs(fail=fail))
        self.assertEqual(res[0]["blend"]["waiting"], (D1, "HTTP 404"))
        self.assertFalse((self.tmp / "blend").exists())
        self.assertIn("none for this cycle. the AIFS files or the observations are not there yet",
                      (self.tmp / "site" / "index.html").read_text())

    def test_a_guard_stop_changes_no_gfs_file_and_is_final(self):
        fail = {c: gfs.GuardStop("AIFS grid not known") for c in (D1 + k * 6 * HOUR for k in range(-8, 12))}
        calls = []
        res = self.same_as_plain(fetch_aifs=fake_aifs(calls, fail))
        self.assertEqual(res[0]["blend"]["stopped"], [(D1, "guard stop: AIFS grid not known")])
        self.assertEqual(len(calls), len(set(calls)))
        self.assertIn(D1, state_mod.load_state(self.tmp, "blend").stopped())
        self.assertIn("none for this cycle. guard stop: AIFS grid not known", (self.tmp / "site" / "index.html").read_text())

    def test_a_crash_changes_no_gfs_file(self):
        def boom(airports, cycle):
            raise RuntimeError("no such thing")

        res = self.same_as_plain(fetch_aifs=boom)
        self.assertTrue(all("no such thing" in r["blend"]["error"] for r in res))
        self.assertEqual(state_mod.load_state(self.tmp, "blend").last_run["status"], "error")


class PassRules(Case):
    def test_without_a_models_folder_one_line_and_nothing_else(self):
        out = []
        res = drive(self.tmp, RUNS[0], blend_on=False, log=out.append)
        self.assertIsNone(res["blend"])
        self.assertEqual([x for x in out if x.startswith("blend")], ["blend: no AIFS models folder given, so no blend"])
        self.assertEqual({p.name for p in self.tmp.iterdir()}, {"log", "obs", "state", "site"})
        self.assertNotIn("blend", (self.tmp / "site" / "index.html").read_text().lower())

    def test_later_cycles_wait_behind_one_until_20_hours_then_go_on(self):
        c0, c6, c12, c18 = (D1 + h * HOUR for h in (0, 6, 12, 18))
        drive(self.tmp, D1 - 90 * dt.timedelta(minutes=1), latest_only=True)
        fail = {c0: gfs.FetchError("HTTP 404")}
        res = drive(self.tmp, D1 + 19 * HOUR, fetch_aifs=fake_aifs(fail=fail))
        self.assertEqual((res["blend"]["issued"], res["blend"]["waiting"][0]), ([], c0))
        res = drive(self.tmp, D1 + 23 * HOUR, fetch_aifs=fake_aifs(fail=fail))
        self.assertEqual((res["blend"]["issued"], res["blend"]["waiting"]), ([c6, c12, c18], None))
        self.assertEqual(res["blend"]["stopped"], [(c0, "fetch problem, gave up after 20 hours: HTTP 404")])
        self.assertIn("HTTP 404", json.dumps(state_mod.load_state(self.tmp, "blend").stops))

    def test_a_cycle_too_old_is_recorded_not_dropped(self):
        drive(self.tmp, RUNS[0], latest_only=True)
        drive(self.tmp, D1 + 11 * HOUR, fetch_aifs=fake_aifs(fail={D1 + 6 * HOUR: gfs.FetchError("HTTP 404")}))
        res = drive(self.tmp, D1 + 6 * HOUR + 49 * HOUR, latest_only=True)
        self.assertEqual(res["blend"]["stopped"], [(D1 + 6 * HOUR, "no blend was made within 48 hours")])

    def test_a_failed_write_leaves_no_file_and_the_next_run_makes_the_blend(self):
        real = prediction_log.write_once

        def broken(path, columns, rows):
            if Path(path).name.startswith("blend_"):
                raise OSError("disk full")
            real(path, columns, rows)

        with mock.patch.object(prediction_log, "write_once", broken):
            res = drive(self.tmp, RUNS[0], latest_only=True)
        self.assertIn("disk full", res["blend"]["error"])
        self.assertEqual([p for d in ("blend", "aifs") for p in (self.tmp / d).rglob("*.csv")], [])
        self.assertEqual(drive(self.tmp, RUNS[0], latest_only=True)["blend"]["issued"], [D1])
        self.assertEqual(drive(self.tmp, RUNS[0], latest_only=True)["blend"]["issued"], [])        # and only once

    def test_exit_codes(self):
        base = {"issued": [], "stopped": [], "out_of_order": [], "waiting": None, "skipped": []}
        none = {"issued": [], "stopped": [], "waiting": None, "error": None}
        stop, wait = [(D1, "guard stop")], (D1, "HTTP 404")
        for gfs_part, blend_part, code in (
                ({}, None, 0), ({}, {}, 0), ({}, {"waiting": wait}, 2), ({}, {"stopped": stop}, 3), ({}, {"error": "x"}, 4),
                ({"waiting": wait}, {}, 2), ({"waiting": wait}, {"stopped": stop}, 3), ({"waiting": wait}, {"error": "x"}, 4),
                ({"stopped": stop}, {"error": "x"}, 3), ({"stopped": stop}, None, 3)):
            res = dict(base, **gfs_part, blend=None if blend_part is None else dict(none, **blend_part))
            with self.subTest(gfs=gfs_part, blend=blend_part), mock.patch.object(runner, "run", return_value=res), \
                    mock.patch("sys.stdout", io.StringIO()):
                self.assertEqual(runner.main(["--root", str(self.tmp), "--models", "m", "--commit", "c"]), code)

    def test_a_reply_that_is_not_iems_is_not_used_again(self):
        good = live.obs_text("EGLC", [(D1, 9.0)])
        asked = []
        r = blend.Replies(lambda *a: asked.append(a) or good, runner.check_iem_reply)
        day = D1.date()
        r.kept["EGLC"] = [(day, day, "<html>")]
        self.assertEqual(r.reports("EGLC", day, day).nearest(D1)[0], 9.0)
        self.assertEqual(r.reports("EGLC", day, day).nearest(D1)[0], 9.0)
        self.assertEqual((len(asked), r.requests), (1, 1))


# ------------------------------------------------------------------ the gates, by hand only

def saved_table(icao):
    """The AIFS table a stage E airport was fitted from, as text rows."""
    p = (PROCESSED / "session136_aifs" / f"aifs_dev_{icao}.csv.gz" if icao in DEV else
         PROCESSED / "session141_stage_e" / f"aifs_claim_{icao}.csv.gz")
    with gzip.open(p, "rt", newline="") as f:
        return list(csv.DictReader(f))


def read_gz(path):
    with gzip.open(path, "rt", newline="") as f:
        return list(csv.DictReader(f))


def pull_of(icao):
    return next(p for p in PULLS if any(p.glob(f"*/aifs_{icao}.csv.gz")))


def pulled_cycles(icao, days=None):
    """{cycle: aifs.CycleValues with this airport only}, from the finished chunks of the pull that has it."""
    by = {}
    for done in sorted(pull_of(icao).glob("*/done.txt")):
        if days is not None and done.parent.name not in days:
            continue
        man = {r["msg"]: r for r in read_gz(done.parent / "manifest.csv.gz")}
        for r in read_gz(done.parent / f"aifs_{icao}.csv.gz"):
            c = tables.parse_time(r["cycle"])
            cv = by.setdefault(c, aifs.CycleValues(c, {}, {}, None))
            k, m = (int(r["step"]), r["param"]), man[r["msg"]]
            cv.values[k] = {icao: [float(r[f"v{j}"]) for j in range(1, 5)]}
            cv.process[k] = m["generatingProcessIdentifier"]
            cv.grid = m["grid"]
    return by


def rows_as_saved(a, cv, leads):
    """The adapter's columns for the given leads, written as the saved tables write them."""
    out = {}
    for n in leads:
        valid = cv.cycle + n * HOUR
        elev = a.elevation[cv.grid]
        row = dict(aifs.features(cv.of(a.icao), a.weights, elev, n, valid), elevation_c=elev,
                   version=aifs.version_label(cv.cycle), grid=cv.grid,
                   gpi="+".join(sorted({cv.process[k] for k in aifs.row_messages(n)})))
        out[n] = {c: tables.fmt(v) for c, v in row.items()}
    return out


def gate_aifs_airport(icao):
    """(a) and (b) at one airport: (icao, rows compared, rows equal, constants equal)."""
    a = next(x for x in aifs.load_airports() if x.icao == icao)
    want, consts = {}, {}
    for r in saved_table(icao):
        want.setdefault(tables.parse_time(r["cycle_utc"]), {})[int(r["lead"])] = r
        consts.setdefault(r["grid"], set()).add(r["elevation_c"])
    n = same = 0
    pulled = pulled_cycles(icao)
    for cycle, rows in want.items():
        got = rows_as_saved(a, pulled[cycle], rows)
        for lead, r in rows.items():
            n += 1
            same += all(r[c] == v for c, v in got[lead].items())
    return icao, n, same, consts == {g: {repr(c)} for g, c in a.elevation.items()}


def gate_aifs_offline():
    with ProcessPoolExecutor(6) as ex:
        res = list(ex.map(gate_aifs_airport, DEV + CLAIM))
    for icao, n, same, const in res:
        print(f"  {icao}: rows {n}, every column equal {same}; both elevation constants equal {const}")
    return all(n == same and n > 0 and const for _, n, same, const in res)


def gate_aifs_live():
    airports, ok = aifs.load_airports(), True
    for cycle in (dt.datetime(2026, 3, 10, 0), dt.datetime(2026, 5, 12, 12)):
        src, t = aifs.Sources(), time.time()
        cv = aifs.fetch_cycle(airports, cycle, src)
        took = time.time() - t
        n = same = f_n = f_same = 0
        with ProcessPoolExecutor(6) as ex:
            pulled = list(ex.map(pulled_cycles, [a.icao for a in airports], [(f"{cycle:%Y-%m-%d}", f"{cycle:%Y-%m}")] * 49))
        for a, by in zip(airports, pulled):
            p = by[cycle]
            for k, v in cv.values.items():
                n += 1
                same += v[a.icao] == p.values[k][a.icao] and cv.process[k] == p.process[k]
            if a.icao in DEV + CLAIM:
                want = {int(r["lead"]): r for r in saved_table(a.icao) if r["cycle_utc"] == tables.iso(cycle)}
                for lead, row in rows_as_saved(a, cv, aifs.STEPS).items():
                    f_n += 1
                    f_same += all(want[lead][c] == v for c, v in row.items())
        good = n == same == 49 * 66 and f_n == f_same == 12 * 8 and cv.grid == p.grid
        ok &= good
        print(f"  {cycle:%Y-%m-%dT%H}z: grid {cv.grid}; message and airport pairs {n}, equal to the pulls' {same}; feature rows "
              f"{f_n}, equal {f_same}; served {dict(src.served)}, {src.bytes / 1e6:.0f} MB, {took:.0f} s: {'PASS' if good else 'FAIL'}")
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, minute=0, second=0, microsecond=0)
    cycle = now.replace(hour=now.hour // 6 * 6)
    src = aifs.Sources()
    while True:                                          # the newest cycle whose last step's index is there
        try:
            src.get(aifs.file_path(cycle, 48) + ".index", "idx")
            break
        except gfs.FetchError:
            cycle -= 6 * HOUR
    src, t = aifs.Sources(), time.time()
    cv = aifs.fetch_cycle(airports, cycle, src)
    rows = aifs.build_rows(airports, cv)
    print(f"  newest complete cycle {cycle:%Y-%m-%dT%H}z: guard passed, {len(cv.values)} messages, "
          f"{sum(map(len, rows.values()))} complete feature rows at {len(rows)} airports; grid {cv.grid}; process "
          f"{sorted(set(cv.process.values()))}; served {dict(src.served)}, {src.bytes / 1e6:.0f} MB, {time.time() - t:.0f} s. "
          f"No value printed")
    return ok


def pred_path(icao):
    return BESIDE / "MLwx-stagee" / f"{'screen' if icao in DEV else 'look'}_pred_{icao}.csv.gz"


def table_data(icao):
    """(rows, observed) of a stage E airport's saved AIFS table, as aifs_refit takes them."""
    rows, observed = [], {}
    for r in saved_table(icao):
        rows.append((tables.parse_time(r["cycle_utc"]), int(r["lead"]), [tables.fval(r[c]) for c in aifs.G15]))
        observed[tables.parse_time(r["valid_utc"])] = tables.fval(r["obs_tmpc"])
    return rows, observed


def smallest_cell(icao):
    """Counts only: the smallest cell's complete-case rows for a refit at 2026-08-01, from the pull's messages and the
    committed observations."""
    a = next(x for x in config.load_airports(config.GFS) if x.icao == icao)
    reports = []
    for piece in ("2025-01-01_2025-12-31", "2026-01-01_2026-07-31"):
        text = (ROOT / "data" / "raw" / f"iem_asos_{a.station}_{piece}_routine.csv").read_text()
        reports += observations.parse_reports(text, a.station, observations.new_stats())
    obs = observations.ReportSet(reports)
    cells = dict.fromkeys(aifs_refit.CELLS, 0)
    for cycle, cv in pulled_cycles(icao).items():
        for n in aifs.STEPS:
            valid = cycle + n * HOUR
            if valid < dt.datetime(2026, 8, 1) and all(k in cv.values for k in aifs.row_messages(n)):
                cells[(cycle.hour, n)] += obs.nearest(valid)[0] is not None
    return icao, min(cells.values())


def gate_refit():
    with ProcessPoolExecutor(7) as ex:
        counts = dict(ex.map(smallest_cell, [a.icao for a in config.load_airports(config.GFS)]))
    low = sorted(counts.items(), key=lambda q: q[1])
    print(f"  smallest cell for a refit at 2026-08-01: {len(counts)} airports; lowest {low[:4]}; below "
          f"{aifs_refit.MIN_ROWS}: {[q for q in low if q[1] < aifs_refit.MIN_ROWS] or 'none'}")
    print("  all: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    tmp, ok = Path(tempfile.mkdtemp(prefix="gate_refit_")), True
    try:
        data = {i: table_data(i) for i in ("EGLC", "EHAM")}
        t = time.time()
        aifs_refit.refit("2026-07", data, tmp, log=lambda x: print("  " + x))
        took = time.time() - t
        size = sum(p.stat().st_size for p in (tmp / "2026-07").iterdir())
        models = aifs_refit.models_for(tmp, dt.datetime(2026, 7, 1))
        for icao, (rows, _) in data.items():
            x = {(c, n): v for c, n, v in rows}
            n = same = 0
            for r in read_gz(pred_path(icao)):
                if r["cycle_utc"].startswith("2026-07") and r["aifs_baseline"] != "":
                    k = (tables.parse_time(r["cycle_utc"]), int(r["lead"]))
                    n += 1
                    same += models.baseline(icao, k[0].hour, k[1], x[k], x[k][0]) == float(r["aifs_baseline"])
            have = sum(c >= dt.datetime(2026, 7, 1) for c, _ in x)
            ok &= n == same == have > 0
            print(f"  {icao}: rows of 2026-07 {have}, saved baselines {n}, equal {same}")
        print(f"  two airports: {took:.1f} s on one core, {size / 1e6:.2f} MB; estimate for 49: {took * 24.5 / 60:.1f} min on "
              f"one core, {size * 24.5 / 1e6:.0f} MB")
    finally:
        shutil.rmtree(tmp)
    return ok


class SavedYear:
    """A stage E airport's saved year, handed to blend.issue_cycle one cycle at a time: the GFS curve as log rows, the
    AIFS baselines as the month's models, the observations as the reports."""
    month, manifest_sha = "saved", "0" * 64

    def __init__(self, icao):
        self.icao, self.fitted, self.cycle = icao, {icao}, None
        self.obs, self.by_cycle = {}, {}
        for r in read_gz(pred_path(icao)):
            c, n = tables.parse_time(r["cycle_utc"]), int(r["lead"])
            self.by_cycle.setdefault(c, {})[n] = r
            self.obs[c + n * HOUR] = tables.fval(r["obs"])

    def nearest(self, t):
        return self.obs.get(t), None

    def baseline(self, icao, cycle_hour, lead, x, temp):
        return float(self.by_cycle[self.cycle][lead]["aifs_baseline"])

    def log_rows(self, c):
        return [{"airport": self.icao, "cycle": c, "lead": n, "valid": c + n * HOUR, "raw_gfs": float(r["raw_gfs"]),
                 "corrected": float(r["gfs_curve"]), "gfs_version": "v16"}
                for n, r in self.by_cycle[c].items() if r["gfs_curve"]]

    def aifs_rows(self, c):
        rows = {}
        for n, r in self.by_cycle[c].items():
            if r["aifs_baseline"]:
                rows[n] = dict.fromkeys(aifs.ROW_COLUMNS, 0.0)
                rows[n].update(airport=self.icao, valid=c + n * HOUR, temp=float(r["raw_aifs"]), process="saved")
        return {self.icao: rows}


def replay_airport(icao):
    a = next(x for x in aifs.load_airports() if x.icao == icao)
    year, state = SavedYear(icao), state_mod.State(blend.NAME)
    keys = ("a_shift", "a_hourly") if icao in DEV else ("shift", "blend")
    want_days = {r["cycle_utc"]: r for r in
                 csv.DictReader(open(PROCESSED / "session143_daily_max" / "days.csv", newline="")) if r["airport"] == icao}
    root, n = Path(tempfile.mkdtemp(prefix="gate_replay_")), dict.fromkeys(("rows", "same", "empty", "days", "days_same"), 0)
    try:
        for c in sorted(year.by_cycle):
            year.cycle = c
            blend.issue_cycle(root, state, c, [a], year.log_rows(c), year.aifs_rows(c), year, lambda *_: year,
                              dt.timedelta(days=7), c, "replay")
            for r in blend.read_blend(blend.blend_path(root, c)):
                q = year.by_cycle[c][int(r["lead"])]
                n["rows"] += 1
                n["empty"] += r["blend"] == ""
                n["same"] += (r["aifs_curve"], r["shift"], r["blend"]) == (q["aifs_curve"], q[keys[0]], q[keys[1]])
            q = want_days.get(tables.iso(c))
            if q is not None:
                got = {r["local_date"]: r for r in blend.read_max(blend.max_path(root, c))}.get(q["local_date"])
                got = ("", repr(blend.max_cell(state, icao).b), "") if got is None else (got["read_off"], got["b_max"], got["maximum"])
                n["days"] += 1
                n["days_same"] += got == (q["read_off"], q["b"], q["corrected"])
    finally:
        shutil.rmtree(root)
    saved_rows = sum(len(v) for v in year.by_cycle.values())
    return icao, n, saved_rows, len(want_days)


def gate_replay():
    ok = True
    with ProcessPoolExecutor(3) as ex:
        for icao, n, saved_rows, saved_days in ex.map(replay_airport, ("EGLC", "EHAM", "SAEZ")):
            good = n["rows"] == n["same"] == saved_rows and n["empty"] == 38 and n["days"] == n["days_same"] == saved_days
            ok &= good
            print(f"  {icao}: saved rows {saved_rows}, replayed {n['rows']}, equal {n['same']}, without a blend {n['empty']}; "
                  f"days {saved_days}, replayed {n['days']}, equal {n['days_same']}: {'PASS' if good else 'FAIL'}")
    return ok


GATES = {"aifs-offline": gate_aifs_offline, "aifs-live": gate_aifs_live, "refit": gate_refit, "replay": gate_replay}


def run_gate(name):
    t = time.time()
    print(f"GATE {name}")
    ok = GATES[name]()
    print(f"GATE {name}: {'PASS' if ok else 'FAIL'} ({time.time() - t:.0f} s)")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--gate" in sys.argv:
        ap = argparse.ArgumentParser()
        ap.add_argument("--gate", choices=sorted(GATES), required=True)
        sys.exit(run_gate(ap.parse_args().gate))
    unittest.main()
