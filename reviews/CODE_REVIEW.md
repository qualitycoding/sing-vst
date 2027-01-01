# Code review (S-REVIEW, protocol v3.6 / Amendment 02, D-042)

- Review date: 2027-01-01 (UTC; probes re-verified 2027-01-02 container clock UTC — review baseline commit `6816a0a`).
- Reviewed diff: `git diff origin/main...HEAD` on branch `impl-gen-20261004T095012Z-singing-voice-vst-pitch-lyrics`
  (implementation directories `core/`, `cli/`, `plugin/`, `python/singvst_train/`, `tools/`, `notebooks/`, CMake and CI;
  bulk of raw line count is `.checkpoints/` snapshots and state files).
- Reviewer and tier substitution: the owner has not requested a fresh-context subagent and this environment offers no
  subagent tool, so the implementing agent performed the review itself. Per HANDOFF §Tiers and S-REVIEW's substitution
  rule, this substitution is recorded here and in `DEVIATIONS.md`. S-ADVERSARIAL complements it with a hostile-boundary
  stance and fresh executable probes (`reviews/ADVERSARIAL_REVIEW.md`).
- Inputs read: `plan/DECISIONS.md`, `plan/ENVIRONMENT.md`, `tests/`, `reviews/RULE14_AUDIT.md`, `reviews/DEVIATION_AUDIT.md`,
  `premortem/RISK_REGISTER.md`.
- Severity scale: Global Rule 4 (Critical / High / Medium / Low). **No Critical or High finding is open.** Every finding
  row links to a fix commit or an `R-###`; items needing a new frozen test follow D-042 (proposed in S-MUTATE's
  `"tests to add"` table, never authored by the implementer).
- Ordering note: S-REVIEW ran after S-017/S-018 by DEVIATIONS row 54 sequencing (S-019 `Depends on` S-REVIEW). G-001 was
  already answered `proceed` (`7803b5f`) and `GATE-G-004.md` was already archived (`GATE-G-004.run5.4.md`), so no open
  G-004 re-issue applied; no Critical/High fix occurred. One Low path-traversal defect in `latest_weights` was found by
  S-ADVERSARIAL probing and fixed (`0949edf`, byte-clean `6816a0aaf1ce2ee6ef37633d3fe6176b88ace61b`). It affects local
  checkpoint lookup by experiment name only; RUN 5 used fixed `exp_name` and its exported artefacts are unaffected.

## 1. Bad code and anti-patterns

Reviewed `core/src`, `core/include`, `cli`, `plugin`, `python/singvst_train`, `tools` and `tools/notebook_cells` for dead
code, duplication, hidden mutation, unclear naming, unjustified complexity and leaked abstractions.

- **Module docstrings marked `Stubs until ...` are historical text, not dead code** (e.g. `rvc_files.py:1`). Kept verbatim
  because T-P27 pins docstring hashes; recorded as F-07 (`R-121`).
- **Duplication between notebook cells and toolkit/runner is mandated by D-035** (notebooks must be self-contained on
  Colab/Kaggle). `tools/hf_jobs_runner.py` reuses `tools/hf_job_common.py` and never imports or executes a notebook
  (verified by `tools/check_postconditions.py`). Stage wrappers in `c07..c16` delegate to `singvst_train` functions.
- **Hidden mutation is avoided where it matters:** `write_filelist` shuffles a fresh local `lines` list using a local
  `random.Random(seed)` instance (global RNG state untouched); `latest_weights` performs read-only filesystem lookup.
- **Complexity hotspots** (`cli.py` subcommand bodies and `tools/hf_jobs_runner.py` `run_stages`) mirror the explicit
  contract/stage order; leaving `run_stages` linear favours auditability (D-045) over cosmetic extraction.
