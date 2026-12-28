"""Session 140's stage E building blocks (DECISIONS D136.3 to D136.8), on made-up values only.
Offline; opens no data file.

Run from the repo root: .venv/bin/python -m unittest discover -s tests
"""

import datetime as dt
import math
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
os.environ.setdefault("MLWX_LIBOMP_PATH_SET", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import session140_stage_e as E  # noqa: E402

H = dt.timedelta(hours=1)
C0 = dt.datetime(2025, 8, 1)


class Shift(unittest.TestCase):
    """D136.4."""

    def test_leads_3_to_5_take_lead_6s_shift(self):
        for n in (3, 4, 5):
            self.assertEqual(E.shift_at(n, {6: 1.5, 12: 9.0}), 1.5)

    def test_at_a_6_hourly_lead(self):
        self.assertEqual(E.shift_at(12, {12: -0.5}), -0.5)
        self.assertEqual(E.shift_at(48, {48: 2.0}), 2.0)

    def test_between_two_steps_is_linear(self):
        s = {6: 1.0, 12: 4.0}
        self.assertEqual([E.shift_at(n, s) for n in range(6, 13)], [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0])

    def test_a_missing_step_gives_no_value(self):
        self.assertIsNone(E.shift_at(8, {6: 1.0}))
        self.assertIsNone(E.shift_at(8, {12: 1.0}))
        self.assertIsNone(E.shift_at(3, {12: 1.0}))
        self.assertIsNone(E.shift_at(12, {6: 1.0, 18: 1.0}))
        self.assertEqual(E.shift_at(6, {6: 1.0}), 1.0)

    def test_hourly_blend(self):
        g = {(C0, n): 10.0 + n for n in range(3, 14)}
        out = E.hourly_blend(g, {(C0, 6): 17.0, (C0, 12): 25.0})
        self.assertEqual(out[(C0, 3)], (1.0, 14.0))
        self.assertEqual(out[(C0, 6)], (1.0, 17.0))
        self.assertEqual(out[(C0, 9)], (2.0, 21.0))
        self.assertNotIn((C0, 13), out)

    def test_a_step_with_no_gfs_value_has_no_shift(self):
        g = {(C0, 7): 1.0, (C0, 12): 1.0}
        self.assertEqual(set(E.hourly_blend(g, {(C0, 6): 2.0, (C0, 12): 2.0})), {(C0, 12)})

    def test_the_end_of_the_window_loses_38_hours(self):
        rows = [(c, n) for k in range(12) for c in [dt.datetime(2026, 7, 29) + 6 * k * H] for n in E.LEADS
                if c + n * H <= E.LIMIT]
        g = {k: 0.0 for k in rows}
        f = {k: 0.0 for k in rows if k[1] % 6 == 0}
        lost = [k for k in rows if E.why_no_blend(*k, g, f)]
        self.assertEqual(len(lost), 38)
        self.assertEqual(min(c for c, _ in lost), dt.datetime(2026, 7, 30))
        self.assertEqual(set(rows) - set(E.hourly_blend(g, f)), set(lost))


class Weights(unittest.TestCase):
    """D136.5(b)."""

    @staticmethod
    def row(cycle, n, obs, g, f):
        return (cycle, cycle + n * H, obs, g, f)

    def test_no_past_error_gives_one_half(self):
        self.assertEqual(E.learned_weights([self.row(C0, 6, 5.0, 4.0, 6.0)]), {C0: 0.5})

    def test_zero_differences_give_one_half(self):
        rows = [self.row(C0 + 6 * k * H, 6, 5.0, 4.0, 4.0) for k in range(5)]
        self.assertEqual(set(E.learned_weights(rows).values()), {0.5})

    def test_hand_calculation_pooled_over_cycle_hours(self):
        # lead 6, cycles 00, 06, 12 and 18; the row from 18z may use those valid at 06 and 12, not at 18.
        rows = [self.row(C0, 6, 3.0, 1.0, 5.0),               # d 4, e 2: ed 8, dd 16
                self.row(C0 + 6 * H, 6, 2.0, 2.0, 4.0),       # d 2, e 0: ed 0, dd 4
                self.row(C0 + 12 * H, 6, 9.0, 1.0, 2.0),      # valid 18z
                self.row(C0 + 18 * H, 6, None, 1.0, 2.0)]
        w = E.learned_weights(rows)
        self.assertEqual(w[C0 + 6 * H], 0.5)                  # the first error is valid exactly at this cycle
        self.assertEqual(w[C0 + 12 * H], (60 + 1 * 0.5) / 121)
        self.assertEqual(w[C0 + 18 * H], (60 + 2 * (8 / 20)) / 122)

    def test_held_within_0_and_1(self):
        self.assertEqual(E.past_weight(3, 50.0, 10.0), (60 + 3) / 123)
        self.assertEqual(E.past_weight(3, -50.0, 10.0), 60 / 123)

    def test_a_row_with_no_observation_is_not_a_past_error(self):
        rows = [self.row(C0, 6, None, 1.0, 5.0), self.row(C0 + 12 * H, 6, 1.0, 1.0, 5.0)]
        self.assertEqual(E.learned_weights(rows)[C0 + 12 * H], 0.5)

    def test_a_cycle_before_the_test_year_is_refused(self):
        with self.assertRaises(SystemExit):
            E.learned_weights([self.row(C0 - 6 * H, 6, 1.0, 1.0, 2.0)])


def gfs_row(cycle, n=6, obs=10.0, temp=8.0):
    x = [temp] + [float(i) for i in range(1, 9)]
    return {"cycle": cycle, "valid": cycle + n * H, "h": cycle.hour, "n": n, "x": x, "obs": obs, "raw": temp,
            "cc": obs is not None, "fc": True}


class MethodC(unittest.TestCase):
    """D136.5(c)."""

    def test_the_seven_inputs(self):
        a = [9.1234, 0.1, 0.2, 30.0, 4.0, 5.0, 6.0, 7.0, 8.0]
        self.assertEqual(E.aifs_inputs(8.0, a), [1.123, 30.0, 4.0, 5.0, 6.0, 7.0, 8.0])

    def test_missing_before_the_first_aifs_cycle_and_the_row_is_kept(self):
        old, new = dt.datetime(2025, 2, 25, 18), dt.datetime(2025, 2, 26)
        aifs = [{"cycle": new, "n": 6, "x": [9.0, 0.1, 0.2, 30.0, 4.0, 5.0, 6.0, 7.0, 8.0]}]
        rows = E.rows_with_aifs([gfs_row(old), gfs_row(new)], aifs)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["x"][:9], gfs_row(old)["x"])
        self.assertTrue(all(math.isnan(v) for v in rows[0]["x"][9:]) and len(rows[0]["x"]) == 16)
        self.assertEqual((rows[0]["cc"], rows[0]["fc"]), (True, False))
        self.assertEqual(rows[1]["x"][9:], [1.0, 30.0, 4.0, 5.0, 6.0, 7.0, 8.0])
        self.assertTrue(rows[1]["fc"])

    def test_the_descriptive_run_has_the_same_rows_and_nine_inputs(self):
        rows = E.rows_with_aifs([gfs_row(C0), gfs_row(C0, n=7)], [], extra=False)
        self.assertEqual([(len(r["x"]), r["fc"], r["cc"]) for r in rows], [(9, False, True)])

    def test_no_training_row_valid_at_or_after_its_months_start(self):
        # raw carries the valid time, so the fake fit can see which rows it was given
        def stamp(t):
            return (t - dt.datetime(2020, 1, 1)) / H
        rows = [dict(gfs_row(dt.datetime(2025, 6, 1, h) + k * E.DAY), raw=0.0) for h in (0, 6, 12, 18)
                for k in range(400)]
        rows = [dict(r, raw=stamp(r["valid"])) for r in rows]
        # monthly_baseline stops if a cell with test rows has no training row, so give it lead 6 only
        seen = []

        def fake(train, test):
            seen.append((max(r[1] for r in train), min(r[1] for r in test), len(train)))
            return [r[1] for r in test]
        with mock.patch.object(E.s97, "fit_predict", fake):
            base, _, ntrain = E.monthly_curve(rows)
        starts = [stamp(m) for m in E.s136.MONTHS]
        self.assertGreaterEqual(len(seen), 40)
        for last_train, first_test, _ in seen:
            m0 = max(s for s in starts if s <= first_test)
            self.assertLess(last_train, m0)
        self.assertTrue(all(E.in_test(c) for c, _ in base))
        # the expanding window: more rows at each refit
        self.assertLess(ntrain[(E.s136.MONTHS[0], 0, 6)], ntrain[(E.s136.MONTHS[1], 0, 6)])

    def test_the_gfs_curve_trains_only_before_the_test_year(self):
        rows = [dict(gfs_row(dt.datetime(2025, 7, 1, h) + k * E.DAY, n=n)) for h in (0, 6, 12, 18)
                for k in range(40) for n in (3, 48)]
        rows = [dict(r, raw=(r["valid"] - C0) / H) for r in rows]
        seen = []

        def fake(train, test):
            seen.append(max(r[1] for r in train))
            return [r[1] for r in test]
        with mock.patch.object(E.s97, "fit_predict", fake):
            base, curve, _ = E.gfs_curve(rows)
        self.assertEqual(len(seen), 8)
        self.assertTrue(all(v < 0 for v in seen))
        self.assertEqual(set(base), set(curve))
        self.assertEqual(curve[(C0, 3)], base[(C0, 3)])        # b = 0 at the first test cycle


