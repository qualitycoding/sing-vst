# Cold read pass 18 — Amendment 05 changed items only (D-047, AM-05)

Scope: `plan/AMENDMENT-05.md`, D-047 in `plan/DECISIONS.md`, G-004 addition in `plan/GATES.md`, AM-05 recipe in
`HANDOFF.src.md`/`HANDOFF.md`. Independent re-read against `plan/DECISIONS.md` D-045/D-046, `plan/PLAN.src.md` S-017 1a/3
and `tools/hf_jobs_runner.py` (`check_resume_and_register`, `run_pipeline`, `setup_tiger`) on `impl`.

- **H1 (resolved in text) — S-017 1a keep-`RUN` vs D-047 fresh RUN 5.** A reader applying only S-017 1a would re-issue
  `RUN=4`, which is guaranteed to stop at `check_resume_and_register` with `owner: 3` for either `RESUME` value. Resolved
  by stating the narrow override explicitly in D-047, `GATES.md` and HANDOFF step 4: applies only after a formal archived
  `failed:` whose root lacks `out/budget.json` (or is otherwise confirmed unresumable on both `RESUME` settings via
  `owner: 3`). R-130 guard code itself is untouched.
- **H2 (resolved in text) — `report` checkout pin and `prior_ids` vs Job pin.** In the AM-04 RUN 4 gate the `report` checkout
  pin equalled `EXPECTED_COMMIT` (`da968010`). For RUN 5 the post-step-3 `EXPECTED_COMMIT` contains BOTH the fixed runner
  (`a96ac250`) and ledger `run4.1` (`64a5e22`), so pinning `report` checkout to that same `EXPECTED_COMMIT` satisfies both
  requirements at once: Job checkout has the fixed unzip path and `prior_ids` excludes `run4.1`'s two Job IDs. HANDOFF step 4
  also lists both `run4.1` Job IDs explicitly as forbidden arguments to RUN 5 `report`, backed by the `singvst_run=5` label
  filter (`cmd_report` lines 1404–1417).
- **H3 (resolved in text) — Shell `RUN` export vs `hf-job.env` `RUN` mismatch on labels.** The launch command builds label
  `singvst_run=${RUN}` from the shell variable while `RUN` inside the Job comes from `--env-file ./hf-job.env`. If the owner
  updates only `hf-job.env` to `RUN=5` but leaves `export RUN="4"` in the shell, labels say `singvst_run=4` while the runner
  writes `run5` state and `report --run 5` (`list_jobs` on `singvst_run=5`) finds no Jobs or mismatched labels (`owner: 80`).
  HANDOFF step 4 now explicitly requires `export RUN="5"` in shell AND `RUN=5` in `hf-job.env` (the RUN 5 gate's section 1
  export block and copy-paste instructions must state this together).
- **H4 (verified non-blocker) — Shared `voicebank/` partial unpack and `dsconfig.yaml` depth.** `/output/voicebank` is shared
  across RUNs and is NOT checked by `check_resume_and_register` (which checks `self.run_dir` = `/output/run5` and
  `run5/jobs/`). After `run4.1`, `voicebank/pack/TIGER_DS_v102_PACK/` partially exists and `voicebank/tiger/` does not hold
  `tiger_acou.onnx`, so `setup_tiger` runs and `python -m zipfile -e` overwrites `pack/` files from the fixed outer zip.
  Verified via HTTP Range central-directory read that outer zip has a fixed 7-entry list (no stale differently-named inner
  members possible) and inner zip supplies every `b_pack` path. `depth_from_dsconfig` checks
  `tiger/dsacoustic/dsconfig.yaml`; `dsconfig.yaml` sits at inner root so the helper's explicit `except OSError: return 0.4`
  default applies (bounded ≤0.4, same fallback path already in code — no scope change).
- **H5 (verified) — Pre-existing `gen` T-P22 baseline.** AM-05 `GATES.md`/`DECISIONS.md` additions cite no new non-existent
  test IDs; the pre-existing `gen` missing impl-owned references documented in coldread H2/R-131 are unchanged on `gen` and
  must pass `missing == []` on `impl` after merge (HANDOFF step 2 checks T-P22 on `impl`).

Result: no unresolved cold-read findings on the AM-05 changed items; H1–H3 wording fixes are included in the published text.
