"""Session 139: the second ECMWF AIFS Single pull, for the other live airports (DECISIONS D134.6).

The same messages as the first pull (D130.9, D131.2), because each message is global and the first pull
kept only 18 airports' points. This one keeps the 31 other live airports, and EGLC as a control. Session
135's pull script does the fetch, the checks and the files, unchanged; it is imported after its SHA-256
is checked, and at run time only four of its names are replaced: load_airports (the 32 airports),
guard_airports, write_meta (its text) and plan_chunk (the plan comes from the first pull, with no network
call). Day chunks only.

Modes:
  --pull   [--days LIST] [--workers N] --outdir DIR
           Checks that the first pull's plans together hold exactly the 170,564 messages of its manifests,
           each once; then fetches each day. The default is every day of D130.9 and 4 workers. A finished
           day (its done.txt) is skipped, so the same command can be run again.
  --verify [--partial] --outdir DIR
           Session 135's `verify`, and against the first pull: each day's plan equals the first pull's;
           every planned message is kept and its SHA-256 is equal; every EGLC value is equal in every bit
           (values are written with repr, so equal text is equal bits); which of the 2,084 cycles are
           present. PASS only when all are present; --partial checks what is there. Writes verify.txt.

The first pull, ../MLwx-aifs-pull, is read only. Pulling a value is not scoring it (D134.6).
No em-dashes in any text here (D76.6).
"""

import argparse
import contextlib
import hashlib
import os
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
S135_SHA256 = "93db4bb8f083cac02107ea95233f3e44912af5512eac4f8e5ed76463fa5ad6a9"      # session 139, Step 0
if hashlib.sha256((SCRIPTS / "session135_aifs_pull.py").read_bytes()).hexdigest() != S135_SHA256:
    raise SystemExit("stop: scripts/session135_aifs_pull.py's SHA-256 is not the recorded value")
sys.path.insert(0, str(SCRIPTS))
import session135_aifs_pull as p135  # noqa: E402

FIRST_PULL = ROOT.parent / "MLwx-aifs-pull"
CONTROL = "EGLC"
AIRPORTS = [CONTROL, "EFHK", "EHAM", "FACT", "KAUS", "KBKF", "KHOU", "KLAX", "KLGA", "KMIA", "KSEA", "LEMD", "LFPB",
            "LIMC", "LLBG", "LTAC", "LTFM", "OEJN", "OPKC", "RCSS", "RKPK", "RKSI", "RPLL", "SAEZ", "UUWW", "WMKK",
            "WSSS", "ZBAA", "ZGGG", "ZHHH", "ZSPD", "ZSQD"]       # the control, then the 31 of D134.6
N_MESSAGES = 170_564                                    # D131.2
N_CYCLES = 2_084                                        # D131.3(b)
ALL_DAYS = f"{p135.FIRST_CYCLE:%Y-%m-%d}..{p135.LAST_CYCLE:%Y-%m-%d}"
WORKERS = 4


def key(r):
    return r["cycle"], r["step"], r["param"], r["level"]


# ------------------------------------------------------------------ what is replaced in session 135's script

def guard_airports(airports):
    if airports != AIRPORTS:
        raise p135.GuardError(f"not the 32 airports of D134.6: {airports}")
    return airports


def load_airports():
    airports = guard_airports(list(AIRPORTS))
    s91 = {r["icao"]: r for r in p135.draw_mod.read_csv(p135.S91_TABLE)}
    return airports, {a: p135.draw_mod.points_of(s91[a]) for a in airports}, {a: s91[a] for a in airports}


