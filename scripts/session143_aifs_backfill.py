"""Session 143: the AIFS pull since the last one, for all 49 live airports (DECISIONS D139.10).

Built on session 135's pull functions, replaced at run time as session 139b did; session 139's script, which checks
session 135's SHA-256, is imported after its own SHA-256 is checked. Neither is edited. The fields, steps, message
checks and file forms are session 135's; the chunks are days. Cycles run from 2026-07-30 00z to the last UTC day whose
four cycles are complete. The first pulls left out the steps valid after 2026-07-31T23:00 for the cycles of 30 and 31
July; this one has them.

Each .index and each message comes from Google's copy of ECMWF's open data first and from ECMWF's AWS bucket if Google
fails. A message is kept only if it has the .index's length and passes session 135's checks; the messages of 30 and 31
July that the first pull holds must also have its SHA-256. A message neither source has fails the day. Each message is
saved as it passes, so a stopped run goes on where it was when the same command is run again.

Modes:
  --pull [--days LIST] [--workers N] --outdir DIR
  --verify [--partial] --outdir DIR      no network; --partial checks only the days that are there

It fetches forecasts only: no observation is read and nothing is scored (SPEC 2.5, D139.11(k)).
No em-dashes in any text here (D76.6).
"""

import argparse
import contextlib
import datetime as dt
import hashlib
import json
import os
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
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
key = p139.key
AIRPORTS_CSV = ROOT / "src" / "mlwx" / "data" / "gfs_airports.csv"
FIRST_CYCLE = dt.datetime(2026, 7, 30, 0)           # D139.10
SHARED_CHUNK = "2026-07"                            # the first pull's chunk that holds 30 and 31 July
N_SHARED = 332                                      # its messages of those two days (238 and 94)
CONTROL = "EGLC"
GOOGLE = "https://storage.googleapis.com/ecmwf-open-data/"
AWS = "https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com/"      # the messages' address in every plan and manifest
SOURCES = (("google", GOOGLE, 2, 2.0), ("aws", AWS, 4, 10.0))       # name, address, tries, wait between tries (seconds)
WORKERS = 8
SAVED, SOURCES_FILE, TARGET = "saved.jsonl", "sources.csv.gz", "target.txt"
SOURCE_COLS = ["cycle", "step", "param", "level", "source"]
N_DAY = 4 * (9 * len(p135.STEPS) + 1)               # 328 messages: nine fields at nine steps, and z at step 0

served = Counter()
_local = threading.local()
_save_lock = threading.Lock()


class NotKept(Exception):
    """A message or .index was not kept: the day is not finished."""


# ------------------------------------------------------------------ the two sources

def fetch(url, byte_range, tries, wait):
    """(the response, "") or (None, why). A missing file is not tried again. The request names no project."""
    headers = {"User-Agent": "python-requests"}
    if byte_range:
        headers["Range"] = f"bytes={byte_range[0]}-{byte_range[1]}"
    why = ""
    for i in range(tries):
        if i:
            time.sleep(wait * i)
        try:
            r = p135.s113().http().get(url, headers=headers, timeout=(10, 60), allow_redirects=False)
        except Exception as e:  # noqa: BLE001 - any failure goes on to the next try, then to the next source
            why = f"{type(e).__name__}: {e}"
            continue
        why = f"HTTP {r.status_code}, {len(r.content)} B"
        if r.status_code in (403, 404):
            break
        if r.status_code == (206 if byte_range else 200) \
                and (not byte_range or len(r.content) == byte_range[1] - byte_range[0] + 1):
            return r, ""
    return None, why


def source_get(shas):
    """A stand-in for session 113's `get`: Google first, then AWS. shas: {(address, byte range): the SHA-256 the
    message must have}, for the shared messages. After a failed check _local.skip leaves Google out."""
    def get(url, byte_range=None):
        p135.guard_url(url)
        if not url.startswith(AWS):
            raise p135.GuardError(f"not an address of the plan: {url}")
        want = shas.get((url, f"{byte_range[0]}-{byte_range[1]}")) if byte_range else None
        failed = []
        for name, base, tries, wait in SOURCES:
            if name in getattr(_local, "skip", ()):
                continue
            r, why = fetch(base + url[len(AWS):], byte_range, tries, wait)
            if r is not None and want is not None and hashlib.sha256(r.content).hexdigest() != want:
                r, why = None, "not the first pull's bytes"
            if r is not None:
                S = p135.s113()
                with S._req_lock:
                    S.REQUESTS["n"] += 1
                    S.REQUESTS["bytes"] += len(r.content)
                _local.source = name
                return r
            failed.append(f"{name}: {why}")
        raise NotKept(f"{url} {byte_range or ''}: " + "; ".join(failed))
    return get


