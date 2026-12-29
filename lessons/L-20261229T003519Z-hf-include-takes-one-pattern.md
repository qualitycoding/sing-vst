---
id: L-20261229T003519Z-hf-include-takes-one-pattern
title: "hf download --include takes one pattern; a second glob becomes a filename"
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: High
tags: [tech:python, tech:huggingface-hub, kind:cli, phase:training, applies:both]
recorded_by: implementer
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-29T00:35:19Z
---
## Trigger
A script builds `hf download <repo> --include "<pat1>" "<pat2>"` with two space-separated patterns after a single `--include` flag.
## What went wrong
In huggingface_hub 2.2.0 `--include` takes one argument, so `<pat2>` is parsed as a positional FILENAME. A non-empty FILENAMES list makes `hf` ignore `--include` and try to fetch `<pat2>` literally (`pretrained_v2/%2A` -> File not found, rc 1). G-004 RUN 1 failed at notebook cell (5) `dl_pretrained` after hubert_base and rmvpe had already succeeded (single-pattern `--include` worked, masking the bug on the first call).
## Correction
`tools/notebook_cells/c05_assets.py` `dl_pretrained` now runs two separate `hf download` commands, one per `--include` pattern (`pretrained/*` and `pretrained_v2/*`), regenerating both notebooks via `tools/make_notebooks.py` (commits f9d919b..d471573; API-pushed notebook bytes SHA-256-verified against local `make_notebooks.py` output before re-issue).
## Prevention rule
Pass exactly one glob per `--include` flag (use separate `hf download` invocations for multiple globs) and verify every multi-glob download command against the pinned CLI version before committing a notebook; never hand-retype generated notebook JSON to an API — verify byte hashes before pushing dependent pins.
## Detection check
`grep -nE -- '--include "[^"]*" "' tools/notebook_cells/*.py` returns nothing; T-P16/T-P17 and `tools/notebook_dryrun.py` exit 0.
## Evidence
Owner G-004 `failed: 5` report (2026-12-29, `pretrained_v2/%2A` File not found with hf 2.2.0); `hf download --help` (`[FILENAMES]...`, `--include TEXT`) and `hf download ... --include "pretrained_v2/*" --dry-run` (12 files, 1.3G) run with huggingface_hub==2.2.0; remote notebook SHA-256s matched local `make_notebooks.py` output at d471573.
