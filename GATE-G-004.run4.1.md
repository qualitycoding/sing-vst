# GATE G-004 — your hosted-GPU training run (RUN 4, HF Jobs)

Raised 2027-01-01T11:30Z by S-017 under D-046 / AM-04 (`plan/AMENDMENT-04.md`, your `replan for option B` and `confirm`) as a **fresh RUN 4 on `hf_jobs`**. RUN 3 is closed without a formal `failed:` or `owner-fixed:` response: its superseded gate and exact `amendment-superseded: D-046 (no formal failed:/owner-fixed: response submitted)` record are archived in `GATE-G-004.run3.5.md` (covering canary Job `6b3684708ed4b5948fa10f5d`, COMPLETED, 316 s, and full Job `6b3686c58ed4b5948fa11270`, ERROR after 230 s when `setup_tiger` hit `curl: command not found`, rc 127). Root cause: the digest-pinned `pytorch/pytorch:2.7.1-cuda12.8-cudnn9-devel` image lacks `curl` (and `git`); the RUN 3 wrapper installed `git`/`ffmpeg` only, and the runner checked neither before `setup_tiger`. Both are now fixed on `impl` (commit `23e2a1b13725b00bc9942bd13940a20357b1718c`): `check_toolchain_and_gpu` checks `curl` up front (missing → `owner: 4` before `setup_tiger`), the canary probe records `tools.curl`, and both launch wrappers below install and assert `curl`. Ledger issue `run3.5` was committed **first** (`e4f7c12c141a68b92edc8e4806660c3bc53a0569`): 316 s → 0.1 h and 230 s → 0.0667 h, bringing cumulative ledger `hf_jobs` and `total` to **0.6501 h**. No files in your HF output bucket were deleted (`RUN=4` writes to a fresh `/output/run4/` root, so `RESUME=False` is clean).

