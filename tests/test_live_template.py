"""MLwx-live's workflow template (DECISIONS D117.5; session 123, Steps 4 and 5;
D125.3 and session 131, Step 4: the exit-code step, the pip cache, .gitignore;
D126.3 and session 131b, Step 4: the models from a private repo;
D140.8 and session 144, Step 7: the blend, its files and its monthly models).
Offline; reads deploy/mlwx-live/.github/workflows/live.yml as text (no YAML
parser is installed) and runs its skip step, its commit step, its exit-code
step, its empty-secret step and the steps that find and download the AIFS
models in temporary folders.

The action majors are held as constants (D98.2), each the first major whose
action.yml runs on Node.js 24, confirmed from its tag in session 123.

Run from the repo root: .venv/bin/python -m unittest discover -s tests
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

WORKFLOW = Path(__file__).resolve().parent.parent / "deploy/mlwx-live/.github/workflows/live.yml"

CRON = "15,40 * * * *"                  # D112.6(d)
PYTHON_VERSION = "3.12.15"              # D117.5(b); every run so far (F161.10(5), F163.8, session 123)
ACTION_MAJORS = {                       # D117.5(a); notes/session-123-output.txt, Step 4(a)
    "actions/checkout": "v5",
    "actions/setup-python": "v6",
    "actions/cache": "v5",
    "actions/cache/restore": "v5",       # parts of actions/cache, same tag (session 144)
    "actions/cache/save": "v5",
    "actions/configure-pages": "v6",
    "actions/upload-pages-artifact": "v5",   # pins upload-artifact v7.0.0 (node24); v4 pins v4.6.2 (node20)
    "actions/deploy-pages": "v5",
}
SKIP_IF = "if: steps.changes.outputs.commit == 'true'"
EXIT_STEP = "Fail the job unless the runner's exit code was 0 or 2"      # D125.3
MODELS_REPO = "zadams03/MLwx-models"                                      # D126.3
SECRET_STEP = "Stop if the secret MODELS_TOKEN is empty"                   # D126.3
CACHE_STEP = "Restore the models from the cache"
DOWNLOAD_STEP = "Download the models (one Release asset of the private repo)"
GITIGNORE = WORKFLOW.parent.parent.parent / ".gitignore"
GATED_STEPS = ["Commit the log and the tracker state", "Prepare the page", "Upload the page", "Publish the page"]
STATE = "state/tracker_gfs.json"
BLEND_STATE = "state/tracker_blend.json"
AIFS_STEPS = ["Find the newest two months of AIFS models", "Restore the AIFS models from the cache",
              "Download the AIFS models that are not there yet", "Save the AIFS models to the cache"]
STATE0 = {"version": 1, "model": "gfs", "last_cycle": "2026-10-27T06:00Z",
          "last_run": {"at": "2026-10-27T10:34:00Z", "status": "ok"}, "stops": [], "cells": {}}


def text():
    return WORKFLOW.read_text()


def steps(t):
    """{step name: its lines} for each '- name:' block under steps."""
    out, name = {}, None
    for ln in t.splitlines():
        m = re.match(r"^      - name: (.+)$", ln)
        if m:
            name = m.group(1)
            out[name] = []
        elif name is not None:
            out[name].append(ln)
    return out


def skip_script(t):
    """The Python of the step 'Decide whether anything besides last_run.at changed'."""
    body = "\n".join(steps(t)["Decide whether anything besides last_run.at changed"])
    m = re.search(r"python - <<'PY'\n(.*?)\n\s*PY\n", body, re.S)
    return textwrap.dedent(m.group(1))


def git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


class TestTemplateText(unittest.TestCase):
    def test_cron(self):
        self.assertEqual(re.findall(r'cron: "([^"]+)"', text()), [CRON])

    def test_python_version(self):
        self.assertEqual(re.findall(r'python-version: "([^"]+)"', text()), [PYTHON_VERSION])

    def test_action_majors(self):
        uses = re.findall(r"uses: (actions/[\w/-]+)@(\S+)", text())
        self.assertEqual({a for a, _ in uses}, set(ACTION_MAJORS))
        for action, major in uses:
            self.assertEqual(major, ACTION_MAJORS[action], action)

    def test_set_at_deploy_lines(self):
        t = text()
        self.assertIn('  MLWX_COMMIT: "SET-AT-DEPLOY"', t)
        self.assertIn('  MODELS_TAG: "SET-AT-DEPLOY"', t)

    def test_skip_condition_present(self):
        s = steps(text())
        self.assertIn("        id: changes", s["Decide whether anything besides last_run.at changed"])
        for name in GATED_STEPS:
            self.assertIn("        " + SKIP_IF, s[name], name)
        self.assertNotIn("        " + SKIP_IF, s[EXIT_STEP])

    def test_exit_code_step_is_last_and_reads_the_runner_code(self):
        """D125.3: after the commit step as before; it takes the code the runner step recorded."""
        s = steps(text())
        names = list(s)
        self.assertEqual(names[-1], EXIT_STEP)
        self.assertLess(names.index("Commit the log and the tracker state"), names.index(EXIT_STEP))
        self.assertIn("          CODE: ${{ steps.runner.outputs.code }}", s[EXIT_STEP])
        self.assertFalse(any(ln.strip().startswith("if:") for ln in s[EXIT_STEP]))
        self.assertIn('          echo "code=$?" >> "$GITHUB_OUTPUT"', s["Run the runner"])

    def test_pip_cache(self):
        """EF05: setup-python caches pip downloads keyed on requirements.txt; the version is unchanged."""
        body = steps(text())["Set up Python"]
        self.assertIn("          cache: pip", "\n".join(body))
        self.assertIn("          cache-dependency-path: requirements.txt", body)

    def test_set_at_deploy_lines_exact(self):
        """D126.4: the two SET-AT-DEPLOY lines are as before, comments included."""
        lines = text().splitlines()
        self.assertEqual([ln for ln in lines if "SET-AT-DEPLOY" in ln and ln.startswith("  M")], [
            '  MLWX_COMMIT: "SET-AT-DEPLOY"     # the 40-character commit of MLwx, set at each deploy',
            '  MODELS_TAG: "SET-AT-DEPLOY"      # the release tag of the models, set at each deploy',
        ])

    def test_models_from_the_private_repo(self):
        """D126.3: the GFS models come from MODELS_REPO with the secret MODELS_TOKEN, not this repo's token."""
        t = text()
        self.assertIn(f"  MODELS_REPO: {MODELS_REPO}", t)
        body = "\n".join(steps(t)[DOWNLOAD_STEP])
        self.assertIn("GH_TOKEN: ${{ secrets.MODELS_TOKEN }}", body)
        self.assertIn('--repo "$MODELS_REPO"', body)
        self.assertIn("if: steps.models.outputs.cache-hit != 'true'", body)
        for old in ("GITHUB_REPOSITORY", "github.token"):
            self.assertNotIn(old, body)
        self.assertNotIn("github.token", t)

    def test_cache_key_is_private(self):
        """D126.3: a new cache key, so the first run after the redeploy downloads by the private route."""
        body = steps(text())[CACHE_STEP]
        keys = [ln.strip() for ln in body if ln.strip().startswith("key:")]
        self.assertEqual(keys, ["key: gfs-models-private-${{ env.MODELS_TAG }}"])
        self.assertIn("private", keys[0])

    def test_secret_check_before_the_cache(self):
        """D126.3: the empty-secret check exists and comes before the cache restore and the download."""
        s = steps(text())
        names = list(s)
        self.assertIn(SECRET_STEP, names)
        self.assertLess(names.index(SECRET_STEP), names.index(CACHE_STEP))
        self.assertLess(names.index(CACHE_STEP), names.index(DOWNLOAD_STEP))
        self.assertIn("          MODELS_TOKEN: ${{ secrets.MODELS_TOKEN }}", s[SECRET_STEP])
        self.assertFalse(any(ln.strip().startswith("if:") for ln in s[SECRET_STEP]))

    def test_gitignore_has_partial_and_tmp(self):
        """WF07: a log or snapshot file's temporary name is never committed."""
        lines = GITIGNORE.read_text().splitlines()
        for pattern in ("*.partial", "*.tmp", "mlwx/", "models/", "site/", "aifs-models/"):
            self.assertIn(pattern, lines)


