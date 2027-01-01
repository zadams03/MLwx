# MLwx-models

Private. It holds the models of the live tool [MLwx-live](https://github.com/zadams03/MLwx-live), as
Releases, and the workflow that refits the AIFS models every month. The reasons for every choice are in the
MLwx repo's `DECISIONS.md` (D139, D140).

**A Release here is never changed, overwritten or deleted.** MLwx-live names the fingerprint (SHA-256) of the
models it used in every row it writes.

## The Releases

| tag | what it holds |
|---|---|
| `gfs-models-49` | `gfs-models.tar`: the GFS models, fitted once and frozen |
| `aifs-base-2026-12` | `aifs-base.tar`: the base tables. For 49 airports, every AIFS input row from 2025-02-26 00z to 2026-12-31 18z, and the observations up to 2026-07-31. Made once, by hand |
| `aifs-models-YYYY-MM` | one month's AIFS models: `aifs-models.tar`, and `aifs-inputs.tar` with everything they were fitted from after the base tables |

`aifs-models.tar` holds one folder, `YYYY-MM/`: one file per airport and cycle hour, `counts.csv` (how many
rows each model was fitted on), `refit.json` and `manifest.txt`. `aifs-inputs.tar` holds the observation
replies exactly as they came (`iem/`, listed in `requests.csv`), the AIFS rows used after the base tables
(`aifs/`), and `cycles.csv`: for each cycle after the base tables, where its rows came from and their SHA-256,
or why it is missing. The Release's notes give the month, the fingerprints, the code commit, the smallest
number of rows, and any missing cycle.

## The monthly refit

`.github/workflows/refit.yml` runs at 01:25, 07:25, 13:25 and 19:25 UTC on days 1 to 3 of every month, and by
hand. Once a month's Release is there, later runs end at their first step. The code is not here: each run
checks out [MLwx](https://github.com/zadams03/MLwx) at one pinned commit and runs `python -m mlwx.aifs_monthly`.

- **AIFS rows,** for each cycle, in this order: the base tables; the file MLwx-live wrote; the store (`aifs/`
  in this repo); a fetch from ECMWF's open data, which is then added to the store.
- **Observations** valid up to 2026-07-31 come from the base tables. Later ones are fetched fresh from IEM at
  every refit, and the replies are kept with the models, so a refit can be repeated exactly.
- **When something is missing,** nothing is filled. On day 1 a cycle that cannot be got makes the run fail, and
  the next run tries again. From day 2 the refit goes on without it, lists it in the notes, and the job is
  marked as failed so that the owner sees it, although the models are published. If the observations cannot be
  fetched, nothing is published.
- **Nothing is published** if any model would have fewer rows than in the month before.
- No error of any forecast is computed or shown.

By hand, the workflow takes two inputs: `month` (empty for the current one) and `check_cycle`, one AIFS cycle
to fetch first and compare with the base tables in every column; if it differs, the job stops. Scheduled runs
skip that check.

A red run says why in its last step: exit code 2, tried again at the next run; 3, fewer rows than the month
before; 4, published, but without the cycles the notes list; anything else, the refit itself failed.

## Repeating a month on another computer

Download both tars of the month into one folder, and unpack `aifs-base.tar` into another. Then, in the MLwx
repo:

    PYTHONPATH=src python -m mlwx.aifs_monthly --reproduce FOLDER --base BASE-FOLDER

It works offline, fits the month again and says PASS only if the row counts and the contents of every model
are equal.

## The files

- `aifs/YYYY/MM/aifs_YYYYMMDDHH.csv`: the store. One file per fetched cycle, for 49 airports, in the same form
  as MLwx-live's. Written once, never edited.
- `.github/workflows/refit.yml`, `requirements.txt` (the same versions as MLwx-live's), `.gitignore`.
