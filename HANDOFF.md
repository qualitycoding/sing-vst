# HANDOFF — sing-vst implementation

## Purpose
Build **sing-vst**: a VST3/Standalone instrument (Windows x64, Linux x64) that sings typed or MIDI-imported lyrics on MIDI
notes in a voice trained from the owner's recordings. A DiffSinger guide renders pitch + lyrics; an RVC v2 model trained on
an owner-selected hosted GPU converts the timbre (D-020). Plus the CLI `singvst-render`, the Python toolkit `singvst_train`,
the Colab/Kaggle notebooks and the standalone HF Jobs runner (D-045).

**Active profiles:** `software`, `computational` (plan/PROFILE.md). `software.deploys = false`.
**Protocol:** planning protocol **v3.6** (external repository qualitycoding/skills, commit `b361dab`, D-041; the plan was
written under v3.3, `9636a79`, D-034, and brought to v3.6 by `plan/AMENDMENT-01.md`, `plan/AMENDMENT-02.md`,
`plan/AMENDMENT-03.md` and `plan/AMENDMENT-04.md`); every
section the implementer needs is copied verbatim in `plan/PROTOCOL_EXCERPTS.md`.

## Reading order
1. This file. 2. `plan/PLAN.md` (steps). 3. `plan/DECISIONS.md` (interfaces, behaviour, decision rules DR-01…DR-14).
4. `plan/GATES.md`. 5. `plan/ASSUMPTIONS.md` (A-001…A-016, success criteria SC-1…SC-10). 6. `plan/ENVIRONMENT.md`.
7. `plan/TRACEABILITY.md`. 8. `research/PRIOR_KNOWLEDGE.md` (prevention-rule checklist — follow every rule whose `Applies to` is `both`).
9. `premortem/RISK_REGISTER.md`. Background: `research/claims.json`, `research/QUESTIONS.md`, `research/rounds/`.

## Sandbox rules
Environment exactly as `plan/ENVIRONMENT.md` (verified setup commands). Interpreters: `python3.12` for `tools/`,
`../venv-lock/bin/python` for tests and the toolkit; never bare `python3` (PK-55). Long builds: `setsid nohup <cmd> > <log> 2>&1 < /dev/null &`, then poll (PK-18). The shell
may be dash: wrap brace expansion, arrays and `[[ ]]` in `bash -c` (PK-19). Resolve a script's own directory before any `cd`
(PK-57).

## Running the frozen suites
```bash
cmake --build ../build-core --parallel 2 && ctest --test-dir ../build-core --output-on-failure            # T-001…T-052, T-063…T-071
cmake --build ../build-full --parallel 2 --target singvst_plugin_tests && (cd ../build-full/tests/cpp && xvfb-run -a ./singvst_plugin_tests)  # T-053…T-058
export SINGVST_RENDER_BIN=$PWD/../build-core/cli/singvst-render                               # after S-010
../venv-lock/bin/python -I -m pytest -q -m "not torch and not voice and not network"         # T-P01…T-P27, T-060…T-062
```
T-059 (pluginval) and T-P19 (`torch`) run in CI (`.github/workflows/ci.yml`); T-P20 (`voice`) runs in the owner's notebook
or the standalone HF Jobs runner at S-017. Read CI results through the REST API (jobs, steps, check-run annotations), never
the log host (D-018, PK-14).

## Verifying the freeze
`sha256sum -c tests/FROZEN_MANIFEST.sha256` must print OK for every line (also T-060 and the CI `repo` job).

## Immutability
Frozen files (everything listed in `tests/FROZEN_MANIFEST.sha256`: tests, fixtures, public headers, `eval/thresholds.json`,
`eval/PROCEDURE.md`, `eval/phrases/*`, `tests/python/interfaces.json`) are never modified, skipped, marked expected-failure or weakened. Python
signatures and docstrings never change (T-P27). If a frozen test is wrong: write `TEST_CHALLENGE.md` (item ID, evidence,
proposed fix) and halt (2E.4, DR-04, PK-24). Never regenerate the manifest.

