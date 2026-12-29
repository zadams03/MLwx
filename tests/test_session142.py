"""Session 142's fills, learned weights and intervals (DECISIONS D138), on made-up numbers.
Offline; opens no prediction file. It reads two meta files and the airport list, for the recorded constants.

Run from the repo root: .venv/bin/python -m unittest discover -s tests
"""

import contextlib
import csv
import datetime as dt
import io
import os
import random
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

sys.dont_write_bytecode = True
os.environ.setdefault("MLWX_LIBOMP_PATH_SET", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import session140_stage_e as E  # noqa: E402
import session142_fill_and_weights as M  # noqa: E402

H = dt.timedelta(hours=1)
C0 = dt.datetime(2025, 8, 1)


def made_up_recs(cycles=60, seed=1, drop=()):
    """Records of a short made-up spell: one per cycle and lead, with an observation unless (cycle, lead) is dropped."""
    rng = random.Random(seed)
    truth = {}
    out = []
    for i in range(cycles):
        c = C0 + 6 * i * H
        for n in E.LEADS:
            v = c + n * H
            o = truth.setdefault(v, None if rng.random() < 0.05 else round(15 + 6 * rng.random(), 1))
            g = 15 + 6 * rng.random()
            f = 15 + 6 * rng.random() if n % 6 == 0 and (i, n) not in drop else None
            out.append({"cycle": c, "h": c.hour, "n": n, "valid": v, "fold": E.fold_of(c), "obs": o, "raw": g + 1,
                        "G": g, "F": f, "A6": None if f is None else (g + f) / 2})
    return out


class Smooth(unittest.TestCase):
    """S, D138.3(b)."""

    def test_on_a_line_it_is_the_straight_line(self):
        shifts = {s: 0.3 - 0.07 * s for s in E.STEPS}
        for n in E.LEADS:
            self.assertAlmostEqual(M.s_shift(n, shifts), E.shift_at(n, shifts), places=12)

    def test_the_worked_example(self):
        shifts = {6: 0.0, 12: 1.0, 18: 0.0}
        self.assertEqual(M.s_shift(9, shifts), 0.625)
        self.assertEqual(E.shift_at(9, shifts), 0.5)

    def test_both_outer_steps_are_used(self):
        # x = 0, 1, 0, 2 at 6, 12, 18, 24: between 12 and 18 the slopes are 0 and 0.5
        self.assertAlmostEqual(M.s_shift(15, {6: 0.0, 12: 1.0, 18: 0.0, 24: 2.0}), 0.5 - 0.125 * 0.5, places=12)

    def test_at_the_steps_and_before_the_first(self):
        shifts = {s: float(s * s % 7) for s in E.STEPS}
        for s in E.STEPS:
            self.assertEqual(M.s_shift(s, shifts), shifts[s])
        for n in (3, 4, 5):
            self.assertEqual(M.s_shift(n, shifts), shifts[6])

    def test_a_value_at_exactly_the_straight_lines_leads(self):
        for mask in range(256):
            shifts = {s: 1.0 + s for i, s in enumerate(E.STEPS) if mask >> i & 1}
            for n in E.LEADS:
                self.assertEqual(M.s_shift(n, shifts) is None, E.shift_at(n, shifts) is None)


class Neighbours(unittest.TestCase):
    """W, D138.3(c)."""

    @staticmethod
    def rows(n, k=300, seed=3):
        rng = random.Random(seed)
        return [(C0 + 6 * i * H, C0 + (6 * i + n) * H, None if rng.random() < 0.1 else rng.gauss(15, 3),
                 rng.gauss(15, 3), rng.gauss(0.2, 1), None if n < 6 else rng.gauss(-0.1, 1)) for i in range(k)]

    def test_no_past_errors_gives_the_straight_line(self):
        for n in (8, 27, 47):
            r = self.rows(n, k=1)[0]
            u, v = M.w_weights(n, [r])[r[0]]
            a, b = E.steps_needed(n)
            self.assertAlmostEqual(u * r[4] + v * r[5], E.shift_at(n, {a: r[4], b: r[5]}), places=12)
        for n in (3, 4, 5):
            r = self.rows(n, k=1)[0]
            self.assertEqual(M.w_weights(n, [r])[r[0]], (1.0, None))

    def test_leads_3_to_5_closed_form(self):
        for n in (3, 4, 5):
            rows = self.rows(n)
            got = M.w_weights(n, rows)
            for c in (rows[1][0], rows[50][0], rows[-1][0]):
                past = [r for r in rows if r[2] is not None and r[1] < c]
                k = len(past)
                e_x, x_x = sum((r[2] - r[3]) * r[4] for r in past), sum(r[4] ** 2 for r in past)
                want = 1.0 if k == 0 else 1 + (k / (k + 120)) * (e_x / x_x - 1)
                self.assertAlmostEqual(got[c][0], want, places=10)

    def test_two_weights_solve_the_two_equations(self):
        n = 20
        rows = self.rows(n)
        t = 2 / 6
        got = M.w_weights(n, rows)
        for c in (rows[10][0], rows[150][0], rows[-1][0]):
            past = [r for r in rows if r[2] is not None and r[1] < c]
            x = np.array([[r[4], r[5]] for r in past])
            res = np.array([r[2] - r[3] - ((1 - t) * r[4] + t * r[5]) for r in past])
            s = x.T @ x
            s[0, 0] *= 1 + 120 / len(past)
            s[1, 1] *= 1 + 120 / len(past)
            p, q = np.linalg.solve(s, x.T @ res)
            self.assertAlmostEqual(got[c][0], 1 - t + p, places=9)
            self.assertAlmostEqual(got[c][1], t + q, places=9)

    def test_an_error_valid_at_or_after_the_cycle_changes_nothing(self):
        for n in (4, 6 + 3, 30 + 1):
            rows = self.rows(n, k=80)
            before = M.w_weights(n, rows)
            for j in (20, 40):
                c = rows[j][0]
                changed = [r if r[1] < c else r[:2] + (99.0,) + r[3:] for r in rows]
                self.assertNotEqual(changed, rows)
                self.assertEqual(M.w_weights(n, changed)[c], before[c])
        # one that is valid exactly at the cycle, and one an hour before it
        n, rows = 6 + 5, [(C0, C0 + 11 * H, 20.0, 15.0, 1.0, 1.0)]
        for later, changes in ((C0 + 11 * H, False), (C0 + 12 * H, True)):
            u = M.w_weights(n, rows + [(later, later + n * H, 1.0, 1.0, 1.0, 1.0)])[later][0]
            self.assertEqual(abs(u - 1 / 6) > 1e-9, changes)

    def test_zero_sums_give_no_change(self):
        self.assertEqual(M.w_change(5, 0.0, 0.0, 2.0, 1.0, 1.0), (0.0, 0.0))
        self.assertEqual(M.w_change(5, 2.0, 0.0, 0.0, 1.0, 1.0), (0.0, 0.0))
        self.assertEqual(M.w_change(0, 2.0, 0.0, 2.0, 1.0, 1.0), (0.0, 0.0))
        self.assertEqual(M.w_change_one(0, 1.0, 1.0), 0.0)
        self.assertEqual(M.w_change_one(5, 0.0, 1.0), 0.0)


class Applied(unittest.TestCase):
    """The fills and B on whole records."""

    def test_fills_have_the_same_rows_and_steps(self):
        recs = made_up_recs(drop={(5, 18), (6, 6), (7, 48)})
        M.add_fills(recs, M.FILLS)
        self.assertTrue(any(r["L"] is None for r in recs))
        for r in recs:
            self.assertEqual({m: r[m] is None for m in M.FILLS}, dict.fromkeys(M.FILLS, r["L"] is None))
            if r["n"] % 6 == 0 and r["L"] is not None:
                self.assertEqual((r["S"], r["W"]), (r["L"], r["L"]))
        self.assertTrue(any(r["S"] != r["L"] for r in recs) and any(r["W"] != r["L"] for r in recs))

    def test_the_straight_line_is_session_140s(self):
        recs = made_up_recs(drop={(5, 18)})
        M.add_fills(recs, ("L",))
        want = E.hourly_blend({(r["cycle"], r["n"]): r["G"] for r in recs},
                              {(r["cycle"], r["n"]): r["A6"] for r in recs if r["A6"] is not None})
        for r in recs:
            self.assertEqual(r["L"], want.get((r["cycle"], r["n"]), (None, None))[1])

    def test_b_starts_at_half_and_half(self):
        recs = made_up_recs(cycles=1)
        M.add_b(recs)
        for r in recs:
            if r["n"] % 6 == 0:
                self.assertEqual(r["w_new"], 0.5)
                self.assertAlmostEqual(r["B6_new"], r["A6"], places=12)

    def test_the_daily_maximum_is_session_140s(self):
        recs = made_up_recs(cycles=60, drop={(9, 12)})
        M.add_fills(recs, ("L",))
        obs = {r["valid"]: r["obs"] for r in recs}
        last = recs[-1]["cycle"]
        with mock.patch.object(E, "LIMIT", last), mock.patch.object(E, "T1", last):
            for tz in ("Asia/Singapore", "America/New_York"):
                want, _ = E.daily_rows(tz, obs, recs, ("G", "L"))
                got = M.day_rows(tz, recs, ("G", "L"))
                self.assertGreater(len(got), 8)
                self.assertEqual([[r[k] for k in ("date", "cycle", "obs", "G", "L")] for r in got],
                                 [[r[k] for k in ("date", "cycle", "obs", "G", "L")] for r in want])


class Intervals(unittest.TestCase):
    """D138.6."""

    @staticmethod
    def rows(seed):
        rng = random.Random(seed)
        return [{"cycle": C0 + 6 * i * H, "obs": 0.0, "a": (e := rng.gauss(0, 1)), "b": e, "c": rng.gauss(0, 1.1)}
                for i in range(365 * 4)]

    def test_the_draws(self):
        idx = M.resampled_dates()
        self.assertEqual(idx.shape, (10000, 365))
        self.assertEqual((idx.min(), idx.max()), (0, 364))
        first = np.random.default_rng(142).integers(0, 352, size=(10000, 27))
        self.assertTrue((idx[:, ::14] == first).all())
        self.assertTrue((np.diff(idx[:, :14], axis=1) == 1).all())

    def test_same_errors_give_a_zero_width_interval(self):
        t = M.interval([self.rows(1)], "a", "b")
        self.assertEqual([t[k] for k in ("diff_c", "diff_lo", "diff_hi", "margin_pct", "margin_lo", "margin_hi")],
                         [0.0] * 6)

    def test_the_same_numbers_twice_and_the_right_sign(self):
        rows = self.rows(2)
        t = M.interval([rows], "a", "c")
        self.assertEqual(t, M.interval([rows], "a", "c"))
        self.assertLess(t["diff_lo"], t["diff_hi"])
        self.assertLess(t["diff_c"], 0)              # c is worse than a, so the difference is below zero
        self.assertAlmostEqual(t["diff_c"], t["ref_mae"] - t["ch_mae"], places=15)

    def test_a_headline_is_the_mean_over_airports_on_the_same_dates(self):
        one, two = self.rows(3), self.rows(4)
        t = M.interval([one, two], "a", "c")
        self.assertAlmostEqual(t["ref_mae"], (E.mae_of(one, "a") + E.mae_of(two, "a")) / 2, places=15)
        same = M.interval([one, one], "a", "c")
        for k in ("diff_lo", "diff_hi", "margin_lo", "margin_hi"):
            self.assertAlmostEqual(same[k], M.interval([one], "a", "c")[k], places=12)

    def test_dates(self):
        self.assertEqual(M.date_number({"cycle": dt.datetime(2026, 7, 31, 18)}), 364)
        self.assertEqual(M.date_number({"cycle": C0, "date": dt.date(2025, 8, 2)}), 1)
        with self.assertRaises(SystemExit):
            M.date_number({"cycle": C0, "date": dt.date(2026, 8, 1)})


class Refusals(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name) / "out"
        self.out.mkdir()
        for name, value in (("OUT", self.out), ("BIG", Path(self.tmp.name) / "big")):
            p = mock.patch.object(M, name, value)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(M, "read_pred", side_effect=AssertionError("a prediction file was opened"))
        p.start()
        self.addCleanup(p.stop)

    def refused(self, argv, text):
        with self.assertRaises(SystemExit) as e:
            M.main(argv)
        self.assertIn(text, str(e.exception))

    def dev_outputs(self, choice="CHOSEN FILL: L\n"):
        for n, text in (("dev_scores.csv", "a\n"), ("dev_intervals.csv", "b\n"), ("dev_choice.txt", choice)):
            (self.out / n).write_text(text)
        (self.out / "dev.meta.txt").write_text("outputs:\n" + "".join(
            f"  data/processed/session142_stage_e/{n} sha256 {M.s136.sha256_file(self.out / n)}\n"
            for n in M.DEV_FILES[:3]))

    def test_not_both_modes_and_not_neither(self):
        for argv in (["--dev", "--claim"], []):
            with self.assertRaises(SystemExit) as e, contextlib.redirect_stderr(io.StringIO()):
                M.main(argv)
            self.assertEqual(e.exception.code, 2)

    def test_each_mode_refuses_if_an_output_exists(self):
        for argv, names in ((["--dev"], M.DEV_FILES), (["--claim"], M.CLAIM_FILES)):
            for n in names:
                (self.out / n).write_text("x")
                self.refused(argv, "never overwritten")
                (self.out / n).unlink()

    def test_claim_needs_the_dev_outputs(self):
        self.refused(["--claim"], "only after --dev")
        self.dev_outputs()
        for n in M.DEV_FILES:
            text = (self.out / n).read_text()
            (self.out / n).unlink()
            self.refused(["--claim"], "only after --dev")
            (self.out / n).write_text(text)

    def test_claim_needs_their_sha256(self):
        self.dev_outputs()
        for n in M.DEV_FILES[:3]:
            text = (self.out / n).read_text()
            (self.out / n).write_text(text + "changed\n")
            self.refused(["--claim"], "SHA-256 in dev.meta.txt")
            (self.out / n).write_text(text)

    def test_claim_reads_the_chosen_fill(self):
        for fill in M.FILLS:
            self.dev_outputs(f"text\nCHOSEN FILL: {fill}\n")
            self.assertEqual(M.chosen_fill(), fill)
        for text in ("none\n", "CHOSEN FILL: X\n", "CHOSEN FILL: L\nCHOSEN FILL: S\n"):
            self.dev_outputs(text)
            self.refused(["--claim"], "one chosen fill")

    def test_with_its_conditions_met_claim_goes_on_to_the_files(self):
        self.dev_outputs()
        with self.assertRaisesRegex(AssertionError, "was opened"):
            M.main(["--claim"])


class Files(unittest.TestCase):
    def test_a_wrong_sha256_stops_before_the_file_is_opened(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.csv.gz"
            p.write_bytes(b"not a gzip file")
            with self.assertRaises(SystemExit) as e, mock.patch.object(M.gzip, "open", side_effect=AssertionError):
                M.read_pred(p, "0" * 64, M.LOOK_COLS)
            self.assertIn("is not the recorded", str(e.exception))

    def test_the_twelve_sha256_are_the_two_meta_files(self):
        for prefix, folder, held in (("screen", "session140_stage_e", M.SCREEN_SHA256),
                                     ("look", "session141_stage_e", M.LOOK_SHA256)):
            text = (ROOT / "data" / "processed" / folder / f"{prefix}.meta.txt").read_text()
            found = dict(re.findall(rf"{prefix}_pred_([A-Z]{{4}})\.csv\.gz.* sha256 ([0-9a-f]{{64}})", text))
            self.assertEqual(found, held)
            self.assertEqual(len(held), 6)

    def test_airports_and_time_zones(self):
        self.assertEqual(M.DEV, E.DEV)
        with open(ROOT / "src" / "mlwx" / "data" / "gfs_airports.csv", newline="") as f:
            zones = {r["icao"]: r["time_zone"] for r in csv.DictReader(f)}
        self.assertEqual(M.TZ, {a: zones[a] for a in M.DEV + M.CLAIM})


if __name__ == "__main__":
    unittest.main()
