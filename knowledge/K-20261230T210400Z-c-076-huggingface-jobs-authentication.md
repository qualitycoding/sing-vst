---
id: K-20261230T210400Z-c-076-huggingface-jobs-authentication
statement: "Owner evidence on 2026-12-30: HF CPU smoke Job 6b35614196fdc27e8a61095a downloaded all 24 pinned RVC pretrained files (2.40 GB in 16.5 s). Explicit `hf auth login --token` with the original fine-grained access token showed job.write=True, whereas browser OAuth had produced a credential without Jobs write permission. This does not verify GPU training or duration."
status: current
supersedes: []
tags: [subject:huggingface-jobs-authentication, tech:huggingface-jobs, domain:hosted-gpu, phase:research]
applies_to_version: "huggingface_hub 2.8.0; owner smoke 2026-12-30"
source: {"url": "research/spikes/hf-jobs-amendment-03/output.txt", "doi": "", "title": "spike hf-jobs-amendment-03 (owner-reported smoke/auth evidence)", "locator": "OWNER EVIDENCE ALREADY RECORDED ON impl", "accessed": "2026-12-31", "tier": 1}
confidence: verified
derived_from: [C-076]
discovered_by: planner
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-30T21:04:00Z
---
Derived mechanically from research/claims.json C-076 (operational, load-bearing: True, independent publishers: 1).
Sources: spike hf-jobs-amendment-03 (owner-reported smoke/auth evidence) <research/spikes/hf-jobs-amendment-03/output.txt> [OWNER EVIDENCE ALREADY RECORDED ON impl].