def sets_of(per, folds=E.FOLD_LABELS):
    """{airport: rows} where method m's error is per[airport][m] in every fold (or per[airport][m][fold])."""
    out = {}
    for a, ms in per.items():
        out[a] = [dict({m: -(v if not isinstance(v, dict) else v[lab]) for m, v in ms.items()}, obs=0.0, fold=lab)
                  for lab in folds]
    return out


class Rule(unittest.TestCase):
    """D89.6 at its edges."""

    def test_exactly_one_percent_fails(self):
        t = E.d89_6(sets_of({a: {"I": 100.0, "X": 99.0} for a in E.DEV}), "I", "X")
        self.assertEqual((t["red"], t["parts"], t["pass"]), (0.01, (False, True, True), False))

    def test_just_above_one_percent_passes(self):
        self.assertTrue(E.d89_6(sets_of({a: {"I": 100.0, "X": 98.9} for a in E.DEV}), "I", "X")["pass"])

    def test_a_tie_at_an_airport_is_not_lower(self):
        per = {a: {"I": 100.0, "X": 50.0} for a in E.DEV}
        for a in E.DEV[:3]:
            per[a]["X"] = 100.0
        t = E.d89_6(sets_of(per), "I", "X")
        self.assertEqual((t["airports"], t["parts"]), (3, (True, False, True)))
        per[E.DEV[0]]["X"] = 99.0
        self.assertTrue(E.d89_6(sets_of(per), "I", "X")["pass"])

    def test_two_folds_are_needed(self):
        f1, f2, f3 = E.FOLD_LABELS
        x = {f1: 10.0, f2: 100.0, f3: 100.0}
        t = E.d89_6(sets_of({a: {"I": 100.0, "X": x} for a in E.DEV}), "I", "X")
        self.assertEqual((t["folds"], t["parts"]), (1, (True, True, False)))


