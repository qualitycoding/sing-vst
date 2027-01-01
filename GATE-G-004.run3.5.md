# GATE G-004 — your hosted-GPU training run (RUN 3, HF Jobs)

Raised 2026-12-31T16:29Z by S-017 on an `owner-fixed: 4` re-issue for **RUN 3 (`hf_jobs`)** after your response reporting the `owner: 4` stop of canary Job `6b366dba96fdc27e8a63ea59` on `l4x1` (recorded verbatim with `budget-job: 6b366dba96fdc27e8a63ea59 COMPLETED 1136 3600` in `GATE-G-004.run3.4.md`; earlier RUN 3 issues are archived as `GATE-G-004.run3.1.md`–`GATE-G-004.run3.3.md`). Root cause: on `l4x1` (compute capability `sm_89`), the pinned image's `torch 2.7.1+cu128` wheel reports `torch.cuda.get_arch_list()` = `['sm_75', 'sm_80', 'sm_86', 'sm_90', 'sm_100', 'sm_120', 'compute_120']` — `sm_89` is not in the prebuilt wheel's arch list, and the runner's R-044/D-045 check requires an exact match before training (`owner: 4 … choose a T4 or newer`, exit 0 hence HF `COMPLETED` status with `passed:false`). The owner fixed the stated condition by choosing a T4 flavour: `t4-small` (compute capability `sm_75`, which IS in `arch_list`). Per `owner-fixed:` rules, `EXPECTED_COMMIT` and RUN 3 fixed parameters are **unchanged**. Ledger issue `run3.4` has been committed first in `results/myvoice/ledger.json` (1136 s → 19 billed minutes → `0.3167 h`; ledger `hf_jobs` and `total` are now `0.4834`).

**Budget/allowance state:** `failed:` allowance remains **EXHAUSTED: 3 of 3 used (0 left)** — any response starting `failed:` on RUN 3 goes straight to `BLOCKED.md`. This re-issue used your first `owner-fixed:` response: `owner-fixed:` re-issues are now **1 of 2 used (1 left)** (allowed here because the pre-archival archived count was 0 < 2). Never label a non-`owner:` failure as `owner-fixed:`; if a non-`owner:` failure occurs, contact me with logs and `report` output first rather than sending `failed:`. `switch-platform:` and `stop` also remain available.

**Flavour change (`l4x1` → `t4-small`), per D-045's flavour rule:** `t4-small` is explicitly named in D-045 (15 GB RAM ≥ 10 GiB runner minimum, 50 GB disk, same 16 GB T4 GPU / `sm_75`, **$0.40/h** vs $0.80/h on `l4x1` — cheaper and half the host-RAM footprint of `t4-medium`, avoiding both the `l4x1` `sm_89` wheel mismatch and the `t4-medium` 30 GB-RAM pool). Per D-045 a flavour change keeps the **same timeout, accounting and canary requirements**, so **both canary and full run on this issue use `--flavor t4-small`**, and the `t4-small` canary must pass before full launch. Flavour is not in `params.json`, so `RUN=3`, `RESUME=False` and parameter identity are unchanged. `check_toolchain_and_gpu` will find `sm_75` in torch's `arch_list`. Wrapper keeps the `git`/`ffmpeg` `apt-get` bootstrap and pip-seeded orchestrator venv (`hf_jobs_runner.py` unchanged). **Replace `./hf-job.env` with the new 17-line block in section 3** (`PRIOR_HF_JOB_HOURS` changed to `0.4834`; `EXPECTED_COMMIT` unchanged at `d505f47…` per the `owner-fixed:` pin rule).

**Canary-first and UNVERIFIED items:** HF's CPU smoke test proved only that the 24 pinned RVC weight files download on HF Jobs. GPU availability, CUDA compatibility, the `singvst-render` build on this image, full training and training duration remain **UNVERIFIED** until the billed GPU canary and full run complete (C-076, D-045). **The full RUN 3 training Job must not be launched until a `t4-small` canary has finished `COMPLETED`, its `canary.json` has been synced back and checked, and its terminal `budget-job:` line has refreshed the full-launch timeout values.**

