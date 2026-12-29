"""Session 143 (DECISIONS D139): the daily maximum's correction, the comparisons, the packing steps and the AIFS
backfill. Offline, on made-up values; writes only to temporary folders.

Run from the repo root: .venv/bin/python -m unittest discover -s tests
"""

import csv
import datetime as dt
import hashlib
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

import session143_aifs_backfill as bf  # noqa: E402
import session143_comparisons as comp  # noqa: E402
import session143_daily_max as dm  # noqa: E402
import session143_precision as prec  # noqa: E402

p135 = bf.p135
HOUR = dt.timedelta(hours=1)


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="test_session143_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)


def day(k, obs, m, cycle_hour=0):
    d = dt.date(2025, 8, 1) + dt.timedelta(days=k)
    cycle = dt.datetime.combine(d, dt.time(cycle_hour)) - 24 * HOUR
    return {"date": d, "cycle": cycle, "last": dt.datetime.combine(d, dt.time(23)), "obs": obs, "A": m, "fold": "x"}


class Correction(Case):
    def test_b_by_hand_uses_only_days_over_before_the_cycle(self):
        """The cycle for day k starts a day before it, so its forecast knows days up to k - 2."""
        days = [day(0, 11.0, 10.0), day(1, 14.0, 10.0), day(2, 10.0, 10.0), day(3, 10.0, 10.0), day(4, 10.0, 10.0)]
        self.assertEqual(dm.corrected_days(days), 0)
        b1 = 0.02
        b2 = 0.98 * b1 + 0.02 * 4.0
        self.assertEqual([r["b"] for r in days], [0.0, 0.0, b1, b2, 0.98 * b2])
        self.assertEqual([r["used"] for r in days], [0, 0, 1, 2, 3])
        self.assertEqual([r["M2"] for r in days], [10.0 + r["b"] for r in days])

    def test_a_missing_day_is_skipped_not_filled(self):
        for hole in ({"obs": None}, {"A": None}):
            days = [day(0, 11.0, 10.0), dict(day(1, 14.0, 10.0), **hole), day(2, 10.0, 10.0), day(3, 10.0, 10.0)]
            dm.corrected_days(days)
            self.assertEqual((days[3]["b"], days[3]["used"]), (0.02, 1))
        self.assertIsNone(days[1]["M2"])

    def test_the_rule_needs_all_three_parts_and_8_of_12(self):
        labels = dm.E.FOLD_LABELS

        def sets(better):
            return {a: [{"obs": 0.0, "A": 1.0, "M2": 0.5 if i < better else 1.01, "fold": f} for f in labels]
                    for i, a in enumerate(dm.ALL12)}
        self.assertEqual(dm.rule(sets(8), dm.ALL12, 8)["parts"], (True, True, True))
        self.assertEqual(dm.rule(sets(7), dm.ALL12, 8)["parts"], (True, False, True))
        self.assertFalse(dm.rule(sets(7), dm.ALL12, 8)["pass"])
        small = {a: [{"obs": 0.0, "A": 1.0, "M2": 0.995, "fold": f} for f in labels] for a in dm.ALL12}
        self.assertEqual(dm.rule(small, dm.ALL12, 8)["parts"], (False, True, True))

    def test_the_committed_choice_and_the_live_blend_agree(self):
        """The correction was adopted, so the live blend adds it, with the same weight."""
        text = (ROOT / "data/processed/session143_daily_max/choice.txt").read_text()
        self.assertIn("ADOPTED", text)
        self.assertNotIn("NOT ADOPTED", text)
        sys.path.insert(0, str(ROOT / "src"))
        from mlwx import tracker
        self.assertEqual((dm.W, tracker.W), (0.02, 0.02))


