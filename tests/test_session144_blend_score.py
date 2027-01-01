"""Session 144: checks of the live blend test's scoring script (DECISIONS D139.11, D140.10).

Everything here runs on made-up values, in temporary folders that are deleted after. No network call is
made, no real observation is read and no file of MLwx-live is opened. Where a date after 2026-10-12
appears, its values are made up.

Run from the repo root: .venv/bin/python -m unittest discover -s tests
"""

import argparse
import contextlib
import csv
import datetime as dt
import hashlib
import io
import json
import re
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
sys.path.insert(0, str(ROOT / "src"))

import session144_blend_score as m  # noqa: E402
import test_session129_live_score as t129  # noqa: E402
import test_session139_range_score as t139  # noqa: E402

from mlwx import blend, dailymax, prediction_log  # noqa: E402

s129 = m.s129
HOUR, DAY, STEP = s129.HOUR, s129.DAY, s129.STEP
C0 = dt.datetime(2025, 1, 2, 18)           # a made-up first cycle; its maximum is of 3 January in UTC
V17 = "2026101400"                         # a made-up v17 cycle, as in session 139's tests
FIRST = "2026101218"                       # the made-up first blend cycle of the whole look


def blend_rows(icao, cycle, blend_err=0.05, aifs_err=0.5, month=None, issued=None, leads=m.LEADS, curve_err=0.1, **_):
    """One airport's blend rows in the live form, on t129.log_rows' GFS values. The sums hold exactly."""
    issued, out = issued or cycle + dt.timedelta(hours=8), []
    for g in t129.log_rows(icao, cycle, corr_err=curve_err, leads=leads):
        v, n = g["valid"], g["lead"]
        base = t129.truth(v) + aifs_err - 0.25
        shift = (t129.truth(v) + blend_err) - g["corrected"]
        a = [base, base, 0.25, base + 0.25] if n % 6 == 0 else [None] * 4
        out.append([icao, prediction_log.iso(cycle), str(n), prediction_log.iso(v), repr(g["raw_gfs"]), repr(g["corrected"])]
                   + ["" if x is None else repr(x) for x in (*a, shift, g["corrected"] + shift)]
                   + ["v16", "v2", "made-up", month or f"{cycle:%Y-%m}", "c" * 64, "d" * 40, prediction_log.iso(issued)])
    return out


def max_rows(icao, cycle, rows, tz="UTC", b_max=0.0, issued=None):
    curve = {prediction_log.parse_time(r[3]): float(r[11]) for r in rows if r[11]}
    out = []
    for d, hours in dailymax.days_inside(cycle, tz):
        v = dailymax.read_off(hours, curve)
        if v is not None:
            out.append([icao, prediction_log.iso(cycle), d.isoformat(), str(int((hours[0] - cycle) / HOUR)),
                        str(int((hours[-1] - cycle) / HOUR)), repr(v), repr(b_max), repr(v + b_max),
                        prediction_log.iso(issued or cycle + dt.timedelta(hours=8))])
    return out


def write_pair(root, cycle, rows, maxima):
    prediction_log.write_once(blend.max_path(root, cycle), blend.MAX_COLUMNS, maxima)
    prediction_log.write_once(blend.blend_path(root, cycle), blend.COLUMNS, rows)


def ap(icao, group="12", start=C0, tz="UTC"):
    return s129.Ap(icao, icao, tz, group, start)


