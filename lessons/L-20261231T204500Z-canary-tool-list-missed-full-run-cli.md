---
id: L-20261231T204500Z-canary-tool-list-missed-full-run-cli
title: Canary tool check omitted a CLI used only in later full-run setup
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: High
tags: [tech:huggingface-jobs, domain:hosted-gpu, phase:planning, kind:wrong-assumption]
recorded_by: planner
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-31T20:45:00Z
---
## Trigger
A canary is declared the complete pre-flight environment gate for a separate full-run entry point, yet the canary's tool
list and executed steps do not cover every external binary called later by full-run-only setup (here `setup_tiger` uses
`curl` while neither the wrapper nor the canary installed or checked it, and the base image lacks `curl`).
## What went wrong
Amendment 03 required checks for `nvcc`, `cmake`, `g++` and `ffmpeg` in `check_toolchain_and_gpu` and the canary, and the
wrapper installed `git` and `ffmpeg`. The passing `t4-small` canary Job `6b3684708ed4b5948fa10f5d` therefore proved
`passed: true` without `curl`. Full RUN 3 Job `6b3686c58ed4b5948fa11270` then failed with `curl: command not found` (rc 127,
`failed: 17`) after `check_resume_and_register` and `setup_run_dirs_and_env_files` had already written `run3/` manifests and
`params.json` but before `start_session` wrote `out/budget.json`. That left RUN 3 incompatible with both `RESUME=False`
and `RESUME=True`, after RUN 3's three-per-RUN `failed:` allowance was already exhausted.
## Correction
Audit every external binary invoked anywhere in `tools/hf_jobs_runner.py` against the pinned base image and against the
canary's checks (Amendment 04 spike). Install and assert `curl` alongside `git` and `ffmpeg` in the launch wrapper before
the Python runner starts, add `curl` to the runner's pre-checked `tools` list (so absence is `owner: 4`, never a late
`failed: 17`) and to the canary's recorded `tools`, and cover both in the non-frozen dry run. Because partial pre-session
RUN 3 files cannot satisfy either `RESUME` branch and `failed:` is exhausted, open a fresh RUN 4 on `hf_jobs` with its own
clean root by amendment decision rather than deleting bucket files or mislabelling the response.
## Prevention rule
Any change to a full-run setup step's system dependencies must be matched by (a) wrapper bootstrap install+assertion,
(b) pre-heavy-stage `OwnerError(4)` pre-check, and (c) a canary assertion — and audit the canary-vs-full-run step delta
explicitly, since canaries intentionally skip stages and asset setup.
## Detection check
D-045 and D-046 name `curl` in the pre-check and canary tool sets; the wrapper checks `command -v curl` before exec; the
canary's `canary.json` `tools` map contains `curl`; preflight runs before `start_session` state assumptions are relied on.
## Evidence
research/spikes/hf-jobs-amendment-04/output.txt (runner sha256 5527c4b3…, binary disposition audit, resume-guard state
reproduction, billing math and `bash -n` wrapper check). Owner log excerpt for Job 6b3686c58ed4b5948fa11270
(`bash: line 1: curl: command not found` / `failed: 17 command failed (rc 127): curl -fL …`) and verified `report` output.
