# GATE G-001 — Result gate for your first voice (`myvoice`, RUN 5)

**Status:** OPEN — halting here for your answer (S-017 action 4). G-004 is closed: your `consent: yes, visibility: private, voice: myvoice, platform: hf_jobs, dereverb: no, epochs: 200` response (plus `budget-job: 6b37e4e68ed4b5948fa403cc COMPLETED 3490 36000`) is archived verbatim in `GATE-G-004.run5.4.md`, and `GATE-G-004.md` has been removed from the repository root (`git mv` effect; all earlier G-004 issues remain archived as `GATE-G-004.run*.md`). Ledger issue `run5.4` was committed **first** at `7784e1e4bc28d95fa88471e957b0a521be77281f` before archiving or writing this gate.

**What you trained:** voice package `myvoice-run5` (owner-local voice SHA-256 `sha256:3007abad4ae346bf61bcc329af4358f1493030d1abe55b91a6b0633a4a266c6a`; RVC weights SHA-256 `f6667f7f2d7c1775d71b718238c9b7c9a588e9be2e45589d06edeb45515f3984`) trained on **200 / 200 epochs** (`stopped_by_budget: false`) on your own 64.017-minute recordings (no de-reverb, guide = TIGER DiffSinger v102), with held-out evaluation file `04.Audio 4.wav` (1 held-out file, phrases `p1`–`p5`, transpose `-9` semitones to suit the target voice range). ONNX export parity vs PyTorch was verified on the bucket (`2.56e-05` max difference reported in the runner log), and **T-P20 passed** on the owner run.

All numbers below are computed by script from `results/myvoice/run5/` (the 19 upload members of `final-hashes.json` plus `final-hashes.json` itself are committed verbatim there; every committed digest was re-verified against `final-hashes.json` and matches). Your recordings, the converted renders and the voice package are **not** in GitHub (A-011, T-062) — they stay with you locally and in your private HF bucket.

## 1. `report.json` and provenance (`results/myvoice/run5/report.json`, `report.json.provenance.json`)

| Field | Value |
|---|---|
| `status` | `measured` |
| `speaker_similarity` | 0.831636707 |
| `guide_similarity` (guide-only baseline) | 0.662440475 |
| `similarity_gain` (`speaker_similarity − guide_similarity`) | 0.169196232 |
| `wer` (converted) | 0.364000 |
| `guide_wer` (guide-only baseline) | 0.145333 |
| `f0_rms_cents` | 30.396667 |
| `octave_fraction` (octave-error fraction) | 0.003407 (spread min 0.000000, max 0.007373) |
| `realtime_factor` (hosted CPU) | 3.486667 (≈3.49× real time — slower than 1.0× real time on this hosted CPU) |
| `phrases` | `p1`, `p2`, `p3`, `p4`, `p5` |
| `heldout_files` | `04.Audio 4.wav` |
| `transpose_semitones` | -9 |

Provenance: `git_commit` `f438612813dafbef60bddec200c1a8aac296224b`, timestamp `2027-01-01T18:13:20Z`, hardware CPU `Intel(R) Xeon(R) Platinum 8259CL CPU @ 2.50GHz` / GPU `Tesla T4` (8 threads), converter seed `0`, `params.voice_name` = `myvoice-run5`, lockfile sha256 `93a1904bd2305591eb10e8f1c687e92eb7c6b85b22198499b2a286d893a252e2` (matches the final `env/20270101T174323Z.freeze.txt`, which differs from the three earlier session lockfiles only in `torch-einops-utils` `0.2.11` → `0.2.12`).

## 2. Verdicts vs unmeasured defaults, 5-repeat spread and indeterminacy (D-017, R-018)

`metrics.judge(report, eval/thresholds.json)` recomputed locally equals `verdict.json` exactly:
`{"all": false, "f0_rms_cents": false, "realtime_factor": false, "similarity_gain": true, "speaker_similarity": true, "status": "unmeasured-default", "wer": false}` → `all: false`, `status: "unmeasured-default"`.

`eval/thresholds.json` is **explicitly `unmeasured-default`** (A-012, D-017): its numbers are placeholders for G-001 to accept or replace, **not** pass/fail acceptance gates. A verdict is **indeterminate** where the default threshold lies inside the metric's `[min, max]` spread (`min ≤ threshold ≤ max`); for `similarity_gain` the spread is the per-repeat paired difference (`speaker_similarity[i] − guide_similarity[i]`). Per G-001/D-017 I have not edited `eval/thresholds.json` (implementers never do).