class Case(unittest.TestCase):
    """A made-up clone of some cycles, one commit per cycle, and the script's path through it."""

    def build(self, n_cycles=8, airports=("TEST",), skip=(), without=(), start=C0, **kw):
        """skip: cycles with no blend; without: (airport, cycle) pairs with no blend rows (no models)."""
        repo = t129.Repo(self)
        for i in range(n_cycles):
            c = start + i * STEP
            repo.add_cycle(c, [r for ic in airports for r in t129.log_rows(ic, c, corr_err=kw.get("curve_err", 0.1))],
                           commit=False)
            if c not in skip:
                per = {ic: blend_rows(ic, c, **kw) for ic in airports if (ic, c) not in without}
                write_pair(repo.path, c, [r for rs in per.values() for r in rs],
                           [r for ic, rs in per.items() for r in max_rows(ic, c, rs, b_max=kw.get("b_max", 0.0))])
            t129.commit_all(repo.path, f"cycle {c}")
        return repo

    def inventories(self, repo, aps, last):
        setup = t129.setup_for(aps, last)
        blobs = s129.Blobs(repo.path)
        try:
            inv = s129.inventory(repo.path, setup, blobs)
            return setup, inv, m.blend_inventory(repo.path, inv, aps, blobs)
        finally:
            blobs.close()

    def score(self, repo, aps, last, obs=t129.OBS):
        setup, inv, binv = self.inventories(repo, aps, last)
        self.assertTrue(inv["passes"] and binv["passes"], inv["problems"] + binv["problems"])
        joined = [m.join_airport(a, s129.score_airport(a, inv["rows"][a.icao], obs, setup, set(inv["info"])),
                                 binv["rows"][a.icao], binv["maxima"][a.icao], setup, binv["info"]) for a in aps]
        return joined, m.score_all(joined, setup.label)[0], binv, inv

    def fails(self, repo, pattern, n=8):
        _, inv, binv = self.inventories(repo, [ap("TEST")], C0 + (n - 1) * STEP)
        self.assertTrue(inv["passes"], inv["problems"])
        self.assertFalse(binv["passes"])
        self.assertRegex("\n".join(m.blend_lines(binv, m.period_counts(binv, inv, C0, C0 + n * STEP))), pattern)
        return binv


def edit(path, lead, column, value, key=2):
    """Change one cell of the row with this lead (or, in a maximum file, of the first row)."""
    rows = list(csv.reader(io.StringIO(path.read_text())))
    i = rows[0].index(column)
    r = next(r for r in rows[1:] if lead is None or r[key] == str(lead))
    r[i] = value(r[i]) if callable(value) else value
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(rows)
    path.write_text(buf.getvalue())


