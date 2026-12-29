# GATE G-004 — your hosted-GPU training run (RUN 2, Kaggle)

Raised 2026-12-29T22:14:22Z by S-017 on a `failed:` re-issue for **Kaggle, RUN 2** after the owner's response reporting that Version 5 was cancelled by the backend after 182.5 s (exit code 137) during the `pretrained` model download (recorded verbatim with `hours-used: none` and two `no-gpu` lines in `GATE-G-004.run2.2.md`; this is **2 of 3** `failed:` re-issues for RUN 2 — **one `failed:` re-issue remains**). Earlier RUN 2 history: opened via `switch-platform: kaggle` (`GATE-G-004.run1.3.md`), then `run2.1` (`GATE-G-004.run2.1.md`). RUN 2 stays a fresh experiment folder on Kaggle. Because the low-memory Xet/worker settings alone did not prevent exit 137 (kills clustered at ~182–193 s while large directories filled `/tmp`), the notebook at this pin moves the Python venv (`py312`), local build/cache dir (`local`), RVC repo/assets (`rvc`) and all `TMPDIR`/uv/pip/Hugging Face caches off `/tmp` onto `/kaggle/working` and prints `df -h` around asset downloads.

Everything on Kaggle for this voice must stay **Private**: the dataset, the notebook, and every version's output. Never click *Publish* or change visibility to Public (R-021, A-011). Recordings, renders and voice packages never go into the repository (A-011, T-062).

## 1. Import the pinned notebook into Kaggle
- Open your Kaggle notebook list → **New Notebook** (or an existing blank one) → **File → Import notebook → GitHub** (the GitHub import URL field).
- Paste this commit-pinned notebook URL:
  `https://github.com/qualitycoding/sing-vst/blob/ee7e077434ceb5263bdb2ed178e5484458e1c830/notebooks/train_voice_kaggle.ipynb`
- The commit is **`ee7e077434ceb5263bdb2ed178e5484458e1c830`**. Cell (4a) clones `sing-vst` at this exact commit and stops if it differs. Importing from this URL gives you the fixed `dl_pretrained` cell (one `--include` per `hf download` call, low-memory download settings) and cell (3) placing the venv, build directory, RVC assets and temp/package caches under `/kaggle/working` instead of `/tmp`. Do **not** keep running in your previously imported notebook tab — that copy still has the old code; import fresh from the URL above.
- Keep the notebook's title whatever you like, and make sure its **visibility is Private** before saving.

## 2. Attach your recordings dataset
- The notebook reads recordings from **`/kaggle/input/singvst-myvoice/`** (`VOICE` = `myvoice` in cell (3)).
- You need your **Private** Kaggle dataset `singvst-myvoice` holding your 14 recordings as `.wav` or `.flac` **directly in the dataset root** (no subfolders). All files must be one singer's own/consented voice. At least 10 files; after the ~10% by-file split, the held-out file(s) must total **at least 30 s** and training files **at least 10 minutes** measured on the raw files (pauses are cut later).
- In the notebook editor's right panel click **+ Add Input / Add Data → Your Datasets** and attach **`singvst-myvoice`** so `/kaggle/input/singvst-myvoice/` exists in the run. (Attach **only** this dataset for this run: do **not** attach outputs of the earlier cancelled RUN 2 versions — they stopped before saving a `state.tar`.)

## 3. Notebook settings
- **Accelerator:** **GPU T4** (Kaggle phone verification is now done — thank you for completing it).
- **Internet:** **On** (needed for git clone, package installs and Hugging Face downloads; requires the phone verification you enabled).
- **Privacy:** **Private**. Do not publish the notebook or the dataset.

## 4. Edit two cells only
**Cell (2) consent.** Set `CONSENT_CONFIRMED = True` and `ATTESTATION` to exactly:

> I confirm these recordings are my own voice, or are used with the singer's consent, and that this use is within the platform's terms.

**Cell (2a) parameters.** Enter exactly these values:

| Name | Value for RUN 2 (this issue) |
|---|---|
| `VOICE` | `myvoice` |
| `RUN` | `2` |
| `EXPECTED_COMMIT` | `ee7e077434ceb5263bdb2ed178e5484458e1c830` |
| `RESUME` | `False` (keep False — none of the earlier cancelled RUN 2 versions produced a `state.tar`) |
| `PLATFORM_EXPECTED` | `"kaggle"` |
| `PRUNE` | `""` |
| `PRIOR_VOICE_GPU_HOURS` | `0.0` (ledger total 0.0 minus ledger Kaggle 0.0) |
| `KILLED_HOURS` | `0.0` (the two versions reported since the last gate — Versions 4 and 5 — were `no-gpu`, adding 0.0 unlogged hours) |
| `DEREVERB` | `False` (see question 2) |
| `EPOCHS` | `200` (a multiple of 10) |
| `SPEAKER_ID` | `0` |
| `GUIDE` | `"tiger"` (your G-005 answer; personal non-commercial use only, C-037) |

The ledger's current figure for Kaggle is **0.0 GPU hours** (Colab is also recorded at 0.0 h). The whole voice budget is **20 GPU hours** (A-015); each session stops itself at about **9.5 hours** elapsed so Kaggle's session limit never cuts it mid-save, and training reserves 1 hour for export and evaluation.

