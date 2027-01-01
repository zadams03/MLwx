"""The monthly AIFS refit (DECISIONS D140.4 to D140.7; session 144, Steps 4 and 5): src/mlwx/aifs_monthly.py and the
workflow of deploy/mlwx-models/. Offline, on made-up values, in temporary folders.

Run from the repo root: .venv/bin/python -m unittest discover -s tests

Gates (a) and (b) of Step 5 are here too, run only by hand, because they read the owner's folders beside the repo:

    .venv/bin/python tests/test_aifs_monthly.py --gate
"""

import csv
import datetime as dt
import gzip
import io
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
os.environ.setdefault("MLWX_LIBOMP_PATH_SET", "1")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import test_live as live  # noqa: E402
import test_live_blend as tlb  # noqa: E402  (its made-up AIFS values)
from mlwx import aifs, aifs_monthly as monthly, aifs_refit, baseline, blend, gfs, observations, prediction_log, tables  # noqa: E402

HOUR, DAY = aifs.HOUR, monthly.DAY
AIRPORTS = aifs.load_airports()
TWO = ("EGLC", "EHAM")
STATION = {a.station: a.icao for a in AIRPORTS}
WORKFLOW = ROOT / "deploy/mlwx-models/.github/workflows/refit.yml"
WORKFLOWS = [WORKFLOW, ROOT / "deploy/mlwx-live/.github/workflows/live.yml", ROOT / "deploy/mlwx-mosmix/.github/workflows/save.yml"]
META = ROOT / "data/processed/session144_aifs_base.csv.meta.txt"


# ------------------------------------------------------------------ a small made-up world

BASE_FIRST, BASE_LAST = dt.datetime(2026, 7, 20, 0), dt.datetime(2026, 8, 29, 18)
MONTH = "2026-09"
AFTER = [BASE_LAST + k * 6 * HOUR for k in range(1, 7)]          # 30 August 00z to 31 August 06z
AFTER += [dt.datetime(2026, 8, 31, 12)]                          # the last one with a lead-6 row valid before 1 September
DAY1, DAY2 = dt.datetime(2026, 9, 1, 1, 25), dt.datetime(2026, 9, 2, 1, 25)


def write_base(root, cut=None):
    """A base for two airports from made-up cycles. Returns its manifest's SHA-256."""
    (root / "rows").mkdir(parents=True)
    lines = {i: [",".join(aifs.ROW_COLUMNS)] for i in TWO}
    c, valids = BASE_FIRST, set()
    two = [a for a in AIRPORTS if a.icao in TWO]
    while c <= (cut or BASE_LAST):
        rows = aifs.build_rows(two, tlb.fake_values(c))
        for i in TWO:
            lines[i] += [",".join(monthly.row_values(r, c)) for _, r in sorted(rows[i].items())]
        valids |= {c + n * HOUR for n in aifs.STEPS}
        c += 6 * HOUR
    files = {monthly.rows_file(i): tables.table_bytes(x) for i, x in lines.items()}
    rng = random.Random(4)
    obs = [f"{i},{tables.iso(v)},{rng.uniform(5, 20):.1f},{tables.iso(v)}" for i in TWO for v in sorted(valids)
           if v < monthly.LIVE_PAIRING_FROM]
    files[monthly.OBS_FILE] = tables.table_bytes([",".join(monthly.OBS_COLUMNS)] + obs)
    return write_files(root, files)


def write_files(root, files):
    for name, body in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(body)
    text = baseline.manifest_text({n: tables.sha256_bytes(b) for n, b in files.items()})
    (root / "manifest.txt").write_text(text)
    return baseline.manifest_sha256(text)


def write_cycle(root, c, seed=1, edit=None):
    """A cycle's file as the live tool writes it."""
    rows = monthly.cycle_values(AIRPORTS, aifs.build_rows(AIRPORTS, tlb.fake_values(c, seed)), c)
    prediction_log.write_once(blend.aifs_path(root, c), aifs.ROW_COLUMNS, edit(rows) if edit else rows)