class Files(Case):
    """D140.10(a), (b) and (c)."""

    def uncommitted(self, change):
        """A clone whose last cycle's files were changed before they were ever committed."""
        repo = self.build(3)
        c = C0 + 3 * STEP
        repo.add_cycle(c, t129.log_rows("TEST", c), commit=False)
        rows = blend_rows("TEST", c)
        write_pair(repo.path, c, rows, max_rows("TEST", c, rows))
        change(blend.blend_path(repo.path, c), blend.max_path(repo.path, c))
        t129.commit_all(repo.path)
        return repo

    def test_a_good_clone_passes(self):
        repo = self.build(4)
        _, _, binv = self.inventories(repo, [ap("TEST")], C0 + 3 * STEP)
        self.assertTrue(binv["passes"])
        self.assertEqual((binv["first"], binv["first_in_history"], len(binv["info"])), (C0, C0, 4))
        self.assertIsNone(m.check_first(binv, C0))
        with self.assertRaisesRegex(m.Refusal, "history's first blend file"):
            m.check_first(binv, C0 + STEP)

    def test_an_earlier_cycle_added_later_is_not_the_first_in_history(self):
        repo = self.build(3, skip=(C0,))
        rows = blend_rows("TEST", C0)
        write_pair(repo.path, C0, rows, max_rows("TEST", C0, rows))
        t129.commit_all(repo.path)
        _, _, binv = self.inventories(repo, [ap("TEST")], C0 + 2 * STEP)
        for c in (C0, C0 + STEP):
            with self.assertRaises(m.Refusal):
                m.check_first(binv, c)

    def test_a_changed_or_deleted_file_stops_it(self):
        for of in (blend.blend_path, blend.max_path):
            repo = self.build(3)
            p = of(repo.path, C0)
            text = p.read_text()
            p.write_text(text.replace("v16", "v17").replace("08:00Z", "09:00Z").replace("02:00Z", "03:00Z"))
            self.assertNotEqual(p.read_text(), text)
            t129.commit_all(repo.path)
            self.assertIn("[A][M]", self.fails(repo, "NOT WRITE-ONCE", 3)["not_write_once"][0][1])
            p.write_text(text)                          # put back: the history still shows the changes
            t129.commit_all(repo.path)
            self.fails(repo, "NOT WRITE-ONCE", 3)
            repo = self.build(3)
            of(repo.path, C0).unlink()
            t129.commit_all(repo.path)
            self.fails(repo, "NOT WRITE-ONCE", 3)

    def test_a_second_file_is_reported_and_never_scored(self):
        repo = self.build(3)
        p = blend.blend_path(repo.path, C0)
        second = p.with_name(p.stem + "_fixed.csv")
        second.write_text(p.read_text())
        edit(second, 6, "blend", "99.0")
        t129.commit_all(repo.path)
        joined, _, binv, _ = self.score(repo, [ap("TEST")], C0 + 2 * STEP)
        self.assertEqual([s for _, s in binv["other_files"]], [f"{C0:%Y%m%d%H}"])
        self.assertLess(max(r.blend for r in joined[0]["recs"]), 90)

    def test_one_file_of_the_two(self):
        self.fails(self.uncommitted(lambda b, mx: mx.unlink()), "has a blend file and not the other", 4)
        self.fails(self.uncommitted(lambda b, mx: b.unlink()), "has a maximum file and not the other", 4)

    def test_numbers_that_do_not_agree(self):
        plus = lambda x: repr(float(x) + 0.001)                                          # noqa: E731
        for column, pattern in (("gfs_curve", "differs from the GFS log"), ("raw_gfs", "differs from the GFS log"),
                                ("aifs_curve", "AIFS curve is not baseline plus b"),
                                ("aifs_b", "AIFS curve is not baseline plus b"),
                                ("shift", "blend is not the GFS curve plus the shift"),
                                ("models_month", "cannot be read"), ("valid_utc", "valid time is not cycle")):
            with self.subTest(column):
                change = plus if column not in ("models_month", "valid_utc") else \
                    "2025-13" if column == "models_month" else "2025-01-09T00:00Z"
                self.fails(self.uncommitted(lambda b, mx: edit(b, 12, column, change)), pattern, 4)
        self.fails(self.uncommitted(lambda b, mx: edit(b, 12, "aifs_b", "")), "not all given or all empty", 4)
        self.fails(self.uncommitted(lambda b, mx: edit(b, 12, "shift", "")), "a shift without a blend", 4)
        self.fails(self.uncommitted(lambda b, mx: edit(b, 12, "lead", "13")), "repeats TEST lead 13|valid time", 4)
        self.fails(self.uncommitted(lambda b, mx: edit(mx, None, "maximum", plus)), "not the read-off plus b_max", 4)
        self.fails(self.uncommitted(lambda b, mx: edit(mx, None, "first_lead", "5")), "leads are not the local day's", 4)

        def both(b, mx):
            edit(mx, None, "read_off", plus)
            edit(mx, None, "maximum", plus)
        self.fails(self.uncommitted(both), "not the highest blend", 4)
        self.fails(self.uncommitted(lambda b, mx: b.write_text("a,b\n")), "columns are not the blend file's", 4)

    def test_a_blend_with_no_gfs_log_file(self):
        repo = self.build(3)
        c = C0 + 3 * STEP
        rows = blend_rows("TEST", c)
        write_pair(repo.path, c, rows, max_rows("TEST", c, rows))
        t129.commit_all(repo.path)
        self.fails(repo, "GFS log has no file for its cycle", 4)

    def test_a_change_under_aifs_is_only_reported(self):
        repo = self.build(2)
        repo.write("aifs/2025/01/aifs_2025010218.csv", "a\n")
        repo.write("aifs/2025/01/aifs_2025010218.csv", "b\n")
        _, _, binv = self.inventories(repo, [ap("TEST")], C0 + STEP)
        self.assertTrue(binv["passes"])
        self.assertEqual(len(binv["aifs_changed"]), 1)

    def test_no_observation_or_input_file_is_opened(self):
        repo = self.build(2)
        blobs = s129.Blobs(repo.path)
        self.addCleanup(blobs.close)
        setup = t129.setup_for([ap("TEST")], C0 + STEP)
        inv = s129.inventory(repo.path, setup, blobs)
        m.blend_inventory(repo.path, inv, setup.airports, blobs)
        self.assertEqual(set(blobs.opened), {"log", "blend"})
        self.assertEqual(blobs.allowed, {"log", "state", "blend"})


