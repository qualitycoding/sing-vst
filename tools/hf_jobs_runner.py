#!/usr/bin/env python3
"""D-045 standalone Hugging Face Jobs runner (no Jupyter, never imports or executes a notebook).

Subcommands:
  run      execute the D-035 training pipeline inside an HF Job (stage-based budget + provider-billed accounting)
  canary   verify environment, CUDA, build, small CUDA op and durable write under <root>/canary/<JOB_ID>/
  report   run on the owner's machine: print exact G-004 `budget-job:` lines from terminal Jobs

Pure config/accounting helpers live in tools/hf_job_common.py (stdlib only). This module imports torch or
huggingface_hub only inside functions that actually run on the Job or call the HF API.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import glob
import json
import math
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tarfile
import threading
import time
import traceback
import uuid
from pathlib import Path
from typing import Any, Callable

_TOOLS_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _TOOLS_DIR.parent
for _p in (str(_TOOLS_DIR), str(_REPO_ROOT / "python")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import hf_job_common as C  # noqa: E402
from hf_job_common import OwnerError, SessionEnd, BudgetStop, RunnerError  # noqa: E402

REPO_GIT_URL = "https://github.com/qualitycoding/sing-vst"
RVC_GIT_URL = "https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI.git"

# Verbatim small in-venv scripts (same commands and semantics as D-035's stage table)
_WAV_PY = """
import sys, pathlib, soundfile as sf
src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); dst.mkdir(exist_ok=True)
files = sorted(p for p in src.iterdir() if p.suffix.lower() in (".wav", ".flac"))
if not files: sys.exit("no .wav or .flac recordings in %s" % src)
stems = [p.stem for p in files]
if len(set(stems)) != len(stems): sys.exit("two recordings share a name: " + ", ".join(sorted(s for s in set(stems) if stems.count(s) > 1)))
for p in files:
    data, rate = sf.read(str(p)); sf.write(str(dst / (p.stem + ".wav")), data, rate, subtype="PCM_24")
print("wrote %d WAV files to %s" % (len(files), dst))
"""
_COPY_PY = """
import json, shutil, sys, pathlib, soundfile as sf
split = json.load(open("split.json")); secs = {}
for part in ("train", "heldout"):
    shutil.rmtree(part, ignore_errors=True); pathlib.Path(part).mkdir(); secs[part] = 0.0
    for name in split[part]:
        shutil.copy("raw_wav/" + name, part + "/" + name); secs[part] += sf.info("raw_wav/" + name).duration