def exit_script(t):
    """The shell of the exit-code step (D125.3)."""
    body = steps(t)[EXIT_STEP]
    i = body.index("        run: |")
    return textwrap.dedent("\n".join(body[i + 1:])) + "\n"


class TestExitCodeStep(unittest.TestCase):
    """D125.3, TE04: the exit-code step from the YAML, run in a temporary git repo as GitHub's default
    bash shell runs it (bash --noprofile --norc -eo pipefail), with each runner exit code."""

    def run_step(self, code):
        with tempfile.TemporaryDirectory() as d:
            git(d, "init", "-q")
            script = Path(d) / "step.sh"
            script.write_text(exit_script(text()))
            return subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", str(script)], cwd=d,
                                  capture_output=True, text=True, env={**os.environ, "CODE": code})

    def test_only_0_and_2_pass(self):
        for code, fails in (("0", False), ("1", True), ("2", False), ("3", True), ("4", True), ("", True), ("137", True)):
            with self.subTest(code=code):
                r = self.run_step(code)
                self.assertEqual(r.returncode != 0, fails, r.stdout + r.stderr)
                self.assertIn(f"exit code {code}" if code in ("0", "2", "3", "4") else f"exit code '{code}'", r.stdout)


    def test_code_4_says_that_todays_curve_was_issued(self):
        self.assertIn("an unexpected error in the blend; today's curve was issued", self.run_step("4").stdout)


