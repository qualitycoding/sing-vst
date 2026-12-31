<!-- STATUS: READY -->
**Status: READY** · profiles `software`, `computational` · claims 74 (corroborated 4, single-source 4, verified 66) · tests: C++ core 61, C++ plugin 6, Python 30 IDs, CI-only 1 (T-059) · steps 25 · gates 5 · risks 133 (Critical 15, High 36, Low 28, Medium 54) · pre-mortem rounds 8 · figures 0 (D-032) · assumption audit confirmed 27, falsified 5, unverifiable 16 · reviews 0/3 done (S-REVIEW, S-ADVERSARIAL, S-MUTATE) · protocol v3.6 (D-041)

# Execution plan — sing-vst

Read `HANDOFF.md` first. Every step uses the template of protocol 3.1. Steps run **one at a time, in plan order** (the order of the headings below; D-042) (they share
one branch, `.checkpoints/state.json`, `core/src/stubs.cpp` and `python/singvst_train/cli.py`); a later step may start only
when every step in its `Depends on` has passed. "Full suite" means: `ctest` in the core and full build trees, plugin tests
under `xvfb-run -a`, and `../venv-lock/bin/python -I -m pytest -q -m "not torch and not voice and not network"` with
`SINGVST_RENDER_BIN` set once S-010 is done — all green except tests whose step has not been reached (listed in
`EXECUTION_LOG.md` per attempt). On the no-root path of S-000 action 3, "locally" is waived for T-034 and the plugin
tests T-053…T-059 (the full tree is not built): the CI `test-summary` notice of D-036 is their evidence. Whenever a
`Done when` names a CI result ("in CI", or a test that is CI-only on the current path), the step's last action is: Save
(which pushes), then wait for and read that commit's CI run as D-036 says. "Save" means `bash tools/save.sh "<S-### …>" <paths>` (commit + push + `.checkpoints/state.json`, D-029).
Defaults for every step unless the step says otherwise:
- **On failure (default):** fix the implementation, never a frozen test (DR-04); re-run the full suite after any fix to
  shared code (PK-51); after three failed attempts on the same test write `BLOCKED.md` (test, logs, hypotheses) and halt.
- **Checkpoint (default):** `python3.12 tools/checkpoint.py --phase impl --subphase <S-###> --active-step <next step> --complete <S-###>
  --done-pending <S-###>`, append one row to `EXECUTION_LOG.md` (HANDOFF §Logs), then Save. Before any high-latency action
  (long build, CI wait, gate) set `--in-flight '{"op": "…"}'` and Save, and after it set `--in-flight null` and Save, so
  the pushed checkpoint always shows what was in flight (D-034); a Save with no other changed file names
  `.checkpoints/state.json` as its path (`save.sh` needs at least one).
- **Exclusive resources (default):** the workspace CPU for builds — one heavy build at a time (PK-43).