## 5. Run and resume
Run with **Save & Run All** (the Commit / Save & Run All button — this runs in the background on Kaggle's servers with no browser idle timeout; it does **not** make the notebook public because the notebook itself is Private). You can close your browser while it runs.

If a version stops with `start a new session` (its 9.5-hour self-stop) or is killed by Kaggle:
1. In a **new version**, attach the output of the **newest** version of this voice that contains a `state.tar` via **+ Add Input → Your Work** (pick its output that has `state.tar`; attach **only one** output with a `state.tar` — attaching two stops cell (3)). A version that stopped in cells (3)–(4) also carries a restored `state.tar` you can attach.
2. Set **`RESUME = True`** (True exactly when an earlier Kaggle version of this voice has a `state.tar` in its attached output; False for RUN 2 version 1).
3. Add the run time of every version you report as `killed` to `KILLED_HOURS` — per version `(h·3600 + m·60 + s) / 3600` rounded **up** to 4 decimals (e.g. 1h 23m 45s → `(3600+1380+45)/3600` rounded up), or `12.0` for `killed ?` — and run with **Save & Run All**.
Keep `VOICE`, `RUN = 2`, `DEREVERB`, `EPOCHS`, `SPEAKER_ID` and `GUIDE` unchanged within RUN 2 (`params.json` on restored state is checked).

If a version ends with an `owner:` line printed, fix what it says and answer `owner-fixed:` below. If a version ends with `failed: <cell> ...` printed (or a traceback ending without `failed:`), report the failure under `failed:` below.

## 6. Hours reporting for every Kaggle response (`<hours>` below)
Whenever you answer this gate (including `stop` with hours), give Kaggle hours — never figures from memory:
- Write `hours-used: <p>` where `<p>` is the `<p>` of the **last `hours: platform <p> voice <v>` line above the newest `seq <n> state.tar` line** among this issue's versions — never from a version you report as `killed` — or write `hours-used: none` when no version of this issue printed a `seq` line.
- Plus **one line per Kaggle version you ran since this gate was issued, oldest first** (the Versions panel lists newest first, so read it bottom-up), of the form:
  - `seq <n> state.tar <sha256>` — for a version that printed a `seq` line (its last `seq` line),
  - `no-gpu` — for a version that printed no `hours:` line (stopped in cells (1)–(4)),
  - `killed <run time as the Versions panel shows it, e.g. 1h 23m 45s>` — for any other version, or `killed ?` when the panel shows no run time.

## 7. Hand over a finished run (version reaches cell 17)
Cell (17) writes **`upload-run2.tar`** in `/kaggle/working` (shown under the finished version's **Output** pane — download it from there; it holds numbers and logs only, no audio) and prints a `sha256sum` line. Attach `upload-run2.tar` and paste its `sha256sum` line. The singing renders stay on Kaggle inside `out-run2.tar` in that version's output — download `out-run2.tar` to your own computer for listening later at G-001; never upload renders to the repo.

## Questions
1. Are the recordings your own voice or used with the singer's consent, and is this use within Kaggle's platform terms? (Only answer `consent: yes` if yes to both.)
2. De-reverb: use the audio-separator model (licence unstated, C-043) or supply dry recordings (D-025)? The value above is **no de-reverb** (`DEREVERB = False`), using dry recordings. Changing it from the issued value asks for a corrected response or re-run once.
3. This issue is pinned to **Kaggle**. To switch back to Colab, answer `switch-platform: colab` with `<hours>` for Kaggle (section 6) — Colab's earlier terms flag should be resolved by you on Colab before switching back; do not open a second Google account.

## Allowed responses
- `consent: yes, visibility: private, voice: myvoice, platform: kaggle, dereverb: no, epochs: 200` + `<hours>` (section 6) + the `sha256sum` line + the attached `upload-run2.tar`. Without `consent: yes` and `visibility: private` the response is `stop`. If `voice`, `dereverb` or `epochs` differ from this issue's values (or `training.json` `epochs_requested` differs from `EPOCHS`), I ask once for a corrected response or a re-run.
- `owner-fixed: <cell from the owner: line, or params>` + `<hours>` — you fixed what the `owner:` line said; I re-issue keeping this `RUN` and its parameters.
- `prune: <exp>` + `<hours>` — after the unreadable-checkpoint `owner:` line.
- `budget-exhausted` + `<hours>` — when cell (17) printed `budget: no checkpoint` (no snapshot reached budget; no upload exists).
- `switch-platform: colab` + `<hours>` — the other platform; `<hours>` reports Kaggle (the platform being left, per section 6).
- `failed: <cell number> <error text>` + `<hours>` — I fix the notebook and re-issue (at most three `failed:` re-issues per RUN; RUN 1's count is separate).
- `stop`, optionally + `<hours>`.

Responses starting with a listed keyword but missing a required part are asked for again (at most twice, then `BLOCKED.md`) without changing state; any other text is treated as `stop`.

## Response
(awaiting the owner's answer; it is copied here verbatim before the implementer acts on it)