class World(unittest.TestCase):
    """A base, a store and a live folder, and a floor of 20 rows so that a fit takes no time."""

    @classmethod
    def setUpClass(cls):
        cls.shared = Path(tempfile.mkdtemp(prefix="test_aifs_monthly_base_"))
        cls.addClassCleanup(shutil.rmtree, cls.shared, True)
        cls.base = cls.shared / "base"
        cls.base_sha = write_base(cls.base)

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="test_aifs_monthly_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        p = mock.patch.object(aifs_refit, "MIN_ROWS", 20)
        p.start()
        self.addCleanup(p.stop)
        self.store, self.live, self.out = self.tmp / "store", self.tmp / "live", self.tmp / "out"
        self.store.mkdir()
        self.live.mkdir()
        self.fetched, self.asked, self.lines = [], [], []

    def fetch_aifs(self, fail=None):
        def fetch(airports, cycle):
            self.fetched.append(cycle)
            if fail and cycle in fail:
                raise fail[cycle]
            return tlb.fake_values(cycle)
        return fetch

    def fetch_obs(self, station, d1, d2):
        self.asked.append((STATION[station], d1, d2))
        return tlb.fake_obs(station, d1, d2)

    def go(self, now=DAY1, fail=None, previous=None, obs=None, out=None, month=MONTH, **kw):
        return monthly.run(month, self.base, self.store, self.live, previous, out or self.out, now=now,
                           fetch_aifs=self.fetch_aifs(fail), fetch_obs=obs or self.fetch_obs, icaos=TWO,
                           expected_base=self.base_sha, commit="deadbeef", log=self.lines.append, **kw)

    def inputs(self):
        return monthly.read_tar(self.out / monthly.INPUTS_TAR)

    def cycles(self):
        return monthly.csv_rows(self.inputs()["cycles.csv"], monthly.CYCLE_COLUMNS, "cycles.csv")


class Sources(World):
    def test_a_fetched_cycle_has_the_live_tools_own_file_form(self):
        """The same values through blend.issue_cycle and through the store give the same bytes."""
        c = AFTER[0]
        with mock.patch.object(blend.dailymax, "days_inside", lambda *a: []):
            log = [{"airport": a.icao, "lead": n, "corrected": 10.0, "raw_gfs": 9.0, "gfs_version": "v16"}
                   for a in AIRPORTS for n in range(3, 49)]
            from mlwx import state
            blend.issue_cycle(self.tmp / "issued", state.State("blend"), c, AIRPORTS, log,
                              aifs.build_rows(AIRPORTS, tlb.fake_values(c)), tlb.FakeMonth(), None, 7 * DAY, c, "x")
        write_cycle(self.store, c)
        self.assertEqual(blend.aifs_path(self.tmp / "issued", c).read_bytes(), blend.aifs_path(self.store, c).read_bytes())

    def test_live_first_then_the_store_then_a_fetch_written_to_the_store_once(self):
        a, b, both = AFTER[0], AFTER[1], AFTER[2]
        write_cycle(self.live, a)
        write_cycle(self.store, b)
        write_cycle(self.live, both, seed=1)
        write_cycle(self.store, both, seed=2)                    # the store's differs, so the order shows
        before = blend.aifs_path(self.store, both).read_bytes()
        self.assertEqual(self.go(), monthly.WRITTEN)
        self.assertEqual(self.fetched, AFTER[3:])
        got = {r["cycle_utc"]: r for r in self.cycles()}
        self.assertEqual([got[tables.iso(c)]["source"] for c in AFTER], ["live", "store", "live"] + ["fetched"] * 4)
        self.assertEqual(got[tables.iso(both)]["sha256"], tables.sha256_file(blend.aifs_path(self.live, both)))
        self.assertEqual(blend.aifs_path(self.store, both).read_bytes(), before)
        self.assertFalse(blend.aifs_path(self.store, a).exists())
        for c in AFTER[3:]:                                      # the store now has them: a second run fetches nothing
            self.assertTrue(blend.aifs_path(self.store, c).exists())
        self.fetched.clear()
        self.assertEqual(self.go(out=self.tmp / "again"), monthly.WRITTEN)
        self.assertEqual(self.fetched, [])
        self.assertEqual((self.tmp / "again" / monthly.MODELS_TAR).read_bytes(), (self.out / monthly.MODELS_TAR).read_bytes())
        self.assertFalse(any(p.is_file() for p in self.live.rglob("*") if "aifs_" not in p.name))

    def test_day_1_fails_and_keeps_what_was_fetched(self):
        for error in (gfs.FetchError("HTTP 404"), gfs.GuardStop("AIFS grid not known")):
            with self.subTest(error=error), self.assertRaises(monthly.Missing):
                self.go(now=DAY1, fail={AFTER[1]: error})
            self.assertFalse(self.out.exists())
            self.assertEqual([blend.aifs_path(self.store, c).exists() for c in AFTER], [c != AFTER[1] for c in AFTER])
        self.assertEqual(self.asked, [])

    def test_from_day_2_it_goes_on_without_and_lists_it(self):
        for k, (now, error, why) in enumerate((
                (DAY2, gfs.FetchError("HTTP 404"), "fetch problem: HTTP 404"),
                (dt.datetime(2026, 9, 2), gfs.GuardStop("AIFS grid not known"), "guard stop: AIFS grid not known"),
                (dt.datetime(2026, 11, 1, 1, 25), gfs.FetchError("HTTP 404"), "fetch problem: HTTP 404"))):    # a past month
            self.out = self.tmp / f"out{k}"
            self.assertEqual(self.go(now=now, fail={AFTER[1]: error}), monthly.WRITTEN_WITH_GAPS)
            row = self.cycles()[1]
            self.assertEqual(row, {"cycle_utc": tables.iso(AFTER[1]), "source": "missing", "file": "", "sha256": "", "reason": why})
            notes = (self.out / monthly.NOTES).read_text()
            self.assertIn(f"Missing, so not used and not filled: 1.\n  - {tables.iso(AFTER[1])}: {why}", notes)
            self.assertFalse(blend.aifs_path(self.store, AFTER[1]).exists())
            self.assertTrue(monthly.reproduce(self.out, self.base, self.base_sha, log=self.lines.append))

    def test_a_wrong_file_is_an_error_not_a_gap(self):
        edits = {"an airport missing": lambda r: r[8:], "a lead missing": lambda r: r[1:], "a row twice": lambda r: r + r[:1],
                 "another cycle": lambda r: [[x[0], "2026-08-30T12:00Z"] + x[2:] for x in r],
                 "another valid time": lambda r: [x[:3] + ["2026-08-30T12:00Z"] + x[4:] for x in r],
                 "an empty input": lambda r: [r[0][:4] + [""] + r[0][5:]] + r[1:]}
        for k, (name, edit) in enumerate(edits.items()):
            for where in ("live", "store"):
                root = self.tmp / f"{where}{k}"
                write_cycle(root, AFTER[0], edit=edit)
                self.live, self.store = (root, self.tmp / "s") if where == "live" else (self.tmp / "l", root)
                with self.subTest(name, where=where), self.assertRaises(ValueError):
                    self.go(now=DAY2)
        self.live, self.store = self.tmp / "l2", self.tmp / "s2"
        prediction_log.write_once(blend.aifs_path(self.live, AFTER[0]), aifs.ROW_COLUMNS[:-1], [])
        with self.assertRaises(ValueError):
            self.go(now=DAY2)
        self.assertFalse(self.out.exists())


