"""Post-condition audit of the completed steps (Rule 14, protocol v3.6; plan/AMENDMENT-01.md AM-05).

Usage: python3.12 tools/check_postconditions.py        (standard library only; exit 0 when every artifact passes)

For every artifact a completed step lists under `Outputs` in plan/PLAN.md this checks that it exists, is non-empty and passes a
sanity check (parses, holds the expected fields or sections). One line per artifact: `ok` or `FAIL` with the reason.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT.parent
HOME = Path.home()
results = []


def check(step, label, ok, why=""):
    results.append(ok)
    print(f"{'ok  ' if ok else 'FAIL'} {step:<6} {label}" + ("" if ok else f"  -- {why}"))


def nonempty(p):
    return p.exists() and (p.is_dir() and any(p.iterdir()) or p.is_file() and p.stat().st_size > 0)


def text(p):
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""


def file_with(step, rel, *needles, base=ROOT):
    p = base / rel
    missing = [n for n in needles if n not in text(p)]
    check(step, rel, nonempty(p) and not missing, "missing or empty" if not nonempty(p) else f"lacks {missing}")


def implemented(step, rel, names):
    src = text(ROOT / rel)
    left = [n for n in names if f'NotImplementedError("{n}")' in src]
    check(step, f"{rel} bodies implemented ({len(names)})", nonempty(ROOT / rel) and not left, f"still stubbed: {left}")


def log_row(step):
    rows = [ln for ln in text(ROOT / "EXECUTION_LOG.md").splitlines() if re.match(rf"^\| [^|]+ \| {re.escape(step)} \| \d+ \| pass \|", ln)]
    check(step, f"EXECUTION_LOG.md has a pass row for {step}", bool(rows), "no pass row")


# ---- S-000 environment and records
state = json.loads(text(ROOT / ".checkpoints" / "state.json") or "{}")
check("S-000", ".checkpoints/state.json phase impl, stores recorded", state.get("phase") == "impl" and "commit_at_impl" in state.get("knowledge_store", {}), "phase or knowledge_store.commit_at_impl missing")
check("S-000", ".git/singvst-trailers", nonempty(ROOT / ".git" / "singvst-trailers") and "Co-Authored-By:" in text(ROOT / ".git" / "singvst-trailers"), "empty")
file_with("S-000", "EXECUTION_LOG.md", "| UTC time | Step | Attempt | Result (pass/fail/blocked) | Commit before this row | Note |")
file_with("S-000", "DEVIATIONS.md", "| UTC time | Step | Plan says | Done instead | Why (rule applied) |")
for rel in ("store-lessons/.git", "store-knowledge/.git", "rvc/.git", "hosts-now.txt"):
    check("S-000", f"../{rel}", nonempty(PARENT / rel), "missing")
rvc_head = subprocess.run(["git", "-C", str(PARENT / "rvc"), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
check("S-000", "../rvc at 81eed5e", rvc_head == "81eed5e8f68b6bed1789f682fe78cdd324495afc", rvc_head)
for rel in ("JUCE/modules", "Catch2/src", "ort/lib/libonnxruntime.so.1.31.0"):
    check("S-000", f"$HOME/deps/{rel}", nonempty(HOME / "deps" / rel), "missing")
for tree, exe in (("build-core", "tests/cpp/singvst_tests"), ("build-asan", "tests/cpp/singvst_tests"), ("build-tsan", "tests/cpp/singvst_tests"),
                  ("build-full", "tests/cpp/singvst_plugin_tests")):
    check("S-000", f"../{tree}/{exe}", nonempty(PARENT / tree / exe), "not built")
check("S-000", "../venv-lock/bin/python", (PARENT / "venv-lock" / "bin" / "python").exists(), "missing")
for s in ("S-000", "S-001", "S-002", "S-003", "S-004", "S-005", "S-006", "S-007", "S-008", "S-009", "S-010", "S-011", "S-012", "S-013", "S-014", "S-015", "S-016"):
    log_row(s)

# ---- S-002 ... S-009 core sources (D-033: each step adds its module; stubs.cpp deleted at S-009)
for step, files in (("S-002", ["lyrics.cpp", "g2p.cpp", "align.cpp"]), ("S-003", ["synthesis.cpp"]), ("S-004", ["voice.cpp", "sha256.cpp"]),
                    ("S-005", ["playback.cpp"]), ("S-006", ["midifile.cpp"]), ("S-007", ["random.cpp", "ort_runtime.cpp", "resample.cpp"]),
                    ("S-008", ["guide_engine.cpp", "converter_engine.cpp"]), ("S-009", ["render.cpp", "take_cache.cpp"])):
    for f in files:
        check(step, f"core/src/{f}", nonempty(ROOT / "core" / "src" / f) and "NotImplemented (" not in text(ROOT / "core" / "src" / f), "missing or stubbed")
check("S-009", "core/src/stubs.cpp deleted", not (ROOT / "core" / "src" / "stubs.cpp").exists(), "still present")
file_with("S-008", "research/spikes/s008-external-data/output.txt", "external data", "guide part 0", "guide part 1", "exit: 0")
file_with("S-008", "research/spikes/s008-external-data/run.sh", "SINGVST_DEBUG_RUNS=1")

# ---- S-010 CLI
file_with("S-010", "cli/main.cpp", "--check-voice", "provenance.json")
file_with("S-010", "cli/CMakeLists.txt", "singvst_git_commit")
file_with("S-010", "cli/git_commit.cmake", "rev-parse HEAD")
binary = PARENT / "build-core" / "cli" / "singvst-render"
usage = subprocess.run([str(binary)], capture_output=True, text=True) if binary.exists() else None
check("S-010", "singvst-render without arguments exits 2 with usage", usage is not None and usage.returncode == 2 and "usage:" in usage.stderr, "binary missing or wrong exit")

# ---- S-011 plugin
file_with("S-011", "plugin/PluginProcessor.cpp", "TakeSlot", "kCancelAck", "cachedRender")
file_with("S-011", "plugin/PluginEditor.h", "struct EditorStatus")
file_with("S-011", "plugin/PluginEditor.cpp", "launchAsync")
file_with("S-011", "docs/UNVERIFIED.md", "## Editor", "## Converter", "## Training notebooks", "De-reverb path")

# ---- S-012 ... S-015 toolkit
implemented("S-012", "python/singvst_train/prepare.py", ["split_heldout", "slice_on_silence", "normalise", "build_dataset_manifest", "dereverb"])
implemented("S-012", "python/singvst_train/pipeline.py", ["content_hash", "run_stages", "atomic_write_text"])
implemented("S-012", "python/singvst_train/provenance.py", ["collect", "write_sidecar"])
implemented("S-012", "python/singvst_train/metrics.py", ["load_pyworld", "extract_f0", "cents", "score_f0", "normalise_text", "wer", "cosine", "judge"])
implemented("S-012", "python/singvst_train/pack.py", ["pack_voice"])
implemented("S-012", "python/singvst_train/security.py", ["scan_secrets"])
implemented("S-012", "python/singvst_train/cli.py", ["build_parser", "main"])
implemented("S-013", "python/singvst_train/export_rvc.py", ["export_synth", "export_content", "make_test_weights", "parity"])
check("S-013", "plan/ENVIRONMENT.md records the Hugging Face revision", re.search(r"revision `[0-9a-f]{40}`", text(ROOT / "plan" / "ENVIRONMENT.md")) is not None, "no 40-hex revision")
implemented("S-014", "python/singvst_train/rvc_files.py", ["write_filelist", "copy_config", "train_command", "latest_weights"])
implemented("S-015", "python/singvst_train/evaluate.py", ["transpose_semitones", "evaluate_voice"])
g5 = text(ROOT / "GATE-G-005.md")
check("S-015", "GATE-G-005.md answered", "## Response" in g5 and g5.split("## Response", 1)[1].strip().startswith("use-tiger"), "no recorded response")

# ---- S-016 notebooks
for name in ("train_voice_colab.ipynb", "train_voice_kaggle.ipynb"):
    nb = json.loads(text(ROOT / "notebooks" / name) or "{}")
    code = [c for c in nb.get("cells", []) if c.get("cell_type") == "code"]
    ok = nb.get("nbformat") == 4 and len(code) == 19 and all(c.get("outputs") == [] and c.get("execution_count") is None for c in code)
    check("S-016", f"notebooks/{name}: nbformat 4, 19 code cells, no outputs", ok, f"nbformat {nb.get('nbformat')}, {len(code)} code cells")
file_with("S-016", "tools/notebook_dryrun.py", "def s10_owner_stops")
file_with("S-016", "EXECUTION_LOG.md", "### S-016 `tools/notebook_dryrun.py` output", "0 failure(s)")

# ---- S-017 (in progress): the open gate and HF Jobs runner (D-045, AMENDMENT-03)
g4 = text(ROOT / "GATE-G-004.md")
g1_done = text(ROOT / "GATE-G-001.md")
if not g4 and g1_done:
    check("S-017", "S-017 complete: GATE-G-001.md present with ## Response after G-004 archive", "## Response" in g1_done, "missing G-001 Response section")
else:
    g4 = text(ROOT / "GATE-G-004.md")
    pins = set(re.findall(r"\b([0-9a-f]{40})\b", g4))
    has_colab = any(f"/blob/{p}/notebooks/train_voice_colab.ipynb" in g4 for p in pins)
    has_kaggle = any(f"/blob/{p}/notebooks/train_voice_kaggle.ipynb" in g4 for p in pins)
    if 'PLATFORM_EXPECTED = "kaggle"' in g4 or "`PLATFORM_EXPECTED` = `kaggle`" in g4 or "Kaggle, RUN" in g4:
        plat_ok, plat_why = has_kaggle and bool(pins), "missing Kaggle link at pinned commit"
    elif 'PLATFORM_EXPECTED = "colab"' in g4 or "Colab, RUN" in g4:
        plat_ok, plat_why = has_colab and bool(pins), "missing Colab link at pinned commit"
    elif "hf_jobs" in g4 and "hf-job.env" in g4:
        plat_ok = (bool(pins) and "sha256:3d614dfd422b7e43647491cbf07d6acc516c032fc49c594a94afdebd52552fb9" in g4
                   and "--secrets HF_TOKEN" in g4 and "--attempts 1" in g4 and "--timeout" in g4 and "canary" in g4)
        plat_why = "HF Jobs route lacks pin/image digest/secrets/timeout/canary details"
    else:
        plat_ok, plat_why = False, "gate names no recognised platform route"
    check("S-017", "GATE-G-004.md pins a 40-hex EXPECTED_COMMIT and its platform route", plat_ok, plat_why)
    check("S-017", "GATE-G-004.md has ## Response section", "## Response" in g4, "missing Response section")

led_files = sorted((ROOT / "results").glob("*/ledger.json")) if (ROOT / "results").is_dir() else []
if led_files:
    for lf in led_files:
        try:
            led = json.loads(lf.read_text(encoding="utf-8"))
            def c4(x):
                import math
                return math.ceil(round(float(x) * 10 ** 4, 6))
            hf_units = sum(c4(j["billed_hours"]) for r in led.get("issues", []) for j in (r.get("jobs") or [])) or c4(led.get("hf_jobs", 0.0))
            if hf_units == 0 and led.get("hf_jobs"):
                hf_units = c4(led["hf_jobs"])
            tot_ok = abs(c4(led["total"]) - (c4(led.get("colab", 0)) + c4(led.get("kaggle", 0)) + c4(led.get("hf_jobs", 0)) + c4(led.get("unlogged", 0)))) <= 0
            check("S-017", f"{lf.relative_to(ROOT)} totals = colab + kaggle + hf_jobs + unlogged", tot_ok,
                  f"total {led.get('total')} != sum of parts")
        except Exception as exc:
            check("S-017", f"{lf.relative_to(ROOT)} ledger parses", False, str(exc))
else:
    check("S-017", "results/<VOICE>/ledger.json exists and parses", False, "no ledger.json found")

# Non-frozen D-045 runner and offline dry run
file_with("S-017", "tools/hf_jobs_runner.py", "def run_canary", "def cmd_report", "def main", "run_stages")
file_with("S-017", "tools/hf_job_common.py", "def validate_env", "def launch_timeouts", "def set_hf_issue_record")
runner_src = text(ROOT / "tools" / "hf_jobs_runner.py")
imports_nb = re.search(r"(^|\n)\s*(import\s+nbformat|from\s+nbformat)", runner_src) is not None
check("S-017", "HF runner never imports or executes a notebook", not imports_nb and ".ipynb" not in runner_src, "notebook import reference found")
dry = subprocess.run([sys.executable, str(ROOT / "tools" / "hf_jobs_runner_dryrun.py")], cwd=ROOT, capture_output=True, text=True, timeout=240)
check("S-017", "tools/hf_jobs_runner_dryrun.py exits 0 with 0 failure(s)", dry.returncode == 0 and "0 failure(s)" in dry.stdout, (dry.stdout + dry.stderr)[-200:])

# Committed HF run upload members: final-hashes.json digest and coverage checks (once a run is committed)
fh_files = sorted((ROOT / "results").glob("*/run*/final-hashes.json")) if (ROOT / "results").is_dir() else []
for fh in fh_files:
    d = fh.parent
    try:
        doc = json.loads(fh.read_text(encoding="utf-8"))
        members = doc.get("members", {})
        on_disk = {p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file()} - {"final-hashes.json", "verdict.bound.json"}
        dig_ok = doc.get("algorithm") == "sha256" and set(members) == on_disk
        if dig_ok:
            import hashlib
            for rel, want in members.items():
                got = hashlib.sha256((d / rel).read_bytes()).hexdigest()
                if got != want:
                    dig_ok = False
                    break
        check("S-017", f"{fh.relative_to(ROOT)} covers and hashes committed upload members", dig_ok, "hash or coverage mismatch")
    except Exception as exc:
        check("S-017", f"{fh.relative_to(ROOT)} valid JSON", False, str(exc))

# ---- S-018 documentation and notices (Rule 14)
rd = text(ROOT / "README.md")
sec = re.search(r"^## What it does\n(.*?)(?=^## |\Z)", rd, re.M | re.S)
bullets = [l for l in sec.group(1).splitlines() if l.lstrip().startswith(("- ", "* "))] if sec else []
check("S-018", "README.md has ## What it does bullets all citing a test ID and a ## Limits and care section",
      bool(bullets) and all(re.search(r"\bT-P?\d{2,3}\b", b) for b in bullets) and "## Limits and care" in rd,
      "missing What it does bullets, test citations or Limits and care")
pm = text(ROOT / "docs/PARAMETERS.md")
pm_rows = [l for l in pm.splitlines() if l.startswith("| ") and not l.startswith("| ID |")]
check("S-018", "docs/PARAMETERS.md has exactly 5 parameter rows", len(pm_rows) == 5, f"{len(pm_rows)} rows")
tpn = text(ROOT / "THIRD_PARTY_NOTICES.md")
tpn_heads = re.findall(r"^## (.+)$", tpn, re.M)
check("S-018", "THIRD_PARTY_NOTICES.md ^## count matches 6 expected components and sections non-empty",
      len(tpn_heads) == 6 and all(len(s.strip()) > 100 for s in re.split(r"^## .*$", tpn, flags=re.M)[1:]),
      f"headings {tpn_heads}")
file_with("S-018", "tools/gen/parameters.py", "params.hpp", "kParams")
file_with("S-018", "README.md", "Limits and care")

# ---- S-REVIEW report (Rule 14 artifact; exit-0 conditions independent of D-044 budget gate)
cr_path = ROOT / "reviews/CODE_REVIEW.md"
cr = text(cr_path)
check("S-REVIEW", "reviews/CODE_REVIEW.md exists and has four area sections",
      bool(cr) and all(h in cr for h in ("## 1. ", "## 2. ", "## 3. ", "## 4. ")) and "## Findings" in cr, "missing section")
cr_rows = [l for l in cr.splitlines() if l.startswith("| F-")]
def row_ok(l):
    cells = [c.strip() for c in l.strip().strip("|").split("|")]
    if len(cells) < 5:
        return False
    sev_ok = cells[1] in ("Low", "Medium", "High", "Critical")
    loc_ok = re.search(r"\S+:\d+", cells[2]) is not None
    ref_ok = ("R-" in cells[-1]) or re.search(r"\b[0-9a-f]{40}\b", cells[-1]) is not None
    return sev_ok and loc_ok and ref_ok
check("S-REVIEW", "CODE_REVIEW findings rows all have severity, file:line and fix commit or R-###, none Critical/High",
      len(cr_rows) >= 5 and all(row_ok(l) for l in cr_rows) and not any(("| High |" in l or "| Critical |" in l) for l in cr_rows),
      f"{len(cr_rows)} finding rows")
check("S-REVIEW", "CODE_REVIEW quotes measured coverage command and states no open Critical/High",
      "coverage run --include=" in cr and "No Critical or High finding is open" in cr, "coverage command or severity statement missing")

# ---- S-ADVERSARIAL report and probe outputs (Rule 14 artifact)
ar_path = ROOT / "reviews/ADVERSARIAL_REVIEW.md"
ar = text(ar_path)
adv_rows = [l for l in ar.splitlines() if l.startswith("| B-")]
check("S-ADVERSARIAL", "ADVERSARIAL_REVIEW.md has boundary rows naming probe script, output file and verdict",
      len(adv_rows) >= 12 and all(len(l.strip().strip("|").split("|")) >= 6 for l in adv_rows)
      and ("Open Critical breaks: 0" in ar) and ("Open High breaks: 0" in ar), f"{len(adv_rows)} boundary rows")
adv_out = sorted((ROOT / "research/spikes/adversarial/outputs").glob("*.txt")) if (ROOT / "research/spikes/adversarial/outputs").is_dir() else []
check("S-ADVERSARIAL", "all committed adversarial probe outputs (>=13) exist and are non-empty",
      len(adv_out) >= 13 and all(f.stat().st_size > 0 for f in adv_out), f"{len(adv_out)} output files")
check("S-ADVERSARIAL", "confirmed latest_weights break links to fix commit and proposed test / R-###",
      "6816a0aaf1ce2ee6ef37633d3fe6176b88ace61b" in ar and "PROP-WEIGHTS-1" in ar and "R-121" in ar, "missing break linkage")

# ---- S-MUTATE report artifacts (D-044 budget gate itself halts S-MUTATE; artifact rows verify report, not target pass)
mr = text(ROOT / "reviews/MUTATION.md")
mt_rows = [l for l in mr.splitlines() if l.startswith("| MT-")]
check("S-MUTATE", "reviews/MUTATION.md exists with per-module table, D-044 scores and halt record",
      bool(mr) and '## "tests to add"' in mr and "module      total killed timeout survived no_tests  score" in mr
      and "0.716" in mr and "0.234" in mr and "HALT" in mr.upper(), "missing S-MUTATE report sections or printed table")
check("S-MUTATE", "MUTATION.md tests-to-add rows are complete (each has test ID, mutant prefix, behaviour and suffix sets)",
      len(mt_rows) >= 20 and all(len(l.strip().strip("|").split("|")) == 6 for l in mt_rows), f"{len(mt_rows)} MT rows")
mo = text(ROOT / "reviews/mutate-output.txt")
check("S-MUTATE", "reviews/mutate-output.txt holds raw tools/mutate.sh output (pip check, pytest 9.1.1, per-module scores)",
      "No broken requirements found." in mo and "pytest 9.1.1" in mo and "== D-044 gate scope" in mo and len(mo) > 1500, "raw output missing")

# ---- lessons and knowledge items (Rules 11, 12)
schema = subprocess.run([sys.executable, str(ROOT / "tools" / "check_schema.py")], capture_output=True, text=True, cwd=ROOT)
check("all", "lessons/ and knowledge/ pass tools/check_schema.py", schema.returncode == 0, schema.stdout.strip()[-200:])

print(f"\n{sum(results)}/{len(results)} post-conditions hold")
sys.exit(0 if all(results) else 1)
