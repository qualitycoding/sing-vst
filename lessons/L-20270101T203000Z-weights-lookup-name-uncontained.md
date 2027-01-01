---
id: L-20270101T203000Z-weights-lookup-name-uncontained
title: Checkpoint lookup joined experiment name into weights path without a bare-name check
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: Medium
tags: [tech:python, domain:security, subject:path-traversal, phase:implementation, kind:missing-validation]
recorded_by: implementer
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2027-01-01T20:30:00Z
---
## Trigger
S-ADVERSARIAL boundary probing of the Python toolkit passed `exp_name='../escape'` to `latest_weights(rvc_root, exp_name)`
after S-014 had been considered complete by the contract tests.
## What went wrong
`latest_weights` built `weights / f"{exp_name}.pth"` and globbed with `exp_name` interpolated without first checking that
`exp_name` is a bare filename, so `'../escape'` resolved outside `assets/weights`. The frozen T-P24/T-P27 tests only use
ordinary experiment names, so the traversal survived until adversarial review.
## Correction
Added a containment guard before path construction: reject empty names, `Path(exp_name).name != exp_name`, `.`/`..` and
backslashes with `ValueError` (`python/singvst_train/rvc_files.py:67-68`, commits `0949edf` and byte-clean `6816a0a`).
Re-ran `python_probes.py` to confirm `ValueError` on `'../escape'` and unchanged highest-epoch selection, and verified
T-P24 and T-P27 pass with docstrings unchanged.
## Prevention rule
Any helper turning a caller-supplied identifier into a path component under a trusted root must validate bare-name
containment before joining or globbing, and needs an explicit negative traversal test — happy-path contract tests will
not cover traversal strings.
## Detection check
Proposed frozen regression test `latest_weights(tmp_path, "../escape")` raising `ValueError` (plus backslash and `..`
variants) is listed in `reviews/MUTATION.md` `"tests to add"` for the D-042 planning amendment; coverage.py reports line
68 as the one uncovered statement of `rvc_files.py` until that test exists.
