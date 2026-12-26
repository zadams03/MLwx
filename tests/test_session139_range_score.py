"""Session 139: checks of the range test's scoring script (DECISIONS D129.5 to D129.9, D134.7).

Everything here runs on made-up values, in temporary folders that are deleted after. No network call is
made, no real observation is read and no file of MLwx-live is opened. Where a date after 2026-10-12
appears, its values are made up.

Run from the repo root: .venv/bin/python -m unittest discover -s tests
"""

import argparse
import contextlib
import datetime as dt
import hashlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import numpy as np  # noqa: E402

import session139_range_score as m  # noqa: E402
import test_session129_live_score as t129  # noqa: E402

s129 = m.s129
V17 = "2026101400"
LAST = dt.datetime(2026, 10, 13, 18)


def cell(y, centre=0.0, ref=0.0, day=None):
    y = np.asarray(y, dtype=float)
    return {"y": y, "centre": np.full(len(y), float(centre)), "ref_centre": np.full(len(y), float(ref)),
            "day": np.arange(len(y)) if day is None else np.asarray(day)}


class Core(unittest.TestCase):
    """D129.5's two parts and D134.7(c), (d)."""

    def test_on_a_limit_is_inside_and_each_side_is_penalised(self):
        n, cov, width, score = m.figures(np.array([-1.0, 2.0]), np.zeros(2), (-1.0, 2.0))
        self.assertEqual((n, cov, width, score), (2, 1.0, 3.0, 3.0))
        self.assertEqual(m.figures(np.array([-1.5]), np.zeros(1), (-1.0, 2.0)), (1, 0.0, 3.0, 3.0 + 10 * 0.5))
        self.assertEqual(m.figures(np.array([2.25]), np.zeros(1), (-1.0, 2.0)), (1, 0.0, 3.0, 3.0 + 10 * 0.25))

    def test_part_a_at_the_band_ends(self):
        self.assertTrue(m.part_a(0.60, 0.75))
        self.assertTrue(m.part_a(0.85, 0.95))
        self.assertFalse(m.part_a(0.60, float(np.nextafter(0.75, 0))))
        self.assertFalse(m.part_a(float(np.nextafter(0.85, 1)), 0.95))
        self.assertTrue(m.part_a(0.70, 0.90))
        self.assertAlmostEqual(m.interval_slack(0.80, 0.90), 0.05)
        self.assertLess(m.interval_slack(0.60, 0.74), 0)

    def test_a_tie_in_part_b_fails(self):
        out = m.score_cell(np.random.default_rng(1), cell([0.0] * 10), (-1.0, 1.0), (-1.0, 1.0))
        self.assertEqual((out["part_b"], out["margin_pct"], out["verdict"]), (False, 0.0, "FAIL"))
        out = m.score_cell(np.random.default_rng(1), cell([0.0] * 10), (-1.0, 1.0), (-2.0, 2.0))
        self.assertEqual((out["part_b"], out["margin_pct"]), (True, 50.0))

    def test_no_rows_fails_both_parts_and_draws_nothing(self):
        rng = np.random.default_rng(5)
        before = rng.bit_generator.state
        out = m.score_cell(rng, cell([]), (-1.0, 1.0), (-2.0, 2.0))
        self.assertEqual(rng.bit_generator.state, before)
        self.assertEqual((out["n"], out["part_a"], out["part_b"], out["verdict"], out["margin_pct"]),
                         (0, False, False, "FAIL", None))

    def test_fewer_than_7_days(self):
        # one block of all the days: every resample is the sample itself
        y = [0.0, 0.0, 0.0, 5.0]
        out = m.score_cell(np.random.default_rng(1), cell(y), (-1.0, 1.0), (-2.0, 2.0))
        self.assertEqual((out["days"], out["ci_low"], out["ci_high"]), (4, 0.75, 0.75))
        self.assertTrue(out["part_a"])


def made_up_results(names, label="A", n_days=20):
    """score_airport's shape, with made-up values that differ by airport."""
    out = []
    for i, ic in enumerate(names):
        r = np.random.default_rng(100 + i)
        hourly = {(h, n): [] for h in m.CYCLE_HOURS for n in (3, 30)}
        for (h, n), rows in hourly.items():
            for d in range(n_days):
                c = dt.datetime(2026, 11, 5, h) + d * s129.DAY
                raw = float(r.normal())
                rows.append((label, c, float(r.normal()), raw, 0.0, raw / 2, None, False, ("s", "c")))
        days = [{"look": label, "common": d != 3, "local_date": dt.date(2026, 11, 6) + d * s129.DAY,
                 "cycle": dt.datetime(2026, 11, 5, 18) + d * s129.DAY, "obs_max": float(r.normal()),
                 "raw_gfs": float(r.normal()), "curve": float(r.normal())} for d in range(n_days)]
        out.append({"name": ic, "hourly": hourly, "days": days})
    return out


