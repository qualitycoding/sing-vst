# EXECUTION_LOG

| UTC time | Step | Attempt | Result (pass/fail/blocked) | Commit before this row | Note |
|---|---|---|---|---|---|
| 2026-10-24T12:39:43Z | S-000 | 1 | pass | 7f05d4e | no-root path (full tree skipped, CI-only plugin tests); host rows changed (see DEVIATIONS); T-060,T-061,T-062,T-P22,T-P27 pass; T-P21 passes after DR-07; core/asan/tsan trees built |
| 2026-10-24T12:54:32Z | S-001 | 1 | pass | 696e76a | run 40094856682 on 696e76a: cpp ubuntu-24.04 + windows-2022 build OK, ctest red (stubs), pluginval T-059 success on both; repo green except README claims (T-P23); sanitizers build, tests red; python-torch red (T-P19); python job still running at read time. Q-E7 re-check: JUCE 9.0.3 builds on both OSes on the impl branch |
| 2026-10-24T12:55:38Z | S-002 | 1 | pass | b319890 | T-001..T-018 pass; 43 other core tests still red (stubs) |
| 2026-10-24T12:56:21Z | S-003 | 1 | pass | a00f149 | T-019..T-027 pass; 34 core tests still red (later steps) |
| 2026-10-24T12:57:20Z | S-004 | 1 | pass | 09a02f6 | T-028..T-031, T-063 pass; 29 core tests still red (later steps) |
| 2026-10-24T12:59:51Z | S-005 | 1 | pass | fb6c152 | T-032..T-038 pass (core); T-034 with LOCPATH de_DE; T-038 TSan clean x3 with setarch -R and ASan clean; 23 core tests still red (later steps) |
| 2026-10-24T13:00:48Z | S-006 | 1 | pass | 06f0f43 | T-064..T-066, T-069 pass; clean under ASan+UBSan (4/4); 19 core tests still red (later steps). Running status persists across meta/sysex per D-031 (the oracle clears it; D-031 text followed, T-065 passes) |
| 2026-10-24T13:28:18Z | S-004 | 2 | pass | d0d6918 | T-031 fixed on windows-2022 by .gitattributes (CI run on d0d6918: T-001..T-041, T-063..T-066, T-069 pass on windows-2022; same on ubuntu) |
| 2026-10-24T13:28:18Z | S-007 | 1 | pass | d0d6918 | T-039..T-041 pass locally and in CI on ubuntu-24.04 and windows-2022 (explicit-path loading of onnxruntime.dll worked; DR-06 not needed) |
| 2026-10-24T13:47:00Z | S-008 | 1 | pass | c1aecb2 | T-042..T-047 pass locally (also under ASan+UBSan) and in CI on ubuntu-24.04 and windows-2022 (run 40098618880); research/spikes/s008-external-data/output.txt: external-data model rejected naming 'external data', original accepted, 3000-frame phrase = 2 guide parts, zeros only at SP >= 22 frames. Mid-step fixes: dangling Ort::TypeInfo view; spike that passed for the wrong reason (lessons recorded) |
| 2026-10-24T14:03:36Z | S-009 | 1 | pass | c27f619 | CI run 40099771798: T-001..T-052, T-063..T-071 pass on ubuntu-24.04 and windows-2022; sanitizers job green (ASan all core tests, TSan T-038/T-050/T-051/T-068); locally 61/61, ASan 61/61, TSan x3, T-050..T-052 x30 stable. T-053..T-058 (plugin) still red until S-011. core/src/stubs.cpp deleted |
| 2026-10-24T14:21:46Z | S-010 | 1 | pass | f299eb3 | T-P18 passes locally and in CI python job (run 40100954890: T-060 T-061 T-062 T-P18 T-P22 T-P27 pass; other toolkit tests red until S-012+); cpp both OSes 61 core tests green; sanitizers green; commit stamp re-stamps on incremental rebuild (verified); g++-11 build skipped (no-root, DEVIATIONS) |
| 2026-10-24T14:59:18Z | S-011 | 1 | pass | 981cba2 | CI run 40103923321: cpp ubuntu-24.04 and windows-2022 jobs succeeded in full (T-001..T-058 and T-063..T-071 pass, pluginval strictness 5 step green = T-059); sanitizers green; locally 67/67 in build-full under Xvfb, pluginval SUCCESS. docs/UNVERIFIED.md written |
| 2026-10-24T15:02:03Z | S-012 | 1 | pass | d875261 | T-P01..T-P15 (P13b with SINGVST_RENDER_BIN set), T-P25, T-P27 pass locally; prepare --help exits 0; prepare/provenance end-to-end smoke on synthetic audio ok. Still red (later steps): T-P16/P17 (S-016), T-P23 (S-018), T-P24 (S-014), T-P26 (S-015) |
| 2026-10-24T15:27:32Z | S-012 | 2 | pass | 41b2636 | CI run 40105798141 python job: T-P01..T-P15, T-P18, T-P22, T-P25, T-P27 and T-060..T-062 pass; T-P16 T-P17 T-P23 T-P24 T-P26 red (steps S-016, S-018, S-014, S-015) |
| 2026-10-24T15:27:32Z | S-013 | 1 | pass | 41b2636 | T-P19 (both functions) passes locally and in CI python-torch (run 40105798141); parity 3e-7 at 1/7/200/600 frames, 2e-7 vs RVC infer with noise zeroed; hf-revision e6d0c1a17da07c33557852f9dfa2bd44cc75737d recorded in plan/ENVIRONMENT.md. Mid-step correction: trace baked in the example length (lesson recorded) |
| 2026-10-24T15:28:04Z | S-014 | 1 | pass | a03d227 | T-P24 and T-P25 pass locally (27 passed in the lock venv; still red: T-P16/P17 S-016, T-P23 S-018, T-P26 S-015). rvc-files and rvc-train-command run; export --exp-name now delegates to latest_weights |
| 2026-10-24T15:30:59Z | S-015 | 1 | pass | 9911c31 | T-P26 and T-P25 pass locally. Dry run with stand-in resemblyzer/whisper on the fixture voice: 100 renders, report.json (exactly REPORT_KEYS), spread.json (5 values per metric), sidecar (params/seeds per D-035), verdict.json; status 'invalid: f0: only 7 scored F0 frames in phrase p2 (repeat 0)' as accepted for the dry run. GATE-G-005.md written; HALTED at G-005 (S-016 onward wait) |