### S-000 Environment & access verification
- Tier: Haiku
- Profile: software
- Depends on: none
- Inputs: generation branch `gen-20261004T095012Z-singing-voice-vst-pitch-lyrics`; plan/ENVIRONMENT.md; plan/ASSUMPTIONS.md A-014; research/PRIOR_KNOWLEDGE.md (task tags, line 3)
- Actions: (every session first: if `origin/impl-gen-20261004T095012Z-singing-voice-vst-pitch-lyrics` exists, check it
  out instead of creating it, keep the existing logs, and re-run only the actions whose out-of-tree results are missing —
  `.git/singvst-trailers`, `../build-*`, `../venv-lock`, `../rvc`, `../store-*`, `$HOME/deps` — then follow HANDOFF §Resume).
  The repository root is this session's checkout of `qualitycoding/sing-vst` (every relative path in this plan starts
  there); its parent directory must be writable (all `../` paths live there); if it is not, write `BLOCKED.md`.
  1. Attach `qualitycoding/sing-vst`, `qualitycoding/Lessons` and `qualitycoding/knowledge` with push access through the
     session's repository tool and clone the stores with the clone command it returns, into `../store-lessons` and
     `../store-knowledge` (never a pasted token — PK-12). `gh` uses the session's preconfigured GitHub credential. Read-only
     probes (PK-17), each must succeed: `gh api repos/qualitycoding/<repo> --jq .permissions.push`
     prints `true` for all three; `gh api repos/qualitycoding/sing-vst --jq .default_branch` prints `main`;
     `gh api "repos/qualitycoding/sing-vst/actions/runs?per_page=1"` (Actions readable); `gh api
     "repos/qualitycoding/sing-vst/pulls?per_page=1"` (pull requests readable); check-run annotations readable (the CI result
     channel, D-036): take `gh api "repos/qualitycoding/sing-vst/commits/<generation branch head>/check-runs?per_page=1" --jq
     '.check_runs[0].id'` and read `check-runs/<id>/annotations`. Without a session repository tool, clone with `gh repo clone
     qualitycoding/<repo> <path>` (the preconfigured credential); if neither works, `BLOCKED.md`. Write access for `gh run rerun` and
     `gh pr create` cannot be probed read-only: if either fails later, record it and use the fallback of D-036 (re-run) or S-019 (pull request).
  2. Branch (`<impl>` = `impl-gen-20261004T095012Z-singing-voice-vst-pitch-lyrics`): `git config --add remote.origin.fetch
     '+refs/heads/*:refs/remotes/origin/*'`; `git fetch origin` (`git fetch --unshallow origin` first if `git rev-parse
     --is-shallow-repository` prints `true`); `git switch -c <impl> origin/gen-20261004T095012Z-singing-voice-vst-pitch-lyrics`;
     `git push -u origin <impl>`; check `git rev-parse origin/<impl>` succeeds. Git identity: keep the environment's
     `user.name`/`user.email`; if either is empty, set `git config user.name "sing-vst implementer"` and `git config
     user.email noreply@anthropic.com`. Trailers: write to `.git/singvst-trailers` (untracked, read by `tools/save.sh`) the
     commit-message trailer lines your session's instructions prescribe, one per line; if they prescribe none, write
     `Co-Authored-By: <your model name> <noreply@anthropic.com>`.
  3. Tools: `cmake --version` ≥ 3.22, `ninja`, `g++ --version` major version ≥ 13 (CI uses 13.3; another major ≥ 13 is recorded in `DEVIATIONS.md`, < 13 →
     `BLOCKED.md`), `python3.12`,
     `curl`, `unzip` exist (else `BLOCKED.md`). With root or sudo: `sudo apt-get update && sudo apt-get install -y` the
     package list of the `cpp` job's apt step in `.github/workflows/ci.yml` (it includes `xvfb`) plus `python3.12-venv
     locales g++-11` (an install failure is the no-root path below), and generate the German
     locale T-034 needs (`localedef -i de_DE -f UTF-8 de_DE.UTF-8` as root, else `sudo locale-gen de_DE.UTF-8`; C-056).
     Without root/sudo or apt mirrors: record it in `DEVIATIONS.md`; the plugin build, plugin tests, pluginval and T-034 are
     then checked in CI only (D-036) — not a halt.
  4. Stores: record their HEADs with `python3.12 tools/checkpoint.py --merge 'knowledge_store={"commit_at_impl":
     {"lessons": "<sha>", "knowledge": "<sha>"}}'`; list files **added** after the R0 commits
     (first `git -C <clone> fetch --unshallow` when `git -C <clone> rev-parse --is-shallow-repository` prints `true`; then
     `git -C ../store-lessons log --diff-filter=A --name-only --format= ac028c7..HEAD`, and in `../store-knowledge` from
     `09f3458`) that are active (lessons `status: active`, knowledge items `status: current`) and whose tags include a task
     tag of research/PRIOR_KNOWLEDGE.md line 3 or `applies:all` (protocol Appendix C). Record each in
     `DEVIATIONS.md` (`Plan says` = the store rule or fact, `Done instead` = "followed" or "not followed: conflicts with
     <plan item or frozen file>"); the plan and frozen files win over a new store rule (PK-02). Both stores must have
     `scripts/check_knowledge_schema.py` and `scripts/build_index.py`; one missing from `../store-knowledge` is copied from
     `../store-lessons/scripts/` at S-KNOW and recorded in `DEVIATIONS.md`; missing from both → `BLOCKED.md`.
  5. `bash research/spikes/hosts/run.sh > ../hosts-now.txt`; compare every row with plan/ENVIRONMENT.md §Hosts (its "run.sh roles" column maps the rows; 000 = unreachable, any
     HTTP status = reachable); a changed row
     is recorded in `DEVIATIONS.md` with the table's alternative channel; rows already marked unreachable are expected (PK-13).
  6. `bash tools/bootstrap_test_env.sh "$HOME/deps"`; configure **and build** the trees of plan/ENVIRONMENT.md (core, full,
     asan, tsan — on the no-root path of action 3 the full tree is skipped and recorded in `DEVIATIONS.md`; long builds in the background, PK-18); create `../venv-lock`; clone RVC for reading:
     `git clone https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI.git ../rvc && git -C ../rvc checkout 81eed5e8f68b6bed1789f682fe78cdd324495afc` (D-036) (PK-20, PK-55).
  7. `sha256sum -c tests/FROZEN_MANIFEST.sha256`; `../venv-lock/bin/python -I -m pytest -q tests/python/test_repo.py -m "not network" -k "not P23"`
     (T-060, T-061, T-062, T-P22, T-P27) and `../venv-lock/bin/python -I -m pytest -q tests/python/test_repo.py -m network` (T-P21).
  8. Start `EXECUTION_LOG.md` and `DEVIATIONS.md` with the HANDOFF §Logs templates **before** actions 3–5 write rows (create
     them right after action 2), and seed the checkpoint: `python3.12 tools/checkpoint.py --phase impl --subphase S-000
     --active-step S-001 --set 'completed=["S-000"]' --set 'pending=["S-001", "S-002", "S-003", "S-004", "S-005", "S-006", "S-007", "S-008", "S-009", "S-010", "S-011", "S-012", "S-013", "S-014", "S-015", "S-016", "S-017", "S-018", "S-019", "S-RETRO", "S-KNOW"]' --in-flight null`.
- Outputs: impl branch; .git/singvst-trailers (untracked); EXECUTION_LOG.md; DEVIATIONS.md; .checkpoints/state.json (knowledge_store.commit_at_impl, pending); ../store-lessons, ../store-knowledge, ../rvc, $HOME/deps, ../build-core, ../build-full, ../build-asan, ../build-tsan, ../venv-lock, ../hosts-now.txt
- Evidence produced: none
- Done when: every action succeeded (or recorded its documented fallback); the action 7 commands pass.
- Checkpoint: default
- On failure: halt and write `BLOCKED.md` naming what is missing (credential, host, package) before any delivery work —
  except a T-P21 (pip-audit) finding: apply DR-07 once (regenerate the lock, update the Toolkit lock row of
  plan/ENVIRONMENT.md with the new line count, record it in `DEVIATIONS.md`); a second finding or an incompatible fix →
  `BLOCKED.md`.
- Gate: none
- Relevant decisions/claims: D-018, D-019, D-029, C-044
- Lessons applied: PK-01 (L-20261010T094000, L-20261010T000100, L-20261009T191800); PK-02 (L-20261010T000102, L-20261009T234124, L-20261009T232008); PK-08 (L-20261009T232010, L-20261009T192610, L-20261009T191500); PK-12 (L-20261009T193602, L-20261010T000101, L-20261009T234112); PK-13 (L-20261009T193601, L-20261009T192613, L-20261004T161505); PK-20 (L-20261010T000100, L-20261009T234108, L-20261009T191800); PK-55 (L-20261015T073000)
- Exclusive resources: none

### S-001 CI baseline on both platforms
- Tier: Haiku
- Profile: software
- Depends on: S-000
- Inputs: `.github/workflows/ci.yml`; the impl branch push from S-000
- Actions: 
  1. Read the CI run of the impl branch's HEAD as D-036 says:
     `gh api "repos/qualitycoding/sing-vst/actions/runs?branch=<impl>&head_sha=$(git rev-parse HEAD)&per_page=5"`, then
     `gh api "repos/qualitycoding/sing-vst/actions/runs/<id>/jobs"` and `gh api "repos/qualitycoding/sing-vst/check-runs/<job id>/annotations"`
     (D-018, PK-14).
  2. Expected on stubs: job `repo` green except its step "README claims (T-P23)" (red until S-018); `cpp` **builds** on
     `ubuntu-24.04` and `windows-2022`, its ctest step red, pluginval (T-059) green on the silent stub; `sanitizers` builds,
     tests red; `python` red only on stub-caused tests; `python-torch` red on T-P19, with an `hf-revision` notice annotation.
  3. If the Linux build fails, compare with C-055 (bounded `--parallel`) before anything else.
- Outputs: EXECUTION_LOG.md line with run id and per-job conclusions
- Evidence produced: T-059 (stub); the Q-E7 (research/QUESTIONS.md E3.4) re-check result as a note in the EXECUTION_LOG.md row (no other file changes)
- Done when: both `cpp` builds succeed and T-059 passes on both OSes; every `repo` step except "README claims (T-P23)" is green.
- Checkpoint: default
- On failure: a Windows-only build failure → fix the build files (not tests) and re-run; if the cause is a JUCE 9.0.3 or
  runner defect reproduced with a JUCE example project → `BLOCKED.md` (DR-03). pluginval failure on the stub → DR-05.
- Gate: none
- Relevant decisions/claims: D-001, D-018, D-023, C-015, C-045, C-050, C-051
- Lessons applied: PK-14 (L-20261009T191300, L-20261009T150601, L-20261009T150701); PK-15 (L-20261009T151301, L-20261009T151001, L-20261009T150901); PK-16 (L-20261015T090100, L-20261010T001500, L-20261004T161503); PK-47 (L-20261009T092005)
- Exclusive resources: none

### S-002 Lyrics, pronunciation and alignment
- Tier: Opus
- Profile: software
- Depends on: S-000
- Inputs: core/include/singvst/{lyrics,g2p,align,errors}.hpp; D-004, D-005, D-006; third_party/cmudict
- Actions: implement `parseLyrics`, `Dictionary`, `isVowel`, `syllabify`, `toMonophonic`, `align` in
  `core/src/lyrics.cpp`, `core/src/g2p.cpp`, `core/src/align.cpp` per D-033; build `build-core`; run the full suite.
- Outputs: core/src/lyrics.cpp, core/src/g2p.cpp, core/src/align.cpp, core/src/stubs.cpp (definitions removed)
- Evidence produced: T-001…T-018
- Done when: T-001…T-018 pass; no previously passing test fails.
- Checkpoint: default
- On failure: default
- Gate: none
- Relevant decisions/claims: D-004, D-005, D-006, C-016
- Lessons applied: PK-21 (L-20261014T220000, L-20261009T234102, L-20261004T162212); PK-42 (L-20261009T123002, L-20261009T123001); PK-51 (L-20261004T150500, L-20261004T153000)
- Exclusive resources: default

### S-003 Timing, pitch, gain and noise
- Tier: Opus
- Profile: software, computational
- Depends on: S-002
- Inputs: core/include/singvst/synthesis.hpp; D-007, D-021
- Actions: implement every function declared in synthesis.hpp (including `softClip` and `peakAbs`) in `core/src/synthesis.cpp`
  (D-033); run the full suite. (`standardNormal` is declared in engine.hpp and belongs to S-007.)
- Outputs: core/src/synthesis.cpp, core/src/stubs.cpp
- Evidence produced: T-019…T-027
- Done when: T-019…T-027 pass.
- Checkpoint: default
- On failure: default
- Gate: none
- Relevant decisions/claims: D-007, D-021, C-009, C-021
- Lessons applied: PK-27 (L-20261004T102003, L-20261009T193612, L-20261009T140010); PK-30 (L-20261009T120001, L-20261008T173530, L-20261009T090804); PK-32 (L-20261004T150300); PK-34 (L-20261009T120012); PK-36 (L-20261009T092002, L-20261009T161000)
- Exclusive resources: default

### S-004 Voice package and SHA-256
- Tier: Sonnet
- Profile: software
- Depends on: S-000
- Inputs: core/include/singvst/voice.hpp; D-008
- Actions: implement `parseManifest`, `validatePackage`, `sha256Hex` in `core/src/voice.cpp` and `core/src/sha256.cpp`
  (FIPS 180-4; no JUCE, D-001); every violation raises `ValidationError` naming the field; run the full suite.
- Outputs: core/src/voice.cpp, core/src/sha256.cpp, core/src/stubs.cpp
- Evidence produced: T-028…T-031, T-063
- Done when: T-028…T-031 and T-063 pass.
- Checkpoint: default
- On failure: default
- Gate: none
- Relevant decisions/claims: D-008, C-049
- Lessons applied: PK-42 (L-20261009T123002, L-20261009T123001)
- Exclusive resources: default

### S-005 Playback, phrase hash, capture and plugin state
- Tier: Opus
- Profile: software
- Depends on: S-003
- Inputs: core/include/singvst/playback.hpp; D-009, D-010, D-022
- Actions: implement playback.hpp in `core/src/playback.cpp` (lock-free `TakeSlot` hand-off with no allocation on the reader
  side, implementing exactly the D-022 **Protocol** sequence for `acquire`/`release`/`publish`/`collect`; R-024); run the full suite; run T-038 in `../build-tsan` with the plan/ENVIRONMENT.md sanitizer lines.
- Outputs: core/src/playback.cpp, core/src/stubs.cpp
- Evidence produced: T-032…T-038
- Done when: T-032…T-038 pass, and T-038 is clean under TSan.
- Checkpoint: default
- On failure: default
- Gate: none
- Relevant decisions/claims: D-009, D-010, D-022
- Lessons applied: PK-38 (L-20261009T161100)
- Exclusive resources: default

### S-006 Standard MIDI File import
- Tier: Sonnet
- Profile: software
- Depends on: S-002
- Inputs: core/include/singvst/midifile.hpp; D-031
- Actions: implement `importMidi` in `core/src/midifile.cpp` with bounds-checked reads, the D-031 limits and running-status rule;
  run the full suite, then T-064…T-066 and T-069 in `../build-asan` with the plan/ENVIRONMENT.md sanitizer lines.
- Outputs: core/src/midifile.cpp, core/src/stubs.cpp
- Evidence produced: T-064…T-066, T-069
- Done when: T-064…T-066 and T-069 pass, clean under ASan+UBSan.
- Checkpoint: default
- On failure: default
- Gate: none
- Relevant decisions/claims: D-031, C-013
- Lessons applied: PK-42 (L-20261009T123002, L-20261009T123001)
- Exclusive resources: default

### S-007 Resampler and runtime loading
- Tier: Opus
- Profile: software, computational
- Depends on: S-001
- Inputs: core/include/singvst/{ort_runtime,engine}.hpp; D-011, D-024
- Actions: implement `standardNormal` (golden values of D-012) in `core/src/random.cpp`, `loadOrtRuntime`,
  `ortRuntimeLoaded` (moved out of `core/src/stubs.cpp`) and `bundledOrtFileName` in `core/src/ort_runtime.cpp`, and `resample` in `core/src/resample.cpp`; push; read the CI `cpp` job
  on **both** OSes through the API (D-036).
- Outputs: core/src/random.cpp, core/src/ort_runtime.cpp, core/src/resample.cpp, core/src/stubs.cpp
- Evidence produced: T-039…T-041
- Done when: T-039…T-041 pass locally and in CI on Linux and Windows.
- Checkpoint: default
- On failure: Windows explicit-path loading fails → DR-06.
- Gate: none
- Relevant decisions/claims: D-011, D-024, C-026, C-042
- Lessons applied: PK-14 (L-20261009T191300, L-20261009T150601, L-20261009T150701); PK-31 (L-20261009T120008, L-20261009T120002, L-20261004T162219)
- Exclusive resources: default

### S-008 Guide and converter engines
- Tier: Opus
- Profile: software, computational
- Depends on: S-003, S-004, S-007
- Inputs: core/include/singvst/engine.hpp; D-012; tests/fixtures/onnx; research/spikes/oracle/engines.py
- Actions: implement `GuideEngine` and `ConverterEngine` in `core/src/guide_engine.cpp` and `core/src/converter_engine.cpp`
  exactly as D-012 (input discovery, phrase splitting at SP ≥ 22 frames with 8-frame padding, chunked conversion with
  100-frame context, `standardNormal` noise, the 10-ms `SetTerminate` cancel watcher, rejection of external-data models);
  run the full suite. `research/spikes/oracle/engines.py` (an independent
  Python implementation that derived the frozen expected values) is a debugging reference only; the pass criterion is the
  frozen tests.
- Outputs: core/src/guide_engine.cpp, core/src/converter_engine.cpp, core/src/stubs.cpp, research/spikes/s008-external-data/ (check program, run.sh, output.txt)
- Evidence produced: T-042…T-047; the external-data check output (D-012)
- Done when: T-042…T-047 pass on Linux and in CI on Windows; `research/spikes/s008-external-data/output.txt` shows the
  external-data model rejected with `ValidationError` and the original fixture accepted; a second throw-away check in the
  same folder renders a 3000-frame single phrase with the fixture guide and shows exactly two `guide part` lines (via
  `SINGVST_DEBUG_RUNS=1`, D-012: the phrase exceeds the 2584-frame cap once), the exact output length
  and exact zeros only at SP spans ≥ 22 frames (the D-012 30-s cap, R-077).
- Checkpoint: default
- On failure: an input name/shape mismatch → DR-01.
- Gate: none
- Relevant decisions/claims: D-012, C-003, C-009, C-020, C-034, C-035, C-038, C-041
- Lessons applied: PK-28 (L-20261010T000106); PK-34 (L-20261009T120012)
- Exclusive resources: default

### S-009 Render pipeline and background renderer
- Tier: Opus
- Profile: software
- Depends on: S-005, S-006, S-007, S-008
- Inputs: core/include/singvst/render.hpp; D-013
- Actions: implement render.hpp in `core/src/render.cpp` (with the D-013 limits and engine ownership) and take_cache.hpp
  (including `resampleTake`) in
  `core/src/take_cache.cpp` exactly as D-038 (research/spikes/premortem-r1/take_cache_sketch.cpp is a debugging reference
  only); run the full suite; T-050, T-051 and T-068 in `../build-tsan` (`ctest -R "T-050|T-051|T-068"`; CI's TSan step runs the same set), T-067 and T-070 in `../build-asan` (plan/ENVIRONMENT.md).
- Outputs: core/src/render.cpp, core/src/take_cache.cpp, core/src/stubs.cpp (now empty of definitions; delete it if nothing remains)
- Evidence produced: T-048…T-052, T-067, T-068, T-070, T-071
- Done when: all core tests T-001…T-052, T-063…T-071 pass; T-050/T-051 clean under TSan; CI `sanitizers` green.
- Checkpoint: default
- On failure: default
- Gate: none
- Relevant decisions/claims: D-013, D-022
- Lessons applied: PK-38 (L-20261009T161100); PK-51 (L-20261004T150500, L-20261004T153000)
- Exclusive resources: default

### S-010 CLI `singvst-render`
- Tier: Sonnet
- Profile: software, computational
- Depends on: S-009
- Inputs: cli/main.cpp (stub); D-014, D-021
- Actions: implement D-014 in `cli/main.cpp` (options, exit codes, float32 WAV writer, provenance sidecar with
  `seeds = {"converter": <seed>}` and the D-014 shapes; `git_commit` from a header generated at build time by a custom
  command in `cli/CMakeLists.txt` that runs on every build, R-047); also build `singvst-render` with `g++-11` in
  `../build-gcc11` (`CXX=g++-11`, `-DSINGVST_BUILD_PLUGIN=OFF -DSINGVST_BUILD_TESTS=OFF`, `--parallel 2`) — it must compile
  (D-033, R-023); without `g++-11` (no-root path) record it in `DEVIATIONS.md`; set `SINGVST_RENDER_BIN` to the built binary for every later run of the suite.
- Outputs: cli/main.cpp, cli/CMakeLists.txt
- Evidence produced: T-P18
- Done when: T-P18 passes locally and in CI job `python`. (The binary part of T-P13 needs `pack_voice` and is checked at S-012.)
- Checkpoint: default
- On failure: default
- Gate: none
- Relevant decisions/claims: D-014, D-021, D-031
- Lessons applied: PK-30 (L-20261009T120001, L-20261008T173530, L-20261009T090804); PK-04 (L-20261009T120015, L-20261008T173532, L-20261009T234120)
- Exclusive resources: default

### S-011 Plugin processor and editor
- Tier: Opus
- Profile: software
- Depends on: S-009
- Inputs: plugin/PluginProcessor.h; D-010, D-022, D-027; core/include/singvst/params.hpp
- Actions: implement `plugin/PluginProcessor.cpp` and `plugin/PluginEditor.{h,cpp}` (D-033); grep the JUCE 9.0.3 headers for
  every API used before using it (PK-37); follow D-022 **Plugin threading** (capture CAS on both threads), D-010's take cache, resample worker and status line and D-027's
  `launchAsync` dialogs (no modal loop; R-048); build `build-full`; run plugin tests under `xvfb-run -a`; run pluginval 1.0.4
  locally as in the CI step; list editor behaviour that cannot be run headless as "implemented, unverified" in
  `docs/UNVERIFIED.md` (one bullet per behaviour, with the D-027 item it belongs to); S-017 copies it into GATE-G-001.md (PK-39).
- Outputs: plugin/PluginProcessor.cpp, plugin/PluginEditor.h, plugin/PluginEditor.cpp, docs/UNVERIFIED.md
- Evidence produced: T-053…T-058, T-059
- Done when: T-053…T-059 pass locally and in CI on both OSes; the full suite is green.
- Checkpoint: default
- On failure: pluginval → DR-05; host load failures reported later → DR-09.
- Gate: none
- Relevant decisions/claims: D-010, D-022, D-027, C-011, C-050, C-051
- Lessons applied: PK-37 (L-20261008T173536, L-20261009T160900, L-20261009T092006); PK-38 (L-20261009T161100); PK-39 (L-20261009T160200); PK-40 (L-20261008T173531); PK-47 (L-20261009T092005)
- Exclusive resources: default

### S-012 Python toolkit core
- Tier: Sonnet
- Profile: software, computational
- Depends on: S-000, S-010
- Inputs: python/singvst_train/{prepare,pipeline,provenance,metrics,pack,security,cli}.py; D-015, D-016, D-017, D-019
- Actions: implement the bodies (signatures and docstrings unchanged, T-P27; conventions of D-033), register **all nine**
  sub-commands of `cli.COMMANDS` (T-P25 needs every `--help`; later steps add the options and bodies of theirs), and implement
  `split`, `prepare`, `pack`, `provenance` exactly as D-035, and `prepare.dereverb` exactly as D-025 (the calls read from the
  0.47.0 wheel, research/spikes/audio-separator-047/output.txt, C-066); close every resource with context managers (PK-41).
- Outputs: those modules
- Evidence produced: T-P01…T-P15 (T-P13 including its binary part `test_P13b_…`), T-P25
- Done when: T-P01…T-P15 (T-P13 with `SINGVST_RENDER_BIN` set to the S-010 binary), T-P25 and T-P27 pass; `(cd python && ../../venv-lock/bin/python -m singvst_train.cli prepare --help)` exits 0.
- Checkpoint: default
- On failure: a pip-audit finding → DR-07.
- Gate: none
- Relevant decisions/claims: D-015, D-016, D-017, D-019, C-027, C-046
- Lessons applied: PK-31 (L-20261009T120008, L-20261009T120002, L-20261004T162219); PK-41 (L-20261009T140003, L-20261009T123010, L-20261009T123000); PK-43 (L-20261009T193613, L-20261004T102004); PK-54 (L-20261015T073100)
- Exclusive resources: none

### S-013 RVC → ONNX export
- Tier: Opus
- Profile: software, computational
- Depends on: S-012
- Inputs: python/singvst_train/export_rvc.py; RVC 81eed5e; D-012
- Actions: implement `export_synth`, `export_content`, `make_test_weights`, `parity` and the CLI commands `export`,
  `make-test-weights` (D-035); `export --exp-name` delegates to `rvc_files.latest_weights`, which S-014 implements (no
  test before S-014 uses `--exp-name`); push and read the CI `python-torch` job (D-036: one attempt = one CI run of a new commit; no
  local torch); read the `hf-revision` notice annotation of that job and replace "`--revision main` (S-013 records the
  resolved revision here)" in the plan/ENVIRONMENT.md pins table with the printed SHA (the job's RVC checkout and its
  `rvc/assets/hubert_base` exist only on the CI runner).