| Metric | Measured value | Unmeasured default | `verdict.json` | `spread.json` [min, max] (5 repeats) | Default inside spread? |
|---|---:|---|---|---|---|
| `speaker_similarity` | 0.831637 | >= 0.75 | True | [0.823754, 0.836480] | **no** |
| `similarity_gain (s − g)` | 0.169196 | >= 0.15 | True | [0.163384, 0.175365] | **no** |
| `f0_rms_cents` | 30.396667 | <= 25.0 | False | [23.035174, 34.233754] | **YES — indeterminate** |
| `wer` | 0.364000 | <= 0.25 | False | [0.120000, 0.623333] | **YES — indeterminate** |
| `realtime_factor (hosted CPU)` | 3.486667 | <= 1.0 | False | [3.452110, 3.541151] | **no** |

Other spread ranges (5 repeats): `guide_similarity` [0.660370, 0.664168], `guide_wer` [0.040000, 0.286667]. Note the wide `wer` spread ([0.120, 0.623], guide-only WER itself spans [0.040, 0.287]) — listen to the five phrase renders yourself to judge lyric intelligibility rather than relying on the placeholder WER threshold alone.

- **Guide-only baseline (R-032 context):** similarity `0.662440`, WER `0.145333`. Conversion lifts mean speaker similarity by **+0.169196** over the TIGER guide, with paired 5-repeat gain range `[0.163384, 0.175365]` (entirely above the 0.15 default, so `similarity_gain` passes and is **not** indeterminate).
- **Same-singer similarity ceiling (`ceiling.json`, R-032):** `heldout_vs_train` = **0.995335** (train-set self-similarity ceiling reference; held-out `speaker_similarity` 0.831637 is below this ceiling and above the guide-only 0.662440).
- **Octave-error fraction:** mean **0.003407** (0.34%).
- **Hosted CPU RTF:** **3.486667** (Intel Xeon Platinum 8259CL, 8 threads, seed 0). This exceeds the unmeasured default max 1.0 and its spread [3.452110, 3.541151] does not include 1.0 — so on the unmeasured default it fails determinately (`false`). Measure RTF on your own machine below before deciding what (if anything) should bind.

## 3. Training outcome, epochs and T-P20

- **`training.json`:** `epochs_trained` = **200**, `epochs_requested` = **200**, `stopped_by_budget` = `false`, `raw_minutes` = **64.017**, `voice_name` = `myvoice-run5`, commit `f438612813dafbef60bddec200c1a8aac296224b`.
- **T-P20 (`t-p20.xml`):** **PASS** — `tests="1"`, `failures="0"`, `errors="0"`, `skipped="0"`, wall time 1416.661 s (`test_P20_evaluation_procedure_produces_a_complete_measured_report`, timestamp `2027-01-01T18:13:50.672894+00:00`). Recorded once as the S-017 result and **never re-run** by the implementer (R-071, R-084).
- Evaluation export parity and real-weight export (`docs/UNVERIFIED.md` "Real trained weights" item): an actually trained checkpoint was exported to ONNX and packed in this run with parity `2.56e-05` and T-P20 passing on it; listening judgement of converted speech is still yours at this gate.

## 4. Compute hours and budget (A-015, R-034, D-045)