class Rules(World):
    def test_observations_are_asked_for_once_per_airport_and_kept_unchanged(self):
        self.go()
        self.assertEqual(self.asked, [(i, dt.date(2026, 7, 31), dt.date(2026, 9, 1)) for i in TWO])
        inputs = self.inputs()
        rows = monthly.csv_rows(inputs["requests.csv"], monthly.REQUEST_COLUMNS, "requests.csv")
        self.assertEqual([r["airport"] for r in rows], list(TWO))
        for r in rows:
            want = tlb.fake_obs(r["station"], dt.date(2026, 7, 31), dt.date(2026, 9, 1)).encode()
            self.assertEqual((inputs[r["file"]], r["sha256"]), (want, tables.sha256_bytes(want)))

    def test_observations_that_cannot_be_fetched_always_fail(self):
        def broken(*a):
            raise observations.ObsFetchError("HTTP 503")
        for now in (DAY1, DAY2):
            for obs in (broken, lambda *a: "<html>busy</html>", lambda *a: ""):
                with self.subTest(now=now), self.assertRaises(monthly.Missing):
                    self.go(now=now, obs=obs)
                self.assertFalse(self.out.exists())

    def test_the_pairing_changes_on_1_august(self):
        """Before: the base's value, whatever IEM says now. From then on: IEM's, and a report time that is there twice with
        different values is ignored (D140.7)."""
        a = next(x for x in AIRPORTS if x.icao == "EGLC")
        edge, later = dt.datetime(2026, 7, 31, 18), dt.datetime(2026, 8, 1, 0)
        text = live.obs_text(a.station, [(edge, 1.0), (later, 2.0), (later, 3.0), (later + dt.timedelta(minutes=10), 4.0)])
        rows = {"EGLC": [(edge - 6 * HOUR, 6, [0.0] * 9), (later - 6 * HOUR, 6, [0.0] * 9), (later, 6, [0.0] * 9)]}
        data = monthly.assemble(MONTH, rows, {"EGLC": {edge: 9.0}}, {}, {"EGLC": text}, [a])
        self.assertEqual(data["EGLC"][1], {edge: 9.0, later: 4.0, later + 6 * HOUR: None})

    def test_no_row_valid_on_or_after_the_months_first_day_is_used(self):
        seen = []
        real = aifs_refit.fit_airport
        with mock.patch.object(aifs_refit, "fit_airport", side_effect=lambda i, cells, m: seen.append(cells) or real(i, cells, m)), \
                mock.patch.object(aifs_refit, "training_cells", side_effect=aifs_refit.training_cells) as tc:
            self.go()
        start = dt.datetime(2026, 9, 1)
        for call, cells in zip(tc.call_args_list, seen):
            rows, observed, _ = call.args
            self.assertTrue(all(v < start for v, o in observed.items() if v >= monthly.LIVE_PAIRING_FROM))
            want = sum(c + n * HOUR < start and observed.get(c + n * HOUR) is not None for c, n, _ in rows)
            self.assertEqual(sum(map(len, cells.values())), want)
            self.assertTrue(any(c + n * HOUR >= start for c, n, _ in rows))
        self.assertEqual(monthly.cycles_after(BASE_LAST, MONTH), AFTER)
        self.assertEqual(monthly.cycles_after(dt.datetime(2026, 12, 31, 18), "2027-01"), [])
        self.assertEqual(monthly.cycles_after(dt.datetime(2026, 12, 31, 18), "2027-02")[-1], dt.datetime(2027, 1, 31, 12))

    def test_fewer_rows_than_the_month_before_publishes_nothing(self):
        prev = self.tmp / "previous"
        aug = self.tmp / "aug"
        self.assertEqual(self.go(now=dt.datetime(2026, 8, 1, 1), month="2026-08", out=aug), monthly.WRITTEN)
        self.assertEqual(self.asked, [])                          # every row of a refit at 1 August is in the base
        for name, body in monthly.read_tar(aug / monthly.MODELS_TAR).items():
            (prev / name).parent.mkdir(parents=True, exist_ok=True)
            (prev / name).write_bytes(body)
        self.assertEqual(self.go(previous=prev), monthly.WRITTEN)
        self.assertTrue(any("none of its 64 cells has fewer rows now" in x for x in self.lines))
        counts = monthly.read_counts((prev / "2026-08" / "counts.csv").read_bytes())
        k = ("EHAM", 12, 24)
        now = monthly.read_counts(monthly.read_tar(self.out / monthly.MODELS_TAR)["2026-09/counts.csv"])
        for n, fails in ((now[k], False), (now[k] + 1, True)):
            text = (prev / "2026-08" / "counts.csv").read_text()
            text = re.sub(r"EHAM,12,24,\d+,", f"EHAM,12,24,{n},", text)
            (prev / "2026-08" / "counts.csv").write_text(text)
            files = {p.name: p.read_bytes() for p in (prev / "2026-08").iterdir() if p.name != "manifest.txt"}
            write_files(prev / "2026-08", files)
            out = self.tmp / f"n{n}"
            if fails:
                with self.assertRaises(monthly.FewerRows):
                    self.go(previous=prev, out=out)
                self.assertFalse(out.exists())
            else:
                self.assertEqual(self.go(previous=prev, out=out), monthly.WRITTEN)
        self.assertLess(counts[k], now[k])

    def test_the_base_is_checked_and_a_month_not_begun_is_refused(self):
        copy = self.tmp / "base"
        shutil.copytree(self.base, copy)
        with self.assertRaises(ValueError):
            monthly.Base(copy)                                    # not the recorded manifest
        (copy / monthly.OBS_FILE).write_bytes(b"x")
        with self.assertRaises(ValueError):
            monthly.Base(copy, self.base_sha)
        with self.assertRaises(ValueError):
            self.go(now=dt.datetime(2026, 8, 31, 23, 59))
        self.go()
        with self.assertRaises(FileExistsError):
            self.go()

    def test_the_notes_and_the_output_hold_no_observation_and_no_error(self):
        self.go()
        notes = (self.out / monthly.NOTES).read_text()
        for word in ("2026-09", "deadbeef", self.base_sha, "Airports fitted: 2", "Smallest cell: ", "Missing, so not used"):
            self.assertIn(word, notes)
        text = ("\n".join(self.lines)).lower()
        for word in ("mae", "bias", "obs_c", "mean error"):
            self.assertNotIn(word, text)

    def test_exit_codes(self):
        args = ["--run", "--month", MONTH, "--base", "b", "--store", "s", "--live", "l", "--previous", "none", "--out", "o"]
        for effect, code in ((lambda *a, **k: 0, 0), (lambda *a, **k: 4, 4), (monthly.Missing("x"), 2), (monthly.FewerRows("x"), 3)):
            with mock.patch.object(monthly, "run", side_effect=effect), mock.patch("sys.stdout", io.StringIO()), \
                    mock.patch.object(observations, "USER_AGENT", "x"):
                self.assertEqual(monthly.main(args), code)
                self.assertEqual(observations.USER_AGENT, "python-urllib")


