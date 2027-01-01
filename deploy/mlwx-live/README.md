# MLwx-live

A corrected temperature forecast, issued automatically for every new GFS run, with an
append-only record of what was issued.

**Version 1** (GFS only). For each GFS run (00, 06, 12 and 18 UTC) it issues, for 49 airports:

- a corrected 2 m air temperature for every whole hour from 3 to 48 hours ahead (the curve); and
- for each local calendar day that lies wholly inside those hours, the day's maximum, read off the
  curve.

The correction is a model fitted once on GFS version 16 data up to 31 July 2026 and then frozen (no
retraining), plus a running correction for drifting bias that uses only observations already in when
a run starts.

**A second output, under test: the blend.** For the same runs and airports it also issues the average of the
corrected GFS curve and a corrected forecast from ECMWF's AIFS model, in files of its own (see below). It
does not change version 1's forecast in any way.

**No accuracy figure is computed or shown here,** for either output. The tests of the live forecasts were
written down before any of them was scored: version 1's in DECISIONS D105.5 and the blend's in D139.11, in
the MLwx repo.

## The prediction log

`log/YYYY/MM/gfs_YYYYMMDDHH.csv`: one file per GFS run, for all airports, written once.
**A file in `log/` is never edited.** A correction would be a new file. The git history is the proof:
every file is added in a commit made by the automated run, with the time it was issued in the file.

| column | meaning |
|---|---|
| `airport` | ICAO code |
| `cycle_utc` | start time of the GFS run |
| `lead` | hours ahead (3 to 48) |
| `valid_utc` | the hour being forecast (`cycle_utc` + `lead`) |
| `raw_gfs` | GFS's 2 m temperature at the airport, adjusted for the height difference between the model grid and the airport |
| `baseline` | the frozen model's forecast |
| `b` | the running bias correction at that moment (0 until errors arrive) |
| `corrected` | `baseline` + `b`: the forecast |
| `gfs_version` | GFS version of the run (v16 until the first v17 run is recorded) |
| `model_sha256` | SHA-256 of the manifest of the frozen models used |
| `code_commit` | the commit of the MLwx code that made the row |
| `issued_utc` | when the row was made |

If anything is wrong with a run's data, that run issues **nothing**: there is no file for it, and the
page says so. Nothing is ever filled in.

If the data cannot be fetched yet (a GFS file not there yet, a network error, or an observation reply
from IEM that is empty or is not the expected table), the GFS run waits. Every later scheduled run
tries it again, and later GFS runs wait behind it so that runs are always issued in time order. Once
a GFS run is 20 hours old, a fetch problem is final: that run issues nothing and later runs go on. A
problem with the data itself (a GRIB message that is not what the code expects) is final at once.

## The observation snapshot

`obs/YYYY/MM/gfs_YYYYMMDDHH.csv`: for each issued run, named like its log file, the observations the
bias trackers looked up for that run. One row per airport and valid time, sorted by airport and valid
time. Written once, after the log file, and never edited. A run with nothing to look up gets a file
with only the header. A problem writing it never blocks or changes the log file; it is shown in the
run's output.

| column | meaning |
|---|---|
| `airport` | ICAO code |
| `valid_utc` | the hour looked up |
| `obs_c` | the observed temperature (deg C) of the routine report nearest that hour within 15 minutes; empty if none |
| `report_utc` | the time of that report; empty if none |

It holds no forecast and no error.

## The blend (under test)

Made after version 1's files are written, for each GFS run in `log/`, from the AIFS run that starts at the
same time. The AIFS forecast is corrected by models refitted every month, plus a running correction for
drifting bias. At the hours AIFS gives (6, 12, ... 48) the blend is the plain average of the two corrected
forecasts. Between them, the difference from the GFS curve is a straight line; at hours 3 to 5 it is hour
6's. Three files per run, each written once and **never edited**:

`blend/YYYY/MM/blend_YYYYMMDDHH.csv`, the blend, hour by hour:

| column | meaning |
|---|---|
| `airport`, `cycle_utc`, `lead`, `valid_utc` | as in the prediction log |
| `raw_gfs`, `gfs_curve` | `raw_gfs` and `corrected`, copied from the prediction log |
| `raw_aifs` | AIFS's 2 m temperature at the airport, adjusted for height; this column and the next three are empty between AIFS's hours |
| `aifs_baseline` | the month's AIFS model's forecast |
| `aifs_b` | the running bias correction at that moment |
| `aifs_curve` | `aifs_baseline` + `aifs_b` |
| `shift` | the blend minus the GFS curve |
| `blend` | `gfs_curve` + `shift`: the forecast |
| `gfs_version`, `aifs_version`, `aifs_process` | the versions of the two weather models, and AIFS's own process number |
| `models_month`, `models_sha256` | which month's AIFS models were used, and the SHA-256 of their manifest |
| `code_commit`, `issued_utc` | as in the prediction log |

`blend/YYYY/MM/max_YYYYMMDDHH.csv`, the daily maxima: `airport`, `cycle_utc`, `local_date`, the day's
`first_lead` and `last_lead`, `read_off` (the highest blend value over the day), `b_max` (a running
correction), `maximum` (`read_off` + `b_max`: the forecast) and `issued_utc`.

