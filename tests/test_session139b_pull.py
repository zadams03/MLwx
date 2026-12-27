"""Session 139b: checks of the faster second AIFS pull (DECISIONS D135). Offline, with a made-up fetcher and
made-up plans and messages; the first pull's folder is not opened.

Run from the repo root: .venv/bin/python -m unittest discover -s tests
"""

import contextlib
import hashlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import session139b_aifs_pull as m  # noqa: E402

p135, p139 = m.p135, m.p139
S = p135.s113()
FOLDER = "20250301/{hh}z/aifs-single/0p25/oper/"
CYCLES = ["2025-03-01T00:00Z", "2025-03-01T06:00Z"]
DAY = "2025-03-01"


def body(url, a):
    return f"{url.rsplit('/', 3)[-1]}@{a}".encode().ljust(100, b".")


def made_up():
    """(plan rows, manifest rows) of one day: two cycles, three messages each."""
    plans, man = [], []
    for c in CYCLES:
        url = S.ECMWF + FOLDER.format(hh=c[11:13]) + f"{c[11:13]}.grib2"
        for j, p in enumerate(("2t", "msl", "10u")):
            off = 100 * j
            base = {"cycle": c, "step": "6", "valid_utc": c, "param": p, "level": "sfc", "url": url}
            plans.append({**base, "chunk": DAY, "status": "planned", "reason": "", "offset": str(off),
                          "length": "100", "index_line": ""})
            sha = hashlib.sha256(body(url, off)).hexdigest()
            man.append({**base, "byte_range": f"{off}-{off + 99}", "sha256": sha})
    return plans, man


class Reply:
    def __init__(self, status, content=b""):
        self.status_code, self.content = status, content


class Net:
    """Both hosts. `google` and `aws` say what each does for an address: 'ok', 'missing', 'fail', 'bad'."""

    def __init__(self, google=lambda u, a: "ok", aws=lambda u, a: "ok"):
        self.google, self.aws, self.asked = google, aws, []

    def get(self, url, params=None, headers=None, timeout=None, allow_redirects=True):
        a, b = (int(x) for x in headers["Range"][len("bytes="):].split("-"))
        host = "google" if url.startswith(m.GOOGLE) else "aws" if url.startswith(S.ECMWF) else None
        assert host, f"a third host: {url}"
        self.asked.append((host, url, a))
        how = getattr(self, host)(url, a)
        if how == "ok":
            return Reply(206, body(url, a))
        if how == "bad":
            return Reply(206, b"x" * (b - a + 1))
        return Reply(404) if how == "missing" else Reply(503)


def fake_do_message(row, airports, rows91, outdir):
    """The made-up fetcher: the bytes come through session 113's `get` (replaced), as fetch_message does."""
    off, ln = int(row["offset"]), int(row["length"])
    try:
        r = S.get(row["url"], byte_range=(off, off + ln - 1))
    except S.Missing as e:
        return [], [], [[row["cycle"], 6, row["valid_utc"], row["param"], row["level"], "*", "no file", str(e)]]
    digest = hashlib.sha256(r.content).hexdigest()
    base = [row["cycle"], 6, row["valid_utc"], row["param"], row["level"]]
    man = [digest[:16]] + base + [row["url"], f"{off}-{off + ln - 1}", ln, digest, "s", "n", "K", "sfc", 0, "6",
                                  2, "aifs_x", p135.now_utc()]
    vals = [[a] + base + [repr(off + 0.1 + k) for k in range(4)] + ["K", digest[:16]] for a in airports]
    return vals, [man], []


