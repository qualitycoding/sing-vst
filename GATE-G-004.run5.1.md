# GATE G-004 — your hosted-GPU training run (RUN 5, HF Jobs)

Raised 2027-01-01T13:20Z by S-017 under D-047 / AM-05 (`plan/AMENDMENT-05.md`, your `confirm` to merge PR #6) as a **fresh RUN 5 on `hf_jobs`**. RUN 4 is closed after one formal `failed:` response (`run4.1`): your exact `failed: 17 command failed (rc 1): python -m zipfile -e TIGER_DS_v102_PACK.zip pack && python -m zipfile -e 'pack/Voice Library/TIGER_DS_v102.zip' tiger` response plus both `budget-job:` lines are archived verbatim in `GATE-G-004.run4.1.md` (covering canary Job `6b3790ed8ed4b5948fa32f82`, COMPLETED, 391 s, and full Job `6b37985096fdc27e8a66080c`, ERROR after 383 s). Root cause: `TIGER_DS_v102_PACK.zip` nests the inner zip at `pack/TIGER_DS_v102_PACK/Voice Library/TIGER_DS_v102.zip` (outer root folder `TIGER_DS_v102_PACK/`), which the runner's unzip path omitted. The runner path is now fixed on `impl` (`a96ac250`) with regression dry-run scenario `s12` (`d423de64`), and TIGER's pinned SHA-256 (`DR-02`) is unchanged. Ledger issue `run4.1` was committed **first** (`64a5e22`): 391 s and 383 s each round to 7 billed minutes = 0.1167 h, bringing cumulative ledger `hf_jobs` and `total` to **0.8835 h** (19.1165 h of the 20 h budget remaining). Because RUN 4 aborted before `start_session()` created `/output/run4/out/budget.json`, both `RESUME=False` and `RESUME=True` on `RUN=4` must refuse under R-130 — AM-05 opens fresh `/output/run5/` instead, deleting nothing from your HF bucket and leaving R-130 untouched.

**Budget/allowance state (fresh counters for RUN 5):** `failed:` is **0 of 3 used (3 left)** and `owner-fixed:` is **0 of 2 used (2 left)** for RUN 5 (counted from `GATE-G-004.run5.*.md`; none exist — RUN 4's `failed:` count of 1 of 3 does not carry into RUN 5). `owner-fixed:` is still valid **only** when the runner actually printed `owner: <code> ...` (or `params`) and you fixed that stated condition; never label a `failed:` or wrapper abort as `owner-fixed:`. `switch-platform:` and `stop` also remain available.

**Why `t4-small` and `EXPECTED_COMMIT`:** `t4-small` (1x T4 16 GB, `sm_75` — present in the image's torch `arch_list`, 15 GB RAM, 50 GB disk, $0.40/h) already passed your RUN 3 and RUN 4 canary checks on this bucket (`6b3790ed8ed4b5948fa32f82` COMPLETED). Per D-047 this is a new RUN, not an `owner-fixed:` pin-preserving re-issue, so `EXPECTED_COMMIT` is the current `impl` HEAD after AM-05 steps 1–3 (`20f4e1442ff2506a1ca6b88442b502aa75120771` — contains the `curl` preflight, the nested TIGER inner-zip path fix and the ledger through `run4.1`). **Replace `./hf-job.env` with the new 17-line block in section 3.**

**Canary-first and UNVERIFIED items:** `curl` and the nested TIGER zip layout are verified offline (including real-shell unzip in dry-run scenario `s12_tiger_pack_nested_layout`), and the real archive's central directory was inspected to confirm `dsacoustic/tiger_acou.onnx`, `dsvocoder/tgm_hifigan.onnx`, `dsacoustic/phonemes.txt` and `dsacoustic/tiger_fresh.emb` sit at the inner zip root, but `setup_tiger` and TIGER-guided training still have not run past unzipping on HF Jobs and remain **UNVERIFIED** until exercised (C-076, D-045, D-047). **The full RUN 5 training Job must not be launched until a fresh RUN 5 `t4-small` canary has finished `COMPLETED`, its `canary.json` has been synced back and checked (including `tools.curl`), and its terminal `budget-job:` line has refreshed the full-launch timeout values.**

## Privacy, secrets and cost guardrails (read first)
- Keep **every** Hugging Face bucket, repository and artifact **Private**: `jobs-artifacts` (where `-v ./recordings:/input:ro` syncs your local recordings before mounting them read-only in the Job) and `DrBoots/singvst-myvoice` (the `:rw` output mount). Never make any HF repository, bucket, Job artifact or package public (R-021, R-125, R-127).
- Your recordings, singing renders and voice packages are **never** uploaded to this GitHub repository (A-011, T-062). `upload-run5.tar` holds numbers, JSON, XML and logs only; `out-run5.tar` (renders/voice packages) **stays on your own computer** for G-001 listening — never attach or commit it.
- `HF_TOKEN` goes into Jobs **only** through `--secrets HF_TOKEN` in the launch command. Never put it in `hf-job.env`, a `-v` mount, a `--env` value, a URL, git config or a log (and never paste it to me).
- Log in on your own machine with a token, **never browser OAuth**: `hf auth login --token "$HF_TOKEN"` (or `python -m huggingface_hub.cli.hf auth login --token "$HF_TOKEN"` if `hf` is not on PATH) using your original fine-grained token that already passed `auth type: access_token`, `has job.write: True`. Plain `hf auth login` without `--token` starts browser OAuth and saves an `oauth-...` token that gets 403 on `POST /api/jobs`. Check with `hf auth list` that the active token is an access token (lesson L-20261230T195419Z).
- **Spend cap:** top up a small prepaid HF credit balance (~$10 is enough for the canary and initial GPU hours at $0.40/h on `t4-small`), confirm **auto-recharge is OFF** (so billing stops hard at $0 credit instead of charging your card repeatedly), and check your HF Credits card expiry date (`t4-small` is $0.40/h; a 20-minute canary costs about $0.14). The shared 20 GPU-hour voice budget (A-015) is **not** reset by RUN 5: 0.8835 h is already spent on `hf_jobs`.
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
   export RUN="5"
   ```
   **Shell `RUN` must equal `5` and match `RUN=5` in `./hf-job.env`:** the launch command sets the Job label `singvst_run=${RUN}` from the shell variable, so an unexported or stale `RUN="4"` in your terminal would give the Job the wrong label while `hf-job.env` says `5`.
   `EXPECTED_COMMIT` inside the Job comes from `hf-job.env` (`20f4e1442ff2506a1ca6b88442b502aa75120771` — current `impl` HEAD after the AM-05 merge, `run4.1` ledger/archive and nested TIGER zip path fix commits). The Job clones `sing-vst`, checks out exactly this 40-hex commit and verifies `git rev-parse HEAD` matches it.
3. Flavour for RUN 5 is **`t4-small`** on **both** canary and full run (15 GB RAM, 50 GB disk, 1x T4 16 GB VRAM, $0.40/h — verify it shows `available` in `hf jobs hardware` immediately before launch; if `t4-small` is unavailable at launch or `hf jobs run` rejects the flavour locally before printing a Job ID, stop and contact me — a local launch rejection before any Job exists is not a `failed:`). T4 has `sm_75` (in `arch_list`) and uses batch size 8 under the ≥14 GiB VRAM rule. Do not substitute `l4x1` (`sm_89` is not in the wheel's `arch_list`).

## 2. Create the private output bucket
Run exactly:
```bash
hf buckets create "$HF_NAMESPACE/singvst-$VOICE" --private
hf buckets settings "$HF_NAMESPACE/singvst-$VOICE" --private
```
(An already-exists message from `create` is harmless — and do **not** delete or empty the bucket: RUN 3's and RUN 4's canary records, `/output/run3/` and `/output/run4/` state stay untouched, while RUN 5 uses its own clean `/output/run5/` root. A cached `TIGER_DS_v102_PACK.zip` in the bucket's `assets-archive/tiger/` may be reused (it is hash-verified against the pinned SHA-256 before unzipping).) Also confirm the automatically created **`jobs-artifacts` bucket is Private** in your HF bucket settings — it receives the local `./recordings` sync.

## 3. Write `./hf-job.env` (owner-local, never committed)
Save this exact 17-key file as `./hf-job.env` in the working directory from section 1 (the last two lines are already the **canary** values `3600`/`1800`, matching section 4). It contains **no token** and **no recording path**; the runner rejects unknown keys, a different attestation, `PLATFORM_EXPECTED` other than `hf_jobs`, or invalid values with `owner: 1`. Keep every value below unchanged for the whole of RUN 5 except the two timeout lines as instructed in sections 4 and 5.

```text
CONSENT_CONFIRMED=True
ATTESTATION='I confirm these recordings are my own voice, or are used with the singer's consent, and that this use is within Hugging Face's terms.'
VOICE=myvoice
RUN=5
EXPECTED_COMMIT=20f4e1442ff2506a1ca6b88442b502aa75120771
RESUME=False
PLATFORM_EXPECTED=hf_jobs
PRIOR_VOICE_GPU_HOURS=0.0
PRIOR_HF_JOB_HOURS=0.8835
KILLED_HOURS=0.0
PRUNE=
DEREVERB=False
EPOCHS=200
SPEAKER_ID=0
GUIDE=tiger
JOB_TIMEOUT_SECONDS=3600
SELF_STOP_SECONDS=1800
```

The ledger's current cumulative figure for HF Jobs (`hf_jobs`) is **0.8835 h** (ledger `total` is also **0.8835 h**), so `PRIOR_VOICE_GPU_HOURS = ledger total − ledger hf_jobs = 0.0` and `PRIOR_HF_JOB_HOURS = 0.8835`. That `0.8835` already includes **all eight** ledgered Jobs (the six RUN 3 Jobs of `run3.1`–`run3.5` and the two RUN 4 Jobs of `run4.1`: canary `6b3790ed8ed4b5948fa32f82` and full run `6b37985096fdc27e8a66080c`) — never add any of them again, and `LiveBudget` also takes `max(PRIOR_HF_JOB_HOURS, server_hf_hours)` so a Job is never double-counted. `KILLED_HOURS` must stay `0.0` on HF Jobs: every killed, cancelled or errored HF Job is accounted through its `budget-job:` line, not `KILLED_HOURS`. The whole voice budget is **20 GPU hours** (`BUDGET_HOURS = 20`, A-015); `DEREVERB=False`, `EPOCHS=200`, `SPEAKER_ID=0`, `GUIDE=tiger`, `VOICE=myvoice` and `RUN=5` are fixed for RUN 5. `RESUME=False` requires a clean `/output/run5/` root (nothing under `run5/` yet — never point RUN 5 at `run3/`). Keep `PRUNE` empty (it is Kaggle-only).

## 4. Mandatory GPU canary FIRST (on `t4-small`, RUN 5 labels)
The canary runs only environment/CUDA/toolchain/build/CUDA-op/durable-write checks and writes **only** under `/output/canary/<JOB_ID>/` on the bucket — it never touches the voice run root `/output/run5/` and proves neither training duration nor quality. (The canary does not run `setup_tiger`, which is why we also check `tools.curl` explicitly and hardened the wrapper and pre-check.)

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
   (With 0.8835 h ledger total as current effective spent, the D-045 canary formulas `min(3600, floor((20 − spent)*3600))` and `min(1800, timeout − 60)` give 3600 and 1800.)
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
   Note the end of the command: `--attempts 1`, `--flavor t4-small`, `--timeout "${JOB_TIMEOUT_SECONDS}s"`, `singvst_run=${RUN}` (= 5), `--env-file ./hf-job.env --secrets HF_TOKEN`, both mounts, the digest-pinned image, the `curl`-hardened wrapper (installs `git ca-certificates ffmpeg curl` when any of `git`/`ffmpeg`/`curl` is missing, then asserts all three with `command -v` **before** cloning or `exec` — a failed assert prints `failed: 4 environment` before the runner ever starts), pip-seeded orchestrator venv, and final subcommand `canary` (its `JOB_TIMEOUT_SECONDS` is 3600 s = 1 h; the timeout clock includes image pull and mounts).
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

   If the canary did **not** complete or `canary.json` is missing/`"passed": false`: **do not run section 5**. Run `report` for the Jobs launched for RUN 5 so far (canary Job ID only at this point — section 7), and:
   - If the runner printed `owner: <code>` (now including `owner: 4` for a missing toolchain tool such as `curl`) and you fixed the stated condition: answer `owner-fixed: <code>` + `<hours>` (RUN 5 `owner-fixed:` allowance: **0 of 2 used, 2 left**). Any `owner-fixed:` re-issue of RUN 5 keeps `EXPECTED_COMMIT` `20f4e14…` unchanged unless the rule at the time says otherwise.
   - If the runner printed `failed: <code> ...` (or a wrapper `failed: 4 environment` / terminal provider failure code 80/81/82): answer `failed: <code> <error text>` + `<hours>` — RUN 5 `failed:` allowance is **0 of 3 used (3 left)**.
   - If you are unsure which response applies (for example a wrapper abort whose log text you want me to classify, or no clear `owner:`/`failed:` line): **stop and contact me first with the logs and `report` output** rather than guessing — do not submit `failed:` for a non-code hiccup and do not label a non-`owner:` failure `owner-fixed:`.
5. Get the canary's verified terminal `budget-job:` line **before launching the full run** (this also confirms it is terminal and on your account — section 7 has the one-time local setup; once the full Job is launched `report` will expect its ID too):
   `.venv-report/Scripts/python.exe tools/hf_jobs_runner.py report --job-id <CANARY_JOB_ID> --voice myvoice --run 5`

   It prints one line like `budget-job: <24hex> COMPLETED <billable_secs> 3600` (or with status `ERROR`/`CANCELED`/`DELETED`, or `unavailable` for `billable_secs`).

## 5. Refresh full-launch timeouts (no re-answer needed) and launch RUN 5
Per D-045, refresh the full-launch timeouts from effective spent = ledger `total` (**0.8835 h**) plus billed hours of any unledgered same-voice Jobs (the new RUN 5 canary below, plus any other Job launched after ledger `run4.1` that is not yet in the ledger — all eight earlier ledgered Jobs (`6b365657…`, `6b365bbb…`, `6b366029…`, `6b366dba…`, `6b368470…`, `6b3686c5…` and RUN 4's `6b3790ed…` and `6b379850…`) are already inside the 0.8835 h, so never add any of them again) — **without re-answering or changing this gate**. Run this with the canary's `billable_secs` (use its timeout if `unavailable`) and `timeout_secs` from step 4.5:
```bash
python - <<'PY'
import math
billable_secs = 0      # <-- replace with <billable_secs> from the canary budget-job line (or timeout_secs if 'unavailable')
timeout_secs = 3600    # <-- canary timeout_secs from the line
minutes = math.ceil(billable_secs / 60)
units = math.ceil(round((minutes / 60) * 10**4, 6))   # ceil4 hours in 10^-4 units
effective_spent = 0.8835 + units / 10000.0       # ledger total + this canary + any other unledgered Jobs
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
2. Launch the full RUN 5 training Job with this exact command (in a terminal where `MSYS_NO_PATHCONV=1` and the `HF_NAMESPACE`/`VOICE`/`RUN`/timeout variables are exported — or prefix with `MSYS_NO_PATHCONV=1`):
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
   Record the full run's 24-hex Job ID. It runs `check_toolchain_and_gpu` (now including `curl`) → `setup_tiger` → RVC prep/train/export/pack/evaluate/T-P20, then writes to the private bucket root and `/output/run5/`: `upload-run5.tar`, `upload-run5.tar.sha256`, `out-run5.tar`, `out-run5.tar.sha256`, and RUN state/manifests (`run5/hf-jobs.json`, `run5/jobs/<JOB_ID>.json`, `budget-voice.json` on the root, `final-hashes.json` inside the upload archive). Note `setup_tiger` unpacks the TIGER voicebank into the bucket's `voicebank/` area with pinned SHA-256 verification (`DR-02` — the pinned hash is never changed); the inner zip now extracts from `pack/TIGER_DS_v102_PACK/Voice Library/TIGER_DS_v102.zip` into `voicebank/tiger/` (if an older partial `voicebank/tiger/` exists it is simply overwritten cleanly by the verified archive), and `dsconfig.yaml` at the inner root uses the runner's documented default depth (`0.4`) if a depth field is absent.
   - If a Job stops with `owner: <code> <message>`, fix only what that condition requires (or report it). Do **not** change `VOICE`, `RUN`, `DEREVERB`, `EPOCHS`, `SPEAKER_ID`, `GUIDE` or `PLATFORM_EXPECTED` within RUN 5 (`params.json` enforces this; changing them gives `owner: 3`/`params`).
   - If you launch any further Job for RUN 5 (e.g. a resume after an `owner-fixed:` re-issue), keep the exact `singvst_voice=myvoice` and `singvst_run=5` labels and mounts and pass every Job ID you launched for RUN 5 to `report` — `report` cross-checks your supplied IDs against `list_jobs` for both labels and rejects a missing or extra ID.

## 6. Retrieve and verify the finished archives
Only **after** the full-run Job is terminal, run:
```bash
hf buckets sync "hf://buckets/${HF_NAMESPACE}/singvst-${VOICE}/" ./hf-output
(cd ./hf-output && sha256sum -c upload-run5.tar.sha256 && sha256sum -c out-run5.tar.sha256)
```
Verify locally that `upload-run5.tar` contains `final-hashes.json` and `hf-jobs.json`, and that every digest in `final-hashes.json` `members` matches its extracted member and covers every other regular file in the tar. **Never put `out-run5.tar` or `out-run5.tar.sha256` in the GitHub repo** — keep `out-run5.tar` on your computer for G-001.

## 7. Local `report` setup and the HF Jobs `<hours>` format
On HF Jobs, `<hours>` is **never `hours-used:`**. It is the exact `budget-job:` output of the runner's `report` subcommand — one line per terminal Job launched for **RUN 5** (canary **included**, plus any additional RUN 5 Jobs), oldest first:
`budget-job: <24-hex JOB_ID> <COMPLETED|ERROR|CANCELED|DELETED> <billable_secs|unavailable> <timeout_secs>`
(or exactly `budget-job: none` only if no Job for RUN 5 ran at all, which is not the case once you run the canary). `report` computes `billable_secs` itself from HF's API (`0` before start, otherwise `min(durations.total_secs, timeout_secs)`; `unavailable` charges full timeout), checks terminal status, labels, owner and the full set of Jobs carrying `singvst_voice=myvoice` and `singvst_run=5`, and never prints credentials. Do not type `budget-job:` lines from memory.

One-time local setup for `report` — Windows Git Bash paths shown (`.venv-report/Scripts/python.exe`); on macOS/Linux substitute `.venv-report/bin/python` and `python3` (in a separate directory from `./hf-job.env`; uses `uv`, or `python -m venv .venv-report && .venv-report/Scripts/python.exe -m pip install huggingface_hub==2.8.0` instead if you do not have `uv`). `report` only calls the HF API in pure Python (no container mounts), so `MSYS_NO_PATHCONV=1` is not required for `report` itself:
```bash
cd /d/singvst-hf
if [ ! -d sing-vst-report/.git ]; then git clone https://github.com/qualitycoding/sing-vst.git sing-vst-report; fi
cd sing-vst-report
git fetch origin
git checkout 20f4e1442ff2506a1ca6b88442b502aa75120771
python -m venv .venv-report
.venv-report/Scripts/python.exe -m pip install huggingface_hub==2.8.0
```
Run `report` from that `sing-vst-report` directory (so its ledger path `results/myvoice/ledger.json` is present); `report` uses your stored `--token` login and does not let shell `HF_TOKEN` override it.

`report` is checked out at `20f4e1442ff2506a1ca6b88442b502aa75120771` — the same commit as `EXPECTED_COMMIT`, which **includes the `run4.1` ledger record**. **Do not pass any of the eight already-ledgered HF Job IDs** — RUN 3's `6b3656578ed4b5948fa0c821` (`run3.1`), `6b365bbb96fdc27e8a63d58f` (`run3.2`), `6b36602996fdc27e8a63dd18` (`run3.3`), `6b366dba96fdc27e8a63ea59` (`run3.4`), `6b3684708ed4b5948fa10f5d` (`run3.5` canary) and `6b3686c58ed4b5948fa11270` (`run3.5` full run), plus RUN 4's `6b3790ed8ed4b5948fa32f82` (`run4.1` canary) and `6b37985096fdc27e8a66080c` (`run4.1` full run) — **to `report` for RUN 5.** All eight are already in `ledger.json` at this checkout (`prior_ids`), and their labels are `singvst_run=3` or `singvst_run=4` so the `singvst_run=5` server filter excludes them too. Pass `--job-id` **only** for Jobs launched for **RUN 5** (whose labels are `singvst_run=5`):
- After the new RUN 5 canary only (section 4 step 5, run **before** launching the full run):
  `.venv-report/Scripts/python.exe tools/hf_jobs_runner.py report --job-id <CANARY_JOB_ID> --voice myvoice --run 5`
- For your **final gate response** on this gate (or any `failed:`/`owner-fixed:`/`budget-exhausted`/`switch-platform:` response once the full run or extra Jobs exist), pass **every** Job ID you launched **for RUN 5** (none of the eight RUN 3/RUN 4 IDs above), e.g. RUN 5 canary plus full run:
  `.venv-report/Scripts/python.exe tools/hf_jobs_runner.py report --job-id <CANARY_JOB_ID> --job-id <FULL_RUN_JOB_ID> --voice myvoice --run 5`
  (Add one more `--job-id <ID>` for each additional Job you launched under RUN 5.) If `report` prints `report error: ...` and exits 3, read the message (e.g. a Job is not terminal yet, or an ID is missing/extra), fix that and run it again — do not hand-write lines.

## Questions
1. Are the recordings your own voice, or used with the singer's consent, and is this use within **Hugging Face's** terms? (Only answer `consent: yes` if yes to both.)
2. De-reverb: use the audio-separator model (licence unstated, C-043) or supply dry recordings (D-025)? This issue's value is **no de-reverb** (`DEREVERB=False`), using dry recordings. Changing it asks for a corrected response or re-run once.
3. This issue is pinned to **`hf_jobs`**. To switch to Colab or Kaggle instead, answer `switch-platform: colab` or `switch-platform: kaggle` with `<hours>` for HF Jobs (`budget-job:` lines for all RUN 5 Jobs run so far, from `report`). Colab's earlier terms flag must be resolved by you on Colab first; never open a second Google account.

## Allowed responses
`<hours>` below means the `budget-job:` lines produced by `report` in section 7 (oldest first, every Job launched for **RUN 5** including its canary — **never** repeating any RUN 3 or RUN 4 Job lines from `run3.1`–`run3.5` or `run4.1`, since each Job ID belongs to one ledger issue).

- `consent: yes, visibility: private, voice: myvoice, platform: hf_jobs, dereverb: no, epochs: 200` + `<hours>` + the `sha256sum` line for `upload-run5.tar` + **the attached `upload-run5.tar`**. Without `consent: yes` and `visibility: private` the response is treated as `stop`. If `voice`, `dereverb` or `epochs` (or `training.json` `epochs_requested` vs `EPOCHS=200`) differ from this issue, I ask once for a corrected response or re-run. If I cannot find the attachment by filename, I will ask you to upload `upload-run5.tar` via GitHub's web interface (*Add file → Upload files*) to a new branch `upload-myvoice-run5-<n>` (`n` = 1, then 2). **Attach only `upload-run5.tar` — never `out-run5.tar` or audio.**
- `owner-fixed: <D-045 numeric code from the owner: line, or params>` + `<hours>` — you fixed what `owner: <code> <message>` reported (or `params` for "parameters changed within run"); I ledger `<hours>` first and re-issue RUN 5 keeping its fixed parameters (and `EXPECTED_COMMIT` unchanged unless the governing rule requires otherwise). At most two `owner-fixed:` re-issues for RUN 5 (**currently 0 of 2 used, 2 left**), then `BLOCKED.md` (`prune:` is Kaggle-only and not offered here).
- `budget-exhausted` + `<hours>` — when the runner printed `budget: no checkpoint` (no loadable checkpoint within budget; no upload archive).
- `switch-platform: colab|kaggle` + `<hours>` — switch provider in a new RUN; `<hours>` reports the HF Jobs Jobs being left (`budget-job:` lines for RUN 5).
- `failed: <D-045 numeric stage code> <error text>` + `<hours>` — for a runner `failed: <code> ...` line, or `failed: 80 <status/message>` for a terminal provider failure with no runner line, `failed: 81 ...` for a missing durable artifact, or `failed: 82 ...` for provider timeout. Numeric codes: 1 consent/config; 2 clone/EXPECTED_COMMIT; 3 resume/params; 4 env/CUDA/toolchain/resources; 5 RVC assets; 6 preflight; 7 split; 8 prepare; 9 rvc-preprocess/f0/features; 10 rvc-files; 11 train; 12 export; 13 render-bin; 14 pack; 15 evaluate; 16 T-P20; 17 finalise/upload; 80 provider identity/inspect/accounting; 81 output mount/durable write; 82 timeout/self-stop; 83 canary. RUN 5 `failed:` allowance is **0 of 3 used (3 left)** (fresh per-RUN counters under D-047 — three `failed:` responses within RUN 5 exhaust it and lead to `BLOCKED.md`). Do not submit `failed:` for closed RUN 3 or RUN 4, and use `owner-fixed:` only after a real `owner:` line you fixed.
- `stop`, optionally + `<hours>`.

Responses starting with a listed keyword but missing a required part are asked for again (at most twice, then `BLOCKED.md`) without changing state; any other text is treated as `stop`. I update and commit `results/myvoice/ledger.json` after every response before acting on it.

## Response
failed: 9 command failed (rc 1): python train/preprocess.py /output/run5/prepared/segments 48000 8 /work/rvc/logs/myvoice-run5 False 3.0
budget-job: 6b37a7a196fdc27e8a66294d COMPLETED 320 3600
budget-job: 6b37aaa88ed4b5948fa37262 ERROR 520 36000