class Counted(Case):
    """D139.11(h), D140.10(f): counted, never excluded and never a failure by itself."""

    def test_cycles_with_no_blend_with_and_without_a_reason(self):
        gone = (C0 + STEP, C0 + 3 * STEP)
        repo = self.build(5, skip=gone)
        stop = {"cycle": prediction_log.iso(gone[0]), "reason": "a made-up reason", "at": prediction_log.iso(C0)}
        repo.write(m.STATE_PATH, json.dumps({"stops": [stop]}))
        repo.write(m.STATE_PATH, json.dumps({"stops": []}))          # an earlier version of the file still counts
        _, bars, binv, inv = self.score(repo, [ap("TEST")], C0 + 4 * STEP)
        pc = m.period_counts(binv, inv, C0, C0 + 4 * STEP)
        self.assertEqual(pc["without"], [(gone[0], ["a made-up reason"]), (gone[1], [m.NO_REASON])])
        self.assertEqual((len(pc["logged"]), len(pc["with_blend"])), (5, 3))
        self.assertEqual({r["pass"] for r in bars if r["verdict"] == "hourly"}, {True})

    def test_an_airport_without_models(self):
        cycles = [C0 + i * STEP for i in range(6)]
        repo = self.build(6, airports=("TEST", "OTHR"), without={("OTHR", c) for c in cycles[:3]})
        joined, bars, _, _ = self.score(repo, [ap("TEST"), ap("OTHR")], cycles[-1])
        n = {(r["icao"], r["part"]): r["n"] for r in bars if r["verdict"] == "hourly"}
        self.assertEqual((n[("TEST", "raw_gfs")], n[("OTHR", "raw_gfs")]), (6 * 46, 3 * 46))
        key = "cycles with a blend file and no blend for this airport (no models)"
        self.assertEqual([j["counts"][key] for j in joined], [0, 3])
        self.assertEqual({r["result"] for r in bars if r["verdict"] != "daily"}, {"PASS"})

    def test_an_airport_with_no_rows_fails_and_stays_in_n(self):
        cycles = [C0 + i * STEP for i in range(6)]
        repo = self.build(6, airports=("TEST", "OTHR"), without={("OTHR", c) for c in cycles})
        _, bars, _, _ = self.score(repo, [ap("TEST"), ap("OTHR")], cycles[-1])
        for r in bars:
            if r["icao"] == "OTHR":
                self.assertEqual((r["n"], r["blend_mae"], r["margin_pct"], r["pass"], r["result"]), (0, None, None, False, "FAIL"))
        line = m.claim_lines(bars, "B", "dates")[0]
        self.assertIn("at 1 of 2 airports", line)
        self.assertIn("no rows, so it fails: OTHR against raw_gfs", line)

    def test_an_older_months_models_are_counted(self):
        repo = self.build(3, month="2024-12")
        _, _, binv, inv = self.score(repo, [ap("TEST")], C0 + 2 * STEP)
        pc = m.period_counts(binv, inv, C0, C0 + 2 * STEP)
        self.assertEqual(([x for _, x in pc["older"]], pc["later"]), (["2024-12"] * 3, []))
        self.assertIn("older month's AIFS models: 3", "\n".join(m.blend_lines(binv, pc)))

    def test_late_rows_and_days_issued_after_the_day_began(self):
        repo = self.build(1, issued=C0 + dt.timedelta(hours=8, minutes=30))
        joined = self.score(repo, [ap("TEST")], C0)[0][0]
        self.assertEqual(dict(joined["late"]), {n: 1 for n in range(3, 9)})
        day = joined["days"][0]
        # 3 January's cycle is 2 January 18z; the made-up maximum is issued at 02:00 on the 3rd
        self.assertEqual((day["cycle"], day["blend_after_start"], day["common"]), (C0, True, True))

    def test_rows_and_days_with_no_observation(self):
        repo = self.build(1)
        gone = {C0 + n * HOUR for n in range(6, 10)}
        obs = t129.table_obs(dt.datetime(2024, 12, 25), dt.datetime(2025, 1, 12), drop=gone)
        joined, bars, _, _ = self.score(repo, [ap("TEST")], C0, obs)
        self.assertEqual(joined[0]["counts"]["blend rows with no observation"], 4)
        self.assertEqual(joined[0]["counts"]["days with no usable observed maximum"], 1)
        self.assertEqual({r["verdict"]: r["n"] for r in bars if r["part"] in ("raw_gfs", "aifs_curve")},
                         {"hourly": 42, "daily": 0, "6-hourly": 7})