class TestSecretStep(unittest.TestCase):
    """D126.3: the empty-secret step from the YAML, run as GitHub's default bash shell runs it."""

    def run_step(self, token):
        body = steps(text())[SECRET_STEP]
        i = body.index("        run: |")
        script = textwrap.dedent("\n".join(body[i + 1:])) + "\n"
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "step.sh").write_text(script)
            return subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "step.sh"], cwd=d,
                                  capture_output=True, text=True,
                                  env={**os.environ, "MODELS_TOKEN": token, "MODELS_REPO": MODELS_REPO})

    def test_empty_fails_set_passes(self):
        r = self.run_step("")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("MODELS_TOKEN is empty or missing", r.stdout)
        self.assertIn(MODELS_REPO, r.stdout)
        self.assertEqual(self.run_step("github_pat_example").returncode, 0)


class TestSkipStep(unittest.TestCase):
    """The skip step on synthetic state files in a temporary git repo."""

    def decide(self, change):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "state").mkdir()
            (Path(d) / STATE).write_text(json.dumps(STATE0))
            git(d, "init", "-q")
            git(d, "add", ".")
            git(d, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "seed")
            state = json.loads(json.dumps(STATE0))
            change(d, state)
            (Path(d) / STATE).write_text(json.dumps(state))
            out = Path(d) / "github_output"
            subprocess.run([sys.executable, "-c", skip_script(text())], cwd=d, check=True, capture_output=True,
                           env={**os.environ, "GITHUB_OUTPUT": str(out)})
            return out.read_text().strip()

    def test_skips_on_last_run_at_only(self):
        def change(d, s):
            s["last_run"]["at"] = "2026-10-27T15:15:00Z"
        self.assertEqual(self.decide(change), "commit=false")

    def test_skips_when_nothing_changed(self):
        self.assertEqual(self.decide(lambda d, s: None), "commit=false")

    def test_commits_on_last_run_status(self):
        def change(d, s):
            s["last_run"] = {"at": "2026-10-27T15:15:00Z", "status": "waiting"}
        self.assertEqual(self.decide(change), "commit=true")

    def test_commits_on_added_stop(self):
        def change(d, s):
            s["last_run"]["at"] = "2026-10-27T15:15:00Z"
            s["stops"].append({"cycle": "2026-10-27T06:00Z", "reason": "test", "at": "2026-10-27T15:15:00Z"})
        self.assertEqual(self.decide(change), "commit=true")

    def test_commits_on_new_log_file(self):
        def change(d, s):
            s["last_run"]["at"] = "2026-10-27T15:15:00Z"
            (Path(d) / "log").mkdir()
            (Path(d) / "log/gfs_2026102706.csv").write_text("a,b\n")
        self.assertEqual(self.decide(change), "commit=true")

    def test_every_combination_of_the_two_state_files(self):
        """D140.8: nothing is committed only if each file is as it was, or differs in last_run.at alone."""
        later = {"at": "2026-10-27T15:15:00Z", "status": "ok"}
        kinds = {"same": {}, "time": {"last_run": later}, "status": {"last_run": dict(later, status="waiting")},
                 "stop": {"last_run": later, "stops": [{"cycle": "2026-10-27T06:00Z", "reason": "x", "at": "x"}]},
                 "cells": {"last_run": later, "cells": {"EGLC|max": {"b": 0.1}}}}
        for g, blend in [(g, b) for g in kinds for b in [*kinds, "absent", "new"]]:
            with self.subTest(gfs=g, blend=blend), tempfile.TemporaryDirectory() as d:
                d = Path(d)
                (d / "state").mkdir()
                (d / STATE).write_text(json.dumps(STATE0))
                if blend in kinds:
                    (d / BLEND_STATE).write_text(json.dumps(dict(STATE0, model="blend")))
                git(d, "init", "-q")
                git(d, "add", ".")
                git(d, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "seed")
                (d / STATE).write_text(json.dumps(dict(STATE0, **kinds[g])))
                if blend != "absent":
                    (d / BLEND_STATE).write_text(json.dumps(dict(STATE0, model="blend", **kinds.get(blend, {}))))
                out = d.parent / f"{d.name}_output"
                self.addCleanup(out.unlink, True)
                subprocess.run([sys.executable, "-c", skip_script(text())], cwd=d, check=True, capture_output=True,
                               env={**os.environ, "GITHUB_OUTPUT": str(out)})
                want = g in ("same", "time") and blend in ("same", "time", "absent")
                self.assertEqual(out.read_text().strip(), f"commit={'false' if want else 'true'}")