class Case(unittest.TestCase):
    def setUp(self):
        plans, man = made_up()
        first = ({DAY: plans}, {p139.key(r): r for r in man})
        for p in (mock.patch.object(p139, "first_pull", lambda: first),
                  mock.patch.object(p135, "do_message", fake_do_message),
                  mock.patch.object(m.time, "sleep", lambda s: None),
                  mock.patch.object(p135.time, "sleep", lambda s: None),
                  mock.patch.object(S.time, "sleep", lambda s: None)):
            p.start()
            self.addCleanup(p.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.url0, self.url6 = plans[0]["url"], plans[3]["url"]
        self.cycles = [c for c in p135.all_cycles() if p135.iso(c) in CYCLES]

    def pull(self, net, out="a", workers=1):
        said = io.StringIO()
        with mock.patch.object(S, "http", lambda: net), contextlib.redirect_stdout(said):
            try:
                m.pull({DAY: self.cycles}, self.tmp / out, workers)
                ok = True
            except SystemExit:
                ok = False
        return ok, said.getvalue()

    def files(self, out):
        """Every finished file of the day, without the manifest's pulled_utc."""
        got = {}
        for f in sorted((self.tmp / out / DAY).glob("*.csv.gz")):
            got[f.name] = [[(k, v) for k, v in r.items() if k != "pulled_utc"] for r in p135.read_gz(f)]
        return got

    def sources(self, out="a"):
        return [r["source"] for r in p135.read_gz(self.tmp / out / DAY / m.SOURCES)]


class Sources(Case):
    def test_google_is_asked_first(self):
        net = Net()
        ok, said = self.pull(net)
        self.assertTrue(ok)
        self.assertEqual({h for h, _, _ in net.asked}, {"google"})
        self.assertEqual(net.asked[0][1], m.GOOGLE + self.url0[len(S.ECMWF):])
        self.assertEqual(self.sources(), ["google"] * 6)
        self.assertIn("failed chunks none", said)
        self.assertIn("google 6, aws 0", said)
        d = self.tmp / "a" / DAY
        self.assertFalse((d / m.SAVED).exists())
        self.assertEqual(len(p135.read_gz(d / "aifs_EGLC.csv.gz")), 6)
        self.assertEqual({r["url"] for r in p135.read_gz(d / "manifest.csv.gz")}, {self.url0, self.url6})
        self.assertIn("with sources.csv.gz 1", (self.tmp / "a" / "meta.txt").read_text())

    def test_missing_and_two_failures_go_to_aws(self):
        for how, tries in (("missing", 1), ("fail", 2)):
            net = Net(google=lambda u, a, how=how: how)
            self.assertTrue(self.pull(net, how)[0])
            self.assertEqual([h for h, _, a in net.asked[:tries + 1]], ["google"] * tries + ["aws"])
            self.assertEqual(self.sources(how), ["aws"] * 6)

    def test_different_bytes_from_google_go_to_aws(self):
        net = Net(google=lambda u, a: "bad" if a == 100 else "ok")
        self.assertTrue(self.pull(net)[0])
        self.assertEqual(self.sources(), ["google", "aws", "google"] * 2)

    def test_different_bytes_from_both_fail_the_day(self):
        bad = lambda u, a: "bad" if (u.endswith("00.grib2") and a == 100) else "ok"  # noqa: E731
        ok, said = self.pull(Net(google=bad, aws=bad))
        self.assertFalse(ok)
        self.assertIn("AWS's bytes are not the first pull's", said)
        d = self.tmp / "a" / DAY
        self.assertFalse((d / "done.txt").exists())
        lines = (d / m.SAVED).read_text().splitlines()
        self.assertEqual(len(lines), 5)
        self.assertFalse(any('"2025-03-01T00:00Z", "6", "msl"' in x.split('"vals"')[0] for x in lines))

    def test_missing_at_both_is_not_recorded_as_a_gap(self):
        gone = lambda u, a: "missing"  # noqa: E731
        self.assertFalse(self.pull(Net(google=gone, aws=gone))[0])
        self.assertFalse((self.tmp / "a" / DAY / "done.txt").exists())

    def test_no_address_outside_the_two_hosts_and_the_folder(self):
        shas = {("https://example.invalid/aifs-single/0p25/oper/a", "0-99"): "0"}
        net = Net()
        get = m.source_get(S, S.get, shas)
        with mock.patch.object(S, "http", lambda: net):
            for url in ("https://example.invalid/aifs-single/0p25/oper/a", S.ECMWF + "x/aifs-ens/0p25/oper/a",
                        S.ECMWF + "x/aifs-single/0p25/experimental/oper/a", self.url0 + "x"):
                with self.assertRaises(p135.GuardError):
                    get(url, byte_range=(0, 99))
        self.assertEqual(net.asked, [])


class Resume(Case):
    def stopped(self, out):
        """A first run in which the last two messages fail at both sources."""
        late = lambda u, a: "fail" if (u.endswith("06.grib2") and a >= 100) else "ok"  # noqa: E731
        self.assertFalse(self.pull(Net(google=late, aws=late), out)[0])

    def test_only_the_missing_are_fetched_and_the_files_are_equal(self):
        self.assertTrue(self.pull(Net(), "whole")[0])
        self.stopped("a")
        net = Net()
        self.assertTrue(self.pull(net)[0])
        self.assertEqual([(u[-8:], a) for _, u, a in net.asked], [("06.grib2", 100), ("06.grib2", 200)])
        self.assertEqual(self.files("a"), self.files("whole"))

    def test_a_cut_off_last_line_is_fetched_again(self):
        self.assertTrue(self.pull(Net(), "whole")[0])
        self.stopped("a")
        p = self.tmp / "a" / DAY / m.SAVED
        data = p.read_bytes()
        p.write_bytes(data[:-20])
        net = Net()
        self.assertTrue(self.pull(net)[0])
        self.assertEqual(len(net.asked), 3)
        self.assertEqual(self.files("a"), self.files("whole"))

    def test_a_line_added_after_a_cut_off_one_is_whole(self):
        self.stopped("a")
        p = self.tmp / "a" / DAY / m.SAVED
        p.write_bytes(p.read_bytes()[:-20])
        plans, man = made_up()
        shas = {(r["url"], r["byte_range"]): r["sha256"] for r in man}
        self.assertEqual(len(m.load_saved(p, plans, shas)), 3)
        self.assertTrue(p.read_bytes().endswith(b"\n"))

    def test_a_finished_day_of_session_139_is_skipped(self):
        d = self.tmp / "a" / DAY
        d.mkdir(parents=True)
        (d / "done.txt").write_text("made by session 139\n")
        net = Net()
        ok, said = self.pull(net)
        self.assertTrue(ok)
        self.assertEqual(net.asked, [])
        self.assertIn("done, skipped", said)
        self.assertEqual((d / "done.txt").read_text(), "made by session 139\n")
        self.assertIn("finished days 1, of them with sources.csv.gz 0", (self.tmp / "a" / "meta.txt").read_text())

    def test_an_unfinished_day_of_session_139_is_completed(self):
        d = self.tmp / "a" / DAY
        d.mkdir(parents=True)
        plans, _ = made_up()
        p135.write_gz(d / "plan.csv.gz", p135.PLAN_COLS, [[r[c] for c in p135.PLAN_COLS] for r in plans])
        before = (d / "plan.csv.gz").read_bytes()
        self.assertTrue(self.pull(Net())[0])
        self.assertEqual((d / "plan.csv.gz").read_bytes(), before)
        self.assertEqual(self.sources(), ["google"] * 6)

    def test_everything_replaced_is_put_back(self):
        before = (p135.run_chunk, p135.write_meta, p135.plan_chunk, S.get)
        self.pull(Net())
        self.assertEqual((p135.run_chunk, p135.write_meta, p135.plan_chunk, S.get), before)


if __name__ == "__main__":
    unittest.main()