class Bar(Case):
    """D139.11(d), D140.10(d) and (e)."""

    def test_parts_rows_and_passes(self):
        repo = self.build(8)
        joined, bars, _, _ = self.score(repo, [ap("TEST")], C0 + 7 * STEP)
        self.assertEqual([(r["verdict"], r["part"]) for r in bars], [(o, p) for o in m.OUTPUTS for p in m.PARTS[o]])
        by = {(r["verdict"], r["part"]): r for r in bars}
        self.assertEqual(by[("hourly", "raw_gfs")]["n"], 8 * 46)
        self.assertEqual(by[("6-hourly", "aifs_curve")]["n"], 8 * 8)
        self.assertEqual(by[("daily", "raw_gfs")]["n"], 2)
        for part, other in (("raw_gfs", 1.0), ("gfs_curve", 0.1)):
            self.assertAlmostEqual(by[("hourly", part)]["other_mae"], other)
            self.assertAlmostEqual(by[("hourly", part)]["blend_mae"], 0.05)
        self.assertAlmostEqual(by[("6-hourly", "aifs_curve")]["other_mae"], 0.5)
        self.assertEqual({r["result"] for r in bars}, {"PASS"})

    def test_a_tie_fails(self):
        row = {"cycle": C0, "lead": 6, "obs": 10.0, "raw_gfs": 12.0, "gfs_curve": 9.0, "blend": 11.0, "persistence": 13.0,
               "raw_aifs": 1.0, "aifs_curve": 9.0, "version": "v2", "month": "2025-01"}
        joined = {"icao": "TEST", "group": "12", "recs": [m.Rec(**row)], "days": []}
        bars = {(r["verdict"], r["part"]): r for r in m.bar_rows(joined, "A")}
        self.assertTrue(bars[("hourly", "raw_gfs")]["pass"])
        self.assertFalse(bars[("hourly", "gfs_curve")]["pass"])
        self.assertEqual((bars[("hourly", "gfs_curve")]["margin_pct"], bars[("hourly", "raw_gfs")]["result"]), (0.0, "FAIL"))
        self.assertFalse(bars[("6-hourly", "aifs_curve")]["pass"])

    def test_persistence_only_where_it_has_a_value(self):
        base = {"cycle": C0, "obs": 10.0, "raw_gfs": 12.0, "gfs_curve": 11.5, "blend": 11.0, "raw_aifs": None,
                "aifs_curve": None, "version": "v2", "month": "2025-01"}
        recs = [m.Rec(lead=3, persistence=14.0, **base), m.Rec(lead=4, persistence=None, **{**base, "blend": 20.0})]
        bars = {(r["verdict"], r["part"]): r for r in m.bar_rows({"icao": "T", "group": "12", "recs": recs, "days": []}, "A")}
        self.assertEqual((bars[("hourly", "persistence")]["n"], bars[("hourly", "persistence")]["blend_mae"]), (1, 1.0))
        self.assertEqual((bars[("hourly", "raw_gfs")]["n"], bars[("hourly", "raw_gfs")]["blend_mae"]), (2, 5.5))

    def test_the_logged_maximum_is_scored_not_the_read_off(self):
        joined, _, _, _ = self.score(self.build(5, b_max=-0.25), [ap("TEST")], C0 + 4 * STEP)
        d = joined[0]["days"][0]
        self.assertEqual(d["blend"], d["read_off"] - 0.25)
        desc = m.descriptive_rows(joined[0], "A")
        self.assertIn("read_off", {r[6] for r in desc if r[3] == "daily"})

    def test_an_empty_blend_is_not_scored(self):
        repo = self.build(1)
        c = C0 + STEP
        repo.add_cycle(c, t129.log_rows("TEST", c), commit=False)
        rows = blend_rows("TEST", c)
        rows[0][10] = rows[0][11] = ""
        write_pair(repo.path, c, rows, max_rows("TEST", c, rows))
        t129.commit_all(repo.path)
        joined, bars, _, _ = self.score(repo, [ap("TEST")], c)
        self.assertEqual(joined[0]["counts"]["rows with an empty blend"], 1)
        self.assertEqual(bars[0]["n"], 2 * 46 - 1)

    def test_claim_lines_and_expectations(self):
        def rows(ic, ok, mg, group="12"):
            return [{"icao": ic, "group": group, "period": "A", "verdict": o, "part": p, "n": 9, "margin_pct": mg, "diff_c": 0.1,
                     "pass": ok, "result": "PASS" if ok else "FAIL"} for o in m.OUTPUTS for p in m.PARTS[o]]
        bars = [r for i, ic in enumerate(m.TWELVE) for r in rows(ic, i != 3, 5.0 if i != 3 else -1.0)] + rows("AAAA", True, 2.0, "37")
        lines = m.claim_lines(bars, "A", "made-up dates")
        self.assertRegex(lines[0], r"smallest margin -1\.000 % .*YSDU.*live GFS curve at 11 of 12 airports, as issued")
        self.assertIn("at 1 of 1 airports", lines[1])
        self.assertRegex(lines[4], r"it beats the live AIFS curve at 11 of 12 airports, at 6-hourly steps")
        self.assertEqual([x.rsplit(" ", 2)[-1] for x in lines[6:]], ["MET", "MET", "MET"])
        self.assertIn("12 of 12: NOT MET", lines[6])
        self.assertIn("at least 10 of 12: MET", lines[7])
        self.assertIn("at least 7 of 12: MET", lines[8])
        self.assertIn("none was stated for period B", m.claim_lines(bars, "B", "x")[-1])