- **Stage-based GPU hours (`budget.json`):** `gpu_hours` = **1.5115 h** — labelled **lower bound (5-minute heartbeat)** (R-034). Cross-checks: Σ `sessions[].gpu_hours` = 1.5115 h, `budget-voice.json` `runs["5"]` = 1.5115 h, and every session's `gpu_hours` equals Σ its `stage_hours` (tolerance 1e-6). `stopped_by_budget` = `null`. Per-session stage hours: session 3 (`878da572`) `train` 0.6634 h (200-epoch training across resumed sessions), `rvc-f0` 0.0103 h, `rvc-features` 0.0092 h, `export` 0.0064 h; session 4 (`f438612`, final resume) `train` 0.0145 h (final tail/epoch work), `evaluate` 0.4078 h, `t-p20` 0.3940 h, `export` 0.0059 h. (All 4 sessions have `end` timestamps — no open/unended session entries.)
- **HF Jobs Starting + Running hours (capped `total_secs` upper bound, D-045):** with all five RUN 5 Jobs terminal, capped seconds are 4249 + 3490 = **7739 s = 2.1497 h** (computed `2.1497222` h). The stage-time `hf-jobs.json` snapshot written during finalisation recorded the last Job provisionally as `RUNNING` at 3245 s (Σ `hf-jobs.json` `billed_hours` = 2.1334 h snapshot; raw snapshot `billable_secs` sum = 7494 s); per S-017 action 2a the response's terminal `COMPLETED 3490` supersedes that provisional row. The **authoritative billed ledger** (`report` D-035 per-Job 4-decimal rounding) records RUN 5's five Jobs as **2.2001 h** (rounded per-job sum; `0.1000 + 0.1500 + 0.1167 + 0.8500 + 0.9834`). The four earlier RUN 5 Jobs match their earlier ledgered responses and the finalising Job matches this response's `budget-job:` line.

**Voice ledger `results/myvoice/ledger.json` (all platforms, cumulative for `myvoice`):**

| `colab` | `kaggle` | `hf_jobs` | `unlogged` | `total` | Budget (`BUDGET_HOURS` = 20 h, A-015) |
|---:|---:|---:|---:|---:|---|
| 0.0000 | 0.0000 | 3.0836 | 0.0000 | **3.0836** | 3.0836 h used; 16.9164 h remaining — **A-015 not exceeded** |

All 16 HF Jobs across RUN 3–RUN 5 appear exactly once in the ledger (`unverified` per D-045, never decreasing; ledger `total` went 2.1002 → 3.0836 on `run5.4`).

## 5. `commits.json` and session provenance

**Stage → commit table (`commits.json`, written whenever a stage runs):** `commits.json` holds 11 stages; `training.json` `stage_commits` matches it on all 9 of its keys and `commits.json` additionally records `pack` and `evaluate`.

| Stage | `commits.json` commit | `training.json` `stage_commits` |
|---|---|---|
| `evaluate` | `f438612813dafbef60bddec200c1a8aac296224b` | `—` |
| `export` | `f438612813dafbef60bddec200c1a8aac296224b` | `f438612813dafbef60bddec200c1a8aac296224b` |
| `pack` | `f438612813dafbef60bddec200c1a8aac296224b` | `—` |
| `prepare` | `20f4e1442ff2506a1ca6b88442b502aa75120771` | `20f4e1442ff2506a1ca6b88442b502aa75120771` |
| `render-bin` | `f438612813dafbef60bddec200c1a8aac296224b` | `f438612813dafbef60bddec200c1a8aac296224b` |
| `rvc-f0` | `878da57227ebd65e1192fa7a6e6bbd49b33bd3b7` | `878da57227ebd65e1192fa7a6e6bbd49b33bd3b7` |
| `rvc-features` | `878da57227ebd65e1192fa7a6e6bbd49b33bd3b7` | `878da57227ebd65e1192fa7a6e6bbd49b33bd3b7` |
| `rvc-files` | `f438612813dafbef60bddec200c1a8aac296224b` | `f438612813dafbef60bddec200c1a8aac296224b` |
| `rvc-preprocess` | `878da57227ebd65e1192fa7a6e6bbd49b33bd3b7` | `878da57227ebd65e1192fa7a6e6bbd49b33bd3b7` |
| `split` | `20f4e1442ff2506a1ca6b88442b502aa75120771` | `20f4e1442ff2506a1ca6b88442b502aa75120771` |
| `train` | `f438612813dafbef60bddec200c1a8aac296224b` | `f438612813dafbef60bddec200c1a8aac296224b` |

Every commit above is on `origin/impl-gen-20261004T095012Z-singing-voice-vst-pitch-lyrics` (verified with `git merge-base --is-ancestor`). Multi-commit history reflects the three RUN 5 `failed:` re-issues after early-stage fixes; `train` appears in session 4's `stages_run` and resumed cleanly under `RESUME=True`.

