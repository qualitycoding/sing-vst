---
id: L-20270101T203500Z-inline-paste-docstring-drift
title: Inline retyping of a reviewed file changed two docstring literals and slipped past a size-only glance
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: Low
tags: [tech:git, domain:workflow, subject:frozen-hashes, phase:implementation, kind:process-error]
recorded_by: implementer
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2027-01-01T20:35:00Z
---
## Trigger
Pushing the `latest_weights` guard edit via `create_or_update_file` on commit `0949edf`, with the file body retyped into
the tool JSON payload instead of transferring exact local bytes.
## What went wrong
Two docstring literals silently drifted: `` ``\\n`` `` became `` ``\n`` `` (one backslash lost) and `f0D<sr_tag>.pth` became
`f0D{sr_tag}.pth`. Remote size changed from 4816 to 4815 bytes and T-P27's docstring hash would have failed despite the
functional change being correct. Caught by fetching `origin` and diffing the remote blob against the local file.
## Correction
Re-pushed exact content (`6816a0a`) restoring ``\\n`` and `<sr_tag>`, then in a separate sequential shell turn fetched
`origin` and verified sha256 (`8e421e938e5d6fc873d6ae6dd453e6a83a6d6e49b3225acc6c763c48c46d7660`) and `diff` IDENTICAL
before running T-P24/T-P27/T-P22/T-P23 (`4 passed`).
## Prevention rule
Never retype files containing backslashes or docstring markup into push payloads from memory; after every remote write,
fetch and compare cryptographic digest of remote bytes to the exact local file, and run frozen hash tests before
declaring the edit complete.
## Detection check
`git show origin/<branch>:python/singvst_train/rvc_files.py | sha256sum` equals local sha256 and `pytest -k P27` passes;
same remote-hash verification applied to every subsequent multi-file push.
