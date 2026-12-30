# Amendment 03 — standalone Hugging Face Jobs training and billed-job accounting (D-045)

**Requested by:** the owner, 2026-12-30 UTC, after Colab was closed, Kaggle blocked the consented RVC workload and an HF
CPU smoke test succeeded.
**Baseline:** protocol v3.6 as pinned by D-041; the plan as amended by Amendments 01 and 02, implementation halted at
G-004 RUN 2. Amendment 02 and commit `657cb17` are the structural precedent. Global protocol v4.1 was read only to satisfy
the standing protocol-loading instruction; it is **not adopted** and no global protocol/freeze upgrade is performed.
**Scope:** forward changes only to S-017 onward. S-000…S-016 are complete and are not reopened. No frozen file, notebook,
`eval/thresholds.json`, `tests/python/interfaces.json`, manifest or `.github/workflows/` change is made. The live
`GATE-G-004.md` is not answered or switched on `gen`; the standalone runner is not implemented in this planning session.

## What changes

| Area | Change in this plan | Where |
|---|---|---|
| Third platform | Add `hf_jobs` to `PLATFORM`, `PLATFORM_EXPECTED`, consent and `switch-platform`; a Kaggle RUN 2 switch starts RUN 3 | D-035, D-045, G-004, S-017 |
| Two time measures | Preserve stage-based `gpu_hours`/`budget-voice.json` invariants; account HF Starting + Running billing separately in the shared 20-hour ledger | D-035 §GPU time/§Voice ledger, D-045, S-017 action 2a |
| Complete billed-job reporting | Exact `budget-job:` grammar for every terminal Job, per-minute round-up, timeout fallback, `budget-job: none`, unique-ID replay and non-decreasing totals | D-035, G-004; synthetic cases in research/spikes/hf-jobs-amendment-03 |
| Ledger schema | Add `hf_jobs` (missing = 0.0); `total = colab + kaggle + hf_jobs + unlogged`; retain replacement-in-place issues and integer ten-thousandths | D-035 §Voice ledger, S-017 post-conditions |
| Standalone runner | Specify non-frozen `tools/hf_jobs_runner.py`, optional helper and dry run on `impl`, reusing `singvst_train.pipeline` and all existing stage/CLI contracts | D-045, S-017, HANDOFF |
| Execution interface | Exact env file and `hf jobs run` form, full commit pin, `--attempts 1`, remaining-budget `--timeout`, self-stop, flavour choices and resource checks | D-045, G-004 |
| Safe continuation | Durable per-Job manifests, atomic heartbeats, readback/final hashes and strict `RESUME` validation; no Kaggle `state.tar` assumption | D-045; R-125, R-130 |
| Privacy/secrets | Read-only private recording mount, private `:rw` output bucket and sync-back; token only through `--secrets HF_TOKEN`; owner token login, not OAuth; no audio/package publication | D-035 visibility, D-045, G-004 |
| Evidence limits | Pin CUDA development image by digest; require a billed GPU canary and label full GPU execution/duration UNVERIFIED | C-075/C-076, D-045, plan/ENVIRONMENT.md |
| Post-conditions | Commit HF manifests with the numeric/log-only upload; broaden the existing non-frozen checker on `impl`, not on `gen` | S-017 actions/Outputs/Done when |
| Documentation | T-P20 may run in the standalone runner; budget amendment covers both notebook and HF dry runs; S-018 documents the new route | HANDOFF.src.md, S-018 |
| Audit and review | New decision D-045; claims C-072…C-076 and generated K items; risks R-122…R-133; cold-read pass 16 and pre-mortem round 8 | tools/gen/claims.py, premortem/, the files above |

## Exact accounting contract

On HF Jobs the `<hours>` part is not `hours-used:` and not a notebook `hours:`/`state.tar` line. It is one line per Job,
oldest first:

```text
budget-job: <24-hex JOB_ID> <COMPLETED|ERROR|CANCELED|DELETED> <billable_secs|unavailable> <timeout_secs>
```

or exactly `budget-job: none`. All Jobs are terminal. For a started Job, integer `billable_secs` is
`min(durations.total_secs, timeout_secs)`, a conservative server-side Starting + Running upper bound that may include
unbilled scheduling; `running_secs` alone would omit Starting and is not accepted. A never-started Job reports 0;
`unavailable` after startup conservatively charges the full timeout. Each Job is rounded up to billed minutes before
conversion to decimal hours with the existing integer-ten-thousandths rule. The ledger replays unique Job IDs in issue
order, so re-entering the owning issue's response can correct it without double-counting or making a counted Job
disappear. Attempts are fixed at one so the timeout is a valid upper bound for the ID. Label-filtered live discovery
includes a not-yet-ledgered canary and rejects concurrent same-voice Jobs.

The exact no-later-batch example for leaving Kaggle RUN 2 is:

