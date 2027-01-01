# Pre-mortem round 10 — Amendment 05 changed items (D-047 / RUN 4 → fresh RUN 5 transition)

Method: Phase 4 pre-mortem restricted to what changed since round 9 (setup_tiger inner unzip path, pre-budget `failed:`
closure, fresh `RUN=5` transition and `report` checkout/IDs). Existing risk register IDs only; R-130 is explicitly preserved.

- **Scenario 1 — RUN 5 full Job stops immediately with `owner: 3` because `/output/run5` already has state.**
  Cause: leftover files in a run root, or owner manually re-ran with `RESUME=False`. `run5` has never been used on this
  bucket (`run3/` and `run4/` only), and `RESUME=False` failure mode deletes nothing. Mitigation: HANDOFF step 4 specifies
  fresh `/output/run5` only and forbids deleting `run3`/`run4`; if `owner: 3` ever names `run5` prior state the owner must
  stop and report `owner-fixed:` only after fixing a real owner condition (never editing manifests by hand).
- **Scenario 2 — `report --run 5` fails `report error` (exit 3 / owner: 80) at final response.**
  Cause: (a) passing canary-only ID set after full run launched, or omitting a RUN 5 canary/full ID (`cmd_report` requires
  supplied set == all non-prior server Jobs with `singvst_run=5`); (b) passing old `run4.1` Job IDs (`6b3790ed…`,
  `6b379850…`); (c) `report` clone checked out at an older commit whose `ledger.json` lacks `run4.1`, making an old ID appear
  unexpected or a new ID collide. Mitigation: gate sections 4.5, 5 and 7 state the canary-only `report` runs before full
  launch, final `report` passes ALL RUN 5 Job IDs only, and checkout pin == new `EXPECTED_COMMIT` containing `run4.1` ledger.
- **Scenario 3 — `setup_tiger` passes unzip but `pack` later fails on a voicebank file or depth.**
  Checked offline by reading the inner zip central directory (53 entries): `dsacoustic/tiger_acou.onnx`,
  `dsvocoder/tgm_hifigan.onnx`, `dsacoustic/phonemes.txt`, `dsacoustic/tiger_fresh.emb` all exist at the exact relative paths
  `b_pack` quotes. Only `dsconfig.yaml` sits at `tiger/dsconfig.yaml` rather than `dsacoustic/dsconfig.yaml`; helper falls
  back to 0.4 without raising (existing code path). Residual: actual DiffSinger acoustic model file integrity is still
  UNVERIFIED on GPU until `pack`/inference runs — acceptable, gate labels full training UNVERIFIED until completed.
- **Scenario 4 — Budget drift or double-counting RUN 4 billed hours.**
  `run4.1` added 0.1167 + 0.1167 = 0.2334 h on top of 0.6501 → cumulative `hf_jobs = total = 0.8835` h (`LiveBudget` uses
  `max(PRIOR_HF_JOB_HOURS, server_hf_hours)` and excludes Jobs already ledgered). Re-issuing as RUN 5 with
  `PRIOR_HF_JOB_HOURS=0.8835` and `PRIOR_VOICE_GPU_HOURS=0.0` does not reset A-015 (19.1165 h still left before RUN 5 canary).
  Canary refresh `0.8835 + units/10000` leaves `rem_s` far above 36000 s → full `36000`/`32400`.

Assumption-audit addendum (compact, inside this record): no new assumption ID; existing A-011 (consent/privacy), A-015
(20 GPU-hour shared budget) and DR-02 (TIGER pinned SHA-256) are re-confirmed unchanged. Residual-risk note: only low
operational residuals above remain (owner env/label typo caught by `owner: 80` before training; unverified full training
quality/time remains for G-001). R-130 (partial-state resume) is NOT relaxed — mitigation preserved verbatim.
