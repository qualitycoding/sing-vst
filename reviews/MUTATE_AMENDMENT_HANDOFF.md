# Handoff — D-042 frozen-testing amendment and S-MUTATE re-run

Audience: the planning session that will author the **D-042 planning amendment on `gen`** for `sing-vst`, plus the implementer session that re-runs **S-MUTATE** afterwards.
Prepared on branch `impl-gen-20261004T095012Z-singing-voice-vst-pitch-lyrics` (`impl`) at commit `0511d469217efa834586cb3955fc90694f341a12`. Protocol pinned: **v3.6** (D-041; global planning protocol v4.1 is NOT adopted for this plan).

## 1. Related tracking issues (created at owner request)

- **#11 — S-MUTATE / D-042: planning amendment for frozen tests, then re-run S-MUTATE to D-044 budgets (blocks S-019)** (primary blocker; this document).
- **#12 — Owner decision (R-038): whether to re-run `evaluate` after `rvc_files.py` change since report pin `f438612`** (S-019 PR requirement).
- **#7 — Dependency pin review (R-043): JUCE 9.0.3 vs current 9.0.4 and tag-pin reproducibility** (separate planning/pin decision; not part of the S-MUTATE test amendment).
- **#8 — Windows CI `pluginval` (T-059) fails exit 127 due to missing `unzip` on `windows-2022` runner image** (external runner-image regression; keep out of this test amendment unless separately scoped).
- **#10 — Low hardening: `GuideEngine::load` accepts absurd ONNX input dimension (`PROP-ONNX-SHAPE`)** (optional planning item; see §6 on keeping it decoupled from Python S-MUTATE).
- **#9 — Post-delivery quality note (non-blocking): unmeasured-default thresholds and RUN 5 F0 / WER / RTF gaps** (informational follow-up only; G-001 `proceed` is settled and T-P20 must not be re-run).
- Pre-existing open issues **#1, #2, #3** (`R-082`, `R-095`, `R-097` GPU-hour ledger risks on Colab/Kaggle/platform-killed sessions) are separate accepted risks and were left untouched by the issue batch.

Authoritative artefacts already on `impl` (byte-verified on remote):
- `reviews/MUTATION.md` — first-run report, verbatim `tools/mutate.sh` per-module table and the full `"tests to add"` table with exact mutant ID sets.
- `reviews/mutate-output.txt` — verbatim stdout of `tools/mutate.sh` (`pip check` clean, `pytest 9.1.1`, `mutmut 3.8.1`, per-module counts and scores).
- `tools/mutate.sh` — reproducible runner built from `research/spikes/mutmut/run.sh`.
- `reviews/CODE_REVIEW.md` and `reviews/ADVERSARIAL_REVIEW.md` — coverage and boundary findings that explain where the untested branches sit.

## 2. Measured starting point (first run, D-044)

| Module | Total | Killed | Timeout | Survived | No tests | Score `(killed+timeout)/total` | D-044 floor |
|---|---:|---:|---:|---:|---:|---:|---|
| `cli.py` | 955 | 223 | 0 | 360 | 372 | **0.234** | ≥ 0.50 |
| `metrics.py` | 333 | 254 | 0 | 79 | 0 | 0.763 | ≥ 0.70 |
| `pack.py` | 227 | 172 | 2 | 53 | 0 | 0.767 | ≥ 0.70 |
| `pipeline.py` | 121 | 81 | 2 | 38 | 0 | **0.686** | ≥ 0.70 |
| `prepare.py` | 290 | 177 | 8 | 42 | 63 | **0.638** | ≥ 0.70 |
| `provenance.py` | 143 | 86 | 0 | 57 | 0 | **0.601** | ≥ 0.70 |
| `rvc_files.py` | 187 | 145 | 0 | 42 | 0 | 0.775 | ≥ 0.70 |
| `security.py` | 46 | 37 | 0 | 9 | 0 | 0.804 | ≥ 0.70 |

Seven library modules together: **1,347 mutants, 964 killed+timeout → 0.716** (target **≥ 0.80**). `no tests` mutants sit in the denominator and are a test gap. D-044 target budgets are unchanged.

