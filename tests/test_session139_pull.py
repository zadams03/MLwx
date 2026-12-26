"""Session 139: checks of the second AIFS pull's script (DECISIONS D134.6). Offline, on made-up plans,
manifests and values; the first pull's folder is not opened.

Run from the repo root: .venv/bin/python -m unittest discover -s tests
"""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import session139_aifs_pull as m  # noqa: E402
from mlwx import config  # noqa: E402

p135 = m.p135
CYCLES = ["2025-03-01T00:00Z", "2025-03-01T06:00Z", "2025-03-02T00:00Z"]


def made_up(cycles=CYCLES):
    """(plan rows, manifest rows) for two parameters at one step of each cycle."""
    plans, man = [], []
    for i, c in enumerate(cycles):
        for j, p in enumerate(("2t", "msl")):
            url = f"https://example.invalid/aifs-single/0p25/oper/{c[:13]}.grib2"
            sha = f"{i}{j}" * 32
            base = {"cycle": c, "step": "6", "valid_utc": c, "param": p, "level": "sfc", "url": url}
            plans.append({**base, "chunk": "2025-03", "status": "planned", "reason": "", "offset": str(100 * j),
                          "length": "100", "index_line": ""})
            man.append({**base, "byte_range": f"{100 * j}-{100 * j + 99}", "bytes": "100", "sha256": sha, "msg": sha[:16]})
    return plans, man


class Airports(unittest.TestCase):
    def test_the_list(self):
        used = set(p135.RECORD12) | {r["icao"] for r in p135.draw_mod.read_csv(p135.DRAW_CSV)}
        live = {a.icao for a in config.load_airports(config.GFS)}
        self.assertEqual(len(used), 18)
        self.assertEqual(set(m.AIRPORTS), (live - used) | {"EGLC"})
        self.assertEqual((len(m.AIRPORTS), m.AIRPORTS[0]), (32, "EGLC"))
        airports, points, _ = m.load_airports()
        self.assertEqual(airports, m.AIRPORTS)
        self.assertTrue(all(len(points[a]) == 4 for a in airports))

    def test_the_guard(self):
        for bad in (m.AIRPORTS[:-1], m.AIRPORTS + ["EPWA"], ["LFPG"] + m.AIRPORTS[1:], []):
            with self.assertRaises(p135.GuardError):
                m.guard_airports(bad)

    def test_replaced_is_put_back(self):
        before = (p135.load_airports, p135.guard_airports, p135.plan_chunk, p135.write_meta)
        with m.replaced():
            self.assertIs(p135.plan_chunk, m.plan_chunk)
        self.assertEqual((p135.load_airports, p135.guard_airports, p135.plan_chunk, p135.write_meta), before)


class Plans(unittest.TestCase):
    def test_split_loses_and_repeats_nothing(self):
        plans, man = made_up()
        days = m.split_by_day(plans, man)
        self.assertEqual({d: len(v) for d, v in days.items()}, {"2025-03-01": 4, "2025-03-02": 2})
        got = [m.key(r) for v in days.values() for r in v]
        self.assertEqual(sorted(got), sorted(m.key(r) for r in plans))
        self.assertEqual({r["chunk"] for r in days["2025-03-02"]}, {"2025-03-02"})

    def test_split_stops(self):
        plans, man = made_up()
        moved = [{**plans[0], "offset": "1"}] + plans[1:]
        gap = [{**plans[0], "status": "gap"}] + plans[1:]
        for p, q in ((plans + plans[:1], man), (plans[1:], man), (plans, man[1:]), (moved, man), (gap, man),
                     (plans, man + man[:1])):
            with self.assertRaises(SystemExit):
                m.split_by_day(p, q)

    def test_no_url_outside_the_guard(self):
        plans, man = made_up()
        for url in ("https://example.invalid/aifs-ens/0p25/oper/a.grib2",
                    "https://example.invalid/aifs-single/0p25/experimental/oper/a.grib2"):
            with self.assertRaises(p135.GuardError):
                m.split_by_day([{**plans[0], "url": url}] + plans[1:], man)

    def test_planning_makes_no_network_call(self):
        plans, man = made_up()
        first = (m.split_by_day(plans, man), {m.key(r): r for r in man})
        cycs = [c for c in p135.all_cycles() if p135.iso(c) in CYCLES[:2]]
        s113 = mock.Mock(side_effect=AssertionError("session 113's fetch code was called"))
        with tempfile.TemporaryDirectory() as t, mock.patch.object(m, "first_pull", lambda: first), \
                mock.patch.object(p135, "write_gz", fake_write), mock.patch.object(p135, "s113", s113):
            rows = m.plan_chunk("2025-03-01", cycs, t)
            self.assertEqual([m.key(r) for r in rows], [m.key(r) for r in plans[:4]])
            with self.assertRaises(SystemExit):
                m.plan_chunk("2025-03-02", cycs, t)


