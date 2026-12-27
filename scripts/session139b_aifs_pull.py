"""Session 139b: a faster way to finish the second AIFS pull (DECISIONS D135).

Session 139's script fetches from ECMWF's AWS bucket and loses a whole day when one message fails. This
one takes each message from Google's copy of ECMWF's open data first and from AWS if Google fails, keeps it
only if its SHA-256 equals the first pull's, and saves it as soon as it passes. Session 139's script is
imported after its SHA-256 is checked and is not edited: its airports, plans, guards, message checks and file
forms are used unchanged. A finished day has the same files as one of session 139's, plus sources.csv.gz
(which source served each message), so session 139's --verify runs on the folder unchanged.

Mode:
  --pull [--days LIST] [--workers N] --outdir DIR
           As session 139's, with 8 workers by default. Finished days (done.txt) are skipped, whichever
           script made them. In an unfinished day, messages already in saved.jsonl are not fetched again.

The plan and manifest keep the AWS address as the message's identity, whichever source served it.
No em-dashes in any text here (D76.6).
"""

import argparse
import contextlib
import hashlib
import json
import os
import sys
import threading
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
S139_SHA256 = "ef2919e4e9a993f19db99636f1a50d35f434a5654497ab53c1dab22c28335393"      # F183.6
if hashlib.sha256((SCRIPTS / "session139_aifs_pull.py").read_bytes()).hexdigest() != S139_SHA256:
    raise SystemExit("stop: scripts/session139_aifs_pull.py's SHA-256 is not the recorded value")
sys.path.insert(0, str(SCRIPTS))
import session139_aifs_pull as p139  # noqa: E402

p135 = p139.p135
GOOGLE = "https://storage.googleapis.com/ecmwf-open-data/"      # D135.3; AWS is session 113's ECMWF
WORKERS = 8
GOOGLE_TRIES = 2
GOOGLE_WAIT = 2.0                                   # seconds between the two Google tries
SAVED = "saved.jsonl"
SOURCES = "sources.csv.gz"
SOURCE_COLS = ["cycle", "step", "param", "level", "source"]

served = Counter()                                  # messages fetched in this run, by source
_local = threading.local()
_save_lock = threading.Lock()


class MessageFailed(Exception):
    """A message was not kept: the day is not finished."""


# ------------------------------------------------------------------ the two sources

def expected_shas():
    """{(AWS address, byte range): the first pull's SHA-256}."""
    return {(r["url"], r["byte_range"]): r["sha256"] for r in p139.first_pull()[1].values()}


def from_google(S, url, byte_range):
    """The response, or (None, why). At most GOOGLE_TRIES tries; a missing file is not tried again."""
    why = ""
    headers = {"Range": f"bytes={byte_range[0]}-{byte_range[1]}"}
    for i in range(GOOGLE_TRIES):
        if i:
            time.sleep(GOOGLE_WAIT)
        try:
            r = S.http().get(url, headers=headers, timeout=(10, 60), allow_redirects=False)
            if r.status_code in (403, 404):
                return None, f"HTTP {r.status_code}"
            if r.status_code == 206 and len(r.content) == byte_range[1] - byte_range[0] + 1:
                with S._req_lock:
                    S.REQUESTS["n"] += 1
                    S.REQUESTS["bytes"] += len(r.content)
                return r, ""
            why = f"HTTP {r.status_code}, {len(r.content)} B"
        except Exception as e:  # noqa: BLE001 - any failure goes on to the next try, then to AWS
            why = f"{type(e).__name__}: {e}"
    return None, why


def source_get(S, aws_get, shas):
    """A stand-in for session 113's `get`, for message byte ranges only. Google first, then AWS; the bytes
    returned always have the first pull's SHA-256."""
    def get(url, byte_range=None):
        p135.guard_url(url)
        if not url.startswith(S.ECMWF) or byte_range is None:
            raise p135.GuardError(f"not a message of the plan's host: {url}")
        want = shas.get((url, f"{byte_range[0]}-{byte_range[1]}"))
        if want is None:
            raise p135.GuardError(f"not a message of the first pull: {url} {byte_range}")
        r, why = from_google(S, GOOGLE + url[len(S.ECMWF):], byte_range)
        if r is not None:
            if hashlib.sha256(r.content).hexdigest() == want:
                _local.source = "google"
                return r
            why = "different bytes"
        r = aws_get(url, byte_range=byte_range)
        if hashlib.sha256(r.content).hexdigest() != want:
            raise MessageFailed(f"{url} {byte_range}: AWS's bytes are not the first pull's (Google: {why})")
        _local.source = "aws"
        return r
    return get