def split_by_day(plans, manifest_rows):
    """{day: its plan rows}, from the first pull's plans. Every planned message must be in the manifests
    with the same file and bytes, and every manifest message in the plans, each once."""
    man = {key(r): (r["url"], r["byte_range"]) for r in manifest_rows}
    out, seen = {}, set()
    for r in plans:
        k = key(r)
        p135.guard_url(r["url"])
        want = (r["url"], f"{r['offset']}-{int(r['offset']) + int(r['length']) - 1}") if r["status"] == "planned" else None
        if k in seen or want is None or man.get(k) != want:
            raise SystemExit(f"stop: the first pull's plan row {k} is repeated, a gap, or not as in its manifest")
        seen.add(k)
        day = r["cycle"][:10]
        out.setdefault(day, []).append({**r, "chunk": day})
    if seen != set(man) or len(man) != len(manifest_rows):
        raise SystemExit("stop: the first pull's plans and manifests do not hold the same messages, each once")
    return out


@lru_cache(maxsize=1)
def first_pull():
    """(plan rows by day, manifest rows by key) of the first pull's finished chunks. Read only."""
    plans, man = [], []
    for d in p135.load_chunks(FIRST_PULL).values():
        plans += p135.read_gz(d / "plan.csv.gz")
        man += p135.read_gz(d / "manifest.csv.gz")
    days = split_by_day(plans, man)
    if len(man) != N_MESSAGES or len({r["cycle"] for r in man}) != N_CYCLES:
        raise SystemExit(f"stop: the first pull holds {len(man)} messages, not {N_MESSAGES}")
    return days, {key(r): r for r in man}


def plan_chunk(name, cycs, outdir):
    """The day's plan, from the first pull: no network call."""
    d = Path(outdir) / name
    d.mkdir(parents=True, exist_ok=True)
    pp = d / "plan.csv.gz"
    if not pp.exists():
        rows = first_pull()[0][name]
        if {r["cycle"] for r in rows} != {p135.iso(c) for c in cycs}:
            raise SystemExit(f"stop: {name}: the first pull's plan does not hold the day's cycles")
        p135.write_gz(pp, p135.PLAN_COLS, [[r[c] for c in p135.PLAN_COLS] for r in rows])
    return p135.read_gz(pp)


def write_meta(outdir):
    import eccodes
    import numpy
    import requests
    lines = [
        "The second AIFS Single pull (DECISIONS D134.6), by scripts/session139_aifs_pull.py",
        f"written {p135.now_utc()}",
        f"python {sys.version.split()[0]}, eccodes {eccodes.__version__}, numpy {numpy.__version__}, "
        f"requests {requests.__version__}",
        f"script sha256 {p135.sha256_file(__file__)}",
        f"session 135 pull script (imported, unchanged) sha256 {S135_SHA256}",
        f"session 113 script (imported, unchanged) sha256 {p135.sha256_file(SCRIPTS / 'session113_comparison_pull.py')}",
        f"session91_pull_airports.csv sha256 {p135.sha256_file(p135.S91_TABLE)}",
        f"airports (32, {CONTROL} as the control): {' '.join(AIRPORTS)}",
        "plans: from the first pull's plan.csv.gz files (../MLwx-aifs-pull); messages, fields and steps as D130.9",
        "chunks: " + " ".join(sorted(p.parent.name for p in Path(outdir).glob("*/done.txt"))),
        "files per chunk: plan.csv.gz, aifs_<ICAO>.csv.gz, manifest.csv.gz, gaps.csv.gz, done.txt",
    ]
    tmp = Path(outdir) / "meta.txt.partial"
    tmp.write_text("\n".join(lines) + "\n")
    os.replace(tmp, Path(outdir) / "meta.txt")


@contextlib.contextmanager
def replaced():
    """Session 135's script with this pull's airports, guard, plan and meta text, then put back."""
    mine = {"load_airports": load_airports, "guard_airports": guard_airports, "plan_chunk": plan_chunk,
            "write_meta": write_meta}
    old = {n: getattr(p135, n) for n in mine}
    for n, f in mine.items():
        setattr(p135, n, f)
    try:
        yield p135
    finally:
        for n, f in old.items():
            setattr(p135, n, f)


# ------------------------------------------------------------------ verify

