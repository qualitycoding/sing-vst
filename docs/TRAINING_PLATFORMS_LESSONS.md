# Hosted-GPU training platforms: why Colab was abandoned and what Kaggle taught us (G-004)

Scope: S-017 gate **G-004** (`VOICE = myvoice`). Consolidates the Colab block and the Kaggle diagnoses/fixes into one project reference alongside the `lessons/L-20261229T*.md` entries. Privacy invariants apply throughout: recordings, renders and voice packages **never** enter this repository (A-011, T-062); Kaggle dataset, notebook and every version stay **Private** (R-021, C-037); TIGER guide voicebank is personal non-commercial use only (G-005).

## 1. Why Colab cannot be used for this training run

- **RUN 1 initial failure (code bug, fixed):** cell (5) `dl_pretrained` called `hf download ... --include "pretrained/*" "pretrained_v2/*"`. In `huggingface_hub==2.2.0`, `--include` takes **one** pattern; the second glob became a positional filename, which disabled `--include` and produced `File not found ... pretrained_v2/%2A` (rc 1). Fixed by two separate `hf download` calls (one per `--include`), verified against `huggingface_hub==2.2.0` and pushed at `d471573`. Lesson: `L-20261229T003519Z-hf-include-takes-one-pattern.md`. Gate `run1.2` consumed 1 of 3 Colab `failed:` re-issues.
- **Re-run killed by Colab's terms/abuse enforcement (platform policy, not code):** on re-running, Colab terminated execution; owner confirmed `it was a terms flag` (Colab's anti-abuse / deepfake classifier flagging singing-voice conversion training). Free-plan Colab enforces this regardless of the notebook's consent checkbox.
- **Standing prohibition (safety / platform terms):** do **not** try to slip past Colab's classifier — no obfuscated package names, no disguised training commands, no keep-alive auto-click scripts, no second Google accounts. Voice-consent documentation inside a notebook does not override a platform's automated abuse policy.
- **Protocol resolution:** owner issued `switch-platform: kaggle` followed by `budget-voice: none`. Ledger `results/myvoice/ledger.json` gained issue `run1.3` (`platform: colab`, `switch_to: kaggle`, `platform_hours: 0.0`; totals all 0.0), Colab gate archived as `GATE-G-004.run1.3.md`, and **RUN 2** opened fresh on Kaggle (`GATE-G-004.md`, commit `f5c3fd6`/`6f64d79`). Colab RUN 1 is closed and Colab is not to be retried for G-004 unless a future gate explicitly resolves the terms block legitimately.
- Lesson: `L-20261229T220700-colab-terms-flag-closes-colab-voice-training.md`.

## 2. Kaggle account, dataset, quota and running model

- **Phone verification unlocks GPU and Internet:** a greyed-out GPU dropdown was fixed by visiting `https://www.kaggle.com/settings/account` and clicking **Verify Phone Number** manually (Kaggle never auto-prompted inside the notebook editor). Same verification is required for Internet access and `hf download`.
- **Accelerator:** **GPU T4 (T4 x2 shown, 15 GB each)** is the free GPU option; P100 (sm_60) is retired (15 Sept 2026) and may also fail cell (4c)'s `torch.cuda.get_arch_list()` check.
- **Quota display:** `Quota: 00:25 / 30 hrs` is **hours:minutes** (~25 minutes used out of the weekly ~30 h GPU quota), not 25 hours. Weekly quota exhaustion therefore did **not** cause the ~3-minute kills below.
- **Run via Save Version ▾ → Save & Run All (Commit):** runs on Kaggle servers in the background (survives closing the browser) and produces a version entry with logs and Output files. Do **not** click ■ Cancel because a tab looks idle, and do **not** rely on interactive *Run All* for long training: an interactive session produces no committed version output (`state.tar`) for resume and its kernel died at **2 min 42 s** in cell (5) even though a stale browser tab said `Starting...` for ~12 h.
- **Dataset layout:** Private dataset `singvst-myvoice` holds the 14 audio files directly at its root (flat `src.iterdir()`, no subfolders). After ~10% by-file held-out split (`max(1, round(0.1*n))`), raw held-out audio must be ≥ 30 s and raw train audio ≥ 600 s (pauses are cut later, one `speaker_id` per run, single consented singer).
- **Log noise that is NOT an error:** `nvidia-smi --help-query-gpu` output (cell 4c checks supported query fields first, C-068) lists strings such as `ecc.errors.uncorrected...`; pydevd `Debugger warning: ... frozen modules`; CMake `CMP0135` `DOWNLOAD_EXTRACT_TIMESTAMP` warnings. Judge health from the last substantive timestamped step (e.g. `ok voice-convert`, `RVC assets ready`, `evaluation libraries ok`) and exit status, not from grep hits on `error`.
- Lesson: `L-20261229T220701-kaggle-gpu-verification-batch-mode-quota-and-log-noise.md`.