def fake_write(path, cols, rows):
    import csv
    import gzip
    with gzip.open(path, "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)


class Verify(unittest.TestCase):
    """compare(): one day chunk on disk against a made-up first pull."""

    def run_compare(self, change_sha=False, change_value=False, drop_message=False):
        plans, man = made_up()
        days = m.split_by_day(plans, man)
        first_man = {m.key(r): r for r in man}
        control = {m.key(r): ("1.5", "2.5", "3.5", "4.5", "K") for r in man}
        mine = [dict(r) for r in man[:4]]
        if change_sha:
            mine[0]["sha256"] = "f" * 64
        if drop_message:
            mine = mine[1:]
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            fake_write(d / "plan.csv.gz", p135.PLAN_COLS, [[r[c] for c in p135.PLAN_COLS] for r in days["2025-03-01"]])
            fake_write(d / "manifest.csv.gz", p135.MAN_COLS, [[r.get(c, "") for c in p135.MAN_COLS] for r in mine])
            vals = [["EGLC", r["cycle"], r["step"], r["valid_utc"], r["param"], r["level"],
                     "1.5000000000000002" if change_value and i == 1 else "1.5", "2.5", "3.5", "4.5", "K", r["msg"]]
                    for i, r in enumerate(mine)]
            fake_write(d / "aifs_EGLC.csv.gz", p135.VAL_COLS, vals)
            return m.compare({"2025-03-01": d}, days, first_man, control)

    def test_equal_passes(self):
        bad, n, cycles = self.run_compare()
        self.assertEqual((bad, n["messages"], n["control rows"], cycles), ([], 4, 4, set(CYCLES[:2])))

    def test_a_changed_message_fails(self):
        self.assertIn("SHA-256 differs", self.run_compare(change_sha=True)[0][0])

    def test_a_changed_control_value_fails(self):
        bad = self.run_compare(change_value=True)[0]
        self.assertEqual(len(bad), 1)
        self.assertIn("EGLC value differs", bad[0])

    def test_a_missing_message_fails(self):
        self.assertIn("message not kept", self.run_compare(drop_message=True)[0][0])

    def test_missing_cycles_pass_only_with_partial(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(m, "first_pull", lambda: ({}, {})), \
                mock.patch.object(m, "control_values", lambda f: {}), \
                mock.patch.object(p135, "load_chunks", lambda o: {"2025-03-01": Path(t)}), \
                mock.patch.object(p135, "verify", lambda o: (True, [])), \
                mock.patch.object(m, "compare", lambda *a: ([], {"messages": 4, "control rows": 4}, set(CYCLES[:2]))), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(m.run_verify(t, partial=True), 0)
            self.assertEqual(m.run_verify(t), 1)
            self.assertIn("missing 2082", (Path(t) / "verify.txt").read_text())

    def test_the_first_pull_is_never_written(self):
        with self.assertRaisesRegex(SystemExit, "read only"):
            m.main(["--pull", "--outdir", str(m.FIRST_PULL)])


if __name__ == "__main__":
    unittest.main()