def made_up_pairs(names):
    return {(ic, o, k): ((-1.2, 1.2) if k == "range" else (-2.0, 2.0))
            for ic in names for o in m.OUTPUTS for k in ("range", "reference")}


class Order(unittest.TestCase):
    """D134.7(b): a new generator per period, D103.4's order, hourly before daily maximum at each."""

    def test_draw_order(self):
        self.assertEqual(m.AIRPORTS, ("EGLC", "LFPG", "KDSM", "YSDU", "KRNO", "KSFO", "EDDM", "KORD", "CYYZ", "ZGSZ",
                                      "ZUCK", "NZWN"))
        self.assertEqual((m.SEED, m.OUTPUTS), (134, ("hourly", "daily_max")))
        names = m.AIRPORTS[:3]
        res, pairs = made_up_results(names), made_up_pairs(names)
        rows, _ = m.score_period(res, "A", pairs)
        rng = np.random.default_rng(134)
        want = []
        for r in res:
            for arrays in (m.hourly_arrays, m.daily_arrays):
                X = arrays(r, "A")
                ins = m.s133.inside(X["centre"] - 1.2, X["centre"] + 1.2, X["y"])
                want.append(m.s133.day_coverage_interval(rng, X["day"], ins))
        self.assertEqual([(r["ci_low"], r["ci_high"]) for r in rows], want)
        self.assertEqual([(r["icao"], r["output"]) for r in rows], [(ic, o) for ic in names for o in m.OUTPUTS])
        self.assertEqual(m.score_period(res, "A", pairs)[0], rows)              # each period starts afresh

    def test_descriptive_splits(self):
        res, pairs = made_up_results(("EGLC",)), made_up_pairs(("EGLC",))
        _, desc = m.score_period(res, "A", pairs)
        n = {(r[2], r[3], r[4]): r[6] for r in desc if r[5] == "range"}
        self.assertEqual(n[("hourly", "all", "")], 160)
        self.assertEqual((n[("hourly", "lead_band", "3-12")], n[("hourly", "lead_band", "25-36")]), (80, 80))
        self.assertEqual(n[("hourly", "cycle_hour", "06")], 40)
        # "after" means cycles from 2026-11-15 18z (D134.7(e))
        after = sum(c >= dt.datetime(2026, 11, 15, 18) for c in m.hourly_arrays(res[0], "A")["cycle"])
        self.assertEqual(n[("hourly", "redeploy", "after")], after)
        self.assertEqual(n[("hourly", "redeploy", "before")], 160 - after)
        self.assertEqual(n[("daily_max", "all", "")], 19)
        self.assertFalse([k for k in n if k[0] == "daily_max" and k[1] == "lead_band"])

    def test_claim_lines(self):
        def row(ic, o, lo, hi, mg, n=10):
            a, b = m.part_a(lo, hi) if n else False, bool(n) and mg > 0
            return {"icao": ic, "output": o, "n": n, "ci_low": lo, "ci_high": hi, "margin_pct": mg if n else None,
                    "part_a": a, "part_b": b, "verdict": "PASS" if a and b else "FAIL"}

        rows = [row("EGLC", "hourly", 0.78, 0.82, 12.0), row("LFPG", "hourly", 0.84, 0.90, 5.0),
                row("KDSM", "hourly", 0.60, 0.70, 20.0), row("YSDU", "hourly", 0, 0, 0, n=0),
                row("EGLC", "daily_max", 0.78, 0.82, -3.0)]
        lines = m.claim_lines(rows, "A")
        self.assertIn("smallest margin in part (b) +5.000 %, LFPG", lines[0])
        self.assertIn("KDSM, [0.6000, 0.7000], room -0.0500", lines[0])
        self.assertIn("passes at 2 of 4 airports, as issued live; part_a fails at KDSM, YSDU; part_b fails at YSDU; "
                      "no rows: YSDU", lines[0])
        self.assertIn("-3.000 %", lines[1])
        self.assertIn("NOT MET", lines[2])
        full = [row(ic, o, 0.78, 0.82, 1.0) for ic in m.AIRPORTS for o in m.OUTPUTS]
        self.assertTrue(m.claim_lines(full, "A")[2].split(": ")[-1].startswith("MET"))
        self.assertIn("none was stated for period B", m.claim_lines(full, "B")[2])