- **Implementer mistakes fixed with Rule 11 lessons:**
  (a) `latest_weights` path join without bare-name containment — fixed and guarded with `ValueError` (F-01); lesson
  `lessons/L-20270101T203000Z-weights-lookup-name-uncontained.md`.
  (b) Two docstring literals drifted when `0949edf` was retyped inline for `create_or_update_file` (`\\n` → `\n`, `<sr_tag>`
  → `{sr_tag}`); caught by remote sha/diff check and restored byte-identical in `6816a0a` (T-P27 green); lesson
  `lessons/L-20270101T203500Z-inline-paste-docstring-drift.md`. Also during S-ADVERSARIAL rebuild, probe-only defects
  (protobuf `ClearField("raw_data")`, unflushed `fstream` before `loadTake`, stdout prefix emitted before `fn()`) were
  corrected and all probes re-run so every reported figure comes from clean final runs.

## 2. Untested code and coverage

### 2.1 Python coverage (measured, PK-05)

Command run from `/tmp/svimpl` on commit `6816a0a` with coverage.py 7.17.0 from `python/requirements-mutate.txt` inside
`/tmp/venv-mutate` (`pip check`: `No broken requirements found.`, `pytest 9.1.1`):

```
/tmp/venv-mutate/bin/coverage run --include="*/singvst_train/*.py" -m pytest -q -m "not torch and not voice and not network and not binary" tests/python
/tmp/venv-mutate/bin/coverage report -m
```

Observed result: `31 passed, 6 deselected in 3.89s`. Verbatim `coverage report -m` output:

```
Name                                 Stmts   Miss  Cover   Missing
------------------------------------------------------------------
python/singvst_train/__init__.py         1      0   100%
python/singvst_train/cli.py            190     86    55%   28-29, 37, 44-80, 84-92, 96-99, 103-107, 111-119, 123-125, 129-139, 143-146, 248, 250-255, 259
python/singvst_train/evaluate.py       176    151    14%   19-22, 27-44, 49-60, 92-229
python/singvst_train/export_rvc.py     153    142     7%   10-14, 19-32, 41-73, 82-130, 138-152, 159-181, 187-205, 211-233
python/singvst_train/metrics.py         79      5    94%   22-23, 26, 48, 107
python/singvst_train/pack.py            71      2    97%   56, 72
python/singvst_train/pipeline.py        73      9    88%   62-63, 67, 91-96
python/singvst_train/prepare.py         96     14    85%   30, 122-142
python/singvst_train/provenance.py      45      7    84%   23-25, 31-32, 50-51
python/singvst_train/rvc_files.py       45      1    98%   68
python/singvst_train/security.py        26      2    92%   30-31
------------------------------------------------------------------
TOTAL                                  955    419    56%
```

Mapping of uncovered lines to frozen tests or named gaps:

- `cli.py` (55%, missing lines `44-80` etc.): real subcommand handler bodies (`44-80, 84-92, 96-99, 103-107, 111-119,
  123-125, 129-139`) and tail error exits (`248, 250-255, 259`) are named gaps — F-03 / `R-121`. D-044 mutation scoring
  measures the same surface (`reviews/MUTATION.md`).
- `evaluate.py` (14%) and `export_rvc.py` (7%): torch/RVC/Resemblyzer/Whisper code excluded by marker filter and D-044
  scope; exercised by CI T-P19 and owner-run T-P20 (passed once on RUN 5, never re-run per R-071/R-084). F-06 / `R-050`.
- `prepare.py` (85%): lines `122-142` de-reverb (`--dereverb` / `SINGVST_SEPARATOR_PYTHON`) and error handling unexercised
  (RUN 5 ran `dereverb: no`) — F-04 / `R-121`.
- `pipeline.py` (88%): lines `62-63, 67, 91-96` validation and `except BaseException` cleanup — F-05 / `R-121`.
- `provenance.py` (84%), `metrics.py` (94%), `pack.py` (97%), `security.py` (92%): residual exception/formatting branches;
  survivor classification is enumerated per mutant in `reviews/MUTATION.md` (`R-121`).