# ------------------------------------------------------------------ saving

def load_saved(path, todo, shas):
    """{message key: its saved result}. A line that was cut off by a stop, or that does not hold the first
    pull's SHA-256, is ignored. The file is left ready for the next line."""
    path = Path(path)
    if not path.exists():
        return {}
    data = path.read_bytes()
    wanted = {p139.key(r) for r in todo}
    out = {}
    for line in data.split(b"\n")[:-1]:             # the part after the last newline is incomplete
        try:
            rec = json.loads(line)
            k = tuple(rec["key"])
            man = dict(zip(p135.MAN_COLS, rec["man"][0]))
            if k in wanted and shas.get((man["url"], man["byte_range"])) == man["sha256"]:
                out[k] = rec
        except (ValueError, KeyError, IndexError, TypeError):
            continue
    if data and not data.endswith(b"\n"):
        with open(path, "ab") as f:
            f.write(b"\n")
    return out


def save(path, rec):
    line = json.dumps(rec) + "\n"
    with _save_lock, open(path, "a") as f:
        f.write(line)


# ------------------------------------------------------------------ what replaces session 135's run_chunk

def run_chunk(name, cycs, outdir, workers):
    """Session 135's run_chunk, with each message saved on arrival. Every planned message is in the first
    pull, so one that is not kept (for whatever reason) fails the day; the others are still saved."""
    S = p135.s113()
    d = Path(outdir) / name
    airports, _, rows91 = p135.load_airports()
    plan = p135.plan_chunk(name, cycs, outdir)
    todo = [r for r in plan if r["status"] == "planned"]
    plan_gaps = [[r["cycle"], r["step"], r["valid_utc"], r["param"], r["level"], "*", "plan: " + r["reason"], ""]
                 for r in plan if r["status"] != "planned"]
    saved = load_saved(d / SAVED, todo, expected_shas())

    def one(r):
        k = p139.key(r)
        try:
            _local.source = None
            vals, man, gaps = p135.do_message(r, airports, rows91, outdir)
            if not man:
                raise MessageFailed(f"{k}: " + "; ".join(f"{g[6]} {g[7]}" for g in gaps))
            rec = {"key": list(k), "vals": vals, "man": man, "gaps": gaps, "source": _local.source}
            save(d / SAVED, rec)
            saved[k] = rec
            with _save_lock:
                served[rec["source"]] += 1
        except p135.GuardError:
            raise
        except Exception as e:  # noqa: BLE001 - the other messages go on; the day fails after them
            return e
        return None

    errs = [e for e in S.pmap(one, [r for r in todo if p139.key(r) not in saved], workers) if e]
    if errs:
        raise MessageFailed(f"{len(errs)} of {len(todo)} messages failed, the rest are saved; first: "
                            f"{type(errs[0]).__name__}: {errs[0]}")
    res = [saved[p139.key(r)] for r in todo]        # plan order, as session 135
    vals = [x for rec in res for x in rec["vals"]]
    man = [x for rec in res for x in rec["man"]]
    gaps = plan_gaps + [x for rec in res for x in rec["gaps"]]
    by_air = defaultdict(list)
    for r in vals:
        by_air[r[0]].append(r)
    for a in airports:
        p135.write_gz(d / f"aifs_{a}.csv.gz", p135.VAL_COLS, by_air.get(a, []))
    p135.write_gz(d / "manifest.csv.gz", p135.MAN_COLS, man)
    p135.write_gz(d / "gaps.csv.gz", p135.GAP_COLS, gaps)
    p135.write_gz(d / SOURCES, SOURCE_COLS, [rec["key"] + [rec["source"]] for rec in res])
    msg_gaps = sum(1 for g in gaps if g[5] == "*")
    tmp = d / "done.txt.partial"
    tmp.write_text(f"{p135.now_utc()} cycles {len(cycs)} planned {len(plan)} kept {len(man)} message_gaps "
                   f"{msg_gaps} value_gaps {len(gaps) - msg_gaps} rows {len(vals)}\n")
    os.replace(tmp, d / "done.txt")
    (d / SAVED).unlink(missing_ok=True)
    return len(plan), len(man), msg_gaps, len(vals)