class Comparisons(Case):
    def test_plan_is_d139_8s(self):
        self.assertEqual({k: len(v) for k, v in comp.PLAN.items()}, {"ifs": 6, "nbs": 3, "nbm": 3, "mav": 3})
        with open(comp.OUT / "comparisons.csv", newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["main_reading"] == "true"]
        self.assertEqual(len(rows), 30)
        self.assertEqual({(r["source"], r["airport"], r["output"]) for r in rows},
                         {(s, a, o) for s, airports in comp.PLAN.items() for a in airports for o in comp.OUTPUTS})

    def test_the_analysis_table_has_the_committed_figures(self):
        text = (ROOT / "ANALYSIS.md").read_text()
        text = text[text.index("### 4.3 "):]
        with open(comp.OUT / "comparisons.csv", newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["main_reading"] == "true"]
        for r in rows:
            cells = f"| {int(r['n']):,} | {float(r['mae_blend']):.3f} | {float(r['mae_gfs_curve']):.3f} | {float(r['mae_competitor']):.3f} |"
            self.assertIn(cells, text, (r["source"], r["airport"], r["output"]))


class Precision(Case):
    def test_step_size_and_rounding(self):
        self.assertEqual((prec.step_size(-5, 0), prec.step_size(-2, 0), prec.step_size(0, 2)), (0.03125, 0.25, 0.01))
        self.assertEqual(prec.rounded([280.1, 280.13, -0.4, 5.0], 0.25), [280.0, 280.25, -0.5, 5.0])

    def test_largest_steps_by_period(self):
        def row(param, period, bits, step):
            return ["c", 6, param, "x", period, "google", bits, 0, 0, "grid_ccsds", 1, 5, repr(step)]
        rows = [row(p, period, bits, step) for p, _ in prec.PARAMS
                for period, bits, step in (("before", 12, 0.03125), ("before", 13, 0.015625), ("after", 9, 0.25))]
        self.assertEqual(prec.largest_steps(rows)[0], ["2t", "sfc", "K", 2, "0.03125", "12-13", 1, "0.25", "9"])

    def test_the_effect_is_below_the_line(self):
        text = (prec.OUT / "effect.txt").read_text()
        self.assertEqual(prec.RISE, 1.0)
        self.assertLess(abs(float(re.search(r"SIX AIRPORTS: \S+ to \S+, (\S+) %", text).group(1))), prec.RISE)


# ------------------------------------------------------------------ the backfill (Step 10)

DAY = "2026-07-30"
LAST = dt.date(2026, 7, 31)


def body_of(k):
    return b"GRIB" + json.dumps(list(k)).encode() + b"7777"


