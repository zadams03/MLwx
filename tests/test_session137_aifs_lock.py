"""Session 137: stage D's lock on AIFS, its rules checked on made-up values (DECISIONS D132.3 to D132.9).

Offline. Imports scripts/session137_aifs_look.py read only and calls its pure functions on invented numbers:
persistence's k and its no-older-value rule, a bar half's pass (strictly lower, a tie fails, no rows fails),
the verdict, the margin, the daily maximum from four 6-hourly steps, R's rounding, the pipeline check's
cutoff, the airport guards, the tracker on rows with no observation, and every refusal of --look (on a
synthetic set-up in a temporary folder, with no real table read). No pull folder, table, observation or score
is read.

Run from the repo root: .venv/bin/python -m unittest discover -s tests
"""

import datetime as dt
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
os.environ.setdefault("MLWX_LIBOMP_PATH_SET", "1")     # skip session 86's process restart (D93.3)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402

import session137_aifs_look as m  # noqa: E402

H = dt.timedelta(hours=1)
C0 = dt.datetime(2025, 9, 10, 0)


class Persistence(unittest.TestCase):
    """D132.3(f), D100.5."""

    def test_k_at_every_lead(self):
        for h in m.CYCLE_HOURS:
            c = C0.replace(hour=h)
            for n in m.LEADS:
                want = 1 if n <= 18 else 2 if n <= 42 else 3
                with self.subTest(cycle_hour=h, lead=n):
                    self.assertEqual(m.persistence_k(c, c + n * H), want)
                    v = c + n * H
                    self.assertLess(v - want * m.DAY, c)                    # before the cycle
                    self.assertGreaterEqual(v - (want - 1) * m.DAY, c)      # the smallest such k
                    # the table's builder (session 136's persistence_valid) gives the same time
                    self.assertEqual(m.s136.persistence_valid(c, v), v - want * m.DAY)

    def test_no_older_value_is_used(self):
        c = C0
        v = c + 24 * H                                                      # k = 2
        obs = {v - 2 * m.DAY: 11.5, v - 3 * m.DAY: 9.0}
        self.assertEqual(m.hourly_persistence(c, v, obs), 11.5)
        del obs[v - 2 * m.DAY]
        self.assertIsNone(m.hourly_persistence(c, v, obs))                  # not 9.0 from a day earlier


class Bar(unittest.TestCase):
    """D132.5, D132.6, D79.1, D79.2, D101.1(3)."""

    def test_strictly_lower_passes(self):
        self.assertTrue(m.half_pass(0.9, 1.0))
        self.assertFalse(m.half_pass(1.1, 1.0))

    def test_tie_fails(self):
        self.assertFalse(m.half_pass(1.0, 1.0))

    def test_no_rows_fails(self):
        self.assertFalse(m.half_pass(None, None))
        res = {"icao": "EPWA", "recs": [dict(cc=True, curve=1.0, raw=1.5, pers=None, obs=1.2)]}
        halves = m.bar(res)
        self.assertEqual(halves[1]["half"], "persistence")
        self.assertEqual(halves[1]["n"], 0)
        self.assertFalse(halves[1]["pass"])
        self.assertTrue(halves[0]["pass"])                                  # 0.2 against 0.3
        self.assertEqual(halves[0]["verdict"], "FAIL")
        lines, n_pass = m.bar_lines(halves, "x")
        self.assertTrue(any("no rows" in x for x in lines))
        self.assertEqual(n_pass, 0)

    def test_verdict_pass_only_if_both(self):
        self.assertEqual(m.verdict(True, True), "PASS")
        self.assertEqual(m.verdict(True, False), "FAIL")
        self.assertEqual(m.verdict(False, True), "FAIL")
        self.assertEqual(m.verdict(False, False), "FAIL")

    def test_margin(self):
        pct, diff = m.margin(0.75, 1.0)
        self.assertAlmostEqual(pct, 25.0)
        self.assertAlmostEqual(diff, 0.25)
        pct, diff = m.margin(1.2, 1.0)                                      # a failing half: negative
        self.assertAlmostEqual(pct, -20.0)
        self.assertAlmostEqual(diff, -0.2)

    def test_bar_on_common_rows_and_subset(self):
        recs = [dict(cc=True, curve=10.0, raw=11.0, pers=13.0, obs=10.5),   # curve 0.5, raw 0.5, pers 2.5
                dict(cc=True, curve=10.0, raw=10.5, pers=None, obs=10.0),   # curve 0, raw 0.5
                dict(cc=False, curve=0.0, raw=0.0, pers=0.0, obs=None)]     # not scored
        h = m.bar({"icao": "KATL", "recs": recs})
        self.assertEqual((h[0]["n"], h[0]["curve_mae"], h[0]["other_mae"]), (2, 0.25, 0.5))
        self.assertEqual((h[1]["n"], h[1]["curve_mae"], h[1]["other_mae"]), (1, 0.5, 2.5))
        self.assertEqual(h[0]["verdict"], "PASS")