class Choice(unittest.TestCase):
    """D136.7, one case per branch."""

    def run_choice(self, both, pairs=()):
        asked = []

        def beats(x, y):
            asked.append((x, y))
            return (x, y) in pairs
        return E.choose(lambda x: x in both, beats)[0], asked

    def test_a_alone(self):
        self.assertEqual(self.run_choice({"A"}), ("A", [("B", "A"), ("C", "A")]))

    def test_beating_both_curves_does_not_replace_a_method_already_left(self):
        self.assertEqual(self.run_choice({"A", "B", "C"})[0], "A")

    def test_b_replaces_a(self):
        self.assertEqual(self.run_choice({"A"}, {("B", "A")}), ("B", [("B", "A"), ("C", "B")]))

    def test_c_replaces_a(self):
        self.assertEqual(self.run_choice({"A"}, {("C", "A")})[0], "C")

    def test_both_challengers_pass(self):
        self.assertEqual(self.run_choice({"A"}, {("B", "A"), ("C", "B")}), ("C", [("B", "A"), ("C", "B")]))
        self.assertEqual(self.run_choice({"A"}, {("B", "A"), ("C", "A")})[0], "B")   # C is not asked against A

    def test_a_fails_b_becomes_it(self):
        self.assertEqual(self.run_choice({"B"}), ("B", [("C", "B")]))
        self.assertEqual(self.run_choice({"B"}, {("C", "B")})[0], "C")

    def test_only_c(self):
        self.assertEqual(self.run_choice({"C"}), ("C", []))

    def test_none(self):
        self.assertEqual(self.run_choice(set(), {("B", "A"), ("C", "A"), ("C", "B")}), (None, []))