print("train %.1f s in %d files, heldout %.1f s in %d files" % (secs["train"], len(split["train"]), secs["heldout"], len(split["heldout"])))
sys.exit(3 if (not split["heldout"] or secs["heldout"] < 30.0 or secs["train"] < 600.0) else 0)
"""
_LOAD_PY = """
import sys, torch
c = torch.load(sys.argv[1], map_location="cpu")
print("iteration=%s" % (c.get("iteration", 0) if isinstance(c, dict) else 0))
"""
_PARITY_PY = """
import sys
from pathlib import Path
from singvst_train import export_rvc
d = export_rvc.parity(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
print("parity max abs difference", d)
sys.exit(0 if d <= 1e-3 else 5)
"""
_TRAINING_PY = """
import hashlib, json, pathlib, sys, soundfile as sf
exp, epochs, weights, commit = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
stopped = json.load(open("out/budget.json")).get("stopped_by_budget")
minutes = sum(sf.info(str(p)).duration for p in pathlib.Path("raw_wav").glob("*.wav")) / 60.0
commits = json.load(open("state/commits.json")) if pathlib.Path("state/commits.json").exists() else {}
json.dump({"voice_name": exp, "epochs_requested": epochs, "epochs_trained": stopped if stopped is not None else epochs,
           "stopped_by_budget": stopped is not None, "raw_minutes": round(minutes, 3),
           "weights_sha256": hashlib.sha256(open(weights, "rb").read()).hexdigest(),
           "env_files": sorted(p.name for p in pathlib.Path("out/env").glob("*")), "stage_commits": commits, "commit": commit},
          open("out/training.json", "w"), indent=1, sort_keys=True)
"""
_CEILING_PY = """
import json, pathlib, numpy as np
from resemblyzer import VoiceEncoder, preprocess_wav
enc = VoiceEncoder("cpu")
emb = lambda p: np.asarray(enc.embed_utterance(preprocess_wav(str(p))), dtype=np.float64)
cos = lambda a, b: float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))
train = np.mean([emb(p) for p in sorted(pathlib.Path("train").glob("*.wav"))], axis=0)
held = [emb(p) for p in sorted(pathlib.Path("heldout").glob("*.wav"))]
json.dump({"heldout_vs_train": float(np.mean([cos(h, train) for h in held]))}, open("out/eval/ceiling.json", "w"), indent=1)
"""


def params_dict(cfg: dict[str, Any]) -> dict[str, Any]:
    return {
        "VOICE": cfg["VOICE"], "RUN": cfg["RUN"], "PLATFORM": C.PLATFORM, "DEREVERB": cfg["DEREVERB"],
        "EPOCHS": cfg["EPOCHS"], "SPEAKER_ID": cfg["SPEAKER_ID"], "GUIDE": cfg["GUIDE"],
    }


def params_sha256(params: dict[str, Any]) -> str:
    import hashlib
    return hashlib.sha256(json.dumps(params, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def iso_utc(seconds: float) -> str:
    return datetime.datetime.fromtimestamp(seconds, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def depth_from_dsconfig(voicebank: Path) -> float:
    try:
        text = (voicebank / "dsacoustic" / "dsconfig.yaml").read_text(encoding="utf-8")
        m = re.search(r"^max_depth\s*:\s*([0-9.]+)", text, re.M)
        if m:
            value = float(m.group(1))
            return min(0.4, value / 1000.0 if value > 1 else value)
    except OSError:
        pass
    return 0.4


def is_t_p20_result(xml_path: Path) -> bool:
    import xml.etree.ElementTree as ET
    for case in ET.parse(xml_path).getroot().iter("testcase"):
        if case.get("name") == "test_P20_evaluation_procedure_produces_a_complete_measured_report":
            kids = list(case)
            if len(kids) == 1 and kids[0].tag == "failure":
                last = [l for l in (kids[0].text or "").splitlines() if l.strip()][-1].strip()
                return re.fullmatch(r"tests/python/test_evaluate\.py:\d+: AssertionError", last) is not None
    return False


def make_hf_api(token: str | None = None):
    from huggingface_hub import HfApi
    return HfApi(token=token) if token else HfApi()


def stored_login_token() -> str | None:
    """Resolve the owner's stored token without letting HF_TOKEN/HUGGING_FACE_HUB_TOKEN override another identity.

    Falls back to HF_TOKEN only when no stored login exists (owner may deliberately use an env-only token).
    """
    from huggingface_hub.utils import get_token
    saved = {k: os.environ.get(k) for k in ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN")}
    try:
        for k in saved:
            os.environ.pop(k, None)
        tok = get_token()
    finally:
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v
    return tok or saved.get("HF_TOKEN") or saved.get("HUGGING_FACE_HUB_TOKEN")


def job_env_timeout(view: dict[str, Any], raw_job: Any = None) -> int | None:
    return view.get("timeout_secs")


class Paths:
    def __init__(self, root: Path, raw: Path, singvst: Path, work: Path):
        self.root = Path(root)
        self.raw = Path(raw)
        self.singvst = Path(singvst)
        self.work = Path(work)
        self.rvc = self.work / "rvc"
        self.venv = self.work / "py312"
        self.local = self.work / "local"


class Runner:
    """D-045 session runner. Heavy external commands can be substituted in dry runs via `stage_bodies` and `setup_hook`."""

    def __init__(
        self,
        cfg: dict[str, Any],
        paths: Paths,
        api: Any = None,
        clock: Callable[[], float] = time.time,
        environ: dict[str, str] | None = None,
        stage_bodies: dict[str, Callable[[], None]] | None = None,
        setup_hook: Callable[["Runner"], None] | None = None,
        live_budget: C.LiveBudget | None = None,
    ):
        self.cfg = cfg
        self.p = paths
        self.api = api
        self.CLOCK = clock
        self.environ = os.environ if environ is None else environ
        self.stage_bodies = stage_bodies
        self.setup_hook = setup_hook
        self.job_id = self.environ.get("HF_JOB_ID", "dry-run-" + uuid.uuid4().hex[:8])
        self.root = paths.root
        self.run_dir = self.root / f"run{cfg['RUN']}"
        self.exp = f"{cfg['VOICE']}-run{cfg['RUN']}"
        self.session_t0 = clock()
        self.SESSION = datetime.datetime.fromtimestamp(self.session_t0, datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.session_entry: dict[str, Any] | None = None
        self.seq = 0
        self.stage_int: dict[str, int] = {}
        self.stages_run: list[str] = []
        self.current_stage: str | None = None
        self.stage_t0 = 0.0
        self.last_pgid: int | None = None
        self.batch_size = 8
        self.stop = False
        self.stop_reason = ""
        self.restored_from: str | None = None
        self.failure_code: int | None = None
        self.heartbeat_thread: threading.Thread | None = None
        self.heartbeat_stop = threading.Event()
        self.heartbeat_error: Exception | None = None
        self.budget_lock = threading.Lock()
        self.mirror_local = False
        self._dry_io = {}
        self._current_code = 17
        self.budget_file = self.run_dir / "out" / "budget.json"
        self.voice_file = self.root / "budget-voice.json"
        self.params = params_dict(cfg)
        self.params_hash = params_sha256(self.params)
        self.live = live_budget or (C.LiveBudget(api, cfg["VOICE"], self.job_id, cfg, self.expected_owner_name())
                                   if api is not None else None)

    def expected_owner_name(self) -> str:
        if self.environ.get("HF_JOB_OWNER"):
            return self.environ["HF_JOB_OWNER"]
        if self.api is not None:
            try:
                w = self.api.whoami()
                return w["name"] if isinstance(w, dict) else getattr(w, "name", "") or ""
            except Exception:
                pass
        return ""

    # ---------------- budget bookkeeping (D-035 stage-based, identical formulas) ----------------
    def is_gpu_stage(self, name: str) -> bool:
        return name in C.GPU_STAGES or (name == "prepare" and self.cfg["DEREVERB"])

    def session_ints(self) -> dict[str, int]:
        ints = dict(self.stage_int)
        if self.current_stage is not None and self.is_gpu_stage(self.current_stage):
            ints[self.current_stage] = ints.get(self.current_stage, 0) + C.ceil4((self.CLOCK() - self.stage_t0) / 3600.0)
        return ints

    def run_total_units(self) -> int:
        live_start = self.session_entry["start"] if self.session_entry else None
        b = C.read_json(self.budget_file, {"sessions": []}) or {"sessions": []}
        prior_sessions = sum(C.ceil4(s["gpu_hours"]) for s in b["sessions"] if s.get("start") != live_start)
        return prior_sessions + sum(self.session_ints().values())

    def hours_pair(self) -> tuple[int, int]:
        v = C.read_json(self.voice_file, {"runs": {}}) or {"runs": {}}
        others = sum(C.ceil4(h) for r, h in v["runs"].items() if r != str(self.cfg["RUN"]))
        platform_total = others + self.run_total_units()
        voice_total = platform_total + C.ceil4(self.cfg["PRIOR_VOICE_GPU_HOURS"]) + C.ceil4(self.cfg["KILLED_HOURS"])
        return platform_total, voice_total

    def print_hours(self) -> None:
        p, v = self.hours_pair()
        print(f"hours: platform {p / 10 ** 4:.4f} voice {v / 10 ** 4:.4f}", flush=True)

    def write_budget(self, final: bool = False) -> None:
        with self.budget_lock:
            ints = self.session_ints()
            e = self.session_entry
            if e is None:
                return
            e["gpu_hours"] = C.dec4(sum(ints.values()))
            e["stage_hours"] = {k: C.dec4(v) for k, v in sorted(ints.items())}
            e["session_hours"] = C.dec4(C.ceil4((self.CLOCK() - self.session_t0) / 3600.0))
            e["stages_run"] = list(self.stages_run)
            if final and e["end"] is None:
                e["end"] = iso_utc(self.CLOCK())
            b = C.read_json(self.budget_file, {"gpu_hours": 0.0, "stopped_by_budget": None, "sessions": []})
            for i, s in enumerate(b["sessions"]):
                if s.get("start") == e["start"]:
                    b["sessions"][i] = dict(e)
                    break
            else:
                b["sessions"].append(dict(e))
            total = sum(C.ceil4(s["gpu_hours"]) for s in b["sessions"])
            b["gpu_hours"] = C.dec4(total)
            C.atomic_json(self.budget_file, b)
            v = C.read_json(self.voice_file, {"runs": {}})
            v["runs"][str(self.cfg["RUN"])] = C.dec4(total)
            C.atomic_json(self.voice_file, v)

    def set_budget_key(self, key: str, value: Any) -> None:
        with self.budget_lock:
            b = C.read_json(self.budget_file, {"gpu_hours": 0.0, "stopped_by_budget": None, "sessions": []})
            b[key] = value
            C.atomic_json(self.budget_file, b)

    def _heartbeat_loop(self) -> None:
        while not self.heartbeat_stop.wait(C.HEARTBEAT_INTERVAL):
            try:
                self.flush_durable()
            except Exception as exc:
                self.heartbeat_error = exc
                return

    def stop_heartbeat(self) -> None:
        self.heartbeat_stop.set()
        if self.heartbeat_thread is not None and self.heartbeat_thread.is_alive():
            self.heartbeat_thread.join(timeout=60)
        self.heartbeat_thread = None

    def start_session(self) -> None:
        seqs = []
        for p in self.root.glob("run*/out/budget.json"):
            b = C.read_json(p, {"sessions": []})
            seqs.append(max([s.get("seq", 0) for s in b["sessions"]] or [0]))
        self.seq = 1 + max(seqs or [0])
        self.stage_int, self.stages_run, self.heartbeat_error = {}, [], None
        self.session_entry = {
            "seq": self.seq, "restored_from": self.restored_from, "prior": C.dec4(C.ceil4(self.cfg["PRIOR_VOICE_GPU_HOURS"])),
            "commit": self.cfg["EXPECTED_COMMIT"], "start": iso_utc(self.session_t0), "end": None,
            "gpu_hours": 0.0, "session_hours": 0.0, "stage_hours": {}, "killed_hours": 0.0, "stages_run": [],
        }
        self.write_budget()
        self.heartbeat_stop.clear()
        self.heartbeat_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
        self.heartbeat_thread.start()

    def close_session_entry(self) -> None:
        self.stop_heartbeat()
        if self.session_entry is not None:
            self.write_budget(final=True)

    # ---------------- durable state and manifests ----------------
    def write_params(self) -> None:
        path = self.run_dir / "params.json"
        if path.exists():
            have = json.loads(path.read_text(encoding="utf-8"))
            if have != self.params:
                raise OwnerError(3, f"parameters changed within run {self.cfg['RUN']}: answer `owner-fixed: params` and wait for a new GATE-G-004.md")
        else:
            C.atomic_json(path, self.params)

    def make_dirs(self) -> None:
        run = self.run_dir
        for d in (run / "state", run / "out" / "env", run / "jobs", self.root / "logs" / self.exp,
                  self.root / "weights", self.p.rvc / "logs", self.p.rvc / "assets"):
            d.mkdir(parents=True, exist_ok=True)
        try:
            for link, target in ((self.p.rvc / "logs" / self.exp, self.root / "logs" / self.exp),
                                 (self.p.rvc / "assets" / "weights", self.root / "weights")):
                if link.is_symlink():
                    link.unlink()
                elif link.is_dir() and not any(link.iterdir()):
                    link.rmdir()
                elif link.exists():
                    raise RuntimeError(f"{link} exists and is not a symlink")
                link.symlink_to(target)
        except OSError as exc:
            # Some bucket FUSE mounts disallow symlinks: keep RVC's local paths real and mirror to <root> on flushes.
            self.mirror_local = True
            for local_d in (self.p.rvc / "logs" / self.exp, self.p.rvc / "assets" / "weights"):
                if local_d.is_symlink():
                    local_d.unlink()
                local_d.mkdir(parents=True, exist_ok=True)
            print(f"symlink not supported on output filesystem ({exc}); mirroring checkpoints to {self.root} every heartbeat", flush=True)

    def mirror_outputs(self) -> None:
        if not self.mirror_local:
            return
        for src, dst in ((self.p.rvc / "logs" / self.exp, self.root / "logs" / self.exp),
                         (self.p.rvc / "assets" / "weights", self.root / "weights")):
            if src.exists():
                shutil.copytree(src, dst, dirs_exist_ok=True)

    def prior_run_manifests(self) -> list[dict[str, Any]]:
        out = []
        jdir = self.run_dir / "jobs"
        if jdir.is_dir():
            for f in sorted(jdir.glob("*.json")):
                if f.name.startswith("heartbeat-"):
                    continue
                m = C.read_json(f, None)
                if isinstance(m, dict) and m.get("kind") == "run":
                    out.append(m)
        return out

    def check_resume_and_register(self) -> None:
        """D-045: RESUME=False requires no voice run root or prior non-canary Job manifest; RESUME=True requires matching prior state."""
        run_root_state = (self.run_dir / "params.json").exists() or (self.run_dir / "state").exists() or (self.run_dir / "out").exists()
        prior_runs = self.prior_run_manifests()
        if not self.cfg["RESUME"]:
            if run_root_state or prior_runs:
                raise OwnerError(3, f"RESUME is False but run {self.cfg['RUN']} already has run state or a prior Job manifest on /output")
            self.restored_from = None
        else:
            if not run_root_state or not prior_runs:
                raise OwnerError(3, f"RESUME is True but no prior run manifest/state exists for run {self.cfg['RUN']}: cannot start from scratch")
            prior = prior_runs[-1]
            if prior.get("voice") != self.cfg["VOICE"] or int(prior.get("run", -1)) != self.cfg["RUN"] or prior.get("platform") != C.PLATFORM:
                raise OwnerError(3, "prior manifest voice/RUN/platform does not match this issue")
            if not prior.get("resumable", True):
                raise OwnerError(3, f"prior Job {prior['id']} was marked non-resumable")
            write_params_path = self.run_dir / "params.json"
            if not write_params_path.exists():
                raise OwnerError(3, "prior params.json is missing; refusing to resume without parameter identity")
            have_params = json.loads(write_params_path.read_text(encoding="utf-8"))
            if have_params != self.params:
                raise OwnerError(3, f"parameters changed within run {self.cfg['RUN']}: answer `owner-fixed: params`")
            # Validate marker/budget chain and checkpoint guard before heavy work
            if not (self.run_dir / "out" / "budget.json").is_file():
                raise OwnerError(3, "prior out/budget.json is missing; refusing to resume with broken budget chain")
            self.restored_from = prior["id"]
            print(f"resume: validated prior manifest {prior['id']}; restored_from={self.restored_from}", flush=True)

        # Immutable early manifest for this Job
        early = {
            "id": self.job_id, "kind": "run", "run": self.cfg["RUN"], "voice": self.cfg["VOICE"], "platform": C.PLATFORM,
            "expected_commit": self.cfg["EXPECTED_COMMIT"], "params_sha256": self.params_hash,
            "timeout_secs": int(self.cfg["JOB_TIMEOUT_SECONDS"]), "start": iso_utc(self.session_t0),
            "restored_from": self.restored_from, "resumable": True, "status": "RUNNING",
        }
        early_path = self.run_dir / "jobs" / f"{self.job_id}.json"
        if early_path.exists():
            raise OwnerError(3, f"manifest for Job {self.job_id} already exists")
        C.atomic_json(early_path, early)

    def write_hf_jobs_manifest(self, current_status: str = "RUNNING", failure_code: int | None = None) -> list[dict[str, Any]]:
        """Build RUN-cumulative <root>/run<RUN>/hf-jobs.json covering every same-RUN Job (including canary)."""
        local_meta: dict[str, dict[str, Any]] = {}
        for m in self.prior_run_manifests():
            local_meta[m["id"]] = m
        # Also read canary manifests if stored beside canary outputs? Canary job params come from API environment below.

        views: dict[str, dict[str, Any]] = {}
        api_error = None
        if self.api is not None:
            try:
                for j in self.api.list_jobs(labels={"singvst_voice": self.cfg["VOICE"], "singvst_run": str(self.cfg["RUN"])}):
                    v = C.job_view(j, fallback_timeout=self.cfg["JOB_TIMEOUT_SECONDS"] if getattr(j, "id", None) == self.job_id or C._get(j, "id") == self.job_id else None)
                    views[v["id"]] = v
            except Exception as exc:
                api_error = exc

        # Always include current job and all locally manifested run jobs even if list_jobs failed transiently
        entries: dict[str, dict[str, Any]] = {}
        ids_order = sorted(views.keys(), key=lambda k: views[k].get("created_sort", ""))
        for mid in local_meta:
            if mid not in ids_order:
                ids_order.append(mid)
        if self.job_id not in ids_order:
            ids_order.append(self.job_id)

        # Fetch each known Job's environment for exact per-job params hash/commit and timeout when API is reachable
        env_by_id: dict[str, dict[str, Any]] = {}
        if self.api is not None:
            for jid in ids_order:
                try:
                    raw = self.api.inspect_job(job_id=jid)
                    vv = C.job_view(raw, fallback_timeout=views[jid]["timeout_secs"] if jid in views else None)
                    views[jid] = vv
                    env_by_id[jid] = vv_env_of(raw)
                except Exception:
                    if jid in local_meta:
                        env_by_id[jid] = {}

        for jid in ids_order:
            is_self = jid == self.job_id
            v = views.get(jid)
            meta = local_meta.get(jid)
            env = env_by_id.get(jid, {})
            t_secs = (v and v.get("timeout_secs")) or (meta and meta.get("timeout_secs")) or int(self.cfg["JOB_TIMEOUT_SECONDS"])
            t_secs = int(t_secs)
            exp_commit = (env.get("EXPECTED_COMMIT") if env else None) or (meta and meta.get("expected_commit")) or self.cfg["EXPECTED_COMMIT"]
            p_hash = meta.get("params_sha256") if meta else None
            if not p_hash:
                p_hash = self._params_hash_from_env(env) if env else (self.params_hash if is_self else "")
            if is_self:
                status = current_status
                billable = min(t_secs, max(0, int(self.CLOCK() - self.session_t0)))
                bh = C.billed_hours_value(billable, t_secs)
                resumable = self.failure_code is None and failure_code is None
                fcode = failure_code if failure_code is not None else self.failure_code
            else:
                if v is not None:
                    status = v["stage"] or "UNKNOWN"
                    if status not in C.TERMINAL_STAGES:
                        status = (meta or {}).get("status", "RUNNING")
                    bs = C.job_billable_secs(v["started"], v["total_secs"], t_secs)
                    billable = t_secs if bs is None else bs
                    bh = C.billed_hours_value(bs, t_secs)
                elif meta is not None:
                    status = meta.get("status", "ERROR")
                    billable = int(meta.get("billable_secs", t_secs))
                    bh = float(meta.get("billed_hours", C.billed_hours_value(billable, t_secs)))
                else:
                    continue
                resumable = status == "COMPLETED"
                fcode = (meta or {}).get("failure_code") if (meta and meta.get("failure_code") is not None) else (
                    None if status == "COMPLETED" else 80)
            entries[jid] = {
                "id": jid, "expected_commit": exp_commit, "params_sha256": p_hash, "status": status,
                "billable_secs": billable, "timeout_secs": t_secs, "billed_hours": bh,
                "resumable": bool(resumable), "failure_code": fcode,
            }

        ordered = [entries[jid] for jid in ids_order if jid in entries]
        payload = {"run": int(self.cfg["RUN"]), "jobs": ordered}
        C.atomic_json(self.run_dir / "hf-jobs.json", payload)
        if api_error is not None:
            print(f"warning: live list_jobs unavailable while writing hf-jobs.json ({type(api_error).__name__}); used manifests", flush=True)
        return ordered

    @staticmethod
    def _params_hash_from_env(env: dict[str, Any]) -> str:
        try:
            sub = {k: env[k] for k in ("VOICE", "RUN", "DEREVERB", "EPOCHS", "SPEAKER_ID", "GUIDE")}
            # Reuse validate_env's typed conversions via a full validation only when all keys exist
            merged = {k: str(env[k]) for k in C.ENV_KEYS if k in env}
            cfg = C.validate_env(merged)
            return params_sha256(params_dict(cfg))
        except Exception:
            return ""

    def write_heartbeat_manifest(self, status: str = "RUNNING") -> None:
        hb = {
            "id": self.job_id, "status": status, "ts": iso_utc(self.CLOCK()), "session": self.SESSION,
            "stage": self.current_stage, "stage_gpu_hours_units": sum(self.session_ints().values()),
            "run": self.cfg["RUN"], "expected_commit": self.cfg["EXPECTED_COMMIT"],
        }
        C.atomic_json(self.run_dir / "jobs" / f"heartbeat-{self.job_id}.json", hb)

    def flush_durable(self) -> None:
        self.write_budget()
        self.write_heartbeat_manifest("RUNNING")
        self.mirror_outputs()

    # ---------------- shell and timing ----------------
    def sh(self, cmd: str, cwd: str | Path, timeout: float | None = None) -> tuple[int, str]:
        env = dict(self.environ)
        env["PATH"] = f"{self.p.venv}/bin:" + (env.get("PATH") or os.environ.get("PATH") or os.defpath)
        # Never let ambient user tokens silently override what the job was given; keep HF_TOKEN secret for hub calls
        proc = subprocess.Popen(["bash", "-c", cmd], cwd=str(cwd), env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, bufsize=1, start_new_session=True)
        self.last_pgid = proc.pid
        lines: collections.deque[str] = collections.deque(maxlen=5000)

        def pump():
            assert proc.stdout is not None
            for line in proc.stdout:
                safe = C.redact(line, self.environ)
                print(safe, end="", flush=True)
                lines.append(safe)

        reader = threading.Thread(target=pump, daemon=True)
        reader.start()
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            reader.join(timeout=5)
            return 124, "".join(lines)
        reader.join(timeout=30)
        return proc.returncode, "".join(lines)

    def need(self, rc: int, cmd: str, out: str) -> None:
        if rc != 0:
            raise RuntimeError(f"command failed (rc {rc}): {cmd}\n" + "\n".join(out.splitlines()[-50:]))

    def sh_ok(self, cmd: str, cwd: str | Path) -> str:
        rc, out = self.sh(cmd, cwd)
        self.need(rc, cmd, out)
        return out

    def timed(self, name: str, fn: Callable[[], None]) -> None:
        self._current_code = C.STAGE_CODES.get(name, 16)
        if self.heartbeat_thread is not None and (not self.heartbeat_thread.is_alive() or self.heartbeat_error is not None):
            raise RuntimeError(f"the budget heartbeat is not running: {self.heartbeat_error!r}")
        elapsed = self.CLOCK() - self.session_t0
        if elapsed >= self.cfg["SELF_STOP_SECONDS"]:
            raise SessionEnd()
        if self.live is not None:
            self.live.check_before_stage()
        print(f"session {elapsed / 3600.0:.2f} h; stage {name}", flush=True)
        self.print_hours()
        self.current_stage, self.stage_t0 = name, self.CLOCK()
        try:
            fn()
        finally:
            if self.is_gpu_stage(name):
                self.stage_int[name] = self.stage_int.get(name, 0) + C.ceil4((self.CLOCK() - self.stage_t0) / 3600.0)
            self.current_stage = None
            C.atomic_json(self.run_dir / "state" / "last-flush.json", {"stage": name, "ts": iso_utc(self.CLOCK())})

    def archived(self, group: str, base: str | Path, paths: tuple[str, ...], download: Callable[[], None]) -> None:
        """D-035 step (5) archived download: restore from <root>/assets-archive/<group> when SHA256SUMS matches."""
        base = Path(base)
        arch = self.root / "assets-archive"
        gdir, sums = arch / group, arch / "SHA256SUMS"
        lines = sums.read_text(encoding="utf-8").splitlines() if sums.exists() else []
        mine = [ln for ln in lines if ln.split(None, 1)[1:] and ln.split(None, 1)[1].startswith(group + "/")]
        base.mkdir(parents=True, exist_ok=True)
        self.sh("df -h /tmp " + shlex.quote(str(base)), "/")
        if gdir.exists() and mine:
            (arch / f".{group}.sums").write_text("\n".join(mine) + "\n", encoding="utf-8")
            rc, _ = self.sh(f"sha256sum -c --quiet .{group}.sums", arch)
            if rc == 0:
                self.sh_ok(f"cp -a {shlex.quote(str(gdir))}/. {shlex.quote(str(base))}/", "/")
                return
            shutil.rmtree(gdir, ignore_errors=True)
        download()
        new = []
        for rel in paths:
            src = base / rel
            dst = gdir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.is_dir():
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(src, dst)
        for f in sorted(p for p in gdir.rglob("*") if p.is_file()):
            new.append(f"{C.sha256_file(f)}  {group}/{f.relative_to(gdir).as_posix()}")
        keep = [ln for ln in lines if not (ln.split(None, 1)[1:] and ln.split(None, 1)[1].startswith(group + "/"))]
        arch.mkdir(parents=True, exist_ok=True)
        C.atomic_write_text(sums, "\n".join(keep + new) + "\n")
        self.sh("df -h /tmp " + shlex.quote(str(base)), "/")

    # ---------------- stage table (D-035 / make_stages mirror) ----------------
    def make_stages(self):
        from singvst_train.pipeline import Stage
        if self.stage_bodies is not None:
            stages = []
            for name, body in self.stage_bodies.items():
                def go(b=body, n=name):
                    try:
                        self.timed(n, b)
                    except (OwnerError, SessionEnd, BudgetStop):
                        raise
                    except Exception as exc:
                        code = C.STAGE_CODES.get(n, 17)
                        raise RunnerError(code, getattr(exc, "message", None) or (str(exc).splitlines() or [type(exc).__name__])[0]) from exc
                    commits = C.read_json(self.run_dir / "state" / "commits.json", {})
                    commits[n] = self.cfg["EXPECTED_COMMIT"]
                    C.atomic_json(self.run_dir / "state" / "commits.json", commits)
                    self.flush_durable()
                inputs, outputs = self._dry_io[name]
                stages.append(Stage(name, tuple(Path(x) for x in inputs), tuple(Path(x) for x in outputs), go))
            return stages

        run, rvc, exp, loc, root = self.run_dir, self.p.rvc, self.exp, self.p.local, self.root
        q = shlex.quote
        params = run / "params.json"
        logs = rvc / "logs" / exp
        weights = rvc / "assets" / "weights" / f"{exp}.pth"

        def b_split():
            self.sh_ok(f"python -c {q(_WAV_PY)} {q(str(self.p.raw))} raw_wav", run)
            self.sh_ok("python -m singvst_train.cli split --files-dir raw_wav --seed 0 --out split.json", run)
            rc, out = self.sh(f"python -c {q(_COPY_PY)}", run)
            if rc == 3:
                raise OwnerError(7, "too little audio: supply at least 10 recordings (held-out at least 30 s, training at least 10 min)")
            self.need(rc, "split copy", out)

        def b_prepare():
            extra = " --dereverb" if self.cfg["DEREVERB"] else ""
            self.sh_ok(f"python -m singvst_train.cli prepare --in train --out prepared --lockfile out/env/{self.SESSION}.freeze.txt{extra}", run)

        def b_preprocess():
            self.sh_ok(f"python train/preprocess.py {q(str(run))}/prepared/segments 48000 {os.cpu_count() or 2} {q(str(logs))} False 3.0", rvc)

        def b_f0():
            self.sh_ok(f"python train/dataset/extract_f0.py cuda 1 0 0 {q(str(logs))} False", rvc)

        def b_features():
            self.sh_ok(f"python train/dataset/extract_hubert_feature.py cuda 1 0 0 {q(str(logs))} v2 False", rvc)

        def b_files():
            self.sh_ok(f"python -m singvst_train.cli rvc-files --exp-dir {q(str(logs))} --rvc-root {q(str(rvc))} --speaker-id {self.cfg['SPEAKER_ID']}", run)

        def ckpt_iteration(path: Path):
            rc, out = self.sh(f"python -c {q(_LOAD_PY)} {q(str(path))}", run)
            if rc != 0:
                return None
            m = re.search(r"iteration=(\d+)", out)
            return int(m.group(1)) if m else 0

        def budget_copy():
            snaps = sorted(((int(m.group(1)), p) for p in weights.parent.glob(f"{exp}_e*_s*.pth")
                            if (m := re.fullmatch(rf"{re.escape(exp)}_e(\d+)_s\d+\.pth", p.name))), key=lambda t: t[0], reverse=True)
            for epoch, path in snaps:
                if ckpt_iteration(path) is not None:
                    shutil.copy2(path, weights)
                    self.set_budget_key("stopped_by_budget", epoch)
                    print(f"budget: copied {path.name} as {weights.name} (epoch {epoch})", flush=True)
                    return
            raise BudgetStop()

        def after_timeout():
            if self.last_pgid is None:
                return
            gone = False
            for _ in range(2):
                try:
                    os.killpg(self.last_pgid, 0)
                except ProcessLookupError:
                    gone = True
                    break
                try:
                    os.killpg(self.last_pgid, signal.SIGKILL)
                except ProcessLookupError:
                    gone = True
                    break
                time.sleep(5)
            if not gone:
                try:
                    os.killpg(self.last_pgid, 0)
                except ProcessLookupError:
                    gone = True
            self.sh("nvidia-smi --query-compute-apps=pid,used_memory --format=csv", "/")
            if not gone:
                raise RuntimeError("the training process group survived SIGKILL")

        def b_train():
            gp, dp = logs / "G_2333333.pth", logs / "D_2333333.pth"
            marker = logs / "RESTART_DETECTED"
            e0 = None
            if gp.exists() or dp.exists():
                for p in (gp, dp):
                    if not p.exists():
                        continue
                    it = ckpt_iteration(p)
                    if it is None:
                        bak = Path(str(p) + ".bak")
                        if bak.exists() and ckpt_iteration(bak) is not None:
                            shutil.copy2(bak, p)
                            it = ckpt_iteration(p)
                        else:
                            raise OwnerError(11, f"checkpoint {p.name} unreadable and no loadable .bak: start a fresh run or switch platform (prune: is Kaggle-only)")
                    if p == gp:
                        e0 = it
                if not marker.exists():
                    for p in (gp, dp):
                        if p.exists():
                            shutil.copy2(p, str(p) + ".bak")
            elapsed = self.CLOCK() - self.session_t0
            t_session = (self.cfg["SELF_STOP_SECONDS"] - elapsed) / 3600.0
            voice_total_h = self.live.voice_total_hours() if self.live is not None else (self.hours_pair()[1] / 10 ** 4)
            t_budget = C.BUDGET_HOURS - 1.0 - voice_total_h
            budget_binds = t_budget < t_session
            t = min(t_session, t_budget)
            if t <= 0:
                if budget_binds:
                    budget_copy()
                    return
                raise SessionEnd()
            log = logs / "train.log"
            log_pos = log.stat().st_size if log.exists() else 0
            info = self.sh_ok(
                f"python -m singvst_train.cli rvc-train-command --exp-name {q(exp)} --batch-size {self.batch_size} "
                f"--epochs {self.cfg['EPOCHS']} --save-every 10 --python python", run)
            cmd = " ".join(q(a) for a in json.loads(info.strip().splitlines()[-1]))
            rc, out = self.sh(cmd, rvc, timeout=t * 3600.0)
            if rc == 124:
                after_timeout()
                if budget_binds:
                    budget_copy()
                    return
                raise SessionEnd()
            self.need(rc, cmd, out)
            if e0 is not None:
                fresh = log.read_bytes()[log_pos:].decode("utf-8", errors="replace") if log.exists() else ""
                it = ckpt_iteration(gp)
                if it is None or it < e0 or "已加载生成器预训练模型" in fresh or "Loaded generator pretrained model" in fresh:
                    for p in (gp, dp):
                        bak = Path(str(p) + ".bak")
                        if bak.exists():
                            shutil.copy2(bak, p)
                    marker.write_text("training restarted from the pretrained model\n", encoding="utf-8")
                    raise RuntimeError("training restarted from the pretrained model; checkpoints restored from .bak (RESTART_DETECTED written)")
                if marker.exists():
                    for p in (gp, dp):
                        if p.exists():
                            shutil.copy2(p, str(p) + ".bak")
                    marker.unlink()
            if not weights.exists():
                raise RuntimeError(f"train.py exited 0 but {weights.name} was not written")

        def b_export():
            self.sh_ok(f"python -m singvst_train.cli export --rvc-root {q(str(rvc))} --exp-name {q(exp)} --out-dir out/conv", run)
            self.sh_ok(f"python -c {q(_PARITY_PY)} {q(str(rvc))} {q(str(weights))} out/conv/rvc_synth.onnx", run)

        def b_render_bin():
            b = f"{loc}/build-render/cli"
            self.sh_ok(f"mkdir -p {q(str(loc))}/bin && cp {b}/singvst-render {b}/cmudict.dict {b}/onnxruntime-LICENSE.txt {b}/libonnxruntime.so* {loc}/bin/", "/")

        def b_pack():
            if self.cfg["GUIDE"] != "tiger":
                raise OwnerError(14, f"GUIDE = {self.cfg['GUIDE']!r}: only 'tiger' is wired in; another voicebank needs a planning amendment")
            v = root / "voicebank" / "tiger"
            depth = depth_from_dsconfig(v)
            cmd = (f"python -m singvst_train.cli pack --out out/voice --name {q(exp)} --consent {q(self.cfg['ATTESTATION'])} "
                   f"--guide-licence {q(C.TIGER_LICENCE)} "
                   f"--acoustic {q(str(v / 'dsacoustic/tiger_acou.onnx'))} --vocoder {q(str(v / 'dsvocoder/tgm_hifigan.onnx'))} "
                   f"--phonemes {q(str(v / 'dsacoustic/phonemes.txt'))} --speaker {q(str(v / 'dsacoustic/tiger_fresh.emb'))} "
                   f"--synth out/conv/rvc_synth.onnx --content out/conv/content.onnx --language en --steps 20 --depth {depth} "
                   f"--converter-sample-rate 48000 --speaker-id {self.cfg['SPEAKER_ID']}")
            self.sh_ok(cmd, run)
            self.sh_ok(f"python -c {q(_TRAINING_PY)} {q(exp)} {self.cfg['EPOCHS']} {q(str(weights))} {self.cfg['EXPECTED_COMMIT']}", run)

        def b_evaluate():
            self.sh_ok(f"python -m singvst_train.cli evaluate --voice out/voice --heldout heldout --phrases {q(str(self.p.singvst))}/eval/phrases "
                       f"--render-bin {q(str(loc))}/bin/singvst-render --out out/eval --thresholds {q(str(self.p.singvst))}/eval/thresholds.json "
                       f"--lockfile out/env/{self.SESSION}.freeze.txt", run)
            self.sh_ok(f"python -c {q(_CEILING_PY)}", run)

        def stage(name, inputs, outputs, body):
            def go():
                try:
                    self.timed(name, body)
                except (OwnerError, SessionEnd, BudgetStop):
                    raise
                except Exception as exc:
                    code = C.STAGE_CODES[name]
                    raise RunnerError(code, getattr(exc, "message", None) or (str(exc).splitlines() or [type(exc).__name__])[0]) from exc
                commits = C.read_json(run / "state" / "commits.json", {})
                commits[name] = self.cfg["EXPECTED_COMMIT"]
                C.atomic_json(run / "state" / "commits.json", commits)
                self.flush_durable()
            return Stage(name, tuple(Path(x) for x in inputs) + (params,), tuple(Path(x) for x in outputs), go)

        return [
            stage("split", [self.p.raw], [run / "raw_wav", run / "split.json", run / "train", run / "heldout"], b_split),
            stage("prepare", [run / "train"], [run / "prepared"], b_prepare),
            stage("rvc-preprocess", [run / "prepared" / "segments"], [logs / "0_gt_wavs", logs / "1_16k_wavs"], b_preprocess),
            stage("rvc-f0", [logs / "1_16k_wavs"], [logs / "2a_f0", logs / "2b-f0nsf"], b_f0),
            stage("rvc-features", [logs / "1_16k_wavs"], [logs / "3_feature768"], b_features),
            stage("rvc-files", [logs / "0_gt_wavs", logs / "3_feature768", logs / "2a_f0", logs / "2b-f0nsf"],
                  [logs / "filelist.txt", logs / "config.json"], b_files),
            stage("train", [logs / "filelist.txt", logs / "config.json"], [weights], b_train),
            stage("export", [weights], [run / "out" / "conv"], b_export),
            stage("render-bin", [loc / "build-render" / "cli" / "singvst-render"], [loc / "bin"], b_render_bin),
            stage("pack", [run / "out" / "conv", root / "voicebank"], [run / "out" / "voice", run / "out" / "training.json"], b_pack),
            stage("evaluate", [run / "out" / "voice", run / "heldout", loc / "bin"], [run / "out" / "eval"], b_evaluate),
        ]

    # ---------------- environment / setup (D-035 cell (4), (5), (6), (10a), (14) mirror) ----------------
    def uv_cmd(self) -> str:
        cand = shutil.which("uv") or str(Path(sys.executable).parent / "uv")
        if not Path(cand).exists():
            raise RuntimeError("uv executable not found in orchestrator environment")
        return shlex.quote(cand)

    def check_repo_pin(self) -> None:
        head = self.sh_ok(f"git -C {shlex.quote(str(self.p.singvst))} rev-parse HEAD", "/").strip().splitlines()[-1]
        if head != self.cfg["EXPECTED_COMMIT"]:
            raise OwnerError(2, f"sing-vst checkout is at {head}, not EXPECTED_COMMIT {self.cfg['EXPECTED_COMMIT']}")

    def clone_rvc(self) -> None:
        q = shlex.quote
        rvc = self.p.rvc
        self.p.work.mkdir(parents=True, exist_ok=True)
        if not (rvc / ".git").exists():
            self.sh_ok(f"git clone -q {RVC_GIT_URL} {q(str(rvc))}", "/")
        self.sh_ok(f"git -C {q(str(rvc))} fetch -q origin && git -C {q(str(rvc))} checkout -q {C.RVC_COMMIT}", "/")

    def build_training_venv(self) -> None:
        q = shlex.quote
        rvc, loc, venv = self.p.rvc, self.p.local, self.p.venv
        loc.mkdir(parents=True, exist_ok=True)
        self.sh_ok(f"{q(sys.executable)} -m pip install -q uv==0.13.1", "/")
        uv = self.uv_cmd()
        self.sh_ok(f"{uv} venv --python 3.12 --python-preference only-managed {q(str(venv))}", "/")
        self.environ["PATH"] = f"{venv}/bin:" + self.environ.get("PATH", "")
        os.environ["PATH"] = self.environ["PATH"]
        uv_pip = f"{uv} pip install --python {q(str(venv))}/bin/python"
        self.sh_ok(f"{uv_pip} --index-url https://download.pytorch.org/whl/cu128 torch==2.7.1+cu128 torchaudio==2.7.1+cu128", "/")
        self.sh_ok(f"grep -vE -- '--(extra-)?index-url' {q(str(rvc))}/requirments_cu128_py312.txt > {q(str(loc))}/rvc-req.txt", "/")
        self.sh_ok(f"{uv_pip} --index-url https://pypi.org/simple -r {q(str(loc))}/rvc-req.txt", "/")
        listing = self.sh_ok(f"{uv} pip list --python {q(str(venv))}/bin/python --format json", "/")
        present = [d["name"] for d in json.loads(listing.strip().splitlines()[-1]) if d["name"].lower() in ("onnxruntime-gpu", "onnxruntime")]
        if present:
            self.sh_ok(f"{uv} pip uninstall --python {q(str(venv))}/bin/python " + " ".join(present), "/")
        self.sh_ok(f"{uv_pip} --index-url https://pypi.org/simple onnx==1.23.2 onnxruntime==1.31.0 pyworld==0.3.5 mido==1.3.3 pytest==9.1.1 "
                   "nbformat==5.10.4 PyYAML==6.0.3 openai-whisper==20250625 webrtcvad-wheels==2.0.14", "/")
        self.sh_ok(f"{uv_pip} --index-url https://pypi.org/simple resemblyzer==0.1.4 --no-deps", "/")
        self.sh_ok(f"{uv_pip} -e {q(str(self.p.singvst))}/python --no-deps", "/")
        if self.cfg["DEREVERB"]:
            sep = loc / "sep"
            self.sh_ok(f"{uv} venv --python 3.12 --python-preference only-managed {q(str(sep))}", "/")
            self.sh_ok(f"{uv} pip install --python {q(str(sep))}/bin/python --index-url https://download.pytorch.org/whl/cu128 "
                       "torch==2.7.1+cu128 torchaudio==2.7.1+cu128", "/")
            self.sh_ok(f"{uv} pip install --python {q(str(sep))}/bin/python --index-url https://pypi.org/simple audio-separator==0.47.0", "/")
            self.environ["SINGVST_SEPARATOR_PYTHON"] = str(sep / "bin" / "python")
            os.environ["SINGVST_SEPARATOR_PYTHON"] = self.environ["SINGVST_SEPARATOR_PYTHON"]

    def check_toolchain_and_gpu(self) -> None:
        tools = ["nvcc", "cmake", "g++", "ffmpeg", "curl"]
        missing = [t for t in tools if shutil.which(t) is None]
        if missing:
            raise OwnerError(4, f"missing required toolchain executable(s) on PATH: {', '.join(missing)}")
        rc, out = self.sh("python -c \"import sys, torch; print('py', sys.version.split()[0]); print('torch', torch.__version__); "
                          "assert torch.cuda.is_available(), 'CUDA unavailable'; print('cuda', torch.version.cuda); "
                          "print('gpu', torch.cuda.get_device_name(0))\"", "/")
        self.need(rc, "torch CUDA check", out)
        if not re.search(r"^py 3\.12\.", out, re.M):
            raise OwnerError(4, "training venv Python is not 3.12")
        rc, _ = self.sh("python -c \"import torch; a = torch.cuda.get_arch_list(); c = torch.cuda.get_device_capability(0); "
                        "s = 'sm_%d%d' % c; print('arch', a, 'device', s); raise SystemExit(0 if s in a else 7)\"", "/")
        if rc != 0:
            raise OwnerError(4, "this GPU's compute capability is not supported by the installed torch: choose a T4 or newer")
        _help = self.sh_ok("nvidia-smi --help-query-gpu && nvidia-smi --help-query-compute-apps", "/")
        fields_missing = [f for f in ("name", "driver_version", "pid", "used_memory")
                          if not re.search(rf"(?<![\w.]){re.escape(f)}(?![\w.])", _help)]
        if fields_missing:
            raise RuntimeError(f"nvidia-smi does not offer query field(s) {fields_missing}")

    def build_render_binary(self) -> None:
        loc = self.p.local
        self.sh_ok("g++ --version", "/")
        self.sh_ok(f"cmake -S {shlex.quote(str(self.p.singvst))} -B {shlex.quote(str(loc))}/build-render "
                   f"-DCMAKE_BUILD_TYPE=Release -DSINGVST_BUILD_PLUGIN=OFF -DSINGVST_BUILD_TESTS=OFF "
                   f"&& cmake --build {shlex.quote(str(loc))}/build-render --target singvst-render --parallel 4", "/")
        out = self.sh_ok(f"{shlex.quote(str(loc))}/build-render/cli/singvst-render --check-voice "
                         f"{shlex.quote(str(self.p.singvst))}/tests/fixtures/voice-convert", "/")
        assert out.strip().splitlines()[-1].startswith("ok "), out

    def setup_run_dirs_and_env_files(self) -> None:
        self.make_dirs()
        self.write_params()
        loc = self.p.local
        venv = self.p.venv
        run_env = self.run_dir / "out" / "env"
        run_env.mkdir(parents=True, exist_ok=True)
        uv = self.uv_cmd()
        self.sh_ok(f"{uv} pip freeze --python {shlex.quote(str(venv))}/bin/python > {shlex.quote(str(run_env))}/{self.SESSION}.freeze.txt", "/")
        script = (
            "import json, platform, subprocess, torch\n"
            "drv = subprocess.run(['nvidia-smi', '--query-gpu=driver_version', '--format=csv,noheader'], capture_output=True, text=True).stdout.strip()\n"
            f"print(json.dumps({{'python': platform.python_version(), 'torch': torch.__version__, 'cuda': torch.version.cuda, "
            f"'gpu': torch.cuda.get_device_name(0), 'driver': drv, 'image': '{C.IMAGE_REF}', 'image_digest': '{C.IMAGE_DIGEST}', "
            f"'platform': '{C.PLATFORM}', 'flavor': {json.dumps(self.environ.get('HF_JOB_FLAVOR', ''))}}}, indent=1))\n"
        )
        self.sh_ok(f"python -c {shlex.quote(script)} > {shlex.quote(str(run_env))}/{self.SESSION}.json", "/")

    def setup_assets(self) -> None:
        q = shlex.quote
        loc = self.p.local
        rvc = self.p.rvc
        hfv = loc / "hfv"
        hf, rev = hfv / "bin" / "hf", C.RVC_ASSETS_REVISION
        self.environ["HF_HUB_DISABLE_XET"] = "1"
        os.environ["HF_HUB_DISABLE_XET"] = "1"

        def hf_env():
            if not hf.exists():
                self.sh_ok(f"python3 -m venv {q(str(hfv))} && {q(str(hfv))}/bin/pip install -q huggingface_hub==2.2.0", "/")

        def dl_hubert():
            hf_env()
            self.sh_ok(f'{q(str(hf))} download lj1995/VoiceConversionWebUI --revision {rev} --include "hubert_base/*" --local-dir assets', rvc)

        def dl_rmvpe():
            hf_env()
            self.sh_ok(f"{q(str(hf))} download lj1995/VoiceConversionWebUI rmvpe.pt --revision {rev} --local-dir assets/rmvpe", rvc)

        def dl_pretrained():
            hf_env()
            self.sh_ok(f'{q(str(hf))} download lj1995/VoiceConversionWebUI --revision {rev} --include "pretrained/*" --max-workers 2 --local-dir assets', rvc)
            self.sh_ok(f'{q(str(hf))} download lj1995/VoiceConversionWebUI --revision {rev} --include "pretrained_v2/*" --max-workers 2 --local-dir assets', rvc)

        def dl_mute():
            hf_env()
            self.sh_ok(f"{q(str(hf))} download lj1995/VoiceConversionWebUI mute.zip --revision {rev} --local-dir .model-downloads "
                       "&& python -m zipfile -e .model-downloads/mute.zip logs", rvc)

        self.archived("hubert_base", rvc, ("assets/hubert_base",), dl_hubert)
        self.archived("rmvpe", rvc, ("assets/rmvpe",), dl_rmvpe)
        self.archived("pretrained", rvc, ("assets/pretrained", "assets/pretrained_v2"), dl_pretrained)
        self.archived("mute", rvc, ("logs/mute",), dl_mute)
        for rel in ("assets/hubert_base/config.json", "assets/rmvpe/rmvpe.pt", "assets/pretrained_v2/f0G48k.pth", "logs/mute"):
            if not (rvc / rel).exists():
                raise RuntimeError(f"missing after asset step: {rel}")
        print("RVC assets ready", flush=True)

    def preflight_checks(self) -> None:
        q = shlex.quote
        self.environ.setdefault("OMP_NUM_THREADS", "2")
        self.environ.setdefault("MKL_NUM_THREADS", "2")
        os.environ.setdefault("OMP_NUM_THREADS", "2")
        os.environ.setdefault("MKL_NUM_THREADS", "2")
        self.sh_ok(f"SINGVST_RVC_ROOT={q(str(self.p.rvc))} python -m pytest -q -m torch", self.p.singvst)
        whisper_home = str(Path(self.environ.get("HOME", "/root")) / ".cache" / "whisper")
        self.archived("whisper", whisper_home, ("small.en.pt",),
                      lambda: self.sh_ok("python -c \"import whisper; whisper.load_model('small.en')\"", "/"))
        self.sh_ok("python -c \"import resemblyzer, whisper; whisper.load_model('small.en'); print('evaluation libraries ok')\"", "/")

    @staticmethod
    def _ram_gib() -> float:
        ram_gib = int(next(l for l in open("/proc/meminfo") if l.startswith("MemTotal")).split()[1]) / 1048576.0
        for cg in (Path("/sys/fs/cgroup/memory.max"), Path("/sys/fs/cgroup/memory/memory.limit_in_bytes")):
            try:
                raw = cg.read_text().strip()
                if raw.isdigit():
                    lim_gib = int(raw) / 2 ** 30
                    if lim_gib < ram_gib:
                        ram_gib = lim_gib
            except OSError:
                pass
        return ram_gib

    def resource_check(self) -> None:
        out = self.sh_ok("python -c \"import torch; p = torch.cuda.get_device_properties(0); print(p.name); print(p.total_memory)\"", "/")
        gpu_name, mem_bytes = out.strip().splitlines()[-2:]
        gpu_gib = int(mem_bytes) / 2 ** 30
        ram_gib = self._ram_gib()
        free_root_gib = shutil.disk_usage("/").free / 2 ** 30
        free_mount_gib = shutil.disk_usage(str(self.root)).free / 2 ** 30
        raw_gib = sum(f.stat().st_size for f in self.p.raw.rglob("*") if f.is_file()) / 2 ** 30
        self.batch_size = 8 if gpu_gib >= 14 else 4
        print(f"GPU {gpu_name} {gpu_gib:.1f} GiB; RAM {ram_gib:.1f} GiB; free on /: {free_root_gib:.1f} GiB "
              f"(output mount free {free_mount_gib:.1f} GiB); recordings {raw_gib:.2f} GiB; batch size {self.batch_size}", flush=True)
        if ram_gib < 10:
            raise OwnerError(4, f"only {ram_gib:.1f} GiB RAM (<10 GiB required): choose a higher-RAM flavour")
        need = 3 * raw_gib + 8.0
        if free_root_gib < need:
            raise OwnerError(4, f"only {free_root_gib:.1f} GiB free on /, {need:.1f} needed by 3*raw+8GiB rule: choose a larger-disk flavour")

    def setup_tiger(self) -> None:
        vb = self.root / "voicebank"
        if not (vb / "tiger" / "dsacoustic" / "tiger_acou.onnx").exists():
            def download():
                vb.mkdir(parents=True, exist_ok=True)
                self.sh_ok(f"curl -fL -o {shlex.quote(str(vb))}/TIGER_DS_v102_PACK.zip {shlex.quote(C.TIGER_URL)}", "/")
            self.archived("tiger", vb, ("TIGER_DS_v102_PACK.zip",), download)
            if C.sha256_file(vb / "TIGER_DS_v102_PACK.zip") != C.TIGER_SHA256:
                raise RuntimeError("TIGER pack SHA-256 mismatch (DR-02: never update hash to match)")
            self.sh_ok(f"python -m zipfile -e TIGER_DS_v102_PACK.zip pack && python -m zipfile -e 'pack/Voice Library/TIGER_DS_v102.zip' tiger", vb)

    def real_setup(self) -> None:
        self.check_repo_pin()
        self.clone_rvc()
        self.build_training_venv()
        self.check_toolchain_and_gpu()
        self.setup_run_dirs_and_env_files()
        self.setup_assets()
        self.preflight_checks()
        self.resource_check()
        self.setup_tiger()

    def run_t_p20(self) -> None:
        for key, path in (("SINGVST_VOICE", str(self.run_dir / "out" / "voice")),
                          ("SINGVST_HELDOUT", str(self.run_dir / "heldout")),
                          ("SINGVST_RENDER_BIN", str(self.p.local / "bin" / "singvst-render"))):
            self.environ[key] = path
            os.environ[key] = path
            if not Path(path).exists():
                raise RunnerError(16, f"{key} points to a path that does not exist: {path}")
        xml = self.run_dir / "out" / "eval" / "t-p20.xml"
        box: dict[str, Any] = {}
        self.timed("t-p20", lambda: box.update(rc=self.sh(
            f"python -m pytest -q -m voice tests/python/test_evaluate.py --junitxml={shlex.quote(str(xml))}", self.p.singvst)[0]))
        rc = box["rc"]
        if rc == 0:
            print("T-P20 passed", flush=True)
        elif rc == 1 and xml.exists() and is_t_p20_result(xml):
            print("T-P20 failed inside its own assertions: that is a result for gate G-001, not a stop", flush=True)
        else:
            raise RunnerError(16, f"the T-P20 run itself failed (pytest exit {rc})")

    # ---------------- finalisation (D-045) ----------------
    def finalise_upload(self) -> None:
        self.close_session_entry()
        self.write_hf_jobs_manifest(current_status="RUNNING")
        stage = self.p.local / f"upload-stage-{self.job_id}"
        if stage.exists():
            shutil.rmtree(stage)
        stage.mkdir(parents=True)
        run = self.run_dir
        pairs = [
            (run / "out" / "eval" / n, n) for n in
            ("report.json", "report.json.provenance.json", "verdict.json", "spread.json", "ceiling.json", "t-p20.xml")
        ] + [
            (run / "out" / "budget.json", "budget.json"),
            (run / "out" / "training.json", "training.json"),
            (self.root / "budget-voice.json", "budget-voice.json"),
            (run / "state" / "commits.json", "commits.json"),
            (run / "out" / "env", "env"),
            (run / "hf-jobs.json", "hf-jobs.json"),
        ]
        for src, name in pairs:
            if not src.exists():
                raise RunnerError(17, f"expected output {src} missing before finalisation")
            dst = stage / name
            if src.is_dir():
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(src, dst)

        # Verify readback of every staged file before hashing it into final-hashes.json
        members: dict[str, str] = {}
        for p in sorted(x for x in stage.rglob("*") if x.is_file()):
            rel = p.relative_to(stage).as_posix()
            with p.open("rb") as fh:
                data = fh.read()
            import hashlib
            digest = hashlib.sha256(data).hexdigest()
            members[rel] = digest
        manifest = {"algorithm": "sha256", "members": members}
        C.atomic_json(stage / "final-hashes.json", manifest)
        C.atomic_json(run / "final-hashes.json", manifest)
        # Read back final-hashes.json and every expected member again from disk
        reread = json.loads((stage / "final-hashes.json").read_text(encoding="utf-8"))
        assert reread == manifest, "final-hashes.json readback mismatch"
        for rel, digest in members.items():
            if C.sha256_file(stage / rel) != digest:
                raise RunnerError(81, f"staged member {rel} failed hash readback")

        upload = self.root / f"upload-run{self.cfg['RUN']}.tar"
        out_tar = self.root / f"out-run{self.cfg['RUN']}.tar"
        for target, base, files in (
            (upload, stage, sorted(stage.rglob("*"))),
            (out_tar, run / "out", sorted((run / "out").rglob("*"))),
        ):
            tmp = target.with_suffix(".tar.partial")
            with tarfile.open(tmp, "w") as tf:
                for f in files:
                    if f.is_file():
                        tf.add(str(f), arcname=f.relative_to(base).as_posix())
            os.replace(tmp, target)
        for archive in (upload, out_tar):
            digest = C.sha256_file(archive)
            C.atomic_write_text(str(archive) + ".sha256", f"{digest}  {archive.name}\n")
        print(f"{C.sha256_file(upload)}  upload-run{self.cfg['RUN']}.tar", flush=True)
        self.print_hours()

    # ---------------- main run orchestration ----------------
    def run_pipeline(self, stages_to_run: list | None = None) -> str:
        """Returns outcome keyword: 'ok', 'session-end', 'budget', 'owner', or 'failed' (printed line already emitted)."""
        from singvst_train.pipeline import run_stages
        outcome = "ok"
        try:
            self.check_repo_pin()
            # Verify output mount writability before anything heavy (code 81)
            probe = self.root / f".write-probe-{self.job_id}"
            try:
                C.atomic_write_text(probe, "ok\n")
                if probe.read_text(encoding="utf-8") != "ok\n":
                    raise OSError("readback mismatch")
                probe.unlink()
            except Exception as exc:
                raise OwnerError(81, f"output mount / durable write probe failed at {self.root}: {exc}") from None

            self.check_resume_and_register()
            if self.setup_hook is not None:
                self.setup_hook(self)
            else:
                self.real_setup()

            self.start_session()
            self.write_hf_jobs_manifest(current_status="RUNNING")
            stages = self.make_stages()
            self.run_t_p20_and_stages(stages, run_stages, stages_to_run)
            if not self.stop and self.stop_reason == "":
                # Only finalise full upload when all 11 stages and T-P20 completed
                self.run_t_p20()
                self.write_budget()
                self.finalise_upload()
                outcome = "ok"
        except BudgetStop:
            self.stop, self.stop_reason = True, "budget: no checkpoint"
            outcome = "budget"
        except SessionEnd:
            self.stop, self.stop_reason = True, "start a new session (self-stop reached; relaunch with RESUME=True)"
            outcome = "session-end"
        except OwnerError as exc:
            self.stop, self.stop_reason = True, f"owner: {exc.code} {exc.message}"
            self.failure_code = int(exc.code) if str(exc.code).isdigit() else 1
            outcome = "owner"
        except Exception as exc:
            code = getattr(exc, "code", self._current_code)
            raw_msg = getattr(exc, "message", None) or (str(exc).splitlines() or [type(exc).__name__])[0]
            msg = C.redact(raw_msg.splitlines()[0], self.environ)
            self.stop, self.stop_reason = True, f"failed: {code} {msg}"
            self.failure_code = int(code) if str(code).isdigit() else 17
            outcome = "failed"
        finally:
            try:
                self.close_session_entry()
            except Exception as exc:
                print(f"warning: final budget write failed: {exc}", flush=True)
            try:
                self.mirror_outputs()
                # Keep <JOB_ID>.json immutable as written at start; mutable observations go to hf-jobs.json and heartbeat
                self.write_heartbeat_manifest("FINALISING")
                self.write_hf_jobs_manifest(current_status="RUNNING", failure_code=self.failure_code)
            except Exception as exc:
                print(f"warning: final manifest write failed: {exc}", flush=True)

        if self.stop_reason:
            if outcome in ("owner", "failed"):
                # Print canonical line last so it is unambiguous in logs
                print(self.stop_reason, flush=True)
                if outcome == "failed":
                    print(self.stop_reason, file=sys.stderr, flush=True)
            else:
                print(self.stop_reason, flush=True)
        return outcome

    def run_t_p20_and_stages(self, stages, run_stages, stages_to_run=None) -> None:
        chosen = stages if stages_to_run is None else stages_to_run
        try:
            ran = run_stages(list(chosen), self.run_dir / "state")
        except (OwnerError, SessionEnd, BudgetStop):
            raise
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code is not None:
                raise
            raise RunnerError(self._current_code, (str(exc).splitlines() or [type(exc).__name__])[0]) from exc
        self.stages_run.extend(ran)
        self._current_code = 16
        self.write_budget()


def vv_env_of(raw: Any) -> dict[str, Any]:
    env = C._get(raw, "environment") or {}
    return dict(env) if isinstance(env, dict) else {}


def parse_hf_timeout(value: str | None) -> int | None:
    if value is None:
        return None
    m = re.fullmatch(r"\s*(\d+)\s*(?:s|sec|seconds)?\s*", value)
    return int(m.group(1)) if m else None


def check_timeout_env(cfg: dict[str, Any], environ: dict[str, str]) -> None:
    """D-045: runner checks that HF_JOB_TIMEOUT equals JOB_TIMEOUT_SECONDS (required on a real HF Job)."""
    hf_to = environ.get("HF_JOB_TIMEOUT")
    if hf_to is None:
        if environ.get("HF_JOB_ID"):
            raise OwnerError(4, "HF_JOB_ID is set but HF_JOB_TIMEOUT is missing from the Job environment")
        return
    parsed = parse_hf_timeout(hf_to)
    if parsed is None or parsed != int(cfg["JOB_TIMEOUT_SECONDS"]):
        raise OwnerError(4, f"HF_JOB_TIMEOUT ({hf_to}) does not equal JOB_TIMEOUT_SECONDS ({cfg['JOB_TIMEOUT_SECONDS']})")


# ---------------------------------------------------------------- canary (D-045)


def _real_canary_probe(runner: "Runner", paths: Paths) -> dict[str, Any]:
    """Real environment/CUDA/toolchain/build/CUDA-op checks for canary (runs inside the HF Job)."""
    runner.check_repo_pin()
    runner.clone_rvc()
    runner.build_training_venv()
    runner.check_toolchain_and_gpu()
    tool_versions = {}
    for t, flag in (("nvcc", "--version"), ("cmake", "--version"), ("g++", "--version"), ("ffmpeg", "-version"), ("curl", "--version")):
        out = runner.sh_ok(f"{t} {flag}", "/")
        tool_versions[t] = out.strip().splitlines()[0]
    out_info = runner.sh_ok(
        "python -c \"import json, platform, torch; p = torch.cuda.get_device_properties(0); "
        "print(json.dumps({'python': platform.python_version(), 'torch': torch.__version__, "
        "'cuda': torch.version.cuda, 'arch_list': torch.cuda.get_arch_list(), "
        "'gpu_name': p.name, 'gpu_vram_gib': round(p.total_memory / 2**30, 2)}))\"", "/")
    gpu_info = json.loads(out_info.strip().splitlines()[-1])
    if not gpu_info["python"].startswith("3.12."):
        raise OwnerError(83, f"canary Python is {gpu_info['python']}, expected 3.12")
    if not gpu_info["torch"].startswith("2.7.1"):
        raise OwnerError(83, f"canary torch is {gpu_info['torch']}, expected 2.7.1+cu128")
    res: dict[str, Any] = {"tools": tool_versions}
    res.update(gpu_info)
    res["ram_gib"] = round(runner._ram_gib(), 2)
    res["root_free_gib"] = round(shutil.disk_usage("/").free / 2 ** 30, 2)
    if res["ram_gib"] < 10:
        raise OwnerError(4, f"canary RAM {res['ram_gib']} GiB < 10 GiB")
    op_out = runner.sh_ok("python -c \"import torch; x = torch.arange(16, dtype=torch.float32, device='cuda'); "
                          "y = (x * 2).sum().item(); print('cuda_op', y); assert y == 240.0\"", "/")
    res["cuda_op_ok"] = "cuda_op 240.0" in op_out
    bdir = paths.work / f"canary-build-{runner.job_id}"
    q = shlex.quote
    runner.sh_ok(f"cmake -S {q(str(paths.singvst))} -B {q(str(bdir))} -DCMAKE_BUILD_TYPE=Release "
                 f"-DSINGVST_BUILD_PLUGIN=OFF -DSINGVST_BUILD_TESTS=OFF && cmake --build {q(str(bdir))} "
                 f"--target singvst-render --parallel 4", "/")
    chk = runner.sh_ok(f"{q(str(bdir))}/cli/singvst-render --check-voice {q(str(paths.singvst))}/tests/fixtures/voice-convert", "/")
    if not chk.strip().splitlines()[-1].startswith("ok "):
        raise RunnerError(83, f"singvst-render --check-voice failed in canary: {chk.strip().splitlines()[-1:]}")
    res["render_bin_build_ok"] = True
    res["check_voice_last_line"] = chk.strip().splitlines()[-1]
    return res


def run_canary(
    cfg: dict[str, Any],
    paths: Paths,
    api: Any = None,
    environ: dict[str, str] | None = None,
    clock: Callable[[], float] = time.time,
    probe_func: Callable[["Runner", Paths], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run environment/CUDA/build/CUDA-op/durable-write checks ONLY under <root>/canary/<JOB_ID>/.

    Never creates or touches the voice run root <root>/run<RUN>/.
    """
    environ = os.environ if environ is None else environ
    job_id = environ.get("HF_JOB_ID", "canary-dry-" + uuid.uuid4().hex[:8])
    if not re.fullmatch(r"[0-9A-Za-z-]+", job_id):
        raise OwnerError(83, f"unexpected HF_JOB_ID format {job_id!r}")
    check_timeout_env(cfg, environ)
    canary_dir = paths.root / "canary" / job_id
    canary_dir.mkdir(parents=True, exist_ok=True)

    nonce = uuid.uuid4().hex
    probe = canary_dir / "write-probe.json"
    try:
        C.atomic_json(probe, {"nonce": nonce, "job_id": job_id})
        back = json.loads(probe.read_text(encoding="utf-8"))
        if back.get("nonce") != nonce:
            raise OSError("nonce mismatch on readback")
    except Exception as exc:
        raise OwnerError(81, f"durable write/readback failed under {canary_dir}: {exc}") from None

    live = C.LiveBudget(api, cfg["VOICE"], job_id, cfg, environ.get("HF_JOB_OWNER", "")) if api is not None else None
    if live is not None and live.expected_owner:
        live.check_before_stage()

    results: dict[str, Any] = {"job_id": job_id, "image": C.IMAGE_REF, "image_digest": C.IMAGE_DIGEST,
                               "flavor": environ.get("HF_JOB_FLAVOR", "t4-medium"), "run": int(cfg["RUN"]), "voice": cfg["VOICE"]}
    try:
        runner = Runner(cfg, paths, api=api, clock=clock, environ=environ, live_budget=live)
        runner.job_id = job_id
        results.update(probe_func(runner, paths) if probe_func is not None else _real_canary_probe(runner, paths))
        results["durable_write_ok"] = True
        results["passed"] = True
        results["ts"] = iso_utc(clock())
        out_path = canary_dir / "canary.json"
        C.atomic_json(out_path, results)
        if json.loads(out_path.read_text(encoding="utf-8")) != results:
            raise RunnerError(81, "canary.json failed readback equality")
        print(f"canary: ok {out_path}", flush=True)
        return results
    except Exception:
        results["passed"] = False
        results["ts"] = iso_utc(clock())
        try:
            C.atomic_json(canary_dir / "canary.json", results)
        except Exception:
            pass
        raise


