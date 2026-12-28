"""Session 140's look script for stage E (DECISIONS D136.9 to D136.12), on made-up values, plus the constants the
screen and the gate fixed. Offline; opens no claim airport's file.

Run from the repo root: .venv/bin/python -m unittest discover -s tests
"""

import contextlib
import csv
import datetime as dt
import hashlib
import io
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
os.environ.setdefault("MLWX_LIBOMP_PATH_SET", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import session140_stage_e_look as K  # noqa: E402

E = K.E
C0 = dt.datetime(2025, 8, 1)
ALL_PASS = {"raw": 3.0, "G": 2.0, "pers": 4.0, "A": 1.0, "F": 2.0, "A6": 1.0}


def rows(n=6, count=4, **err):
    """count rows at lead n whose key k has error err[k] (None: no value)."""
    e = dict(ALL_PASS, **err)
    return [dict({k: None if v is None else -v for k, v in e.items()}, obs=0.0, n=n, cycle=C0, h=0) for _ in range(count)]


def result(icao="EHAM", hourly=None, daily=None):
    return {"icao": icao, "recs": hourly if hourly is not None else rows(),
            "days": daily if daily is not None else rows()}


def by(parts):
    return {(p["verdict"], p["part"]): p for p in parts}


class Bar(unittest.TestCase):
    """D136.10 (a) to (c)."""

    def test_all_parts_strictly_lower_pass(self):
        parts = K.bar(result())
        self.assertEqual([(p["verdict"], p["part"]) for p in parts],
                         [("hourly", "raw_gfs"), ("hourly", "gfs_curve"), ("hourly", "persistence"),
                          ("daily", "raw_gfs"), ("daily", "gfs_curve"), ("daily", "persistence"),
                          ("6-hourly", "aifs_curve")])
        self.assertTrue(all(p["pass"] for p in parts))
        self.assertEqual(K.verdicts_of(parts), {v: {"EHAM": "PASS"} for v in K.VERDICTS})

    def test_a_tie_or_a_higher_error_fails_that_part_and_its_verdict_only(self):
        for key, name in (("raw", "raw_gfs"), ("G", "gfs_curve"), ("pers", "persistence")):
            for v in (1.0, 0.5):
                for where, verdict in (("hourly", "hourly"), ("daily", "daily")):
                    with self.subTest(part=name, value=v, verdict=verdict):
                        parts = K.bar(result(**{where: rows(**{key: v})}))
                        failed = [(p["verdict"], p["part"]) for p in parts if not p["pass"]]
                        self.assertEqual(failed, [(verdict, name)])
                        vs = K.verdicts_of(parts)
                        self.assertEqual({x: d["EHAM"] for x, d in vs.items()},
                                         {x: "FAIL" if x == verdict else "PASS" for x in K.VERDICTS})

    def test_the_second_verdict(self):
        for v, want in ((1.0, "FAIL"), (0.5, "FAIL"), (1.0000001, "PASS")):
            parts = K.bar(result(hourly=rows(F=v)))
            self.assertEqual(K.verdicts_of(parts)["6-hourly"]["EHAM"], want)
            self.assertEqual(K.verdicts_of(parts)["hourly"]["EHAM"], "PASS")

    def test_no_rows_fails_as_no_rows(self):
        p = by(K.bar(result(hourly=rows(pers=None))))
        self.assertEqual((p[("hourly", "persistence")]["n"], p[("hourly", "persistence")]["pass"]), (0, False))
        self.assertTrue(p[("hourly", "gfs_curve")]["pass"])
        parts = K.bar(result(hourly=rows(n=7), daily=[]))              # no 6-hourly step, no day
        self.assertEqual(K.verdicts_of(parts), {"hourly": {"EHAM": "PASS"}, "daily": {"EHAM": "FAIL"},
                                                "6-hourly": {"EHAM": "FAIL"}})
        text = "\n".join(K.claim_lines(parts) + K.bar_lines(parts))
        self.assertIn("6-hourly: EHAM against aifs_curve: no rows, so it fails", text)
        self.assertIn("aifs_curve n 0, no rows", text)

    def test_the_rows_each_part_uses(self):
        r = rows(count=3) + rows(pers=None) + rows(raw=None) + rows(A=None, A6=None) + rows(F=None)
        r += [dict(q, obs=None) for q in rows()]
        p = by(K.bar(result(hourly=r)))
        self.assertEqual(p[("hourly", "raw_gfs")]["n"], 3 + 4 + 4)
        self.assertEqual(p[("hourly", "persistence")]["n"], 3 + 4)
        self.assertEqual(p[("6-hourly", "aifs_curve")]["n"], 3 + 4 + 4)

    def test_persistence_compares_the_blend_on_the_same_rows(self):
        p = by(K.bar(result(hourly=rows(count=1) + rows(count=1, A=9.0, pers=None))))[("hourly", "persistence")]
        self.assertEqual((p["n"], p["blend_mae"], p["other_mae"]), (1, 1.0, 4.0))

    def test_margins(self):
        p = by(K.bar(result()))[("hourly", "raw_gfs")]
        self.assertAlmostEqual(p["margin_pct"], 100 * (1 - 1 / 3))
        self.assertEqual(p["diff_c"], 2.0)
        self.assertLess(by(K.bar(result(hourly=rows(raw=0.5))))[("hourly", "raw_gfs")]["margin_pct"], 0)

    def test_the_daily_maximum_is_left_out_when_its_gate_failed(self):
        parts = K.bar(result(), daily_in_claim=False)
        self.assertEqual({p["verdict"] for p in parts}, {"hourly", "6-hourly"})
        self.assertNotIn("daily maximum", "\n".join(K.claim_lines(parts, "new", K.EXPECTED)))


class Claim(unittest.TestCase):
    """D136.10(d), D136.11."""

    def test_the_three_sentences(self):
        parts = [p for i, a in enumerate(K.CLAIM)
                 for p in K.bar(result(a, hourly=rows(F=0.5) if i < 2 else rows(G=1.01), daily=rows()))]
        L = K.claim_lines(parts, "new", {"hourly": 6, "daily": 6, "6-hourly": 4})
        self.assertIn("the blend beats raw GFS, persistence and the corrected GFS curve at 6 of 6 new airports, hourly "
                      "curve, 2025-08-01 to 2026-07-31", L)
        self.assertIn("the blend beats raw GFS, persistence and the corrected GFS curve at 6 of 6 new airports, daily "
                      "maximum, 2025-08-01 to 2026-07-31", L)
        self.assertIn("it beats the corrected AIFS curve at 4 of 6, at 6-hourly steps", L)
        # each is led by its smallest margin; a failing margin is negative and leads
        self.assertTrue(L[0].startswith("hourly: smallest of the 18 margins: KSEA against gfs_curve, +0.990 %"))
        self.assertIn("6-hourly: smallest of the 6 margins: EHAM against aifs_curve, -100.000 % (-0.5000 C)", L)
        self.assertEqual([x for x in L if "expected" in x],
                         ["hourly: expected 6 of 6: met", "daily: expected 6 of 6: met",
                          "6-hourly: expected at least 4 of 6: met"])

    def test_an_expectation_not_met(self):
        parts = [p for i, a in enumerate(K.CLAIM) for p in K.bar(result(a, hourly=rows(G=0.5) if i == 0 else rows()))]
        self.assertIn("hourly: expected 6 of 6: NOT met", K.claim_lines(parts, "new", K.EXPECTED))

    def test_the_expectation_rule(self):
        self.assertEqual([K.expectation(n) for n in range(7)], [4, 4, 4, 4, 4, 4, 6])

    def test_expected_follows_the_gates_verdicts(self):
        with open(K.OUT / "gate_verdicts.csv", newline="") as f:
            r = list(csv.DictReader(f))
        vs = {}
        for q in r:
            vs.setdefault(q["verdict"], {})[q["icao"]] = q["result"]
        self.assertEqual({v: sorted(d) for v, d in vs.items()}, {v: sorted(E.DEV) for v in K.VERDICTS})
        self.assertEqual(K.expected_from(vs), K.EXPECTED)

    def test_the_method_and_the_daily_maximum_are_the_screens(self):
        text = (K.OUT / "screen.txt").read_text()
        self.assertIn(f"\n  CHOSEN: {K.CHOSEN}\n", text)
        self.assertIn(f"\n  DAILY MAXIMUM IN THE CLAIM: {'yes' if K.DAILY_IN_CLAIM else 'no'}\n", text)

    def test_the_recorded_hashes(self):
        for name, want in (("screen_scores.csv", K.SCREEN_SCORES_SHA256), ("claim_inputs.csv", K.CLAIM_INPUTS_SHA256)):
            self.assertEqual(hashlib.sha256((K.OUT / name).read_bytes()).hexdigest(), want)


class Persistence(unittest.TestCase):
    """D100.5."""

    def test_every_lead_from_3_to_48(self):
        for h in (0, 6, 12, 18):
            c = dt.datetime(2025, 10, 5, h)
            for n in E.LEADS:
                k = 1 if n <= 23 else 2 if n <= 47 else 3
                t = c + n * E.HOUR - k * E.DAY
                self.assertLess(t, c)
                self.assertGreaterEqual(t + E.DAY, c)
                self.assertEqual(E.s106.hourly_persistence(c, c + n * E.HOUR, {t: 7.0, t - E.DAY: 1.0}), 7.0)
                self.assertIsNone(E.s106.hourly_persistence(c, c + n * E.HOUR, {t - E.DAY: 1.0, t + E.DAY: 2.0}))


class Refusals(unittest.TestCase):
    """D136.12(e), in-process, on made-up files."""

    def test_each_case(self):
        res = K.run_guard_cases()
        self.assertEqual(len(res), 34)
        for label, mode, ok, msg in res:
            with self.subTest(mode=mode, case=label):
                self.assertTrue(ok, msg)

    def test_the_claim_modes_refuse_without_their_flag_before_any_claim_file_is_touched(self):
        def never(*_a, **_k):
            raise AssertionError("a claim file was touched")
        for argv in (["--look"], ["--build-claim"], ["--look", "--confirm-look", "140"],
                     ["--look", "--confirm-build", "141"], ["--build-claim", "--confirm-look", "141"],
                     ["--look", "--confirm-look", "141", "--airports", "EGLC"],
                     ["--build-claim", "--confirm-build", "141", "--airports", "EHAM"]):
            with self.subTest(argv=argv), mock.patch.object(K, "record_rows", never), \
                    mock.patch.object(K, "table_shas", never), mock.patch.object(K, "build_table", never), \
                    mock.patch.object(E, "compute", never), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(K.main(argv), 2)
                self.assertTrue(out.getvalue().startswith("REFUSED: "))

    def test_the_airport_guards(self):
        for a in ("EGLC", "EPWA", "KORD", "LFPB"):
            with self.assertRaises(K.GuardError):
                K.guard_claim(a)
        with self.assertRaises(K.GuardError):
            K.build_table(None, "EPWA", None, None, None)
        self.assertEqual(K.CLAIM, ("EHAM", "KMIA", "KSEA", "OEJN", "WSSS", "SAEZ"))
        with self.assertRaises(K.GuardError):                 # the core's own guard stays
            E.dev_inputs("EHAM")


if __name__ == "__main__":
    unittest.main()