## 3. Chronology of RUN 2 on Kaggle and gate attempts

| Event | Outcome / diagnosis | Protocol consequence |
|---|---|---|
| Early interactive + batch versions 1–3 | Interactive kernel SIGKILLed 2m 42s after start at cell (5); batch Version 3 (`failed: 6`, exit 137) cancelled by backend after **192.8 s** just after `RVC assets ready`; quota ~25 min used | Owner submitted `failed: 6 ...` + `hours-used: none` + three `no-gpu`. Gate archived `GATE-G-004.run2.1.md`; ledger issue `run2.1` (0.0 h); low-memory patch pushed (`168c10e`, `c3a7883`); re-issued pinned to `c3a78832e81138c2e6b8149b1c12808902057d4e` — **1 of 3** RUN 2 `failed:` re-issues used |
| Version 4 (on `c3a7883` pin) | Stopped cleanly at **11.5 s** with `owner: 3 PLATFORM_EXPECTED is '' but this is the kaggle notebook...`. Cell (2a) had been partly edited, leaving default `PLATFORM_EXPECTED = ""` (and default `RUN = 1` still present). Cell (2) consent had already passed | Parameter mistake, **not** a `failed:` crash — `owner:` guard before GPU stages. Fix by replacing the full cell (2a) block; no gate change, no budget consumed |
| Version 5 (on `c3a7883` pin, `PLATFORM_EXPECTED="kaggle"`, `RUN=2`) | Log line 36 confirms commit `c3a7883`. Built `singvst-render` (`ok voice-convert` at **155.1 s**), finished hubert (**165.4 s**) and rmvpe (**181.5 s**), cancelled by backend after **182.5 s** just as `pretrained/*` download started. No `hours:` or `seq` line (`no-gpu`) | Proved the Xet/worker low-memory patch alone was **not** sufficient and pointed back to the ~3-minute `/tmp` pressure window (section 4) |

## 4. Exit-137 diagnosis and the `/tmp` system-disk fix

