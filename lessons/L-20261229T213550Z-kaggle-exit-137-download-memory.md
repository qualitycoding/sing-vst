---
id: L-20261229T213550Z-kaggle-exit-137-download-memory
title: "Kaggle container exit 137 after asset download from Xet cache and thread memory"
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: High
tags: [tech:python, tech:huggingface-hub, tech:kaggle, kind:resource, phase:training, applies:both]
recorded_by: implementer
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-29T21:35:50Z
---
## Trigger
A Kaggle GPU notebook batch version downloads Hugging Face model assets and then runs PyTorch / ONNX / whisper checks.
## What went wrong
G-004 RUN 2 Kaggle Version 3 was cancelled by the backend after 192.8 s with exit code 137 (SIGKILL container OOM) immediately after `RVC assets ready` at the end of cell (5), with no Python traceback. Initial hypothesis (later only partly supported) was that `hf` Xet chunk caching and parallel download workers plus uncapped OMP/MKL thread pools inflated container memory after the multi-gigabyte asset download. Follow-up falsification: Version 5 with these exact low-memory settings still died with exit 137 at 182.5 s as `pretrained` downloading began, so download-memory tuning alone is NOT a sufficient fix; see `L-20261229T220703-kaggle-exit-137-under-tmp-system-disk-pressure.md` for the `/tmp` system-disk diagnosis and relocation fix.
## Correction
In `tools/notebook_cells/c05_assets.py` set `HF_HUB_DISABLE_XET=1` and pass `--max-workers 2` on the `hf download` calls; in `tools/notebook_cells/c06_checks.py` set `OMP_NUM_THREADS=2` and `MKL_NUM_THREADS=2` (setdefault) before running torch-marked tests and whisper model load. Both notebooks regenerated via `tools/make_notebooks.py` (commits 168c10e and c3a7883; remote SHA-256 verified equal to local build).
## Prevention rule
On hosted GPU containers with modest RAM cgroups, disable Xet caching and bound download workers and CPU thread-pool counts around large model downloads and smoke checks; diagnose exit 137 as SIGKILL / container backend stop (cgroup memory or system-disk watchdog) rather than a Python exception or terms flag, and do not declare victory from settings changes until a run clears the failing cell.
## Detection check
`grep -n "HF_HUB_DISABLE_XET" tools/notebook_cells/c05_assets.py` and `grep -n "OMP_NUM_THREADS" tools/notebook_cells/c06_checks.py` both match; T-P16/T-P17 and `tools/notebook_dryrun.py` exit 0.
## Evidence
Owner G-004 `failed: 6` response (`Version 3 canceled by backend after 192.8s Exit code 137 after RVC assets ready`, `hours-used: none`, three `no-gpu` lines; archived in `GATE-G-004.run2.1.md`); Kaggle session panel showed `Quota: 00:25 / 30 hrs` so weekly GPU quota was not exhausted.
