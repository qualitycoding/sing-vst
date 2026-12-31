# Amendment 04 — `curl` toolchain pre-check and fresh RUN 4 on `hf_jobs` (D-046)

**Requested by:** the owner, 2026-12-31 UTC, exact instruction `replan for option B` after full RUN 3 Job
`6b3686c58ed4b5948fa11270` failed on missing `curl` following a green `t4-small` canary.
**Baseline:** protocol v3.6 pinned by D-041; plan as amended by Amendments 01–03 (`D-045`). Amendment 03 is the structural
precedent (`plan/AMENDMENT-03.md`, commit `657cb17` precedent chain). Global protocol v4.1 was fetched and read only to
satisfy the standing planning-protocol-loading instruction; it is **not adopted**, and no global protocol/freeze upgrade
or re-freeze is performed.
**Scope:** forward-only S-017 runner/launch-wrapper and gate-transition correction on `hf_jobs`. S-000…S-016 stay complete
and untouched. No notebook, frozen file/test, `eval/thresholds.json`, `tests/python/interfaces.json`,
`tests/FROZEN_MANIFEST.sha256`, `.github/workflows/` or frozen tool is modified (`tools/freeze.py` is never run). The
planning session launches no paid Job, runs no training and never executes plan steps.

## Why the normal `failed:` / `owner-fixed:` responses are not used

1. The full-run Job failed with `failed: 17 command failed (rc 127): curl -fL -o …` and exit code 1 (`ERROR`), **not** an
   `owner:` line — so `owner-fixed:` would mislabel a `failed:` stop, which G-004 forbids.
2. RUN 3 has already used **3 of 3** `failed:` re-issues (`run3.1`, `run3.2`, `run3.3` archives all start `failed:`).
   Sending `failed:` would cross the three-per-RUN limit and force `BLOCKED.md`.
3. Independently of allowance limits, the failed `run` Job executed `check_resume_and_register` (writing
   `/output/run3/jobs/6b3686c5….json`) and `setup_run_dirs_and_env_files` (writing `/output/run3/params.json` and
   `run3/out/env/`) before `setup_tiger`, but never reached `start_session` (`out/budget.json`). Our spike reproduces the
   exact guard predicates on that layout: **`RESUME=False` and `RESUME=True` both raise `owner: 3`**. Deleting `run3` on
   the bucket would destroy audit manifests and still would not create a non-`failed:` re-issue keyword.

D-046 therefore closes the superseded open gate by amendment (`amendment-superseded:` response record, counted as neither
`failed:` nor `owner-fixed:`), ledgers both paid Jobs first as `run3.5`, and opens a **fresh RUN 4** on `hf_jobs` with a
brand-new `/output/run4` root (zero bucket deletion) and fresh per-RUN allowance counters, without resetting the shared
20-hour budget.

## What changes and where

| Area | Change | Where (branch after merge) |
|---|---|---|
| Pre-checked tools | `tools = ["nvcc", "cmake", "g++", "ffmpeg", "curl"]` in `check_toolchain_and_gpu` so missing `curl` is `owner: 4` | D-045, `tools/hf_jobs_runner.py` on `impl` |
| Canary tools | Canary `_real_canary_probe` `tool_versions` loop adds `("curl", "--version")` so `canary.json` `tools` proves `curl` even though canary never calls `setup_tiger` | D-045, `tools/hf_jobs_runner.py` on `impl` |
| Launch wrapper | Both `canary` and `run` wrapper apt blocks trigger when any of `git`, `ffmpeg`, `curl` is missing, install `git ca-certificates ffmpeg curl`, then assert all three with `command -v` before clone/runner `exec` | D-046 §1, `GATE-G-004.md` launch commands on `impl` |
| Dry-run coverage | Non-frozen `tools/hf_jobs_runner_dryrun.py` mocks/expectations include `curl`; new assertion that missing `curl` → `owner: 4` before `setup_tiger`/`start_session` | `tools/hf_jobs_runner_dryrun.py` on `impl` |
| Ledger and archive | Ledger first: issue `run3.5` (stem of `GATE-G-004.run3.5.md`) holds the two Jobs with `billable_secs` 316 and 230 (`timeout_secs` 3600 and 36000), `billed_hours` 0.1 and 0.0667; ledger `hf_jobs = total = 0.6501`. Archive `## Response` starts `amendment-superseded: D-046…` + both `budget-job:` lines | D-046 §2, `plan/GATES.md` |
| Fresh RUN 4 | `RUN=4`, `RESUME=False`, `PLATFORM_EXPECTED=hf_jobs`, fixed `VOICE=myvoice`/`DEREVERB=False`/`EPOCHS=200`/`SPEAKER_ID=0`/`GUIDE=tiger`, `PRIOR_HF_JOB_HOURS=0.6501` (read live from ledger), `PRIOR_VOICE_GPU_HOURS=0.0`, `KILLED_HOURS=0.0`, fresh `0-of-3` `failed:` and `0-of-2` `owner-fixed:`, `EXPECTED_COMMIT` = new `impl` HEAD after runner+ledger commits, `--flavor t4-small` on canary and full run, mandatory RUN 4 `t4-small` canary first | D-046 §3, HANDOFF §Amendments |
| Cold read / pre-mortem | Cold read pass 17 and pre-mortem round 9 on changed items; assumption audit addendum and residual section; lesson on canary-vs-full-run CLI parity | `premortem/`, `lessons/` on `gen` |