```text
switch-platform: hf_jobs
hours-used: none
no-gpu
```

This records Version 6 under Kaggle's existing rules. Any later batch version since `run2.2` adds its own existing Kaggle
line, oldest first; interactive CPU tests create no batch versions. The departing response is archived as RUN 2.3 with
`switch_to: "hf_jobs"`. RUN 3 then starts on HF Jobs with `RESUME=False`, `PRIOR_VOICE_GPU_HOURS=0.0` at the initial
switch, and a fresh 0-of-3 `failed:` allowance—not a fresh hour budget.

## Measured evidence (1.3.6, PK-04/PK-05)

- **HF interfaces:** primary Jobs configuration, management, pricing, billing and Storage Bucket documentation was opened.
  The installed huggingface_hub 2.8.0 wheel (SHA-256
  `e70940e7dda7b2c49d5bfe521d380501322ba9b96c33745318ffd902793c5ad6`) was inspected and its CLI help executed for
  `jobs run`, `auth login` and `buckets sync`. Its source exposes `started_at`, server-side `durations.total_secs`,
  `scheduling_secs` and `running_secs`, plus label-filtered `list_jobs` and `inspect_job`; the accounting contract uses
  capped `total_secs`, not the runtime display's `running_secs` alone (C-072…C-074).
- **Image:** Docker Hub's tag API confirms Linux/amd64
  `pytorch/pytorch:2.7.1-cuda12.8-cudnn9-devel@sha256:3d614dfd422b7e43647491cbf07d6acc516c032fc49c594a94afdebd52552fb9`,
  full size 9,356,828,177 bytes (C-075). This is an identity check, not a CUDA/toolchain execution result.
- **Owner smoke/auth evidence:** CPU Job `6b35614196fdc27e8a61095a` downloaded 24 RVC files, 2.40 GB in 16.5 s. The
  original fine-grained token worked after explicit `hf auth login --token`; browser OAuth lacked Jobs write (C-076).
  Full GPU availability, compatibility, persistence, training and duration remain UNVERIFIED.
- **Accounting dry run:** 61 s bills as 2 minutes = 0.0334 h; 3620 total seconds (including 20 startup/scheduling
  seconds beyond 3600 running seconds) as 61 minutes = 1.0167 h; an unavailable duration with an 1800-second timeout as
  0.5000 h; a never-started Job as 0. Unique-Job replay totals 1.5501 h without changing the independent stage-based
  `budget-voice.json` sum. Full input/output is in research/spikes/hf-jobs-amendment-03/output.txt.
- **Frozen compatibility strategy:** no notebook or frozen file is edited. The new runner and checks are non-frozen and
  are implemented only after merge; T-P16/T-P17 and `tools/notebook_dryrun.py` must still pass then.

## Applying it

On the implementation branch, merge the pushed `gen` branch; do not merge to `main` and do not treat this planning merge
as the owner's operational platform switch.

1. Preserve `.checkpoints` from `impl` (merge conflict precedent: keep ours), merge the
   `premortem/ASSUMPTION_AUDIT.md` risk links rather than discarding impl's entries, and recheck T-P22 after the merge.
   `tools/check_postconditions.py` already exists on `impl`, is absent on `gen`, and is not frozen: extend it there for the
   HF gate and artifacts instead of adding a gen-side copy.
2. Implement `tools/hf_jobs_runner.py`, `tools/hf_jobs_runner_dryrun.py` and any optional non-frozen helper/tests exactly
   to D-045. Do not edit the notebooks, frozen files/tests, thresholds, interfaces, manifest or workflows.
3. Run T-P16/T-P17, `tools/notebook_dryrun.py`, the new HF dry run/unit checks, T-P22 and the other relevant T-P tests;
   run `python3.12 tools/check_schema.py`, `python3.12 tools/check_postconditions.py` and
   `sha256sum -c tests/FROZEN_MANIFEST.sha256`. Verify generator stability and scan the diff for tokens/audio.
4. Run the billed `t4-medium` canary before any full RUN; sync and verify its durable output. Record all canary time as a
   `budget-job:`. Keep CUDA/full-training/duration items marked UNVERIFIED until their actual evidence exists.
5. Update EXECUTION_LOG.md, DEVIATIONS.md and checkpoints with the merge, implementation and verification results. Re-run
   the frozen manifest check after every save that touches execution code.
6. Wait for the owner's operational response. On `switch-platform: hf_jobs`, archive the Kaggle issue as
   `GATE-G-004.run2.3.md`, update the ledger with `switch_to: "hf_jobs"`, then open a fresh RUN 3 gate with
   `RESUME=False`, a fresh 0-of-3 `failed:` allowance, `PRIOR_VOICE_GPU_HOURS = ledger total − ledger hf_jobs` (0.0 at
   the initial switch), and D-045's remaining-budget timeout. Do not switch the live gate merely because this amendment
   was merged.
