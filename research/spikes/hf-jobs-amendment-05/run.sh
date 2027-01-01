#!/usr/bin/env bash
# Amendment 05 offline spike: verifies nested TIGER inner zip layout and D-045 resume-guard outcomes for pre-budget abort.
set -euo pipefail
python3 - <<'PY'
import io, zipfile, tempfile, pathlib, math, subprocess, sys

INNER = "pack/TIGER_DS_v102_PACK/Voice Library/TIGER_DS_v102.zip"
REQUIRED_INNER = [
    "dsacoustic/tiger_acou.onnx", "dsvocoder/tgm_hifigan.onnx",
    "dsacoustic/phonemes.txt", "dsacoustic/tiger_fresh.emb", "dsconfig.yaml",
]
print("expected inner zip path after outer extract:", INNER)

# Build fixture outer+inner matching published central-directory layout recorded in D-047
ib = io.BytesIO()
with zipfile.ZipFile(ib, "w") as z:
    for n in REQUIRED_INNER:
        z.writestr(n, b"fixture:" + n.encode())
outer_names = [
    "TIGER_DS_v102_PACK/install_usage_guide.url", "TIGER_DS_v102_PACK/OpenUTAU Plugins/",
    "TIGER_DS_v102_PACK/OpenUTAU Plugins/diffs_en_tgm_alpha.dll", "TIGER_DS_v102_PACK/OpenUTAU Plugins/diffs_es.dll",
    "TIGER_DS_v102_PACK/readme.txt", "TIGER_DS_v102_PACK/Voice Library/", INNER.replace("pack/", "", 1),
]
print("outer zip member count (expected 7):", len(outer_names))

with tempfile.TemporaryDirectory() as t:
    vb = pathlib.Path(t) / "voicebank"
    vb.mkdir()
    with zipfile.ZipFile(vb / "TIGER_DS_v102_PACK.zip", "w") as z:
        for n in outer_names:
            z.writestr(n, b"" if n.endswith("/") else (ib.getvalue() if n.endswith(".zip") else b"x"))
    old_cmd = "python -m zipfile -e TIGER_DS_v102_PACK.zip pack && python -m zipfile -e 'pack/Voice Library/TIGER_DS_v102.zip' tiger"
    rc_old = subprocess.run(old_cmd, shell=True, cwd=vb, capture_output=True).returncode
    new_cmd = f"python -m zipfile -e TIGER_DS_v102_PACK.zip pack && python -m zipfile -e '{INNER}' tiger"
    rc_new = subprocess.run(new_cmd, shell=True, cwd=vb, capture_output=True).returncode
    print("old command rc (expected non-zero):", rc_old)
    print("new command rc (expected 0):", rc_new)
    assert rc_old != 0 and rc_new == 0
    for rel in REQUIRED_INNER:
        ok = (vb / "tiger" / rel).is_file()
        print(f"extracted tiger/{rel}: {ok}")
        assert ok

# D-045 resume guard predicates on pre-budget abort layout (params.json + manifest present, out/budget.json absent)
def resume_guard(run_dir, resume):
    run_dir = pathlib.Path(run_dir)
    run_root_state = (run_dir / "params.json").exists() or (run_dir / "state").exists() or (run_dir / "out").exists()
    prior_manifests = list((run_dir / "jobs").glob("*.json")) if (run_dir / "jobs").is_dir() else []
    if not resume:
        if run_root_state or prior_manifests:
            raise ValueError("owner: 3 RESUME is False but run state/manifest exists")
        return "RESUME=False clean"
    if not run_root_state or not prior_manifests:
        raise ValueError("owner: 3 RESUME is True but no prior run state")
    if not (run_dir / "out" / "budget.json").is_file():
        raise ValueError("owner: 3 prior out/budget.json missing")

with tempfile.TemporaryDirectory() as t:
    r4 = pathlib.Path(t) / "run4"
    (r4 / "jobs").mkdir(parents=True)
    (r4 / "params.json").write_text("{}")
    (r4 / "jobs" / ("6" + "b37985096fdc27e8a66080c")).write_text("{}")
    for flag in (False, True):
        try:
            resume_guard(r4, flag)
            print(f"run4 RESUME={flag}: UNEXPECTED PASS"); raise SystemExit(1)
        except ValueError as e:
            print(f"run4 RESUME={flag} -> {e}")
    r5 = pathlib.Path(t) / "run5"
    r5.mkdir()
    print("run5 RESUME=False ->", resume_guard(r5, False))

# Budget and timeout refresh at ledger 0.8835
spent = 0.8835
rem_s = int(math.floor((20 - spent) * 3600))
jt = min(36000, rem_s); ss = min(32400, jt - 3600)
print(f"ledger spent {spent} h -> remaining {rem_s} s -> full timeout {jt} / self-stop {ss}")
assert (jt, ss) == (36000, 32400)
# run4.1 billed hours vectors
for secs in (391, 383):
    mins = math.ceil(secs / 60)
    units = math.ceil(round((mins / 60) * 10**4, 6))
    print(f"billable {secs} s -> {mins} min -> {units/10000.0:.4f} h")
print("ALL AMENDMENT-05 SPIKE CHECKS PASSED")
PY
