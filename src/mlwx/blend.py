"""The live GFS and AIFS blend: a second output of the live tool, under test (DECISIONS D139).

The runner calls run_pass after the GFS pass has written everything it writes. The pass takes each cycle that has a GFS
log file, is newer than the newest blend file and started in the past 48 hours, in time order. If there is no blend file
yet, it starts at the newest cycle in the GFS log. For each cycle and airport:

  1. fetch the AIFS cycle (aifs.fetch_cycle) and build its rows; a file not there yet makes the cycle wait;
  2. bring the AIFS trackers and the daily maximum's tracker up to the cycle, from earlier blend files' rows whose
     observation has arrived and is valid before the cycle starts (tracker.advance: weight 0.02, each error once);
  3. AIFS curve = the month's model's baseline + its tracker's b; at each 6-hourly step the shift is the plain average
     of the GFS and AIFS curves minus the GFS curve; between steps it is a straight line in lead, and leads 3 to 5 use
     lead 6's; blend = the logged GFS curve (`corrected`) + shift (SPEC 11.3, D136.4);
  4. the daily maximum = the highest hourly blend value over a local day wholly inside the curve, plus b_max, a running
     correction with one tracker per airport (D139.7, chosen in session 143): its errors are the observed maximum minus
     the read-off, each day from D98.10(b)'s cycle, used only once the day's last hour is before the cycle;
  5. write three files, each once: aifs/ (the input rows, for later refits), blend/ max_ and blend/ blend_.

Late or missing AIFS (D139.4): a fetch problem waits, and later blend cycles wait behind it, until the cycle is 20 hours
old; then it is final. A guard failure is final at once. The reason goes into state/tracker_blend.json. Nothing is filled
and no older AIFS run is used. An airport whose AIFS models are below the row floor this month has no blend (D139.3).

The pass writes only under blend/ and aifs/ and its own state file. It never touches log/, obs/ or state/tracker_gfs.json,
and it lets no exception out: the runner turns its result into an exit code.
"""

import copy
import csv
import datetime as dt
import re
from pathlib import Path

from . import aifs, aifs_refit, dailymax, gfs, observations, prediction_log, tables, tracker
from . import state as state_mod

HOUR = dt.timedelta(hours=1)
NAME = "blend"                                  # the state file: state/tracker_blend.json
COLUMNS = ["airport", "cycle_utc", "lead", "valid_utc", "raw_gfs", "gfs_curve", "raw_aifs", "aifs_baseline", "aifs_b",
           "aifs_curve", "shift", "blend", "gfs_version", "aifs_version", "aifs_process", "models_month",
           "models_sha256", "code_commit", "issued_utc"]
MAX_COLUMNS = ["airport", "cycle_utc", "local_date", "first_lead", "last_lead", "read_off", "b_max", "maximum", "issued_utc"]
_FILE = re.compile(r"^blend_(\d{10})\.csv$")


# ------------------------------------------------------------------ the method (SPEC 11.3; ports of session 140)

def plain_average(g, f):
    return (g + f) / 2


