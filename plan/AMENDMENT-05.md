# AMENDMENT-05 — TIGER inner zip layout and fresh HF Jobs RUN 5 after pre-budget `failed:` (D-047)

Protocol pinned: **v3.6** (D-041). Non-frozen implementation behaviour only; no frozen test, notebook, threshold,
interface, manifest or workflow change and **no re-freeze**. Changed decision record: **D-047** (`plan/DECISIONS.md`).
Changed gate text: `plan/GATES.md` G-004 (D-047 transition sentence beside D-046). Implementer recipe: `HANDOFF.md`
`## Amendments` (AM-05 4-step block; `HANDOFF.src.md` source updated identically).

## Trigger and measured evidence (PK-04 / PK-05)
- Owner submitted formal `failed: 17` on RUN 4 (`t4-small`) with verbatim `budget-job:` lines:
  `budget-job: 6b3790ed8ed4b5948fa32f82 COMPLETED 391 3600` and `budget-job: 6b37985096fdc27e8a66080c ERROR 383 36000`.
- `curl` downloaded the 565,986,049-byte TIGER outer zip and the runner's pinned `DR-02` SHA-256 check passed; the failure
  was purely the assumed inner zip path `pack/Voice Library/TIGER_DS_v102.zip` (`FileNotFoundError`, rc 1, `failed: 17`).
- Measured over HTTP `Range` requests against the release zip's central directory (`output.txt` and runner spike record):
  outer archive has **7** entries all rooted at `TIGER_DS_v102_PACK/`; inner zip entry is
  `TIGER_DS_v102_PACK/Voice Library/TIGER_DS_v102.zip` (stored payload 563,479,943 B); inner zip has **53** entries with
  all `b_pack` inputs (`dsacoustic/tiger_acou.onnx`, `dsvocoder/tgm_hifigan.onnx`, `dsacoustic/phonemes.txt`,
  `dsacoustic/tiger_fresh.emb`) at the exact relative paths extracted into `tiger/`.
- Offline spike `research/spikes/hf-jobs-amendment-05/run.sh` → `output.txt`: old command fails rc ≠ 0 on the real layout,
  fixed command returns rc 0 and produces every required `tiger/...` file; D-045 resume predicates on pre-budget layout
  return `owner: 3` for BOTH `RESUME=False` and `RESUME=True`; clean `run5` with `RESUME=False` passes; timeout formula at
  `0.8835` h ledger total gives `36000`/`32400`.

## Decisions
1. Non-frozen runner path correction (`impl`, already pushed and verified): `setup_tiger` extracts inner zip from
   `pack/TIGER_DS_v102_PACK/Voice Library/TIGER_DS_v102.zip` into `tiger` (`a96ac250`), plus offline regression dry run
   `s12_tiger_pack_nested_layout` (`d423de64`, 12 scenarios 0 failures, 12 runner pytest passed). Pinned TIGER SHA-256
   unchanged; R-130 and `check_resume_and_register` unchanged.
2. Ledger-first closure and archival of the formal `failed:` (already executed per protocol): ledger `run4.1` committed
   first (`64a5e22`, cumulative `hf_jobs = total = 0.8835` h — 0.2334 h for this issue across both Jobs); gate archived to
   `GATE-G-004.run4.1.md` (`d5f65fe`, `k=1` from zero prior `run4.*` archives, pre-`## Response` bytes unchanged, verbatim
   `## Response` starting `failed: 17` → counts as **1** archived `failed:` on RUN 4). Owner was never asked for a second
   response and no `owner-fixed:` label was used.
3. Fresh **RUN 5** on `hf_jobs` (`--flavor t4-small`) after merge and reconciliation on `impl`, under D-047's explicit
   pre-budget unresumable-root override of S-017 1a keep-`RUN`: `RUN=5`, `RESUME=False`, `PRIOR_HF_JOB_HOURS=0.8835`,
   `PRIOR_VOICE_GPU_HOURS=0.0`, `KILLED_HOURS=0.0`, fixed non-RUN params unchanged, fresh 0-of-3 `failed:` / 0-of-2
   `owner-fixed:` counters, `EXPECTED_COMMIT` = new `impl` HEAD after merge/steps 1–3 (also the `report` checkout pin).
   Mandatory `t4-small` canary first; `report` `--run 5` passes only RUN 5 Job IDs. No bucket file in `run3/` or `run4/`
   is deleted; R-130's `owner: 3` stop on missing `out/budget.json` stays intact.

## HANDOFF / merge notes
- Merge `gen` → `impl` via PR (`merge_method: "merge"`, never `main`) only after explicit owner confirmation; `merge-tree`
  locally was clean (zero conflicts) and `.checkpoints/` is unchanged on `gen` for AM-05.
- Cold read pass 18 (`premortem/coldread-pass-18.md`) and pre-mortem round 10 (`premortem/round-10.md`) cover the changed
  items; no new risk IDs introduced; assumption-audit delta recorded inside `premortem/round-10.md` (residual note: no
  change to `ASSUMPTION_AUDIT.md` required because no new assumption ID is added — assumptions A-011/A-015/C-075/DR-02
  unchanged).

## Verification on `gen`
`tools/check_schema.py` → `all entries valid`. Frozen manifest untouched on `gen` (93/93 unchanged). T-P22 baseline on
`gen` unchanged (AM-05 adds no impl-owned test references to `plan/` code lists beyond existing runner test IDs; pre-existing
R-131 baseline note from AM-04 coldread H2 still applies and post-merge `impl` T-P22 must pass `missing == []`).
