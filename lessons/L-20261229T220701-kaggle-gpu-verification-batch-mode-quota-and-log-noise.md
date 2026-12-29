---
id: L-20261229T220701-kaggle-gpu-verification-batch-mode-quota-and-log-noise
title: "Kaggle GPU unlock, Save & Run All batch mode, quota units and benign log noise"
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: Medium
tags: [tech:kaggle, kind:process, kind:platform, phase:training, applies:both]
recorded_by: implementer
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-29T22:07:01Z
---
## Trigger
First-time owner sets up and monitors the G-004 training notebook on Kaggle's free GPU tier.
## What went wrong
Several non-code traps cost hours: (1) the Accelerator GPU dropdown is greyed out until SMS Phone Verification is completed — Kaggle does not auto-prompt for it in the notebook; (2) running via interactive 'Run All' risks browser/idle disconnects, dies silently with the interactive kernel (owner's session died at 2m 42s, not 12 h — the 'Starting... 10h ago' tab was stale), and produces no committed version output `state.tar` to resume from; (3) Settings text `Quota: 00:25 / 30 hrs` is HH:MM (~25 minutes used of 30 h weekly quota), easily misread as 25 hours used; (4) benign log output — `nvidia-smi --help-query-gpu` field documentation containing strings like `ecc.errors...`, pydevd `frozen modules` warnings, and CMake CMP0135 `DOWNLOAD_EXTRACT_TIMESTAMP` dev warnings — was mistaken for 'lots of errors'.
## Correction
Guide owner to `kaggle.com/settings/account` -> `Verify Phone Number` for SMS verification before selecting GPU T4 (P100 is retired on Kaggle as of 15 Sept 2026; T4 x2 is the free GPU option). Run via **Save Version ▾ → Save & Run All (Commit)** (background server run that survives closing the browser and records a version with output, while Private notebooks stay Private — never Publish). Read `HH:MM / 30 hrs` as hours:minutes. Read the last substantive timestamped log line and the version exit status rather than grep-matching the word `error` in help text or compiler warnings.
## Prevention rule
On Kaggle, verify phone number manually in account settings first, always launch long jobs with Save & Run All (Commit), never cancel a running version with the ■ button just because the browser tab looks idle, and diagnose from the last real stage milestone plus exit code.
## Detection check
Kaggle Accelerator menu lists Tesla T4 enabled; version runs appear under the Versions panel with a run time and terminal state; log contains `ok voice-convert` and subsequent stage markers rather than a Python traceback.
## Evidence
Kaggle settings screenshot and interactive-vs-batch logs (2026-12-29); `notebook1f1ece4750.log` showing clean cells (1)-(4) and kernel termination 2m 42s after start; `Quota: 00:25 / 30 hrs` screenshot; CMake/nvidia-smi lines in `download.txt` and `download (2).txt`.
