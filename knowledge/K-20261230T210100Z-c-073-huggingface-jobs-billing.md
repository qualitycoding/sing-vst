---
id: K-20261230T210100Z-c-073-huggingface-jobs-billing
statement: "Hugging Face Jobs is billed per minute only while Starting or Running. At planning time t4-small/t4-medium/l4x1 cost $0.40/$0.60/$0.80 per hour and provide respectively 15 GB RAM + 50 GB disk, 30 GB + 100 GB, and 30 GB + 400 GB; `hf jobs hardware` reports live price and availability. Zero credit balance stops paid compute when automatic recharge is off."
status: current
supersedes: []
tags: [subject:huggingface-jobs-billing, tech:huggingface-jobs, domain:hosted-gpu, phase:research]
applies_to_version: "2026-12-31"
source: {"url": "research/spikes/hf-jobs-amendment-03/output.txt", "doi": "", "title": "spike hf-jobs-amendment-03", "locator": "SOURCE CHECKS: jobs-pricing and billing", "accessed": "2026-12-31", "tier": 1}
confidence: verified
derived_from: [C-073]
discovered_by: planner
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-30T21:01:00Z
---
Derived mechanically from research/claims.json C-073 (operational, load-bearing: True, independent publishers: 2).
Sources: spike hf-jobs-amendment-03 <research/spikes/hf-jobs-amendment-03/output.txt> [SOURCE CHECKS: jobs-pricing and billing]; Hugging Face Jobs pricing and billing <https://huggingface.co/docs/hub/jobs-pricing> [Pricing; hardware table; manage billing]; Hugging Face billing <https://huggingface.co/docs/hub/billing> [What happens if I run out of credits?].