# ------------------------------------------------------------------ the first pull's shared messages

@lru_cache(maxsize=1)
def shared():
    """{message key: manifest row} of the first pull's messages of 30 and 31 July 2026. Read only."""
    out = {key(r): r for r in p135.read_gz(p139.FIRST_PULL / SHARED_CHUNK / "manifest.csv.gz")
           if r["cycle"] >= p135.iso(FIRST_CYCLE)}
    if len(out) != N_SHARED:
        raise SystemExit(f"stop: the first pull holds {len(out)} messages of 30 and 31 July, not {N_SHARED}")
    return out


def shared_shas():
    return {(r["url"], r["byte_range"]): r["sha256"] for r in shared().values()}


# ------------------------------------------------------------------ what is replaced in session 135's script

def guard_airports(airports):
    if airports != [r["icao"] for r in p135.draw_mod.read_csv(AIRPORTS_CSV)] or len(set(airports)) != 49:
        raise p135.GuardError(f"not the 49 live airports: {airports}")
    return airports


def load_airports():
    airports = guard_airports([r["icao"] for r in p135.draw_mod.read_csv(AIRPORTS_CSV)])
    s91 = {r["icao"]: r for r in p135.draw_mod.read_csv(p135.S91_TABLE)}
    return airports, {a: p135.draw_mod.points_of(s91[a]) for a in airports}, {a: s91[a] for a in airports}


def plan_chunk(name, cycs, outdir):
    """The day's plan from its 36 .index files. Any field not there exactly once fails the day; so does a shared message
    whose address or byte range is not the first pull's."""
    S = p135.s113()
    d = Path(outdir) / name
    d.mkdir(parents=True, exist_ok=True)
    pp = d / "plan.csv.gz"
    if pp.exists():
        return p135.read_gz(pp)

    def one(job):
        cyc, step = job
        path = S.ecmwf_file("aifs-single", cyc, step, S.ecmwf_folder("aifs-single", cyc)[0])
        lines, _ = S.ecmwf_index_lines(path)
        out = []
        for p, lv, status, why, off, ln, line in p135.index_select(lines, cyc, step):
            if status != "planned":
                raise NotKept(f"{name}: {p135.iso(cyc)} step {step} {p}: {why}")
            out.append([name, p135.iso(cyc), step, p135.iso(p135.guard_valid(cyc + dt.timedelta(hours=step))), p, lv, status,
                        why, p135.guard_url(S.ECMWF + path + ".grib2"), off, ln, line])
        return out

    jobs = [(p135.guard_cycle(c), s) for c in cycs for s in p135.steps_kept(c)]
    rows = [r for part in S.pmap(one, jobs, WORKERS) for r in part]
    mine = {(r[1], str(r[2]), r[4], r[5]): (r[8], f"{r[9]}-{r[9] + r[10] - 1}") for r in rows}
    for k, m in shared().items():
        if k[0][:10] == name and mine.get(k) != (m["url"], m["byte_range"]):
            raise NotKept(f"{name}: {k} is not at the first pull's address and byte range")
    if len(rows) != N_DAY or len(mine) != N_DAY:
        raise NotKept(f"{name}: {len(rows)} planned messages, not {N_DAY}")
    p135.write_gz(pp, p135.PLAN_COLS, rows)
    return p135.read_gz(pp)


def load_saved(path, todo, shas):
    """{message key: its saved result}. A line cut off by a stop, for another plan, or without the first pull's SHA-256
    where one is due, is ignored. The file is left ready for the next line."""
    path = Path(path)
    if not path.exists():
        return {}
    data = path.read_bytes()
    wanted = {key(r): (r["url"], f"{r['offset']}-{int(r['offset']) + int(r['length']) - 1}") for r in todo}
    out = {}
    for line in data.split(b"\n")[:-1]:             # the part after the last newline is incomplete
        try:
            rec = json.loads(line)
            k, man = tuple(rec["key"]), dict(zip(p135.MAN_COLS, rec["man"][0]))
            where = (man["url"], man["byte_range"])
            if wanted.get(k) == where and shas.get(where, man["sha256"]) == man["sha256"]:
                out[k] = rec
        except (ValueError, KeyError, IndexError, TypeError):
            continue
    if data and not data.endswith(b"\n"):
        with open(path, "ab") as f:
            f.write(b"\n")
    return out


