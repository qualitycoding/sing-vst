---
id: L-20261231T133200Z-pytorch-devel-image-lacks-git-bootstrap
title: "pytorch/pytorch:2.7.1-cuda12.8-cudnn9-devel image has no git binary; HF Jobs wrapper must apt-install git before cloning"
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: Medium
tags: [tech:huggingface-jobs, tech:pytorch, kind:environment, kind:cli, phase:training, applies:both]
recorded_by: implementer
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-31T13:32:00Z
---
## Trigger
Launching an HF Job on the digest-pinned C-075 image `pytorch/pytorch:2.7.1-cuda12.8-cudnn9-devel` whose D-045 `bash -lc` bootstrap starts directly with `git clone https://github.com/...` and assumes `git` is preinstalled in the devel image.
## What went wrong
Canary Job `6b3656578ed4b5948fa0c821` failed almost immediately with exit code 1: log line `bash: line 1: git: command not found` then `failed: 2 clone/EXPECTED_COMMIT` (printed by the launch wrapper's failure branch). The runner never started and the output bucket stayed at 0 files (no `canary.json` and no run root). The failure is environment/bootstrap, not repository pin mismatch — although the message string names `clone/EXPECTED_COMMIT`. Note that `git` is needed beyond the initial clone too: runner `check_repo_pin()` runs `git -C <repo> rev-parse HEAD` and `clone_rvc()` runs `git clone`/`git fetch`/`git checkout` later in the same container, so merely vendoring the repo without a container `git` binary is insufficient. Accounting: `billable_secs` 181 with `timeout_secs` 3600 rounds up to 4 billed minutes = 0.0667 h, recorded in ledger issue `run3.1` (`hf_jobs` 0.0667, `total` 0.0667) before re-issuing the gate (`failed:` re-issue 1 of 3 for RUN 3).
## Correction
Prepend a container bootstrap group immediately before the unchanged `git clone` group in the `bash -lc` wrapper:
`if ! { command -v git >/dev/null 2>&1 || { apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq git ca-certificates; }; }; then echo "failed: 4 environment" >&2; exit 1; fi;`
(Install failure is reported as code 4 environment, while clone/commit mismatch stays code 2.) Record the wrapper reconciliation in `DEVIATIONS.md` on `impl` — never edit planner-owned `plan/DECISIONS.md` on `gen` from the implementer branch. On a failed canary that never touched `/output/run3`, `RESUME=False` remains valid on re-issue, but set `PRIOR_HF_JOB_HOURS` to the ledger's new `hf_jobs` (`0.0667`) and `PRIOR_VOICE_GPU_HOURS = total - hf_jobs` (`0.0`), and keep the failed Job's ID in the archived issue's ledger record only: `report` excludes ledger `prior_ids` automatically, so subsequent `report` calls pass only the new issue's Job IDs. Also run `report` from a checkout that INCLUDES the new ledger commit (not an older pin predating the ledger entry), otherwise `prior_ids` in `cmd_report` misses the earlier Job and `list_jobs` set-equality mismatches.
## Prevention rule
Before relying on tools in a pinned Docker image for cloud Jobs, verify presence of bootstrap binaries (`git`, `ca-certificates`) or install them idempotently (`command -v ... || apt-get install ...`) inside the wrapper. Keep bootstrap code distinct from clone-pin code (4 vs 2), and when recording a Job ID into the ledger, point subsequent `report` instructions at a checkout containing that ledger commit so `prior_ids` filtering works.
## Detection check
`python3 tools/check_schema.py` prints `all entries valid`; `GATE-G-004.md` wrapper contains the `command -v git` apt bootstrap before `git clone` and `PRIOR_HF_JOB_HOURS=0.0667`; `results/myvoice/ledger.json` `run3.1` has job `6b3656578ed4b5948fa0c821` with `billed_hours: 0.0667` and `hf_jobs == total == 0.0667`; S-017 rows of `tools/check_postconditions.py` all report `ok`.
## Evidence
Owner terminal output 2026-12-31: HF `jobs wait` table `6b3656578ed4b5948fa0c821 ERROR Job failed with exit code: 1. Reason: Error`; log tail `bash: line 1: git: command not found` / `failed: 2 clone/EXPECTED_COMMIT`; `hf buckets sync` reported 0 remote files and Nothing to sync; owner `report` output `budget-job: 6b3656578ed4b5948fa0c821 ERROR 181 3600`.