## 3. Rules and boundaries for the planning amendment on `gen`

1. **Role separation (D-042 / 2E.4):** frozen tests and derived manifests/interfaces are authored **only** on planning side (`gen`), using the plan's own freeze/interface tooling (`tools/freeze.py`, `tools/gen/interfaces.py` as specified in `plan/PLAN.md` / 2E.4 — run on `gen` by the planning role, never by implementer on `impl`). `tests/FROZEN_MANIFEST.sha256` must verify `OK` for every listed file after freeze.
2. **Never weaken existing tests or change D-044 targets silently:** do not relax assertions to pass, do not delete coverage, and do not lower 0.80 / 0.70 / 0.50 in `PLAN.md`/D-044 as a shortcut. Any proposal to alter a D-044 budget is a planning-policy change requiring explicit owner approval recorded in the amendment; the implementer never decides it. Adding new tests against unchanged code can only keep or improve existing kill coverage once the clean baseline passes.
3. **T-P27 docstring and public-interface freeze:** T-P27 hashes function docstrings/signatures of `python/singvst_train/` modules. The S-MUTATE amendment should be **tests-only** (`tests/python/`, plus planning metadata/`plan/` amendment records and the frozen manifest/interfaces as required). Do **not** edit `python/singvst_train` docstrings or signatures in the test amendment.
   - If authoring tests uncovers a genuine *code* defect that must be fixed to write the test honestly, stop and handle that code fix under D-042's defect-fix rules with its own review and risk checks — do not smuggle behavioural edits into a tests-only amendment.
   - Keeping the amendment tests-only also avoids widening S-019's R-038 code diff and avoids notebook changes that would complicate closed G-004/G-001 state. (`python/singvst_train/rvc_files.py` already changed once for the security guard — see #12.)
4. **ID registry and repository tests:** new `T-P…` test IDs must be registered consistently wherever the repo expects them (`tests/python/test_repo.py` `_registry` / interface generation on `gen` — inspect how prior test IDs were registered; do not invent unregistered `T-P` IDs that trip T-P22). Run `test_repo.py` (T-060, T-061, T-062, T-P22, T-P23, T-P27 and related repo tests) on `gen` before merging.
5. **Do not touch** `eval/thresholds.json`, `results/myvoice/run5/verdict.json`, notebooks, `.github/workflows/`, or re-run T-P20.

## 4. Constraints on the new tests so they actually lift the mutation score

- **Selected test files and markers:** `tools/mutate.sh` uses the spike `setup.cfg` with `pytest_add_cli_args_test_selection` listing these 8 files: `test_pipeline.py`, `test_prepare.py`, `test_metrics.py`, `test_pack.py`, `test_rvc_files.py`, `test_security.py`, `test_provenance.py`, `test_cli.py`, and runs mutants with `-m "not torch and not voice and not network and not binary" -p no:cacheprovider`.
  - Put new tests **inside those 8 files** so mutmut's test-to-mutant coverage association finds them without changing `setup.cfg` scope.
  - Every new test must **pass** under `-m "not torch and not voice and not network and not binary"`. Do not mark them `torch`, `voice`, `network` or `binary` — marked-out tests never run in `mutmut` and leave `no tests` mutants untouched.
- **Clean-baseline gate:** before running mutants, `mutmut` executes the clean test suite and **aborts immediately** (`Failed to run clean test`, exit 1) if any test fails on unmodified code. Run the full local pytest suite on the 8 files with the marker filter before launching `mutate.sh`.
- **Fake external dependencies; do not use heavy real work:** `cli.py` subcommands (`export`, `evaluate`, `pack`, `prepare`, `provenance`) and `prepare.dereverb` must be tested with `tmp_path` fixtures plus `monkeypatch` on the underlying functions / `subprocess.run` / separator command wrappers (patch symbols where they are looked up in `singvst_train.cli` / `singvst_train.prepare`). No real torch, pyworld model inference on long audio, audio-separator model downloads, RVC repo execution or network calls.
- **Keep tests fast (timeout and wall-clock economics):** mutmut's default `timeout_multiplier = 15.0` and `timeout_constant = 1.0` impose a wall-clock cap of roughly `(estimated_duration + 1.0) × 15` — a **~15 s floor per hanging mutant** (loop-condition mutants in `prepare` ran up to that floor). Each mutant runs only its associated covering tests, so a slow new test attached to a function multiplies wall time across all of that function's mutants. Aim for millisecond-scale pure unit tests.
- **Assert specific contract values, not smoke checks:** surviving mutants in functions like `build_parser` survive because current assertions check broad properties (parser builds, `--help` works) rather than exact option/default mappings. Assert exact return values, exact exception types on documented error conditions, forwarded arguments, file contents and documented exit codes (`main` docstring: `0` success, `2` usage or input error, `3` run failure). Derive expected values from `plan/DECISIONS.md` claims and the function's frozen docstring contract, not from guessing mutant diffs, so tests stay true specification tests.