class Check(World):
    def test_check_cycle(self):
        base = self.tmp / "base49"
        c = AFTER[0]
        rows = aifs.build_rows(AIRPORTS, tlb.fake_values(c))
        files = {monthly.rows_file(a.icao): tables.table_bytes([",".join(aifs.ROW_COLUMNS)] + [
            ",".join(monthly.row_values(r, c)) for _, r in sorted(rows[a.icao].items())]) for a in AIRPORTS}
        sha = write_files(base, files)
        ask = lambda f: monthly.check_cycle(c, base, f, sha, self.lines.append)  # noqa: E731
        self.assertTrue(ask(self.fetch_aifs()))
        self.assertIn("equal in every column 392", self.lines[-2])
        self.assertFalse(ask(lambda a, x: tlb.fake_values(x, seed=2)))

        def other_process(a, x):
            cv = tlb.fake_values(x)
            cv.process[(6, "2t")] = "9"
            return cv
        self.assertFalse(ask(other_process))
        self.assertIn("equal in every column 343", self.lines[-2])       # lead 6 at 49 airports


class Reproduce(World):
    def setUp(self):
        super().setUp()
        self.go()

    def rewrite(self, name, change):
        files = monthly.read_tar(self.out / name)
        change(files)
        (self.out / name).write_bytes(monthly.tar_bytes(files))

    def again(self):
        return monthly.reproduce(self.out, self.base, self.base_sha, log=self.lines.append)

    def test_pass_and_gzips_own_bytes_do_not_matter(self):
        self.assertTrue(self.again())

        def repack(files):
            n = f"{MONTH}/aifs_EGLC_00z.json.gz"
            files[n] = gzip.compress(gzip.decompress(files[n]), compresslevel=1, mtime=0)
            text = baseline.manifest_text({k.split("/")[1]: tables.sha256_bytes(v) for k, v in files.items() if "manifest" not in k})
            files[f"{MONTH}/manifest.txt"] = text.encode()
        self.rewrite(monthly.MODELS_TAR, repack)
        self.assertTrue(self.again())

    def test_a_changed_input_fails(self):
        """One observation reply changed, its recorded SHA-256 with it or not; and one AIFS row."""
        for fix_sha in (False, True):
            def change(files):
                text = files["iem/EGLC.csv"].decode().replace("2026-08-20 ", "2026-08-21 ")
                old, new = tables.sha256_bytes(files["iem/EGLC.csv"]), tables.sha256_bytes(text.encode())
                files["iem/EGLC.csv"] = text.encode()
                if fix_sha:
                    files["requests.csv"] = files["requests.csv"].replace(old.encode(), new.encode())
            self.rewrite(monthly.INPUTS_TAR, change)
            with self.subTest(fix_sha=fix_sha):
                self.assertFalse(self.again())
        self.assertFalse(any("not the bytes the refit used" in x for x in self.lines[-6:]))

    def test_a_changed_cycle_file_fails(self):
        def change(files):
            n = next(k for k in files if k.startswith("aifs/"))
            files[n] = files[n].replace(b",v2,", b",v3,", 1)
        self.rewrite(monthly.INPUTS_TAR, change)
        self.assertFalse(self.again())

    def test_a_changed_model_fails(self):
        def change(files):
            n = f"{MONTH}/aifs_EHAM_12z.json.gz"
            body = json.loads(gzip.decompress(files[n]))
            body["models"]["6"] = body["models"]["12"]
            files[n] = gzip.compress(json.dumps(body, sort_keys=True, separators=(",", ":")).encode(), mtime=0)
            text = baseline.manifest_text({k.split("/")[1]: tables.sha256_bytes(v) for k, v in files.items() if "manifest" not in k})
            files[f"{MONTH}/manifest.txt"] = text.encode()           # its own manifest agrees: only the refit can tell
        self.rewrite(monthly.MODELS_TAR, change)
        self.assertFalse(self.again())
        self.assertTrue(any("aifs_EHAM_12z.json.gz differs" in x for x in self.lines))


