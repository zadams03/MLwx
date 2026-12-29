"""The runner (DECISIONS D103.7, D103.8, D103.9).

Processes every cycle of the past 48 hours that has arrived and is not yet in the log, in time
order (48 since session 143, D139.9: with 24, a cycle was lost when no run came for almost a day). For each cycle:

  1. fetch the GFS values (gfs.fetch_cycle) and build the features (features.build_row) for the
     airports and leads 3 to 48; any fetch error, guard failure or missing field means the cycle
     issues nothing;
  2. bring each drift tracker up to the cycle: the baseline's errors from earlier log rows whose
     observation has arrived and is valid before the cycle starts, in ascending valid time, each
     once (tracker.advance); observations are IEM routine reports, the nearest within 15 minutes
     of the valid hour (observations.py);
  3. predict the baseline with the frozen models, add b, and write the log file (written once);
  4. save the tracker state;
  5. write the observation snapshot (D105.7): obs/YYYY/MM/<model>_YYYYMMDDHH.csv, one row per airport
     and valid time looked up in step 2, with the report ReportSet.nearest gave. Written once, after the log
     file; a snapshot problem is printed and never blocks or changes the log file or the exit code.

A cycle is only issued if it is newer than every cycle already in the log, so a tracker never
holds an error from after a forecast it helped to make. A cycle that cannot be issued is recorded
in the state file with the reason, and the page says so. A cycle passed over because a later cycle
is already in the log is its own outcome: shown as before, but it does not fail the run (D104.4).
A network or file-not-there-yet problem (GFS or IEM) makes the cycle wait: it is tried again at every
run, and later cycles wait behind it, until the cycle is 20 hours old; from then on the problem is final
for that cycle and later cycles go on (D125.2). A guard failure is final at once and later cycles go
on. An IEM reply without the expected header is an observation fetch problem (D125.3). Each run prints
how many tracker lookups found no report (D125.3). Errors older than 7 days in the log are not used (a
gap that long is skipped, like a missing observation).

With an AIFS models folder (--aifs-models), a second pass then makes the GFS and AIFS blend (blend.py, D139). It
runs after the GFS pass has written its log, snapshot, state and page, and changes none of the first three; its
failures are caught and set the exit code only. Without the folder it does nothing and every output is as before.
"""

import argparse
import copy
import datetime as dt
import subprocess
import sys
from pathlib import Path

from . import baseline, config, dailymax, features, gfs, observations, page, prediction_log, tracker
from . import state as state_mod

AVAILABLE_AFTER = dt.timedelta(hours=4, minutes=10)    # D103.9: a run is used about cycle + 4 h 10 min
CATCH_UP = dt.timedelta(hours=48)                      # D139.9 (was 24, D103.9): any cycle of the past 48 hours not logged
GIVE_UP_AFTER = dt.timedelta(hours=20)                 # D125.2, D139.4: a fetch problem at this age or older is final
LOOKBACK = dt.timedelta(days=7)
HOUR = dt.timedelta(hours=1)
OBS_COLUMNS = ["airport", "valid_utc", "obs_c", "report_utc"]    # D105.7
# D125.3: the first line of every IEM reply to observations.iem_query (data=tmpc, data=dwpc, latlon, elev)
IEM_HEADER = "station,valid,lon,lat,elevation,tmpc,dwpc"


def utc_now():
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, second=0, microsecond=0)


def available_cycles(model, now, catch_up=CATCH_UP):
    """The cycles that started in the past `catch_up` and have arrived by `now`, in time order."""
    out = []
    t = (now - catch_up).replace(minute=0, second=0, microsecond=0)
    while t <= now:
        if t.hour in model.cycle_hours and t >= now - catch_up and t + AVAILABLE_AFTER <= now:
            out.append(t)
        t += HOUR
    return out


