"""Session 136: stage D's AIFS table arithmetic, version label, monthly window, tracker and airport guard, on
made-up values (DECISIONS D131.4 to D131.7).

Offline. Imports scripts/session136_aifs_screen.py read only and calls its pure functions on invented numbers;
no pull folder, table, observation or score is read.

Run from the repo root: .venv/bin/python -m unittest discover -s tests
"""

import datetime as dt
import math
import os
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
os.environ.setdefault("MLWX_LIBOMP_PATH_SET", "1")     # skip session 86's process restart (D93.3)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import numpy as np  # noqa: E402

import session136_aifs_screen as m  # noqa: E402

W1 = np.array([1.0, 0.0, 0.0, 0.0])                    # all weight on the first point: values read as given
VALID = dt.datetime(2025, 9, 1, 6)


def yf(d):
    return 0.25


def inputs(lead, **over):
    """Four-point values for every field at `lead` and `lead - 6` (only the first point counts with W1)."""
    base = {"2t": 290.0, "2d": 285.0, "tcc": 40.0, "10u": 3.0, "10v": 4.0, "t": 280.0, "msl": 101300.0,
            "ssrd": 2_000_000.0}
    pv = {}
    for step in (lead - 6, lead):
        for p, v in base.items():
            pv[(step, p)] = [v, 0.0, 0.0, 0.0]
    for (step, p), v in over.items():
        pv[(step, p)] = [v, 0.0, 0.0, 0.0]
    return pv


def feats(pv, lead=12, corr=0.5):
    return m.features(pv, W1, corr, lead, VALID, yf)


class Arithmetic(unittest.TestCase):
    """D131.4."""

    def test_t_at_lead_6_uses_step_0(self):
        pv = {k: v for k, v in inputs(6).items()}
        pv[(0, "msl")] = [101000.0, 0, 0, 0]
        pv[(6, "msl")] = [101234.5678, 0, 0, 0]
        out, why = feats(pv, lead=6)
        self.assertEqual(why, {})
        self.assertEqual(out["pressure_tendency_6h_hpa"], round(round(1012.345678, 3) - round(1010.0, 3), 3))
        del pv[(0, "msl")]
        out, why = feats(pv, lead=6)
        self.assertIsNone(out["pressure_tendency_6h_hpa"])                 # never filled
        self.assertIn("pressure_tendency_6h_hpa", why)

    def test_t_is_step_n_minus_step_n_minus_6_in_hpa(self):
        pv = inputs(30)
        pv[(24, "msl")] = [100800.0, 0, 0, 0]
        pv[(30, "msl")] = [100500.0, 0, 0, 0]
        self.assertEqual(feats(pv, lead=30)[0]["pressure_tendency_6h_hpa"], -3.0)

    def test_r_formula_units_and_step_0(self):
        pv = inputs(6)
        pv[(0, "ssrd")] = [216_000.0, 0, 0, 0]                              # a stored step 0, not zero
        pv[(6, "ssrd")] = [216_000.0 + 21_600.0 * 250.0, 0, 0, 0]
        out, _ = feats(pv, lead=6)
        self.assertEqual(out["dswrf_6h_wm2"], 250.0)                        # J m-2 over 21,600 s -> W m-2
        pv[(0, "ssrd")] = [0.0, 0, 0, 0]
        self.assertEqual(feats(pv, lead=6)[0]["dswrf_6h_wm2"], 260.0)      # step 0's value changes R
        del pv[(0, "ssrd")]
        out, why = feats(pv, lead=6)
        self.assertIsNone(out["dswrf_6h_wm2"])                              # never assumed zero
        self.assertIn("dswrf_6h_wm2", why)

    def test_d_floor(self):
        pv = inputs(12)
        pv[(12, "2d")] = [291.0, 0, 0, 0]                                  # dew point above the temperature
        out, _ = feats(pv, corr=0.0)
        self.assertEqual(out["dewpoint_depression_t2m_floored"], 0.0)
        pv[(12, "2d")] = [287.5, 0, 0, 0]
        self.assertEqual(feats(pv, corr=0.0)[0]["dewpoint_depression_t2m_floored"], 2.5)

    def test_l_and_d_from_the_temperature_before_elevation_treatment(self):
        pv = inputs(12)
        a, _ = feats(pv, corr=0.0)
        b, _ = feats(pv, corr=2.0)
        self.assertEqual(b["temperature_grib_c"], round(a["temperature_grib_c"] + 2.0, 3))
        self.assertEqual(b["t2m_raw"], a["t2m_raw"])
        self.assertEqual(b["lapse_rate_t2_t850"], a["lapse_rate_t2_t850"])
        self.assertEqual(a["lapse_rate_t2_t850"], round(round(290.0 - 273.15, 3) - (280.0 - 273.15), 3))
        self.assertEqual(b["dewpoint_depression_t2m_floored"], a["dewpoint_depression_t2m_floored"])

    def test_temperature_rounded_after_the_constant_and_other_columns(self):
        pv = inputs(12)
        pv[(12, "2t")] = [290.0004, 0, 0, 0]
        out, _ = feats(pv, corr=0.0006)
        self.assertEqual(out["temperature_grib_c"], round((290.0004 - 273.15) + 0.0006, 3))
        self.assertEqual(out["temp"], out["temperature_grib_c"])
        self.assertEqual(out["wind_speed_10m"], 18.0)                       # 5 m/s
        self.assertEqual(out["cloud_cover"], 40.0)                          # %, as issued
        self.assertEqual(out["season_sin"], math.sin(2 * math.pi * 0.25))

    def test_bilinear_weights(self):
        w = np.array([0.1, 0.2, 0.3, 0.4])
        self.assertEqual(m.interp(w, [1.0, 2.0, 3.0, 4.0]), float(w @ np.array([1.0, 2.0, 3.0, 4.0])))

    def test_g15_order(self):
        self.assertEqual(m.G15_AIFS[-4:], ["dewpoint_depression_t2m_floored", "lapse_rate_t2_t850", "dswrf_6h_wm2",
                                           "pressure_tendency_6h_hpa"])

    def test_persistence_valid(self):
        c = dt.datetime(2025, 9, 1, 0)
        self.assertEqual(m.persistence_valid(c, c + dt.timedelta(hours=6)), dt.datetime(2025, 8, 31, 6))
        self.assertEqual(m.persistence_valid(c, c + dt.timedelta(hours=24)), dt.datetime(2025, 8, 31, 0))
        self.assertEqual(m.persistence_valid(c, c + dt.timedelta(hours=48)), dt.datetime(2025, 8, 31, 0))