## 5. Module-by-module priorities and concrete targets

Full per-mutant ID sets are in `reviews/MUTATION.md` under `## "tests to add"` (`MT-001`–`MT-039`, brace suffix notation `P__mutmut_<n>` — expansion rule is stated at the top of that section). Summary counts (verified sum = **680 survived + 435 no tests = 1,115**):

| Proposed ref | Function (`singvst_train.<module>.x_<name>` → clean name in `cli` shown without `x_` wrapper prefix where `x__` denotes `_`) | Survived | No tests | Total |
|---|---|---:|---:|---:|
| MT-001 | `cli.x__cmd_evaluate` (`_cmd_evaluate`) | 0 | 62 | 62 |
| MT-002 | `cli.x__cmd_export` | 0 | 32 | 32 |
| MT-003 | `cli.x__cmd_make_test_weights` | 0 | 8 | 8 |
| MT-004 | `cli.x__cmd_pack` | 0 | 61 | 61 |
| MT-005 | `cli.x__cmd_prepare` | 0 | 152 | 152 |
| MT-006 | `cli.x__cmd_provenance` | 0 | 17 | 17 |
| MT-007 | `cli.x__cmd_rvc_files` | 0 | 19 | 19 |
| MT-008 | `cli.x__cmd_rvc_train_command` | 0 | 19 | 19 |
| MT-009 | `cli.x__cmd_split` | 5 | 0 | 5 |
| MT-010 | `cli.x__repo_root` | 0 | 2 | 2 |
| MT-011 | `cli.x_build_parser` (`build_parser`) | 344 | 0 | 344 |
| MT-012 | `cli.x_main` (`main`) | 11 | 0 | 11 |
| MT-013 | `metrics.x_cents` | 12 | 0 | 12 |
| MT-014 | `metrics.x_cosine` | 14 | 0 | 14 |
| MT-015 | `metrics.x_extract_f0` | 9 | 0 | 9 |
| MT-016 | `metrics.x_judge` | 5 | 0 | 5 |
| MT-017 | `metrics.x_load_pyworld` | 18 | 0 | 18 |
| MT-018 | `metrics.x_normalise_text` | 1 | 0 | 1 |
| MT-019 | `metrics.x_score_f0` | 16 | 0 | 16 |
| MT-020 | `metrics.x_wer` | 4 | 0 | 4 |
| MT-021 | `pack.x__check_roles` | 4 | 0 | 4 |
| MT-022 | `pack.x_pack_voice` | 49 | 0 | 49 |
| MT-023 | `pipeline.x_atomic_write_text` | 18 | 0 | 18 |
| MT-024 | `pipeline.x_content_hash` | 8 | 0 | 8 |
| MT-025 | `pipeline.x_run_stages` | 12 | 0 | 12 |
| MT-026 | `prepare.x_build_dataset_manifest` | 10 | 0 | 10 |
| MT-027 | `prepare.x_dereverb` | 0 | 63 | 63 |
| MT-028 | `prepare.x_normalise` | 6 | 0 | 6 |
| MT-029 | `prepare.x_slice_on_silence` | 20 | 0 | 20 |
| MT-030 | `prepare.x_split_heldout` | 6 | 0 | 6 |
| MT-031 | `provenance.x__cpu_name` | 20 | 0 | 20 |
| MT-032 | `provenance.x__gpu_name` | 21 | 0 | 21 |
| MT-033 | `provenance.x_collect` | 9 | 0 | 9 |
| MT-034 | `provenance.x_write_sidecar` | 7 | 0 | 7 |
| MT-035 | `rvc_files.x_copy_config` | 5 | 0 | 5 |
| MT-036 | `rvc_files.x_latest_weights` | 11 | 0 | 11 |
| MT-037 | `rvc_files.x_train_command` | 12 | 0 | 12 |
| MT-038 | `rvc_files.x_write_filelist` | 14 | 0 | 14 |
| MT-039 | `security.x_scan_secrets` | 9 | 0 | 9 |