def run_script(name):
    body = steps(text())[name]
    return textwrap.dedent("\n".join(body[body.index("        run: |") + 1:])) + "\n"


def bash(cwd, script, **env):
    """As GitHub's default bash shell runs a step."""
    return subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script], cwd=cwd, capture_output=True,
                          text=True, env={**os.environ, **env})


class Folder(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="test_live_yml_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)


class TestCommitStep(Folder):
    """D140.8: the commit step in a clone of a temporary bare repo, with and without blend/ and aifs/."""

    def test_the_new_folders_are_committed_if_they_are_there(self):
        out = lambda cwd, *a: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout  # noqa: E731
        for new in ((), ("blend", "aifs"), ("aifs",)):
            with self.subTest(new=new):
                d = self.tmp / ("r" + "".join(new))
                d.mkdir()
                git(d, "init", "-q", "--bare", "-b", "main", "origin.git")
                git(d, "clone", "-q", str(d / "origin.git"), "work")
                w = d / "work"
                git(w, "checkout", "-q", "-b", "main")
                (w / "state").mkdir()
                (w / STATE).write_text("{}")
                (w / ".gitignore").write_text(GITIGNORE.read_text())
                git(w, "add", ".")
                git(w, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "seed")
                git(w, "push", "-q", "-u", "origin", "main")
                (w / STATE).write_text('{"x": 1}')
                files = ["log/2027/01/gfs_2027010100.csv"] + [f"{x}/2027/01/{x}_2027010100.csv" for x in new]
                for f in files + ["aifs-models/2027-01/manifest.txt", "models/m", "site/index.html"] + [x + ".partial" for x in files]:
                    (w / f).parent.mkdir(parents=True, exist_ok=True)
                    (w / f).write_text("x\n")
                r = bash(w, run_script("Commit the log and the tracker state"))
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertEqual(out(w, "ls-tree", "-r", "--name-only", "origin/main").split(), sorted([".gitignore", STATE] + files))
                self.assertEqual(out(w, "status", "--porcelain"), "")


class TestAifsModels(Folder):
    """D140.8: the newest two months' AIFS models, and that nothing about them stops the runner."""

    def fake_gh(self, tags=None, there=()):
        """gh on a made-up list of Releases; tags None: the list cannot be read. there: the months it can download."""
        (self.tmp / "bin").mkdir(exist_ok=True)
        for m in there:
            d = self.tmp / "fix" / m
            d.mkdir(parents=True, exist_ok=True)
            (d / "manifest.txt").write_text(m)
            with tarfile.open(self.tmp / "fix" / f"{m}.tar", "w") as t:
                t.add(d, arcname=m)
        (self.tmp / "tags").write_text("".join(x + "\n" for x in tags or []))
        (self.tmp / "bin/gh").write_text(
            f"""#!/bin/bash
echo "$@" >> "{self.tmp}/gh.log"
if [ "$2" = list ]; then {'cat "' + str(self.tmp) + '/tags"' if tags is not None else 'exit 1'}; exit; fi
month="${{3#aifs-models-}}"; while [ "$1" != --dir ]; do shift; done
cp "{self.tmp}/fix/$month.tar" "$2/aifs-models.tar"
""")
        (self.tmp / "bin/gh").chmod(0o755)
        (self.tmp / "output").write_text("")
        return {"PATH": f"{self.tmp / 'bin'}:{os.environ['PATH']}", "GITHUB_OUTPUT": str(self.tmp / "output"),
                "MODELS_REPO": MODELS_REPO}

    def found(self, tags, now="2027-02"):
        env = self.fake_gh(tags)
        (self.tmp / "bin/date").write_text(f"#!/bin/bash\necho {now}\n")
        (self.tmp / "bin/date").chmod(0o755)
        r = bash(self.tmp, run_script(AIFS_STEPS[0]), **env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.tmp / "aifs-models").is_dir())
        return dict(ln.split("=", 1) for ln in (self.tmp / "output").read_text().splitlines())

    def test_the_two_months_found(self):
        for tags, months in (
                ([], ""), (["aifs-models-2027-01"], "2027-01"), (["aifs-models-2027-02", "aifs-models-2027-01"], "2027-01 2027-02"),
                ([f"aifs-models-2026-{m:02d}" for m in range(1, 13)] + ["aifs-models-2027-01"], "2026-12 2027-01"),
                (["aifs-models-2027-03", "aifs-models-2027-02", "aifs-models-2026-12"], "2026-12 2027-02"),      # a later month
                (["gfs-models-49", "aifs-base-2026-12", "aifs-models-2027-1", "aifs-models-2026-13", "x-aifs-models-2027-01",
                  "aifs-models-2027-01-old"], ""), (None, "")):
            with self.subTest(tags=tags):
                self.assertEqual(self.found(tags), {"months": months, "key": months.replace(" ", "_")})

    def download(self, months, there, have=()):
        """The download step with `have` already in aifs-models/. Returns (months there after it, whether it saves)."""
        shutil.rmtree(self.tmp / "aifs-models", True)
        shutil.rmtree(self.tmp / "fix", True)
        for m in have:
            (self.tmp / "aifs-models" / m).mkdir(parents=True)
            (self.tmp / "aifs-models" / m / "manifest.txt").write_text(m)
        r = bash(self.tmp, run_script(AIFS_STEPS[2]), MONTHS=months, **self.fake_gh([], there))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse((self.tmp / "aifs-new").exists())
        return sorted(p.name for p in (self.tmp / "aifs-models").iterdir()), "save=true" in (self.tmp / "output").read_text()

    def test_the_download_step(self):
        two = ["2027-01", "2027-02"]
        for name, args, want in (
                ("both are fetched", ("2027-01 2027-02", two), (two, True)),
                ("both are in the cache", ("2027-01 2027-02", [], two), (two, False)),
                ("an older cache, one fetched, the oldest dropped", ("2027-01 2027-02", ["2027-02"], ["2026-12", "2027-01"]), (two, True)),
                ("one cannot be fetched: nothing is dropped or saved", ("2027-01 2027-02", [], ["2026-12", "2027-01"]),
                 (["2026-12", "2027-01"], False)),
                ("no list: the cache stays", ("", [], ["2026-12"]), (["2026-12"], False)),
                ("nothing at all", ("", []), ([], False)), ("nothing can be fetched", ("2027-01", []), ([], False))):
            with self.subTest(name):
                self.assertEqual(self.download(*args), want)

    def test_these_steps_cannot_fail_the_job_or_stop_the_runner(self):
        t, s = text(), steps(text())
        names = list(s)
        self.assertEqual(names[names.index(AIFS_STEPS[0]):names.index("Run the runner")], AIFS_STEPS)
        for n in AIFS_STEPS:
            self.assertIn("        continue-on-error: true", s[n], n)
            self.assertTrue(any(ln.startswith("        timeout-minutes:") for ln in s[n]), n)
        runner = "\n".join(s["Run the runner"])
        self.assertIn('--commit "$MLWX_COMMIT" --aifs-models aifs-models\n', runner)
        self.assertLess(runner.index("mkdir -p aifs-models"), runner.index("python -m mlwx.runner"))
        self.assertFalse(any(ln.strip().startswith("if:") for ln in s["Run the runner"]))
        self.assertIn("          restore-keys: aifs-models-", s[AIFS_STEPS[1]])
        for n in (AIFS_STEPS[0], AIFS_STEPS[2]):
            self.assertIn("          GH_TOKEN: ${{ secrets.MODELS_TOKEN }}", s[n])
        self.assertEqual(t.count("continue-on-error: true"), len(AIFS_STEPS))