class VersionLabel(unittest.TestCase):
    """D131.5."""

    def test_label(self):
        self.assertEqual(m.version_label(dt.datetime(2026, 5, 12, 0)), "v1")
        self.assertEqual(m.version_label(dt.datetime(2026, 5, 12, 6)), "v2")
        self.assertEqual(m.version_label(dt.datetime(2025, 8, 28, 0)), "v1")


def row(cycle, lead, obs=10.0, temp=9.0, complete=True):
    return (cycle, cycle + dt.timedelta(hours=lead), cycle.hour, lead, complete, obs, temp, [temp] + [0.0] * 8)


class MonthlyWindow(unittest.TestCase):
    """D131.7: training rows valid before the month's start; test rows whose cycle is in the month."""

    def test_split(self):
        m0, m1 = dt.datetime(2025, 9, 1), dt.datetime(2025, 10, 1)
        rows = [row(dt.datetime(2025, 8, 30, 0), 48),     # valid 2025-09-01 00:00: neither (not before m0)
                row(dt.datetime(2025, 8, 29, 18), 6),     # valid 08-30 00:00: training
                row(dt.datetime(2025, 8, 31, 18), 6),     # valid 09-01 00:00: neither
                row(dt.datetime(2025, 9, 1, 0), 6),       # test
                row(dt.datetime(2025, 9, 30, 18), 48),    # test (cycle in the month)
                row(dt.datetime(2025, 10, 1, 0), 6),      # next month
                row(dt.datetime(2025, 8, 1, 0), 6, complete=False)]
        train, test = m.month_split(rows, m0, m1, m.LEADS)
        self.assertEqual([r[0] for r in train[(18, 6)]], [dt.datetime(2025, 8, 29, 18)])
        self.assertEqual(train[(0, 48)], [])
        self.assertEqual(train[(0, 6)], [])                                  # incomplete row never used
        self.assertEqual([r[0] for r in test[(0, 6)]], [dt.datetime(2025, 9, 1, 0)])
        self.assertEqual([r[0] for r in test[(18, 48)]], [dt.datetime(2025, 9, 30, 18)])
        self.assertEqual(test[(18, 6)], [])

    def test_months_and_folds(self):
        self.assertEqual((m.MONTHS[0], m.MONTHS[-1]), (dt.datetime(2025, 8, 1), dt.datetime(2026, 7, 1)))
        self.assertEqual(len(m.MONTHS), 12)
        self.assertEqual(m.fold_of_month(dt.datetime(2025, 11, 1)), "2025-08..2025-11")
        self.assertEqual(m.fold_of_month(dt.datetime(2025, 12, 1)), "2025-12..2026-03")
        self.assertEqual(m.fold_of_month(dt.datetime(2026, 7, 1)), "2026-04..2026-07")


