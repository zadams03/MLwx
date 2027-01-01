"""The frozen scripts' SHA-256 (DECISIONS D116.4; F163.4, register rows S02 to S04;
the two session 129 scripts added by D125.4, register row TE02; stage E's by D136.12; session 144's two by F189).
Offline; reads only the seventeen frozen scripts.

The scripts are never edited (D62.3(a), D70.6, D80.1); this test shows they
have not changed. Each value is held as a constant (D98.2), with where it is
recorded.

Run from the repo root: .venv/bin/python -m unittest discover -s tests
"""

import hashlib
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"

FROZEN_SHA256 = {
    # notes/session-83-output.txt l.160
    "session39_sealed_test.py":
        "375e4eb69bb06c006a97a4474abce0a6027670123093dc0df3cb5bc0c9da5fca",
    # D116.4: computed in session 122; one git commit (74e7077), unchanged since added
    "session48_reserved_year.py":
        "df36fa5af79b60911fb489e65f9d04c747241a1ab130ff2f1d5ce25edaf131e0",
    # D116.4: computed in session 122; one git commit (0e29835), unchanged since added
    "session60_combine_design.py":
        "0328d08063b618922ce99704f604ff8abdae0c812fab2dd09f02c8f53e66cc7b",
    # D70.2, F109, F118, F119
    "session62_reserved_confirm.py":
        "9f8af9afa754220ec525481b8640f6f4808f036bcabcfbecadac80331fdc80b4",
    # D70.6, F118, F119
    "session77_ksfo_looks.py":
        "e4ec113b0dcbc936550b382ffbcdd55d3049878c8b13d74cd83e867a6b3247c1",
    # notes/session-86-output.txt l.149
    "session86_forward_build.py":
        "da2ff50c8baa9a7bcbe1c5a6d4787d02e042de250143d3b067d10fcd27594125",
    # F129.7
    "session87_forward_competitors.py":
        "8f176562954b5b43bdf110bc292f5b04d6d728d2295df9a178d5a5ff5b23d55c",
    # F129.7
    "session87_forward_score.py":
        "5a6f32c505a5c0a39577a05f2ac82bfac31994f600fe6edbba3f1e936171de6a",
    # F172.2; frozen from commit 3bf156f (D123.2, D124.1, D125.4)
    "session129_live_score.py":
        "0c12c621e8f48d2e218c444967030becec1d0136a377fad5ee306eb7aa30bf80",
    # F172.7 (D123.5, D125.4)
    "session129_stageb_gate.py":
        "9b9d636fa4b7321f6936e1a27febe26abdf5b4cd5576f544b3c483c454801f94",
    # D132.9(e): stage D's look on AIFS; --look runs in session 138 only if the script equals this value
    "session137_aifs_look.py":
        "8d19aa89c4645f2f526581bc8b67b183a8910784c3d7759b3c1358f9b78906c8",
    # F183: the range test's scoring script (D129.9), taken after its gate passed in session 139
    "session139_range_score.py":
        "e87392b0bcadb6de1ad04d396aae248289f352c5e1ed1624a268181eaffeacc3",
    # D136.12(e): stage E's core and its look; --build-claim and --look run in session 141 only if both equal these
    "session140_stage_e.py":
        "51f0a6c50e1f4bd2abcfdf77a44d98462c3992a6cebc4a183ce69b3d997b57dc",
    "session140_stage_e_look.py":
        "e4a55819aeef36f8a931bb0a85fea6afdf37e220177da371d755f60f5f7ba1ce",
    # D136.12(d): the independent checker of stage E's look, frozen after its rehearsal agreed
    "session140_independent_check.py":
        "a387db9e8a548aa8dafe1f22e5d7e3b4185e619433f641ff36ff2f53b1ea3565",
    # F189: the live blend test's scoring script (D139.11, D140.10), taken after its gate passed and the
    # independent check agreed in session 144
    "session144_blend_score.py":
        "de5f31f9390fcd976a187bceff44ce5029fe471af23df8c5c1ec74166042f91b",
    # F189: that check (D133.7(e)), written from the rules' text without sight of the scoring script
    "session144_independent_check.py":
        "6f1e661f95eb03dcdea3a728e3bff7d9682cfbc2213122d24302da38221f8f03",
}


class FrozenScripts(unittest.TestCase):
    """Each frozen script's SHA-256 equals its recorded value."""

    def test_seventeen_frozen_scripts(self):
        self.assertEqual(len(FROZEN_SHA256), 17)

    def test_sha256_unchanged(self):
        for name, want in FROZEN_SHA256.items():
            with self.subTest(script=name):
                have = hashlib.sha256((SCRIPTS / name).read_bytes()).hexdigest()
                self.assertEqual(have, want)


if __name__ == "__main__":
    unittest.main()