def one_message(r, airports, rows91, outdir):
    """Session 135's do_message; if Google's copy fails a check, once more from AWS. Every airport must have a value."""
    why = ""
    for skip in ((), ("google",)):
        _local.skip, _local.source = skip, None
        try:
            vals, man, gaps = p135.do_message(r, airports, rows91, outdir)
        finally:
            _local.skip = ()
        if man and not gaps:
            return {"key": list(key(r)), "vals": vals, "man": man, "source": _local.source}
        why = "; ".join(f"{g[5]} {g[6]} {g[7]}" for g in gaps[:3])
        if _local.source == "aws":
            break
    raise NotKept(f"{key(r)}: {why}")


def run_chunk(name, cycs, outdir, workers):
    """Session 135's run_chunk, with each message saved as it passes and no gap allowed."""
    S = p135.s113()
    d = Path(outdir) / name
    airports, _, rows91 = load_airports()
    todo = plan_chunk(name, cycs, outdir)
    saved = load_saved(d / SAVED, todo, shared_shas())

    def one(r):
        try:
            rec = one_message(r, airports, rows91, outdir)
            line = json.dumps(rec) + "\n"
            with _save_lock:
                with open(d / SAVED, "a") as f:
                    f.write(line)
                saved[key(r)] = rec
                served[rec["source"]] += 1
        except p135.GuardError:
            raise
        except Exception as e:  # noqa: BLE001 - the other messages go on; the day fails after them
            return e
        return None

    errs = [e for e in S.pmap(one, [r for r in todo if key(r) not in saved], workers) if e]
    if errs:
        raise NotKept(f"{len(errs)} of {len(todo)} messages failed, the rest are saved; first: {type(errs[0]).__name__}: {errs[0]}")
    res = [saved[key(r)] for r in todo]             # plan order, as session 135
    by_air = defaultdict(list)
    for rec in res:
        for x in rec["vals"]:
            by_air[x[0]].append(x)
    for a in airports:
        p135.write_gz(d / f"aifs_{a}.csv.gz", p135.VAL_COLS, by_air[a])
    p135.write_gz(d / "manifest.csv.gz", p135.MAN_COLS, [x for rec in res for x in rec["man"]])
    p135.write_gz(d / "gaps.csv.gz", p135.GAP_COLS, [])
    p135.write_gz(d / SOURCES_FILE, SOURCE_COLS, [rec["key"] + [rec["source"]] for rec in res])
    n_vals = sum(len(v) for v in by_air.values())
    tmp = d / "done.txt.partial"
    tmp.write_text(f"{p135.now_utc()} cycles {len(cycs)} planned {len(todo)} kept {len(res)} message_gaps 0 value_gaps 0 "
                   f"rows {n_vals}\n")
    os.replace(tmp, d / "done.txt")
    (d / SAVED).unlink(missing_ok=True)
    return len(todo), len(res), 0, n_vals


def write_meta(outdir):
    import eccodes
    import numpy
    import requests
    airports, _, _ = load_airports()
    days = sorted(p.parent.name for p in Path(outdir).glob("*/done.txt"))
    lines = [
        "The AIFS Single pull from 2026-07-30 on, all 49 live airports (DECISIONS D139.10), by "
        "scripts/session143_aifs_backfill.py",
        f"written {p135.now_utc()}",
        f"python {sys.version.split()[0]}, eccodes {eccodes.__version__}, numpy {numpy.__version__}, "
        f"requests {requests.__version__}",
        f"script sha256 {p135.sha256_file(__file__)}",
        f"scripts/session139_aifs_pull.py (imported, unchanged) sha256 {S139_SHA256}",
        f"session 135 pull script (imported, unchanged) sha256 {p139.S135_SHA256}",
        f"session 113 script (imported, unchanged) sha256 {p135.sha256_file(SCRIPTS / 'session113_comparison_pull.py')}",
        f"session91_pull_airports.csv sha256 {p135.sha256_file(p135.S91_TABLE)}",
        f"gfs_airports.csv sha256 {p135.sha256_file(AIRPORTS_CSV)}",
        f"airports (49): {' '.join(airports)}",
        f"steps {p135.STEPS}; fields: " + "; ".join(f"{p} {lv} steps {st}" for p, _, lv, st in p135.FIELDS),
        f"sources: {GOOGLE} first, {AWS} as the fallback; the AWS address is the message's identity",
        f"the {N_SHARED} messages of 30 and 31 July in the first pull (../MLwx-aifs-pull) must have its SHA-256",
        f"finished days {len(days)}: " + " ".join(days),
        f"files per day: plan.csv.gz, aifs_<ICAO>.csv.gz, manifest.csv.gz, gaps.csv.gz, {SOURCES_FILE}, done.txt",
    ]
    tmp = Path(outdir) / "meta.txt.partial"
    tmp.write_text("\n".join(lines) + "\n")
    os.replace(tmp, Path(outdir) / "meta.txt")


