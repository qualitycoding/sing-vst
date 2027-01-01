# GATE G-004 — your hosted-GPU training run (RUN 5 re-issue #2, HF Jobs)

Re-issued 2027-01-01T15:25Z by S-017 after your second formal **`failed: 9`** response on RUN 5 (pre-archival RUN 5 `failed:` count was 1, below the limit of 3). Your canonical response (`failed: 9 command failed (rc 1): python train/preprocess.py /output/run5/prepared/segments 48000 8 /work/rvc/logs/myvoice-run5 False 3.0` plus its `budget-job:` line; the accidentally duplicated `failed:` line in the message is not repeated) is archived verbatim in `GATE-G-004.run5.2.md`. Ledger issue `run5.2` was committed **first** (`e3cf37f0dcd149c1c8d7291d0035206480d9c90a`): Job `6b37bc5396fdc27e8a666968` (ERROR, 404 s → 7 billed minutes = 0.1167 h) brings cumulative ledger `hf_jobs` and `total` from `1.1335` to **`1.2502 h`** (18.7498 h of the shared 20 h budget remaining). Nothing on your HF bucket was deleted.

**Why it failed again and what is fixed now:** `PYTHONPATH=/work/rvc` solved line 21 (`from infer.audio ...` no longer failed), but Python puts the script's folder (`/work/rvc/train`) at `sys.path[0]` **ahead of `PYTHONPATH`**. Line 22 (`from train.dataset.slicer2 import Slicer`) therefore found `/work/rvc/train/train.py` as top-level module `train` instead of the sibling package `/work/rvc/train/` — loading `train.py`, which itself runs `from train import utils` against that half-initialised module and produced the circular-import `ImportError` you saw. Python 3.12's **`PYTHONSAFEPATH=1`** stops the interpreter prepending that script folder, so `train` resolves cleanly to the package via `PYTHONPATH=/work/rvc`. Section 5's wrapper now exports **both** `PYTHONPATH` and `PYTHONSAFEPATH=1` before `exec ... run` (inherited by `preprocess.py`, `extract_f0.py`, `extract_hubert_feature.py` and `train.py`). Reproduced your exact circular-import traceback locally with `PYTHONPATH` alone and verified exit code 0 with both variables for `train/preprocess.py` and `train/train.py`. Runner `.py` files, frozen files and D-035 command strings are unchanged.

**Re-issue rules (`RUN=5` kept, `RESUME=True`):** S-017 `failed:` re-issues keep `RUN`. `/output/run5/` has `out/budget.json`, immutable early manifests with `resumable: true` and an unchanged `params.json` (only the 7 fixed training keys are locked), so `RESUME=True` remains the D-045-compliant setting (`RESUME=False` would stop with `owner: 3`). `PRIOR_HF_JOB_HOURS` updates to ledger `hf_jobs` = **`1.2502`**.

**Budget/allowance state — one `failed:` attempt left on RUN 5:** `failed:` is now **2 of 3 used (1 left)** and `owner-fixed:` is **0 of 2 used (2 left)** for RUN 5 (counted from `GATE-G-004.run5.*.md` archives whose `## Response` starts with `failed:` / `owner-fixed:`). **One more `failed:` response on RUN 5 exhausts the 3-attempt limit and leads to `BLOCKED.md`** — so double-check the exact `hf-job.env` and wrapper command below before launching. `owner-fixed:` is valid **only** after a real `owner: <code>` line you fixed. `switch-platform:` and `stop` also remain available.

