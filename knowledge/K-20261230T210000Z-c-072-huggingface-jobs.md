---
id: K-20261230T210000Z-c-072-huggingface-jobs
statement: "Hugging Face Jobs forwards a locally available HF_TOKEN with `--secrets HF_TOKEN`; local directory mounts sync to the owner's private jobs-artifacts bucket and are read-only by default, while :rw output mounts can be synced back; the default timeout is 30 minutes, HF_JOB_TIMEOUT includes image pull and volume mounts, and attempts include the first run. huggingface_hub 2.8.0 exposes started_at, scheduling/running/total durations, inspect_job and exact label-filtered list_jobs; capped total_secs is a conservative started-job accounting bound, whereas running_secs alone omits Starting."
status: current
supersedes: []
tags: [subject:huggingface-jobs, tech:huggingface-jobs, domain:hosted-gpu, phase:research]
applies_to_version: "huggingface_hub 2.8.0"
source: {"url": "research/spikes/hf-jobs-amendment-03/output.txt", "doi": "", "title": "spike hf-jobs-amendment-03", "locator": "SOURCE CHECKS and INSTALLED INTERFACE CHECK", "accessed": "2026-12-31", "tier": 1}
confidence: verified
derived_from: [C-072]
discovered_by: planner
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-30T21:00:00Z
---
Derived mechanically from research/claims.json C-072 (software, load-bearing: True, independent publishers: 2).
Sources: spike hf-jobs-amendment-03 <research/spikes/hf-jobs-amendment-03/output.txt> [SOURCE CHECKS and INSTALLED INTERFACE CHECK]; Hugging Face Jobs configuration <https://huggingface.co/docs/hub/jobs-configuration> [Environment variables and Secrets; Volumes; Timeout; Retries].