@contextlib.contextmanager
def replaced(last_day):
    """Session 135's script with this pull's airports, dates, plan, chunk and meta text, and session 113's with this
    pull's sources and last valid time; everything is put back after."""
    S = p135.s113()
    last = dt.datetime.combine(last_day, dt.time(18))
    limit = last + dt.timedelta(hours=p135.STEPS[-1])
    mine = [(p135, n, f) for n, f in (("load_airports", load_airports), ("guard_airports", guard_airports),
            ("plan_chunk", plan_chunk), ("run_chunk", run_chunk), ("write_meta", write_meta), ("FIRST_CYCLE", FIRST_CYCLE),
            ("LAST_CYCLE", last), ("LIMIT", limit), ("_POS", {}))] + [(S, "LIMIT", limit), (S, "get", source_get(shared_shas()))]
    old = [(m, n, getattr(m, n)) for m, n, _ in mine]
    for m, n, f in mine:
        setattr(m, n, f)
    try:
        yield p135
    finally:
        for m, n, f in old:
            setattr(m, n, f)


# ------------------------------------------------------------------ the days

def day_complete(day):
    """True if the last step's .index of each of the day's four cycles is there, in either source. Two quick tries each:
    a wrong "no" only makes the pull end a day earlier, and running it again takes the newer days."""
    S = p135.s113()
    for h in reversed(p135.CYCLE_HOURS):
        c = dt.datetime.combine(day, dt.time(h))
        path = S.ecmwf_file("aifs-single", c, p135.STEPS[-1], S.ecmwf_folder("aifs-single", c)[0]) + ".index"
        if all(fetch(base + path, None, 2, 1.0)[0] is None for _, base, _, _ in SOURCES):
            return False
    return True


def last_complete_day(today=None, complete=day_complete):
    """The last UTC day whose four cycles are complete, looked for up to a week back."""
    today = today or dt.datetime.now(dt.timezone.utc).date()
    for k in range(8):
        if complete(today - dt.timedelta(days=k)):
            return today - dt.timedelta(days=k)
    raise SystemExit("stop: no complete day in the past week: look at the sources")


def pull(days, last_day, outdir, workers):
    served.clear()
    with replaced(last_day):
        chunks = p135.chunks_from_args(days=days or f"{FIRST_CYCLE:%Y-%m-%d}..{last_day}")
        outdir.mkdir(parents=True, exist_ok=True)
        if not days:
            (outdir / TARGET).write_text(f"{last_day}\n")
        try:
            p135.run_pull(chunks, outdir, workers)
        finally:
            p135.say(f"messages served this run: google {served['google']}, aws {served['aws']}")


# ------------------------------------------------------------------ verify

