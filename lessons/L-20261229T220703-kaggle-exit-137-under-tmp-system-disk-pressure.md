---
id: L-20261229T220703-kaggle-exit-137-under-tmp-system-disk-pressure
title: "Kaggle exit 137 cluster at ~3 min: multi-GB writes to /tmp rather than terms flag or GPU quota"
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: High
tags: [tech:kaggle, tech:huggingface-hub, kind:resource, phase:training, applies:both]
recorded_by: implementer
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-29T22:07:03Z
---
## Trigger
Kaggle batch and interactive runs of `train_voice_kaggle.ipynb` install the Python 3.12 PyTorch venv and download RVC pretrained assets.
## What went wrong
Repeated silent SIGKILL terminations ('Canceled by backend. Exit code: 137') cluster at 162-193 s of container lifetime: interactive kernel died at 2m 42s in cell (5); Version 3 was cancelled after 192.8 s just after `RVC assets ready` (quota was only `00:25 / 30 hrs`, ruling out weekly quota exhaustion); Version 5 — running fixed commit `c3a7883` with `HF_HUB_DISABLE_XET=1`, `--max-workers 2` and `OMP/MKL_NUM_THREADS=2` — passed `ok voice-convert` (155.1 s), downloaded hubert (165.4 s) and rmvpe (181.5 s), and was cancelled after 182.5 s as `pretrained/*` downloading began. Disabling Xet and capping download workers alone did NOT prevent exit 137. Leading root-cause hypothesis (unconfirmed until a run clears cell (5)): Kaggle's /tmp system-disk usage watchdog ('high /tmp usage, possibility out of system disk' reported for Kaggle backend kills), because the notebook placed the multi-GB venv `/tmp/py312`, build dir `/tmp/local`, RVC repo and assets `/tmp/rvc` and default TMPDIR/uv/pip/HF caches all on /tmp, and slower downloads (2 workers) still died at the same wall-clock age with less model data downloaded.
## Correction
Pushed notebook change (commits `cd8b638` and `ee7e077`, Kaggle notebook SHA-256 verified; gate `run2.2` pinned to `ee7e077`): keep `SINGVST` (small clone) in `PATH_ROOTS['tmp']` but move `RVC`, `VENV` and `LOCAL` onto `WORKING` (`/kaggle/working/rvc`, `/kaggle/working/py312`, `/kaggle/working/local`), and point `TMPDIR`/`TMP`/`TEMP`, `UV_CACHE_DIR`, `PIP_CACHE_DIR` and `HF_HOME` into `/kaggle/working/tmp-scratch/...`. Verified against `pack_state()` in `c03_helpers.py`: only `run*`, `logs`, `weights`, `assets-archive`, `pruned-*` and `budget-voice.json` enter `state.tar`, so resume archives and `params.json` checks are unchanged and leftover item count stays well below the 20-item assert. Added `df -h` calls before and after each `archived()` group so disk telemetry survives a backend kill. Lesson `L-20261229T213550Z-kaggle-exit-137-download-memory.md` updated with the Version 5 falsification of the Xet-only explanation.
## Prevention rule
On Kaggle never install multi-GB virtualenvs, build trees or model-download caches under `/tmp`: place them in `WORKING` subdirectories that `pack_state()` excludes from `state.tar` (and not in top-level `state.tar` directories, which would bloat resume archives). Record `df -h` around large downloads and treat exit 137 as container SIGKILL (cgroup/disk watchdog), distinguishing it from both Python exceptions and terms flags.
## Detection check
`grep -n 'WORKING}/py312' tools/notebook_cells/c03_helpers.py` and `grep -n 'TMPDIR' tools/notebook_cells/c03_helpers.py` both match; `pytest tests/python/test_notebooks.py` and `tools/notebook_dryrun.py` pass; next Kaggle log shows `df -h` lines and progress past cell (5).
## Evidence
Version 5 log `download (2).txt` (lines 36 commit `c3a78832e81138c2e6b8149b1c12808902057d4e`, 1179 `ok voice-convert` at 155.1 s, 1196 rmvpe downloaded at 181.5 s, cutoff 182.5 s; screenshot `image(3).png` 'Version 5 was canceled after 182.5s'); Version 3 log and `failed: 6` report (`GATE-G-004.run2.1.md`); `pack_state` code in `c03_helpers.py`.