class Periods(Case):
    """D139.11(c): both periods around a made-up v17 cycle."""

    def test_starts_ends_and_groups(self):
        v17, first = s129.parse_v17("2027020106"), dt.datetime(2027, 1, 2, 12)
        a, b = (m.blend_setup(s129.live_setup(p, v17), first) for p in "AB")
        self.assertEqual({x.start for x in a.airports}, {first})
        self.assertEqual((a.last_cycle, b.last_cycle), (dt.datetime(2027, 2, 1, 0), s129.WINDOW_LAST_CYCLE))
        self.assertEqual({x.start for x in b.airports}, {v17})
        self.assertEqual([x.icao for x in a.airports[:12]], list(m.TWELVE))
        self.assertEqual([x.group for x in a.airports].count("37"), 37)
        self.assertEqual(a.last_valid, dt.datetime(2027, 7, 31, 23))

    def test_only_period_b_if_v17_comes_first(self):
        v17, first = s129.parse_v17("2027010100"), dt.datetime(2027, 1, 2, 12)
        with self.assertRaisesRegex(m.Refusal, "only period B exists"):
            m.blend_setup(s129.live_setup("A", v17), first)
        b = m.blend_setup(s129.live_setup("B", v17), first)
        self.assertEqual({x.start for x in b.airports}, {first})
        with self.assertRaisesRegex(m.Refusal, "--first-v17-cycle is none"):
            s129.live_setup("B", None)

    def test_each_row_is_in_one_period(self):
        repo, v17 = self.build(8), C0 + 3 * STEP
        seen = []
        for start, last in ((C0, v17 - STEP), (v17, C0 + 7 * STEP)):
            joined, _, _, _ = self.score(repo, [ap("TEST", start=start)], last)
            seen.append({(r.cycle, r.lead) for r in joined[0]["recs"]})
            self.assertEqual(joined[0]["counts"]["blend rows outside the period"], 8 * 46 - len(seen[-1]))
        self.assertEqual([len(s) for s in seen], [3 * 46, 5 * 46])
        self.assertFalse(seen[0] & seen[1])

    def test_first_blend_cycle_option(self):
        self.assertEqual(m.parse_first_blend("2027010206"), dt.datetime(2027, 1, 2, 6))
        for bad in (None, "none", "2027010207", "2027133100", "2027080100"):
            with self.assertRaises(m.Refusal):
                m.parse_first_blend(bad)