# ---------------------------------------------------------------- report (runs on owner's machine)


def cmd_report(
    job_ids: list[str],
    voice: str,
    run: int,
    api: Any = None,
    ledger_path: Path | None = None,
    token: str | None = None,
) -> list[str]:
    """Print-ready `budget-job:` lines for all Jobs of this issue, verified against HF's API.

    Uses inspect_job on every supplied ID, list_jobs with both singvst_voice and singvst_run labels, and requires
    the supplied unique ID set to equal all server Jobs for this issue (excluding IDs already owned by earlier issues
    in the repository's ledger). Never prints tokens.
    """
    for jid in job_ids:
        if not re.fullmatch(r"[0-9a-f]{24}", jid):
            raise OwnerError(80, f"job ID {jid!r} is not a 24-hex Job ID")
    unique_ids = sorted(set(job_ids))

    if api is None:
        api = make_hf_api(token=token or stored_login_token())
    who = api.whoami()
    me = who.get("name") if isinstance(who, dict) else getattr(who, "name", None)

    # Job IDs already counted by earlier issues in the repository ledger
    prior_ids: set[str] = set()
    lp = ledger_path or (_REPO_ROOT / "results" / voice / "ledger.json")
    led = C.read_json(lp, None)
    if isinstance(led, dict):
        for rec in led.get("issues", []):
            for j in (rec.get("jobs") or []):
                if j.get("id"):
                    prior_ids.add(str(j["id"]))

    try:
        listed = list(api.list_jobs(labels={"singvst_voice": voice, "singvst_run": str(run)}))
    except Exception as exc:
        raise OwnerError(80, f"list_jobs failed (check login is --token with job.write, not browser OAuth): {type(exc).__name__}") from None

    server_views: dict[str, dict[str, Any]] = {}
    for raw in listed:
        v = C.job_view(raw)
        if v["labels"].get("singvst_voice") != voice or str(v["labels"].get("singvst_run")) != str(run):
            continue
        if v["owner"] and me and v["owner"] != me:
            raise OwnerError(80, f"job {v['id']} belongs to owner {v['owner']!r}, expected {me!r}")
        server_views[v["id"]] = v

    expected_ids = set(server_views) - prior_ids
    supplied_set = set(unique_ids)
    if supplied_set != expected_ids:
        missing = sorted(expected_ids - supplied_set)
        extra = sorted(supplied_set - expected_ids)
        raise OwnerError(
            80,
            f"--job-id set does not match all Jobs for this issue on HF (missing: {missing or '[]'}; "
            f"already-ledgered/unknown: {extra or '[]'}). Include canary, failed and cancelled Job IDs too.",
        )

    views = []
    for jid in unique_ids:
        if jid in prior_ids:
            raise OwnerError(80, f"job {jid} was already counted by an earlier ledger issue")
        try:
            raw = api.inspect_job(job_id=jid)
        except Exception as exc:
            raise OwnerError(80, f"inspect_job failed for {jid}: {type(exc).__name__}") from None
        v = C.job_view(raw)
        labels = v["labels"]
        if labels.get("singvst_voice") != voice or str(labels.get("singvst_run")) != str(run):
            raise OwnerError(80, f"job {jid} labels {labels} do not match singvst_voice={voice}, singvst_run={run}")
        if v["owner"] and me and v["owner"] != me:
            raise OwnerError(80, f"job {jid} owner {v['owner']!r} != {me!r}")
        if v["stage"] not in C.TERMINAL_STAGES:
            raise OwnerError(80, f"job {jid} is {v['stage'] or 'unknown'}, not terminal: wait for it or cancel it, then run report again")
        if not v["timeout_secs"] or int(v["timeout_secs"]) <= 0:
            raise OwnerError(80, f"job {jid} timeout could not be read from its JOB_TIMEOUT_SECONDS environment")
        views.append(v)
    return C.report_lines(views)