class Look(unittest.TestCase):
    """The six refusals and the whole --score path, on a made-up clone, after session 129's own look has
    been run on it with a made-up IEM."""

    @classmethod
    def setUpClass(cls):
        cls.base = Path(tempfile.mkdtemp(prefix="session139_test_"))
        cls.addClassCleanup(shutil.rmtree, cls.base, ignore_errors=True)
        cls.clone, home = cls.base / "clone", cls.base / "home"
        cls.clone.mkdir()
        t129.run_git(cls.clone, "init", "-q")
        aps, c = s129.live_airports(), s129.START_12
        while c <= LAST:
            rows = [r for a in aps if c >= a.start for r in t129.log_rows(a.icao, c)]
            t129.prediction_log.write_log(t129.prediction_log.log_path(cls.clone, "gfs", c), rows)
            c += s129.STEP
        t129.commit_all(cls.clone)
        (home / "scripts").mkdir(parents=True)
        t129.run_git(home, "init", "-q")
        (home / "scripts" / "the_script.py").write_text("# a stand-in for the committed script\n")
        t129.commit_all(home)
        args = argparse.Namespace(score=str(cls.clone), period="A", first_v17_cycle=V17)
        cls.fetched = {}

        def fetch(station, d0, d1):
            # 05:00 is given twice with different values, so the live pairing takes 05:10
            text = t129.iem_text(station, d0, d1, extra=f"{station},2026-10-13 05:00,0,0,0,50.0,M\n"
                                                        f"{station},2026-10-13 05:10,0,0,0,7.5,M\n")
            return text

        real = s129.fetch_observations

        def keep(*a, **k):
            cls.fetched = real(*a, **k)
            return cls.fetched

        with contextlib.redirect_stdout(io.StringIO()), mock.patch.object(s129, "fetch_observations", keep):
            code = s129.run_score(args, now=dt.datetime(2026, 11, 1), fetch=fetch, out_root=home,
                                  script=home / "scripts" / "the_script.py", repo_root=home)
        assert code == 0
        # the stand-in is not session 129's script: put its real SHA-256 in the made-up meta.txt
        meta = home / "data" / "processed" / "live_test_period_A" / "meta.txt"
        stand_in = s129.sha256_file(home / "scripts" / "the_script.py")
        meta.write_text(meta.read_text().replace(stand_in, m.IMPORTED_SHA256["session129_live_score.py"]))

    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix="session139_test_"))
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        shutil.copytree(self.base / "home", self.home, dirs_exist_ok=True)
        self.live = self.home / "data" / "processed" / "live_test_period_A"
        self.raw = self.home / "data" / "raw" / "iem" / "live_test_period_A"
        self.script = self.home / "scripts" / "the_script.py"

    def score(self, v17=V17, clone=None, ranges_file=None, period="A"):
        args = argparse.Namespace(score=str(clone or self.clone), period=period, first_v17_cycle=v17)
        no_net = mock.Mock(side_effect=AssertionError("a network call was made"))
        with contextlib.redirect_stdout(io.StringIO()) as out, mock.patch("urllib.request.urlopen", no_net):
            code = m.run_score(args, out_root=self.home, script=self.script, repo_root=self.home,
                               ranges_file=ranges_file)
        return code, out.getvalue()

    def refused(self, pattern, **kw):
        boom = mock.Mock(side_effect=AssertionError("a coverage or score was computed"))
        with mock.patch.object(m, "score_period", boom), self.assertRaisesRegex(m.Refusal, pattern):
            self.score(**kw)
        self.assertFalse(m.out_dir_for(self.home, "A").joinpath("verdicts.csv").exists())

    def test_1_script_not_committed(self):
        self.script.write_text("# edited\n")
        self.refused("differs from its committed version")

    def test_2_ranges_file_changed(self):
        p = self.home / "gfs_ranges.csv"
        p.write_bytes(m.ranges.RANGES_FILE.read_bytes() + b"\n")
        self.refused("recorded SHA-256", ranges_file=p)
        self.refused("recorded SHA-256", ranges_file=self.home / "none.csv")

    def test_3_live_look_missing_or_changed(self):
        self.refused("used --first-v17-cycle 2026101400, not none", v17="none")
        self.refused("is missing", period="B")
        f = self.raw / m.read_csv_bytes(self.raw / "requests.csv")[0]["file"]
        text = f.read_text()
        f.write_text(text + "\n")
        self.refused("differs from requests.csv")
        f.write_text(text)
        days = self.live / "days.csv"
        days.write_text(days.read_text() + "\n")
        self.refused("differs from the SHA-256 in the live test's meta.txt")
        (self.live / "meta.txt").unlink()
        self.refused("is missing")

    def test_4_inventory_fails(self):
        clone = self.home / "clone"
        shutil.copytree(self.clone, clone)
        p = t129.prediction_log.log_path(clone, "gfs", s129.START_12)
        p.write_text(p.read_text().replace("v16", "v17"))
        t129.commit_all(clone)
        self.refused("inventory fails", clone=clone)

    def rewrite(self, name, old, new):
        """Change a file of the live look and its SHA-256 in meta.txt, so that only the rows differ."""
        p, meta = self.live / name, self.live / "meta.txt"
        text = p.read_text()
        self.assertIn(old, text)
        changed = text.replace(old, new, 1)
        meta.write_text(meta.read_text().replace(hashlib.sha256(text.encode()).hexdigest(),
                                                 hashlib.sha256(changed.encode()).hexdigest()))
        p.write_text(changed)

    def test_5_rows_differ_in_hourly_n(self):
        line = next(x for x in (self.live / "scores.csv").read_text().split("\n")
                    if x.startswith("EGLC,") and ",hourly,raw_gfs,common,12,3," in x)
        cells = line.split(",")
        cells[9] = str(int(cells[9]) + 1)
        self.rewrite("scores.csv", line, ",".join(cells))
        self.refused(r"rows differ from the live test's in 1 places")

    def test_5_rows_differ_in_a_day(self):
        line = next(x for x in (self.live / "days.csv").read_text().split("\n") if x.startswith("NZWN,"))
        cells = line.split(",")
        cells[s129.DAY_COLS.index("corrected_max")] += "1"
        self.rewrite("days.csv", line, ",".join(cells))
        self.refused(r"rows differ from the live test's in 1 places")

    def test_6_output_exists(self):
        m.out_dir_for(self.home, "A").mkdir(parents=True)
        self.refused("already exists")

    def test_whole_path(self):
        code, out = self.score()
        self.assertEqual(code, 0)
        d = m.out_dir_for(self.home, "A")
        self.assertEqual(sorted(p.name for p in d.iterdir()), ["counts.csv", "descriptive.csv", "meta.txt",
                                                               "verdicts.csv"])
        rows = m.read_csv_bytes(d / "verdicts.csv")
        self.assertEqual([(r["icao"], r["output"]) for r in rows], [(ic, o) for ic in m.AIRPORTS for o in m.OUTPUTS])
        live = m.read_csv_bytes(self.live / "scores.csv")
        for ic in m.AIRPORTS:
            n = sum(int(r["n"]) for r in live if (r["icao"], r["output"], r["method"], r["row_set"]) ==
                    (ic, "hourly", "raw_gfs", "common"))
            self.assertEqual(int(next(r for r in rows if r["icao"] == ic and r["output"] == "hourly")["n"]), n)
        meta = (d / "meta.txt").read_text()
        for text in ("expectation (D129.7)", m.RANGES_SHA256, "requests.csv sha256", "scores.csv sha256",
                     "verdicts.csv sha256", "as issued live"):
            self.assertIn(text, meta)
        self.assertIn("THE RANGE TEST", out)
        with self.assertRaisesRegex(m.Refusal, "already exists"):                      # each look is run once
            self.score()

    def test_saved_observations_reload_to_the_fetched_values(self):
        setup = s129.live_setup("A", s129.parse_v17(V17))
        again = m.saved_observations(self.raw, setup)
        self.assertEqual(set(again), set(m.AIRPORTS))
        for ic in m.AIRPORTS:
            t = dt.datetime(2026, 10, 8)
            while t <= dt.datetime(2026, 10, 16):
                self.assertEqual(again[ic].report(t), self.fetched[ic].report(t))
                t += s129.HOUR
            self.assertEqual(again[ic].get(dt.datetime(2026, 10, 13, 5)), 7.5)


class Fixed(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(m.RANGES_SHA256, m.ranges.RANGES_SHA256)
        self.assertEqual(m.BAND, (0.75, 0.85))
        self.assertEqual(m.REDEPLOY, dt.datetime(2026, 11, 15, 18))
        self.assertEqual({a.icao for a in s129.live_airports() if a.group == "12"}, set(m.AIRPORTS))
        self.assertEqual(len(m.load_pairs()), 48)

    def test_no_network_code(self):
        text = Path(m.__file__).read_text()
        for word in ("urllib", "requests.get", "import requests", "fetch_reports", "http"):
            self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