class TheBase(unittest.TestCase):
    def test_the_manifest_constant_is_the_records(self):
        """D98.2: the constant against the committed meta file, and the committed csv against the meta file."""
        meta = META.read_text()
        self.assertIn(f"manifest.txt sha256 {monthly.BASE_MANIFEST_SHA256}\n", meta)
        self.assertIn(f"session144_aifs_base.csv sha256 {tables.sha256_file(str(META)[:-len('.meta.txt')])}\n", meta)
        with open(str(META)[:-len(".meta.txt")], newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([r["airport"] for r in rows], [a.icao for a in AIRPORTS] + ["all"])
        self.assertEqual({(r["rows"], r["first_cycle"], r["last_cycle"]) for r in rows[:-1]},
                         {("21568", "2025-02-26T00:00Z", "2026-12-31T18:00Z")})
        text = baseline.manifest_text({r["file"]: r["sha256"] for r in rows})
        self.assertEqual(baseline.manifest_sha256(text), monthly.BASE_MANIFEST_SHA256)


# ------------------------------------------------------------------ the workflow

def steps(t):
    out, name = {}, None
    for ln in t.splitlines():
        m = re.match(r"^      - name: (.+)$", ln)
        if m:
            name = m.group(1)
            out[name] = []
        elif name is not None:
            out[name].append(ln)
    return out


def script(t, name):
    body = steps(t)[name]
    return textwrap.dedent("\n".join(body[body.index("        run: |") + 1:])) + "\n"


def bash(cwd, text, **env):
    """As GitHub's default bash shell runs a step."""
    (Path(cwd) / "step.sh").write_text(text)
    return subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "step.sh"], cwd=cwd, capture_output=True,
                          text=True, env={**os.environ, **env})


