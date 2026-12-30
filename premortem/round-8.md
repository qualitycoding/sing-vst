# Pre-mortem: round 8 (Phase 4, Amendment 03 scope)

**Scope.** I re-read the changed S-017/S-018 text, D-035's platform/ledger changes, D-045, G-001/G-004, HANDOFF's amendment
rules and the impl-only postcondition extension point. I assumed the owner had switched from Kaggle RUN 2 to HF Jobs RUN 3
and the run had failed at each point, then asked why. Severities follow Rule 4. The successful CPU smoke test was not
accepted as evidence of GPU training, CUDA compatibility or duration.

| # | Failure story | Severity | Outcome |
|---|---|---|---|
| 1 | A killed/error Job never writes `budget-voice.json`; reporting only the final file drops all its paid time and A-015 is exceeded. | High | Independent `budget-job:` report from server metadata, including every terminal Job; timeout fallback and unique-ID ledger replay; **R-122** |
| 2 | The implementer adds billed Starting + Running time into `budget-voice.json`, breaking the existing Σ sessions/runs checks and double-counting it with the ledger. | High | Two explicitly separate measures: stage hours stay in budget files, provider-billed hours stay in `hf-jobs.json`/ledger; S-017 checks each against its own source; **R-122** |
| 3 | The 9.36-GB image pull and bucket mounts consume a default 30-minute timeout before Python starts; a retry repeats the charge. | Medium | Mandatory explicit remaining-budget timeout, `--attempts 1`, self-stop one hour earlier, startup included in server billing; **R-123** |
| 4 | Credits are zero or expire during training; auto-recharge creates unplanned spend, or a fresh launch starts from scratch. | Medium | Owner checks balance/expiry with auto-recharge off, stopped Job still reported, validated resume; **R-124**, **R-130** |
| 5 | `COMPLETED` is treated as proof of outputs, but the bucket was unwritable, files did not flush, or sync-back omitted them. | High | Atomic heartbeat/manifests, readback/final hashes, owner `hf buckets sync` verification; no success from status alone; **R-125** |
| 6 | A public output bucket or artifact publishes recordings, voice weights or renders. | High | Private `jobs-artifacts` and output bucket, read-only input, no public repository/bucket/artifact, no audio in Git, `visibility: private` required; **R-125** |
| 7 | Plain `hf auth login` repeats the browser-OAuth credential without `job.write`; an agent tries inline `--token` on the Job as a workaround. | Medium | Owner-side `hf auth login --token` only, access-token/job.write check, Job token only via `--secrets HF_TOKEN`; **R-126**, **R-127** |
| 8 | The token appears in `hf-job.env`, a command line, inspect output, traceback, runner environment dump or Git. | High | Non-secret env file, secret-only forwarding, name-based redaction/no env dump, source/diff secret scans, no full inspect response logging; **R-127** |
| 9 | The pinned image exists but nvcc/cmake/g++ is absent or unusable, so `singvst-render` cannot build. | High | Development image by digest; canary checks tools and builds/checks the renderer before full RUN; **R-128** |
| 10 | torch 2.7.1+cu128 cannot use the allocated T4/L4, or the GPU architecture is unsupported; full training spends money before failing. | High | Preflight version/CUDA/arch checks plus small CUDA operation in a billed canary; full RUN waits for synced canary evidence; **R-128**, **R-133** |
| 11 | Image, two venvs, RVC assets, features, checkpoints and output archives exhaust the nominal 100-GB disk. | Medium | Print actual root free space/RAM/GPU; D-035 formula before heavy training; owner code 4; l4x1 only after its own canary; **R-129** |
| 12 | `RESUME=False` sees an old run and silently wipes/restarts it, or `RESUME=True` accepts another voice/run's partial files. | High | Existing state with False and missing/ambiguous/mismatched state with True are hard owner stops; params hash, marker/budget/checkpoint validation and `restored_from`; **R-130** |
| 13 | T-P22 rejects C-072…C-076, D-045 or the new risk links because knowledge was handwritten or impl-only IDs are absent on `gen`. | Low | Claims and K items generated mechanically; merge precedent retained and T-P22 rerun on impl; **R-131** |
| 14 | The owner pastes Kaggle `hours:`/`state.tar` lines for HF, or S-017 demands notebook cells and a Colab URL from the new runner. | Medium | Exact `budget-job:` grammar, numeric stage codes, HF artifacts and separate postcondition branch; notebooks/frozen checks unchanged; **R-132** |
| 15 | The CPU smoke test is presented as proof that the full GPU pipeline works or will finish within 20 hours. | High | C-076/D-045 explicitly limit the evidence; GPU availability, full training and duration remain UNVERIFIED behind canary and G-001; **R-133** |
| 16 | The platform switch is characterised as evading Kaggle's block, or the owner loses the old platform's hours in the transition. | Medium | Gate records an owner-directed provider switch after closing Kaggle with its existing `<hours>` rules; exact run2.3 example; ledger keeps all platforms and RUN 3 starts fresh counts, not a fresh budget; **R-122**, **R-132** |
| 17 | An HF Job is still Running when the response is written, or automatic retries hide several billed attempts under one ID. | Medium | Report accepts terminal Jobs only; `--attempts 1`; timeout fallback for unavailable duration; **R-122**, **R-123** |

**Convergence.** This round adds R-122…R-133: no new Critical risk. Every High failure story has a named control; those
controls depending on the new runner or real HF GPU remain `open` and are not represented as tested. The planning-only
checks cover command/pin existence and synthetic accounting. Implementation dry runs, the billed canary and the owner's
run must close the execution evidence gap; no frozen test or notebook is weakened to do so.
