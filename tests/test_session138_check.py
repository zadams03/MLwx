"""Tests of the independent look check (D133.6), on made-up rows only.

No real table is read. Files go in a temporary folder outside the project.
"""

import contextlib
import csv
import gzip
import hashlib
import importlib.util
import io
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

SCRIPT = (Path(__file__).resolve().parent.parent / "scripts"
          / "session138_independent_check.py")
spec = importlib.util.spec_from_file_location("session138_check", SCRIPT)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

START = check.LOOK_START


def row(day, lead, obs, baseline=10.0, raw=10.0, scored=None):
    cycle = START + timedelta(days=day)
    return {"cycle": cycle, "hour": 0, "lead": lead,
            "valid": cycle + timedelta(hours=lead), "obs": obs, "raw": raw,
            "baseline": baseline,
            "scored": obs is not None if scored is None else scored}


def stamp(when):
    return when.strftime("%Y-%m-%dT%H:%MZ")


def cell(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value).lower()
    return repr(value) if isinstance(value, float) else str(value)


def as_csv(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows({k: cell(v) for k, v in r.items()} for r in rows)
    return out.getvalue().encode()


class CurveRules(unittest.TestCase):
    def test_no_observation_is_corrected_but_does_not_update(self):
        curve = check.recompute_curve(
            [row(0, 6, 12.0), row(1, 6, None), row(2, 6, 10.0)])
        b = 0.02 * 2.0
        self.assertEqual(curve[0], 10.0)
        self.assertAlmostEqual(curve[1], 10.0 + b, places=12)
        # b is the same a day later: the empty row did not even shrink it.
        self.assertAlmostEqual(curve[2], 10.0 + b, places=12)

    def test_not_scored_row_does_not_update(self):
        curve = check.recompute_curve(
            [row(0, 6, 12.0, scored=False), row(1, 6, 10.0)])
        self.assertEqual(curve, [10.0, 10.0])

    def test_error_valid_at_the_cycle_time_is_not_used(self):
        # At lead 24, day 0's error is valid exactly at day 1's cycle.
        curve = check.recompute_curve(
            [row(0, 24, 12.0), row(1, 24, 10.0), row(2, 24, 10.0)])
        self.assertEqual(curve[1], 10.0)
        self.assertAlmostEqual(curve[2], 10.04, places=12)

    def test_trackers_are_separate_and_order_does_not_matter(self):
        rows = [row(1, 6, 10.0), row(1, 12, 10.0), row(0, 6, 12.0)]
        curve = check.recompute_curve(rows)
        self.assertAlmostEqual(curve[0], 10.04, places=12)
        self.assertEqual(curve[1:], [10.0, 10.0])


class PersistenceRules(unittest.TestCase):
    def test_days_back(self):
        for lead, days in ((6, 1), (18, 1), (24, 2), (42, 2), (48, 3)):
            valid = START + timedelta(hours=lead)
            self.assertEqual(check.persistence_source(START, valid),
                             valid - timedelta(days=days), lead)


class BarRules(unittest.TestCase):
    def test_a_tie_fails(self):
        rows = [row(0, 6, 12.0, raw=11.0)]
        halves, verdict = check.score(rows, [11.0], [5.0])
        self.assertFalse(halves["raw_aifs"]["half_pass"])
        self.assertEqual(halves["raw_aifs"]["margin_pct"], 0.0)
        self.assertTrue(halves["persistence"]["half_pass"])
        self.assertEqual(verdict, "FAIL")

    def test_persistence_half_uses_its_own_subset(self):
        rows = [row(0, 6, 12.0), row(1, 6, 12.0), row(2, 6, None)]
        halves, verdict = check.score(rows, [11.5, 11.0, 11.0],
                                      [9.0, None, 9.0])
        self.assertEqual(halves["raw_aifs"]["n"], 2)
        self.assertEqual(halves["raw_aifs"]["curve_mae"], 0.75)
        self.assertEqual(halves["persistence"]["n"], 1)
        self.assertEqual(halves["persistence"]["curve_mae"], 0.5)
        self.assertEqual(verdict, "PASS")

    def test_no_rows_does_not_pass(self):
        halves, verdict = check.score([row(0, 6, 12.0)], [11.5], [None])
        self.assertEqual(halves["persistence"]["n"], 0)
        self.assertFalse(halves["persistence"]["half_pass"])
        self.assertEqual(verdict, "FAIL")


class ClaimMode(unittest.TestCase):
    """The whole claim mode, on one made-up airport."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tables = Path(folder.name) / "tables"
        self.look = Path(folder.name) / "look"
        self.tables.mkdir()
        table, preds, rows, persistence = [], [], [], []
        # Day -1 is before the look, and only feeds persistence.
        for day in range(-1, 12):
            obs = None if day == 5 else 12.0 + day % 3
            # Day 7 has incomplete features, so it has no predictions row.
            r = row(day, 6, obs, baseline=11.5, raw=9.0)
            before = 12.0 + (day - 1) % 3
            p = None if day in (-1, 6) else before
            table.append({
                "station": "TEST", "cycle_utc": stamp(r["cycle"]), "lead": 6,
                "valid_utc": stamp(r["valid"]), "temp": 9.0, "obs_tmpc": obs,
                "persistence_c": p, "features_complete": day != 7,
                "complete_case": day != 7 and obs is not None})
            if 0 <= day != 7:
                rows.append(r)
                persistence.append(p)
        curve = check.recompute_curve(rows)
        for r, c, p in zip(rows, curve, persistence):
            preds.append({
                "icao": "TEST", "cycle_utc": stamp(r["cycle"]),
                "cycle_hour": 0, "lead": 6, "valid_utc": stamp(r["valid"]),
                "scored": int(r["scored"]), "obs_tmpc": r["obs"],
                "raw_aifs": 9.0, "baseline": 11.5, "curve": c,
                "persistence": p, "version": "v1", "gpi": "4"})
        halves, verdict = check.score(rows, curve, persistence)
        self.bar = [dict(icao="TEST", half=k, **v, verdict=verdict)
                    for k, v in halves.items()]
        self.table, self.preds = table, preds

    def run_claim(self, good_hash=True):
        data = gzip.compress(as_csv(self.table))
        (self.tables / "aifs_claim_TEST.csv.gz").write_bytes(data)
        self.look.mkdir()
        (self.look / "look_predictions.csv.gz").write_bytes(
            gzip.compress(as_csv(self.preds)))
        (self.look / "look_bar.csv").write_bytes(as_csv(self.bar))
        sha = hashlib.sha256(data).hexdigest() if good_hash else "0" * 64
        out = io.StringIO()
        with mock.patch.object(check, "CLAIM_SHA256", {"TEST": sha}), \
                mock.patch.object(check, "CLAIM_DIR", self.tables), \
                mock.patch.object(check, "LOOK_DIR", self.look), \
                contextlib.redirect_stdout(out):
            code = check.main(["--claim"])
        return code, out.getvalue()

    def test_a_right_look_passes(self):
        code, out = self.run_claim()
        self.assertEqual(code, 0, out)
        self.assertIn("1 with no observation", out)
        self.assertLess(out.index("smallest margin"), out.index("Check 4"))

    def test_each_kind_of_error_is_found(self):
        def missing_row():
            del self.preds[3]

        changes = {
            "1 rows: FAIL": [
                lambda: self.preds[2].update(obs_tmpc=99.0),
                lambda: self.preds[2].update(raw_aifs=9.001),
                lambda: self.preds[2].update(persistence=1.0),
                lambda: self.preds[2].update(scored=0),
                missing_row],
            "2 persistence: FAIL": [
                lambda: self.table[4].update(persistence_c=1.0)],
            "3 curve: FAIL": [
                lambda: self.preds[2].update(baseline=11.6),
                lambda: self.preds[5].update(curve=11.5),
                lambda: self.preds[5].update(curve=None)],
            "4 bar TEST: FAIL": [
                lambda: self.bar[0].update(n=1),
                lambda: self.bar[1].update(margin_pct=1.0),
                lambda: self.bar[0].update(half_pass=False),
                lambda: self.bar[0].update(verdict="PASS")],
        }
        for expected, edits in changes.items():
            for i, edit in enumerate(edits):
                with self.subTest(expected=expected, edit=i):
                    self.setUp()
                    edit()
                    code, out = self.run_claim()
                    self.assertEqual(code, 1, out)
                    self.assertIn(expected, out)

    def test_a_changed_table_is_refused_by_its_hash(self):
        code, out = self.run_claim(good_hash=False)
        self.assertEqual(code, 1)
        self.assertIn("SHA-256", out)
        self.assertNotIn("Own results", out)

    def test_refuses_first_when_there_is_no_look(self):
        out = io.StringIO()
        with mock.patch.object(check, "LOOK_DIR", self.look), \
                mock.patch.object(check, "read_bytes") as read, \
                contextlib.redirect_stdout(out):
            code = check.main(["--claim"])
        self.assertEqual(code, 2)
        self.assertIn("REFUSED", out.getvalue())
        read.assert_not_called()
        self.assertFalse(self.look.exists())


if __name__ == "__main__":
    unittest.main()