class Look(unittest.TestCase):
    """Every refusal and the whole --score path, on session 139's made-up clone and live look, with blend files added."""

    @classmethod
    def setUpClass(cls):
        t139.Look.setUpClass.__func__(cls)
        c = dt.datetime.strptime(FIRST, "%Y%m%d%H")
        cls.airports = {a.icao: a for a in s129.live_airports()}
        while c <= t139.LAST:
            per = {ic: blend_rows(ic, c) for ic, a in cls.airports.items() if c >= a.start}
            write_pair(cls.clone, c, [r for rs in per.values() for r in rs],
                       [r for ic, rs in per.items() for r in max_rows(ic, c, rs, tz=cls.airports[ic].tz)])
            t129.commit_all(cls.clone, f"blend {c}")
            c += STEP

    def setUp(self):
        t139.Look.setUp(self)

    def copy_clone(self):
        clone = self.home / "clone"
        shutil.copytree(self.clone, clone)
        return clone

    def score(self, period="A", v17=V17, first=FIRST, clone=None):
        args = argparse.Namespace(score=str(clone or self.clone), period=period, first_v17_cycle=v17, first_blend_cycle=first)
        no_net = mock.Mock(side_effect=AssertionError("a network call was made"))
        with contextlib.redirect_stdout(io.StringIO()) as out, mock.patch("urllib.request.urlopen", no_net):
            code = m.run_score(args, out_root=self.home, script=self.script, repo_root=self.home)
        return code, out.getvalue()

    def refused(self, pattern, no_obs=True, **kw):
        boom = mock.Mock(side_effect=AssertionError("a score was computed"))
        read = boom if no_obs else m.s139.saved_observations
        with mock.patch.object(m, "score_all", boom), mock.patch.object(m.s106, "mae_or_none", boom), \
                mock.patch.object(m.s139, "saved_observations", read), self.assertRaisesRegex(m.Refusal, pattern):
            self.score(**kw)
        self.assertFalse((m.out_dir_for(self.home, "A") / "bar.csv").exists())

    def test_1_script_not_committed(self):
        self.script.write_text("# edited\n")
        self.refused("differs from its committed version")

    def test_2_output_exists(self):
        m.out_dir_for(self.home, "A").mkdir(parents=True)
        self.refused("already exists")

    def test_3_live_look_missing_or_changed(self):
        self.refused("used --first-v17-cycle 2026101400, not none", v17="none")
        self.refused("is missing", period="B")
        f = self.raw / m.s139.read_csv_bytes(self.raw / "requests.csv")[0]["file"]
        f.write_text(f.read_text() + "\n")
        self.refused("differs from requests.csv")

    def test_4_gfs_inventory_fails(self):
        clone = self.copy_clone()
        p = prediction_log.log_path(clone, "gfs", s129.START_12)
        p.write_text(p.read_text().replace("v16", "v17"))
        t129.commit_all(clone)
        self.refused("session 129's inventory fails", clone=clone)

    def test_5_blend_files_fail(self):
        clone = self.copy_clone()
        p = blend.blend_path(clone, dt.datetime(2026, 10, 13))
        p.write_text(p.read_text().replace("v16", "v17"))
        t129.commit_all(clone)
        self.refused(r"fail D140.10\(b\) or \(c\)", clone=clone)
        self.refused("history's first blend file", first="2026101300")

    def test_6_rows_differ_from_the_live_tests(self):
        line = next(x for x in (self.live / "scores.csv").read_text().split("\n")
                    if re.match(r"KMIA,.*,hourly,raw_gfs,common,0,3,", x))       # one of the 37 of the live test
        cells = line.split(",")
        cells[9] = str(int(cells[9]) + 1)
        t139.Look.rewrite(self, "scores.csv", line, ",".join(cells))
        self.refused(r"differ from the live test's in 1 places", no_obs=False)

    def test_7_options_missing(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(m.main(["--score", str(self.clone), "--period", "A", "--first-v17-cycle", "none"]), 2)
        self.assertIn("REFUSED", out.getvalue())

    def test_whole_path(self):
        code, out = self.score()
        self.assertEqual(code, 0)
        d = m.out_dir_for(self.home, "A")
        self.assertEqual(sorted(p.name for p in d.iterdir()),
                         ["bar.csv", "counts.csv", "days.csv", "descriptive.csv", "inventory.txt", "meta.txt", "verdicts.csv"])
        bars = m.s139.read_csv_bytes(d / "bar.csv")
        self.assertEqual(len(bars), 49 * 7)
        self.assertEqual(list(dict.fromkeys(r["icao"] for r in bars))[:12], list(m.TWELVE))
        n = {r["icao"]: int(r["n"]) for r in bars if (r["verdict"], r["part"]) == ("hourly", "raw_gfs")}
        # the 12 of the live test have 5 blend cycles from 12 October 18z; the other 37 start at 13 October 18z
        self.assertEqual({ic: n[ic] for ic in n}, {ic: (5 if a.group == "12" else 1) * 46 for ic, a in self.airports.items()})
        self.assertEqual(len(m.s139.read_csv_bytes(d / "verdicts.csv")), 49 * 3)
        meta = (d / "meta.txt").read_text()
        for text in ("expectation (D139.11(g))", "requests.csv sha256", "bar.csv sha256", "as issued", "of 37 airports",
                     "--first-blend-cycle " + FIRST, "cycles 2026-10-12T18:00Z to 2026-10-13T18:00Z"):
            self.assertIn(text, meta)
        self.assertIn("THE LIVE BLEND'S TEST", out)
        with self.assertRaisesRegex(m.Refusal, "already exists"):                      # each look is run once
            self.score()

    def test_inventory_mode(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(m.run_inventory(str(self.clone)), 0)
        self.assertIn("BLEND INVENTORY: PASS", out.getvalue())
        self.assertIn("obs/ files opened: 0", out.getvalue())


class Fixed(unittest.TestCase):
    def test_columns_are_the_live_writers(self):
        self.assertEqual(m.BLEND_COLUMNS, blend.COLUMNS)
        self.assertEqual(m.MAX_COLUMNS, blend.MAX_COLUMNS)

    def test_constants(self):
        import session142_fill_and_weights as s142
        self.assertEqual(m.GATE_SETUPS, {"development": s142.SCREEN_SHA256, "claim": s142.LOOK_SHA256})
        self.assertEqual(m.TWELVE, s142.DEV + s142.CLAIM)
        self.assertLessEqual(set(m.TWELVE), {a.icao for a in s129.live_airports()})
        self.assertEqual(m.STEPS, (6, 12, 18, 24, 30, 36, 42, 48))
        self.assertEqual(m.EXPECTED, {"hourly": 12, "daily": 10, "6-hourly": 7})
        for path, want in (*m.GATE_BARS.values(), (m.S143_DIR / "days.csv", m.S143_DAYS_SHA256),
                           (m.S143_DIR / "scores.csv", m.S143_SCORES_SHA256)):
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), want)

    def test_no_network_code(self):
        text = Path(m.__file__).read_text()
        for word in ("urllib", "requests.get", "import requests", "fetch_reports", "http", "socket"):
            self.assertNotIn(word, text)

    def test_split_sum_is_exact(self):
        for total, base in ((21.3, 20.0), (0.1, 0.3), (-4.7, 5.3), (1e-17, 3.0)):
            b = m.split_sum(total, base)
            self.assertTrue(b is None or base + b == total)


if __name__ == "__main__":
    unittest.main()
