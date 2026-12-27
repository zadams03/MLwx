# Session 139b: a faster way to finish the second AIFS pull

Model: Sonnet. Network: Step 3's test days only (Google Cloud and ECMWF open data, about 0.7 GB).

This session records D135 and writes one new pull script. It fetches the same messages from Google's copy of ECMWF's open data first, with the AWS copy as the fallback, and saves each message as it arrives. Nothing is scored and no model is fitted.

## Read first

- `STATUS.md`; the live DECISIONS entries D134 (D134.6 and D134.9) and F183 (F183.6 to F183.8).
- SPEC section 2.
- `scripts/session139_aifs_pull.py`, in full.
- In `scripts/session135_aifs_pull.py`: `do_message`, `run_chunk`, `run_pull`, `write_meta`, `guard_url`. In `scripts/session113_comparison_pull.py`: `get`, `fetch_message`, `pmap`.

## Ground rules for this session

- No existing script is edited (D116.10).
- `../MLwx-aifs-pull` is read only. `../MLwx-aifs-pull2` is not written, and nothing there is moved: the owner's pull may be running into it. Never stop that process.
- Test downloads go into a folder under `$TMPDIR`.
- No em-dashes in new text. A failed check stops the session, except where a step says otherwise.
- Never run a step that depends on tests after a pipe that hides the tests' exit code (F183.9(3)).

## Steps

### Step 0. Preflight
HEAD is `84af4e3`; `git status --porcelain` shows only `?? docs/sessions/session-139b.md`; the suite gives 562 run, 1 skipped, 0 failures; no D135 or F184 opening line in either DECISIONS file; `scripts/session139_aifs_pull.py` has SHA-256 `ef2919e4e9a993f19db99636f1a50d35f434a5654497ab53c1dab22c28335393`.