### S-016 `tools/notebook_dryrun.py` output ($N)

```text
==== train_voice_colab.ipynb
(1) a full session runs every stage [train_voice_colab.ipynb]
  ok   stages run in order: ['split', 'prepare', 'rvc-preprocess', 'rvc-f0', 'rvc-features', 'rvc-files', 'train', 'export', 'render-bin', 'pack', 'evaluate']
  ok   no stop
  ok   commits.json records every stage
(3) editing params.json makes every stage run [train_voice_colab.ipynb]
  ok   second pass reran: ['split', 'prepare', 'rvc-preprocess', 'rvc-f0', 'rvc-features', 'rvc-files', 'train', 'export', 'render-bin', 'pack', 'evaluate']
(4) a train SessionEnd stops the session; the next one resumes at train [train_voice_colab.ipynb]
  ok   STOP set: 'start a new session'
  ok   train left no marker; stages run: ['split', 'prepare', 'rvc-preprocess', 'rvc-f0', 'rvc-features', 'rvc-files']
  ok   resumed at train: ['train', 'export', 'render-bin', 'pack', 'evaluate']
(5) failures and owner stops never escape guarded [train_voice_colab.ipynb]
  ok   RuntimeError -> 'failed: 9 boom'
  ok   Colab: budget.json has the session's end
  ok   OwnerAction -> 'owner: 9 fix the thing'
(7) GPU-hour accounting [train_voice_colab.ipynb]
  ok   gpu_hours 5.0 = sum of stage_hours {'evaluate': 1.0, 'export': 1.0, 'rvc-f0': 1.0, 'rvc-features': 1.0, 'train': 1.0}
  ok   budget-voice.json runs[1] = 5.0
  ok   prior 2.5 killed_hours 0.0
  ok   11 hours lines match and voice = platform + 2.5
  ok   a heartbeat during the train stage records its elapsed time: [1.0]
  ok   unended session still counted: gpu_hours 5.0
(8) budget stop in the train stage [train_voice_colab.ipynb]
  ok   stage completed from the snapshot (STOP_REASON '')
  ok   stopped_by_budget = 10
  ok   <exp>.pth was copied from the snapshot
  ok   no snapshot -> 'budget: no checkpoint'
(10) owner stops in cells (3) and (4e) [train_voice_colab.ipynb]
  ok   PLATFORM_EXPECTED mismatch -> OwnerAction and `owner: 3 `
  ok   changed params -> OwnerAction and `owner: 4e `
==== train_voice_kaggle.ipynb
(1) a full session runs every stage [train_voice_kaggle.ipynb]
  ok   stages run in order: ['split', 'prepare', 'rvc-preprocess', 'rvc-f0', 'rvc-features', 'rvc-files', 'train', 'export', 'render-bin', 'pack', 'evaluate']
  ok   no stop
  ok   commits.json records every stage
(2) end_session, then restore into a fresh root: only render-bin and evaluate run [train_voice_kaggle.ipynb]
  ok   stages run after the restore: ['render-bin', 'evaluate']
  ok   RESTORED_FROM holds the restored tar's hash
(3) editing params.json makes every stage run [train_voice_kaggle.ipynb]
  ok   second pass reran: ['split', 'prepare', 'rvc-preprocess', 'rvc-f0', 'rvc-features', 'rvc-files', 'train', 'export', 'render-bin', 'pack', 'evaluate']
(4) a train SessionEnd stops the session; the next one resumes at train [train_voice_kaggle.ipynb]
  ok   STOP set: 'start a new session'
  ok   train left no marker; stages run: ['split', 'prepare', 'rvc-preprocess', 'rvc-f0', 'rvc-features', 'rvc-files']
  ok   resumed at train: ['train', 'export', 'render-bin', 'pack', 'evaluate']
  ok   state.tar written by end_session
  ok   first session entry has end and seq: 1
  ok   resumed at train: ['train', 'export', 'render-bin', 'pack', 'evaluate']
(5) failures and owner stops never escape guarded [train_voice_kaggle.ipynb]
  ok   RuntimeError -> 'failed: 9 boom'
  ok   Kaggle: state.tar written after a failure
  ok   state.tar holds the budget files
  ok   OwnerAction -> 'owner: 9 fix the thing'
(6) RESUME rules raise the D-035 messages [train_voice_kaggle.ipynb]
  ok   RESUME with no state.tar: "3 RESUME is True but no previous output is attached: attach the previous version's output (Add Input -> Your Work)"
  ok   RESUME with no state.tar: prints an `owner: 3 ` line
  ok   no RESUME with a state.tar: '3 a previous state.tar is attached (/tmp/nbdry-y311hnds/kaggle/input/prev/state.tar): set RESUME = True'
  ok   no RESUME with a state.tar: prints an `owner: 3 ` line
(7) GPU-hour accounting [train_voice_kaggle.ipynb]
  ok   gpu_hours 5.0 = sum of stage_hours {'evaluate': 1.0, 'export': 1.0, 'rvc-f0': 1.0, 'rvc-features': 1.0, 'train': 1.0}
  ok   budget-voice.json runs[1] = 5.0
  ok   prior 2.5 killed_hours 0.5
  ok   11 hours lines match and voice = platform + 3.0
  ok   a heartbeat during the train stage records its elapsed time: [1.0]
  ok   unended session still counted: gpu_hours 5.0
(8) budget stop in the train stage [train_voice_kaggle.ipynb]
  ok   stage completed from the snapshot (STOP_REASON '')
  ok   stopped_by_budget = 10
  ok   <exp>.pth was copied from the snapshot
  ok   no snapshot -> 'budget: no checkpoint'
(9) prune skips logs/<exp> once and keeps it afterwards [train_voice_kaggle.ipynb]
  ok   logs/<exp> not restored
  ok   pruned-<exp> marker written
  ok   restarted training: ['rvc-preprocess', 'rvc-f0', 'rvc-features', 'rvc-files', 'train']
  ok   second restore keeps logs/<exp>
(10) owner stops in cells (3) and (4e) [train_voice_kaggle.ipynb]
  ok   PLATFORM_EXPECTED mismatch -> OwnerAction and `owner: 3 `
  ok   changed params -> OwnerAction and `owner: 4e `

0 failure(s)
```
| 2026-10-24T18:45:21Z | S-016 | 1 | pass | 1312749 | T-P16, T-P17, T-P22 pass locally and in CI (run 40121078176: python job passes every T-P test except T-P23 = S-018; repo job passes T-060..T-062, T-P21, T-P22, T-P27); tools/notebook_dryrun.py 57/57 ok for both notebooks (output above); real split/prepare/pack stages and helper scripts also run locally; g++-11 build skipped (no root) |
| 2026-10-24T18:46:20Z | S-017 | 1 | blocked-on-gate | 6cffb4c | GATE-G-004.md raised for RUN 1 (Colab, EXPECTED_COMMIT 6cffb4c5c06a1e0fcf362be0186b6c1eb19cccb7, EPOCHS 200, VOICE myvoice, ledger 0.0 h); halted at G-004 |
| 2026-10-30T23:25:08Z | AM-01 | 1 | pass | bb5b327 | Amendment 01 merged (bb5b327): plan/PROTOCOL_EXCERPTS.md regenerated at b361dab (v3.6, 13 sections incl. Rule 14, 1.3.6, 1.5, 3.8, 4.7); HANDOFF.md names v3.6/D-041 and restates Rules 6 and 14; state.json protocol_version 3.6 |
| 2026-10-30T23:25:08Z | AM-02 | 1 | pass | bb5b327 | environment class **stable** (research/spikes/env-class/output.txt): /tmp and ../ markers and a detached background process survived across tool calls; files from 2026-10-24 still present; host up since 2026-10-05. Protocol 1.5 [ephemeral] does not apply |
| 2026-10-30T23:25:08Z | AM-03 | 1 | pass | bb5b327 | push cadence: tools/save.sh retries with 2/4/8/16 s backoff and fails unless ls-remote equals HEAD; tools/turn_end_check.sh compares ls-remote with HEAD; impl remote = local bb5b327, gen remote = local 09b9a1d |
| 2026-10-30T23:33:01Z | AM-04 | 1 | pass | 75a228b | Rule 14 audit (reviews/RULE14_AUDIT.md): 2 load-bearing swallowed failures fixed (notebook cell 4 `|| true` on uv uninstall; plugin resample worker `catch (...) { continue; }` now reports Failed + lastError); 11 other catch/except sites justified; 36 numeric-threshold tests mapped to gating CI steps; dry run 57/57, T-P16/T-P17, ctest full tree 67/67 |
| 2026-10-30T23:33:57Z | AM-05 | 1 | pass | f439a01 | tools/check_postconditions.py: 78/78 post-conditions of S-000..S-016 (and the open G-004) hold; negative control with HOME=/tmp/nohome exits 1 with 3 FAIL lines (the check can fail) |