## Privacy, secrets and cost guardrails (read first)
- Keep **every** Hugging Face bucket, repository and artifact **Private**: `jobs-artifacts` (where `-v ./recordings:/input:ro` syncs your local recordings before mounting them read-only in the Job) and `DrBoots/singvst-myvoice` (the `:rw` output mount). Never make any HF repository, bucket, Job artifact or package public (R-021, R-125, R-127).
- Your recordings, singing renders and voice packages are **never** uploaded to this GitHub repository (A-011, T-062). `upload-run3.tar` holds numbers, JSON, XML and logs only; `out-run3.tar` (renders/voice packages) **stays on your own computer** for G-001 listening — never attach or commit it.
- `HF_TOKEN` goes into Jobs **only** through `--secrets HF_TOKEN` in the launch command. Never put it in `hf-job.env`, a `-v` mount, a `--env` value, a URL, git config or a log (and never paste it to me).
- Log in on your own machine with a token, **never browser OAuth**: `hf auth login --token "$HF_TOKEN"` (or `python -m huggingface_hub.cli.hf auth login --token "$HF_TOKEN"` if `hf` is not on PATH) using your original fine-grained token that already passed `auth type: access_token`, `has job.write: True`. Plain `hf auth login` without `--token` starts browser OAuth and saves an `oauth-...` token that gets 403 on `POST /api/jobs`. Check with `hf auth list` that the active token is an access token (lesson L-20261230T195419Z).
- **Spend cap:** top up a small prepaid HF credit balance (~$10 is enough for the canary and initial GPU hours at $0.40/h on `t4-small`), confirm **auto-recharge is OFF** (so billing stops hard at $0 credit instead of charging your card repeatedly), and check your HF Credits card expiry date (`t4-small` is $0.40/h; a 20-minute canary costs about $0.14).
- Guide voicebank: TIGER DiffSinger v102 is for **personal, non-commercial use only** (G-005, C-037) and is never committed or redistributed.