def control_values(folders):
    """{(cycle, step, param, level): (v1..v4, units)} of the control airport."""
    return {key(r): tuple(r[c] for c in ("v1", "v2", "v3", "v4", "units"))
            for d in folders for r in p135.read_gz(Path(d) / f"aifs_{CONTROL}.csv.gz")}


def compare(chunks, first_days, first_man, first_control):
    """The day chunks against the first pull. Returns (failures, counts, cycles present)."""
    bad, n, cycles = [], Counter(), set()
    for name, d in chunks.items():
        plan = {key(r): (r["url"], r["offset"], r["length"]) for r in p135.read_gz(d / "plan.csv.gz")}
        want = {key(r): (r["url"], r["offset"], r["length"]) for r in first_days.get(name, [])}
        if not want or plan != want:
            bad.append(f"{name}: its plan is not the first pull's for that day")
        man = {key(r): r for r in p135.read_gz(d / "manifest.csv.gz")}
        mine = control_values([d])
        for k in sorted(set(want) | set(man)):
            n["messages"] += 1
            if k not in man or k not in first_man:
                bad.append(f"{name} {k}: message not kept, or not in the first pull")
                continue
            cycles.add(k[0])
            if man[k]["sha256"] != first_man[k]["sha256"]:
                bad.append(f"{name} {k}: message SHA-256 differs from the first pull's")
            if k not in mine or mine[k] != first_control.get(k):
                bad.append(f"{name} {k}: {CONTROL} value differs from the first pull's or is missing")
            n["control rows"] += k in mine
    return bad, n, cycles


def run_verify(outdir, partial=False):
    with replaced():
        ok, lines = p135.verify(outdir)
    chunks = p135.load_chunks(outdir)
    days, man = first_pull()
    control = control_values(p135.load_chunks(FIRST_PULL).values())
    bad, n, cycles = compare(chunks, days, man, control)
    every = [p135.iso(c) for c in p135.all_cycles()]
    missing = [c for c in every if c not in cycles]
    lines += [f"against the first pull: {n['messages']} messages, {n['control rows']} {CONTROL} rows, "
              f"{len(bad)} failures: {'PASS' if not bad else 'FAIL'}"] + [f"FAIL {b}" for b in bad[:50]]
    lines.append(f"cycles present {len(cycles)} of {len(every)}, missing {len(missing)}"
                 + (f", from {missing[0]} to {missing[-1]}" if missing else ""))
    good = ok and not bad and bool(chunks) and (partial or not missing)
    lines.append(f"VERIFY{' --partial (only what is there)' if partial else ''} {'PASS' if good else 'FAIL'}")
    text = f"{p135.now_utc()}\n" + "\n".join(lines) + "\n"
    if missing:
        text += "missing cycles: " + " ".join(missing) + "\n"
    (Path(outdir) / "verify.txt").write_text(text)
    for x in lines:
        p135.say(x)
    return 0 if good else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--pull", action="store_true")
    g.add_argument("--verify", action="store_true")
    ap.add_argument("--days", default=ALL_DAYS, help="YYYY-MM-DD[..YYYY-MM-DD],... (default: every day of D130.9)")
    ap.add_argument("--workers", type=int, default=WORKERS)
    ap.add_argument("--partial", action="store_true", help="--verify: check only what is there")
    ap.add_argument("--outdir", required=True)
    a = ap.parse_args(argv)
    outdir = Path(a.outdir).resolve()
    if outdir == FIRST_PULL.resolve() or FIRST_PULL.resolve() in outdir.parents:
        raise SystemExit("stop: --outdir is the first pull's folder, which is read only")
    if a.verify:
        return run_verify(outdir, a.partial)
    if not 1 <= a.workers <= p135.MAX_WORKERS:
        raise SystemExit(f"--workers must be 1 to {p135.MAX_WORKERS}")
    chunks = p135.chunks_from_args(days=a.days)
    days, _ = first_pull()
    p135.say(f"plans from the first pull: {sum(len(v) for v in days.values())} messages in {len(days)} days, each once")
    with replaced():
        p135.run_pull(chunks, outdir, a.workers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