- `rvc_files.py` (98%, missing line `68`): line `68` is the `raise ValueError` branch of the new containment guard; no
  frozen test passes a traversal `exp_name` — F-02 / `R-121` plus proposed frozen test in S-MUTATE `"tests to add"` (D-042).

Additional Python checks green: `tools/hf_jobs_runner_dryrun.py` (`0 failure(s)`), and local pytest selection
`tests/python/test_rvc_files.py tests/python/test_repo.py -k "P24 or P27 or P22 or P23"` (`4 passed`).

### 2.2 C++ coverage (`--coverage` build of core) — environment limitation, honestly disclosed

S-REVIEW specifies `../build-cov` (CMake `--coverage`) under `ctest` with GCC 13.3 `gcov`. In this continuation sandbox the
following were run verbatim on the review date:

```
$ cmake --version
bash: cmake: command not found
$ gcov --version
gcov (Debian 12.2.0-14+deb12u1) 12.2.0
$ g++ --version
g++ (Debian 12.2.0-14+deb12u1) 12.2.0
```

uid is 999 and `sudo` requires a password, so neither `cmake` nor GCC 13.3 can be installed. **No `../build-cov` `gcov`
line-coverage figure is claimed** (PK-05: never invent numbers). Substitute objective C++ evidence:

1. Remote CI on `007ebd4` (C++ sources unchanged through `6816a0a`): `cpp (ubuntu-24.04)` and `sanitizers` jobs **success**;
   Windows `cpp (windows-2022)` `ctest.xml` test-summary annotation reports **all 67 tests passed** (`T-001..T-058`,
   `T-063..T-071`, 0 failed, 0 skipped). Sanitizer CI includes TSan `T-038|T-050|T-051|T-068` and ASan/UBSan suites.
2. Locally compiled all `core/src/*.cpp` directly with g++ 12.2 `-std=c++20 -O1 -g -fsanitize=address,undefined
   -fno-omit-frame-pointer -fno-sanitize-recover=all` into `/tmp/build-asan/libsingvst_core.a` against SHA-256-verified
   ORT 1.31.0 headers (`cc5c72ba…` archive) and nlohmann/json 3.12.0 headers, and ran 12 boundary probe cases under
   `timeout 600` — every case exited `0` with zero ASan/UBSan diagnostics (`research/spikes/adversarial/outputs/`).
   This evidences memory-safety/boundary behaviour, and is not represented as `gcov` line coverage.

### 2.3 Full-suite status

- Frozen repository tests `T-060`, `T-061`, `T-062`, `T-P22`, `T-P23`, `T-P27` pass; `tests/FROZEN_MANIFEST.sha256` verifies
  **93/93 `OK`**. Frozen files, `eval/thresholds.json` and `tests/interfaces.json` are untouched.
- Remote CI `repo` job on S-018 commit `25425f2` (check-run `164710005262`): **success**, including T-P23, T-P22, T-P27,
  T-060, T-061, T-062 and T-P21 (`pip-audit`).
- External CI item: Windows `cpp` step `pluginval strictness 5 (T-059)` fails in ~1.0 s with exit code `127` at
  `.github/workflows/ci.yml:75` (`unzip -o -q "$Z" -d pv`) before pluginval starts, because Git for Windows
  `2.56.1.windows.2` on runner image `windows-2022` removed `unzip.exe` (`actions/runner-images#15504`, confirmed on
  `windows-2022` image `20261207.389.1`). Windows `ctest` itself is 67/67 green and Ubuntu pluginval passes. Workflow left
  untouched (T-061 and standing no-workflow-edit rule); full record in `DEVIATIONS.md` row 56 and S-019 disclosures.

## 3. Security