def code_commit():
    """The repo's HEAD commit, with '-dirty' if the working tree has changes."""
    here = Path(__file__).resolve().parent
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=here, capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=here, capture_output=True, text=True, check=True).stdout.strip()
        return head + ("-dirty" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


class Issued:
    def __init__(self, cycle, path, rows, applied, obs_requests, lookups):
        self.cycle, self.path, self.rows, self.applied, self.obs_requests = cycle, path, rows, applied, obs_requests
        self.lookups = lookups


def snapshot_path(root, model, cycle):
    """The observation snapshot, named like the cycle's log file (D105.7)."""
    return Path(root) / "obs" / f"{cycle:%Y}" / f"{cycle:%m}" / f"{model}_{cycle:%Y%m%d%H}.csv"


def write_snapshot(path, lookups):
    """Write the snapshot once (prediction_log's write-once rule): {(icao, valid): (obs or None, report
    time or None)} as rows sorted by airport and valid time; empty cells where there is no report.
    No forecast, baseline, b or error column."""
    rows = [[icao, prediction_log.iso(v), "" if o is None else repr(o), "" if t is None else prediction_log.iso(t)]
            for (icao, v), (o, t) in sorted(lookups.items())]
    prediction_log.write_once(path, OBS_COLUMNS, rows)
    return len(rows)


def pending_baselines(root, model_name, cycle, lookback=LOOKBACK):
    """The baseline rows of earlier logs at the same cycle hour: {(icao, lead): [(valid, baseline)]} with
    valid before the cycle."""
    out = {}
    for c, path in sorted(prediction_log.logged_cycles(root, model_name).items()):
        if c >= cycle or c < cycle - lookback or c.hour != cycle.hour:
            continue
        for r in prediction_log.read_log(path):
            if r["valid"] < cycle:
                out.setdefault((r["airport"], r["lead"]), []).append((r["valid"], r["baseline"]))
    return out


def check_iem_reply(text, station):
    """D125.3: a reply whose first line is not IEM_HEADER (an empty body, an error page) is an
    observation fetch problem, so the cycle waits (D125.2) instead of being issued with no updates.
    A header with no rows is a real reply: no report for any lookup."""
    first = text.split("\n", 1)[0].rstrip("\r")
    if first != IEM_HEADER:
        raise observations.ObsFetchError(f"{station}: IEM reply without the expected header: {first[:80]!r}")


def bring_trackers_up(root, model, airports, state, cycle, fetch_obs, stats):
    """Apply the arrived errors to every cell of this cycle hour, up to the cycle. Returns the number applied.
    Every (icao, valid) looked up, with what ReportSet.nearest gave, goes into stats["lookups"] (D105.7)."""
    lookups = stats.setdefault("lookups", {})
    pend = pending_baselines(root, model.name, cycle)
    applied = 0
    by_airport = {}
    for (icao, lead), rows in pend.items():
        cell = state.cell(icao, cycle.hour, lead)
        rows = [(v, b) for v, b in rows if cell.last_valid is None or v > cell.last_valid]
        if rows:
            by_airport.setdefault(icao, {})[lead] = rows
    for a in airports:
        leads = by_airport.get(a.icao)
        if not leads:
            continue
        valids = [v for rows in leads.values() for v, _ in rows]
        first_day = (min(valids) - dt.timedelta(days=1)).date()
        last_day = cycle.date()
        text = fetch_obs(a.station, first_day, last_day)
        stats["obs_requests"] += 1
        check_iem_reply(text, a.station)
        reports = observations.ReportSet.from_text(text, a.station, live=True)   # owner's ruling at the Step 6 stop
        for lead, rows in leads.items():
            errors = []
            for v, b in rows:
                o, t = reports.nearest(v)
                lookups[(a.icao, v)] = (o, t)
                if o is not None:
                    errors.append((v, o - b))
            applied += tracker.advance(state.cell(a.icao, cycle.hour, lead), errors, cycle)
    return applied


def build_cycle_rows(model, airports, cycle, cv):
    """{icao: {lead: (x, temp)}} for leads 3 to 48 from the fetched cycle. Raises GuardStop if any
    feature is empty (a missing field): the cycle then issues nothing."""
    in_plan = set(range(model.first_lead, model.last_lead + 1))
    out = {}
    for a in airports:
        val = features.airport_values(a, cv.airport_view(a.icao), cv.status)
        per = {}
        for n in range(model.curve_first_lead, model.last_lead + 1):
            row, reason, _ = features.build_row(a, cycle, n, in_plan, val, cv.status)
            x = features.feature_vector(row)
            if x is None:
                raise gfs.GuardStop(f"{a.icao} lead {n}: features empty ({', '.join(sorted(set(reason.values())))})")
            per[n] = (x, row["temperature_grib_c"])
        out[a.icao] = per
    return out


def issue_cycle(root, model, airports, models, state, cycle, now, commit, fetch_gfs, fetch_obs):
    """Issue one cycle: write its log file and advance `state` in place. Raises gfs.GuardStop,
    gfs.FetchError or observations.ObsFetchError, leaving `state` as the caller passed it only if the
    caller passed a copy (run() does)."""
    cv = fetch_gfs(model, airports, cycle)
    per = build_cycle_rows(model, airports, cycle, cv)
    stats = {"obs_requests": 0, "lookups": {}}
    applied = bring_trackers_up(root, model, airports, state, cycle, fetch_obs, stats)
    version = model.version_of(cycle)
    rows = []
    for a in airports:
        for n in range(model.curve_first_lead, model.last_lead + 1):
            x, temp = per[a.icao][n]
            base = models.baseline(a.icao, cycle.hour, n, x, temp)
            b = state.cell(a.icao, cycle.hour, n).b
            rows.append({"airport": a.icao, "cycle": cycle, "lead": n, "valid": cycle + n * HOUR, "raw_gfs": temp,
                         "baseline": base, "b": b, "corrected": base + b, "gfs_version": version,
                         "model_sha256": models.manifest_sha, "code_commit": commit, "issued": now})
    path = prediction_log.log_path(root, model.name, cycle)
    prediction_log.write_log(path, rows)
    state.last_cycle = cycle
    return Issued(cycle, path, rows, applied, stats["obs_requests"], stats["lookups"])


def run(root, models_dir, now=None, model_name="gfs", latest_only=False, commit=None, fetch_gfs=None,
        fetch_obs=None, write_page=True, log=print, models=None, aifs_models=None, fetch_aifs=None):
    """One run. Returns a dict: issued (cycles), stopped ([(cycle, reason)]: should have issued and did not),
    out_of_order ([(cycle, reason)]: passed over because a later cycle is already in the log, D104.4),
    waiting ((cycle, why) or None), skipped (cycles already done), snapshot_problems ([(cycle, why)]: the
    observation snapshot was not written; this sets no exit code, D105.7), blend (the blend pass's result, or
    None when it did not run). `models` replaces the folder of frozen models (tests only). aifs_models: the folder
    of monthly AIFS models (D139.3), or None for no blend pass."""
    now = now or utc_now()
    model = config.get_model(model_name)
    airports = config.load_airports(model)
    fetch_gfs = fetch_gfs or (lambda m, a, c: gfs.fetch_cycle(m, a, c))
    fetch_obs = fetch_obs or (lambda st, d1, d2: observations.fetch_reports(st, d1, d2))
    kept_replies = []       # (station, first day, last day, text): the blend pass uses them again

    def fetch_and_keep(station, first_day, last_day):
        text = fetch_obs(station, first_day, last_day)
        kept_replies.append((station, first_day, last_day, text))
        return text

    commit = commit or code_commit()
    models = models or baseline.ModelSet(models_dir, model_name)
    state = state_mod.load_state(root, model_name)
    result = {"issued": [], "stopped": [], "out_of_order": [], "waiting": None, "skipped": [],
              "snapshot_problems": [], "lookups": 0, "no_report": 0, "blend": None}

    cycles = available_cycles(model, now)
    if latest_only and cycles:
        cycles = cycles[-1:]
    for cycle in cycles:
        logged = prediction_log.logged_cycles(root, model_name)
        if cycle in logged or cycle in state.stopped():
            result["skipped"].append(cycle)
            continue
        if logged and cycle < max(logged):
            reason = "not issued: a later cycle is already in the log (tracker order)"
            state.add_stop(cycle, reason, now)
            result["out_of_order"].append((cycle, reason))
            log(f"{cycle:%Y-%m-%dT%H}z: {reason}")
            continue
        work = copy.deepcopy(state)
        try:
            issued = issue_cycle(root, model, airports, models, work, cycle, now, commit, fetch_gfs, fetch_and_keep)
        except gfs.GuardStop as e:
            reason = f"guard stop: {e}"
            state.add_stop(cycle, reason, now)
            result["stopped"].append((cycle, reason))
            log(f"{cycle:%Y-%m-%dT%H}z: ISSUED NOTHING. {reason}")
            continue
        except (gfs.FetchError, observations.ObsFetchError) as e:
            if now - cycle >= GIVE_UP_AFTER:
                reason = f"fetch problem, gave up after 20 hours: {e}"
                state.add_stop(cycle, reason, now)
                result["stopped"].append((cycle, reason))
                log(f"{cycle:%Y-%m-%dT%H}z: ISSUED NOTHING. {reason}")
                continue
            result["waiting"] = (cycle, str(e))
            log(f"{cycle:%Y-%m-%dT%H}z: issued nothing yet, will try again: {e}")
            break
        state = work
        state_mod.save_state(root, state)
        result["issued"].append(cycle)
        no_report = sum(1 for o, _ in issued.lookups.values() if o is None)
        result["lookups"] += len(issued.lookups)
        result["no_report"] += no_report
        log(f"{cycle:%Y-%m-%dT%H}z: issued {len(issued.rows)} rows to {issued.path}; errors applied "
            f"{issued.applied}; IEM requests {issued.obs_requests}; lookups with no report {no_report} of "
            f"{len(issued.lookups)}")
        try:
            n = write_snapshot(snapshot_path(root, model_name, cycle), issued.lookups)
            log(f"{cycle:%Y-%m-%dT%H}z: observation snapshot {n} rows")
        except Exception as e:      # D105.7: never blocks or changes the log file
            result["snapshot_problems"].append((cycle, repr(e)))
            log(f"{cycle:%Y-%m-%dT%H}z: OBSERVATION SNAPSHOT NOT WRITTEN: {e!r}")
    log(f"tracker lookups with no report: {result['no_report']} of {result['lookups']}")     # D125.3
    state.last_run = {"at": state_mod.iso(now), "status": ("waiting" if result["waiting"] else
                                                          "stopped" if result["stopped"] else "ok")}
    state_mod.save_state(root, state)
    if write_page:
        page.write_page(root, model, airports, state, now)
    if aifs_models is None:
        log("blend: no AIFS models folder given, so no blend")
    else:
        result["blend"] = blend_pass(root, model, airports, state, now, commit, aifs_models, fetch_aifs, fetch_obs,
                                     kept_replies, write_page, log)
    return result


def blend_pass(root, model, airports, state, now, commit, aifs_models, fetch_aifs, fetch_obs, kept_replies, write_page, log):
    """The blend pass (blend.run_pass), then the page again with the blend on it. Everything the GFS pass writes is
    already written; nothing raised here gets out (D139.4). blend is imported here for the same reason."""
    result = {"issued": [], "stopped": [], "waiting": None, "error": None}
    try:
        from . import blend
        replies = blend.Replies(fetch_obs, check_iem_reply)
        for station, first_day, last_day, text in kept_replies:
            replies.kept.setdefault(station, []).append((first_day, last_day, text))
        result = blend.run_pass(root, aifs_models, model.name, now, commit, replies, CATCH_UP, GIVE_UP_AFTER, LOOKBACK,
                                fetch_aifs, log)
        if write_page:
            page.write_page(root, model, airports, state, now, blend=blend.page_view(root, model.name, result))
    except Exception as e:      # noqa: BLE001
        result["error"] = result["error"] or repr(e)
        log(f"blend: UNEXPECTED ERROR: {e!r}")
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description="Issue every GFS cycle of the past 48 hours that is not yet logged.")
    ap.add_argument("--root", required=True, help="folder holding log/, state/ and site/")
    ap.add_argument("--models", required=True, help="folder with the product models and their manifest")
    ap.add_argument("--model", default="gfs")
    ap.add_argument("--now", help="UTC time YYYY-MM-DDTHH:MM (default: the clock)")
    ap.add_argument("--latest-only", action="store_true", help="only the latest available cycle (the dry run)")
    ap.add_argument("--commit", help="the code commit to write in the log (default: git HEAD of this package)")
    ap.add_argument("--aifs-models", help="folder with the monthly AIFS models, one folder per month (D139.3); without "
                                         "it there is no blend")
    a = ap.parse_args(argv)
    now = dt.datetime.strptime(a.now, "%Y-%m-%dT%H:%M") if a.now else utc_now()
    res = run(Path(a.root), Path(a.models), now, a.model, a.latest_only, a.commit,
              aifs_models=Path(a.aifs_models) if a.aifs_models else None)
    print(f"issued {len(res['issued'])}, stopped {len(res['stopped'])}, not issued (tracker order) "
          f"{len(res['out_of_order'])}, waiting {res['waiting'] is not None}, already done {len(res['skipped'])}")
    bl = res["blend"]
    if bl is not None:
        print(f"blend: made {len(bl['issued'])}, stopped {len(bl['stopped'])}, waiting {bl['waiting'] is not None}, "
              f"error {bl['error'] is not None}")
    # D104.4: 3 for a cycle that should have issued and did not (a guard stop, or a fetch that never
    # succeeded by 20 hours, D125.2), 2 for a fetch still waiting; a tracker-order skip sets no failing
    # code. The workflow fails the job on any code other than 0 and 2 (D125.3).
    # The blend (D139.4): 4 for an unexpected error, 3 for a guard stop or a give-up, 2 while it waits;
    # the GFS pass's own failing code comes first.
    if res["stopped"]:
        return 3
    if bl is not None and bl["error"]:
        return 4
    if bl is not None and bl["stopped"]:
        return 3
    if res["waiting"] or (bl is not None and bl["waiting"]):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