- Outputs: python/singvst_train/export_rvc.py, python/singvst_train/cli.py, plan/ENVIRONMENT.md (Hugging Face revision row)
- Evidence produced: T-P19 (both functions, incl. the content-encoder part `test_P19b_…`)
- Done when: T-P19 passes in CI job `python-torch`; plan/ENVIRONMENT.md names the Hugging Face revision.
- Checkpoint: default
- On failure: parity > 1e-3 → DR-14.
- Gate: none
- Relevant decisions/claims: D-012, C-003, C-004, C-020, C-032, C-048
- Lessons applied: PK-34 (L-20261009T120012); PK-14 (L-20261009T191300, L-20261009T150601, L-20261009T150701)
- Exclusive resources: none

### S-014 RVC training files
- Tier: Sonnet
- Profile: software
- Depends on: S-012
- Inputs: python/singvst_train/rvc_files.py
- Actions: implement `write_filelist`, `copy_config`, `train_command`, `latest_weights` and the CLI commands `rvc-files`,
  `rvc-train-command` exactly as D-035.
- Outputs: python/singvst_train/rvc_files.py, python/singvst_train/cli.py
- Evidence produced: T-P24
- Done when: T-P24 and T-P25 pass.
- Checkpoint: default
- On failure: default
- Gate: none
- Relevant decisions/claims: C-022, C-029, C-030, C-047, C-048
- Lessons applied: PK-43 (L-20261009T193613, L-20261004T102004)
- Exclusive resources: none