**`EXPECTED_COMMIT`, `t4-small` and canary already satisfied:** `EXPECTED_COMMIT` is `impl` HEAD after the `run5.2` ledger and archive commits (`878da57227ebd65e1192fa7a6e6bbd49b33bd3b7` — contains the nested TIGER fix and the ledger through `run5.2`). Flavour stays **`t4-small`**. Do **not** run a canary (RUN 5's `t4-small` canary `6b37a7a1…` already passed and all three RUN 5 Jobs so far are now ledgered in `run5.1`/`run5.2`) — launch straight into section 5's resumed `run` with `36000`/`32400`. Stages from `rvc-preprocess` onward remain **UNVERIFIED** live until exercised.

## Privacy, secrets and cost guardrails (read first)
- Keep **every** Hugging Face bucket, repository and artifact **Private**: `jobs-artifacts` (where `-v ./recordings:/input:ro` syncs your local recordings before mounting them read-only in the Job) and `DrBoots/singvst-myvoice` (the `:rw` output mount). Never make any HF repository, bucket, Job artifact or package public (R-021, R-125, R-127).
- Your recordings, singing renders and voice packages are **never** uploaded to this GitHub repository (A-011, T-062). `upload-run5.tar` holds numbers, JSON, XML and logs only; `out-run5.tar` (renders/voice packages) **stays on your own computer** for G-001 listening — never attach or commit it.
- `HF_TOKEN` goes into Jobs **only** through `--secrets HF_TOKEN` in the launch command. Never put it in `hf-job.env`, a `-v` mount, a `--env` value, a URL, git config or a log (and never paste it to me).
- Log in on your own machine with a token, **never browser OAuth**: `hf auth login --token "$HF_TOKEN"` (or `python -m huggingface_hub.cli.hf auth login --token "$HF_TOKEN"` if `hf` is not on PATH) using your original fine-grained token that already passed `auth type: access_token`, `has job.write: True`. Plain `hf auth login` without `--token` starts browser OAuth and saves an `oauth-...` token that gets 403 on `POST /api/jobs`. Check with `hf auth list` that the active token is an access token (lesson L-20261230T195419Z).
- **Spend cap:** top up a small prepaid HF credit balance (~$10 is enough for the canary and initial GPU hours at $0.40/h on `t4-small`), confirm **auto-recharge is OFF** (so billing stops hard at $0 credit instead of charging your card repeatedly), and check your HF Credits card expiry date (`t4-small` is $0.40/h; a 20-minute canary costs about $0.14). The shared 20 GPU-hour voice budget (A-015) is **not** reset by this re-issue: `1.2502 h` is already spent and ledgered on `hf_jobs` (18.7498 h remain).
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
   export JOB_TIMEOUT_SECONDS=36000
   export SELF_STOP_SECONDS=32400
   ```
   **Shell `RUN` must equal `5` and match `RUN=5` in `./hf-job.env`:** the launch command sets the Job label `singvst_run=${RUN}` from the shell variable, so an unexported or stale `RUN="4"` in your terminal would give the Job the wrong label while `hf-job.env` says `5`.
   `EXPECTED_COMMIT` inside the Job comes from `hf-job.env` (`878da57227ebd65e1192fa7a6e6bbd49b33bd3b7` — current `impl` HEAD after the `run5.1` ledger and archive commits). The Job clones `sing-vst`, checks out exactly this 40-hex commit and verifies `git rev-parse HEAD` matches it.
3. Flavour for this RUN 5 re-issue is **`t4-small`** on **both** canary and full run (15 GB RAM, 50 GB disk, 1x T4 16 GB VRAM, $0.40/h — verify it shows `available` in `hf jobs hardware` immediately before launch; if `t4-small` is unavailable at launch or `hf jobs run` rejects the flavour locally before printing a Job ID, stop and contact me — a local launch rejection before any Job exists is not a `failed:`). T4 has `sm_75` (in `arch_list`) and uses batch size 8 under the ≥14 GiB VRAM rule. Do not substitute `l4x1` (`sm_89` is not in the wheel's `arch_list`).

## 2. Create the private output bucket
Run exactly:
```bash
hf buckets create "$HF_NAMESPACE/singvst-$VOICE" --private
hf buckets settings "$HF_NAMESPACE/singvst-$VOICE" --private
```
(An already-exists message from `create` is harmless — and do **not** delete or empty the bucket: RUN 3's and RUN 4's canary records, `/output/run3/` and `/output/run4/` state stay untouched, and RUN 5 resumes in `/output/run5/`. A cached `TIGER_DS_v102_PACK.zip` in the bucket's `assets-archive/tiger/` may be reused (it is hash-verified against the pinned SHA-256 before unzipping).) Also confirm the automatically created **`jobs-artifacts` bucket is Private** in your HF bucket settings — it receives the local `./recordings` sync.

## 3. Write `./hf-job.env` (owner-local, never committed)
Save this exact 17-key file as `./hf-job.env` in your launch working directory (overwrite the previous RUN 5 file — note **`RUN=5`**, **`RESUME=True`** and the **full-run timeout values `36000`/`32400`** on the last two lines). It contains **no token** and **no recording path**; the runner rejects unknown keys or invalid values with `owner: 1`. Keep every value unchanged for this re-issue.

```text
CONSENT_CONFIRMED=True
ATTESTATION='I confirm these recordings are my own voice, or are used with the singer's consent, and that this use is within Hugging Face's terms.'
VOICE=myvoice
RUN=5
EXPECTED_COMMIT=878da57227ebd65e1192fa7a6e6bbd49b33bd3b7
RESUME=True
PLATFORM_EXPECTED=hf_jobs
PRIOR_VOICE_GPU_HOURS=0.0
PRIOR_HF_JOB_HOURS=1.2502
KILLED_HOURS=0.0
PRUNE=
DEREVERB=False
EPOCHS=200
SPEAKER_ID=0
GUIDE=tiger
JOB_TIMEOUT_SECONDS=36000
SELF_STOP_SECONDS=32400
```

The ledger's current cumulative figure for HF Jobs (`hf_jobs`) is **`1.2502 h`** (ledger `total` is also **`1.2502 h`**), so `PRIOR_VOICE_GPU_HOURS = ledger total − ledger hf_jobs = 0.0` and `PRIOR_HF_JOB_HOURS = 1.2502`. That `1.2502` already includes **all eleven** ledgered Jobs (the six RUN 3 Jobs of `run3.1`–`run3.5`, the two RUN 4 Jobs of `run4.1`, RUN 5's `run5.1` pair `6b37a7a196fdc27e8a66294d` and `6b37aaa88ed4b5948fa37262`, and `6b37bc5396fdc27e8a666968` of `run5.2`) — never add any of them again, and `LiveBudget` also takes `max(PRIOR_HF_JOB_HOURS, server_hf_hours)` so a Job is never double-counted. `RESUME=True` requires the existing `/output/run5/` state, matching `params.json`, `resumable: true` prior manifest and `out/budget.json` (all present on the bucket from Job `6b37bc53…`) — setting `RESUME=False` would stop with `owner: 3`, and never point at `run3/` or `run4/`. Keep `KILLED_HOURS=0.0` and `PRUNE` empty.

## 4. Canary already satisfied for this re-issue (do NOT run a new canary)
RUN 5's mandatory `t4-small` canary (`6b37a7a196fdc27e8a66294d`) already finished `COMPLETED` and passed its checks on this bucket, and all three RUN 5 Jobs launched so far (`6b37a7a1…`, `6b37aaa8…` and `6b37bc53…`) are already recorded in ledger issues `run5.1` and `run5.2` (committed before this gate). D-045's canary-before-full-run requirement for RUN 5 is therefore already met, and no unledgered Job exists to refresh timeouts from — skip straight to section 5 with the full-run timeouts already set to `36000`/`32400`.

## 5. Launch the resumed full RUN 5 training Job (`t4-small`, `RESUME=True`)
Confirm in the same Git Bash terminal that `MSYS_NO_PATHCONV=1`, `HF_NAMESPACE="DrBoots"`, `VOICE="myvoice"`, `RUN="5"`, `JOB_TIMEOUT_SECONDS=36000` and `SELF_STOP_SECONDS=32400` are exported (section 1 block exports all of them) and that `./hf-job.env` matches the section 3 block (`RESUME=True`, `36000`/`32400` last two lines). These already equal D-045's formula `min(36000, floor((20 − 1.2502) × 3600)) = 36000` and `min(32400, 36000 − 3600) = 32400` since there are no unledgered Jobs.

Run this exact command from the working directory containing `hf-job.env` and `./recordings` (its wrapper exports `PYTHONPATH=/work/rvc` AND `PYTHONSAFEPATH=1` immediately before `exec ... run`, which puts the RVC repo root first on `sys.path` and stops `<rvc>/train` shadowing the `train/` package for `train/preprocess.py`, `extract_f0.py`, `extract_hubert_feature.py` and `train.py` without changing their arguments):
   ```bash
hf jobs run --detach --attempts 1 --flavor t4-small \
  --timeout "${JOB_TIMEOUT_SECONDS}s" \
  --label "singvst_voice=${VOICE}" --label "singvst_run=${RUN}" \
  --env-file ./hf-job.env --secrets HF_TOKEN \
  -v ./recordings:/input:ro \
  -v "hf://buckets/${HF_NAMESPACE}/singvst-${VOICE}:/output:rw" \
  pytorch/pytorch:2.7.1-cuda12.8-cudnn9-devel@sha256:3d614dfd422b7e43647491cbf07d6acc516c032fc49c594a94afdebd52552fb9 -- \
  bash -lc 'set -euo pipefail; if ! { command -v git >/dev/null 2>&1 && command -v ffmpeg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1; }; then if ! { apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq git ca-certificates ffmpeg curl; }; then echo "failed: 4 environment" >&2; exit 1; fi; fi; command -v git >/dev/null 2>&1 && command -v ffmpeg >/dev/null 2>&1 && command -v curl >/dev/null 2>&1 || { echo "failed: 4 environment" >&2; exit 1; }; if ! { git clone https://github.com/qualitycoding/sing-vst.git /work/sing-vst && cd /work/sing-vst && git checkout "$EXPECTED_COMMIT" && test "$(git rev-parse HEAD)" = "$EXPECTED_COMMIT"; }; then echo "failed: 2 clone/EXPECTED_COMMIT" >&2; exit 1; fi; if ! { python3 -m pip install uv==0.13.1 && uv venv --python 3.12 --python-preference only-managed /work/orchestrator && uv pip install --python /work/orchestrator/bin/python huggingface_hub==2.8.0 pip; }; then echo "failed: 4 environment" >&2; exit 1; fi; export PYTHONPATH=/work/rvc${PYTHONPATH:+:$PYTHONPATH}; export PYTHONSAFEPATH=1; exec /work/orchestrator/bin/python tools/hf_jobs_runner.py run'
   ```
Record the new full-run Job's 24-hex Job ID. Inside the Job the runner validates `RESUME=True` (`resume: validated prior manifest ...`), re-checks pin/toolchain and TIGER (`setup_tiger` sees `tiger/dsacoustic/tiger_acou.onnx` already present in the shared `voicebank/tiger/` and skips re-unzipping; the runner `.py` checkout is now the new `EXPECTED_COMMIT`), then resumes stages from durable state and writes to `/output/run5/` and the bucket root: `upload-run5.tar`, `upload-run5.tar.sha256`, `out-run5.tar`, `out-run5.tar.sha256`, `run5/hf-jobs.json`, `run5/jobs/<JOB_ID>.json` and `budget-voice.json`.
   - If a Job stops with `owner: <code> <message>` (an `OwnerError` path can end with HF status `COMPLETED` — read the runner log line), fix only what that condition requires (or report it). Do **not** change `VOICE`, `RUN`, `DEREVERB`, `EPOCHS`, `SPEAKER_ID`, `GUIDE` or `PLATFORM_EXPECTED` within RUN 5 (`params.json` enforces this).
   - If you launch any further Job under RUN 5, keep the exact `singvst_voice=myvoice` and `singvst_run=5` labels and mounts and pass every **newly launched, not-yet-ledgered** RUN 5 Job ID to `report` as described in section 7.

## 6. Retrieve and verify the finished archives
Only run this after a full-run Job is terminal **and** the runner log shows it reached finalisation and wrote `upload-run5.tar` (a failed or stopped run does not create these sidecars — checking `sha256sum` after a failed run reports `No such file or directory` and is expected, not a lost bucket file):
```bash
hf buckets sync "hf://buckets/${HF_NAMESPACE}/singvst-${VOICE}/" ./hf-output
(cd ./hf-output && sha256sum -c upload-run5.tar.sha256 && sha256sum -c out-run5.tar.sha256)
```
Verify locally that `upload-run5.tar` contains `final-hashes.json` and `hf-jobs.json`, and that every digest in `final-hashes.json` `members` matches its extracted member and covers every other regular file in the tar. **Never put `out-run5.tar` or `out-run5.tar.sha256` in the GitHub repo** — keep `out-run5.tar` on your computer for G-001.

## 7. Local `report` setup and the HF Jobs `<hours>` format
On HF Jobs, `<hours>` is **never `hours-used:`**. For this re-issue the earlier RUN 5 Jobs (`6b37a7a1…`, `6b37aaa8…` and `6b37bc53…`) are already ledgered in `run5.1`/`run5.2` (so never report their lines again — each Job ID belongs to one ledger issue). `<hours>` is the exact `budget-job:` output of the runner's `report` subcommand for the **newly launched RUN 5 Job(s)** listed in section 7 below, oldest first (run `report` only after those new Jobs reach terminal status):
`budget-job: <24-hex JOB_ID> <COMPLETED|ERROR|CANCELED|DELETED> <billable_secs|unavailable> <timeout_secs>`
(or exactly `budget-job: none` only if no Job for RUN 5 ran at all, which is not the case once you run the canary). `report` computes `billable_secs` itself from HF's API (`0` before start, otherwise `min(durations.total_secs, timeout_secs)`; `unavailable` charges full timeout), checks terminal status, labels, owner and the full set of Jobs carrying `singvst_voice=myvoice` and `singvst_run=5`, and never prints credentials. Do not type `budget-job:` lines from memory.

One-time local setup for `report` — Windows Git Bash paths shown (`.venv-report/Scripts/python.exe`); on macOS/Linux substitute `.venv-report/bin/python` and `python3` (in a separate directory from `./hf-job.env`; uses `uv`, or `python -m venv .venv-report && .venv-report/Scripts/python.exe -m pip install huggingface_hub==2.8.0` instead if you do not have `uv`). `report` only calls the HF API in pure Python (no container mounts), so `MSYS_NO_PATHCONV=1` is not required for `report` itself:
```bash
cd /d/singvst-hf
if [ ! -d sing-vst-report/.git ]; then git clone https://github.com/qualitycoding/sing-vst.git sing-vst-report; fi
cd sing-vst-report
git fetch origin
git checkout 878da57227ebd65e1192fa7a6e6bbd49b33bd3b7
python -m venv .venv-report
.venv-report/Scripts/python.exe -m pip install huggingface_hub==2.8.0
```
Run `report` from that `sing-vst-report` directory (so its ledger path `results/myvoice/ledger.json` is present); `report` uses your stored `--token` login and does not let shell `HF_TOKEN` override it.

`report` is checked out at `878da57227ebd65e1192fa7a6e6bbd49b33bd3b7` — the same commit as `EXPECTED_COMMIT`, which **includes the `run5.1` and `run5.2` ledger records**. At this checkout `prior_ids` contains **all eleven** already-ledgered HF Job IDs — RUN 3's `6b3656578ed4b5948fa0c821` (`run3.1`), `6b365bbb96fdc27e8a63d58f` (`run3.2`), `6b36602996fdc27e8a63dd18` (`run3.3`), `6b366dba96fdc27e8a63ea59` (`run3.4`), `6b3684708ed4b5948fa10f5d` (`run3.5` canary) and `6b3686c58ed4b5948fa11270` (`run3.5` full run), RUN 4's `6b3790ed8ed4b5948fa32f82` (`run4.1` canary) and `6b37985096fdc27e8a66080c` (`run4.1` full run), and RUN 5's earlier `6b37a7a196fdc27e8a66294d` and `6b37aaa88ed4b5948fa37262` (`run5.1`) plus `6b37bc5396fdc27e8a666968` (`run5.2`). `report` automatically excludes `prior_ids` from its expected server set (`expected_ids = set(server_views with singvst_run=5) − prior_ids`), so **pass `--job-id` ONLY for the new RUN 5 Job ID(s) you launch for THIS re-issue** — never pass any of those eleven ledgered IDs (passing a ledgered ID is rejected with `already-ledgered/unknown`):
- Once your new re-issue Job(s) are **terminal**, run (from `sing-vst-report`):
  - For one new Job: `.venv-report/Scripts/python.exe tools/hf_jobs_runner.py report --job-id <NEW_JOB_ID> --voice myvoice --run 5`
  - If you launched more than one new Job under RUN 5 after this re-issue, pass each of them, oldest first, e.g.: `.venv-report/Scripts/python.exe tools/hf_jobs_runner.py report --job-id <FIRST_NEW_JOB_ID> --job-id <SECOND_NEW_JOB_ID> --voice myvoice --run 5`
  (Add one more `--job-id <ID>` for each additional new Job you launched.) If `report` prints `report error: ...` and exits 3, read the message (e.g. a Job is not terminal yet, or an ID is missing/extra), fix that and run it again — do not hand-write lines and do not pass the three already-ledgered RUN 5 IDs from `run5.1`/`run5.2`.

## Questions
1. Are the recordings your own voice, or used with the singer's consent, and is this use within **Hugging Face's** terms? (Only answer `consent: yes` if yes to both.)
2. De-reverb: use the audio-separator model (licence unstated, C-043) or supply dry recordings (D-025)? This issue's value is **no de-reverb** (`DEREVERB=False`), using dry recordings. Changing it asks for a corrected response or re-run once.
3. This issue is pinned to **`hf_jobs`**. To switch to Colab or Kaggle instead, answer `switch-platform: colab` or `switch-platform: kaggle` with `<hours>` for any new unledgered HF Jobs (`budget-job:` lines from `report` in section 7 — your earlier RUN 5 Jobs are already in ledger `run5.1`/`run5.2`). Colab's earlier terms flag must be resolved by you on Colab first; never open a second Google account.

## Allowed responses
`<hours>` below means the `budget-job:` lines produced by `report` in section 7 (oldest first, **only** the newly launched, not-yet-ledgered RUN 5 Jobs from this re-issue — **never** repeating `run5.1`/`run5.2`'s lines (`6b37a7a1…`, `6b37aaa8…` or `6b37bc53…`) or any RUN 3/RUN 4 Job lines, since each Job ID belongs to one ledger issue).

- `consent: yes, visibility: private, voice: myvoice, platform: hf_jobs, dereverb: no, epochs: 200` + `<hours>` + the `sha256sum` line for `upload-run5.tar` + **the attached `upload-run5.tar`**. Without `consent: yes` and `visibility: private` the response is treated as `stop`. If `voice`, `dereverb` or `epochs` (or `training.json` `epochs_requested` vs `EPOCHS=200`) differ from this issue, I ask once for a corrected response or re-run. If I cannot find the attachment by filename, I will ask you to upload `upload-run5.tar` via GitHub's web interface (*Add file → Upload files*) to a new branch `upload-myvoice-run5-<n>` (`n` = 1, then 2). **Attach only `upload-run5.tar` — never `out-run5.tar` or audio.**
- `owner-fixed: <D-045 numeric code from the owner: line, or params>` + `<hours>` — you fixed what `owner: <code> <message>` reported (or `params` for "parameters changed within run"); I ledger `<hours>` first and re-issue RUN 5 keeping its fixed parameters (`RESUME` follows D-045's durable-manifest rule and `EXPECTED_COMMIT` follows the rule at the time). At most two `owner-fixed:` re-issues for RUN 5 (**currently 0 of 2 used, 2 left**), then `BLOCKED.md` (`prune:` is Kaggle-only and not offered here).
- `budget-exhausted` + `<hours>` — when the runner printed `budget: no checkpoint` (no loadable checkpoint within budget; no upload archive).
- `switch-platform: colab|kaggle` + `<hours>` — switch provider in a new RUN; `<hours>` reports the HF Jobs Jobs being left (`budget-job:` lines from `report` for any unledgered RUN 5 Jobs).
- `failed: <D-045 numeric stage code> <error text>` + `<hours>` — for a runner `failed: <code> ...` line, or `failed: 80 <status/message>` for a terminal provider failure with no runner line, `failed: 81 ...` for a missing durable artifact, or `failed: 82 ...` for provider timeout. Numeric codes: 1 consent/config; 2 clone/EXPECTED_COMMIT; 3 resume/params; 4 env/CUDA/toolchain/resources; 5 RVC assets; 6 preflight; 7 split; 8 prepare; 9 rvc-preprocess/f0/features; 10 rvc-files; 11 train; 12 export; 13 render-bin; 14 pack; 15 evaluate; 16 T-P20; 17 finalise/upload; 80 provider identity/inspect/accounting; 81 output mount/durable write; 82 timeout/self-stop; 83 canary. RUN 5 `failed:` allowance is now **2 of 3 used (1 left)** (one more `failed:` response within RUN 5 exhausts it and leads to `BLOCKED.md`). Do not submit `failed:` for closed RUN 3 or RUN 4, and use `owner-fixed:` only after a real `owner:` line you fixed.
- `stop`, optionally + `<hours>`.

Responses starting with a listed keyword but missing a required part are asked for again (at most twice, then `BLOCKED.md`) without changing state; any other text is treated as `stop`. I update and commit `results/myvoice/ledger.json` after every response before acting on it.

## Response
failed: 12 missing path: /work/local/build-render/cli/singvst-render
budget-job: 6b37c3ff8ed4b5948fa3be3f ERROR 3005 36000