- **Confirmed Low path traversal fixed (F-01):** `latest_weights(rvc_root, '../escape')` previously resolved outside
  `assets/weights`. Guard at `python/singvst_train/rvc_files.py:67-68` now rejects empty names, non-bare `Path(name).name`,
  `.`/`..` and backslashes with `ValueError`; post-fix probe output records `ValueError: exp_name must be a bare experiment
  name, got '../escape'`. T-P24/T-P27 pass unchanged (fix needs no change to existing frozen tests; extra negative frozen
  test proposed under D-042 for S-MUTATE's `"tests to add"` amendment).
- **No command injection:** `train_command` returns an argv list run without `shell=True`; hostile `-e` value
  `a$(touch /tmp/adv-work/pwn2)` remained literal and created no file (`pwn2 file created? False` in probe output).
  `validate_env` rejected shell metacharacters in `VOICE`, `..` in `VOICE`, unknown key `HF_TOKEN` in `hf-job.env`, and a
  recording-path-like `PRUNE` value (all `OwnerError` code 1).
- **Archive extraction:** notebook `_safe_member` + `restore_state` rejected `../`, absolute, symlink, hardlink and FIFO
  members (`RuntimeError: unsafe members in state.tar: ...`); wrong sha256 sidecar stopped before extraction
  (`owner_stop(3)` digest mismatch); `RESUME=False` with attached tar stopped. Backslash member `..\win.txt` extracted as a
  literal filename inside `work` on Linux (`outside_escaped=False`) — Linux-only notebook platforms, not a break.
- **Voice package checks:** all six unsafe path variants rejected `not a safe relative path`; symlinks to `/etc/passwd`
  AND to byte-identical external content rejected `missing or not a regular file` (symlink_status + is_regular_file);
  1-bit corruption and truncation rejected `SHA-256 mismatch`; `maxFileBytes=1000` enforced; empty consent and
  `format_version: 2` rejected by `parseManifest`.
- **Memory and deserialisation safety:** 50000-deep root brackets rejected `ValidationError` in 19–31 ms with no stack
  overflow; take-cache 64-byte all-`0xff` (`n=UINT64_MAX`) file returned `miss` without huge allocation; 300 MIDI mutations
  produced `non-ValidationError std::exception count = 0`. Zero ASan/UBSan reports across all C++ cases.
- **Secrets and privacy:** token scan clean; recordings and voice packages never committed (T-062); TIGER voicebank never
  redistributed (personal non-commercial only); `HF_TOKEN` never written into `hf-job.env` or job command strings.
- Informational observations (not security breaks): plugin state `seed: -1` wraps to `uint64_t` `18446744073709551615`
  (still deterministic); `GuideEngine::load` accepts an absurd input `dim_value=999999999` (`sr=44100`, 12 ms, no large
  allocation at load) because ORT defers input buffer sizing to `Run` and D-012's enumerated load checks do not name it
  (Low robustness note in `reviews/ADVERSARIAL_REVIEW.md`, linked `R-121`).

## 4. Dependencies and pins

Each pin of `plan/ENVIRONMENT.md` (and `requirements-lock.txt` entries relevant to review) compared with the release current
on review date **2027-01-01**. PyPI version numbers and upload dates come from `https://pypi.org/pypi/<name>/json` queries
made during this review; JUCE and pluginval release notes come from upstream tag/changelog files read during review. All
publication dates below are fixed dates on or before 2027-01-01. Pins are **not** edited by the implementer (D-019, DR-02,
DR-07 and `R-043` govern bumps).

| Component (pin location) | Pinned version | Current release on 2027-01-01 (publication date) | Deprecation / security notices and disposition |
|---|---|---|---|
| JUCE (`cmake/Dependencies.cmake:53`) | 9.0.3 (`be29c814…`) | **9.0.4** (2026-10-12) | 9.0.4 `CHANGE_LIST` adds `"Added protection against malformed String input"`, MessageManagerLock and MIDI-disconnection fixes. Tag pin also checked only by bootstrap (`R-043`). F-08 / `R-043`. |
| Catch2 (`cmake/Dependencies.cmake:49`) | v3.16.1 (`08092139…`) | tag/commit pinned (no float) | Test-only; fetched by tag with bootstrap commit assertion (`R-043` pin-tag exposure). |
| nlohmann/json (`cmake/Dependencies.cmake:6`) | 3.12.0 | **3.12.0** (no drift) | Current; exceptions wrapped into `ValidationError` (`plugin state: ...`). |
| ONNX Runtime (`cmake/Dependencies.cmake:11`, lock `:14`) | 1.31.0 | **1.32.0** (2026-11-13) | D-002 archive hashes and `SINGVST_ORT_VERSION` tied to 1.31.0; upgrade requires planning pin amendment (`R-043`). |
| pluginval (`ENVIRONMENT.md`, `ci.yml`) | 1.0.4 | **2.0.0** major line released (1.0.4 pinned) | pluginval 2.0.0 CHANGELIST deprecates the flat `--validate` CLI flag (planned removal); 1.0.4 unaffected and our flags are 1.0.4-form. Pin drift `R-043`. Windows exit 127 is runner `unzip` regression, not pluginval. |
| CMUdict (`third_party/cmudict`) | `74790861…` | vendored commit | Vendored by design (C-016), frozen file hash `81917843…`; never auto-updated. |
| CMake / Compilers (`ENVIRONMENT.md`) | CMake ≥ 3.22 (3.28.3), GCC 13.3 / MSVC | CI runner toolchains | CI-pinned; continuation sandbox limitation recorded in §2.2 (no pin change). |
| Python (`ENVIRONMENT.md`) | 3.12 (`python3.12`) | Python 3.12 line | Sandbox interpreter used is `/usr/local/bin/python3` = 3.12.12 (`/usr/bin/python3` is 3.11.2 and unused). |
| numpy (`requirements-lock.txt:12`) | 1.26.4 | **2.6.0** (2026-12-28) | Major drift held by D-019 lock and RVC compatibility; DR-07 only (F-09 / `R-043`). |
| scipy (`requirements-lock.txt:27`) | 1.13.1 | **1.18.1** (2026-08-21) | Owner T-P20 log showed DeprecationWarnings (`scipy.ndimage.morphology`, `aifc`/`audioop`/`sunau`); bumps via DR-07 lock regen only (`R-043`). |
| onnx (`requirements-lock.txt:13`) | 1.23.2 | **1.24.0** (2026-12-18) | Locked for export parity (`R-050`, D-019). |
| pytest (`requirements-lock.txt:22`) | 9.1.1 | **9.2.0** (2026-10-27) | Must stay 9.1.1 per D-044 (`requirements-mutate.txt` asserts 9.1.1 after install). |
| nbformat (`requirements-lock.txt:11`) | 5.10.4 | **5.11.1** | Lock-pinned (D-019). |
| mido (`requirements-lock.txt:9`) | 1.3.3 | **1.3.3** (current) | Current. |
| ml_dtypes (`requirements-lock.txt:10`) | 0.5.4 | **0.7.0** | Lock-pinned transitive dep; D-019 policy. |
| flatbuffers (`requirements-lock.txt:4`) | 25.12.19 | **26.12.11** | Lock-pinned major drift; D-019 policy. |
| soundfile (`requirements-lock.txt:29`) | 0.13.1 | **0.14.0** | Lock-pinned minor drift. |
| pyworld (`requirements-lock.txt:23`) | 0.3.5 | **0.3.6** | Lock-pinned patch drift. |
| protobuf (`requirements-lock.txt:19`) | 7.36.2 | **7.37.1** | Lock-pinned drift. |
| setuptools / pip (`requirements-lock.txt:28,16`) | 84.1.0 / 26.2.1 | **84.2.1 / 26.3.1** | T-P21 pip-audit green on CI `repo` (`25425f2`); setuptools bump procedure is DR-07 (already applied once). |
| coverage (`requirements-mutate.txt:4`) | 7.17.0 | **7.18.1** (2026-12-27) | Intentional S-REVIEW/D-044 pin 7.17.0 (`R-043` pin policy). |
| mutmut (`requirements-mutate.txt:10`) | 3.8.1 | **3.10.0** (2026-12-02) | D-044 pins 3.8.1 and spike format; not substituted mid-step. |
| huggingface_hub (`ENVIRONMENT.md`) | 0.36.2 / 2.2.0 / 2.8.0 | **2.9.0** | 0.36.2 lock venv, 2.2.0 download venv (`hf download` flags), 2.8.0 HF Jobs API (`C-076`) — bumps only by amendment (`R-043`). |
| RVC (`ENVIRONMENT.md`) | commit `81eed5e8f68b…` | pinned commit | C-001 commit pin and HF revision `e6d0c1a…` (`DR-02`, C-032); never floated. |
| GitHub Actions (`ci.yml`) | checkout v7, setup-python v7, upload-artifact v7, download-artifact v8 | pinned majors | T-061 enforced on remote CI; no workflow edit permitted. |

## Findings

Every row has a Global Rule 4 severity, a `file:line`, and a fix commit or `R-###`. **No Critical/High finding is open.**

| ID | Severity | `file:line` | Finding | Fix commit or `R-###` |
|---|---|---|---|---|
| F-01 | Low | python/singvst_train/rvc_files.py:67 | `latest_weights` joined untrusted `exp_name` without bare-name containment, allowing `../escape` traversal outside `assets/weights` (confirmed pre-fix; guard at lines 67-68; T-P24/T-P27 pass unchanged, negative frozen regression test proposed per D-042) | 6816a0aaf1ce2ee6ef37633d3fe6176b88ace61b (guard first added in `0949edf9eb7c3dafc3cf63b4791c60c7cf60af48`; docstring bytes restored exactly in `6816a0a`) |
| F-02 | Low | python/singvst_train/rvc_files.py:68 | New guard's `raise ValueError` statement is uncovered by existing frozen tests (only missed line of `rvc_files.py` at 98%); frozen tests are planning-side under D-042 | R-121 |
| F-03 | Medium | python/singvst_train/cli.py:44 | Subcommand handler bodies (`cli.py` lines 44-146) unexercised by local non-torch suite (`cli.py` line coverage 55%, 86/190 missed) | R-121 |
| F-04 | Medium | python/singvst_train/prepare.py:122 | Optional de-reverb branch and error handling (`prepare.py` lines 122-142) uncovered (`prepare.py` 85% line coverage; RUN 5 used `dereverb: no`) | R-121 |
| F-05 | Low | python/singvst_train/pipeline.py:91 | Validation and generic cleanup branches (`pipeline.py` lines 62-63, 67, 91-96) uncovered (88% line coverage) | R-121 |
| F-06 | Low | python/singvst_train/export_rvc.py:10 | `export_rvc.py` (7% local marker-filtered coverage) and `evaluate.py` (14%) heavy paths rely on CI T-P19 and owner-run T-P20; trained-weight parity risk is separately registered | R-050 |
| F-07 | Low | python/singvst_train/rvc_files.py:1 | Stale docstring `"Stubs until plan step S-014"` on implemented functions, intentionally retained because T-P27 pins docstring text | R-121 |
| F-08 | Medium | cmake/Dependencies.cmake:53 | JUCE tag `9.0.3` trails current 9.0.4 (2026-10-12), which adds protection against malformed `String` input; tag resolution also relies on bootstrap commit check rather than commit-pinned FetchContent (`R-043`) | R-043 |
| F-09 | Low | python/requirements-lock.txt:12 | Locked Python pins trail current PyPI releases on 2027-01-01 (numpy 1.26.4 vs 2.6.0 of 2026-12-28; scipy 1.13.1 vs 1.18.1 of 2026-08-21; mutmut 3.8.1 vs 3.10.0 of 2026-12-02); intentional lock, changes only via DR-07/amendment | R-043 |
