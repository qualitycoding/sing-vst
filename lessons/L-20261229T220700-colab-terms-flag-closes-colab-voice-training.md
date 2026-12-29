---
id: L-20261229T220700-colab-terms-flag-closes-colab-voice-training
title: "Colab terms/abuse flag blocks singing-voice training: switch platform, never evade"
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: High
tags: [tech:google-colab, tech:voice-conversion, kind:policy, kind:process, phase:training, applies:both]
recorded_by: implementer
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-29T22:07:00Z
---
## Trigger
Owner runs G-004 voice training (RVC conversion of a guide singer into the owner's voice) on free-plan Google Colab.
## What went wrong
After the cell (5) download bug was fixed, Colab terminated the execution; the owner reported 'it was a terms flag' (abuse/terms enforcement against voice-cloning / deepfake-style synthesis). This is a platform policy boundary, not a notebook bug, dependency error or compute-quota exhaustion, so code changes cannot make Colab run reliably.
## Correction
Owner abandoned Colab for training and switched through the protocol's gate response `switch-platform: kaggle` (with `budget-voice: none` <hours> figure): ledger record `run1.3` recorded `switch_to: kaggle` and `platform_hours: 0.0`, Colab gate archived as `GATE-G-004.run1.3.md`, and Kaggle `GATE-G-004.md` opened as fresh RUN 2 (Colab RUN 1 closed). See `docs/TRAINING_PLATFORMS_LESSONS.md` for the full chronology.
## Prevention rule
When a hosted notebook platform blocks a voice-conversion workflow on terms/abuse grounds, stop using that platform for the job — never retry with obfuscated packages/code, keep-alive auto-clickers, fresh Google accounts, or reworded workflow titles to slip past classifiers. Change platforms through `switch-platform:` so RUN numbering, fresh folders and the GPU-hour ledger stay honest.
## Detection check
On `GATE-G-004.md`, the active `PLATFORM_EXPECTED` and import URL agree with the chosen platform and RUN increments after a platform switch; no Colab retries are scheduled after a terms flag.
## Evidence
Owner messages on 2026-12-29 ('It seems I can't run that notebook on the free plan. Colab terminated the execution', then 'it was a terms flag') and subsequent `switch-platform: kaggle` / `budget-voice: none`; commits `f5c3fd6` and `6f64d79`; `GATE-G-004.run1.3.md` and `results/myvoice/ledger.json` issue `run1.3`.