def write_meta(outdir):
    import eccodes
    import numpy
    import requests
    S = p135.s113()
    done = sorted(p.parent for p in Path(outdir).glob("*/done.txt"))
    lines = [
        "The second AIFS Single pull (DECISIONS D134.6, D135), by scripts/session139b_aifs_pull.py and, for "
        "days without sources.csv.gz, scripts/session139_aifs_pull.py",
        f"written {p135.now_utc()}",
        f"python {sys.version.split()[0]}, eccodes {eccodes.__version__}, numpy {numpy.__version__}, "
        f"requests {requests.__version__}",
        f"scripts/session139b_aifs_pull.py sha256 {p135.sha256_file(__file__)}",
        f"scripts/session139_aifs_pull.py (imported, unchanged) sha256 {S139_SHA256}",
        f"session 135 pull script (imported, unchanged) sha256 {p139.S135_SHA256}",
        f"session 113 script (imported, unchanged) sha256 {p135.sha256_file(SCRIPTS / 'session113_comparison_pull.py')}",
        f"session91_pull_airports.csv sha256 {p135.sha256_file(p135.S91_TABLE)}",
        f"airports (32, {p139.CONTROL} as the control): {' '.join(p139.AIRPORTS)}",
        "plans: from the first pull's plan.csv.gz files (../MLwx-aifs-pull); messages, fields and steps as D130.9",
        f"sources: {GOOGLE} first, {S.ECMWF} as the fallback; a message is kept only with the first pull's SHA-256",
        f"finished days {len(done)}, of them with {SOURCES} {sum((d / SOURCES).exists() for d in done)}",
        "chunks: " + " ".join(d.name for d in done),
        "files per chunk: plan.csv.gz, aifs_<ICAO>.csv.gz, manifest.csv.gz, gaps.csv.gz, done.txt, "
        f"and {SOURCES} where this script finished it",
    ]
    tmp = Path(outdir) / "meta.txt.partial"
    tmp.write_text("\n".join(lines) + "\n")
    os.replace(tmp, Path(outdir) / "meta.txt")


@contextlib.contextmanager
def replaced():
    """Session 139's replacements, then this script's run_chunk, meta text and two sources; all put back."""
    S = p135.s113()
    with p139.replaced():
        old_run, old_meta, old_get = p135.run_chunk, p135.write_meta, S.get
        p135.run_chunk, p135.write_meta = run_chunk, write_meta
        S.get = source_get(S, old_get, expected_shas())
        try:
            yield p135
        finally:
            p135.run_chunk, p135.write_meta, S.get = old_run, old_meta, old_get


def pull(chunks, outdir, workers):
    served.clear()
    for name in chunks:                             # a stop between done.txt and the removal leaves one
        if (outdir / name / "done.txt").exists():
            (outdir / name / SAVED).unlink(missing_ok=True)
    with replaced():
        try:
            p135.run_pull(chunks, outdir, workers)
        finally:
            p135.say(f"messages served this run: google {served['google']}, aws {served['aws']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pull", action="store_true", required=True)
    ap.add_argument("--days", default=p139.ALL_DAYS, help="YYYY-MM-DD[..YYYY-MM-DD],... (default: every day of D130.9)")
    ap.add_argument("--workers", type=int, default=WORKERS)
    ap.add_argument("--outdir", required=True)
    a = ap.parse_args(argv)
    outdir = Path(a.outdir).resolve()
    first = p139.FIRST_PULL.resolve()
    if outdir == first or first in outdir.parents:
        raise SystemExit("stop: --outdir is the first pull's folder, which is read only")
    if not 1 <= a.workers <= p135.MAX_WORKERS:
        raise SystemExit(f"--workers must be 1 to {p135.MAX_WORKERS}")
    chunks = p135.chunks_from_args(days=a.days)
    days, _ = p139.first_pull()
    p135.say(f"plans from the first pull: {sum(len(v) for v in days.values())} messages in {len(days)} days, each once")
    pull(chunks, outdir, a.workers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