class Backfill(Case):
    """Runs of the pull with made-up .index files and messages: two real days' shape, no network."""

    def setUp(self):
        super().setUp()
        self.calls, self.fail, self.wrong = [], set(), set()
        self.S = p135.s113()
        airports = bf.load_airports()[0]
        shared = {}
        for c in (dt.datetime(2026, 7, 30, 0),):
            k = (p135.iso(c), "6", "2t", "sfc")
            self.shared_key = k
            shared[k] = dict(self.where(k), sha256=hashlib.sha256(self.pad(k)).hexdigest())

        def do_message(row, airs, rows91, outdir):
            k = bf.key(row)
            a, n = int(row["offset"]), int(row["length"])
            body = self.S.get(row["url"], byte_range=(a, a + n - 1)).content
            if (k, bf._local.source) in self.wrong:
                return [], [], [list(k[:2]) + [row["valid_utc"], k[2], k[3], "*", "failed check", "made up"]]
            sha = hashlib.sha256(body).hexdigest()
            base = [k[0], k[1], row["valid_utc"], k[2], k[3]]
            man = [sha[:16]] + base + [row["url"], f"{a}-{a + n - 1}", len(body), sha, k[2], k[2], "K", "x", 2, k[1], 5, "aifs_x", "now"]
            return [[x] + base + ["1.0", "2.0", "3.0", "4.0", "K", sha[:16]] for x in airs], [man], []

        for target, name, value in ((bf, "fetch", self.fetch), (bf, "shared", lambda: shared), (p135, "do_message", do_message),
                                    (p135, "write_meta", lambda outdir: None), (bf, "write_meta", lambda outdir: None),
                                    (p135, "say", lambda *a: None), (bf.time, "sleep", lambda s: None)):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.n_airports = len(airports)

    # one file per cycle and step; message i of a file is at bytes 200 i to 200 i + 199
    def fields(self, step):
        return [(p, lv, lt) for p, lt, lv in p135.fields_for(int(step))]

    def pad(self, k):
        return body_of(k)[:-4].ljust(196, b".") + b"7777"

    def path(self, k):
        c = dt.datetime.strptime(k[0], "%Y-%m-%dT%H:%MZ")
        return self.S.ecmwf_file("aifs-single", c, int(k[1]), self.S.ecmwf_folder("aifs-single", c)[0])

    def where(self, k):
        i = [(p, lv) for p, lv, _ in self.fields(k[1])].index((k[2], k[3]))
        return {"url": bf.AWS + self.path(k) + ".grib2", "byte_range": f"{200 * i}-{200 * i + 199}"}

    def fetch(self, url, byte_range, tries, wait):
        source = "google" if url.startswith(bf.GOOGLE) else "aws"
        m = re.search(r"(\d{10})0000-(\d+)h-oper-fc\.(index|grib2)$", url)
        c, step = dt.datetime.strptime(m.group(1), "%Y%m%d%H"), m.group(2)
        if byte_range is None:
            text = "\n".join(json.dumps({"param": p, "levtype": lt, "levelist": lv, "date": f"{c:%Y%m%d}", "time": f"{c:%H}00",
                                         "step": step, "_offset": 200 * i, "_length": 200})
                             for i, (p, lv, lt) in enumerate(self.fields(step)))
            return mock.Mock(content=text.encode(), text=text), ""
        p, lv, _ = self.fields(step)[byte_range[0] // 200]
        k = (p135.iso(c), step, p, lv)
        self.calls.append((source, k))
        if (source, k) in self.fail:
            return None, "HTTP 503"
        return mock.Mock(content=self.pad(k)), ""

    def pull(self, days=DAY):
        bf.pull(days, LAST, self.tmp, 2)

    def test_a_day_is_complete_and_verified_and_a_second_run_fetches_nothing(self):
        self.pull()
        self.assertEqual((len(self.calls), {s for s, _ in self.calls}), (328, {"google"}))
        done = (self.tmp / DAY / "done.txt").read_text()
        self.assertIn(f"planned 328 kept 328 message_gaps 0 value_gaps 0 rows {328 * 49}", done)
        self.assertFalse((self.tmp / DAY / bf.SAVED).exists())
        # the steps the first pull left out are here: valid after 2026-07-31T23:00
        plan = p135.read_gz(self.tmp / DAY / "plan.csv.gz")
        self.assertEqual(max(r["valid_utc"] for r in plan), "2026-08-01T18:00Z")
        self.calls.clear()
        self.pull()
        self.assertEqual(self.calls, [])
        with mock.patch.object(bf.p139, "control_values", lambda folders: {self.shared_key: ("1.0",)}):
            bad, n = bf.verify_day(self.tmp / DAY)
        self.assertEqual((bad, n["rows"], n["messages"], n["shared"]), ([], 328 * 49, 328, 1))
        # session 135's script is as it was
        self.assertEqual((p135.LIMIT, p135.FIRST_CYCLE), (dt.datetime(2026, 7, 31, 23), dt.datetime(2025, 2, 26)))
        self.assertEqual(self.S.LIMIT, dt.datetime(2026, 7, 31, 23))

    def test_aws_is_the_fallback_also_after_a_failed_check(self):
        k1, k2 = ("2026-07-30T00:00Z", "12", "msl", "sfc"), ("2026-07-30T06:00Z", "0", "z", "sfc")
        self.fail.add(("google", k1))
        self.wrong.add((k2, "google"))
        self.pull()
        src = {bf.key(r): r["source"] for r in p135.read_gz(self.tmp / DAY / bf.SOURCES_FILE)}
        self.assertEqual({k for k, s in src.items() if s == "aws"}, {k1, k2})

    def test_a_message_neither_source_has_fails_the_day_and_the_next_run_goes_on(self):
        k = ("2026-07-30T18:00Z", "48", "2d", "sfc")
        self.fail |= {("google", k), ("aws", k)}
        with self.assertRaises(SystemExit):
            self.pull()
        self.assertFalse((self.tmp / DAY / "done.txt").exists())
        self.assertEqual(len((self.tmp / DAY / bf.SAVED).read_text().splitlines()), 327)
        with open(self.tmp / DAY / bf.SAVED, "a") as f:
            f.write('{"key": ["cut off')
        self.fail.clear()
        self.calls.clear()
        self.pull()
        self.assertEqual(self.calls, [("google", k)])
        self.assertTrue((self.tmp / DAY / "done.txt").exists())

    def test_a_shared_message_must_have_the_first_pulls_bytes(self):
        with mock.patch.dict(bf.shared()[self.shared_key], sha256="0" * 64), self.assertRaises(SystemExit):
            self.pull()
        with mock.patch.dict(bf.shared()[self.shared_key], byte_range="1-200"), self.assertRaises(SystemExit):
            shutil.rmtree(self.tmp / DAY)
            self.pull()

    def test_verify_finds_a_changed_day(self):
        self.pull()
        d = self.tmp / DAY
        rows = p135.read_gz(d / "aifs_EHAM.csv.gz")
        p135.write_gz(d / "aifs_EHAM.csv.gz", p135.VAL_COLS, [[r[c] for c in p135.VAL_COLS] for r in rows[:-1] + rows[:1]])
        with mock.patch.object(bf.p139, "control_values", lambda folders: {self.shared_key: ("1.0",)}):
            bad, _ = bf.verify_day(d)
        self.assertEqual(bad, [f"{DAY}: EHAM does not have every message exactly once"])


class BackfillGuards(Case):
    def test_no_cycle_before_30_july_and_none_after_the_last_complete_day(self):
        with mock.patch.object(bf, "shared_shas", lambda: {}), bf.replaced(dt.date(2026, 12, 28)):
            self.assertEqual(len(p135.all_cycles()), 152 * 4)
            for days in ("2026-07-29", "2026-12-29", "2026-07-01..2026-08-02"):
                with self.assertRaises(p135.GuardError):
                    p135.chunks_from_args(days=days)
            self.assertEqual(list(p135.chunks_from_args(days="2026-07-30..2026-07-31")), ["2026-07-30", "2026-07-31"])
            self.assertEqual(p135.steps_kept(dt.datetime(2026, 7, 31, 18)), p135.STEPS)

    def test_the_last_complete_day(self):
        got = bf.last_complete_day(dt.date(2026, 12, 29), lambda d: d < dt.date(2026, 12, 29))
        self.assertEqual(got, dt.date(2026, 12, 28))
        with self.assertRaises(SystemExit):
            bf.last_complete_day(dt.date(2026, 12, 29), lambda d: False)

    def test_the_first_pulls_folders_are_refused_and_no_project_is_named(self):
        for name in ("MLwx-aifs-pull", "MLwx-aifs-pull2/x"):
            with self.assertRaises(SystemExit):
                bf.main(["--verify", "--outdir", str(ROOT.parent / name)])
        seen = []
        http = mock.Mock(get=lambda url, headers, **kw: seen.append(headers) or mock.Mock(status_code=404, content=b""))
        with mock.patch.object(p135.s113(), "http", lambda: http):
            self.assertEqual(bf.fetch("https://example.org/x", (0, 9), 3, 0)[0], None)
        self.assertEqual(seen, [{"User-Agent": "python-requests", "Range": "bytes=0-9"}])

    def test_49_airports(self):
        airports, pts, rows = bf.load_airports()
        self.assertEqual((len(airports), set(pts), set(rows)), (49, set(airports), set(airports)))
        with self.assertRaises(p135.GuardError):
            bf.guard_airports(airports[:-1])


if __name__ == "__main__":
    unittest.main()