### AM-05 `tools/check_postconditions.py` output (2026-10-30T23:33:57Z)

```text
ok   S-000  .checkpoints/state.json phase impl, stores recorded
ok   S-000  .git/singvst-trailers
ok   S-000  EXECUTION_LOG.md
ok   S-000  DEVIATIONS.md
ok   S-000  ../store-lessons/.git
ok   S-000  ../store-knowledge/.git
ok   S-000  ../rvc/.git
ok   S-000  ../hosts-now.txt
ok   S-000  ../rvc at 81eed5e
ok   S-000  $HOME/deps/JUCE/modules
ok   S-000  $HOME/deps/Catch2/src
ok   S-000  $HOME/deps/ort/lib/libonnxruntime.so.1.31.0
ok   S-000  ../build-core/tests/cpp/singvst_tests
ok   S-000  ../build-asan/tests/cpp/singvst_tests
ok   S-000  ../build-tsan/tests/cpp/singvst_tests
ok   S-000  ../build-full/tests/cpp/singvst_plugin_tests
ok   S-000  ../venv-lock/bin/python
ok   S-000  EXECUTION_LOG.md has a pass row for S-000
ok   S-000  EXECUTION_LOG.md has a pass row for S-001
ok   S-002  EXECUTION_LOG.md has a pass row for S-002
ok   S-003  EXECUTION_LOG.md has a pass row for S-003
ok   S-004  EXECUTION_LOG.md has a pass row for S-004
ok   S-005  EXECUTION_LOG.md has a pass row for S-005
ok   S-006  EXECUTION_LOG.md has a pass row for S-006
ok   S-007  EXECUTION_LOG.md has a pass row for S-007
ok   S-008  EXECUTION_LOG.md has a pass row for S-008
ok   S-009  EXECUTION_LOG.md has a pass row for S-009
ok   S-010  EXECUTION_LOG.md has a pass row for S-010
ok   S-011  EXECUTION_LOG.md has a pass row for S-011
ok   S-012  EXECUTION_LOG.md has a pass row for S-012
ok   S-013  EXECUTION_LOG.md has a pass row for S-013
ok   S-014  EXECUTION_LOG.md has a pass row for S-014
ok   S-015  EXECUTION_LOG.md has a pass row for S-015
ok   S-016  EXECUTION_LOG.md has a pass row for S-016
ok   S-002  core/src/lyrics.cpp
ok   S-002  core/src/g2p.cpp
ok   S-002  core/src/align.cpp
ok   S-003  core/src/synthesis.cpp
ok   S-004  core/src/voice.cpp
ok   S-004  core/src/sha256.cpp
ok   S-005  core/src/playback.cpp
ok   S-006  core/src/midifile.cpp
ok   S-007  core/src/random.cpp
ok   S-007  core/src/ort_runtime.cpp
ok   S-007  core/src/resample.cpp
ok   S-008  core/src/guide_engine.cpp
ok   S-008  core/src/converter_engine.cpp
ok   S-009  core/src/render.cpp
ok   S-009  core/src/take_cache.cpp
ok   S-009  core/src/stubs.cpp deleted
ok   S-008  research/spikes/s008-external-data/output.txt
ok   S-008  research/spikes/s008-external-data/run.sh
ok   S-010  cli/main.cpp
ok   S-010  cli/CMakeLists.txt
ok   S-010  cli/git_commit.cmake
ok   S-010  singvst-render without arguments exits 2 with usage
ok   S-011  plugin/PluginProcessor.cpp
ok   S-011  plugin/PluginEditor.h
ok   S-011  plugin/PluginEditor.cpp
ok   S-011  docs/UNVERIFIED.md
ok   S-012  python/singvst_train/prepare.py bodies implemented (5)
ok   S-012  python/singvst_train/pipeline.py bodies implemented (3)
ok   S-012  python/singvst_train/provenance.py bodies implemented (2)
ok   S-012  python/singvst_train/metrics.py bodies implemented (8)
ok   S-012  python/singvst_train/pack.py bodies implemented (1)
ok   S-012  python/singvst_train/security.py bodies implemented (1)
ok   S-012  python/singvst_train/cli.py bodies implemented (2)
ok   S-013  python/singvst_train/export_rvc.py bodies implemented (4)
ok   S-013  plan/ENVIRONMENT.md records the Hugging Face revision
ok   S-014  python/singvst_train/rvc_files.py bodies implemented (4)
ok   S-015  python/singvst_train/evaluate.py bodies implemented (2)
ok   S-015  GATE-G-005.md answered
ok   S-016  notebooks/train_voice_colab.ipynb: nbformat 4, 19 code cells, no outputs
ok   S-016  notebooks/train_voice_kaggle.ipynb: nbformat 4, 19 code cells, no outputs
ok   S-016  tools/notebook_dryrun.py
ok   S-016  EXECUTION_LOG.md
ok   S-017  GATE-G-004.md pins a 40-hex EXPECTED_COMMIT and the Colab link
ok   all    lessons/ and knowledge/ pass tools/check_schema.py

78/78 post-conditions hold
```
| 2026-10-30T23:39:11Z | AM-06 | 1 | pass | b78a203 | 1.3.6: research/spikes/pin-check: 65/65 pins exist (git tags = pinned commits, cp312 cu128/cpu torch wheels, PyPI files, release assets, HF revision); research/spikes/notebook-commands: every GPU-free notebook command ran with uv 0.13.1 (exit 0); GPU-only invocations: torch 2.7.1 APIs doc+source verified (C-069), nvidia-smi field names not in NVIDIA's doc (C-068) -> cell (4c) checks --help-query-* first (1.3.6 rule 4) and (10a) reads GPU name/memory from torch; claims C-068..C-071 + knowledge items; dry run 57/57, T-P16/T-P17 |
| 2026-10-30T23:39:59Z | AM-07 | 1 | pass | 0758d2b | reviews/DEVIATION_AUDIT.md: 87 changed files matched to planned Outputs or DEVIATIONS rows; one missing entry (cli/git_commit.cmake, S-010) added with a kind:process lesson; pins differ from plan/ENVIRONMENT.md only in the logged setuptools DR-07 change; ci.yml unchanged |
| 2026-10-31T10:53:28Z | AM-08 | 1 | pass | b068b07 | premortem/ASSUMPTION_AUDIT.md: every A-###, the key D-### premises, single-source claims and frozen-test premises have a verdict; falsified: A-016/D-036 (implementer host and no-root premises), D-012/C-003 (second noise source), C-048 detail; 4 lessons, 2 superseding knowledge items (+ C-003 item superseded by the SineGen item); amendments recorded as D-043 |
| 2026-10-31T17:02:08Z | AM-02.merge | 1 | pass | 4834214 | Amendment 02 (gen 657cb17, plan/AMENDMENT-02.md, D-042..D-044) merged as 4834214: S-REVIEW, S-ADVERSARIAL, S-MUTATE before S-017; Rule 14 post-conditions on S-017..S-KNOW; mutation baseline (research/spikes/mutmut/output.txt) and coverage spike (research/spikes/coverage/output.txt); round 7 (R-119..R-121), cold read 15; local suite after merge: T-P22 passes again, only T-P23 (S-018) fails |
| 2026-10-31T17:02:08Z | AM-09 | 1 | pass | 4834214 | notebook changed in AM-04, so GATE-G-004.md archived as GATE-G-004.run1.1.md (no response, no limit consumed) and re-issued pinned to `48342143e0177561286d656edb119254044b7d0a` (RUN 1, Colab, other values unchanged); raw notebook at the pin HTTP 200 |
| 2026-10-31T17:02:08Z | AM-10 | 1 | pass | 4834214 | records: this row, DEVIATIONS row for D-041, checkpoint amendments 01 complete and 02 merged; tools/check_postconditions.py exits 0 |
| 2026-11-02T14:15:19Z | S-LISTEN/G-001 | 1 | blocked | 34b4c264a8a5d63e9a9e45eb14b58c741aa661b7 | listening/G-001/round-001/result.json | Complete G-004 hosted-GPU training/evaluation renders, augment existing G-001 in S-017, then resume the existing post-G-001 step. |
| 2026-12-29T00:46:05Z | S-017 | 2 | pass | d471573 | G-004 run1.2 failed: response recorded verbatim (archived GATE-G-004.run1.2.md); dl_pretrained fixed to two hf download calls in tools/notebook_cells/c05_assets.py and both notebooks regenerated (commits f9d919b..d471573; intermediate API push transcription lines corrected in fadd06d and d471573, remote SHA-256 verified equal to local build: colab ce1ced25, kaggle d2d1934e); pushed via GitHub MCP push_files (no git push credential in sandbox), local reset to remote per PK-49; notebook_dryrun exit 0, T-P16/T-P17 4 passed, FROZEN 93 OK; ledger results/myvoice/ledger.json issue run1.2 (platform_hours 0.0 from budget-voice: none); lesson L-20261229T003519Z-hf-include-takes-one-pattern; GATE-G-004.md re-issued RUN 1 pinned to d47157338e873ece35e31ce6eece4e037c34a395 (1 of 3 failed: re-issues) |
| 2026-12-29T09:24:43Z | S-017 | 3 | pass | 3acf087 | switch-platform: kaggle + budget-voice: none handled: ledger updated first (issue run1.3, run 1 colab, switch_to kaggle, platform_hours 0.0 from previous colab ledger value; totals colab 0.0 kaggle 0.0 unlogged 0.0 total 0.0); Colab gate archived verbatim as GATE-G-004.run1.3.md; Kaggle RUN 2 GATE-G-004.md issued pinned to 3acf08798f3f7b20e0fa71561844e23ea16225d2 (notebooks identical to d471573, Kaggle sha256 d2d1934e verified by curl; RUN 2, VOICE myvoice, RESUME False, PLATFORM_EXPECTED kaggle, PRIOR_VOICE_GPU_HOURS 0.0, KILLED_HOURS 0.0, EPOCHS 200) |
| 2026-12-29T21:35:50Z | S-017 | 4 | pass | c3a7883 | G-004 RUN 2 `failed: 6` response (Version 3 cancelled by backend after 192.8s, exit 137 after RVC assets ready; `hours-used: none`, three `no-gpu`) recorded verbatim in GATE-G-004.run2.1.md; low-memory notebook fix pushed (HF_HUB_DISABLE_XET=1, --max-workers 2 in c05_assets.py; OMP/MKL_NUM_THREADS=2 in c06_checks.py; commits 168c10e and c3a7883, all remote SHA-256s verified equal to local build); ledger updated with issue run2.1 (platform_hours 0.0, kaggle 0.0, colab 0.0, unlogged 0.0, total 0.0); GATE-G-004.md re-issued for Kaggle RUN 2 pinned to c3a78832e81138c2e6b8149b1c12808902057d4e (RESUME False, KILLED_HOURS 0.0, PRIOR_VOICE_GPU_HOURS 0.0; 1 of 3 RUN 2 failed: re-issues used); lesson L-20261229T213550Z-kaggle-exit-137-download-memory |
| 2026-12-29T22:07:30Z | S-017 | 4 | pass | f0cc115 | recorded platform lessons and reference doc (no gate/notebook change, G-004 stays pinned to c3a7883): docs/TRAINING_PLATFORMS_LESSONS.md plus lessons for Colab terms-flag closure and switch-platform rule (L-20261229T220700), Kaggle GPU verification/Save & Run All/quota units/log noise (L-20261229T220701), cell (2a) default-parameter owner: 3 stop (L-20261229T220702), and exit-137 /tmp system-disk diagnosis with Version 5 falsification of Xet-only fix (L-20261229T220703, updated L-20261229T213550Z); check_schema.py all entries valid |
| 2026-12-29T22:14:42Z | S-017 | 5 | pass | ee7e077 | G-004 RUN 2 `failed: 5` response (Version 5 cancelled after 182.5s exit 137 during pretrained download on pin c3a7883; `hours-used: none`, two `no-gpu` for Versions 4-5) recorded verbatim in GATE-G-004.run2.2.md; /tmp pressure fix pushed: c03_helpers.py moves Kaggle RVC/VENV/LOCAL and TMPDIR/UV_CACHE_DIR/PIP_CACHE_DIR/HF_HOME to /kaggle/working (pack_state unchanged) plus df -h around archived() (commits cd8b638 and ee7e077; remote sha256 c03_helpers b1204a6b, kaggle ipynb 683ef365 verified equal to local build); ledger issue run2.2 appended (platform_hours 0.0, totals colab/kaggle/unlogged/total all 0.0); GATE-G-004.md re-issued Kaggle RUN 2 pinned to ee7e077434ceb5263bdb2ed178e5484458e1c830 (RESUME False, KILLED_HOURS 0.0, PRIOR_VOICE_GPU_HOURS 0.0; 2 of 3 RUN 2 failed: re-issues used, 1 left) |
| 2026-12-30T00:40:50Z | S-017 | 5 | pass | e96a07d | recorded Version 6 falsification and CPU control results (no gate/notebook change; G-004 stays open at run2.2 pin ee7e077, failed: budget still 2 of 3 used): Version 6 df showed 2.5 TB free on / and 11 GB free on /kaggle/working so /tmp disk hypothesis falsified; CPU curl test died silently at 1.72 GiB of 30 GiB cgroup memory with memory.events all 0 (RAM OOM falsified); 3x440MB non-RVC BERT HF downloads at same 20MB/s on same xet-bridge CDN all survived -> treated as RVC-pretrained-weight policy/network enforcement like Colab terms flag; non-evasion boundary and Kaggle Support / plan-amendment options recorded; updated docs/TRAINING_PLATFORMS_LESSONS.md, L-20261229T220703 follow-up and new lesson L-20261230T004050Z-rvc-pretrained-downloads-blocked-not-memory-or-disk |
| 2026-12-30T19:54:19Z | S-017 | 5 | pass | 0640936 | recorded HF CLI lesson L-20261230T195419Z-hf-cli-login-oauth-vs-token-jobs-write (no gate/notebook change; G-004 stays open at run2.2 pin ee7e077): hf auth login without --token starts browser OAuth (auth.type oauth, oauth-<user> name) lacking job.write despite working jobs-artifacts bucket upload; pass --token explicitly and verify HfApi().whoami() auth type + job.write; python -m huggingface_hub.cli.hf PATH fallback; preset=custom prefill and classic Write token fallback; check_schema.py all entries valid |
| 2026-12-30T20:05:00Z | S-017 | 5 | pass | 862ca6d | HF Jobs smoke test PASSED on owner machine (job 6b35614196fdc27e8a61095a, cpu-basic $0.01/h, timeout 15m): after fixing OAuth-vs-token trap via explicit --token login (whoami auth.type access_token, job.write True with original fine-grained token), all 24 RVC pretrained/pretrained_v2 files (2.40 GB) downloaded via plain urllib inside the job in 16.5s with disk free 364.9 GiB and SMOKE OK; G-004 stays open at run2.2 pin ee7e077 (failed: budget 2 of 3, 1 left); next step is Amendment 03 on gen branch via separate planning session then switch-platform: hf_jobs (RUN 3); appended section 7 to docs/TRAINING_PLATFORMS_LESSONS.md |
| 2026-12-31T00:36:44Z | S-017 / AM-03 | 1 | pass | 78fc89c | merged gen Amendment 03 (5b100c4) into impl via conflict-prepared helper branch PR merged with --merge (verified locally that resulting git tree equals locally merged/tested tree; ancestry retains 5b100c4 and .checkpoints from impl): kept .checkpoints from impl, merged claims.py C-068..C-071 + C-072..C-076 and regenerated claims.json/knowledge (74 claims) and PLAN.md via plan.py + status.py READY (T-P22 passes); implemented non-frozen tools/hf_job_common.py, tools/hf_jobs_runner.py (run/canary/report, D-045 live budget, budget-job lines, immutable early manifests, final-hashes.json coverage, upload/out tars and sidecars), tools/hf_jobs_runner_dryrun.py (10 offline scenarios, 0 failures) and tools/test_hf_jobs_runner.py (10 passed); extended tools/check_postconditions.py on impl for HF gate/ledger/runner/artifacts; tests: T-P16/T-P17 4 passed, notebook_dryrun 0 failures, T-060/T-061/T-062/T-P22/T-P27 all pass, FROZEN manifest 93/93 OK, check_schema.py all entries valid; check_postconditions S-017 rows all ok (remaining 14 FAILs only original-host ../stores/deps/build/venv artifacts absent in fresh sandbox); DEVIATIONS 2 reconciliation rows added; G-004 still open at run2.2 pin ee7e077 awaiting owner switch-platform response |
| 2027-01-01T19:10:00Z | S-017 | 4 | pass | 7784e1e | processed formal consent response for RUN 5 (ledger run5.4 committed FIRST at 7784e1e: job 6b37e4e68ed4b5948fa403cc COMPLETED 3490/36000 = 0.9834 h -> hf_jobs = total 3.0836 h, replay_ledger = 30836 units); upload tar sha256 (implementer-computed on attachment) 508de313fb56155e675d81937ab33fb882b8ae4d44f5bf438daa7eaf0379c11d with owner sha256sum -c OK on both tars; final-hashes.json exact coverage (19 members) and all digests match; budget gpu_hours 1.5115 = sum sessions 1.5115 = budget-voice runs[5] 1.5115 (<1e-6) and per-session gpu_hours = sum stage_hours; metrics.judge(report, thresholds) == verdict.json (all=false, status=unmeasured-default); provenance params.voice_name = training voice_name = myvoice-run5; all 4 session commits and all commits.json/stage_commits commits ancestors of origin/impl; train in session stages_run; T-P20 junit pass (1 test 0 fail/err/skip); all sessions have end; prior fields match run5 ledger prior=0.0; HF hf-jobs.json reconciliation ok (4 earlier Jobs terminal matching responses, final Job provisional RUNNING superseded by COMPLETED 3490 report); committed 20 non-audio files to results/myvoice/run5, archived G-004 to GATE-G-004.run5.4.md and wrote GATE-G-001.md |
| 2027-01-01T19:38:00Z | S-017 | 4 | pass | 7803b5f | G-001 answered `proceed` by owner; copied verbatim into `GATE-G-001.md` `## Response` and committed FIRST on its own before any S-018 action (commit `7803b5f0999f020a7800c531da24413333f1fd32`, verified remote `## Response\nproceed` and all pre-Response bytes unchanged vs `007ebd4`); `eval/thresholds.json` unchanged (unmeasured defaults bind per G-001 `proceed`, `verdict.json` kept unchanged, no `verdict.bound.json`); S-017 complete (RUN 5 `report.status: measured`, T-P20 owner-run PASS recorded once, ledger total 3.0836 h, 20 upload files committed and final-hashes verified); `.checkpoints/state.json` updated locally S-017 complete / S-018 active (checkpoint state kept local via MCP push flow as in prior S-017 commits) |
| 2027-01-01T19:38:00Z | S-018 | 1 | pass | 7803b5f | wrote `README.md` (test-cited `## What it does` 8 bullets, source build and manual VST3 bundle install with COPY_PLUGIN_AFTER_BUILD FALSE, notebooks + D-045 HF Jobs runner paths on `main` and privacy/secret rules D-035/D-045, `## Limits and care` covering take cache `<user application data>/sing-vst/takes` and R-017 loss of exact recall on delete, R-028 short-section/constant-tempo/one-render-per-edit guidance, red T-P21 meaning and owner DR-07 clean-venv regeneration/full-suite procedure noting DR-07 already applied once for setuptools, G-001 `proceed` and unmeasured-default verdict state); generated `docs/PARAMETERS.md` (5 rows) via new `tools/gen/parameters.py` (exact S-018 regex, declared `std::array<ParamSpec, 5>` count check); wrote `THIRD_PARTY_NOTICES.md` (6 `^## ` components, openvpi omitted as unused, full pinned licence texts fetched from pinned upstream URLs, TIGER personal non-commercial restriction only, licence blocks indented 4 spaces so `grep -c '^## '`=6); extended non-frozen `tools/check_postconditions.py` with S-018 rows (all S-017 and S-018 rows ok); T-P22, T-P23, T-060, T-061, T-062, T-P27 all pass locally; logged ordering DEVIATION row 54 for deferred S-REVIEW/S-ADVERSARIAL/S-MUTATE (to run before S-019); remote CI `007ebd4` inspected: `repo` non-P23 checks + T-P21 pip-audit and ubuntu cpp/sanitizers/python-torch green, T-P23 red pre-S-018 (now fixed), Windows pluginval T-059 failure noted for S-019 |
| 2027-01-01T19:55:00Z | S-018 | 1 | pass | 25425f2 | pushed README.md, docs/PARAMETERS.md, tools/gen/parameters.py, THIRD_PARTY_NOTICES.md in commit `25425f22a9a1a6ec17c14531e567fe9fab76f94a` and verified all four remote byte contents equal local (`sha256` match); remote CI `repo` on `25425f2` COMPLETED SUCCESS (T-060/T-061/T-062/T-P22/T-P23/T-P27 and T-P21 pip-audit all pass); investigated recurring Windows `pluginval` T-059 failure via public check-run annotations (logs API/HTML require login: 403/404) and pluginval 1.0.4 source + zip inspection + `actions/runner-images#15504`: confirmed external `unzip` removal regression on `windows-2022` GitHub runner image (step exit 127 in 1.0 s, ctest 67/67 green, Ubuntu pluginval green, pluginval itself exits 1 on failure); workflow not modified; full root-cause record in DEVIATIONS row 56 |
| 2027-01-01T21:40:00Z | S-REVIEW | 1 | pass | 6816a0a | produced `reviews/CODE_REVIEW.md` (four area sections, findings table all with severity/file:line/fix commit or R-###, no Critical/High open); measured coverage.py 7.17.0 table quoted from command (`31 passed`, TOTAL 56%, cli 55%); C++ gcov `--coverage` unavailable locally (no cmake, GCC 12.2, no root — disclosed, substituted ASan+UBSan probes and remote CI 67/67 ctest / sanitizers green); fixed Low `latest_weights` path traversal (`0949edf`/`6816a0a`, T-P24/T-P27 green) with two Rule 11 lessons; JUCE 9.0.3 vs 9.0.4 etc dependency currency table at 2027-01-01; reviewer tier substitution and environment gaps logged in DEVIATIONS |
| 2027-01-01T21:40:00Z | S-ADVERSARIAL | 1 | pass | 6816a0a | produced `reviews/ADVERSARIAL_REVIEW.md` (15 boundary rows covering every plan boundary plus A-011..A-016 assumptions) and 13 non-empty probe outputs under `research/spikes/adversarial/outputs/` (scripts committed, no binary/audio artifacts, T-062 green); all 12 C++ cases under `timeout 600` against ASan+UBSan core build exit 0 with zero sanitizer findings (exact 5000 vs 5001 note and 900.5 s limits probed); only confirmed break = Low `latest_weights` traversal, fixed and post-fix `ValueError` recorded; no Critical/High break open; local TSan/`singvst-render` binary gaps disclosed |
| 2027-01-01T21:40:00Z | S-MUTATE | 1 | blocked | 43fe8db | ran `tools/mutate.sh` (`mutmut 3.8.1` on pinned `pytest 9.1.1` venv, `pip check` clean) to completion `rc=0` (`--max-children 1` pinned CPU 0 logged in DEVIATIONS): 2302 mutants = 1175 killed + 12 timeout + 680 survived + 435 no tests; library aggregate **0.716** (<0.80) with pipeline 0.686 / prepare 0.638 / provenance 0.601 (<0.70) and `cli.py` **0.234** (<0.50); expected D-044 first-run HALT for planning amendment (D-042) with `reviews/MUTATION.md` `"tests to add"` table covering every survivor/no-tests mutant (`VERIFIED EXACT PARTITION` 680+435=1115) and raw stdout `reviews/mutate-output.txt`; targets not lowered and no frozen tests edited (FROZEN 93/93 OK); S-019 waits for the amendment and a passing S-MUTATE re-run |