class DailyMaximum(unittest.TestCase):
    """D136.8, D98.10."""

    def days(self, blend):
        return {a: [{"obs": 0.0, "raw": 200.0, "G": 100.0, "A": blend, "fold": lab} for lab in E.FOLD_LABELS]
                for a in E.DEV}

    def test_the_gate(self):
        self.assertTrue(E.daily_gate(self.days(98.0), "A")[1]["pass"])
        self.assertFalse(E.daily_gate(self.days(99.0), "A")[1]["pass"])
        self.assertFalse(E.daily_gate(self.days(100.0), "A")[1]["pass"])

    def test_a_day_needs_every_maximum(self):
        d = self.days(98.0)
        d["EGLC"] += [{"obs": 0.0, "raw": 1.0, "G": 1.0, "A": None, "fold": E.FOLD_LABELS[0]},
                      {"obs": None, "raw": 1.0, "G": 1.0, "A": 1.0, "fold": E.FOLD_LABELS[0]}]
        self.assertEqual(len(E.daily_gate(d, "A")[0]["EGLC"]), 3)

    def test_read_off_the_hourly_curve(self):
        obs = {dt.datetime(2025, 7, 25) + k * H: float(k % 24) for k in range(24 * 372)}
        recs = [{"cycle": c, "n": n, "A": float(n)} for k in range(9) for c in [C0 + 6 * k * H] for n in E.LEADS]
        recs = [r for r in recs if not (r["cycle"] == C0 + 42 * H and r["n"] == 20)]
        rows, drops = E.daily_rows("Etc/UTC", obs, recs, ("A",))
        first = rows[0]
        # 2 August starts at 00z; the latest cycle at least 4 hours earlier is 18z on 1 August: leads 6 to 29
        self.assertEqual((first["date"], first["cycle"]), (dt.date(2025, 8, 2), C0 + 18 * H))
        self.assertEqual((first["A"], first["obs"]), (29.0, 23.0))
        self.assertEqual((first["pers_date"], first["pers"]), (dt.date(2025, 7, 31), 23.0))
        self.assertIsNone(rows[1]["A"])                       # one hour of 3 August has no value
        self.assertEqual(rows[-1]["date"], dt.date(2026, 7, 31))
        self.assertEqual(drops, {"cycle outside the test year": 1, "last hour after 2026-07-31T23:00": 1})


class Guard(unittest.TestCase):
    """The core script runs at the six development airports only."""

    def test_every_mode_refuses_any_other_airport(self):
        for a in ("EHAM", "KMIA", "KSEA", "OEJN", "WSSS", "SAEZ", "EPWA", "KORD", "LFPB"):
            for mode in ("--gate", "--screen"):
                with self.subTest(airport=a, mode=mode), self.assertRaises(E.GuardError):
                    E.main([mode, "--airports", a])
            with self.assertRaises(E.GuardError):
                E.dev_inputs(a)

    def test_the_screen_runs_at_all_six_only(self):
        with self.assertRaises(E.GuardError):
            E.main(["--screen", "--airports", "EGLC"])

    def test_a_changed_import_stops(self):
        with self.assertRaises(SystemExit):
            E.check_imported({"session97_stagec_cv.py": "0" * 64})


if __name__ == "__main__":
    unittest.main()