### Step 1. Record D135
Copy the block between the two marker lines at the end of this prompt to the end of DECISIONS.md with `sed`, before any other edit (match the markers as whole lines; the markers are not copied; the block's first line is empty and is copied too). Check it byte-equal with `diff` and `cmp`, and 0 em-dashes.

### Step 2. The script
Write `scripts/session139b_aifs_pull.py`, importing session 139's script after checking its SHA-256. It reuses that script's airports, plans, guards, message checks and file forms, and replaces at run time only what D135.3 needs. One mode:

`--pull [--days ...] [--workers N] --outdir DIR`: as session 139's, with 8 workers by default.

What it must do:
1. **Source.** For each planned message, ask Google first: the plan's address with `https://ecmwf-forecasts.s3.eu-central-1.amazonaws.com/` replaced by `https://storage.googleapis.com/ecmwf-open-data/`, same path, same byte range. At most 2 tries, with a short wait. If the file is missing or both tries fail, use the plan's own AWS address, by session 113's `get` unchanged. Only these two hosts, and only the folder session 135's guard allows.
2. **Check on arrival.** A message's SHA-256 must equal the first pull's manifest for the same cycle, step, parameter and level. If Google's bytes differ, they are dropped and AWS is asked. If the AWS bytes differ too, the day fails with a clear message and nothing of that message is kept.
3. **Save as it arrives.** Each message's result (its values and its manifest row) is saved to one append-only file in the day's folder as soon as it passes its checks. When a day is tried again, in the same run or a later one, only the messages not yet saved are fetched. An incomplete last line, left by a stop, is ignored and that message is fetched again. The file is removed once the day's `done.txt` is written.
4. **Same finished files.** A finished day has the same files, columns and row order as session 139's, so its `--verify` runs on the folder unchanged. The plan and manifest keep the AWS address as the message's identity. One added file per day, `sources.csv.gz`, records which source served each message. A finished day without that file came from session 139's script, that is, from AWS.
5. **Resume.** Days with `done.txt` are skipped, whichever script made them. A day folder that session 139's script left unfinished is used as it stands.
6. `meta.txt` names both scripts with their SHA-256, both sources, and how many finished days have a `sources.csv.gz`.
7. The end-of-run line is as today ("failed chunks none"), followed by how many messages each source served.

Tests, `tests/test_session139b_pull.py`, offline with a made-up fetcher:
- Google is asked first; a missing file and two failures each go to AWS.
- Different bytes from Google go to AWS; different bytes from both fail the day and save nothing for that message.
- A day stopped partway and run again fetches only what is missing, and its finished files equal an uninterrupted run's in every column except `pulled_utc`.
- A cut-off last line is ignored.
- A day finished by session 139's script is skipped; an unfinished one is completed.
- No address outside the two hosts and the guarded folder.

### Step 3. The test days
Into a folder under `$TMPDIR`: `--pull --days 2025-10-15 --workers 4`, then `--pull --days 2025-02-26,2026-05-12 --workers 8`. On 2025-02-26 Google lacks at least the 00z files, so it tests the fallback; 2026-05-12 holds the second grid geometry. Stop the first run partway once and start it again, to test the resume on real data. Then session 139's own `--verify --partial --outdir <that folder>` must say PASS.

Expected: 12 cycles, 984 messages, 0 gaps, 31,488 rows. Report messages per second and the count per source for each run. If AWS throttles the fallback on 2025-02-26, try again for at most an hour; if it still fails, report it and go on, with PASS on the other two days required.

### Step 4. F184
Append F184, at most 25 lines: the script and its SHA-256; the tests; the test days, their rates and sources; the owner's command; the time the rest should take at the measured rate; readings; what was not done.

Print the owner's command: `caffeinate -i .venv/bin/python scripts/session139b_aifs_pull.py --pull --workers 8 --outdir ../MLwx-aifs-pull2`, to be started only after the running pull is stopped with Ctrl+C.

## Scope list
May create: `scripts/session139b_aifs_pull.py`, `tests/test_session139b_pull.py`, `notes/session-139b-output.txt`.
May edit: `DECISIONS.md`, `DECISIONS-archive.md` (by the archive script only), `STATUS.md`, `scripts/README.md` and `tests/README.md` (rows for the new files).
Nothing else.

## End-of-session steps
CLAUDE.md's, in full (session `139b`). Live index as D135.6. In STATUS change only what this session changed: the pull's command and state, the session order, the test count, the date, and the last line, which becomes: "**Next planning session:** Review session 139b and commit, then the owner restarts the pull with the new script. Then plan session 140 (stage E's screen and lock, D134), which can run while the pull does."

Consistency-check findings go in the output file. Stop and wait for review. Do not commit.

## D135 (copy exactly; the lines between the markers)

<!-- D135 START -->

---

## 2026-12-27: Session 139b decision: the second AIFS pull's source and saving (owner, planning chat)

**D135. Owner decisions, planning chat (after session 139's commit): the second AIFS pull is to be fetched from Google's copy of ECMWF's open data first, with AWS as the fallback, and saved message by message; its acceptance is unchanged.** Written at the start of session 139b, before any other edit. No value has been scored.

- **D135.1 The state of the pull (D134.6).** Started by the owner on 2026-12-26 at 19:28 UTC with session 139's script. At 11:07 UTC on 2026-12-27, 59 of 521 days were done, with no gaps; other days had failed three times on HTTP 503 (ECMWF's AWS bucket throttling) and were passed over. A day is lost whole when one message fails, so much of the transfer was repeated.
- **D135.2 The test of the other source.** ECMWF lists Google Cloud among the mirrors of its open data. On 2026-12-27 the owner fetched 194 messages, every eighth of the first pull's on 2025-03-01, 2025-05-04, 2025-10-15, 2026-05-12 and 2026-07-30, from `storage.googleapis.com/ecmwf-open-data` by the first pull's paths and byte ranges, at 4 workers, while the AWS pull was running. All 194 had the first pull's SHA-256, none failed, at 3.2 messages a second. The planning chat found one gap in that copy: 2025-02-26 00z has no GRIB file there.
- **D135.3 The ruling (amends D134.6 on the source and the saving only).** A new script fetches each message from Google first and from AWS if Google fails, keeps a message only if its SHA-256 equals the first pull's, and saves each message as it arrives, so that a refused message costs only itself. Session 139's script is not edited (D116.10).
- **D135.4 Acceptance: unchanged.** The pull is accepted only if session 139's `--verify` says PASS on the whole folder: all 2,084 cycles, every message's SHA-256 and every EGLC value equal to the first pull's. Days already finished are kept.
- **D135.5 Next.** After session 139b's commit the owner stops the running pull and starts the new script on the same folder. The session order of D134.9 is otherwise unchanged.
- **D135.6 Live index.** Removed: none. Added: D135 and F184 (F184 when it is written). After session 139b: D93, D103, D105, D118, D132, D134, D135, F183, F184.
<!-- D135 END -->