class DailyMaximum(unittest.TestCase):
    """D132.8(a)."""

    def test_four_steps_and_their_maximum(self):
        start = dt.datetime(2025, 9, 10, 4)                                  # a local day starting 04:00 UTC
        hours = [start + k * H for k in range(24)]
        steps = m.day_steps(hours)
        self.assertEqual([s.hour for s in steps], [6, 12, 18, 0])
        self.assertEqual(m.step_max([20.1, 25.3, 22.0, 18.4]), 25.3)

    def test_a_missing_step_gives_no_value(self):
        self.assertIsNone(m.step_max([20.1, None, 22.0, 18.4]))
        self.assertIsNone(m.step_max([]))


class Rounding(unittest.TestCase):
    """D132.1: R rounded to 3 decimals."""

    def test_r_three_decimals(self):
        w = np.array([1.0, 0.0, 0.0, 0.0])
        base = {"2t": 290.0, "2d": 285.0, "tcc": 40.0, "10u": 3.0, "10v": 4.0, "t": 280.0, "msl": 101300.0}
        pv = {}
        for step in (6, 12):
            for p, v in base.items():
                pv[(step, p)] = [v, 0.0, 0.0, 0.0]
        pv[(6, "ssrd")] = [1_000_000.0, 0, 0, 0]
        pv[(12, "ssrd")] = [1_000_000.0 + 12_345.678912, 0, 0, 0]          # / 21,600 = 0.571559...
        out, why = m.s136.features(pv, w, 0.0, 12, dt.datetime(2025, 9, 1, 12), lambda d: 0.25)
        self.assertEqual(why, {})
        self.assertEqual(out["dswrf_6h_wm2"], round(12_345.678912 / 21_600.0, 3))
        self.assertEqual(out["dswrf_6h_wm2"], 0.572)


class PipelineCheck(unittest.TestCase):
    """D132.9(c)."""

    def test_refuses_a_row_valid_at_the_cutoff(self):
        with self.assertRaises(m.GuardError):
            m.pipeline_stats([(dt.datetime(2025, 8, 1, 0, 0), 10.0, 9.0)])
        with self.assertRaises(m.GuardError):
            m.guard_pre_cut(dt.datetime(2025, 8, 1, 0, 0))

    def test_rows_before_the_cutoff(self):
        n, me, mae = m.pipeline_stats([(dt.datetime(2025, 7, 31, 18), 10.0, 9.0),
                                       (dt.datetime(2025, 7, 31, 12), 8.0, 9.0)])
        self.assertEqual((n, me, mae), (2, 0.0, 1.0))