### S-015 Evaluation procedure
- Tier: Opus
- Profile: computational
- Depends on: S-010, S-012
- Inputs: python/singvst_train/evaluate.py; eval/PROCEDURE.md; eval/phrases; eval/thresholds.json; D-017, D-035
- Actions: implement `transpose_semitones`, `evaluate_voice` and the CLI command `evaluate` exactly as
  `eval/PROCEDURE.md` (frozen) and D-035 (`verdict.json`); Resemblyzer and Whisper are imported inside `evaluate_voice` only
  (D-033). Dry run (the real run is the owner's at S-017): put two stand-in modules on `PYTHONPATH` in a temporary directory —
  `resemblyzer.py` with `preprocess_wav(fpath_or_wav, source_sr=None)` returning a 1-second zero array and a `VoiceEncoder`
  whose `embed_utterance` returns a fixed 256-value unit vector (the real API, C-058), and `whisper.py` with `load_model(name)` returning an object whose `transcribe(path, **kw)` returns
  `{"text": ""}` (the real `load_model`/`transcribe` names, C-059); the stand-in `VoiceEncoder.__init__(self, *a, **k)`
  accepts any arguments. Write a temporary held-out folder `<tmp>/heldout` holding two 2-second 220 Hz 15-partial harmonic
  tones as `<tmp>/heldout/h1.wav` and `h2.wav` (48000 Hz, soundfile), then run, from `python/` without `-I` (so `PYTHONPATH` applies): `PYTHONPATH=<tmp>/stubs
  ../../venv-lock/bin/python -m singvst_train.cli evaluate --voice ../tests/fixtures/voice-convert --heldout <tmp>/heldout
  --phrases ../eval/phrases --render-bin ../../build-core/cli/singvst-render --out <tmp>/eval --thresholds
  ../eval/thresholds.json`, and check the output files (all `evaluate.REPEATS` renders per phrase, `spread.json`) and keys of
  eval/PROCEDURE.md exist (values are meaningless; a `status` of "invalid: …" is acceptable for the dry run). Finally write `GATE-G-005.md` (plan/GATES.md), save, and halt.
- Outputs: python/singvst_train/evaluate.py, python/singvst_train/cli.py, GATE-G-005.md
- Evidence produced: T-P26
- Done when: T-P26 and T-P25 pass.
- Checkpoint: default
- On failure: default
- Gate: G-005
- Relevant decisions/claims: D-017, C-028
- Lessons applied: PK-29 (L-20261009T234100, L-20261009T120011, L-20261010T000114); PK-31 (L-20261009T120008, L-20261009T120002, L-20261004T162219); PK-33 (L-20261004T162217, L-20261007T150832); PK-35 (L-20261009T120003)
- Exclusive resources: none

### S-016 Training notebooks
- Tier: Sonnet
- Profile: software
- Depends on: S-013, S-014, S-015, G-005 answered
- Inputs: D-016, D-019, D-025, D-035; plan/GATES.md G-004; the G-005 answer; ../rvc (RVC 81eed5e checkout);
  research/spikes/hf-cli/output.txt and `../rvc/README.md` lines 170-180 (the full `hf download` commands, written out in
  D-035 cell (5); C-052); research/spikes/audio-separator-047/output.txt (C-066); research/spikes/junit-classify/output.txt
  (C-067); claims C-052, C-054, C-055, C-057, C-060…C-064, C-066, C-067
- Actions: rebuild `singvst-render` in `../build-gcc11` as S-010 does (it must compile with GCC 11; R-103), then write
  `notebooks/train_voice_colab.ipynb` and `notebooks/train_voice_kaggle.ipynb` (nbformat 4, no outputs)
  with exactly the cells of D-035 §Notebook layout and §Notebook environment (installs split by index, C-062; RVC's own
  `requirments_cu128_py312.txt` from the RVC checkout at 81eed5e), and the guide voicebank cells of D-035 §Guide voicebank for the G-005 answer. Before writing
  the RVC cells, `grep -n sys.argv ../rvc/train/preprocess.py ../rvc/train/dataset/extract_f0.py
  ../rvc/train/dataset/extract_hubert_feature.py` and check the D-035 command lines against it (C-057); the voicebank is
  downloaded by the owner inside the notebook and never stored in the repository. The stage table is built by one code
  cell defining `make_stages(run, rvc, sh)` (`sh` runs one shell command); write `tools/notebook_dryrun.py` (run with `../venv-lock/bin/python -I`; it puts `python/` on `sys.path` itself). For
  each notebook it loads the cells with nbformat, execs cell (3) (the cell containing `def make_stages`) with
  `PATH_ROOTS` mapped into a temporary directory and every global of cell (2) and the Parameters cell (2a) preset (`CONSENT_CONFIRMED=True`,
  `ATTESTATION="dry"`, `VOICE="dry"`, `RUN=1`, `EXPECTED_COMMIT="0"*40`, `RESUME=False` (True for the restoring sessions of
  (2) and (9)), `RESTORED_FROM` as D-035 says, `PLATFORM_EXPECTED` = the notebook's
  own platform (`"colab"` or `"kaggle"`), `PRIOR_VOICE_GPU_HOURS=0.0`, `PRUNE=""`, `DEREVERB=False`, `EPOCHS=10`,
  `SPEAKER_ID=0`, `GUIDE="tiger"`, `KILLED_HOURS=0.0`, and `SESSION_T0 = CLOCK()`, `CLOCK` (a fake clock the script advances) and
  `HEARTBEAT_INTERVAL=10**9` (no background beats; the script calls `heartbeat_write()` itself); `PLATFORM` comes from the
  notebook's cell (3)), pre-creates the four non-stage inputs
  with fixed bytes, identical in every root and `<LOCAL>` it creates (`raw/` with two WAV files, `<root>/voicebank/` with one
  file, `<LOCAL>/build-render/cli/singvst-render`; cell (4) is not exec'd, so it calls the notebook's `make_dirs()`,
  `write_params()` and `start_session()` itself, which create the run directories and RVC symlinks and write
  `<run>/params.json` and the `sessions[]` entry; every new session in a scenario first sets `STOP=False`,
  `STOP_REASON=""`, advances the clock by one minute and sets a new `SESSION_T0`, so its `SESSION` differs; a restore copies
  the previous `state.tar` and `.sha256` into `<fresh root>/kaggle/input/prev/`), replaces the notebook's global
  `sh` with a fake (so every stage still runs through the notebook's own `timed`) that, on the first call within each
  `timed` run, advances the fake clock by the scenario's hours for `CURRENT_STAGE`, returns rc 0 for every check command
  (the `torch.load` checks) and the scenario's rc for the stage's main command, and creates that stage's declared outputs (an output whose `Path.suffix` is empty is a directory — every directory of
  the D-035 stage table has none and every file has one — created holding one file `fake.bin`; any other output is a
  file; every later stage's input path under a created directory is created too, e.g. `prepared/segments/`; every file a
  fake writes gets bytes unique to that stage invocation; repeated `sh` calls within one stage create them once), runs each cell's slice through the notebook's `run_cell`, and checks
  these scenarios, using the notebook's own `guarded`, `pack_state`, `restore_state` and `end_session`
  (R-066, R-079): (1) a full session runs every stage; (2) `end_session` then `restore_state` into a fresh root with
  `RESUME=True` and a fresh `<LOCAL>` → `stages_run` is exactly `["render-bin", "evaluate"]` (D-035 cell (13); R-089); (3) editing `params.json` → every stage runs; (4) the train fake raises `SessionEnd` →
  `STOP` set, `end_session` still writes `state.tar` and the `sessions[]` entry with `end` and `seq`, and the next session resumes at train; (5) a stage fake raises
  `RuntimeError` inside `guarded` → no exception escapes, `STOP` is set, `STOP_REASON` starts `failed:`, and `end_session`
  writes the budget files with `end` set (Colab) or also `state.tar` (Kaggle) (R-069), and an `OwnerAction` gives `STOP_REASON` starting `owner:` (R-087);
  (6) `RESUME=True` with no `state.tar`, and `RESUME=False` with one, both raise the D-035 messages (R-068);
  (7) accounting: with 1 h per GPU-time stage on the fake clock (the five run by `run_cell`: rvc-f0, rvc-features, train,
  export, evaluate; cell (16) is not executed), `PRIOR_VOICE_GPU_HOURS=2.5` and, on Kaggle, `KILLED_HOURS=0.5` (0.0 on
  Colab), the session's `gpu_hours` = Σ `stage_hours` = 5.0 = `runs[RUN]` of `budget-voice.json`, `prior` = 2.5 and
  `killed_hours` are recorded, every printed `hours:` line matches `^hours: platform \d+\.\d{4} voice \d+\.\d{4}$` with
  `voice` = `platform` + 3.0 (Kaggle) or + 2.5 (Colab), and a `heartbeat_write()` during the train fake records the elapsed train time in `stage_hours["train"]`; a
  session left without `end_session` and followed by a new session is still summed with its heartbeat hours (R-095,
  R-109); (8) budget stop: with `PRIOR_VOICE_GPU_HOURS` = `BUDGET_HOURS` − 1, the train stage's `t_budget` ≤ 0 → with a
  fake loadable `<exp>_e10_s100.pth` the stage completes with `stopped_by_budget` 10; without one `STOP_REASON` is exactly
  `budget: no checkpoint` (R-086); (9) prune (Kaggle): a restore with `PRUNE` set skips `logs/<PRUNE>/` and writes the
  marker; that session then runs cells (7)–(11) in order through `run_cell` (`stages_run` contains `rvc-preprocess` and
  `train`; the train fake re-creates `logs/<PRUNE>/`) and `end_session`; a second restore of the
  new `state.tar` with the same `PRUNE` keeps `logs/<PRUNE>/` (R-112);
  (10) a `PLATFORM_EXPECTED` mismatch (cell (3)'s check) and a changed `params.json` value (`write_params()`) each raise
  `OwnerAction` and print a line starting `owner: 3 ` or `owner: 4e ` (R-082). Scenarios (1),
  (3), (5), (7), (8) and (10) run for both notebooks; (2), (4), (6) and (9) for the Kaggle notebook; for the Colab notebook (4) instead re-runs
  in the same root and checks the session resumes at train from its markers (no `state.tar` on Colab). It must exit 0
  for both notebooks (R-016, R-013).
  GATE-G-004.md (S-017) gives the owner opening links pinned to a commit (R-029): Colab
  `https://colab.research.google.com/github/qualitycoding/sing-vst/blob/<EXPECTED_COMMIT>/notebooks/train_voice_colab.ipynb`;
  Kaggle: *File → Import notebook → GitHub* with that commit and path `notebooks/train_voice_kaggle.ipynb`.
  Append to `docs/UNVERIFIED.md` one bullet for the de-reverb path (D-025: the `noreverb` stem name comes from the model's
  YAML downloaded at `load_model`; never run in CI).
- Outputs: notebooks/train_voice_colab.ipynb, notebooks/train_voice_kaggle.ipynb, tools/notebook_dryrun.py, docs/UNVERIFIED.md
- Evidence produced: T-P16, T-P17; `tools/notebook_dryrun.py` output in EXECUTION_LOG.md
- Done when: T-P16, T-P17, T-P22 pass; `../venv-lock/bin/python -I tools/notebook_dryrun.py` exits 0.
- Checkpoint: default
- On failure: default
- Gate: G-005 must be answered before this step starts.
- Relevant decisions/claims: D-016, D-019, D-025, D-026, C-017, C-018, C-019, C-023, C-032, C-036, C-037, C-047
- Lessons applied: PK-43 (L-20261009T193613, L-20261004T102004); PK-44 (L-20261010T000113)
- Exclusive resources: none

### S-REVIEW Traditional code review
- Tier: Opus
- Profile: software
- Depends on: S-016 (all code delivered; it does not depend on G-004, so it runs while halted there — D-042)
- Inputs: `git diff origin/main...HEAD` (everything the implementation added: core/, cli/, plugin/, python/singvst_train/,
  tools/, notebooks/, CMake, CI); plan/DECISIONS.md; tests/; reviews/RULE14_AUDIT.md; reviews/DEVIATION_AUDIT.md
- Actions: a reviewer that authored none of the code (a fresh-context Opus subagent only when the owner has asked for one and the
  environment offers it; otherwise the implementing agent, with the substitution recorded as HANDOFF §Tiers says) reviews the full diff for the four
  areas of protocol 3.8.1: (1) bad code and anti-patterns (dead code, duplication, hidden mutation, unclear naming, unjustified
  complexity, leaked abstractions); (2) untested code — line coverage from a `--coverage` build of the core (`../build-cov`,
  GCC 13.3 `gcov`) under `ctest`, and from coverage.py 7.17.0 (in `python/requirements-mutate.txt`) under the local Python suite;
  every new function and branch maps to a frozen test or is named as a gap; (3) security (injection, path traversal, unsafe file
  and memory handling, secrets, unsafe deserialisation, unchecked input at boundaries); (4) dependencies: each pin of
  plan/ENVIRONMENT.md compared with the release current on the review date and its deprecation notices, written with fixed
  dates and versions. Findings are classified per Global Rule 4; every Critical/High finding is fixed before any later delivery
  step (S-017 re-issues, S-018, S-019), with the full suite re-run (PK-51); a fix that needs a new or changed frozen test follows
  D-042 (halt for a planning amendment). Every fix of the implementer's own mistake is a lesson (Rule 11). If a Critical/High fix
  changes `notebooks/`, `python/`, `core/`, `cli/` or `eval/` while GATE-G-004.md is open without a response, archive it and
  re-issue it pinned to the fixed head (S-017 action 3 naming; D-042), so the owner never runs a commit with a known Critical/High defect.
- Outputs: reviews/CODE_REVIEW.md, ../build-cov (out of tree)
- Evidence produced: none (report)
- Done when: reviews/CODE_REVIEW.md exists and has the four area sections and a findings table whose every row has a severity,
  a `file:line`, and a fix commit or `R-###`; the coverage figures in it come from the commands it quotes (PK-05); no
  Critical/High finding is open; the full suite is green; `python3.12 tools/check_postconditions.py` (extended with this step's
  artifact) exits 0.
- Checkpoint: default
- On failure: default
- Gate: none
- Relevant decisions/claims: D-042, Global Rules 4 and 14
- Lessons applied: PK-05 (L-20261004T102009, L-20261014T195600, L-20261010T000110); PK-51 (L-20261004T150500, L-20261004T153000); PK-42 (L-20261009T123002, L-20261009T123001)
- Exclusive resources: default

### S-ADVERSARIAL Adversarial review
- Tier: Opus
- Profile: software
- Depends on: S-REVIEW
- Inputs: the implementation as of S-REVIEW's fixes; plan/ASSUMPTIONS.md; premortem/ASSUMPTION_AUDIT.md; ../build-asan
- Actions: a reviewer in the adversarial stance of protocol 3.8.2 (fresh context as in S-REVIEW) tries to break the application at
  every boundary and records each probe as a script under `research/spikes/adversarial/` with its output: lyric text
  (`parseLyrics`), Standard MIDI Files (`importMidi`, beyond T-066's fuzz), voice packages (manifest, path traversal, symlinks,
  oversized and truncated files, hash mismatch), ONNX models (external data, absurd shapes), the take cache files, plugin state
  JSON, CLI arguments, the toolkit CLI and its file inputs, the notebook's `state.tar` restore (hostile members) and
  `params.json`; resource exhaustion (5000 notes / 900 s, large models, cancel storms against `Renderer` and `TakeSlot` under
  TSan); dependency failure (missing or wrong ONNX Runtime, missing `cmudict.dict`, unreadable checkpoints); and the `A-###`
  assumptions the code embodies. C++ probes run against `../build-asan`, each under `timeout 600`. A confirmed break becomes a proposed frozen test (D-042)
  or an accepted risk `R-###` with its Rule 4 severity; Critical/High breaks block S-019.
- Outputs: reviews/ADVERSARIAL_REVIEW.md, research/spikes/adversarial/
- Evidence produced: none (report and probe outputs)
- Done when: reviews/ADVERSARIAL_REVIEW.md has one row per boundary listed above, each naming its probe script, the observed result
  and a verdict; every probe output file exists and is non-empty; every confirmed break links to a proposed test or an `R-###`;
  no Critical/High break is open; `python3.12 tools/check_postconditions.py` exits 0.
- Checkpoint: default
- On failure: default
- Gate: none
- Relevant decisions/claims: D-042, D-043, Global Rule 4
- Lessons applied: PK-42 (L-20261009T123002, L-20261009T123001); PK-38 (L-20261009T161100)
- Exclusive resources: default

### S-MUTATE Mutation testing of the Python toolkit
- Tier: Sonnet
- Profile: software
- Depends on: S-REVIEW
- Inputs: D-044; research/spikes/mutmut (verified configuration); python/requirements-mutate.txt
- Actions: write `tools/mutate.sh` from research/spikes/mutmut/run.sh: a venv `../venv-mutate` (`pip install --no-deps -r
  python/requirements-lock.txt`, then `--no-deps -r python/requirements-mutate.txt`; `pip check` passes and pytest is 9.1.1), a
  generated workspace `../mutate-work/` exactly as the spike builds it (`src/singvst_train` copied from `python/`; `tests/python`,
  `tests/fixtures`, `eval/` and `pytest.ini` copied; a `python/` directory holding only the lock and a copy of `setup.cfg`; a `.pth`
  file in the venv pointing at `mutants/src`; an empty git commit; the spike's `setup.cfg` with `source_paths` = the D-044 modules
  and `pytest_add_cli_args_test_selection` = their test files), then `mutmut run` and `mutmut results --all true`; print the D-044
  score per module, for the seven library modules together and for `cli.py`, with a command; classify every survivor and no-tests
  mutant (test to add, or justification by class).
- Outputs: tools/mutate.sh, reviews/MUTATION.md
- Evidence produced: none (report)
- Done when: reviews/MUTATION.md lists per module total, killed, timeout, survived, no tests and the score, all printed by
  `tools/mutate.sh` (PK-05); the library modules ≥ 0.80 together and each ≥ 0.70, `cli.py` ≥ 0.50 (D-044, a budget that gates);
  every survivor and no-tests mutant appears either in the "tests to add" table or with a written justification by class;
  `python3.12 tools/check_postconditions.py` exits 0. The D-044 baseline (0.718 and 0.234) is below target, so the first run is
  expected to end in the halt below; the step is done when a re-run after the test amendment meets the target.
- Checkpoint: default
- On failure: a score below target after justification → halt with reviews/MUTATION.md and its "tests to add" table for a
  planning amendment (D-042; the implementer never lowers the target or writes frozen tests).
- Gate: none
- Relevant decisions/claims: D-044
- Lessons applied: PK-05 (L-20261004T102009, L-20261014T195600, L-20261010T000110); PK-24 (L-20261009T160100, L-20261004T162211, L-20261015T180300)
- Exclusive resources: default

### S-017 Owner's training run and evaluation
- Tier: Sonnet
- Profile: computational
- Depends on: S-016, S-011
- Inputs: G-004 response; notebooks or the D-045 standalone HF Jobs runner
- Actions: 
  1. Halt at G-004: write `GATE-G-004.md` (plan/GATES.md) and end the turn with the gate message.
  1a. `GATE-G-004.md` gives the commit-pinned notebook URLs or D-045 HF Jobs launch/configuration, the attestation sentence
     and parameter values (`VOICE` = `myvoice` unless the owner names one, `RUN` = 1 for the first G-004 issue and the
     previous `RUN` + 1 after each G-001 `retrain` and each `switch-platform` response — `failed:`, `owner-fixed:`, `prune:`
     and post-`raise-budget-to` re-issues keep `RUN` (D-035, R-053); `RESUME` follows D-035 on notebooks and D-045's
     durable-manifest rule on HF Jobs; `PLATFORM_EXPECTED` = `"colab"` for the voice's first issue (A-016), otherwise the
     previous issue's platform or the target of `switch-platform`, including `"hf_jobs"`;
     `PRIOR_VOICE_GPU_HOURS` = `results/<VOICE>/ledger.json` `total` minus the ledger's value for `PLATFORM_EXPECTED`
     (`colab`, `kaggle` or `hf_jobs`, with missing `hf_jobs` = 0.0; 4 decimals; 0.0 with no ledger); on HF Jobs
     `PRIOR_HF_JOB_HOURS` = the ledger's current `hf_jobs`, `KILLED_HOURS` = 0.0, `PRUNE` = "", and
     `JOB_TIMEOUT_SECONDS`/`SELF_STOP_SECONDS` follow D-045's remaining-budget formula; on Kaggle `KILLED_HOURS` and
     `PRUNE` follow their existing rules; the ledger's current figure for `PLATFORM_EXPECTED` is stated; `EXPECTED_COMMIT`
     = `git rev-parse HEAD` of the impl branch when GATE-G-004.md is written (after S-016's last save and every later
     notebook/runner fix) — except that `owner-fixed:` and `prune:` re-issues repeat the previous issue's pin unchanged;
     `DEREVERB`, `EPOCHS`, `SPEAKER_ID` and `GUIDE` for a new RUN use the D-035 defaults or a `retrain` response, and every
     re-issue that keeps `RUN` repeats that RUN's first-issue values so `params.json` still matches. The response reports
     the values used. Switching from Kaggle RUN 2 to HF Jobs starts RUN 3 with `RESUME=False` and a fresh 0-of-3
     `failed:` allowance; it does not alter the live gate during the planning amendment itself.
  2. After the owner runs the notebook or D-045 runner, they attach `upload-run<RUN>.tar` and paste its `sha256sum` line;
     HF outputs are first retrieved from the private bucket with `hf buckets sync`, while `out-run<RUN>.tar` stays
     owner-local. The implementer finds the attachment by name — `find / \( -path /proc -o -path /sys \) -prune -o -name
     'upload-run<RUN>.tar' -type f -print 2>/dev/null`, taking the hit whose SHA-256 equals the pasted line — and copies it
     to `../uploads/`; with no such hit it asks the owner to upload the tar to a new branch `upload-<VOICE>-run<RUN>-<n>`
     (`n` = 1 + the number of such branches already on `origin`) through GitHub's web interface (plan/GATES.md G-004) and
     reads it with `git fetch origin upload-<VOICE>-run<RUN>-<n> && git show FETCH_HEAD:upload-run<RUN>.tar >
     ../uploads/upload-run<RUN>.tar` (those branches are never merged or deleted by the implementer, G-002); only when both
     channels fail, record that in `DEVIATIONS.md` and write `BLOCKED.md`; a `failed: …` response is handled as
     plan/GATES.md G-004 says; the notebook's last test cell or runner stage 16 is T-P20.
  2a. Verify before committing (R-036, R-056; log every check in EXECUTION_LOG.md): the tar's SHA-256 equals the pasted
     line (two mismatches → `BLOCKED.md`), then extract it outside the repository;
     these equalities, each with tolerance 1e-6: `budget.json` `gpu_hours` = Σ `sessions[].gpu_hours` = `budget-voice.json`
     `runs[RUN]`, and per session `gpu_hours` = Σ `stage_hours` (R-109); `gpu_hours` > 0 when `train` ran (R-051);
     `metrics.judge(report, eval/thresholds.json)` recomputed locally equals `verdict.json` (for an invalid report:
     `verdict.json` = `{"all": false, "status": <the report's status>}`); the report provenance
     `params.voice_name` = `training.json` `voice_name` = `<VOICE>-run<RUN>`; every `budget.json` `sessions[].commit` is
     on the impl branch (and, after a D-042 review re-issue, the archived pin is handled by D-042's `pre-fix` rule, R-120);
     `train` appears in some session's `stages_run` (or `stopped_by_budget` is set); `t-p20.xml` exists and its outcome
     (pass, or a failure that D-035 §Evaluation outcome's junit rule classifies as a result) is recorded as a result for
     G-001, never re-run (R-071, R-084), while any other outcome is handled as `failed: 16`; on Kaggle, over the version
     lines of all of this voice's ledger records plus this response's (per-issue lists, D-035 §Voice ledger): every Kaggle
     session of the uploaded `budget.json` has a `seq` line with its `seq`, the `seq` lines increase by 1 in version order
     (killed lines skipped), and each session's `restored_from` equals the `sha256` of the line whose `seq` is one less
     (null when its `seq` is 1) (R-068, R-083), `killed` versions counted as unlogged hours (R-095), each Kaggle session's
     `killed_hours` equals the Σ of the per-version 4-decimal values of the `killed` lines of its issue that precede its
     own `seq` line (R-095), and for a Kaggle `consent:` the response's `p` equals Σ `runs` of the uploaded
     `budget-voice.json`; every session's recorded `prior` equals the `prior` of one of this RUN's ledger records, and the
     newest session's equals this issue's (R-082, R-097); entries without `end` are counted with their heartbeat hours and
     listed in GATE-G-001.md. On HF Jobs additionally require `hf-jobs.json` and `final-hashes.json` in a `consent:`
     upload; the manifest's `members` keys must equal the set of all other extracted regular-file upload members, and
     every digest must match that member. Require the response's unique 24-hex job IDs in oldest-first launch order with terminal statuses
     and positive timeouts, and compute per-job billed minutes/hours exactly as D-035 §Voice ledger (capped server-side
     `total_secs`, zero before start, or timeout for `unavailable`). Reconcile every uploaded job record that exists
     without requiring killed jobs to have written one: earlier Jobs must be terminal and match the response, while the
     finalising Job may have a provisional `RUNNING` observation whose status, duration and timeout-fallback hours are
     superseded in either direction by its later terminal response. The response, not the stage-based `budget-voice.json`, is authoritative for
     billed HF time; the new `platform_hours` and ledger `total` must not decrease. `budget-job: none`
     keeps the previous HF figure. After every G-004 response, update and commit `results/<VOICE>/ledger.json` exactly as
     D-035 §Voice ledger says (replacement in place, unique job replay, file/API-sourced figures, never-decreasing check,
     `unverified`; PK-77). `owner-fixed:` and `budget-exhausted` responses are handled as plan/GATES.md G-004 says. A failed
     check → ask the owner for the files/report again (at most twice, then `BLOCKED.md`); files are never edited.
     GATE-G-001.md gets the stage→commit table from the uploaded `commits.json` (written whenever a stage runs, so it
     includes evaluate; R-054) and both stage-based and provider-billed hours.
  3. Commit the extracted files to `results/<VOICE>/run<RUN>/` (`VOICE` and `RUN` of the response and GATE-G-004.md; the
     package name `<VOICE>-run<RUN>` is checked in action 2a); before writing any new `GATE-G-004.md` or `GATE-G-001.md`,
     `git mv` the existing one to `GATE-G-00<g>.run<RUN>.<k>.md` (`RUN` of the archived issue; `k` = 1 + the number of files
     already archived for that gate and RUN), whatever the response (`failed:`, `owner-fixed:`, `prune:`,
     `switch-platform:`, `budget-exhausted`, `retrain`, `raise-budget-to`; history kept, Rule 9); never commit audio,
     recordings or voice packages (T-062). In particular, the Kaggle RUN 2 `switch-platform: hf_jobs` response is archived
     as `GATE-G-004.run2.3.md` with `switch_to: "hf_jobs"` in the ledger before a fresh RUN 3 gate is opened.
  4. Write `GATE-G-001.md` with the G-001 evidence (including `docs/UNVERIFIED.md` and the voice ledger; per threshold metric the verdict and
     "indeterminate" when min ≤ threshold ≤ max of `spread.json`, the `similarity_gain` spread being the per-repeat
     differences, D-017) and halt; then act on the G-001 response exactly as plan/GATES.md G-001 says — `proceed` →
     S-018; `proceed-with-thresholds` → amendment, then action 5; `retrain` → evaluate its bound with the committed
     `budget.json`, `training.json` and ledger and, when allowed, issue a new GATE-G-004.md (action 1a, a new RUN), else
     re-issue GATE-G-001.md as GATES says; `raise-budget-to` → HANDOFF §Amendments; `stop` → S-RETRO.
  5. After a G-001 `proceed-with-thresholds` amendment has been merged (HANDOFF §Amendments), compute the bound verdict
     with `../venv-lock/bin/python -I -c 'import json, sys; sys.path.insert(0, "python"); from singvst_train import
     metrics; print(json.dumps(metrics.judge(json.load(open(sys.argv[1])), json.load(open("eval/thresholds.json"))),
     indent=1))' results/<VOICE>/run<RUN>/report.json > results/<VOICE>/run<RUN>/verdict.bound.json` and Save it beside
     the unchanged `verdict.json` (the verdict against the defaults; R-037).
- Outputs: results/<VOICE>/run<RUN>/ — the upload tar's members committed verbatim (report.json, report.json.provenance.json, verdict.json, spread.json, ceiling.json, t-p20.xml, budget.json, training.json, budget-voice.json, commits.json, env/, plus hf-jobs.json and final-hashes.json for HF Jobs), results/<VOICE>/run<RUN>/verdict.bound.json (after `proceed-with-thresholds`), results/<VOICE>/ledger.json, GATE-G-004.md, GATE-G-001.md (earlier issues as GATE-G-00<g>.run<RUN>.<k>.md)
- Evidence produced: T-P20 (run by the owner); G-001 record
- Done when: (Rule 14 post-conditions) `results/<VOICE>/run<RUN>/` holds every upload member; `report.json` has exactly
  `evaluate.REPORT_KEYS`, `spread.json` the seven metrics with five values each, `t-p20.xml` parses, `results/<VOICE>/ledger.json`
  parses with `hf_jobs` present and its totals equal the D-035 §Voice ledger formulas recomputed by a command; every HF
  `final-hashes.json` entry matches its committed member, its key set covers exactly every other regular-file upload
  member, and every HF response job is represented once in the ledger;
  `GATE-G-001.md` has a non-empty `## Response`; and the G-001 response is recorded in `GATE-G-001.md` and, after
  `proceed-with-thresholds`, `verdict.bound.json` is saved (action 5); `python3.12 tools/check_postconditions.py`
  (extended on `impl` with this step's artifacts and the HF Jobs gate form) exits 0.
- Checkpoint: default
- On failure: result-pivot rules DR-10…DR-13 (record values, never tune the evaluation, halt at G-001).
- Gate: G-004, then G-001
- Relevant decisions/claims: D-016, D-017, D-045, A-009, A-011, A-012, A-016
- Lessons applied: PK-29 (L-20261009T234100, L-20261009T120011, L-20261010T000114); PK-35 (L-20261009T120003); PK-45 (L-20261009T160700, L-20261004T162210); PK-46 (L-20261009T090805)
- Exclusive resources: none

### S-018 Documentation and notices
- Tier: Sonnet
- Profile: software
- Depends on: S-017
- Inputs: G-001 record; D-026, D-030
- Actions: write `README.md` with a `## What it does` section whose every bullet cites a test ID; install instructions
  (copy the VST3 bundle to the user VST3 folder; COPY_PLUGIN_AFTER_BUILD is FALSE); training instructions pointing to the notebooks and the D-045 standalone HF Jobs runner on `main` (R-029)
  with the privacy rules of D-035/D-045 (R-021, R-125, R-127); a `## Limits and care` section: where the take cache
  lives and that deleting it forfeits exact recall (R-017), short sections at constant tempo and one render per edit per
  instance (R-028), what a red T-P21 means and the owner's DR-07 procedure (R-041), and — when G-001 set thresholds — both
  verdicts and the statement that the thresholds were set after the measurement (R-037); `docs/PARAMETERS.md` generated by `tools/gen/parameters.py`, which reads `core/include/singvst/params.hpp`
  with the regex `\{\s*"(\w+)",\s*"([^"]+)",\s*([-0-9.]+)f,\s*([-0-9.]+)f,\s*([-0-9.]+)f,\s*([-0-9.]+)f,\s*"([^"]*)"\s*\}`
  and writes a table `| ID | Name | Minimum | Maximum | Default | Step | Unit |` under a line naming the source file
  (5 rows; fail if the count differs from `kParams`' declared size); `THIRD_PARTY_NOTICES.md` (JUCE, ONNX Runtime,
  nlohmann/json, CMUdict, RVC, TIGER/other voicebank terms, openvpi vocoder only if the G-005 answer or the packed voice uses one:
  one `## <component> <version or commit>` section each, with licence name, source URL at the pin and the full licence text
  copied from `$HOME/deps/JUCE/LICENSE.md`, `$HOME/deps/ort/LICENSE`, `../build-core/_deps/json-src/LICENSE.MIT`,
  `third_party/cmudict/LICENSE`, `../rvc/LICENSE`; the voicebank section gives licence name, URL and the personal
  non-commercial restriction only (C-037; never redistributed); check `grep -c '^## ' THIRD_PARTY_NOTICES.md` equals the
  number of components); sound descriptions only with the G-001
  record (PK-46).
- Outputs: README.md, docs/PARAMETERS.md, THIRD_PARTY_NOTICES.md, tools/gen/parameters.py
- Evidence produced: T-P23
- Done when: T-P22, T-P23 pass; the full suite is green; (Rule 14 post-conditions) README.md has a `## What it does` section whose
  every bullet cites a test ID and a `## Limits and care` section; docs/PARAMETERS.md has exactly 5 table rows; the `^## ` count
  of THIRD_PARTY_NOTICES.md equals its component count; `python3.12 tools/check_postconditions.py` (extended) exits 0.
- Checkpoint: default
- On failure: default
- Gate: none
- Relevant decisions/claims: D-010, D-026, D-030, C-012, C-037
- Lessons applied: PK-04 (L-20261009T120015, L-20261008T173532, L-20261009T234120); PK-40 (L-20261008T173531); PK-46 (L-20261009T090805); PK-50 (L-20261009T232011, L-20261004T161504)
- Exclusive resources: none

### S-019 Final verification and pull request
- Tier: Opus
- Profile: software, computational
- Depends on: S-018, S-REVIEW, S-ADVERSARIAL, S-MUTATE
- Inputs: everything above
- Actions: review every code commit after the S-REVIEW commit with the S-REVIEW checklist and append it to reviews/CODE_REVIEW.md
  (`## Delta since S-REVIEW`; D-042); run the full suite locally; rebuild `singvst-render` in `../build-gcc11` as S-010 does (R-103); read the final CI run
  of all jobs through the API (D-036); check `git diff --stat
  <report git_commit>..HEAD -- core cli python/singvst_train eval`, the report being the highest `results/<VOICE>/run<RUN>/`
  (the run G-001 accepted): when it is not empty, list the
  changes in `DEVIATIONS.md` and the pull request body and ask the owner there whether to re-run `evaluate` (R-038, PK-67); write
  `plan/IMPLEMENTATION_MAP.md` — a table `| Item | Delivered by (file or test) | Status |` with one row per plan step, per
  `Mitigation` cell of `premortem/RISK_REGISTER.md` (which holds every R-### of the planning pre-mortem rounds
  `premortem/round-*.md`), unmapped items listed
  in `DEVIATIONS.md` (PK-07); open a pull request impl → `main`
  (`gh pr create --base main --head <impl> --title "sing-vst implementation" --body-file ../PR_BODY.md`, the body written outside the repository; if `gh pr create` is refused, put the body and the compare URL
  `https://github.com/qualitycoding/sing-vst/compare/main...<impl>` in `EXECUTION_LOG.md` and ask the owner to open the pull
  request from that URL in the final message — not a halt), the body summarising the
  results and ending with the line `🤖 Generated with [Claude Code](https://claude.com/claude-code)` and the executing
  session's link if it has one; after creating it, check `gh pr view <n> --json isDraft --jq .isDraft` prints `false`
  (PK-68); do **not** merge (G-002).
- Outputs: plan/IMPLEMENTATION_MAP.md; pull request URL in EXECUTION_LOG.md
- Evidence produced: all tests
- Done when: every frozen test passes (T-P20: S-017's record shows a pass, or its failure is disclosed in README, the pull
  request body and DEVIATIONS.md — R-084), CI green on both OSes, the pull request exists; (Rule 14 post-conditions)
  plan/IMPLEMENTATION_MAP.md has a row per plan step and per `Mitigation` cell of the risk register; reviews/CODE_REVIEW.md has a
  `## Delta since S-REVIEW` section covering every commit after the S-REVIEW commit that touches core/, cli/, plugin/, python/,
  tools/ or notebooks/ (same four areas), with no Critical/High finding open; reviews/ADVERSARIAL_REVIEW.md and reviews/MUTATION.md
  have no open Critical/High item; `python3.12 tools/check_postconditions.py` exits 0; `git ls-remote` equals HEAD (Rule 6).
- Checkpoint: default
- On failure: default
- Gate: none (merging is the owner's action, G-002)
- Relevant decisions/claims: D-018, D-029
- Lessons applied: PK-07 (L-20261009T161200, L-20261004T102010); PK-05 (L-20261004T102009, L-20261014T195600, L-20261010T000110)
- Exclusive resources: none

### S-RETRO Retrospective
- Tier: Opus
- Profile: software, computational
- Depends on: S-000…S-019, S-REVIEW, S-ADVERSARIAL, S-MUTATE
- Inputs: EXECUTION_LOG.md, commits, DEVIATIONS.md, BLOCKED.md and TEST_CHALLENGE.md (if present), GATE-*.md, CI history,
  research/PRIOR_KNOWLEDGE.md, lessons/, knowledge/
- Actions: a Haiku agent collects the inputs into one digest; a fresh Opus agent answers the four questions of protocol
  3.7.1 (including 1a, deviation completeness: diff the impl branch's manifests, workflows, pins and added files against
  plan/ENVIRONMENT.md and the steps' Outputs, as reviews/DEVIATION_AUDIT.md did; every unexplained difference is a missing row and a
  `kind:process` lesson) and writes `RETROSPECTIVE.md`, a lesson for each unrecorded correction or overlooked step, and a knowledge item for
  each missing fact; run `python3.12 tools/check_schema.py`.
- Outputs: RETROSPECTIVE.md, lessons/L-*.md, knowledge/K-*.md
- Evidence produced: none
- Done when: every finding links to an L- or K- file; `python3.12 tools/check_schema.py` prints "all entries valid"; (Rule 14)
  RETROSPECTIVE.md has a section per protocol 3.7.1 question including (1a), whose deviation-completeness table is produced by the
  method of reviews/DEVIATION_AUDIT.md over the whole implementation diff; `python3.12 tools/check_postconditions.py` (extended with
  RETROSPECTIVE.md) exits 0.
- Checkpoint: default
- On failure: default
- Gate: none
- Relevant decisions/claims: Rule 11, Rule 12
- Lessons applied: PK-05 (L-20261004T102009, L-20261014T195600, L-20261010T000110); PK-07 (L-20261009T161200, L-20261004T102010)
- Exclusive resources: none

### S-KNOW Lessons and knowledge push
- Tier: Haiku
- Profile: software
- Depends on: S-RETRO
- Inputs: lessons/, knowledge/, TAXONOMY.md, plan/ASSUMPTIONS.md A-014
- Actions: plan/PROTOCOL_EXCERPTS.md §3.7 (3.7.2) — write `GATE-G-003.md` and halt. On `push-to-proposed`: copy each lesson to
  `../store-lessons/lessons/<facet>-<value>/` named by its first `tech:` or `domain:` tag (e.g. `tech:git` → `tech-git/`; no
  such tag → `general/`) and each knowledge item to `../store-knowledge/knowledge/<value>/` named by its first `subject:` tag
  (the stores' existing layout); append to each store's `TAXONOMY.md` every tag of this repository's `TAXONOMY.md` it lacks;
  in each store run `python3.12 scripts/check_knowledge_schema.py` (must pass) and `python3.12 scripts/build_index.py`
  (regenerates `lessons/INDEX.md` and `knowledge/INDEX.md`); commit and push (3 retries with pull + `build_index.py`).
  On `push-to: <target>`: attach the target with push access through the session's repository tool, check
  `gh api repos/<target> --jq .permissions.push` is `true`, clone it with the returned command, create any missing
  `lessons/`, `knowledge/`, `scripts/` (copied from `../store-lessons/scripts/`) and `TAXONOMY.md` (copied from this
  repository), and do the same.
  If the push still fails, or the owner's next message does not answer G-003 after it has been asked twice, write
  `git bundle create ../knowledge-<run_id>.bundle HEAD` (`<run_id>` = `run_id` in `.checkpoints/state.json`) (the bundle carries `lessons/` and `knowledge/`) and report its path.
- Outputs: pushes to the stores, or the bundle path
- Evidence produced: none
- Done when: protocol 3.7.2 item 4; each pushed store's `git ls-remote origin` equals its local HEAD (Rule 6), or the bundle file
  exists and `git bundle verify` passes; `python3.12 tools/check_postconditions.py` (extended with the lessons and knowledge items
  this step copies) exits 0.
- Checkpoint: default
- On failure: bundle fallback (3.7.2 item 3).
- Gate: G-003
- Relevant decisions/claims: Rule 13, A-014
- Lessons applied: PK-02 (L-20261010T000102, L-20261009T234124, L-20261009T232008); PK-12 (L-20261009T193602, L-20261010T000101, L-20261009T234112)
- Exclusive resources: none