## Steps at a glance
| Step | What | Tests | Gate |
|---|---|---|---|
| S-000 | Environment & access verification | none | none |
| S-001 | CI baseline on both platforms | T-059 (stub); the Q-E7 (research/QUESTIONS.md E3.4) re-check result as a note in the EXECUTION_LOG.md row (no other file changes) | none |
| S-002 | Lyrics, pronunciation and alignment | T-001…T-018 | none |
| S-003 | Timing, pitch, gain and noise | T-019…T-027 | none |
| S-004 | Voice package and SHA-256 | T-028…T-031, T-063 | none |
| S-005 | Playback, phrase hash, capture and plugin state | T-032…T-038 | none |
| S-006 | Standard MIDI File import | T-064…T-066, T-069 | none |
| S-007 | Resampler and runtime loading | T-039…T-041 | none |
| S-008 | Guide and converter engines | T-042…T-047; the external-data check output (D-012) | none |
| S-009 | Render pipeline and background renderer | T-048…T-052, T-067, T-068, T-070, T-071 | none |
| S-010 | CLI `singvst-render` | T-P18 | none |
| S-011 | Plugin processor and editor | T-053…T-058, T-059 | none |
| S-012 | Python toolkit core | T-P01…T-P15 (T-P13 including its binary part `test_P13b_…`), T-P25 | none |
| S-013 | RVC → ONNX export | T-P19 (both functions, incl. the content-encoder part `test_P19b_…`) | none |
| S-014 | RVC training files | T-P24 | none |
| S-015 | Evaluation procedure | T-P26 | G-005 |
| S-016 | Training notebooks | T-P16, T-P17; `tools/notebook_dryrun.py` output in EXECUTION_LOG.md | G-005 must be answered before this step starts. |
| S-REVIEW | Traditional code review | none (report) | none |
| S-ADVERSARIAL | Adversarial review | none (report and probe outputs) | none |
| S-MUTATE | Mutation testing of the Python toolkit | none (report) | none |
| S-017 | Owner's training run and evaluation | T-P20 (run by the owner); G-001 record | G-004, then G-001 |
| S-018 | Documentation and notices | T-P23 | none |
| S-019 | Final verification and pull request | all tests | none (merging is the owner's action, G-002) |
| S-RETRO | Retrospective | none | none |
| S-KNOW | Lessons and knowledge push | none | G-003 |

The plan begins with **S-000** and ends with the closing steps **S-RETRO** and **S-KNOW**. A step may start as soon as every
step in its `Depends on` has passed, and steps run one at a time in **plan order** — the order of the step headings in
`plan/PLAN.md`, which is ID order for S-000…S-019 with S-REVIEW, S-ADVERSARIAL and S-MUTATE after S-016 (D-042) — (they share one branch and checkpoint). While
halted at a gate, continue any later step that does not depend on that gate's outcome, in plan order — never an external or
irreversible action.

## Human gates
G-001 result (after S-017) · G-002 any external/irreversible action (none scheduled; merging the PR is the owner's) · G-003
lessons/knowledge push (S-KNOW) · G-004 the owner's hosted-GPU training run (S-017) · G-005 guide voicebank (before S-016).
Details, evidence bundles, allowed responses and how a gate is announced and answered: `plan/GATES.md` (the gate file is
saved, the turn ends with a message naming the gate, and the owner's answer is copied verbatim into the file).

## Tiers
Each step names a model tier (Haiku < Sonnet < Opus < Fable; Fable is the Mythos tier of protocol 0.2). Your own tier is the
model your session reports. Run the step yourself when you are at or above that tier, or delegate it to a subagent of that
tier when your environment offers subagents (plan/PROTOCOL_EXCERPTS.md, Global Rule 5). If neither is possible, run it
yourself and record the substitution: `python3.12 tools/checkpoint.py --append 'tier_substitutions={"step": "S-###",
"wanted": "<tier>", "used": "<model>"}'` plus a DEVIATIONS.md row.
S-RETRO's "fresh Opus agent" means a subagent that has not seen the run; without subagents, write the retrospective from the
digest alone and say so in RETROSPECTIVE.md.

## Git rules
Every command that writes into the repository ends with `bash tools/save.sh "<msg>" <paths>` — commit, push and checkpoint
in one call (PK-52); stage only the named paths (PK-08). After a push by any non-git mechanism, fetch and reset to the remote
tip; never rewrite published history (PK-49). The last call of every turn is `bash tools/turn_end_check.sh` (clean, pushed,
no tokens in the repository or git config).

## Logs
`EXECUTION_LOG.md` — one row per step attempt:
`| UTC time | Step | Attempt | Result (pass/fail/blocked) | Commit before this row | Note |` (the commit is HEAD before the
save that adds the row). `DEVIATIONS.md` — `| UTC time | Step | Plan says | Done instead | Why (rule applied) |`.

## Files created on demand
`BLOCKED.md` (on a halt), `TEST_CHALLENGE.md` (on a frozen-test challenge), `GATE-<id>.md` (at a gate), `RETROSPECTIVE.md`
(S-RETRO) — all at the repository root. They do not exist until their event happens.

## Amendments (planning changes during implementation)
The implementer never edits frozen files, `eval/thresholds.json`, `tests/python/interfaces.json` or the manifest, and never
runs `tools/freeze.py` or `tools/gen/interfaces.py`. When a gate response or a test challenge needs a planning change
(G-001 `proceed-with-thresholds`, G-001 `raise-budget-to` (offered only on the budget-exhausted GATE-G-001.md), G-005 `use-voicebank`, TEST_CHALLENGE.md), the implementer halts and says so; the owner
starts a planning session that runs the amendment of plan/PROTOCOL_EXCERPTS.md §2E.4 (re-research, re-freeze with
`tools/freeze.py`, cold read and pre-mortem on the changed items) and pushes to the generation branch; the implementer then
merges the generation branch into the impl branch and resumes. After `proceed-with-thresholds` it resumes at S-017 action
5. After `raise-budget-to: <total hours>` (the amendment sets A-015 and D-035's `BUDGET_HOURS` to that total; G-001's retrain
bound is `BUDGET_HOURS` − 1) it sets `BUDGET_HOURS` in cell (3) of both notebooks and in the non-frozen HF Jobs runner,
re-runs `../venv-lock/bin/python -I tools/notebook_dryrun.py` and `python3.12 tools/hf_jobs_runner_dryrun.py` (both exit 0),
Saves, and re-issues GATE-G-004.md for the **same** `RUN` (its experiment resumes from its checkpoints) with
`EXPECTED_COMMIT` = the new head, `PRIOR_VOICE_GPU_HOURS` and, on HF Jobs, `PRIOR_HF_JOB_HOURS` from the voice ledger,
and a fresh remaining-budget timeout (S-017 action 1a, D-045).

After a runner/toolchain amendment (`plan/AMENDMENT-04.md`, D-046 — owner chose `replan for option B` on 2026-12-31):
1. Merge `gen` into `impl` (merge to `main` is still forbidden; `.checkpoints/` is unchanged on `gen` for this amendment so
   the merge is conflict-free and `impl` checkpoints stay intact). Do not switch or answer the live gate before merging.
2. On `impl`, in non-frozen `tools/hf_jobs_runner.py` only, add `"curl"` to `check_toolchain_and_gpu`'s `tools` list and
   `("curl", "--version")` to the canary `tool_versions` loop; update `tools/hf_jobs_runner_dryrun.py` mocks/expectations
   and add a check that missing `curl` yields `owner: 4` before `setup_tiger`. Never touch notebooks, frozen files/tests,
   `eval/thresholds.json`, `tests/python/interfaces.json`, `tests/FROZEN_MANIFEST.sha256`, `tools/freeze.py`,
   `tools/gen/interfaces.py` or `.github/workflows/`. Run `hf_jobs_runner_dryrun.py` (exit 0, 0 failures), T-P16/T-P17,
   `tools/notebook_dryrun.py`, T-P22, `tools/check_schema.py`, `tools/check_postconditions.py` and
   `sha256sum -c tests/FROZEN_MANIFEST.sha256`.
3. Ledger first: call `C.set_hf_issue_record` for issue `run3.5` with Jobs (oldest first)
   `6b3684708ed4b5948fa10f5d COMPLETED 316 3600` (billed_hours `0.1`) and
   `6b3686c58ed4b5948fa11270 ERROR 230 36000` (billed_hours `0.0667`), assert ledger `hf_jobs == total == 0.6501`, commit
   and push. Then compute `k` from existing `GATE-G-004.run3.*.md` (5), archive the old gate to `GATE-G-004.run3.5.md`
   byte-identical before `## Response` with the exact `amendment-superseded: D-046 …` + two `budget-job:` line body in
   D-046 §2, and commit/push with `DEVIATIONS.md` (log the amendment merge and `curl` wrapper/tooling reconciliation).
4. Re-issue `GATE-G-004.md` as a **fresh RUN 4 on `hf_jobs`**: `RUN=4`, `RESUME=False`, `PLATFORM_EXPECTED=hf_jobs`,
   `PRIOR_HF_JOB_HOURS` = ledger `hf_jobs` (`0.6501`), `PRIOR_VOICE_GPU_HOURS = ledger total − ledger hf_jobs` (`0.0`),
   `KILLED_HOURS=0.0`, fixed `VOICE`/`DEREVERB=False`/`EPOCHS=200`/`SPEAKER_ID=0`/`GUIDE=tiger`, fresh `0-of-3` `failed:`
   and fresh `0-of-2` `owner-fixed:` counters, `EXPECTED_COMMIT` = current `impl` HEAD (after steps 2–3), and `--flavor
   t4-small` on **both** canary and full run. Wrapper apt group now checks/installs `git ca-certificates ffmpeg curl`
   (if any of `git`/`ffmpeg`/`curl` missing) and asserts all three exist before `exec` (exact payload in D-046/AM-04).
   Mandatory new RUN 4 `t4-small` canary first (`JOB_TIMEOUT_SECONDS=3600`/`SELF_STOP_SECONDS=1800` in `hf-job.env` last
   two lines AND shell exports; `MSYS_NO_PATHCONV=1`, labels `singvst_run=4`), `canary.json` `passed:true` and `tools.curl`
   verified before full `run` (full timeouts `36000`/`32400` after `0.6501` + canary refresh). `report` for RUN 4 uses
   `--run 4` and passes only Jobs launched for RUN 4 (checkout at least the `run3.5` ledger commit). Do not send or archive
   a formal `failed:`/`owner-fixed:` response for superseded RUN 3 gate.


After the TIGER inner-zip / pre-budget `failed:` amendment (`plan/AMENDMENT-05.md`, D-047 — following the owner's formal
`failed: 17` response on RUN 4 with Jobs `6b3790ed8ed4b5948fa32f82` and `6b37985096fdc27e8a66080c`):
1. Merge `gen` into `impl` via PR merge (`merge_method: "merge"`, `base` = `impl` branch, `head` = `gen` branch — never `main`),
   with explicit owner confirmation first. `merge-tree` is clean (`.checkpoints/` unchanged on `gen`, `gen` has no
   `GATE-G-004.md`, and the `setup_tiger` runner/dryrun fix is already on `impl` in `a96ac250` and `d423de64`).
2. On `impl`, verify the merged tree contains the `setup_tiger` inner path
   `pack/TIGER_DS_v102_PACK/Voice Library/TIGER_DS_v102.zip` in `tools/hf_jobs_runner.py` and `s12_tiger_pack_nested_layout`
   in `tools/hf_jobs_runner_dryrun.py`. Do not modify `check_resume_and_register`, R-130 guards, notebooks, frozen files,
   `eval/thresholds.json`, `tests/python/interfaces.json`, `tests/FROZEN_MANIFEST.sha256` or `.github/workflows/`. Run
   `python3 tools/hf_jobs_runner_dryrun.py` (12 scenarios, 0 failures), `python3 -m pytest -q tools/test_hf_jobs_runner.py`,
   T-P16/T-P17 (`tests/python/test_notebooks.py`), T-P22 (`tests/python/test_repo.py -k P22`, `missing == []`),
   `tools/notebook_dryrun.py`, `tools/check_schema.py`, `tools/check_postconditions.py` and
   `sha256sum -c tests/FROZEN_MANIFEST.sha256` (93 OK).
3. Ledger and gate archive for `run4.1` are ALREADY committed on `impl` and must NOT be re-applied (`ledger.json` issue
   `run4.1` commit `64a5e22`, `hf_jobs = total = 0.8835`; `GATE-G-004.run4.1.md` commit `d5f65fe` — verify both exist and
   totals still replay to `0.8835` via `C.replay_ledger`). Log the AM-05 merge and step verification in `DEVIATIONS.md` (and
   append an `EXECUTION_LOG.md` line per step attempt if writing log entries for this step) and commit/push on `impl`.
4. Overwrite `GATE-G-004.md` with a **fresh RUN 5 on `hf_jobs`**: `RUN=5` (both in 17-line `hf-job.env` and shell
   `export RUN="5"` and `singvst_run=${RUN}` label), `RESUME=False`, `PLATFORM_EXPECTED=hf_jobs`, `PRIOR_HF_JOB_HOURS` = live
   ledger `hf_jobs` (`0.8835`), `PRIOR_VOICE_GPU_HOURS` = ledger `total` − ledger `hf_jobs` (`0.0`), `KILLED_HOURS=0.0`,
   `VOICE=myvoice`/`DEREVERB=False`/`EPOCHS=200`/`SPEAKER_ID=0`/`GUIDE=tiger`/`PRUNE=`, fresh `0-of-3` `failed:` and fresh
   `0-of-2` `owner-fixed:` counters (counted from `GATE-G-004.run5.*.md`, none exist), `EXPECTED_COMMIT` = current `impl`
   HEAD after steps 1–3 (40-hex `git rev-parse HEAD` of pushed `origin/impl` — contains `a96ac250` runner fix and `run4.1`
   ledger), `--flavor t4-small` on BOTH canary and full run with the unchanged `curl`-hardened wrapper. Mandatory fresh RUN 5
   `t4-small` canary first (`3600`/`1800` in `hf-job.env` last two lines AND shell exports, `MSYS_NO_PATHCONV=1`,
   `singvst_run=5` labels), `canary.json` `passed:true` and `tools.curl` verified before full `run`; canary-only
   `report --job-id <CANARY_ID> --voice myvoice --run 5` run BEFORE full launch; full timeouts refreshed from
   `0.8835` + canary `units/10000.0` (`36000`/`32400` normally) in both `hf-job.env` and exports. Section 7 `report`
   checkout pin = the same new `EXPECTED_COMMIT` (contains `run4.1` ledger so all eight ledgered HF Job IDs — the six RUN 3
   IDs and `6b3790ed8ed4b5948fa32f82` plus `6b37985096fdc27e8a66080c` — are in `prior_ids` and must NEVER be passed to
   RUN 5 `report`; pass only RUN 5 Job IDs from the `singvst_run=5` label set). Paths use `upload-run5.tar` / `out-run5.tar`
   and `run5/...`; `## Response` starts with the standard awaiting line. Run final checks and `bash tools/turn_end_check.sh`
   LAST on clean `impl` (HEAD == origin). Never send or archive a response to the old `run4.1` gate.

## Halt / deviation protocol
- Work on `impl-gen-20261004T095012Z-singing-voice-vst-pitch-lyrics`. Every command that writes into the repository ends with
  `bash tools/save.sh "<msg>" <paths>` (commit, push and checkpoint in one call; PK-52). The last call of every turn is
  `bash tools/turn_end_check.sh` (clean, pushed, no tokens).
- `EXECUTION_LOG.md`: one line per step attempt — UTC time, step ID, attempt, `pass|fail|blocked`, commit, note.
- `DEVIATIONS.md`: open it at the first departure from the plan; log every default-rule choice with its rationale.
- `BLOCKED.md`: write it and halt when a decision rule says so, when the default rule touches frozen tests, security, data
  integrity, a public interface, research integrity, licences or consent, or after three failed attempts on one test.
- Default rule: choose the most reversible option that does not expand scope, log it in DEVIATIONS.md, and continue.

## Resume (zero-context, protocol v3.6 1.2.3)
**Before anything else:** read the first line of `plan/PLAN.md`. If it says `BLOCKED — HUMAN DECISION REQUIRED`, do not
start or continue any step; premortem/RESIDUAL.md names the owner's decision, which a planning session records as the next decision in plan/DECISIONS.md
before the status becomes `READY`.
Every session begins with the S-000 preamble (recreate missing out-of-tree artefacts, including `.git/singvst-trailers`,
before the first save — `tools/save.sh` refuses to commit without trailers). `*.src.md` files are generator inputs
(`tools/gen/`); do not read or edit them. No step edits `.github/workflows/`; a change there is a planning amendment
(pushing it also needs the credential's workflow permission).
This procedure applies once S-000 has set `phase` to `impl`. A first implementation session (state.json `phase` is not
`impl`) starts at S-000 and ignores the planner's `active_step_id` and `in_flight_operation`.
1. Read `.checkpoints/state.json` (or the highest `.checkpoints/snapshots/*-seq-<N>.json`). 2. Verify every artifact hash;
re-run the generating step of any mismatch. 3. Rehydrate `active_variables` and `execution_context`. 4. If
`in_flight_operation` is not null, reconcile its side effects (git log, CI run, files) before repeating anything. 5. Continue
from `active_step_id` / `step_pointer.sub_action`. Checkpoints: `python3.12 tools/checkpoint.py --active-step S-### --objective
… --pointer '{…}' --scratchpad …` before every high-latency action (build, CI wait, gate) and via every save.

## Working rules (from the prevention checklist; follow every rule marked `both` in research/PRIOR_KNOWLEDGE.md)
After a scripted edit, check the result in the same command (PK-10). If a tool result is empty or says NOT RUN, re-run it
before writing about it (PK-11). Every number in a report or log is produced by a command (PK-05). Every behaviour claim
cites a test, a spike or a source opened in this run, or says UNVERIFIED (PK-04); nothing is said about how the voice sounds
without the G-001 listening record (PK-46). After a push by any non-git mechanism, fetch and reset to the remote tip (PK-49).

## Integrity (Rule 9, verbatim)
9. **Integrity** `[All]`: No step may fabricate, cherry-pick without disclosure, or manually alter data, test results, benchmarks, or figures. In addition:
   * `[computational, publication]` Every reported number is generated from committed results, not transcribed by hand.
   * `[publication]` Generative-AI images are never used as data figures. AI assistance is disclosed according to the venue's policy, as recorded in `plan/ASSUMPTIONS.md`.

## Push cadence and honest verification (Rules 6 and 14, verbatim)
6. **Everything Is Committed** `[All]`: No finding, decision, proof, figure spec, or artifact exists unless it is committed to the generation branch.
    * **Push cadence** `[All]`, on **every** platform (stable and ephemeral): after every successful chunk — a plan step turning green, a frozen-test amendment round closed, a review or gate record committed — immediately push the working branch to the remote, then verify with `ls-remote` that the remote matches local HEAD. Retry transient failures with backoff (on flaky networks prefer HTTP/1.1 with a raised `http.postBuffer`); report any remote/local mismatch instead of assuming the push landed. On ephemeral platforms this is the primary defense against losing work; on stable platforms it is cheap insurance and keeps collaborators and CI current.

14. **Honest Verification & Gating** `[All]`: *A check that cannot fail is not a check.* Every verification in the plan obeys:
    * **No swallowed failures.** `|| true`, `continue-on-error: true`, `set +e`, empty `except`/`catch`, or any equivalent are forbidden on commands whose result the plan relies on. Flaky tools get explicit retry logic with bounded attempts and visible failure after the last attempt — never silence.
    * **Artifact post-conditions.** Every step that produces a file, report, or metric lists in its `Done when` the artifact's existence *and* a sanity check (non-empty, parses, contains the expected fields/sections). CI asserts expected artifacts exist after the producing step; an upload or summary step that finds nothing is a failure, not a skip.
    * **Budgets gate.** Any measurable acceptance criterion (performance %, latency ms, mutation score, coverage) fails the build when missed. Informational-only steps are permitted solely for metrics that have no acceptance criterion.
    * **Baselines bootstrap.** A regression check of the form "within X% of baseline" specifies how and where the first baseline is recorded (committed file, CI artifact with retention) and what the check does before any baseline exists (it records one and passes). Without a stored baseline, the criterion is an absolute threshold.
    * **Per-environment targets.** Every performance or resource target names the environment it applies to (OS, runner/CPU class, core count), and the plan pre-decides a decision rule for a miss *on each environment* (optimise, rescope, or relax). Relaxing a target is a human-gate decision; the implementer never relaxes one.
    * **Substitutions are deviations.** Any substitution of a planned tool, version pin, flag, timeout, or config file — however small — is written to `DEVIATIONS.md` at the moment it is made, with the reason. The retrospective (3.7.1) verifies completeness by diffing against `plan/ENVIRONMENT.md`.

## Phase 0: Environment Diagnostic, Intake & Ambiguity Resolution

### 0.1 Environment Diagnostic `[All]`
Verify and record in `.checkpoints/state.json`:
* `[All]` Whether subagent spawning is supported, and which model tiers are actually available.
* `[All]` GitHub access: target repository, authenticated identity, and push permission (e.g., `gh auth status`, `git ls-remote`). **If push access is absent, halt now** and report the missing credential; do not proceed to research.
* `[All]` Every permission the plan's actions will need, not just push: for example writing workflow files, opening pull requests, reading CI results, publishing packages, and managing secrets. Test each one where an API allows a harmless check, and record the result. A missing permission that the plan needs becomes an intake item (0.3.6) or a documented implementer credential.
* `[All]` Sandbox capability: whether you can execute code, install packages, and reach the network (needed for Phase 1 spikes).
* `[All]` **Execution environment class: `stable` or `ephemeral`.** Probe whether local temp directories, staged toolchains, and background processes survive across turns. Classify as `ephemeral` if any of: temp dirs or staged tooling are wiped between turns; containers are reaped when a tool call exceeds a time budget (long calls end in a deadline error and the next call lands on a fresh instance — e.g., a changed system clock or lost processes); background processes die when the spawning tool call returns. Observed classes: **Kimi on cloud = ephemeral**; **Kimi on localhost = unknown — classify unknown as ephemeral**; **Claude on cloud/remote = stable** (no recycling observed). Record the class and the probing evidence in `.checkpoints/state.json`; every `[ephemeral]`-tagged section applies iff this class is `ephemeral`. All platforms, both classes: use the push cadence in Global Rule 6.
* `[All]` Reachability of every host the work depends on, not just "the network": package registries, CI log and artifact storage, documentation sites, and deployment targets. For each unreachable host, choose an alternative channel and record it as a decision `D-###`: for example, run builds in CI; report CI failures through a reachable API (check annotations); build a dependency from source.
* `[math, computational]` Mathematical tooling: a computer algebra system (e.g., SymPy, SageMath), arbitrary-precision arithmetic (e.g., mpmath), and, if required, a proof assistant (e.g., Lean 4 with Mathlib).
* `[publication]` Document tooling: a TeX distribution with `latexmk`, `bibtex` or `biber`, `chktex`, and `pdffonts` (from poppler-utils).
* `[All]` Implementer credentials that the planning agent does not need but must document: deployment keys, package-registry tokens, `ZENODO_TOKEN`, etc. Record each credential's name, scope, and whether a sandbox or staging target (e.g., `sandbox.zenodo.org`, a staging environment) is used for dry runs.

### 0.2 Model Tier Hierarchy `[All]`
```
Fable (Mythos)  (Primary Orchestrator / Architecture / Proof Strategy / Complex Reasoning)
└── Opus            (Deep Analysis, Code Logic, Proof Review, Referee Simulation)
    └── Sonnet           (Standard Synthesis, Drafting, Refactoring, Figure Scripts)
        └── Haiku            (Parsing, Fact Retrieval, Citation/Link Checks, Mechanical Checks)
```
Delegate routine searches, document and bibliography parsing, link and DOI checking, and log scanning to `Haiku`/`Sonnet`. Reserve `Fable (Mythos)`/`Opus` for architecture, proof strategy, proof review, research synthesis, adversarial review, referee simulation, and pre-mortem evaluation.

### 0.3 Intake & Definition of Ready

**0.3.1 Common intake** `[All]`. Restate the task as:
* **Goal**.
* **In Scope / Out of Scope**.
* **Success Criteria**, all measurable.
* **Constraints**: languages, versions, platforms, performance, compute budget, licensing.
* **Proposed Profiles and Mode Flags** (Rule 0), with a one-line justification for each.
* **Subject and classification tags**: what the work is about (for example, a VST instrument, a Java library, Maven Central publishing), with tags from the store taxonomy: the problem side (`domain:`) and the implementation side (`tech:`). These tags select the lessons and knowledge loaded in R0.
* **Knowledge store** (Rule 13): where lessons and knowledge items are read from and finally pushed to. Default proposal: a repository named `knowledge`, owned by the same account as the target repository.

**0.3.2 Software intake** `[software]`. Record:
* the target users and supported platforms;
* runtime environment and deployment target (if `software.deploys`);
* performance and scale targets (throughput, latency, memory, dataset size);
* the threat model and data-sensitivity classification;
* data handling and retention;
* the release channel and versioning scheme;
* the maintenance expectations after delivery.

**0.3.3 Mathematical intake** `[math]`. Record:
* the **Research Question** and **Hypothesis** (or "exploratory, no hypothesis");
* the known target statements, if any (which sets `math.exploration`);
* which statements require `formally-checked` status (default: none);
* the exploration budget, if `math.exploration` is set (default: stated as a count of plan steps and compute hours).

**0.3.4 Computational intake** `[computational]`. Record:
* the required floating-point precision;
* the reproducibility requirements (bitwise identical, or within tolerance);
* the target hardware and thread counts;
* the maximum compute budget per run and in total.

**0.3.5 Publication intake** `[publication]`. Record:
* the **Intended Contribution**, meaning what is claimed to be new;
* the target venue (primary and fallback), article type, and page or word limits;
* the venue's template and author-guidelines URL;
* authors, affiliations, ORCIDs, and the corresponding author;
* the venue's AI-use and image-integrity policies;
* code and data licenses, and the availability-statement wording;
* the archive target (e.g., Zenodo) and whether a preprint is intended;
* whether generative-AI imagery is permitted anywhere (default: only for non-data illustrative graphics, only if the venue allows it, and always disclosed).

**0.3.6 Ambiguity resolution** `[All]`:
1. List every ambiguity that would force a judgment call later, including the profile selection itself. For each, propose a default and its consequence.

## Lessons, knowledge and the store (Rules 11, 12, 13, verbatim)
11. **Lessons** `[All]`: Whenever the executing agent corrects its own execution, it records a lesson before continuing. The *executing agent* is the planning agent while it runs this protocol, and the implementing agent while it runs the plan. A *correction* is any of:
    * redoing or reverting something the agent did;
    * a command, assumption, or edit that failed and was fixed by taking a different approach;
    * a check (test, cold read, proof review, pre-mortem, CI) that caught the agent's own mistake;
    * a correction from the human.

    Retrying the same action after a transient failure is not a correction, and neither is a failure the protocol plans for (such as tests failing red against stubs).
    * Each lesson is one file, `lessons/L-<YYYYMMDDTHHMMSSZ>-<slug>.md`, on the working branch, using the template in Appendix A. It is committed before work continues.
    * A lesson carries the *identifying information* that lets a future agent recognise the situation before repeating the mistake: the trigger (the circumstances and observable signals), the mistake, the correction, a prevention rule written as one imperative, checkable instruction, and a detection check.
    * Every lesson is classified with tags from the store taxonomy (Appendix C), so lessons can be read as a group: for example, all `tech:java` lessons, or all `domain:audio` lessons.
    * If the mistake repeats a lesson loaded in R0, the new lesson names it in `recurrence_of` and strengthens its prevention rule; a recurrence means the earlier rule did not work.
    * If the same mistake recurs within the run, increase `occurrences` on the run's existing lesson and add the new evidence, instead of writing a second file.

12. **Knowledge Base** `[All]`: All supporting research and derived knowledge is recorded as knowledge items, so later work can reuse it instead of researching it again. Whenever either agent discovers a new fact about the task's Subject (its technologies, formats, APIs, platforms, tools, mathematical objects, or venues), it adds an item before continuing.
    * Each item is one file, `knowledge/K-<YYYYMMDDTHHMMSSZ>-<slug>.md`, on the working branch, using the template in Appendix B. It records the fact, its source and locator, the version it applies to, its confidence, and the claim it derives from (`C-###`), if any.
    * Every item is classified with tags from the store taxonomy (Appendix C), including at least one `subject:` tag, so it can be found again.
    * A fact that turns out wrong or outdated is never edited away: a new item `supersedes` it, so the history remains.

13. **Knowledge Store** `[All]`: Lessons and knowledge items persist across tasks in the knowledge store recorded at intake (`A-###`; layout in Appendix C). The store is read at the start of research (R0) and written only at the end of implementation, after gate `G-003` (3.7.2). During a run, new lessons and items accumulate on the working branch. Lessons and items must never contain credentials, tokens, secrets, or personal data; redact them (for example, `github_pat_***`).

During this run lessons go to `lessons/L-<UTC>-<slug>.md` and knowledge items to `knowledge/K-<UTC>-<slug>.md` on the impl
branch (templates: protocol Appendices A and B; check with `python3.12 tools/check_schema.py`). They reach the store only at
S-KNOW after G-003.

## Figures and publication
None: no deliverable figures (D-032); no manuscript (profile `publication` inactive).
