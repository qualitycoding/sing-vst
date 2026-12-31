---
id: L-20261230T211000Z-free-hosted-gpu-premise-no-longer-covers-owner-route
title: The free-hosted-GPU premise no longer covers the owner's training route
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: Medium
tags: [domain:hosted-gpu, phase:planning, kind:wrong-assumption]
recorded_by: planner
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-30T21:10:00Z
---
## Trigger
A plan treats Colab with Kaggle fallback as the only training route after the owner has reported platform-specific blocks,
or treats a successful CPU-only provider smoke test as proof of GPU training.
## What went wrong
A-009's free-Colab/Kaggle-only premise no longer described the feasible forward route for S-017. Colab was closed by its
terms restriction and Kaggle repeatedly stopped the consented RVC workload. HF Jobs offered a different provider, but only
a CPU asset-download smoke test had run when Amendment 03 was planned.
## Correction
Keep S-000…S-016 unchanged and amend only S-017 onward: allow an owner-directed `hf_jobs` switch with paid, separately
accounted Starting + Running time, private buckets, explicit consent and a GPU canary. Do not retry or disguise the blocked
Kaggle workload, and do not claim that CPU smoke evidence verifies CUDA or full training.
## Prevention rule
Before adding a training provider, verify its exact command/authentication/storage/billing interfaces from primary sources,
state the limits of existing evidence, and gate the first full run on a billed resource/toolchain canary.
## Detection check
D-045 names the pinned image, private mounts, remaining-budget timeout, canary and UNVERIFIED GPU items; G-004 offers
`hf_jobs` only through an explicit owner switch and preserves the departing platform's hours.
## Evidence
C-072…C-076 and research/spikes/hf-jobs-amendment-03/output.txt; owner CPU smoke Job
6b35614196fdc27e8a61095a (24 RVC files, 2.40 GB in 16.5 s). No token or private recording is included.