`aifs/YYYY/MM/aifs_YYYYMMDDHH.csv`: the AIFS inputs of that run at all 49 airports, kept for the monthly
refits. It holds no observation.

**Late or missing AIFS.** Version 1's forecast never waits for AIFS. The blend does: every later run tries it
again, and later blends wait behind it, until the GFS run is 20 hours old. After that, that run has no blend,
and `state/tracker_blend.json` says why. Nothing is filled in and no older AIFS run is used. An airport with
too few past AIFS forecasts to fit its models has no blend that month.

**Which month's models.** The AIFS models are refitted at the start of every month in the private repository.
A run uses the newest month's models that are there when its blend is made and whose month had begun when the
run started. If a refit is late, the month before's are used; `models_month` and the page say so.

## The page

For each airport the page shows the latest run's raw GFS and corrected curves and the daily maxima.
At 12 airports it also shows a shaded band around the corrected curve, and a range beside each
daily maximum: where the temperature is expected to fall about 8 times in 10, built from the
method's past errors up to 31 July 2026 and then frozen. The ranges are **not yet verified**: they
are being tested on this season's forecasts, by a test written down before any of them was scored.
They are worked out when the page is built and are not in the log, so no logged value changes. If
the ranges file is missing or is not the frozen one, the page shows no range and says so.

The blend is a third line on the chart and a "Blend max" column, labelled as under test. A note names the
month of the AIFS models used. If the latest run has no blend, one line says why. The ranges belong to the
corrected GFS curve, not to the blend.

## The other folders

- `state/tracker_gfs.json`: where each bias tracker had got to (b, the last valid time applied, the
  count), the runs that issued nothing and why, and the last run's time and status. A cache; the log
  is the record. Committed when anything in it changes besides the last run's time.
- `state/tracker_blend.json`: the same for the blend: its AIFS and daily maximum trackers, the runs that have
  no blend and why, and the last run's time and status.
- `.gitignore`: files that are never committed, including the temporary files a log or snapshot
  file is first written as (`*.partial`, `*.tmp`).
- `site/` is built by each run and published with GitHub Pages; it is not committed.
- `.github/workflows/live.yml`: the schedule (every hour at 15 and 40 minutes past, UTC; GitHub
  starts scheduled runs late or skips some; a GFS run is used from about 4 hours 10 minutes after it
  starts), plus a manual trigger. Each run checks out the latest `main`. If anything changed besides
  the last run's time in `state/`, the run commits `log/`, `obs/`, `blend/`, `aifs/` and `state/`,
  pushes, and publishes the page; otherwise it commits nothing and leaves the page as it was, so the page's build time
  shows the last run that changed something. The job fails if the push did not land on `main` (the
  page is then not published), or if the runner's exit code is anything other than 0 or 2: code 3
  when a GFS run should have issued and did not, or has no blend for good; code 4 when the blend step
  failed unexpectedly (version 1's forecast was issued); and code 1 or any other when the runner itself
  failed. Code 0 means a run was issued or nothing was due; code 2 means a GFS run, or its blend, is still waiting
  for its data and is tried again at the next run. Each run's output also says how many observation
  lookups found no report. The Python packages are cached between runs; the versions are the same.
- `requirements.txt`: the exact Python packages.

## The code

The code is not in this repo. Each run checks out
[MLwx](https://github.com/zadams03/MLwx) (`src/mlwx/`) at one **pinned commit**, named in the workflow
and written in every log row. The reasons for every design choice are in that repo's `DECISIONS.md`
(entries D103 and D139) and `SPEC.md` (sections 9 and 11).

## The models

The frozen models are one file, `gfs-models.tar`, kept as a Release in a **private** repository,
`zadams03/MLwx-models`. The models are the working product, so they are not public; the code, the
record of every decision, the prediction log and the page all stay public. The file is the same one
this repository once held as a public Release: same tag (`gfs-models-49`), same bytes, same SHA-256.

Each run downloads the file with a token kept in this repository's secret `MODELS_TOKEN`. The token
can only read that one private repository's contents and nothing else. If the secret is missing, the
run stops at once with a message saying so. The download is cached between runs, so it happens only
when the cache is empty. After the download the code checks the models against the fingerprint
(SHA-256) of their manifest held in the code; if they do not match, the run fails and issues nothing.
Every log row names that fingerprint in `model_sha256`.

The blend's AIFS models are in the same private repository, one Release per month (`aifs-models-YYYY-MM`).
Each run keeps the newest two months, read with the same token and cached. Nothing about them can stop a run
or change version 1's forecast: if they cannot be fetched, the newest ones in the cache are used. If there are
none at all, there is no blend, and the job is marked as failed after version 1's forecast is published.

Runs started by a pull request from someone outside need the owner's approval, so no outside
workflow can read the cache.

## GFS version 17

When NOAA starts running GFS version 17, the code keeps going only if every GRIB message still has the
identity the code expects (a check on every message); otherwise that run issues nothing. Rows from
version 17 are marked on the page as not validated: the models were fitted on version 16 data.
