---
id: L-20261230T004050Z-rvc-pretrained-downloads-blocked-not-memory-or-disk
title: "RVC pretrained-weight downloads trigger platform termination; RAM, disk and generic HF traffic excluded"
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: High
tags: [tech:kaggle, tech:huggingface-hub, tech:voice-conversion, kind:policy, kind:platform, phase:training, applies:both]
recorded_by: implementer
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-30T00:40:50Z
---
## Trigger
Diagnosing repeated silent Kaggle `Canceled by backend. Exit code: 137` failures during cell (5) of G-004 voice training on RUN 2.
## What went wrong
Three separate resource hypotheses were proposed and falsified in sequence by measurement rather than cured: (1) Xet chunk cache / parallel-worker memory (patch shipped at `168c10e`/`c3a7883` — Version 5 still exit-137'd); (2) `/tmp` system-disk capacity and loop2 fill (relocation patch shipped at `cd8b638`/`ee7e077` — Version 6 still exit-137'd while `df -h` showed 2.5 TB free on `/` and 11 GB free on `/kaggle/working`); (3) container RAM/page-cache OOM (CPU-only test with cgroup telemetry showed 1.72 GiB used of 30.00 GiB limit and `memory.events` `max 0 oom 0 oom_kill 0` right before a silent ~18 s kernel death after 3 RVC `pretrained` files).
## Correction
A paired control on the same Hugging Face host/CDN (`us.aws.cdn.hf.co/xet-bridge-us/...`) and identical `curl --limit-rate 20M` rate separated target-specific enforcement from generic download faults: 3 × 440 MB non-voice model weights (`google-bert/bert-base-uncased` `model.safetensors`) all downloaded and survived, whereas `pretrained/*.pth` weights from `lj1995/VoiceConversionWebUI` triggered silent kernel/container replacement within ~18 s. Combined with Colab's explicit terms/deepfake flag on the same workflow, the working diagnosis is platform/network policy enforcement targeting RVC pretrained voice-conversion weights. Gate G-004 was intentionally left OPEN at `run2.2` (pinned to `ee7e077`) rather than spending the last (3rd of 3) `failed:` re-issue on an unproven code change.
## Prevention rule
Do NOT evade platform or network abuse blocks — no mirror hosts used to sneak past a filter, no obfuscated URLs/paths, no repacking/renaming blocked weights to disguise traffic, no downloading elsewhere and uploading to Kaggle specifically to circumvent a policy block. Before blaming RAM or disk on exit 137, measure cgroup `memory.max`, `memory.current` and `memory.events` (`max`, `oom_kill`) plus `df -h` inside the failing run, and run a non-target control download of comparable bytes/rate on CPU (`Accelerator: None`) so tests cost 0 GPU quota and 0 gate budget.
## Detection check
`docs/TRAINING_PLATFORMS_LESSONS.md` contains the Version 6 `df` figures and the BERT control result; `python3 tools/check_schema.py` exits 0; `GATE-G-004.md` still shows `2 of 3` `failed:` re-issues (Version 6 not spent as a `failed:` response).
## Evidence
Owner-pasted CPU outputs (2026-12-30 00:30 and 00:35 UTC): `BASELINE: MemAvail 30.10 GiB | cgroup 0.77 GiB / 30.00 GiB | events[low 0 high 0 max 0 oom 0 oom_kill 0 oom_group_kill 0]`, last RVC line `3/24 ok pretrained/D48k.pth 110MB in 5.6s -> MemAvail 29.99 GiB | cgroup 1.72 GiB / 30.00 GiB`, empty `LEFTOVER RVC FILES FROM LAST RUN:`, and `ALL 3 GENERIC HF DOWNLOADS SURVIVED OK` (440MB each in 22.7s/23.0s/24.1s); Version 6 log `download (3).txt` (`ee7e077` pin, `df` lines 1180-1182, 1210-1212, `pretrained` 12/12 at 159.6s, `pretrained_v2` start 160.1s, end 162.0s; banner exit 137 after 150.2s).