def _report_voice_run(args) -> tuple[str, int]:
    voice, run = args.voice, args.run
    env_path = Path(args.env_file) if args.env_file else Path("hf-job.env")
    if voice is None or run is None:
        if env_path.is_file():
            raw = C.parse_env_text(env_path.read_text(encoding="utf-8"))
            voice = voice if voice is not None else raw.get("VOICE")
            run = run if run is not None else (int(raw["RUN"]) if "RUN" in raw else None)
    if not voice or run is None:
        raise OwnerError(1, "supply --env-file ./hf-job.env or both --voice and --run to report")
    return voice, int(run)


def _cfg_from_environ(environ: dict[str, str], env_file: str | None) -> dict[str, Any]:
    if env_file:
        return C.validate_env(C.parse_env_text(Path(env_file).read_text(encoding="utf-8")))
    subset = {k: environ[k] for k in C.ENV_KEYS if k in environ}
    return C.validate_env(subset)


def default_paths(environ: dict[str, str]) -> Paths:
    work = Path(environ.get("SINGVST_HF_WORK", "/work"))
    root = Path(environ.get("SINGVST_HF_ROOT", "/output"))
    raw = Path(environ.get("SINGVST_HF_RAW", "/input"))
    singvst = Path(environ.get("SINGVST_HF_REPO", str(_REPO_ROOT)))
    return Paths(root=root, raw=raw, singvst=singvst, work=work)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="hf_jobs_runner.py", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "canary"):
        p = sub.add_parser(name)
        p.add_argument("--env-file", default=None, help="optional path to hf-job.env (default: read D-045 vars from environment)")
    rp = sub.add_parser("report")
    rp.add_argument("--job-id", action="append", default=[])
    rp.add_argument("--env-file", default=None)
    rp.add_argument("--voice", default=None)
    rp.add_argument("--run", type=int, default=None)
    args = ap.parse_args(argv)

    if args.cmd == "report":
        try:
            voice, run = _report_voice_run(args)
            lines = cmd_report(args.job_id, voice, run)
        except OwnerError as exc:
            print(f"report error: {C.redact(exc.message)}", file=sys.stderr)
            return 3
        except Exception as exc:
            print(f"report error: {C.redact(str(exc).splitlines()[0] if str(exc) else type(exc).__name__)}", file=sys.stderr)
            return 3
        for ln in lines:
            print(ln)
        return 0

    # run / canary inside an HF Job
    try:
        cfg = _cfg_from_environ(os.environ, args.env_file)
        check_timeout_env(cfg, os.environ)
    except OwnerError as exc:
        print(f"owner: {exc.code} {C.redact(exc.message)}", flush=True)
        return 0

    api = None
    tok = os.environ.get("HF_TOKEN")
    if tok:
        api = make_hf_api(token=tok)
    elif not args.cmd == "canary":
        print("owner: 80 HF_TOKEN secret is missing inside the Job (launch must pass --secrets HF_TOKEN)", flush=True)
        return 0
    paths = default_paths(os.environ)

    if args.cmd == "canary":
        try:
            run_canary(cfg, paths, api=api)
            return 0
        except OwnerError as exc:
            print(f"owner: {exc.code} {C.redact(exc.message)}", flush=True)
            return 0
        except Exception as exc:
            msg = C.redact((str(exc).splitlines() or [type(exc).__name__])[0])
            code = getattr(exc, "code", 83)
            print(f"failed: {code} {msg}", file=sys.stderr, flush=True)
            return 1

    runner = Runner(cfg, paths, api=api)
    outcome = runner.run_pipeline()
    return 1 if outcome == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