class TestEmptyAifsModels(Folder):
    """D140.8: with an empty aifs-models/, what the GFS pass writes is byte for byte as without the blend, and the run
    ends with exit code 4."""

    def test_the_gfs_files_are_the_same_and_the_code_is_4(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import io
        from unittest import mock

        import test_live as live
        import test_live_blend as tlb
        from mlwx import runner
        real, got = runner.run, {}
        for name, extra in (("plain", []), ("empty", ["--aifs-models", "{root}/aifs-models"])):
            root = self.tmp / name
            (root / "aifs-models").mkdir(parents=True)

            def fake_run(root_, models_dir, now, *args, **kw):
                return real(root_, models_dir, now, *args, models=live.FakeModels(), fetch_gfs=live.fake_gfs(),
                            fetch_obs=tlb.fake_obs, log=lambda *_: None, **kw)

            with mock.patch.object(runner, "run", fake_run), mock.patch("sys.stdout", io.StringIO()):
                code = runner.main(["--root", str(root), "--models", "m", "--commit", "deadbeef", "--now", "2026-10-12T04:30"]
                                   + [x.format(root=root) for x in extra])
            got[name] = (code, tlb.gfs_files(root))
        self.assertEqual((got["plain"][0], got["empty"][0]), (0, 4))
        self.assertEqual(got["plain"][1], got["empty"][1])


if __name__ == "__main__":
    unittest.main()
