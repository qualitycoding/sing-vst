---
id: L-20261229T220702-kaggle-cell-2a-defaults-owner-stop-not-code-failure
title: "Kaggle cell (2a) defaults cause owner: 3 stops; set full parameter block before running"
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: Medium
tags: [tech:kaggle, kind:config, phase:training, applies:both]
recorded_by: implementer
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-29T22:07:02Z
---
## Trigger
Owner imports a freshly pinned `train_voice_kaggle.ipynb` and clicks Save & Run All after editing only one or two fields.
## What went wrong
Notebook cell (2a) ships placeholder defaults `RUN = 1`, `EXPECTED_COMMIT = ""` and `PLATFORM_EXPECTED = ""`. After the Kaggle RUN 2 `run2.1` re-issue, owner fixed `EXPECTED_COMMIT` (cell (2) consent had already passed) but left `PLATFORM_EXPECTED` empty: Version 4 stopped after 11.5 s with `owner: 3 PLATFORM_EXPECTED is '' but this is the kaggle notebook: use the notebook GATE-G-004.md names` and a papermill `OwnerAction` traceback. Had only `PLATFORM_EXPECTED` been patched, `RUN` would still have defaulted to 1 under a RUN 2 gate.
## Correction
Paste the complete parameter block from the current `GATE-G-004.md` over the assignment lines in cell (2a) (keeping the `assert` lines below): `VOICE = "myvoice"`, `RUN = 2`, `EXPECTED_COMMIT` = gate's 40-hex pin, `RESUME = False`, `PLATFORM_EXPECTED = "kaggle"`, `PRUNE = ""`, `PRIOR_VOICE_GPU_HOURS = 0.0`, `KILLED_HOURS = 0.0`, `DEREVERB = False`, `EPOCHS = 200`, `SPEAKER_ID = 0`, `GUIDE = "tiger"`. Attach ONLY the `singvst-myvoice` dataset when no `state.tar` exists. An `owner:` line from cells (3)-(4) is a guard before training, not a `failed:` crash — fix the named setting and re-run; do not report it as `failed:`.
## Prevention rule
Treat the `assert`/`owner_stop` lines in cell (2a) and cell (3) as a pre-flight checklist: always replace all parameter assignments together from the active gate table, and never edit a partial subset of defaults.
## Detection check
Log prints `kaggle notebook; run 2 of voice myvoice; session ...` on line 35 and passes cell (3) without an `owner: 3` line.
## Evidence
Uploaded log `notebook1f1ece4750 (1).log` / `download (1).txt` (run started 2026-12-29 21:49:32 UTC, `In [4]` OwnerAction at 11.4 s); source cell (2a) in `train_voice_kaggle.ipynb` at `c3a7883`.