**Budget/allowance state (fresh counters for RUN 4):** `failed:` is **0 of 3 used (3 left)** and `owner-fixed:` is **0 of 2 used (2 left)** for RUN 4 (counted from `GATE-G-004.run4.*.md`; none exist yet — RUN 3's exhausted `failed:` count does not carry into RUN 4). `owner-fixed:` is still valid **only** when the runner actually printed `owner: <code> ...` (or `params`) and you fixed that stated condition; never label a `failed:` or wrapper abort as `owner-fixed:`. `switch-platform:` and `stop` also remain available.

**Why `t4-small` and `EXPECTED_COMMIT`:** `t4-small` (1x T4 16 GB, `sm_75` — present in the image's torch `arch_list`, 15 GB RAM, 50 GB disk, $0.40/h) already passed your RUN 3 toolchain/CUDA/build checks on this bucket; the failure was purely the missing `curl` binary in `setup_tiger`. Per D-046 this is a new RUN, not an `owner-fixed:` pin-preserving re-issue, so `EXPECTED_COMMIT` is the current `impl` HEAD after steps 2–3 (`da96801095948ebe7d3ef82b4f7896360e8acae7` — contains the `curl`-hardened runner and the ledger through `run3.5`). **Replace `./hf-job.env` with the new 17-line block in section 3.**

**Canary-first and UNVERIFIED items:** `curl` is now preflighted and wrapper-installed, and the toolchain guard is proven offline by dry-run scenario `s11_curl_toolchain_guard`, but `setup_tiger` itself (TIGER download/unpack, diff-singer setup and training) has still never run to completion on HF Jobs and remains **UNVERIFIED** until exercised (C-076, D-045, D-046). **The full RUN 4 training Job must not be launched until a fresh RUN 4 `t4-small` canary has finished `COMPLETED`, its `canary.json` has been synced back and checked (including `tools.curl`), and its terminal `budget-job:` line has refreshed the full-launch timeout values.**

## Privacy, secrets and cost guardrails (read first)
- Keep **every** Hugging Face bucket, repository and artifact **Private**: `jobs-artifacts` (where `-v ./recordings:/input:ro` syncs your local recordings before mounting them read-only in the Job) and `DrBoots/singvst-myvoice` (the `:rw` output mount). Never make any HF repository, bucket, Job artifact or package public (R-021, R-125, R-127).
- Your recordings, singing renders and voice packages are **never** uploaded to this GitHub repository (A-011, T-062). `upload-run4.tar` holds numbers, JSON, XML and logs only; `out-run4.tar` (renders/voice packages) **stays on your own computer** for G-001 listening — never attach or commit it.
- `HF_TOKEN` goes into Jobs **only** through `--secrets HF_TOKEN` in the launch command. Never put it in `hf-job.env`, a `-v` mount, a `--env` value, a URL, git config or a log (and never paste it to me).
- Log in on your own machine with a token, **never browser OAuth**: `hf auth login --token "$HF_TOKEN"` (or `python -m huggingface_hub.cli.hf auth login --token "$HF_TOKEN"` if `hf` is not on PATH) using your original fine-grained token that already passed `auth type: access_token`, `has job.write: True`. Plain `hf auth login` without `--token` starts browser OAuth and saves an `oauth-...` token that gets 403 on `POST /api/jobs`. Check with `hf auth list` that the active token is an access token (lesson L-20261230T195419Z).
- **Spend cap:** top up a small prepaid HF credit balance (~$10 is enough for the canary and initial GPU hours at $0.40/h on `t4-small`), confirm **auto-recharge is OFF** (so billing stops hard at $0 credit instead of charging your card repeatedly), and check your HF Credits card expiry date (`t4-small` is $0.40/h; a 20-minute canary costs about $0.14). The shared 20 GPU-hour voice budget (A-015) is **not** reset by RUN 4: 0.6501 h is already spent on `hf_jobs`.
- Guide voicebank: TIGER DiffSinger v102 is for **personal, non-commercial use only** (G-005, C-037) and is never committed or redistributed.

## 1. Prepare your local folder and variables
Run the launch steps from a working directory on your own computer (your machine is **Windows with Git Bash (MSYS/UCRT64)** and native Windows Python, using `/d/singvst-hf` i.e. `D:\singvst-hf`). Keep this separate from any git clone used later for `report`.
   **Windows Git Bash rule (MSYS path conversion):** Git Bash rewrites arguments like `-v ./recordings:/input:ro` for native Windows programs into broken Windows path lists (`./recordings;C:\Program Files\Git\input;ro`, which HF rejects with `Missing mount path in volume spec ...;...;ro`). Export `MSYS_NO_PATHCONV=1` in the **same terminal before every `hf jobs run`** (it is exported in the block below — re-export it if you open a new terminal window, or prefix a single command with `MSYS_NO_PATHCONV=1`). This affects only local launching: inside the HF Job the container is Linux, so `/input`, `/output` and `/work` stay unchanged. On Windows PowerShell there is no MSYS conversion (`$env:JOB_TIMEOUT_SECONDS="3600"` syntax; line continuations with backtick `` ` `` or one line). Use `python` (not `python3`, which may not exist on Windows) for local Python commands; `python -m huggingface_hub.cli.hf` is equivalent to `hf` if `hf` is not on PATH — `MSYS_NO_PATHCONV=1` still applies.

1. Put your recordings as **flat `.wav` or `.flac` files directly inside `./recordings/`** (no subfolders): the same 14 consented recordings used in the private Kaggle dataset `singvst-myvoice`. Requirements checked before training: **at least 10 files**, and after the ~10% by-file split the held-out file(s) total **≥ 30 s** and training files **≥ 10 minutes** measured on raw audio. `./recordings` is mounted read-only at `/input` (`./recordings:/input:ro`).
2. Export the shell variables used by the exact launch commands (keep these exported in the same terminal for canary and full run):
   ```bash
   export MSYS_NO_PATHCONV=1
   export HF_NAMESPACE="DrBoots"
   export VOICE="myvoice"
   export RUN="4"
   ```
   `EXPECTED_COMMIT` inside the Job comes from `hf-job.env` (`da96801095948ebe7d3ef82b4f7896360e8acae7` — current `impl` HEAD after the runner `curl` fix and `run3.5` ledger/archive commits). The Job clones `sing-vst`, checks out exactly this 40-hex commit and verifies `git rev-parse HEAD` matches it.
3. Flavour for RUN 4 is **`t4-small`** on **both** canary and full run (15 GB RAM, 50 GB disk, 1x T4 16 GB VRAM, $0.40/h — verify it shows `available` in `hf jobs hardware` immediately before launch; if `t4-small` is unavailable at launch or `hf jobs run` rejects the flavour locally before printing a Job ID, stop and contact me — a local launch rejection before any Job exists is not a `failed:`). T4 has `sm_75` (in `arch_list`) and uses batch size 8 under the ≥14 GiB VRAM rule. Do not substitute `l4x1` (`sm_89` is not in the wheel's `arch_list`).

## 2. Create the private output bucket
Run exactly:
```bash
hf buckets create "$HF_NAMESPACE/singvst-$VOICE" --private
hf buckets settings "$HF_NAMESPACE/singvst-$VOICE" --private
```
(An already-exists message from `create` is harmless — and do **not** delete or empty the bucket: RUN 3's canary records and manifests stay untouched, while RUN 4 uses its own `/output/run4/` root.) Also confirm the automatically created **`jobs-artifacts` bucket is Private** in your HF bucket settings — it receives the local `./recordings` sync.

## 3. Write `./hf-job.env` (owner-local, never committed)
Save this exact 17-key file as `./hf-job.env` in the working directory from section 1 (the last two lines are already the **canary** values `3600`/`1800`, matching section 4). It contains **no token** and **no recording path**; the runner rejects unknown keys, a different attestation, `PLATFORM_EXPECTED` other than `hf_jobs`, or invalid values with `owner: 1`. Keep every value below unchanged for the whole of RUN 4 except the two timeout lines as instructed in sections 4 and 5.

```text
CONSENT_CONFIRMED=True
ATTESTATION='I confirm these recordings are my own voice, or are used with the singer's consent, and that this use is within Hugging Face's terms.'
VOICE=myvoice
RUN=4
EXPECTED_COMMIT=da96801095948ebe7d3ef82b4f7896360e8acae7
RESUME=False
PLATFORM_EXPECTED=hf_jobs
PRIOR_VOICE_GPU_HOURS=0.0
PRIOR_HF_JOB_HOURS=0.6501
KILLED_HOURS=0.0
PRUNE=
DEREVERB=False
EPOCHS=200
SPEAKER_ID=0
GUIDE=tiger
JOB_TIMEOUT_SECONDS=3600
SELF_STOP_SECONDS=1800
```

The ledger's current cumulative figure for HF Jobs (`hf_jobs`) is **0.6501 h** (ledger `total` is also **0.6501 h**), so `PRIOR_VOICE_GPU_HOURS = ledger total − ledger hf_jobs = 0.0` and `PRIOR_HF_JOB_HOURS = 0.6501`. That `0.6501` already includes **all six** ledgered RUN 3 Jobs (the `run3.1`–`run3.4` Jobs plus `run3.5`'s canary `6b3684708ed4b5948fa10f5d` and full run `6b3686c58ed4b5948fa11270`) — never add any of them again, and `LiveBudget` also takes `max(PRIOR_HF_JOB_HOURS, server_hf_hours)` so a Job is never double-counted. `KILLED_HOURS` must stay `0.0` on HF Jobs: every killed, cancelled or errored HF Job is accounted through its `budget-job:` line, not `KILLED_HOURS`. The whole voice budget is **20 GPU hours** (`BUDGET_HOURS = 20`, A-015); `DEREVERB=False`, `EPOCHS=200`, `SPEAKER_ID=0`, `GUIDE=tiger`, `VOICE=myvoice` and `RUN=4` are fixed for RUN 4. `RESUME=False` requires a clean `/output/run4/` root (nothing under `run4/` yet — never point RUN 4 at `run3/`). Keep `PRUNE` empty (it is Kaggle-only).

## 4. Mandatory GPU canary FIRST (on `t4-small`, RUN 4 labels)
The canary runs only environment/CUDA/toolchain/build/CUDA-op/durable-write checks and writes **only** under `/output/canary/<JOB_ID>/` on the bucket — it never touches the voice run root `/output/run4/` and proves neither training duration nor quality. (The canary does not run `setup_tiger`, which is why we also check `tools.curl` explicitly and hardened the wrapper and pre-check.)

1. Set the **canary** timeouts in **both** places (the runner stops with `owner: 4` if the Job's `HF_JOB_TIMEOUT` from `--timeout` does not equal `JOB_TIMEOUT_SECONDS` from `hf-job.env`):
   - In `./hf-job.env`, make sure the last two lines are (they already are in the section 3 block):
     ```text
     JOB_TIMEOUT_SECONDS=3600
     SELF_STOP_SECONDS=1800
     ```
   - In the shell (same terminal that runs `hf jobs run`):
     ```bash
     export JOB_TIMEOUT_SECONDS=3600
     export SELF_STOP_SECONDS=1800
     ```
   (With 0.6501 h ledger total as current effective spent, the D-045 canary formulas `min(3600, floor((20 − spent)*3600))` and `min(1800, timeout − 60)` give 3600 and 1800.)
2. Launch the canary with this exact command (from the working directory containing `hf-job.env` and `./recordings`; make sure `MSYS_NO_PATHCONV=1` is exported in this terminal first — or prefix the command with `MSYS_NO_PATHCONV=1`):
   ```bash
hf jobs run --detach --attempts 1 --flavor t4-small \
  --timeout "${JOB_TIMEOUT_SECONDS}s" \
  --label "singvst_voice=${VOICE}" --label "singvst_run=${RUN}" \
  --env-file ./hf-job.env --secrets HF_TOKEN \
  -v ./recordings:/input:ro \
  -v "hf://buckets/${HF_NAMESPACE}/singvst-${VOICE}:/output:rw" \
  pytorch/pytorch:2.7.1-cuda12.8-cudnn9-devel@sha256:3d614dfd422b7e43647491cbf07d6acc516c032fc49c594a94afdebd52552fb9 -- \
  bash -lc 'set -euo pipefail; if ! { command -v git >/dev/null 2>&1 && command -v ffmpeg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1; }; then if ! { apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq git ca-certificates ffmpeg curl; }; then echo "failed: 4 environment" >&2; exit 1; fi; fi; command -v git >/dev/null 2>&1 && command -v ffmpeg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1 || { echo "failed: 4 environment" >&2; exit 1; }; if ! { git clone https://github.com/qualitycoding/sing-vst.git /work/sing-vst && cd /work/sing-vst && git checkout "$EXPECTED_COMMIT" && test "$(git rev-parse HEAD)" = "$EXPECTED_COMMIT"; }; then echo "failed: 2 clone/EXPECTED_COMMIT" >&2; exit 1; fi; if ! { python3 -m pip install uv==0.13.1 && uv venv --python 3.12 --python-preference only-managed /work/orchestrator && uv pip install --python /work/orchestrator/bin/python huggingface_hub==2.8.0 pip; }; then echo "failed: 4 environment" >&2; exit 1; fi; exec /work/orchestrator/bin/python tools/hf_jobs_runner.py canary'
   ```
   Note the end of the command: `--attempts 1`, `--flavor t4-small`, `--timeout "${JOB_TIMEOUT_SECONDS}s"`, `singvst_run=${RUN}` (= 4), `--env-file ./hf-job.env --secrets HF_TOKEN`, both mounts, the digest-pinned image, the `curl`-hardened wrapper (installs `git ca-certificates ffmpeg curl` when any of `git`/`ffmpeg`/`curl` is missing, then asserts all three with `command -v` **before** cloning or `exec` — a failed assert prints `failed: 4 environment` before the runner ever starts), pip-seeded orchestrator venv, and final subcommand `canary` (its `JOB_TIMEOUT_SECONDS` is 3600 s = 1 h; the timeout clock includes image pull and mounts).
3. `hf jobs run` prints the new **24-hex Job ID** (and Job URL). Record it as `CANARY_JOB_ID`. **Wait until the canary Job reaches a terminal status** (`COMPLETED`, or an error/cancelled status). Do not launch the full run while it is nonterminal — a second nonterminal Job for this voice triggers `owner: 80`.
4. Once terminal, sync the bucket down to your computer and inspect the canary record:
   ```bash
   hf buckets sync "hf://buckets/${HF_NAMESPACE}/singvst-${VOICE}/" ./hf-output
   ```
   Check `./hf-output/canary/<CANARY_JOB_ID>/canary.json` and `write-probe.json` exist. In `canary.json` verify:
   - `"passed": true` and `"durable_write_ok": true`
   - `"python"` starts with `"3.12."` and `"torch"` starts with `"2.7.1"`
   - `"cuda_op_ok": true`, `"render_bin_build_ok": true` and `"check_voice_last_line"` starts with `ok `
   - `"ram_gib" >= 10`, plus recorded `gpu_name`, `gpu_vram_gib` (T4 ≈ 15–16 GiB), `arch_list`, `root_free_gib` and `tools` — and specifically that `tools` includes **`curl`** (`tools.curl` is a non-empty version string such as `curl 7.81.0 ...`, alongside `nvcc`, `cmake`, `g++` and `ffmpeg`).

   If the canary did **not** complete or `canary.json` is missing/`"passed": false`: **do not run section 5**. Run `report` for the Jobs launched for RUN 4 so far (canary Job ID only at this point — section 7), and:
   - If the runner printed `owner: <code>` (now including `owner: 4` for a missing toolchain tool such as `curl`) and you fixed the stated condition: answer `owner-fixed: <code>` + `<hours>` (RUN 4 `owner-fixed:` allowance: **0 of 2 used, 2 left**). Any `owner-fixed:` re-issue of RUN 4 keeps `EXPECTED_COMMIT` `da96801…` unchanged unless the rule at the time says otherwise.
   - If the runner printed `failed: <code> ...` (or a wrapper `failed: 4 environment` / terminal provider failure code 80/81/82): answer `failed: <code> <error text>` + `<hours>` — RUN 4 `failed:` allowance is **0 of 3 used (3 left)**.
   - If you are unsure which response applies (for example a wrapper abort whose log text you want me to classify, or no clear `owner:`/`failed:` line): **stop and contact me first with the logs and `report` output** rather than guessing — do not submit `failed:` for a non-code hiccup and do not label a non-`owner:` failure `owner-fixed:`.
5. Get the canary's verified terminal `budget-job:` line **before launching the full run** (this also confirms it is terminal and on your account — section 7 has the one-time local setup; once the full Job is launched `report` will expect its ID too):
   `.venv-report/Scripts/python.exe tools/hf_jobs_runner.py report --job-id <CANARY_JOB_ID> --voice myvoice --run 4`

   It prints one line like `budget-job: <24hex> COMPLETED <billable_secs> 3600` (or with status `ERROR`/`CANCELED`/`DELETED`, or `unavailable` for `billable_secs`).

## 5. Refresh full-launch timeouts (no re-answer needed) and launch RUN 4
Per D-045, refresh the full-launch timeouts from effective spent = ledger `total` (**0.6501 h**) plus billed hours of any unledgered same-voice Jobs (the new RUN 4 canary below, plus any other Job launched after ledger `run3.5` that is not yet in the ledger — all six earlier RUN 3 Jobs `6b365657…`, `6b365bbb…`, `6b366029…`, `6b366dba…`, `6b368470…` and `6b3686c5…` are already inside the 0.6501 h, so never add any of them again) — **without re-answering or changing this gate**. Run this with the canary's `billable_secs` (use its timeout if `unavailable`) and `timeout_secs` from step 4.5:
```bash
python - <<'PY'
import math
billable_secs = 0      # <-- replace with <billable_secs> from the canary budget-job line (or timeout_secs if 'unavailable')
timeout_secs = 3600    # <-- canary timeout_secs from the line
minutes = math.ceil(billable_secs / 60)
units = math.ceil(round((minutes / 60) * 10**4, 6))   # ceil4 hours in 10^-4 units
effective_spent = 0.6501 + units / 10000.0       # ledger total + this canary + any other unledgered Jobs
rem_s = int(math.floor((20 - effective_spent) * 3600))
job_timeout = min(36000, rem_s)
self_stop = min(32400, job_timeout - 3600)
print("JOB_TIMEOUT_SECONDS =", job_timeout, "SELF_STOP_SECONDS =", self_stop)
assert job_timeout >= 7200 and self_stop > 0, "budget-exhausted: report budget-exhausted + budget-job lines instead"
PY
```
(For any canary under ~10 billed hours this evaluates to `JOB_TIMEOUT_SECONDS = 36000`, `SELF_STOP_SECONDS = 32400`.) Then:
1. Put those two printed values into the last two lines of `./hf-job.env` and export the identical values in the same shell:
   ```bash
   export JOB_TIMEOUT_SECONDS=<printed JOB_TIMEOUT_SECONDS>
   export SELF_STOP_SECONDS=<printed SELF_STOP_SECONDS>
   ```
   (After a canary of a few minutes, expect `36000` and `32400`; both `hf-job.env` and the exported shell variables must match `--timeout`.)
2. Launch the full RUN 4 training Job with this exact command (in a terminal where `MSYS_NO_PATHCONV=1` and the `HF_NAMESPACE`/`VOICE`/`RUN`/timeout variables are exported — or prefix with `MSYS_NO_PATHCONV=1`):
   ```bash
hf jobs run --detach --attempts 1 --flavor t4-small \
  --timeout "${JOB_TIMEOUT_SECONDS}s" \
  --label "singvst_voice=${VOICE}" --label "singvst_run=${RUN}" \
  --env-file ./hf-job.env --secrets HF_TOKEN \
  -v ./recordings:/input:ro \
  -v "hf://buckets/${HF_NAMESPACE}/singvst-${VOICE}:/output:rw" \
  pytorch/pytorch:2.7.1-cuda12.8-cudnn9-devel@sha256:3d614dfd422b7e43647491cbf07d6acc516c032fc49c594a94afdebd52552fb9 -- \
  bash -lc 'set -euo pipefail; if ! { command -v git >/dev/null 2>&1 && command -v ffmpeg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1; }; then if ! { apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq git ca-certificates ffmpeg curl; }; then echo "failed: 4 environment" >&2; exit 1; fi; fi; command -v git >/dev/null 2>&1 && command -v ffmpeg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1 || { echo "failed: 4 environment" >&2; exit 1; }; if ! { git clone https://github.com/qualitycoding/sing-vst.git /work/sing-vst && cd /work/sing-vst && git checkout "$EXPECTED_COMMIT" && test "$(git rev-parse HEAD)" = "$EXPECTED_COMMIT"; }; then echo "failed: 2 clone/EXPECTED_COMMIT" >&2; exit 1; fi; if ! { python3 -m pip install uv==0.13.1 && uv venv --python 3.12 --python-preference only-managed /work/orchestrator && uv pip install --python /work/orchestrator/bin/python huggingface_hub==2.8.0 pip; }; then echo "failed: 4 environment" >&2; exit 1; fi; exec /work/orchestrator/bin/python tools/hf_jobs_runner.py run'
   ```
   Record the full run's 24-hex Job ID. It runs `check_toolchain_and_gpu` (now including `curl`) → `setup_tiger` → RVC prep/train/export/pack/evaluate/T-P20, then writes to the private bucket root and `/output/run4/`: `upload-run4.tar`, `upload-run4.tar.sha256`, `out-run4.tar`, `out-run4.tar.sha256`, and RUN state/manifests (`run4/hf-jobs.json`, `run4/jobs/<JOB_ID>.json`, `budget-voice.json` on the root, `final-hashes.json` inside the upload archive). Note `setup_tiger` downloads the TIGER voicebank into the bucket's `voicebank/` area with pinned SHA-256 verification (`DR-02` — the pinned hash is never changed).
   - If a Job stops with `owner: <code> <message>`, fix only what that condition requires (or report it). Do **not** change `VOICE`, `RUN`, `DEREVERB`, `EPOCHS`, `SPEAKER_ID`, `GUIDE` or `PLATFORM_EXPECTED` within RUN 4 (`params.json` enforces this; changing them gives `owner: 3`/`params`).
   - If you launch any further Job for RUN 4 (e.g. a resume after an `owner-fixed:` re-issue), keep the exact `singvst_voice=myvoice` and `singvst_run=4` labels and mounts and pass every Job ID you launched for RUN 4 to `report` — `report` cross-checks your supplied IDs against `list_jobs` for both labels and rejects a missing or extra ID.

## 6. Retrieve and verify the finished archives
Only **after** the full-run Job is terminal, run:
```bash
hf buckets sync "hf://buckets/${HF_NAMESPACE}/singvst-${VOICE}/" ./hf-output
(cd ./hf-output && sha256sum -c upload-run4.tar.sha256 && sha256sum -c out-run4.tar.sha256)
```
Verify locally that `upload-run4.tar` contains `final-hashes.json` and `hf-jobs.json`, and that every digest in `final-hashes.json` `members` matches its extracted member and covers every other regular file in the tar. **Never put `out-run4.tar` or `out-run4.tar.sha256` in the GitHub repo** — keep `out-run4.tar` on your computer for G-001.

## 7. Local `report` setup and the HF Jobs `<hours>` format
On HF Jobs, `<hours>` is **never `hours-used:`**. It is the exact `budget-job:` output of the runner's `report` subcommand — one line per terminal Job launched for **RUN 4** (canary **included**, plus any additional RUN 4 Jobs), oldest first:
`budget-job: <24-hex JOB_ID> <COMPLETED|ERROR|CANCELED|DELETED> <billable_secs|unavailable> <timeout_secs>`
(or exactly `budget-job: none` only if no Job for RUN 4 ran at all, which is not the case once you run the canary). `report` computes `billable_secs` itself from HF's API (`0` before start, otherwise `min(durations.total_secs, timeout_secs)`; `unavailable` charges full timeout), checks terminal status, labels, owner and the full set of Jobs carrying `singvst_voice=myvoice` and `singvst_run=4`, and never prints credentials. Do not type `budget-job:` lines from memory.

One-time local setup for `report` — Windows Git Bash paths shown (`.venv-report/Scripts/python.exe`); on macOS/Linux substitute `.venv-report/bin/python` and `python3` (in a separate directory from `./hf-job.env`; uses `uv`, or `python -m venv .venv-report && .venv-report/Scripts/python.exe -m pip install huggingface_hub==2.8.0` instead if you do not have `uv`). `report` only calls the HF API in pure Python (no container mounts), so `MSYS_NO_PATHCONV=1` is not required for `report` itself:
```bash
cd /d/singvst-hf
if [ ! -d sing-vst-report/.git ]; then git clone https://github.com/qualitycoding/sing-vst.git sing-vst-report; fi
cd sing-vst-report
git fetch origin
git checkout da96801095948ebe7d3ef82b4f7896360e8acae7
python -m venv .venv-report
.venv-report/Scripts/python.exe -m pip install huggingface_hub==2.8.0
```
Run `report` from that `sing-vst-report` directory (so its ledger path `results/myvoice/ledger.json` is present); `report` uses your stored `--token` login and does not let shell `HF_TOKEN` override it.

`report` is checked out at `da96801095948ebe7d3ef82b4f7896360e8acae7` — the same commit as `EXPECTED_COMMIT`, which **includes the `run3.5` ledger record**. **Do not pass any of the six already-ledgered RUN 3 Job IDs** — `6b3656578ed4b5948fa0c821` (`run3.1`), `6b365bbb96fdc27e8a63d58f` (`run3.2`), `6b36602996fdc27e8a63dd18` (`run3.3`), `6b366dba96fdc27e8a63ea59` (`run3.4`), `6b3684708ed4b5948fa10f5d` (`run3.5` canary) or `6b3686c58ed4b5948fa11270` (`run3.5` full run) — **to `report` for RUN 4.** All six are already in `ledger.json` at this checkout (`prior_ids`, and their labels are `singvst_run=3` anyway, so the `singvst_run=4` server filter excludes them too). Pass `--job-id` **only** for Jobs launched for **RUN 4**:
- After the new RUN 4 canary only (section 4 step 5, run **before** launching the full run):
  `.venv-report/Scripts/python.exe tools/hf_jobs_runner.py report --job-id <CANARY_JOB_ID> --voice myvoice --run 4`
- For your **final gate response** on this gate (or any `failed:`/`owner-fixed:`/`budget-exhausted`/`switch-platform:` response once the full run or extra Jobs exist), pass **every** Job ID you launched **for RUN 4** (none of the six RUN 3 IDs above), e.g. RUN 4 canary plus full run:
  `.venv-report/Scripts/python.exe tools/hf_jobs_runner.py report --job-id <CANARY_JOB_ID> --job-id <FULL_RUN_JOB_ID> --voice myvoice --run 4`
  (Add one more `--job-id <ID>` for each additional Job you launched under RUN 4.) If `report` prints `report error: ...` and exits 3, read the message (e.g. a Job is not terminal yet, or an ID is missing/extra), fix that and run it again — do not hand-write lines.

## Questions
1. Are the recordings your own voice, or used with the singer's consent, and is this use within **Hugging Face's** terms? (Only answer `consent: yes` if yes to both.)
2. De-reverb: use the audio-separator model (licence unstated, C-043) or supply dry recordings (D-025)? This issue's value is **no de-reverb** (`DEREVERB=False`), using dry recordings. Changing it asks for a corrected response or re-run once.
3. This issue is pinned to **`hf_jobs`**. To switch to Colab or Kaggle instead, answer `switch-platform: colab` or `switch-platform: kaggle` with `<hours>` for HF Jobs (`budget-job:` lines for all RUN 4 Jobs run so far, from `report`). Colab's earlier terms flag must be resolved by you on Colab first; never open a second Google account.

## Allowed responses
`<hours>` below means the `budget-job:` lines produced by `report` in section 7 (oldest first, every Job launched for **RUN 4** including its canary — **never** repeating any RUN 3 Job lines from `run3.1`–`run3.5`, since each Job ID belongs to one ledger issue).

- `consent: yes, visibility: private, voice: myvoice, platform: hf_jobs, dereverb: no, epochs: 200` + `<hours>` + the `sha256sum` line for `upload-run4.tar` + **the attached `upload-run4.tar`**. Without `consent: yes` and `visibility: private` the response is treated as `stop`. If `voice`, `dereverb` or `epochs` (or `training.json` `epochs_requested` vs `EPOCHS=200`) differ from this issue, I ask once for a corrected response or re-run. If I cannot find the attachment by filename, I will ask you to upload `upload-run4.tar` via GitHub's web interface (*Add file → Upload files*) to a new branch `upload-myvoice-run4-<n>` (`n` = 1, then 2). **Attach only `upload-run4.tar` — never `out-run4.tar` or audio.**
- `owner-fixed: <D-045 numeric code from the owner: line, or params>` + `<hours>` — you fixed what `owner: <code> <message>` reported (or `params` for "parameters changed within run"); I ledger `<hours>` first and re-issue RUN 4 keeping its fixed parameters (and `EXPECTED_COMMIT` unchanged unless the governing rule requires otherwise). At most two `owner-fixed:` re-issues for RUN 4 (**currently 0 of 2 used, 2 left**), then `BLOCKED.md` (`prune:` is Kaggle-only and not offered here).
- `budget-exhausted` + `<hours>` — when the runner printed `budget: no checkpoint` (no loadable checkpoint within budget; no upload archive).
- `switch-platform: colab|kaggle` + `<hours>` — switch provider in a new RUN; `<hours>` reports the HF Jobs Jobs being left (`budget-job:` lines for RUN 4).
- `failed: <D-045 numeric stage code> <error text>` + `<hours>` — for a runner `failed: <code> ...` line, or `failed: 80 <status/message>` for a terminal provider failure with no runner line, `failed: 81 ...` for a missing durable artifact, or `failed: 82 ...` for provider timeout. Numeric codes: 1 consent/config; 2 clone/EXPECTED_COMMIT; 3 resume/params; 4 env/CUDA/toolchain/resources; 5 RVC assets; 6 preflight; 7 split; 8 prepare; 9 rvc-preprocess/f0/features; 10 rvc-files; 11 train; 12 export; 13 render-bin; 14 pack; 15 evaluate; 16 T-P20; 17 finalise/upload; 80 provider identity/inspect/accounting; 81 output mount/durable write; 82 timeout/self-stop; 83 canary. RUN 4 `failed:` allowance is **0 of 3 used (3 left)** (fresh per-RUN counters under D-046 — three `failed:` responses within RUN 4 exhaust it and lead to `BLOCKED.md`). Do not submit `failed:` for superseded RUN 3, and use `owner-fixed:` only after a real `owner:` line you fixed.
- `stop`, optionally + `<hours>`.

Responses starting with a listed keyword but missing a required part are asked for again (at most twice, then `BLOCKED.md`) without changing state; any other text is treated as `stop`. I update and commit `results/myvoice/ledger.json` after every response before acting on it.

## Response
failed: 17 command failed (rc 1): python -m zipfile -e TIGER_DS_v102_PACK.zip pack && python -m zipfile -e 'pack/Voice Library/TIGER_DS_v102.zip' tiger
budget-job: 6b3790ed8ed4b5948fa32f82 COMPLETED 391 3600
budget-job: 6b37985096fdc27e8a66080c ERROR 383 36000