### Highest-leverage work for reaching budgets

1. **`cli.py` (needs +0.27 on its score; 732 of 955 mutants non-killed):**
   - `build_parser` alone accounts for **344 survivors** (`MT-011`). Read `python/singvst_train/cli.py` `build_parser` and reconcile with frozen `T-P25` expectations first; write a table-driven test asserting each subcommand's exact option flags/aliases, `dest`, `type`, `default` and `required` values per the documented CLI contract. Do not contradict T-P25.
   - The eight `_cmd_*` bodies (`MT-001`–`MT-008`) hold ~370 `no tests` mutants (lines ~44–146 of `cli.py` — matching S-REVIEW coverage 55%). Call `cli.main([...])` with valid `tmp_path` inputs and `monkeypatch` the underlying worker functions (`prepare`, `pack`, `export_rvc`, `evaluate`, `provenance` helpers as imported in `cli.py`) with recording stubs. Assert arguments forwarded, side-effects invoked with expected paths/options, and exact `main` return codes. Add failure cases where the stub raises `ValueError`/input error or a run failure to assert exit code `2` vs `3` and stderr format (`MT-012`, `PROP-CLI-1`).
2. **`prepare.py` (needs ≥ 0.70; `dereverb` is 63 `no tests` = `MT-027`, plus 42 survivors elsewhere):**
   - Test `dereverb` by monkeypatching its subprocess/separator invocation (or pointing `SINGVST_SEPARATOR_PYTHON` at a tiny temp Python script that writes dummy `noreverb` wavs into the expected output directory — verify in `python/singvst_train/prepare.py:122-142` which mechanism it uses and which files it reads back). Cover happy path (all inputs produce expected output stems / return mapping), zero-input / no-output behaviour, and non-zero subprocess / missing-stem error branches. Covering lines 122–142 converts those 63 `no tests` mutants into killed mutants.
   - Add exact boundary assertions for `slice_on_silence` (20 survivors — frame rounding, short splits, silence threshold equality), `build_dataset_manifest` (10), `normalise` (6 — peak ceiling clamp, RMS target, zero input) and `split_heldout` (6).