FIRST = "Stop if this month's models are already published"
DOWNLOAD = "Download the base tables and the month before's models"
COMMIT = "Commit and push the cycles fetched"
PUBLISH = "Publish the models, their inputs and the notes"
LAST = "Fail the job unless the refit's exit code was 0"
GO = "steps.decide.outputs.go == 'true'"


class Workflow(unittest.TestCase):
    def setUp(self):
        self.t, self.s = WORKFLOW.read_text(), steps(WORKFLOW.read_text())
        self.tmp = Path(tempfile.mkdtemp(prefix="test_refit_yml_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_schedule_inputs_and_settings(self):
        self.assertEqual(re.findall(r'cron: "([^"]+)"', self.t), ["25 1,7,13,19 1-3 * *"])
        self.assertIn('        default: "2026123100"', self.t)
        self.assertIn('  MLWX_COMMIT: "SET-AT-DEPLOY"     # the 40-character commit of MLwx, set at each deploy', self.t.splitlines())
        self.assertIn("  cancel-in-progress: false", self.t)
        self.assertEqual(re.findall(r"^    permissions:\n((?:      .+\n)+)", self.t, re.M),
                         ["      contents: write        # push the store, make the Release\n"])
        self.assertNotIn("\t", self.t)

    def test_the_actions_and_python_are_live_ymls(self):
        import test_live_template as tl
        uses = re.findall(r"uses: (actions/[\w-]+)@(\S+)", self.t)
        self.assertEqual({a for a, _ in uses}, {"actions/checkout", "actions/setup-python"})
        for a, major in uses:
            self.assertEqual(major, tl.ACTION_MAJORS[a])
        self.assertEqual(re.findall(r'python-version: "([^"]+)"', self.t), [tl.PYTHON_VERSION])
        pins = [[ln for ln in (ROOT / "deploy" / r / "requirements.txt").read_text().splitlines() if "==" in ln]
                for r in ("mlwx-live", "mlwx-models")]
        self.assertEqual(pins[0], pins[1])

    def test_no_secret_and_nothing_is_overwritten_or_deleted(self):
        self.assertNotIn("secrets.", self.t)
        self.assertIn("      GH_TOKEN: ${{ github.token }}", self.t)
        for word in ("--clobber", "release delete", "release upload", "release edit", "--force"):
            self.assertNotIn(word, self.t)
        self.assertEqual(self.t.count("gh release create"), 1)

    def test_the_order_and_the_conditions(self):
        names = list(self.s)
        self.assertEqual((names[0], names[-1]), (FIRST, LAST))
        self.assertLess(names.index("Refit the month"), names.index(COMMIT))
        self.assertLess(names.index(COMMIT), names.index(PUBLISH))
        self.assertLess(names.index("Fetch one cycle the base holds and compare it"), names.index("Refit the month"))
        for n in names[1:]:
            cond = next(ln.strip() for ln in self.s[n] if ln.strip().startswith("if:"))
            self.assertTrue(cond.startswith(f"if: {GO}"), n)
        self.assertIn(f"        if: {GO} && (steps.refit.outputs.code == '0' || steps.refit.outputs.code == '4')", self.s[PUBLISH])
        self.assertIn(f"        if: {GO} && inputs.check_cycle != ''", self.s["Fetch one cycle the base holds and compare it"])
        live_step = "\n".join(self.s["Check out MLwx-live (the AIFS rows the live tool wrote)"])
        self.assertIn("fetch-depth: 1", live_step)
        self.assertEqual(self.t.count("persist-credentials: false"), 2)

    def fake_gh(self, releases):
        """A stand-in for gh: `release view` and `release download` on made-up Releases {tag: isDraft, or an error}."""
        (self.tmp / "bin").mkdir(exist_ok=True)
        lines = ["#!/bin/bash", 'echo "$@" >> "$GH_LOG"', 'case "$2 $3" in']
        for tag, state in releases.items():
            if state in ("true", "false"):
                lines.append(f'  "view {tag}") echo {state} ;;')
            else:
                lines.append(f'  "view {tag}") echo "{state}" >&2; exit 1 ;;')
        lines += ['  view*) echo "release not found" >&2; exit 1 ;;',
                  '  "download aifs-base-2026-12") cp "$FIX/aifs-base.tar" . ;;',
                  '  download*) cp "$FIX/aifs-models.tar" previous/ ;;', "esac"]
        (self.tmp / "bin" / "gh").write_text("\n".join(lines) + "\n")
        (self.tmp / "bin" / "gh").chmod(0o755)
        return {"PATH": f"{self.tmp / 'bin'}:{os.environ['PATH']}", "GH_LOG": str(self.tmp / "gh.log"),
                "GITHUB_OUTPUT": str(self.tmp / "output"), "GITHUB_REPOSITORY": "x/y", "FIX": str(self.tmp)}

    def test_the_first_step(self):
        now = f"{dt.datetime.now(dt.timezone.utc):%Y-%m}"
        for releases, month, code, want in (
                ({}, "", 0, f"go=true\nmonth={now}\n"), ({"aifs-models-2027-01": "false"}, "2027-01", 0, "go=false\nmonth=2027-01\n"),
                ({"aifs-models-2027-01": "false"}, "2027-02", 0, "go=true\nmonth=2027-02\n"),
                ({"aifs-models-2027-01": "true"}, "2027-01", 1, ""), ({"aifs-models-2027-01": "HTTP 502"}, "2027-01", 1, ""),
                ({}, "2027-13", 1, ""), ({}, "2027-01; ls", 1, "")):
            (self.tmp / "output").write_text("")
            with self.subTest(releases=releases, month=month):
                r = bash(self.tmp, script(self.t, FIRST), MONTH_INPUT=month, **self.fake_gh(releases))
                self.assertEqual((r.returncode, (self.tmp / "output").read_text()), (code, want), r.stdout + r.stderr)

    def test_the_download_step(self):
        """With a stand-in for its one GNU date call, which a Mac does not have."""
        (self.tmp / "fix").mkdir()
        (self.tmp / "fix/aifs-base.tar").write_bytes(monthly.tar_bytes({"manifest.txt": b"x", "rows/a": b"z"}))
        (self.tmp / "fix/aifs-models.tar").write_bytes(monthly.tar_bytes({"2026-12/manifest.txt": b"y"}))
        for state, code, there in (("false", 0, True), ("release not found", 0, False), ("HTTP 502", 1, False)):
            env = dict(self.fake_gh({"aifs-models-2026-12": state}), FIX=str(self.tmp / "fix"))
            (self.tmp / "bin" / "date").write_text('#!/bin/bash\n[ "$3" = "2027-01-01 -1 day" ] && echo 2026-12\n')
            (self.tmp / "bin" / "date").chmod(0o755)
            with self.subTest(state=state):
                shutil.rmtree(self.tmp / "previous", True)
                r = bash(self.tmp, script(self.t, DOWNLOAD), MONTH="2027-01", BASE_TAG="aifs-base-2026-12",
                         BASE_FILE="aifs-base.tar", **env)
                self.assertEqual(r.returncode, code, r.stdout + r.stderr)
                self.assertTrue((self.tmp / "base/manifest.txt").exists())
                self.assertEqual((self.tmp / "previous/2026-12/manifest.txt").exists(), there)

    def test_the_commit_step(self):
        """In a clone of a temporary bare repo: with new store files, and with none."""
        for new in (True, False):
            d = self.tmp / f"r{new}"
            d.mkdir()
            run = lambda cwd, *a: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()  # noqa: E731
            run(d, "init", "-q", "--bare", "-b", "main", "origin.git")
            run(d, "clone", "-q", str(d / "origin.git"), "work")
            w = d / "work"
            (w / ".gitignore").write_text((ROOT / "deploy/mlwx-models/.gitignore").read_text())
            run(w, "checkout", "-q", "-b", "main")
            run(w, "add", ".")
            run(w, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "seed")
            run(w, "push", "-q", "-u", "origin", "main")
            for folder in ("out", "base", "live", "mlwx", "previous"):
                (w / folder).mkdir()
                (w / folder / "x").write_text("x")
            if new:
                (w / "aifs/2027/01").mkdir(parents=True)
                (w / "aifs/2027/01/aifs_2027010100.csv").write_text("x\n")
                (w / "aifs/2027/01/aifs_2027010106.csv.partial").write_text("x\n")
            (d / "s").mkdir()
            r = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script(self.t, COMMIT)], cwd=w,
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            files = run(w, "ls-tree", "-r", "--name-only", "origin/main").splitlines()
            self.assertEqual(files, [".gitignore"] + (["aifs/2027/01/aifs_2027010100.csv"] if new else []))
            self.assertEqual(run(w, "status", "--porcelain"), "")

    def test_the_exit_code_step(self):
        for code, fails, word in (("0", False, "nothing missing"), ("2", True, "NOTHING was published"), ("3", True, "NOTHING"),
                                  ("4", True, "ARE published"), ("1", True, "failed"), ("", True, "failed")):
            with self.subTest(code=code):
                r = bash(self.tmp, script(self.t, LAST), CODE=code)
                self.assertEqual((r.returncode != 0, word in r.stdout), (fails, True), r.stdout)

    def test_the_placeholder_step(self):
        for value, fails in (("SET-AT-DEPLOY", True), ("a" * 40, False)):
            r = bash(self.tmp, script(self.t, "Stop if the placeholder is still there"), MLWX_COMMIT=value)
            self.assertEqual(r.returncode != 0, fails)

    def test_all_three_workflows_parse_as_yaml_if_a_parser_is_installed(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("no YAML parser installed; the workflows are checked by text")
        for path in WORKFLOWS:
            with self.subTest(path=path.name):
                doc = yaml.safe_load(path.read_text())
                on = doc["on"] if "on" in doc else doc[True]
                self.assertIn("workflow_dispatch", on)
                self.assertTrue(on["schedule"][0]["cron"])
                for job in doc["jobs"].values():
                    self.assertTrue(all("name" in s and ("run" in s) != ("uses" in s) for s in job["steps"]))


# ------------------------------------------------------------------ gates (a) and (b), by hand only

def gate():
    """(a) The base cut after the cycles of 2026-05-31, June's cycles as live files (odd days) and store files (even days)
    made from the pull's rows: 2026-07 at EGLC and EHAM must equal the refit from the whole base and the saved baselines.
    (b) --reproduce on its output."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import session144_aifs_base as s144
    t, base = time.time(), monthly.Base(s144.OUT)
    tmp = Path(tempfile.mkdtemp(prefix="gate_monthly_"))
    try:
        cut, june = dt.datetime(2026, 5, 31, 18), {}
        files = {monthly.OBS_FILE: (s144.OUT / monthly.OBS_FILE).read_bytes()}
        for a in AIRPORTS:
            with gzip.open(s144.OUT / monthly.rows_file(a.icao), "rt", newline="") as f:
                head, *lines = f.read().splitlines()
            keep = [head]
            for ln in lines:
                c = tables.parse_time(ln.split(",", 2)[1])
                if c <= cut:
                    keep.append(ln)
                elif c < dt.datetime(2026, 7, 1):
                    june.setdefault(c, []).append(ln.split(","))
            files[monthly.rows_file(a.icao)] = tables.table_bytes(keep)
        cut_sha = write_files(tmp / "base", files)
        for c, rows in june.items():
            prediction_log.write_once(blend.aifs_path(tmp / ("live" if c.day % 2 else "store"), c), aifs.ROW_COLUMNS, rows)

        def nothing(*a):
            raise RuntimeError("the gate must ask for nothing")
        code = monthly.run("2026-07", tmp / "base", tmp / "store", tmp / "live", None, tmp / "out", fetch_aifs=nothing,
                           fetch_obs=nothing, icaos=TWO, expected_base=cut_sha, commit="gate", log=lambda *_: None)
        got = monthly.read_tar(tmp / "out" / monthly.MODELS_TAR)
        rows, observed = base.rows(TWO), base.observed(TWO)
        aifs_refit.refit("2026-07", {i: (rows[i], observed[i]) for i in TWO}, tmp / "whole", log=lambda *_: None)
        whole = {f"2026-07/{p.name}": p.read_bytes() for p in (tmp / "whole/2026-07").iterdir()}
        sources = [r["source"] for r in monthly.csv_rows(monthly.read_tar(tmp / "out" / monthly.INPUTS_TAR)["cycles.csv"],
                                                         monthly.CYCLE_COLUMNS, "cycles.csv")]
        ok = code == 0 and got == whole and len(sources) == 119
        print(f"  (a) exit code {code}; cycles after the cut base {len(sources)}: live {sources.count('live')}, store "
              f"{sources.count('store')}; files equal to the refit from the whole base {sum(got.get(k) == v for k, v in whole.items())} "
              f"of {len(whole)}")
        for name, body in got.items():
            (tmp / "m" / name).parent.mkdir(parents=True, exist_ok=True)
            (tmp / "m" / name).write_bytes(body)
        models = aifs_refit.MonthModels(tmp / "m/2026-07")
        for i in TWO:
            n, same = s144.compare_baselines(models, i, rows[i], s144.saved_baselines(i, "2026-07"))
            ok &= n == same == 956
            print(f"  (a) {i}: saved baselines of 2026-07 {n}, equal {same}")
        print(f"GATE (a): {'PASS' if ok else 'FAIL'}")
        again = monthly.reproduce(tmp / "out", tmp / "base", cut_sha, log=lambda x: print("  (b) " + x))
        print(f"GATE (b): {'PASS' if again else 'FAIL'} ({time.time() - t:.0f} s)")
        return 0 if ok and again else 1
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    if "--gate" in sys.argv:
        sys.exit(gate())
    unittest.main()