**`budget.json` sessions (all `prior` = 0.0, matching this RUN's ledger records and `PRIOR_VOICE_GPU_HOURS=0.0`):**

| seq | commit | start (UTC) | end (UTC) | `gpu_hours` | `prior` | `restored_from` (prior Job) |
|---:|---|---|---|---:|---:|---|
| 1 | `20f4e1442ff2506a1ca6b88442b502aa75120771` | 2027-01-01T13:35:53Z | 2027-01-01T13:39:53Z | 0.0000 | 0.0 | `—` |
| 2 | `fbc2b4513e94bf48be1d6b181604f810ea8dc2fc` | 2027-01-01T14:50:06Z | 2027-01-01T14:53:22Z | 0.0000 | 0.0 | `6b37aaa88ed4b5948fa37262` |
| 3 | `878da57227ebd65e1192fa7a6e6bbd49b33bd3b7` | 2027-01-01T15:22:36Z | 2027-01-01T16:09:19Z | 0.6893 | 0.0 | `6b37bc5396fdc27e8a666968` |
| 4 | `f438612813dafbef60bddec200c1a8aac296224b` | 2027-01-01T17:43:23Z | 2027-01-01T18:37:28Z | 0.8222 | 0.0 | `6b37c3ff8ed4b5948fa3be3f` |

## 6. Listening to the renders (stays on your machine — never commit or attach audio)

Per G-001 (D-035/D-045), the converted and guide renders stay with you inside your owner-local **`out-run5.tar`** (its SHA-256 sidecar already verified `out-run5.tar: OK` on your machine). The archive's paths are relative to the runner's `out/` directory: the packed voice package is in **`voice/`** and the rendered phrase WAVs are in **`eval/renders/`** (guide renders alongside converted renders — list them after extracting; `eval/phrases/p1.mid`…`p5.mid` are the transposed MIDI phrases that `evaluate` wrote).

Extract locally (Git Bash on Windows, in the folder where you keep `out-run5.tar` — **not** inside the git clone):
```bash
mkdir -p run5-out
tar -xf out-run5.tar -C run5-out
ls run5-out/eval/renders run5-out/voice
```
(`tar -xf out-run5.tar eval/renders` also works to extract only the renders subdirectory; using `-C run5-out` avoids scattering files.) Listen to both the **guide** and **converted** versions of `p1`–`p5` for questions (1) and the fricative/noise check in `docs/UNVERIFIED.md`.

**Licence reminder (G-005, C-037):** the TIGER DiffSinger v102 guide voicebank is for **personal, non-commercial use only** and must not be redistributed.

## 7. "Implemented, unverified" checklist (`docs/UNVERIFIED.md`, PK-39) — check while you test G-001

Two items below are updated by live evidence from this RUN 5 (the checklist text itself is copied verbatim as required, never edited in `docs/UNVERIFIED.md` by this step):
- **"Real trained weights"** (Converter): now **exercised live** — RUN 5 exported and packed your actual 200-epoch checkpoint to ONNX (`2.56e-05` export parity) and T-P20 ran on the real converted output. Listening naturalness still needs your ears.
- **Training notebooks — cells and GPU timing:** exercised here via the equivalent **HF Jobs standalone runner** on `t4-small` (T4 16 GB, batch size 8, 200/200 epochs completed within budget; `split`, `prepare`, RVC stages, `train`, `export`, `render-bin`, `pack`, `evaluate` and T-P20 all ran on the real GPU host). Colab/Kaggle platform-specific cells and **de-reverb** (`dereverb: no` chosen) remain unexercised. Fricative/unvoiced-consonant naturalness (the `rnd` noise-hold difference) is still for you to judge on the renders.

Full verbatim `docs/UNVERIFIED.md` (S-017 copies the editor list; full file included so nothing is omitted):

# Implemented, unverified

Behaviour that has no automated test because it needs a person, a real DAW or a GPU. Each bullet names the plan item it
belongs to. S-017 copies the editor list into GATE-G-001.md as the owner's checklist (PK-39). Nothing here is claimed to work.

## Editor (D-027, implemented in `plugin/PluginEditor.*`; the processor behind it is tested by T-053…T-058)
- **Lyrics box (D-027 "lyrics text editor")**: typing updates the stored lyrics; a render starts 500 ms after the last
  keystroke (D-010). The debounce feel and caret behaviour were not exercised. Lyrics changed by MIDI import or a restored
  project appear in the box only while it has no keyboard focus.
- **Load voice… (D-027 `launchAsync` dialogs, R-048)**: the folder chooser opens asynchronously with no modal loop. Opening, cancelling
  and choosing a folder were not run; the load itself (`loadVoice`) is tested by T-058.
- **Import MIDI… (D-027, D-031)**: the file chooser with `*.mid;*.midi`. The dialog was not run; `importMidiFile` is tested by T-056.
- **Arm capture (D-027, D-010)**: a toggle button mirrors the processor's capture state, so it pops out when a capture ends. The
  button's state synchronisation and the "armed: press play" hint were not exercised. The state machine is tested by T-057.
- **Status line (D-027, D-010, R-015, R-058)**: voice name, first 8 hex digits of `voice_sha256`, render state, capture hint,
  last error and the take-cache size. Its text and refresh at 4 Hz were not looked at on screen.
- **Warnings list (D-027)**: a read-only multi-line box listing `lastWarnings()`. Layout and scrolling were not looked at.
- **Parameter controls (D-027 "five parameters generated from `kParams`")**: four sliders and one toggle with host automation
  through `AudioProcessorValueTreeState` attachments. Dragging, text entry and automation gestures in a host were not run;
  the parameter table itself is tested by T-053.
- **Resizable window (D-027)**: the layout of every control at sizes between 480x420 and 1400x1000 was not checked.
- **Keyboard focus (CMake `EDITOR_WANTS_KEYBOARD_FOCUS`)**: whether a given DAW passes typing to the lyrics box was not checked.

## Hosts and audio (D-009, D-010, D-022)
- **Real DAW loading and playback**: pluginval (T-059) loads the plug-in; playback in an actual DAW, transport jumps, loops and
  tempo changes were not run (DR-09 covers reported failures).
- **Live capture from a MIDI keyboard**: T-057 drives the capture with a fake play head and MIDI buffers only.
- **Sample-rate change while a project is open**: the resampled copy is tested by T-071 and the worker only by code review.

## Converter (D-012, S-013)
- **Unvoiced consonant noise (D-012 converter, DEVIATIONS S-013)**: the NSF source's noise is read from the seed input `rnd`, each value
  held for 2.5 samples, instead of drawn fresh at every sample as in RVC. Parity with RVC's own `infer` is exact when all noise is
  zero (2e-7) and the graph is deterministic, but whether fricatives and breaths sound natural was not listened to. Judge at G-001.
- **Real trained weights**: T-P19 uses randomly initialised test weights (`make_test_weights`); export of an actually trained
  checkpoint (float16 weights, `emb_g` size from training) is first exercised in the owner's notebook at G-004.

## Training notebooks (D-016, D-035, S-016)
- **De-reverb path (D-025)**: `prepare --dereverb` runs audio-separator 0.47.0 with the MelBand-Roformer de-reverb model in its own venv. The
  `noreverb` stem name comes from the model's YAML, which is downloaded at `load_model`, so the call sequence was read from the wheel
  (research/spikes/audio-separator-047/output.txt, C-066) but never run; CI does not run it. The model's licence is unstated (C-043).
- **Cells the dry run does not execute**: cells (4) setup and installs, (5) RVC assets, (6) library checks, (10a) memory and disk check, the
  TIGER download in (14), (16) T-P20 and the tar part of (17) need a GPU runtime or the network. Their shell commands were checked for
  syntax and their helper scripts, archive logic and result parser were run locally against the real tools, but the cells themselves
  first run on Colab or Kaggle at gate G-004. Expect `owner-fixed:` or `failed:` round trips there.
- **Platform behaviour (D-016, C-017..C-019)**: Colab Drive mounting, Kaggle's "Save & Run All", the 12-hour session limit, the
  500-item output limit and the weekly quota are as documented, not observed.
- **GPU timing and memory (D-035 cell 10a)**: batch size 8 for a GPU of 14 GiB or more (else 4), the 9.5-hour session stop and the train
  timeout were reasoned from the platforms' limits, not measured on a real T4.

## 8. Build the plugin from source on your computer (Windows) and render the five phrases

No plugin binaries are published (A-013, D-026). On your Windows PC you need **Visual Studio 2022 with "Desktop development with C++"**, **CMake ≥ 3.22** and **Git** (`plan/ENVIRONMENT.md` §Owner build; pinned dependencies are fetched and hash-checked by `cmake/Dependencies.cmake`).

```bat
git clone --branch impl-gen-20261004T095012Z-singing-voice-vst-pitch-lyrics https://github.com/qualitycoding/sing-vst.git
cd sing-vst
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DSINGVST_BUILD_TESTS=OFF -DSINGVST_BUILD_PLUGIN=ON
cmake --build build --config Release --parallel 4
```

Outputs (`plan/ENVIRONMENT.md`):
- VST3 bundle: `build/plugin/SingVst_artefacts/Release/VST3/Sing VST.vst3` — **copy the whole `.vst3` bundle folder** (not just an inner file) to a VST3 folder your DAW scans, e.g. `%LOCALAPPDATA%\Programs\Common\VST3` (or `C:\Program Files\Common Files\VST3` if you want all users and have admin rights). `COPY_PLUGIN_AFTER_BUILD` is FALSE by design, so copying is manual. (With the Visual Studio multi-config generator the Release binaries are under `Release/`; `singvst-render.exe` is in `build\cli\Release\` with the Visual Studio generator.)
- Standalone app (if you prefer a quick non-DAW check first): `build/plugin/SingVst_artefacts/Release/Standalone/`.
- CLI renderer: `build\cli\Release\singvst-render.exe` (equivalently `build/cli/singvst-render.exe` on single-config generators). Note `singvst-render` needs the ONNX Runtime shared library alongside it or on PATH — check the `build/cli/Release/` folder for `onnxruntime.dll` copied by CMake and run from a terminal where it is found.

**Load the voice package in the plugin (question 3):** unzip/extract `run5-out/voice/` (section 6), then in the editor click **Load voice…** and choose that extracted `myvoice-run5` voice folder (it contains the manifest and ONNX files; the package's `voice_sha256` prefix should start with `3007abad` in the status line). Test **Import MIDI…** with one of `run5-out/eval/phrases/p<k>.mid`, lyrics editing, **Arm capture** and playback in your DAW against the checklist in section 7.

**Render the five transposed phrases with `singvst-render` (RTF on your machine):** `evaluate` already wrote the five transposed phrases (transposed by -9 semitones) with lyrics in their MIDI lyric events (R-030) to `out/eval/phrases/p1.mid`…`p5.mid` (in your extracted folder: `run5-out/eval/phrases/p<k>.mid`). Run, with seed 0 and the defaults of D-014 (for k in 1…5; shown as a Git Bash loop):

```bash
SR="build/cli/Release/singvst-render.exe"   # adjust path to where your build placed singvst-render.exe
VP="/c/path/to/run5-out/voice"              # <voice folder> from section 6 — folder containing the package manifest
PH="/c/path/to/run5-out/eval/phrases"       # folder with p1.mid … p5.mid
for k in 1 2 3 4 5; do
  "$SR" --voice "$VP" --midi "$PH/p${k}.mid" --out "p${k}.wav"
done
```
Exact command form per phrase (seed 0, defaults of D-014):
`singvst-render --voice <voice folder> --midi out/eval/phrases/p<k>.mid --out p<k>.wav`

**RTF on your machine** = Σ `render_seconds` / Σ `audio_seconds` taken from the five `p<k>.wav.provenance.json` files written beside your `p<k>.wav` outputs. Tell me those five ratios (or the total RTF) if you have them; they are local-only measurements — do not commit or upload the WAVs.

## 9. Gate G-001 questions (`plan/GATES.md` verbatim)

- **Questions:** (1) Do the converted renders sound like the target singer, and are the lyrics understandable? (2) Which
  thresholds should bind (keep defaults / set values)? (3) Does the plugin load and play in your DAW?

## 10. Allowed responses (`plan/GATES.md` verbatim)

- **Responses:** `proceed` (defaults bind; continue to S-018) · `proceed-with-thresholds: <json>` (planning amendment updates
  eval/thresholds.json via 2E.4, then continue; the verdict against the defaults stays committed beside the new one,
  `results/<VOICE>/run<RUN>/verdict.bound.json`, which S-017 action 5 computes after the amendment, and
  README and the pull request quote both and say the thresholds were set after the measurement — R-037) · `retrain: <data/epochs/de-reverb change>` (repeat S-017 — a new GATE-G-004.md, all its questions, with `RUN` + 1 and
  the changed Parameters-cell values — allowed only while `gpu_hours + r·(h_pre + h10) < BUDGET_HOURS − 1` (19 at the
  default `BUDGET_HOURS` 20, D-035), with `gpu_hours` = `results/<VOICE>/ledger.json` `total` (every platform and every
  unlogged hour), from the evaluated run's committed `budget.json`: `h_pre` = Σ over its sessions of `stage_hours` of
  prepare, rvc-f0 and rvc-features (a new RUN repeats them) and `h10` = Σ `stage_hours["train"]` ÷ (`epochs_trained` ÷ 10),
  the hours of 10 epochs (a new RUN trains from the pretrained model, so this is the least it needs), and `r` = 1, or —
  when the response adds, removes or replaces recordings, in which case it must state `recordings-minutes: <m>`, the
  total minutes of the new recording set (as `training.json` `raw_minutes` measures them; without it the response is asked
  for again at most twice, then treated as `stop`) — `max(1, m ÷ training.json raw_minutes)`; a response naming no
  recording change uses `r` = 1; A-015 per voice (R-086); it is a minimal-feasibility test (a retrain that enables
  de-reverb or raises `EPOCHS` needs more and may still end in `budget-exhausted`, which this gate then handles, R-110), and
  after a prune `h10` includes the discarded training's hours (conservative); otherwise GATE-G-001.md is re-issued with only `proceed`,
  `proceed-with-thresholds` and `stop`) ·
  `stop`.

Additional notes applying to the responses above (from S-017 action 4 and G-001 rules):
- I copy your answer **verbatim** into `## Response` of this file and commit it before acting on it.
- **`proceed`** → defaults stay non-binding placeholders/defaults as specified (`eval/thresholds.json` unchanged) and I continue to **S-018** (documentation and notices). Also tell me in prose if you like how it sounds, but reply with the exact keyword `proceed`.
- **`proceed-with-thresholds: <json>`** → a planning amendment on `gen` updates `eval/thresholds.json` via 2E.4 (I never edit it directly); once merged into `impl`, S-017 action 5 computes `results/myvoice/run5/verdict.bound.json` beside the unchanged `verdict.json` and README/PR quote both, stating thresholds were set after measurement (R-037). `<json>` is a JSON object of threshold values (e.g. `{"speaker_similarity_min": 0.75, "similarity_gain_min": 0.15, "f0_rms_cents_max": 35.0, "wer_max": 0.5, "realtime_factor_max": 4.0}` — purely illustrative, choose from your listening and local RTF).
- **`retrain: <data/epochs/de-reverb change>`** → budget check using ledger `total` = 3.0836 h and this run's committed `budget.json` / `training.json`:
  - `h_pre` = Σ `stage_hours` of `prepare` + `rvc-f0` + `rvc-features` = 0.0195 h; `Σ train` = 0.6779 h over 200 epochs → `h10` = 0.6779 ÷ (200/10) = **0.033895 h**.
  - With `r` = 1 (no recording change): `gpu_hours + r·(h_pre + h10)` = 3.0836 + (0.0195 + 0.033895) = **3.136995 h < 19 h** — so a `retrain` is **currently allowed by the budget bound** (minimal-feasibility test only, A-015/R-086; enabling de-reverb or raising `EPOCHS` needs more and may end `budget-exhausted`).
  - If recordings are added, removed or replaced, you **must** include `recordings-minutes: <m>` (total minutes of the new recording set measured as `training.json` `raw_minutes` measures them); then `r = max(1, m / 64.017)`. Without it on a recording-change retrain I ask for it again at most twice, then treat it as `stop`. An allowed `retrain` opens a new `GATE-G-004.md` with `RUN = 6` (and fresh `failed:` counter for that new RUN); otherwise I re-issue `GATE-G-001.md` with only `proceed`, `proceed-with-thresholds` and `stop`.
- **`stop`** → halt delivery and run the closing steps S-RETRO and S-KNOW (S-KNOW still asks G-003).
- S-017 action 4 also maps `raise-budget-to: <hours>` to HANDOFF §Amendments if you want to raise the 20 h voice budget (A-015).
- Responses other than the listed ones are treated as **`stop`** (GATES rule). Do not paste `out-run5.tar`, WAVs or voice packages — only your text answer.

## Response
(awaiting the owner's answer; it is copied here verbatim before the implementer acts on it)
