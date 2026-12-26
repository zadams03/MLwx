"""Session 139: checks of stage E's claim airports (DECISIONS D134.5). Offline: made-up tables, and the
committed eligibility and draw files. No forecast or observation value is read.

Run from the repo root: .venv/bin/python -m unittest discover -s tests
"""

import gzip
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import session139_stage_e_draw as d  # noqa: E402


class Counting(unittest.TestCase):
    def test_only_complete_rows_before_the_cutoff_count(self):
        rows = ["temp,cycle_hour,lead,valid_utc,complete_case",
                "x,0,3,2025-07-31T23:00Z,true",          # the last hour that counts
                "x,0,3,2025-08-01T00:00Z,true",          # at the cutoff: out
                "x,0,3,2025-07-31T22:00Z,false",
                "x,18,48,2024-01-01T00:00Z,true"]
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "table.csv.gz"
            with gzip.open(p, "wt") as f:
                f.write("\n".join(rows) + "\n")
            self.assertEqual(dict(d.count_table(p)), {(0, 3): 1, (18, 48): 1})

    def test_judge(self):
        full = {c: 1200 for c in d.CELLS}
        self.assertEqual(len(d.CELLS), 184)
        self.assertEqual(d.judge(90.0, 90.0, full), (True, True, ""))
        self.assertEqual(d.judge(90.0, 90.0, {**full, d.CELLS[5]: 1199})[:2], (True, False))
        self.assertEqual(d.judge(89.9, 95.0, full)[:2], (False, True))


class Draw(unittest.TestCase):
    def test_pool(self):
        airports, _ = d.pool()
        self.assertEqual(len(airports), 30)
        self.assertNotIn("LFPB", airports)

    def test_the_committed_draw(self):
        rows = d.d135.read_csv(d.ELIG)
        self.assertEqual([r["icao"] for r in rows], d.pool()[0])
        for r in rows:
            ok = min(float(r["pct_window"]), float(r["pct_year"])) >= 90 and int(r["smallest_cell_rows"]) >= 1200
            self.assertEqual(r["eligible"], str(int(ok)))
        again = d.d135.draw(rows, 20261226, lambda s: None)
        have = d.d135.read_csv(d.DRAW)
        self.assertEqual([(r["icao"], r["stratum"], r["how"]) for r in have], again)
        self.assertEqual([r["stratum"] for r in have],
                         ["Europe", "North America", "North America", "Asia", "Asia", "South"])

    def test_a_second_draw_stops(self):
        with self.assertRaisesRegex(SystemExit, "runs once"):
            d.run_draw()


if __name__ == "__main__":
    unittest.main()
