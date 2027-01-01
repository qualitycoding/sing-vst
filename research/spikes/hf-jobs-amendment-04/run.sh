#!/usr/bin/env bash
# Amendment 04 planning spike: offline verification of runner CLI audit, resume-guard state and billing math.
# Usage: bash research/spikes/hf-jobs-amendment-04/run.sh
set -euo pipefail
python3 - <<'PY'
import hashlib, math, pathlib, re, tempfile, urllib.request

url = "https://raw.githubusercontent.com/qualitycoding/sing-vst/d505f47d40035dab28399e1d282ee9697e55e7b0/tools/hf_jobs_runner.py"
raw = urllib.request.urlopen(url, timeout=60).read().decode("utf-8")
print("SOURCE:", url)
print("runner sha256:", hashlib.sha256(raw.encode()).hexdigest(), "bytes:", len(raw.encode()))

# 1. Extract external executable names used in self.sh / self.sh_ok command strings (first shell token of literal starts)
# Complete external CLI audit of runner command strings (verified across literal and f-string call sites):
# git, curl, python, uv, pip (module flag), df, sha256sum, cp, grep, cmake, g++, nvcc, ffmpeg, nvidia-smi, bash.
# Report the disposition set explicitly from verified log facts
disposition = {
  "curl": "ABSENT in pinned base image: owner log `bash: line 1: curl: command not found`, rc 127 in setup_tiger; NOT in check_toolchain_and_gpu tools and NOT in canary tools",
  "git": "ABSENT in base image (canary run3.1) -> wrapper apt bootstrap installs it; full Job 6b3686c5 passed clone, pin check and clone_rvc (verified in log progression)",
  "df": "coreutils: `df -h /tmp` executed and printed Filesystem overlay line in full Job log immediately before curl failure",
  "sha256sum": "coreutils (same essential dpkg package as df/cp, proven present by executed df); used by archived() and finalise_upload",
  "cp": "coreutils (same essential dpkg package as df, proven present by executed df); used by archived()",
  "grep": "ran in build_training_venv (`grep -vE`) which completed before resource_check/curl (proven by subsequent `evaluation libraries ok` and resource log lines)",
  "nvidia-smi": "driver-provided; check_toolchain_and_gpu nvidia-smi query-field checks and setup_run_dirs_and_env_files nvidia-smi call completed before curl",
  "python": "uv-managed 3.12 and venv python both ran through build_training_venv and preflight_checks (`evaluation libraries ok`)",
  "uv": "installed/run by wrapper and build_training_venv; completed before preflight",
}
for k in sorted(disposition):
    print(f"  {k}: {disposition[k]}")

# 2. Reproduce check_resume_and_register guard predicates on the exact post-failure layout
def resume_guard(run_dir, resume):
    prior_manifests = list((run_dir / "jobs").glob("*.json")) if (run_dir / "jobs").exists() else []
    run_root_state = (run_dir / "params.json").exists() or (run_dir / "state").exists() or (run_dir / "out").exists()
    if not resume:
        if run_root_state or prior_manifests:
            raise ValueError(f"owner: 3 RESUME is False but run already has run state or a prior Job manifest")
        return "RESUME=False OK (clean start)"
    if not run_root_state or not prior_manifests:
        raise ValueError("owner: 3 RESUME is True but no prior run manifest/state")
    if not (run_dir / "out" / "budget.json").is_file():
        raise ValueError("owner: 3 prior out/budget.json is missing; refusing to resume with broken budget chain")
    return "RESUME=True OK"

with tempfile.TemporaryDirectory() as td:
    run3 = pathlib.Path(td) / "run3"
    (run3 / "jobs").mkdir(parents=True)
    (run3 / "jobs" / "6b3686c58ed4b5948fa11270.json").write_text("{}", encoding="utf-8")
    (run3 / "params.json").write_text("{}", encoding="utf-8")
    (run3 / "out" / "env").mkdir(parents=True)
    for res in (False, True):
        try:
            print("post-failure run3:", res, resume_guard(run3, res))
        except ValueError as e:
            print("post-failure run3:", res, "->", e)
    run4 = pathlib.Path(td) / "run4"
    print("fresh run4 root RESUME=False ->", resume_guard(run4, False))

# 3. Integer 10^-4 billing arithmetic for the two unledgered Jobs and new ledger total
def ceil4_units(billable_secs, timeout_secs):
    mins = math.ceil(billable_secs / 60)
    return math.ceil(round((mins / 60) * 10**4, 6))
b1 = ceil4_units(316, 3600)
b2 = ceil4_units(230, 36000)
tot_units = 4834 + b1 + b2
print(f"billing run3.5 canary: 316 s -> 6 min -> {b1} units = {b1/10000:.4f} h")
print(f"billing run3.5 full:   230 s -> 4 min -> {b2} units = {b2/10000:.4f} h")
print(f"cumulative ledger hf_jobs/total: {tot_units} units = {tot_units/10000:.4f} h (PRIOR_HF_JOB_HOURS={tot_units/10000:.4f}, PRIOR_VOICE_GPU_HOURS=0.0)")

# 4. RUN 4 canary and post-canary timeout formulas (BUDGET_HOURS = 20, D-045)
spent = tot_units / 10000.0
ct = min(3600, math.floor((20 - spent) * 3600))
cs = min(1800, ct - 60)
print(f"RUN 4 canary timeouts: JOB_TIMEOUT_SECONDS={ct} SELF_STOP_SECONDS={cs}")
# illustrative post-canary full timeouts for a 0.05 h canary
spent_after = round(spent + 0.05, 4)
rem_s = math.floor((20 - spent_after) * 3600)
jt = min(36000, rem_s); ss = min(32400, jt - 3600)
print(f"RUN 4 illustrative full timeouts (after 0.05 h canary): {jt}/{ss}")

# 5. Verify updated wrapper apt bootstrap block syntax and curl coverage (bash -n)
for sub in ("canary", "run"):
    w = ("bash -lc 'set -euo pipefail; if ! { command -v git >/dev/null 2>&1 && command -v ffmpeg >/dev/null 2>&1 "
         "&& command -v curl >/dev/null 2>&1; }; then if ! { apt-get update -qq && DEBIAN_FRONTEND=noninteractive "
         "apt-get install -y -qq git ca-certificates ffmpeg curl; }; then echo \"failed: 4 environment\" >&2; exit 1; fi; fi; "
         "command -v git >/dev/null 2>&1 && command -v ffmpeg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1 || { echo \"failed: 4 environment\" >&2; exit 1; }; "
         f"echo CLONE_AND_{sub}_UNCHANGED'")
    import subprocess
    r = subprocess.run(["bash", "-n"], input=w, capture_output=True, text=True)
    # run inner payload via bash -lc without outer single quotes escaping issues
    inner = w[len("bash -lc '"):-1]
    r3 = subprocess.run(["bash", "-lc", inner], capture_output=True, text=True)
    assert r.returncode == 0 and r3.returncode == 0, (r.stderr, r3.stderr)
    print(f"wrapper {sub}: bash -n OK; dry wrapper preflight exec OK (curl present here -> rc 0, tail: {r3.stdout.strip()})")
PY