## Measured and verified evidence (1.3.6, PK-04 / PK-05)

- **Pinned runner audited:** `tools/hf_jobs_runner.py` at commit `d505f47d40035dab28399e1d282ee9697e55e7b0`, sha256
  `5527c4b329265024e155e9ac11ea9b880af88835b9c5a42858cf18b09cac683c` (78,193 bytes). Full CLI audit and per-binary
  disposition recorded mechanically in `research/spikes/hf-jobs-amendment-04/output.txt` (reproducible via
  `bash research/spikes/hf-jobs-amendment-04/run.sh`). Every external CLI except `curl` was already proven executed and
  working in the full Job's logs/pipeline or belongs to `coreutils` (proven present by executed `df`).
- **Green T4 canary evidence:** Job `6b3684708ed4b5948fa10f5d` `canary.json` has `passed: true`, `flavor: "t4-small"`,
  `gpu_name: "Tesla T4"`, `gpu_vram_gib: 14.74`, `arch_list` containing `"sm_75"`, `ram_gib: 14.9`, `root_free_gib:
  161.84`, Python `3.12.15`, torch `2.7.1+cu128`, `cuda_op_ok: true`, `render_bin_build_ok: true`,
  `check_voice_last_line: "ok voice-convert"`, `durable_write_ok: true`. Verified `report`: `budget-job:
  6b3684708ed4b5948fa10f5d COMPLETED 316 3600`.
- **Failed full-run evidence:** Job `6b3686c58ed4b5948fa11270` (`flavor: t4-small`, `JOB_TIMEOUT_SECONDS: "36000"`,
  `EXPECTED_COMMIT: "d505f47…"`), `status.stage = ERROR` exit 1, `durations.total_secs = 230`, `running_secs = 225`,
  `scheduling_secs = 4`. Log lines 2433–2434: `bash: line 1: curl: command not found` then `failed: 17 command failed
  (rc 127): curl -fL -o /output/voicebank/TIGER_DS_v102_PACK.zip https://github.com/spicytigermeat/tiger_diffsinger/releases/download/v102/TIGER_DS_v102_PACK.zip`.
  Preceding log lines show `evaluation libraries ok`, `Tesla T4`, and `GPU Tesla T4 14.7 GiB; RAM 14.9 GiB; free on /:
  153.8 GiB … batch size 8`, proving `check_toolchain_and_gpu`, `build_training_venv`, `setup_assets`, `preflight_checks`
  and `resource_check` all succeeded. Verified `report`: `budget-job: 6b3686c58ed4b5948fa11270 ERROR 230 36000`.
- **Wrapper verification:** updated wrapper preflight fragment (with `curl` in condition, apt install and post-install
  `command -v` assertion) passes `bash -n` and executes cleanly (spike section 5).

## Applying it (summary; authoritative step list in HANDOFF §Amendments D-046 paragraph and D-046 §§1–3)

1. Merge pushed `gen` into `impl` (never into `main`). This amendment deliberately leaves `.checkpoints/`,
   `plan/PLAN.src.md`, `plan/PLAN.md`, `plan/ENVIRONMENT.md`, `research/claims.json` and `tools/gen/claims.py` untouched on
   `gen` because `impl` has its own versions of them — so `git merge-tree` stays conflict-free and the merge can be done
   as a normal GitHub PR merge (or local merge) with zero conflict resolution and `impl` checkpoints preserved. Runner
   files stay off `gen`.
2. Implement the non-frozen runner `curl` changes and dry-run update on `impl` and run all required checks: `hf_jobs_runner_dryrun.py`
   (exit 0, `0 failure(s)`), T-P16/T-P17, `tools/notebook_dryrun.py`, T-P22 (on `impl` the 18 baseline `gen`-only missing
   references also exist and T-P22 must pass cleanly), `tools/check_schema.py`, `tools/check_postconditions.py` and
   `sha256sum -c tests/FROZEN_MANIFEST.sha256`.
3. Commit ledger `run3.5` **first** (`C.set_hf_issue_record`, assert `hf_jobs == total == 0.6501` and both `billed_hours`
   values). Then archive the superseded gate as `GATE-G-004.run3.5.md` (compute `k` programmatically from existing
   `GATE-G-004.run3.*.md`) with exact pre-`## Response` bytes and exact `amendment-superseded:` + two `budget-job:` lines,
   update `DEVIATIONS.md` (runner tool-list addition + wrapper `curl` install), and commit/push.
4. Write and push the fresh RUN 4 `GATE-G-004.md` on `t4-small` with values in D-046 §3 and the curl-enabled wrapper on
   both canary and full launch commands; give the owner ready-to-paste Git Bash `hf-job.env` (canary `3600`/`1800` last two
   lines) and `report` instructions, and stop at the gate message. Never create `BLOCKED.md` and never count this as a
   `failed:` re-issue.