3. **`provenance.py` (0.601 → ≥ 0.70; 57 survivors):** 41 of 57 sit in `_cpu_name`/`_gpu_name` (`MT-031`, `MT-032`) and 16 in `collect`/`write_sidecar` (`MT-033`, `MT-034`). Mock command/file sources and absence of GPU tools to exercise fallback strings, missing keys and exact return fields; assert `write_sidecar` sorted keys, indent, atomic behaviour and `ValueError` naming every missing `REQUIRED_KEYS` field.
4. **`pipeline.py` (0.686 → ≥ 0.70; 38 survivors):** `atomic_write_text` (18) failure cleanup when `os.replace`/write raises (monkeypatch to raise) and target left untouched; `run_stages` (12) stage skip/rerun combinations (`.done` hash equal + output present vs output missing vs changed input cascading rerun); `content_hash` (8) file vs directory input and relative-path ordering.
5. **`pack.py`, `metrics.py`, `security.py` (already above 0.70, but `pack_voice` has 49 survivors, `metrics` has small branch gaps, `security` 9):** while covering above modules, verify none regresses below 0.70 on re-run (re-run measures everything afresh).
6. **`PROP-WEIGHTS-1` (`rvc_files`, and S-ADVERSARIAL regression test):** add explicit negative frozen tests that `latest_weights(rvc, "../escape")`, `".."`, `"a\\b"` and `""` raise `ValueError` (covers guard line 68 of `rvc_files.py`, currently the module's only uncovered statement at 98%). Note `rvc_files` is already 0.775 overall, so this is primarily a security regression lock, not needed for module score arithmetic.

## 6. Keeping `PROP-ONNX-SHAPE` (#10) decoupled (recommended)

`PROP-ONNX-SHAPE` (absurd ONNX input dimension accepted at `GuideEngine::load`, `reviews/ADVERSARIAL_REVIEW.md` B-04) touches **C++** (`tests/cpp/test_engine.cpp` and, if a bound is added, `core/` engine code). It is **outside** the Python D-044 mutation scope. Recommended: keep `PROP-ONNX-SHAPE` and JUCE (#7) as separate planning decisions so they do not enlarge `core/` changes and S-019's R-038 code diff during this Python test amendment. Only bundle them if the owner explicitly asks to combine amendments.

## 7. Landing the amendment and re-running S-MUTATE (implementer flow afterwards)

1. **Amendment on `gen`:** planning creates `plan/AMENDMENT-06.md` (next amendment number — AM-05 exists as `plan/AMENDMENT-05.md`; verify latest on `gen` at execution time), `plan/DECISIONS.md` new `D-###` if decisions are introduced, and authors the new frozen tests under 2E.4, updating `tests/FROZEN_MANIFEST.sha256` and generated interfaces with planning tooling only. Keep protocol v3.6 (D-041). Open `gen` → `impl` PR (never to `main`).
2. **Merge into `impl`:** owner merges (or explicit owner `confirm` authorising the merge per HANDOFF §Amendments; use merge method `merge`, preserve `impl` `.checkpoints/` on conflicts, never `main`). Note #12 (R-038 `evaluate` question) must be answered by the owner before S-019 closes; merging test-only changes does not change `rvc_files.py` beyond what is already there.
3. **Run environment for re-run:** run `tools/mutate.sh` on **Linux** (sandbox or Linux/WSL host). It assumes POSIX venv layout (`venv/bin/python`) and Linux `taskset -c 0 nice -n 19` for the `mutmut run` invocation — native Windows Git Bash is NOT supported by those flags without rewriting the script (do not silently alter test scope). Script defaults create `../venv-mutate` and `../mutate-work` relative to checkout; `VENV` and `WORK` env vars can override paths. On this sandbox's pinned single-core configuration the first full run took roughly 20–25 minutes and finished `rc=0` at `4.38` mutants/s average; adding tests that kill previously `no tests`/survived mutants usually speeds runs because fewer mutants run to timeout.
4. **Pre-run local checks on synced `impl` (using `/usr/local/bin/python3` = 3.12, not `/usr/bin/python3` 3.11):**
   - `sha256sum -c tests/FROZEN_MANIFEST.sha256` → all `OK`.
   - `PYTHONPATH=python python3 -m pytest -q -m "not torch and not voice and not network and not binary" tests/python` (and full local non-network suite including `test_repo.py`, T-P22, T-P23, T-P25, T-P27) → green.
   - `python3 tools/hf_jobs_runner_dryrun.py` and `python3 tools/notebook_dryrun.py` → `0 failure(s)`; `python3 tools/check_schema.py` → `all entries valid`.
5. **Report and records from actual output (PK-05):** capture `bash tools/mutate.sh` stdout verbatim into the report's per-module code block and `reviews/mutate-output.txt`. Re-verify that every survivor and `no tests` mutant in the new `results` is either listed in the `"tests to add"` table (if still below budget and halting again) or accounted for with a **written justification by allowed class with proof** (equivalent mutant / message-or-log-text-only / defensive branch unreachable under frozen contract) — never blanket-justify uninspected survivors. Check the new scores against **0.80 (library together), 0.70 (each library module), 0.50 (`cli.py`)**.
6. **Outcome:**
   - If all budgets met: S-MUTATE `Done when` satisfied — update `reviews/MUTATION.md` (scores and classifications for any residual survivors), record `S-MUTATE | 1 | pass` (or next attempt number — check prior attempt count in `EXECUTION_LOG.md` and increment attempt rather than duplicating attempt 1) in `EXECUTION_LOG.md`, extend `tools/check_postconditions.py` S-MUTATE rows if they hard-code first-run `0.716`/`0.234` strings!
     - **Important maintenance note:** current `tools/check_postconditions.py` S-MUTATE block checks `"0.716" in mr and "0.234" in mr` — those were the first-run numbers. Replace that check on re-run so it verifies the fresh report's score table and target-met status rather than requiring stale first-run strings to remain in the body (keeping first-run history in a subsection is fine, and also update the check accordingly).
   - If any budget still fails: halt again per `On failure` with updated `reviews/MUTATION.md` and full survivor/no-tests accounting, `EXECUTION_LOG` `blocked`, and owner/planning notification. Never lower targets.

## 8. Remaining delivery chain after S-MUTATE passes (S-019 → S-RETRO → S-KNOW)

1. **S-019:**
   - Append `## Delta since S-REVIEW` to `reviews/CODE_REVIEW.md` covering every commit after S-REVIEW touching `core/`, `cli/`, `plugin/`, `python/`, `tools/`, `notebooks/`.
   - Compute `git diff --stat f438612813dafbef60bddec200c1a8aac296224b..HEAD -- core cli python/singvst_train eval` (non-empty: `python/singvst_train/rvc_files.py` and any amendment-adjacent changes). List changes in `DEVIATIONS.md` and PR body and **ask the owner in the PR body whether to re-run `evaluate`** (R-038 / PK-67; tracked in #12 — honour owner's answer).
   - Write `plan/IMPLEMENTATION_MAP.md` with table `| Item | Delivered by (file or test) | Status |` — one row per plan step and one row per `Mitigation` cell of `premortem/RISK_REGISTER.md`. This is S-019's planned `plan/` output exception; do not edit other `plan/` files on `impl`.
   - Run repo checks and `check_postconditions.py` (on original host exit 0 is expected; in a fresh sandbox only the documented original-host S-000/S-010 path rows fail — report honestly). `../build-gcc11` rebuild cannot run here (no cmake, no g++-11, no root — disclose).
   - Open **non-draft** PR `impl` → `main` via MCP `create_pull_request` (`gh` CLI absent). Body written outside repo, ending with literal line `🤖 Generated with [Claude Code](https://claude.com/claude-code)`. Body must disclose: G-001 `proceed` unmeasured-default verdict state, S-MUTATE first-run halt + amendment + final scores, R-038 `evaluate` question, Windows T-059 `unzip` runner regression (#8) with actual CI status (never claim Windows CI green unless verified green), and deferred JUCE/pin item (#7). **DO NOT merge** — merging is always the owner's own action (G-002). Record PR URL in `EXECUTION_LOG.md` and stop for S-019 per plan.
2. **S-RETRO:** write `RETROSPECTIVE.md` and lessons/knowledge updates (`tools/check_schema.py` must pass), observing store push rules (`qualitycoding/lessons`, `qualitycoding/knowledge` privacy and G-003 boundaries — check `plan/GATES.md` G-003 before any store push).
3. **S-KNOW (G-003):** write `GATE-G-003.md` and **halt** for owner response (`push-to-proposed`, `push-to: <target>`, `do-not-push` per `plan/GATES.md`).

## 9. Session operations gotchas (verified this session)

- Pushes from sandbox use GitHub MCP tools (`push_files`, `create_or_update_file`, `delete_file`, `issue_write`) because shell git has **no** push credentials. Never run two branch-writing pushes concurrently on the same branch (ref race). After each push, in a **separate sequential shell turn**, `git fetch` and verify `git show origin/<branch>:<path>` sha256 equals local sha256; `get_file_contents` returns untruncated text and blob SHA.
- Sandbox `/tmp` is wiped between turns and container recycles (recycles happened earlier under full 2-core `mutmut` load). Re-clone fresh each session, `pip install pytest nbformat pyyaml` into `/usr/local/bin/python3` (3.12.12), recreate `.git/singvst-trailers` containing a `Co-Authored-By:` line for `check_postconditions.py`, reset local branch to `origin/impl…`, and finish delivery turns with `bash tools/turn_end_check.sh` printing `clean, pushed (<short-sha>), no tokens`.