class Guards(unittest.TestCase):
    """The airport guards."""

    def test_gate_refuses_claim_and_other_airports(self):
        for a in m.CLAIM + m.OTHER_RECORD:
            with self.subTest(airport=a):
                with self.assertRaises(m.GuardError):
                    m.guard_dev(a)
        for a in m.DEV:
            self.assertEqual(m.guard_dev(a), a)

    def test_claim_guard(self):
        for a in tuple(m.DEV) + m.OTHER_RECORD:
            with self.subTest(airport=a):
                with self.assertRaises(m.GuardError):
                    m.guard_claim(a)
        self.assertEqual(m.claim_path("EPWA").name, "aifs_claim_EPWA.csv.gz")

    def test_builder_refuses_the_other_record_airports(self):
        for a in m.OTHER_RECORD:
            with self.subTest(airport=a):
                with self.assertRaises(m.GuardError):
                    m.guard_build_airport(a)
                with self.assertRaises(m.GuardError):
                    m.load_values(a)                                        # refused before any file is read

    def test_six_claim_constants_held(self):
        self.assertEqual(sorted(m.CLAIM_TABLE_SHA256), sorted(m.CLAIM))
        for v in list(m.CLAIM_TABLE_SHA256.values()) + [m.CLAIM_META_SHA256]:
            self.assertRegex(v, r"^[0-9a-f]{64}$")


class Tracker(unittest.TestCase):
    """D132.3(d), D98.7: a row with no observation is corrected but never updates the tracker."""

    def test_unscored_rows_do_not_update(self):
        rows = [(C0 + k * m.DAY, 6, 11.0, 10.0) for k in range(4)]
        with_gap = rows[:2] + [(C0 + 2 * m.DAY, 6, None, 10.0)] + rows[3:]
        a, _, _ = m.track(rows)
        b, n_used, _ = m.track(with_gap)
        self.assertEqual(a[:3], b[:3])                                       # the gap row still gets b
        self.assertEqual(n_used[3], 2)                                       # only the two earlier errors
        self.assertAlmostEqual(b[3] - 10.0, 0.0396)
        self.assertAlmostEqual(a[3] - 10.0, 0.058808)

    def test_same_as_session_103_when_every_row_is_scored(self):
        import session103_bias_drift_cv as s103
        rows = [(C0 + k * 6 * H, 30, 10.0 + 0.1 * k, 9.5 + 0.05 * k) for k in range(40)]
        self.assertEqual(m.track(rows)[0], s103.track(rows, w=m.W)[0])


class LookRefusals(unittest.TestCase):
    """D132.9(e), in-process, on a synthetic set-up; no real table is read."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="test_session137_"))
        self.env = m.synthetic_env(self.tmp / "env")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def refused(self, text, confirm=m.LOOK_CONFIRM, airports=None):
        with self.assertRaises(m.Refusal) as cm:
            m.look_refusals(confirm, airports, self.env)
        self.assertIn(text, str(cm.exception))

    def test_control_passes(self):
        self.assertEqual(m.look_refusals(m.LOOK_CONFIRM, None, self.env), list(m.CLAIM))

    def test_without_the_flag(self):
        self.refused("needs --confirm-look", confirm=None)
        self.refused("needs --confirm-look", confirm="137")

    def test_a_development_airport(self):
        self.refused("claim airports only", airports=["KDSM"] + list(m.CLAIM[1:]))
        self.refused("claim airports only", airports=["EDDM"])

    def test_not_all_six(self):
        self.refused("all six claim airports", airports=list(m.CLAIM[:5]))

    def test_existing_output(self):
        (self.env.processed / "session138_aifs").mkdir()
        self.refused("already exists")

    def test_uncommitted_changes(self):
        self.env.script.write_text("# changed\n")
        self.refused("uncommitted changes")

    def test_script_not_the_frozen_value(self):
        self.env.frozen_sha = "f" * 64
        self.refused("tests/test_frozen_scripts.py holds")
        self.env.frozen_sha = None
        self.refused("tests/test_frozen_scripts.py holds")

    def test_table_sha_differs(self):
        p, _ = self.env.tables["ZUUU"]
        self.env.tables["ZUUU"] = (p, "0" * 64)
        self.refused("table SHA-256")

    def test_table_changed_on_disk(self):
        p, _ = self.env.tables["SBGR"]
        p.write_bytes(b"changed\n")
        self.refused("table SHA-256")

    def test_main_without_the_flag_reads_nothing(self):
        calls = []
        orig = m.read_table
        m.read_table = lambda *a, **k: calls.append(a)
        try:
            self.assertEqual(m.main(["--look"]), 2)
        finally:
            m.read_table = orig
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