def steps_needed(n):
    """D136.4(b): the 6-hourly steps the shift at lead n depends on."""
    if n < 6:
        return (6,)
    a = 6 * (n // 6)
    return (a,) if n == a else (a, a + 6)


def shift_at(n, shifts):
    """The shift at lead n from {step: shift}; None if a step it needs is missing (never filled)."""
    need = steps_needed(n)
    if any(shifts.get(s) is None for s in need):
        return None
    if len(need) == 1:
        return shifts[need[0]]
    a, b = need
    return shifts[a] + (shifts[b] - shifts[a]) * (n - a) / 6


def hourly_blend(gfs_curve, aifs_curve):
    """{lead: (shift, blend)} of one cycle at one airport, from {lead: value} of the two curves. (None, None) where a
    step is missing."""
    shifts = {n: plain_average(gfs_curve[n], f) - gfs_curve[n] for n, f in aifs_curve.items()}
    out = {}
    for n, g in gfs_curve.items():
        s = shift_at(n, shifts)
        out[n] = (s, None if s is None else g + s)
    return out


# ------------------------------------------------------------------ the files

def _path(root, folder, name, cycle):
    return Path(root) / folder / f"{cycle:%Y}" / f"{cycle:%m}" / f"{name}_{cycle:%Y%m%d%H}.csv"


def blend_path(root, cycle):
    return _path(root, "blend", "blend", cycle)


def max_path(root, cycle):
    return _path(root, "blend", "max", cycle)


def aifs_path(root, cycle):
    return _path(root, "aifs", "aifs", cycle)


def blend_cycles(root):
    """{cycle: path} of the blend files, from their names."""
    out = {}
    for p in (Path(root) / "blend").glob("*/*/blend_*.csv"):
        m = _FILE.match(p.name)
        if m:
            out[dt.datetime.strptime(m.group(1), "%Y%m%d%H")] = p
    return out


def _read(path, columns):
    with open(path, newline="") as f:
        rd = csv.DictReader(f)
        if rd.fieldnames != columns:
            raise ValueError(f"{path}: not the expected columns")
        return list(rd)


def read_blend(path):
    return _read(path, COLUMNS)


def read_max(path):
    return _read(path, MAX_COLUMNS)


def _write_all(files):
    """Write the cycle's files, each once; if one fails, the ones this call wrote are taken away again, so the cycle
    can be tried again. An existing file is never touched."""
    done = []
    try:
        for path, columns, rows in files:
            prediction_log.write_once(path, columns, rows)
            done.append(path)
    except BaseException:
        for path in done:
            path.unlink()
        raise


# ------------------------------------------------------------------ what the trackers still have to learn

class Pending:
    """Rows of earlier blend files whose errors may now be used: leads[icao][lead] = [(valid, AIFS baseline)] at the
    same cycle hour, and days[icao] = [(the day's hours, read-off)], each day from its D98.10(b) cycle."""

    def __init__(self):
        self.leads, self.days = {}, {}


def pending(root, cycle, zones, lookback):
    """What the blend files of the past `lookback` hold for this cycle. zones: {icao: time zone}."""
    out = Pending()
    for c, path in sorted(blend_cycles(root).items()):
        if not cycle - lookback <= c < cycle:
            continue
        if c.hour == cycle.hour:
            for r in read_blend(path):
                valid = prediction_log.parse_time(r["valid_utc"])
                if r["aifs_baseline"] and valid < cycle:
                    out.leads.setdefault(r["airport"], {}).setdefault(int(r["lead"]), []).append(
                        (valid, float(r["aifs_baseline"])))
        for r in read_max(max_path(root, c)):
            if r["airport"] not in zones:
                continue
            start, _, hours = dailymax.local_day(dt.date.fromisoformat(r["local_date"]), zones[r["airport"]])
            if dailymax.day_cycle(start) == c and hours[-1] < cycle:
                out.days.setdefault(r["airport"], []).append((hours, float(r["read_off"])))
    return out


def max_cell(state, icao):
    """The daily maximum's one tracker at an airport (D139.7(c))."""
    return state.cells.setdefault(f"{icao}|max", tracker.Cell())


def observed_max(hours, reports):
    """D98.10(a): the highest observation over the day's hours, or None if more than two hours have none."""
    vals = [o for o in (reports.nearest(h)[0] for h in hours) if o is not None]
    return max(vals) if dailymax.usable_day(len(hours), len(vals)) else None


def advance_trackers(state, icao, cycle, leads, days, get_reports):
    """Apply the errors that have arrived. get_reports(first valid time, last valid time) gives the airport's reports,
    with .nearest(hour); it is not called when nothing is new. Returns the number of errors applied."""
    cells = {n: state.cell(icao, cycle.hour, n) for n in aifs.STEPS}
    mx = max_cell(state, icao)
    leads = {n: [(v, b) for v, b in rows if cells[n].last_valid is None or v > cells[n].last_valid]
             for n, rows in leads.items()}
    days = [(hours, m) for hours, m in days if mx.last_valid is None or hours[-1] > mx.last_valid]
    needed = [v for rows in leads.values() for v, _ in rows] + [h for hours, _ in days for h in (hours[0], hours[-1])]
    if not needed:
        return 0
    reports, applied = get_reports(min(needed), max(needed)), 0
    for n, rows in leads.items():
        errors = [(v, o - b) for v, b in rows for o in (reports.nearest(v)[0],) if o is not None]
        applied += tracker.advance(cells[n], errors, cycle)
    errors = [(hours[-1], o - m) for hours, m in days for o in (observed_max(hours, reports),) if o is not None]
    return applied + tracker.advance(mx, errors, cycle)


# ------------------------------------------------------------------ one airport, one cycle

def airport_step(state, icao, zone, cycle, gfs_curve, baselines):
    """The live step, after advance_trackers. gfs_curve: {lead: the logged corrected value}; baselines: {step: AIFS
    baseline}. Returns ({lead: dict}, [daily maximum dicts])."""
    b = {n: state.cell(icao, cycle.hour, n).b for n in baselines}
    line = hourly_blend(gfs_curve, {n: base + b[n] for n, base in baselines.items()})
    rows = {n: {"aifs_baseline": baselines.get(n), "aifs_b": b.get(n),
                "aifs_curve": baselines[n] + b[n] if n in baselines else None, "shift": s, "blend": v}
            for n, (s, v) in line.items()}
    curve, b_max = {cycle + n * HOUR: r["blend"] for n, r in rows.items()}, max_cell(state, icao).b
    maxima = []
    for d, hours in dailymax.days_inside(cycle, zone, min(gfs_curve), max(gfs_curve)):
        m = dailymax.read_off(hours, curve)
        if m is not None:
            maxima.append({"date": d, "first_lead": int((hours[0] - cycle) / HOUR), "last_lead": int((hours[-1] - cycle) / HOUR),
                           "read_off": m, "b_max": b_max, "maximum": m + b_max})
    return rows, maxima


def issue_cycle(root, state, cycle, airports, log_rows, aifs_rows, models, reports_for, lookback, now, commit):
    """Issue one cycle: advance `state` in place (the caller passes a copy) and write the three files. aifs_rows is
    aifs.build_rows' output; reports_for(airport, first, last) gives an airport's reports. Returns (rows written, daily
    maxima written, errors applied, airports without models)."""
    by_airport = {}
    for r in log_rows:
        by_airport.setdefault(r["airport"], {})[r["lead"]] = r
    pend = pending(root, cycle, {a.icao: a.time_zone for a in airports}, lookback)
    out, out_max, applied, without = [], [], 0, []
    stamp, issued = prediction_log.iso(cycle), prediction_log.iso(now)
    for a in airports:
        if a.icao not in models.fitted:
            without.append(a.icao)
            continue
        log, arows = by_airport[a.icao], aifs_rows[a.icao]
        applied += advance_trackers(state, a.icao, cycle, pend.leads.get(a.icao, {}), pend.days.get(a.icao, []),
                                    lambda first, last, a=a: reports_for(a, first, last))
        base = {n: models.baseline(a.icao, cycle.hour, n, aifs.vector(r), r["temp"]) for n, r in arows.items()}
        rows, maxima = airport_step(state, a.icao, a.time_zone, cycle, {n: r["corrected"] for n, r in log.items()}, base)
        version = aifs.version_label(cycle)
        process = "+".join(sorted({p for r in arows.values() for p in r["process"].split("+")}))
        for n in sorted(rows):
            r, g = rows[n], log[n]
            out.append([a.icao, stamp, str(n), prediction_log.iso(cycle + n * HOUR), repr(g["raw_gfs"]), repr(g["corrected"])]
                       + [tables.fmt(v) for v in (arows[n]["temp"] if n in arows else None, r["aifs_baseline"], r["aifs_b"],
                                                  r["aifs_curve"], r["shift"], r["blend"])]
                       + [g["gfs_version"], version, process, models.month, models.manifest_sha, commit, issued])
        out_max += [[a.icao, stamp, m["date"].isoformat(), str(m["first_lead"]), str(m["last_lead"]), repr(m["read_off"]),
                     repr(m["b_max"]), repr(m["maximum"]), issued] for m in maxima]
    inputs = [[r["airport"], stamp, str(n), prediction_log.iso(r["valid"])] + [tables.fmt(r[c]) for c in aifs.ROW_COLUMNS[4:]]
              for a in airports for n, r in sorted(aifs_rows[a.icao].items())]
    _write_all([(aifs_path(root, cycle), aifs.ROW_COLUMNS, inputs), (max_path(root, cycle), MAX_COLUMNS, out_max),
                (blend_path(root, cycle), COLUMNS, out)])          # the blend file last: it marks the cycle as done
    state.last_cycle = cycle
    return len(out), len(out_max), applied, without


# ------------------------------------------------------------------ the pass

class Replies:
    """The run's IEM replies: the ones the GFS pass fetched are used again when they cover the days asked for."""

    def __init__(self, fetch, check):
        self.fetch, self.check, self.kept, self.requests = fetch, check, {}, 0

    def recorded(self, station, first_day, last_day):
        """The fetcher the GFS pass is given: the same call, with the reply kept."""
        text = self.fetch(station, first_day, last_day)
        self.kept.setdefault(station, []).append((first_day, last_day, text))
        return text

    def reports(self, station, first_day, last_day):
        for d1, d2, text in self.kept.get(station, []):
            if d1 <= first_day and last_day <= d2:
                try:
                    self.check(text, station)
                except observations.ObsFetchError:
                    continue                                       # not a real reply: ask again
                return observations.ReportSet.from_text(text, station, live=True)
        self.requests += 1
        text = self.recorded(station, first_day, last_day)
        self.check(text, station)
        return observations.ReportSet.from_text(text, station, live=True)


def due_cycles(root, model_name, state, now, catch_up):
    """(the cycles to do, in time order; the cycles now too old, which have to be recorded as stopped)."""
    logged, done, stopped = prediction_log.logged_cycles(root, model_name), blend_cycles(root), state.stopped()
    if not logged:
        return [], []
    todo = [c for c in sorted(logged) if c > max(done)] if done else [max(logged)]
    todo = [c for c in todo if c not in stopped]
    return [c for c in todo if c >= now - catch_up], [c for c in todo if c < now - catch_up]


def run_pass(root, models_root, model_name, now, commit, replies, catch_up, give_up_after, lookback, fetch_aifs=None,
             log=print):
    """The blend pass of one run. Never raises an Exception. Returns {"issued": [cycles], "stopped": [(cycle, reason)],
    "waiting": (cycle, why) or None, "error": text or None}."""
    result = {"issued": [], "stopped": [], "waiting": None, "error": None}
    try:
        _run_pass(result, root, models_root, model_name, now, commit, replies, catch_up, give_up_after, lookback,
                  fetch_aifs or aifs.fetch_cycle, log)
    except Exception as e:      # noqa: BLE001  (D139.4: nothing here may touch the GFS pass's outputs or stop the run)
        result["error"] = repr(e)
        log(f"blend: UNEXPECTED ERROR: {e!r}")
    return result


def _run_pass(result, root, models_root, model_name, now, commit, replies, catch_up, give_up_after, lookback, fetch_aifs, log):
    state = state_mod.load_state(root, NAME)
    airports = aifs.load_airports()

    def stop(cycle, reason):
        state.add_stop(cycle, reason, now)
        result["stopped"].append((cycle, reason))
        log(f"blend {cycle:%Y-%m-%dT%H}z: NO BLEND. {reason}")

    def reports_for(a, first, last):
        return replies.reports(a.station, (first - aifs.HOUR).date(), (last + aifs.HOUR).date())

    todo, too_old = due_cycles(root, model_name, state, now, catch_up)
    for cycle in too_old:
        stop(cycle, f"no blend was made within {catch_up / HOUR:.0f} hours")
    status = "ok"
    try:
        for cycle in todo:
            work = copy.deepcopy(state)
            before = replies.requests
            try:
                models = aifs_refit.models_for(models_root, cycle)
                if models is None:
                    raise ValueError(f"no AIFS models for {cycle:%Y-%m} or earlier in {models_root}")
                rows = aifs.build_rows(airports, fetch_aifs(airports, cycle))
                if any(set(r) != set(aifs.STEPS) for r in rows.values()):
                    raise gfs.GuardStop("AIFS: a step is missing")
                n, n_max, applied, without = issue_cycle(
                    root, work, cycle, airports, prediction_log.read_log(prediction_log.logged_cycles(root, model_name)[cycle]),
                    rows, models, reports_for, lookback, now, commit)
            except gfs.GuardStop as e:
                stop(cycle, f"guard stop: {e}")
                continue
            except (gfs.FetchError, observations.ObsFetchError) as e:
                if now - cycle >= give_up_after:
                    stop(cycle, f"fetch problem, gave up after {give_up_after / HOUR:.0f} hours: {e}")
                    continue
                result["waiting"] = (cycle, str(e))
                log(f"blend {cycle:%Y-%m-%dT%H}z: no blend yet, will try again: {e}")
                break
            state = work
            state_mod.save_state(root, state)
            result["issued"].append(cycle)
            log(f"blend {cycle:%Y-%m-%dT%H}z: {n} rows, {n_max} daily maxima, models of {models.month}; errors applied "
                f"{applied}; IEM requests {replies.requests - before}"
                + (f"; no models at {', '.join(without)}" if without else ""))
        status = "waiting" if result["waiting"] else "stopped" if result["stopped"] else "ok"
    except Exception:
        status = "error"
        raise
    finally:
        state.last_run = {"at": state_mod.iso(now), "status": status}
        state_mod.save_state(root, state)


# ------------------------------------------------------------------ the page

def page_view(root, model_name, result):
    """What the page shows for the newest cycle in the GFS log: {"rows": {icao: {valid: blend}}, "max": {icao: {local
    date: maximum}}, "why": None, or why there is no blend, "month": the month of the AIFS models used ("YYYY-MM"), or
    None}. None if no cycle is logged."""
    logged = prediction_log.logged_cycles(root, model_name)
    if not logged:
        return None
    latest, view = max(logged), {"rows": {}, "max": {}, "why": None, "month": None}
    path = blend_cycles(root).get(latest)
    if path is not None:
        for r in read_blend(path):
            view["rows"].setdefault(r["airport"], {})[prediction_log.parse_time(r["valid_utc"])] = float(r["blend"])
            view["month"] = r["models_month"]                    # one month per cycle
        for r in read_max(max_path(root, latest)):
            view["max"].setdefault(r["airport"], {})[dt.date.fromisoformat(r["local_date"])] = float(r["maximum"])
        return view
    stops = {state_mod.parse(s["cycle"]): s["reason"] for s in state_mod.load_state(root, NAME).stops}
    if latest in stops:
        view["why"] = stops[latest]
    elif result["waiting"] is not None:
        view["why"] = "the AIFS files or the observations are not there yet; it is tried again at the next run"
    else:
        view["why"] = "the blend step failed in this run"
    return view