- **Facts:** every kill (interactive 2m 42s, Version 3 192.8 s, Version 5 182.5 s) lands at **~2.7–3.2 minutes of container lifetime** during heavy writes in cells (4)–(5). Exit code 137 is SIGKILL of the container/process group by the backend — **not** a Python exception (`guarded()` in cells (5)–(16) would catch Python exceptions and print `failed:`), not a terms flag, and not weekly GPU quota.
- **Why Xet/worker memory reduction alone did not cure it:** with `--max-workers 2` and Xet disabled, downloads were slower and Version 5 died having downloaded *less* model data (only hubert + rmvpe) yet at essentially the **same wall-clock age** (182.5 s vs 192.8 s) as Version 3.
- **Leading root-cause hypothesis (to be confirmed by the next run):** Kaggle's container **system-disk (`/tmp`) usage limit/watchdog** (Kaggle backend kills for `high /tmp usage, possibility out of system disk` are reported elsewhere on the platform). The notebook placed:
  - `VENV = /tmp/py312` — Python 3.12 + PyTorch cu128 + CUDA libraries (many GB),
  - `LOCAL = /tmp/local` — C++ build tree, HF helper venv, build artefacts,
  - `RVC = /tmp/rvc` — RVC clone plus all downloaded model weights (and HF's temporary download copies under `/tmp/rvc/assets/.cache`),
  - default `TMPDIR`, `uv` cache and `pip` temp files
  all on `/tmp` (container root filesystem), reaching the threshold after pip/venv install (~15–123 s) plus the first model downloads (~155–182 s).
- **Fix pushed (`cd8b638` `c03_helpers.py`, `ee7e077` Kaggle notebook, SHA-256 verified) and re-issued as gate `run2.2` pinned to `ee7e077434ceb5263bdb2ed178e5484458e1c830` (Version 5 recorded verbatim in `GATE-G-004.run2.2.md`, ledger `run2.2`):**
  - In `tools/notebook_cells/c03_helpers.py` Kaggle branch: `RVC = {WORKING}/rvc`, `VENV = {WORKING}/py312`, `LOCAL = {WORKING}/local` (only the small `SINGVST` git clone remains in `/tmp`), and `TMPDIR`/`TMP`/`TEMP` plus `UV_CACHE_DIR`, `PIP_CACHE_DIR`, `HF_HOME` pointed at `{WORKING}/tmp-scratch/...`.
  - `pack_state()` tars **only** `run*`, `logs`, `weights`, `assets-archive`, `pruned-*` and `budget-voice.json` into `state.tar` — so relocated venv/build/scratch folders **never enter `state.tar`** and resume semantics and the ≤20 leftover-items assert are preserved (verified by `tools/notebook_dryrun.py` and `tests/python/test_notebooks.py`).
  - `df -h` runs before and after each `archived()` download group, giving disk-usage telemetry right up to any backend stop.
- Lessons: `L-20261229T220703-kaggle-exit-137-under-tmp-system-disk-pressure.md` and the amended `L-20261229T213550Z-kaggle-exit-137-download-memory.md`.

## 5. Operational checklist for the next Kaggle run

1. Import the **new** `GATE-G-004.md` commit-pinned URL via *File → Import notebook → GitHub* — never continue in an older imported tab, which still holds the previous notebook code.
2. Keep notebook **Private**, Accelerator **GPU T4**, Internet **On**. Attach **only** the Private `singvst-myvoice` dataset (no cancelled-version outputs, no `state.tar`).
3. Cell (2): `CONSENT_CONFIRMED = True` and the exact attestation sentence from `GATE-G-004.md`.
4. Cell (2a): paste the **whole** parameter block from `GATE-G-004.md` (`RUN = 2`, new `EXPECTED_COMMIT` pin, `RESUME = False`, `PLATFORM_EXPECTED = "kaggle"`, `KILLED_HOURS = 0.0`, `PRIOR_VOICE_GPU_HOURS = 0.0`).
5. Launch via **Save Version ▾ → Save & Run All (Commit)** and do not press ■ Cancel. Watch for cell (6) `evaluation libraries ok`, then `split`/`prepare`, cell (10a) GPU resource line and cell (11) training.
6. Gate replies (`<hours>` rules in `GATE-G-004.md` section 6):
   - `consent: yes, visibility: private, voice: myvoice, platform: kaggle, dereverb: no, epochs: 200` + `<hours>` + `sha256sum` line + attached `upload-run2.tar` (also download `out-run2.tar` locally for G-001 listening; never upload renders to the repo).
   - `owner-fixed: <cell> <hours>` only if formally reporting an unresolved `owner:` stop you fixed and want re-issued — trivial parameter typos fixed immediately and re-run without replying need no gate response.
   - `failed: <cell> <error>` + `<hours>` for crashes/backend kills (budget: **2 of 3 used**, 1 remaining, after the `run2.2` re-issue).
- Lesson on cell (2a) defaults: `L-20261229T220702-kaggle-cell-2a-defaults-owner-stop-not-code-failure.md`.
