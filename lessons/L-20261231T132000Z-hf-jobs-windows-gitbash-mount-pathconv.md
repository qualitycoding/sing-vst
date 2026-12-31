---
id: L-20261231T132000Z-hf-jobs-windows-gitbash-mount-pathconv
title: "Windows Git Bash (MSYS) rewrites hf jobs -v mount specs into semicolon Windows path lists; export MSYS_NO_PATHCONV=1"
status: active
supersedes: []
recurrence_of: null
occurrences: 1
severity: Medium
tags: [tech:huggingface-jobs, tech:windows, kind:cli, kind:process, phase:training, applies:both]
recorded_by: implementer
run: gen-20261004T095012Z-singing-voice-vst-pitch-lyrics
recorded_at: 2026-12-31T13:20:00Z
---
## Trigger
Launching an HF Job (`hf jobs run` or `python -m huggingface_hub.cli.hf jobs run`) with `-v ./recordings:/input:ro` from Git Bash (MSYS/UCRT64, e.g. `Admin@Music-Man UCRT64 /d/singvst-hf`) on Windows against native Windows Python / huggingface_hub CLI. Also applies to giving the owner macOS/Linux-only shell snippets (`python3`, `.venv/bin/python`) for commands they must run locally on Windows.
## What went wrong
Git Bash's MSYS runtime converts POSIX-looking arguments before passing them to native Windows executables: `-v ./recordings:/input:ro` arrived as `./recordings` -> `.\recordings` plus `:/input:ro` treated as a PATH-style separator list (`C:\Program Files\Git\input`), producing `Error: Missing mount path in volume spec '.\recordings;C:\Program Files\Git\input;ro'. Expected 'LOCAL_DIR:/MOUNT_PATH[:ro|:rw]'`. The failure is purely client-side argument conversion — no Job is created and no GPU time is billed, so it must not be reported as a gate `failed:` Job attempt or omitted from anything (there is no Job ID). Two adjacent traps in owner-facing instructions on Windows: `python3` is often absent (Windows installs `python`), and Python virtual environments on Windows place the interpreter at `.venv/Scripts/python.exe` (or `.venv/Scripts/python`), not `.venv/bin/python`. Remote container commands inside `bash -lc '...'` (`/input`, `/output`, `/work`, `python3` inside the Linux image) are unaffected and must NOT be rewritten to Windows paths.
## Correction
In Git Bash set and export `MSYS_NO_PATHCONV=1` in the same terminal before every `hf jobs run` (`export MSYS_NO_PATHCONV=1`), or prefix each launch with `MSYS_NO_PATHCONV=1` inline (`MSYS_NO_PATHCONV=1 python -m huggingface_hub.cli.hf jobs run ...`). Keep `-v ./recordings:/input:ro` in its canonical Linux form so the CLI receives `LOCAL_DIR:/MOUNT_PATH[:ro|:rw]` verbatim. Alternatively launch from Windows PowerShell (`$env:JOB_TIMEOUT_SECONDS="3600"` etc., backtick `` ` `` or single-line continuation) where MSYS conversion does not run. For local owner-side Python snippets on Windows Git Bash use `python` (not `python3`) and `.venv-report/Scripts/python.exe` (pip via `.venv-report/Scripts/python.exe -m pip`), noting `.venv/bin/python`/`python3` only as the macOS/Linux variant. `hf_jobs_runner.py report` itself is pure stdlib + `huggingface_hub` API calls and runs unchanged on native Windows Python; keep its ledger-relative cwd (`sing-vst-report` repo root).
## Prevention rule
Whenever owner instructions are executed on Windows, first check whether the shell is Git Bash/MSYS (`UCRT64`/`MINGW64` prompt) or PowerShell, and state which. Export `MSYS_NO_PATHCONV=1` for any command carrying `-v LOCAL:/MOUNT` or other POSIX-path arguments to a native Windows binary; never MSYS-rewrite container-internal paths or the `bash -lc` script; write local owner commands with Windows-compatible interpreter/venv paths (`python`, `Scripts/python.exe`) or explicitly dual-platform alternatives.
## Detection check
`python tools/check_schema.py` exits `all entries valid`; the open `GATE-G-004.md` exports `MSYS_NO_PATHCONV=1` in its launch-shell export block while keeping the D-045 `hf jobs run` command lines verbatim; local `report` invocations in the gate use `.venv-report/Scripts/python.exe`; `tools/` runner diff for this change is empty so `EXPECTED_COMMIT` stays valid.
## Evidence
Owner terminal output on 2026-12-31 from `Admin@Music-Man UCRT64 /d/singvst-hf`: `python -m huggingface_hub.cli.hf jobs run ... -v ./recordings:/input:ro ...` failed locally with `Error: Missing mount path in volume spec '.\recordings;C:\Program Files\Git\input;ro'. Expected 'LOCAL_DIR:/MOUNT_PATH[:ro|:rw]'`; directory listing showed `hf-job.env` and `recordings/` correctly in place.