def verify_day(d):
    """(failures, counts) of one finished day: its messages planned once and all kept, no gap, each at all 49 airports
    exactly once with the .index's length, and the shared ones equal to the first pull's."""
    d, bad, n = Path(d), [], Counter()
    airports, _, _ = load_airports()
    plan, man = p135.read_gz(d / "plan.csv.gz"), p135.read_gz(d / "manifest.csv.gz")
    kept = {key(r): r for r in man}
    if len(plan) != N_DAY or len({key(r) for r in plan}) != N_DAY or [key(r) for r in plan] != [key(r) for r in man]:
        bad.append(f"{d.name}: planned {len(plan)}, kept {len(man)}, expected {N_DAY} of each, each once")
    if {r["cycle"][:10] for r in man} != {d.name} or p135.read_gz(d / "gaps.csv.gz"):
        bad.append(f"{d.name}: a gap, or a cycle of another day")
    bad += [f"{d.name} {key(r)}: {kept[key(r)]['bytes']} bytes, the .index says {r['length']}" for r in plan
            if key(r) in kept and kept[key(r)]["bytes"] != r["length"]]
    for a in airports:
        rows = p135.read_gz(d / f"aifs_{a}.csv.gz")
        n["rows"] += len(rows)
        if len(rows) != len(kept) or {key(r): r["msg"] for r in rows} != {k: r["msg"] for k, r in kept.items()}:
            bad.append(f"{d.name}: {a} does not have every message exactly once")
    want = {k: r for k, r in shared().items() if k[0][:10] == d.name}
    control = p139.control_values([p139.FIRST_PULL / SHARED_CHUNK]) if want else {}
    mine = p139.control_values([d]) if want else {}
    for k, r in want.items():
        n["shared"] += 1
        if k not in kept or kept[k]["sha256"] != r["sha256"]:
            bad.append(f"{d.name} {k}: message SHA-256 differs from the first pull's")
        if k not in mine or mine[k] != control.get(k):
            bad.append(f"{d.name} {k}: {CONTROL} value differs from the first pull's")
    n["messages"] += len(man)
    n.update({f"grid {r['grid']}": 1 for r in man[:1]})
    n.update({f"process {p}": 1 for p in {r["generatingProcessIdentifier"] for r in man}})
    return bad, n


def run_verify(outdir, partial=False):
    chunks = p135.load_chunks(outdir)
    if not chunks:
        raise SystemExit("stop: no finished day in the folder")
    target = (outdir / TARGET).read_text().strip() if (outdir / TARGET).exists() else None
    last = max(dt.date.fromisoformat(x) for x in list(chunks) + ([target] if target else []))
    with replaced(last):
        ok, lines = p135.verify(outdir)
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as ex:
        res = list(ex.map(verify_day, chunks.values()))
    bad, n = [b for x, _ in res for b in x], sum((c for _, c in res), Counter())
    every = [f"{FIRST_CYCLE.date() + dt.timedelta(days=k)}" for k in range((last - FIRST_CYCLE.date()).days + 1)]
    missing = [x for x in every if x not in chunks]
    lines += [f"days: {dict(sorted(n.items()))}; {len(bad)} failures: {'PASS' if not bad else 'FAIL'}"]
    lines += [f"FAIL {b}" for b in bad[:50]]
    lines.append(f"days present {len(chunks)}, missing between {every[0]} and {last}: {len(missing)}; target of the full pull "
                 f"{target or 'not set (only --days was run)'}")
    good = ok and not bad and (partial or (not missing and target is not None))
    lines.append(f"VERIFY{' --partial (only what is there)' if partial else ''} {'PASS' if good else 'FAIL'}")
    (outdir / "verify.txt").write_text(f"{p135.now_utc()}\n" + "\n".join(lines) + "\n"
                                       + ("missing days: " + " ".join(missing) + "\n" if missing else ""))
    for x in lines:
        p135.say(x)
    return 0 if good else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--pull", action="store_true")
    g.add_argument("--verify", action="store_true")
    ap.add_argument("--days", help="YYYY-MM-DD[..YYYY-MM-DD],... (default: 2026-07-30 to the last complete UTC day)")
    ap.add_argument("--workers", type=int, default=WORKERS)
    ap.add_argument("--partial", action="store_true", help="--verify: check only the days that are there")
    ap.add_argument("--outdir", required=True)
    a = ap.parse_args(argv)
    outdir = Path(a.outdir).resolve()
    for other in ("MLwx-aifs-pull", "MLwx-aifs-pull2"):
        o = (ROOT.parent / other).resolve()
        if outdir == o or o in outdir.parents:
            raise SystemExit(f"stop: --outdir is in ../{other}, which is read only")
    if a.verify:
        return run_verify(outdir, a.partial)
    if not 1 <= a.workers <= p135.MAX_WORKERS:
        raise SystemExit(f"--workers must be 1 to {p135.MAX_WORKERS}")
    last_day = last_complete_day()
    p135.say(f"last complete UTC day: {last_day}; {N_SHARED} shared messages have a SHA-256 to match")
    pull(a.days, last_day, outdir, a.workers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