class Tracker(unittest.TestCase):
    """D131.7 with D97.4 to D97.6: no look-ahead, and no reset at a monthly refit."""

    @classmethod
    def setUpClass(cls):
        _, cls.s103, _, _ = m.imports_for_fit()

    def test_no_look_ahead_and_no_reset(self):
        lead = 24
        cycles = [dt.datetime(2025, 8, 29, 0) + dt.timedelta(days=k) for k in range(6)]   # crosses 09-01
        obs = [11.0] * 6
        base = [10.0] * 6                                                     # error 1.0 each
        corr, n_used, latest = m.curve_for_cell(self.s103, cycles, lead, obs, base)
        # at lead 24 the newest usable error is from two days before (valid = cycle + 24 h is not before c + 1 day)
        self.assertEqual(n_used, [0, 0, 1, 2, 3, 4])
        for lt, c in zip(latest, cycles):
            self.assertTrue(lt is None or lt < c)
        b = [0.0]
        for _ in range(5):
            b.append(0.98 * b[-1] + 0.02 * 1.0)
        self.assertEqual([round(x - 10.0, 12) for x in corr], [round(b[k], 12) for k in (0, 0, 1, 2, 3, 4)])
        # the cycles on and after 2025-09-01 (a new month's model) keep b from August's errors: no reset
        self.assertGreater(corr[cycles.index(dt.datetime(2025, 9, 1, 0))], 10.0)

    def test_a_future_error_changes_nothing_before_it(self):
        lead = 6
        cycles = [dt.datetime(2025, 8, 1, 0) + dt.timedelta(days=k) for k in range(4)]
        a, _, _ = m.curve_for_cell(self.s103, cycles, lead, [11.0, 11.0, 11.0, 11.0], [10.0] * 4)
        b, _, _ = m.curve_for_cell(self.s103, cycles, lead, [11.0, 11.0, 11.0, 50.0], [10.0] * 4)
        self.assertEqual(a, b)                                               # the last error is never used


class AirportGuard(unittest.TestCase):
    """Only the six development airports (D131.6); the claim airports are refused."""

    def test_claim_and_other_record_airports_refused(self):
        for a in m.CLAIM + m.OTHER_RECORD:
            with self.subTest(airport=a), self.assertRaises(m.GuardError):
                m.guard_airport(a)
            with self.subTest(airport=a, call="load_values"), self.assertRaises(m.GuardError):
                m.load_values(a)
            with self.subTest(airport=a, call="table_path"), self.assertRaises(m.GuardError):
                m.table_path(a)

    def test_development_airports_allowed(self):
        self.assertEqual(sorted(m.DEV), ["EGLC", "KDSM", "KRNO", "KSFO", "LFPG", "YSDU"])
        for a in m.DEV:
            self.assertEqual(m.guard_airport(a), a)

    def test_claim_airports_are_d130s(self):
        self.assertEqual(m.CLAIM, ("EPWA", "KATL", "KDAL", "RJTT", "ZUUU", "SBGR"))

    def test_valid_limit(self):
        with self.assertRaises(m.GuardError):
            m.guard_valid(dt.datetime(2026, 8, 1, 0))
        self.assertEqual(m.guard_valid(dt.datetime(2026, 7, 31, 23)), dt.datetime(2026, 7, 31, 23))


if __name__ == "__main__":
    unittest.main()
