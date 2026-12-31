---
id: K-20261230T210200Z-c-074-huggingface-storage-buckets
statement: "Hugging Face Storage Buckets are mutable, non-versioned object stores. `hf buckets create NAME --private` and `hf buckets settings NAME --private` control visibility, and `hf buckets sync` retrieves a bucket/prefix; therefore terminal Job status alone does not prove that expected output files survived or were retrieved."
status: current
supersedes: []
tags: [subject:huggingface-storage-buckets, tech:huggingface-jobs, domain:hosted-gpu, phase:research]
applies_to_version: "huggingface_hub 2.8.0"
source: {"url": "research/spikes/hf-jobs-amendment-03/output.txt", "doi": "", "title": "spike hf-jobs-amendment-03", "locator": "SOURCE CHECKS: storage-buckets; CLI buckets sync", "accessed": "2026-12-31", "tier": 1}
confidence: verified
derived_from: [C-074]
discovered_by: planner
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-30T21:02:00Z
---
Derived mechanically from research/claims.json C-074 (software, load-bearing: True, independent publishers: 2).
Sources: spike hf-jobs-amendment-03 <research/spikes/hf-jobs-amendment-03/output.txt> [SOURCE CHECKS: storage-buckets; CLI buckets sync]; Hugging Face Storage Buckets <https://huggingface.co/docs/hub/storage-buckets> [Buckets vs Repositories; Creating a Bucket].