## 1. Prepare your local folder and variables
Run the launch steps from a working directory on your own computer (your machine is **Windows with Git Bash (MSYS/UCRT64)** and native Windows Python, using `/d/singvst-hf` i.e. `D:\singvst-hf`). Keep this separate from any git clone used later for `report`.
   **Windows Git Bash rule (MSYS path conversion):** Git Bash rewrites arguments like `-v ./recordings:/input:ro` for native Windows programs into broken Windows path lists (`./recordings;C:\Program Files\Git\input;ro`, which HF rejects with `Missing mount path in volume spec ...;...;ro`). Export `MSYS_NO_PATHCONV=1` in the **same terminal before every `hf jobs run`** (it is exported in the block below — re-export it if you open a new terminal window, or prefix a single command with `MSYS_NO_PATHCONV=1`). This affects only local launching: inside the HF Job the container is Linux, so `/input`, `/output` and `/work` stay unchanged. On Windows PowerShell there is no MSYS conversion (`$env:JOB_TIMEOUT_SECONDS="3600"` syntax; line continuations with backtick `` ` `` or one line). Use `python` (not `python3`, which may not exist on Windows) for local Python commands; `python -m huggingface_hub.cli.hf` is equivalent to `hf` if `hf` is not on PATH — `MSYS_NO_PATHCONV=1` still applies.

1. Put your recordings as **flat `.wav` or `.flac` files directly inside `./recordings/`** (no subfolders): the same 14 consented recordings used in the private Kaggle dataset `singvst-myvoice` (download them from your private Kaggle dataset or use your original local copies). Requirements checked before training: **at least 10 files**, and after the ~10% by-file split the held-out file(s) total **≥ 30 s** and training files **≥ 10 minutes** measured on raw audio. `./recordings` is mounted read-only at `/input` (`./recordings:/input:ro`).
2. Export the shell variables used by the exact launch commands (keep these exported in the same terminal for canary and full run):
   ```bash
   export MSYS_NO_PATHCONV=1
   export HF_NAMESPACE="DrBoots"
   export VOICE="myvoice"
   export RUN="3"
   ```
   `EXPECTED_COMMIT` inside the Job comes from `hf-job.env` (`d505f47d40035dab28399e1d282ee9697e55e7b0` — unchanged from the previous issue per the `owner-fixed:` pin rule; contains the D-045 runner and the ledger through `run3.3`). The Job clones `sing-vst`, checks out exactly this 40-hex commit and verifies `git rev-parse HEAD` matches it.
3. Flavour for this issue is **`t4-small`** (15 GB RAM, 50 GB disk, 1x T4 16 GB VRAM, $0.40/h — verify it shows `available` in `hf jobs hardware` immediately before launch; if `t4-small` is unavailable at launch or `hf jobs run` rejects the flavour locally before printing a Job ID, stop and contact me — a local launch rejection before any Job exists is not a `failed:`). Keep `--flavor t4-small` in both the canary and full-run commands (canary must test the same flavour as the training Job). T4 has `sm_75` (in `arch_list`) and uses batch size 8 under the ≥14 GiB VRAM rule.

## 2. Create the private output bucket
Run exactly:
```bash
hf buckets create "$HF_NAMESPACE/singvst-$VOICE" --private
hf buckets settings "$HF_NAMESPACE/singvst-$VOICE" --private
```
(An already-exists message from `create` is harmless.) Also confirm the automatically created **`jobs-artifacts` bucket is Private** in your HF bucket settings — it receives the local `./recordings` sync.

## 3. Write `./hf-job.env` (owner-local, never committed)
Save this exact 17-key file as `./hf-job.env` in the working directory from section 1. It contains **no token** and **no recording path**; the runner rejects unknown keys, a different attestation, `PLATFORM_EXPECTED` other than `hf_jobs`, or invalid values with `owner: 1`. Keep every value below unchanged for the whole of RUN 3 except the two timeout lines as instructed in sections 4 and 5.

```text
CONSENT_CONFIRMED=True
ATTESTATION='I confirm these recordings are my own voice, or are used with the singer's consent, and that this use is within Hugging Face's terms.'
VOICE=myvoice
RUN=3
EXPECTED_COMMIT=d505f47d40035dab28399e1d282ee9697e55e7b0
RESUME=False
PLATFORM_EXPECTED=hf_jobs
PRIOR_VOICE_GPU_HOURS=0.0
PRIOR_HF_JOB_HOURS=0.4834
KILLED_HOURS=0.0
PRUNE=
DEREVERB=False
EPOCHS=200
SPEAKER_ID=0
GUIDE=tiger
JOB_TIMEOUT_SECONDS=36000
SELF_STOP_SECONDS=32400
```

The ledger's current figure for HF Jobs (`hf_jobs`) is **0.4834 h** (ledger `total` is also **0.4834 h**), so `PRIOR_VOICE_GPU_HOURS = ledger total − ledger hf_jobs = 0.0` and `PRIOR_HF_JOB_HOURS = 0.4834` (all prior RUN 3 Jobs' billed time, including canary `6b366dba…` which is already ledgered). `LiveBudget` also takes `max(PRIOR_HF_JOB_HOURS, server_hf_hours)` so this canary is never double-counted. `KILLED_HOURS` must stay `0.0` on HF Jobs: every killed, cancelled or errored HF Job is accounted through its `budget-job:` line, not `KILLED_HOURS`. The whole voice budget is **20 GPU hours** (`BUDGET_HOURS = 20`, A-015); `DEREVERB=False`, `EPOCHS=200`, `SPEAKER_ID=0`, `GUIDE=tiger` and `VOICE=myvoice` are fixed for RUN 3. Keep `PRUNE` empty (it is Kaggle-only).

## 4. Mandatory GPU canary FIRST (on `t4-small`, RUN 3 labels)
The canary runs only environment/CUDA/toolchain/build/CUDA-op/durable-write checks and writes **only** under `/output/canary/<JOB_ID>/` on the bucket — it never touches the voice run root `/output/run3/` and proves neither training duration nor quality.

1. Set the **canary** timeouts in **both** places (the runner stops with `owner: 4` if the Job's `HF_JOB_TIMEOUT` from `--timeout` does not equal `JOB_TIMEOUT_SECONDS` from `hf-job.env`):
   - In `./hf-job.env`, change the last two lines to:
     ```text
     JOB_TIMEOUT_SECONDS=3600
     SELF_STOP_SECONDS=1800
     ```
   - In the shell (same terminal that runs `hf jobs run`):
     ```bash
     export JOB_TIMEOUT_SECONDS=3600
     export SELF_STOP_SECONDS=1800
     ```
   (With 0.4834 h ledger total as current effective spent, the D-045 canary formulas `min(3600, floor((20 − spent)*3600))` and `min(1800, timeout − 60)` give 3600 and 1800.)
2. Launch the canary with this exact command (from the working directory containing `hf-job.env` and `./recordings`; make sure `MSYS_NO_PATHCONV=1` is exported in this terminal first — or prefix the command with `MSYS_NO_PATHCONV=1`):
   ```bash
hf jobs run --detach --attempts 1 --flavor t4-small \
  --timeout "${JOB_TIMEOUT_SECONDS}s" \
  --label "singvst_voice=${VOICE}" --label "singvst_run=${RUN}" \
  --env-file ./hf-job.env --secrets HF_TOKEN \
  -v ./recordings:/input:ro \
  -v "hf://buckets/${HF_NAMESPACE}/singvst-${VOICE}:/output:rw" \
  pytorch/pytorch:2.7.1-cuda12.8-cudnn9-devel@sha256:3d614dfd422b7e43647491cbf07d6acc516c032fc49c594a94afdebd52552fb9 -- \
  bash -lc 'set -euo pipefail; if ! { command -v git >/dev/null 2>&1 && command -v ffmpeg >/dev/null 2>&1; }; then if ! { apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq git ca-certificates ffmpeg; }; then echo "failed: 4 environment" >&2; exit 1; fi; fi; if ! { git clone https://github.com/qualitycoding/sing-vst.git /work/sing-vst && cd /work/sing-vst && git checkout "$EXPECTED_COMMIT" && test "$(git rev-parse HEAD)" = "$EXPECTED_COMMIT"; }; then echo "failed: 2 clone/EXPECTED_COMMIT" >&2; exit 1; fi; if ! { python3 -m pip install uv==0.13.1 && uv venv --python 3.12 --python-preference only-managed /work/orchestrator && uv pip install --python /work/orchestrator/bin/python huggingface_hub==2.8.0 pip; }; then echo "failed: 4 environment" >&2; exit 1; fi; exec /work/orchestrator/bin/python tools/hf_jobs_runner.py canary'
   ```
   Note the end of the command: `--attempts 1`, `--timeout "${JOB_TIMEOUT_SECONDS}s"`, `--env-file ./hf-job.env --secrets HF_TOKEN`, both mounts, the digest-pinned image, the `apt-get` `git`/`ffmpeg` bootstrap and pip-seeded orchestrator venv before the unchanged clone group, and final subcommand `canary` (its `JOB_TIMEOUT_SECONDS` is 3600 s = 1 h; the timeout clock includes image pull and mounts).
3. `hf jobs run` prints the new **24-hex Job ID** (and Job URL). Record it as `CANARY_JOB_ID`. **Wait until the canary Job reaches a terminal status** (`COMPLETED`, or an error/cancelled status). Do not launch the full run while it is nonterminal — a second nonterminal Job for this voice triggers `owner: 80`.
4. Once terminal, sync the bucket down to your computer and inspect the canary record:
   ```bash
   hf buckets sync "hf://buckets/${HF_NAMESPACE}/singvst-${VOICE}/" ./hf-output
   ```
   Check `./hf-output/canary/<CANARY_JOB_ID>/canary.json` and `write-probe.json` exist. In `canary.json` verify:
   - `"passed": true` and `"durable_write_ok": true`
   - `"python"` starts with `"3.12."` and `"torch"` starts with `"2.7.1"`
   - `"cuda_op_ok": true`, `"render_bin_build_ok": true` and `"check_voice_last_line"` starts with `ok `
   - `"ram_gib" >= 10`, plus recorded `gpu_name`, `gpu_vram_gib` (T4 ≈ 15–16 GiB), `arch_list`, `root_free_gib` and `tools` (`nvcc`, `cmake`, `g++`, `ffmpeg`).
   If the canary did **not** complete or `canary.json` is missing/`"passed": false`: **do not run section 5**. Go to section 7, run `report` for the canary Job ID, and stop and contact me first with the logs and `report` output (do NOT send `failed:` — 0 remain and `failed:` would trigger `BLOCKED.md`). If the runner printed `owner: <code>`, fix the stated condition and answer `owner-fixed: <code>` + `<hours>`.
5. Get the canary's verified terminal `budget-job:` line (this also confirms it is terminal and on your account — section 7 has the one-time local setup):
   `.venv-report/Scripts/python.exe tools/hf_jobs_runner.py report --job-id <CANARY_JOB_ID> --voice myvoice --run 3`

   It prints one line like `budget-job: <24hex> COMPLETED <billable_secs> 3600` (or with status `ERROR`/`CANCELED`/`DELETED`, or `unavailable` for `billable_secs`).

## 5. Refresh full-launch timeouts (no re-answer needed) and launch RUN 3
Per D-045, refresh the full-launch timeouts from effective spent = ledger `total` (**0.4834 h**) plus billed hours of any unledgered same-voice Jobs (the new canary below, plus any other Job launched after ledger `run3.4` that is not yet in the ledger — all four earlier Jobs `6b365657…`, `6b365bbb…`, `6b366029…` and `6b366dba…` are already inside the 0.4834 h, so never add any of them again) — **without re-answering or changing this gate**. Run this with the canary's `billable_secs` (use its timeout if `unavailable`) and `timeout_secs` from step 4.5:
```bash
python - <<'PY'
import math
billable_secs = 0      # <-- replace with <billable_secs> from the canary budget-job line (or timeout_secs if 'unavailable')
timeout_secs = 3600    # <-- canary timeout_secs from the line
minutes = math.ceil(billable_secs / 60)
units = math.ceil(round((minutes / 60) * 10**4, 6))   # ceil4 hours in 10^-4 units
effective_spent = 0.4834 + units / 10000.0       # ledger total + this canary + any other unledgered Jobs
rem_s = int(math.floor((20 - effective_spent) * 3600))
job_timeout = min(36000, rem_s)
self_stop = min(32400, job_timeout - 3600)
print("JOB_TIMEOUT_SECONDS =", job_timeout, "SELF_STOP_SECONDS =", self_stop)
assert job_timeout >= 7200 and self_stop > 0, "budget-exhausted: report budget-exhausted + budget-job lines instead"
PY
```
(For any canary under 10 billed hours this still evaluates to `JOB_TIMEOUT_SECONDS = 36000`, `SELF_STOP_SECONDS = 32400`.) Then:
1. Put those two printed values into the last two lines of `./hf-job.env` and export the identical values in the same shell:
   ```bash
   export JOB_TIMEOUT_SECONDS=<printed JOB_TIMEOUT_SECONDS>
   export SELF_STOP_SECONDS=<printed SELF_STOP_SECONDS>
   ```
2. Launch the full RUN 3 training Job with this exact command (in a terminal where `MSYS_NO_PATHCONV=1` and the `HF_NAMESPACE`/`VOICE`/`RUN`/timeout variables are exported — or prefix with `MSYS_NO_PATHCONV=1`):
   ```bash
hf jobs run --detach --attempts 1 --flavor t4-small \
  --timeout "${JOB_TIMEOUT_SECONDS}s" \
  --label "singvst_voice=${VOICE}" --label "singvst_run=${RUN}" \
  --env-file ./hf-job.env --secrets HF_TOKEN \
  -v ./recordings:/input:ro \
  -v "hf://buckets/${HF_NAMESPACE}/singvst-${VOICE}:/output:rw" \
  pytorch/pytorch:2.7.1-cuda12.8-cudnn9-devel@sha256:3d614dfd422b7e43647491cbf07d6acc516c032fc49c594a94afdebd52552fb9 -- \
  bash -lc 'set -euo pipefail; if ! { command -v git >/dev/null 2>&1 && command -v ffmpeg >/dev/null 2>&1; }; then if ! { apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq git ca-certificates ffmpeg; }; then echo "failed: 4 environment" >&2; exit 1; fi; fi; if ! { git clone https://github.com/qualitycoding/sing-vst.git /work/sing-vst && cd /work/sing-vst && git checkout "$EXPECTED_COMMIT" && test "$(git rev-parse HEAD)" = "$EXPECTED_COMMIT"; }; then echo "failed: 2 clone/EXPECTED_COMMIT" >&2; exit 1; fi; if ! { python3 -m pip install uv==0.13.1 && uv venv --python 3.12 --python-preference only-managed /work/orchestrator && uv pip install --python /work/orchestrator/bin/python huggingface_hub==2.8.0 pip; }; then echo "failed: 4 environment" >&2; exit 1; fi; exec /work/orchestrator/bin/python tools/hf_jobs_runner.py run'
   ```
   Record the full run's 24-hex Job ID. It trains, exports ONNX, packs, runs the held-out evaluation and T-P20, then writes to the private bucket root: `upload-run3.tar`, `upload-run3.tar.sha256`, `out-run3.tar`, `out-run3.tar.sha256`, and RUN state/manifests (`run3/hf-jobs.json`, `run3/jobs/<JOB_ID>.json`, `budget-voice.json` on the root, `final-hashes.json` inside the upload archive).
   - If a Job stops with `owner: <code> <message>`, fix only what that condition requires (or report it). Do **not** change `VOICE`, `RUN`, `DEREVERB`, `EPOCHS`, `SPEAKER_ID`, `GUIDE` or `PLATFORM_EXPECTED` within RUN 3 (`params.json` enforces this).
   - If you launch any further Job for RUN 3, keep the exact `singvst_voice=myvoice` and `singvst_run=3` labels and mounts and pass every Job ID you launched for this issue to `report` — `report` cross-checks your supplied IDs against `list_jobs` for both labels and rejects a missing or extra ID.

## 6. Retrieve and verify the finished archives
Only **after** the full-run Job is terminal, run:
```bash
hf buckets sync "hf://buckets/${HF_NAMESPACE}/singvst-${VOICE}/" ./hf-output
(cd ./hf-output && sha256sum -c upload-run3.tar.sha256 && sha256sum -c out-run3.tar.sha256)
```
Verify locally that `upload-run3.tar` contains `final-hashes.json` and `hf-jobs.json`, and that every digest in `final-hashes.json` `members` matches its extracted member and covers every other regular file in the tar. **Never put `out-run3.tar` or `out-run3.tar.sha256` in the GitHub repo** — keep `out-run3.tar` on your computer for G-001.

## 7. Local `report` setup and the HF Jobs `<hours>` format
On HF Jobs, `<hours>` is **never `hours-used:`**. It is the exact `budget-job:` output of the runner's `report` subcommand — one line per terminal Job launched for this issue (canary **included**), oldest first:
`budget-job: <24-hex JOB_ID> <COMPLETED|ERROR|CANCELED|DELETED> <billable_secs|unavailable> <timeout_secs>`
(or exactly `budget-job: none` only if no Job for this issue ran at all, which is not the case once you run the canary). `report` computes `billable_secs` itself from HF's API (`0` before start, otherwise `min(durations.total_secs, timeout_secs)`; `unavailable` charges full timeout), checks terminal status, labels, owner and the full set of Jobs carrying `singvst_voice=myvoice` and `singvst_run=3`, and never prints credentials. Do not type `budget-job:` lines from memory.

One-time local setup for `report` — Windows Git Bash paths shown (`.venv-report/Scripts/python.exe`); on macOS/Linux substitute `.venv-report/bin/python` and `python3` (in a separate directory from `./hf-job.env`; uses `uv`, or `python -m venv .venv-report && .venv-report/Scripts/python.exe -m pip install huggingface_hub==2.8.0` instead if you do not have `uv`). `report` only calls the HF API in pure Python (no container mounts), so `MSYS_NO_PATHCONV=1` is not required for `report` itself:
```bash
cd /d/singvst-hf
if [ ! -d sing-vst-report/.git ]; then git clone https://github.com/qualitycoding/sing-vst.git sing-vst-report; fi
cd sing-vst-report
git fetch origin
git checkout 211d48f563046e41ccddb9ec506f089e1e73eea8
python -m venv .venv-report
.venv-report/Scripts/python.exe -m pip install huggingface_hub==2.8.0
```
Run `report` from that `sing-vst-report` directory (so its ledger path `results/myvoice/ledger.json` is present); `report` uses your stored `--token` login and does not let shell `HF_TOKEN` override it:
**Do not pass any of the four already-ledgered Job IDs (`6b3656578ed4b5948fa0c821` from `run3.1`, `6b365bbb96fdc27e8a63d58f` from `run3.2`, `6b36602996fdc27e8a63dd18` from `run3.3`, or `6b366dba96fdc27e8a63ea59` from `run3.4`) to `report` for this re-issue.** All four are already in `ledger.json` at the checkout above (`211d48f…`, the `run3.4` ledger commit — intentionally newer than the unchanged Job pin `d505f47…` so `prior_ids` includes `run3.4`), so `report` puts all four in `prior_ids` and excludes them from the server Job set automatically. Pass `--job-id` for Jobs of **this `t4-small` re-issued gate only**:
- After the new canary only (section 4 step 5):
  `.venv-report/Scripts/python.exe tools/hf_jobs_runner.py report --job-id <NEW_CANARY_JOB_ID> --voice myvoice --run 3`
- For your **final gate response** on this gate (or any `failed:`/`owner-fixed:`/`budget-exhausted`/`switch-platform:` response), pass **every** Job ID you launched **for this re-issued issue** (none of `6b365657…`, `6b365bbb…`, `6b366029…`, `6b366dba…`), e.g. new canary plus full run:
  `.venv-report/Scripts/python.exe tools/hf_jobs_runner.py report --job-id <NEW_CANARY_JOB_ID> --job-id <FULL_RUN_JOB_ID> --voice myvoice --run 3`
  (Add one more `--job-id <ID>` for each additional Job you launched under RUN 3.) If `report` prints `report error: ...` and exits 3, read the message (e.g. a Job is not terminal yet, or an ID is missing/extra), fix that and run it again — do not hand-write lines.

## Questions
1. Are the recordings your own voice, or used with the singer's consent, and is this use within **Hugging Face's** terms? (Only answer `consent: yes` if yes to both.)
2. De-reverb: use the audio-separator model (licence unstated, C-043) or supply dry recordings (D-025)? This issue's value is **no de-reverb** (`DEREVERB=False`), using dry recordings. Changing it asks for a corrected response or re-run once.
3. This issue is pinned to **`hf_jobs`**. To switch to Colab or Kaggle instead, answer `switch-platform: colab` or `switch-platform: kaggle` with `<hours>` for HF Jobs (`budget-job:` lines for all RUN 3 Jobs run so far, from `report`). Colab's earlier terms flag must be resolved by you on Colab first; never open a second Google account.

## Allowed responses
`<hours>` below means the `budget-job:` lines produced by `report` in section 7 (oldest first, every Job launched for **this re-issued** RUN 3 issue including its canary — **never** repeating the `run3.1`/`run3.2`/`run3.3`/`run3.4` Job lines, since each Job ID belongs to one ledger issue).

- `consent: yes, visibility: private, voice: myvoice, platform: hf_jobs, dereverb: no, epochs: 200` + `<hours>` + the `sha256sum` line for `upload-run3.tar` + **the attached `upload-run3.tar`**. Without `consent: yes` and `visibility: private` the response is treated as `stop`. If `voice`, `dereverb` or `epochs` (or `training.json` `epochs_requested` vs `EPOCHS=200`) differ from this issue, I ask once for a corrected response or re-run. If I cannot find the attachment by filename, I will ask you to upload `upload-run3.tar` via GitHub's web interface (*Add file → Upload files*) to a new branch `upload-myvoice-run3-<n>` (`n` = 1, then 2). **Attach only `upload-run3.tar` — never `out-run3.tar` or audio.**
- `owner-fixed: <D-045 numeric code from the owner: line, or params>` + `<hours>` — you fixed what `owner: <code> <message>` reported (or `params` for "parameters changed within run"); I re-issue keeping RUN 3's fixed parameters. At most two `owner-fixed:` re-issues per RUN, then `BLOCKED.md` (`prune:` is Kaggle-only and not offered here).
- `budget-exhausted` + `<hours>` — when the runner printed `budget: no checkpoint` (no loadable checkpoint within budget; no upload archive).
- `switch-platform: colab|kaggle` + `<hours>` — switch provider in a new RUN; `<hours>` reports the HF Jobs Jobs being left (`budget-job:` lines).
- `failed: <D-045 numeric stage code> <error text>` + `<hours>` — for a runner `failed: <code> ...` line, or `failed: 80 <status/message>` for a terminal provider failure with no runner line, `failed: 81 ...` for a missing durable artifact, or `failed: 82 ...` for provider timeout. Numeric codes: 1 consent/config; 2 clone/EXPECTED_COMMIT; 3 resume/params; 4 env/CUDA/toolchain/resources; 5 RVC assets; 6 preflight; 7 split; 8 prepare; 9 rvc-preprocess/f0/features; 10 rvc-files; 11 train; 12 export; 13 render-bin; 14 pack; 15 evaluate; 16 T-P20; 17 finalise/upload; 80 provider identity/inspect/accounting; 81 output mount/durable write; 82 timeout/self-stop; 83 canary. RUN 3 `failed:` allowance is **3 of 3 used (0 left)** — submitting `failed:` now results in `BLOCKED.md` under the three-per-RUN limit (do not use it as a retry or to report a non-code hiccup; use `owner-fixed:` only after a real `owner:` line you fixed).
- `stop`, optionally + `<hours>`.

Responses starting with a listed keyword but missing a required part are asked for again (at most twice, then `BLOCKED.md`) without changing state; any other text is treated as `stop`. I update and commit `results/myvoice/ledger.json` after every response before acting on it.

## Response
amendment-superseded: D-046 (no formal failed:/owner-fixed: response submitted)
budget-job: 6b3684708ed4b5948fa10f5d COMPLETED 316 3600
budget-job: 6b3686c58ed4b5948fa11270 ERROR 230 36000
