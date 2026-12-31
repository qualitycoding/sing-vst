"""Pure configuration, accounting and manifest helpers for D-045 (Hugging Face Jobs training).

Standard library only: usable inside the HF orchestrator environment, on the owner's laptop for `report`,
and in offline dry runs without torch, Jupyter or network access.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Iterable

BUDGET_HOURS = 20
PLATFORM = "hf_jobs"
RVC_COMMIT = "81eed5e8f68b6bed1789f682fe78cdd324495afc"
RVC_ASSETS_REVISION = "e6d0c1a17da07c33557852f9dfa2bd44cc75737d"
TIGER_URL = "https://github.com/spicytigermeat/tiger_diffsinger/releases/download/v102/TIGER_DS_v102_PACK.zip"
TIGER_SHA256 = "925ca2ad44287757d26628608b2744381e75748042d0e6fae356ee8cdae19f4e"
TIGER_LICENCE = "TIGER DiffSinger v102, CC BY-NC-ND 4.0 + Commons Clause, personal non-commercial use (C-037)"
IMAGE_REF = (
    "pytorch/pytorch:2.7.1-cuda12.8-cudnn9-devel"
    "@sha256:3d614dfd422b7e43647491cbf07d6acc516c032fc49c594a94afdebd52552fb9"
)
IMAGE_DIGEST = "sha256:3d614dfd422b7e43647491cbf07d6acc516c032fc49c594a94afdebd52552fb9"
ATTESTATION = (
    "I confirm these recordings are my own voice, or are used with the singer's consent, "
    "and that this use is within Hugging Face's terms."
)
TERMINAL_STAGES = ("COMPLETED", "CANCELED", "ERROR", "DELETED")
GPU_STAGES = ("rvc-f0", "rvc-features", "train", "export", "evaluate", "t-p20")
HEARTBEAT_INTERVAL = 300

ENV_KEYS = (
    "CONSENT_CONFIRMED", "ATTESTATION", "VOICE", "RUN", "EXPECTED_COMMIT", "RESUME", "PLATFORM_EXPECTED",
    "PRIOR_VOICE_GPU_HOURS", "PRIOR_HF_JOB_HOURS", "KILLED_HOURS", "PRUNE", "DEREVERB", "EPOCHS", "SPEAKER_ID",
    "GUIDE", "JOB_TIMEOUT_SECONDS", "SELF_STOP_SECONDS",
)
STAGE_CODES = {
    "split": 7, "prepare": 8, "rvc-preprocess": 9, "rvc-f0": 9, "rvc-features": 9,
    "rvc-files": 10, "train": 11, "export": 12, "render-bin": 13, "pack": 14, "evaluate": 15, "t-p20": 16,
}
_SECRET_WORDS = ("TOKEN", "SECRET", "PASSWORD", "KEY")


class OwnerError(Exception):
    """A stop the owner can fix; printed and reported as `owner: <code> <message>`."""

    def __init__(self, code: int | str, message: str):
        super().__init__(f"{code} {message}")
        self.code = code
        self.message = message


class SessionEnd(Exception):
    """Self-stop reached; the session budget is closed and a later Job can resume."""


class BudgetStop(Exception):
    """The budget is used up and no loadable weight snapshot exists (`budget: no checkpoint`)."""


class RunnerError(Exception):
    """Unexpected runner failure carrying a D-045 numeric stage code."""

    def __init__(self, code: int, message: str):
        super().__init__(f"{code} {message}")
        self.code = code
        self.message = (message.splitlines() or [type(self).__name__])[0]


def ceil4(hours: float) -> int:
    return math.ceil(round(hours * 10 ** 4, 6))


def dec4(units: int) -> float:
    return round(units / 10 ** 4, 4)


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_write_text(path: str | Path, text: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass
        raise


def atomic_json(path: str | Path, obj: Any) -> None:
    atomic_write_text(path, json.dumps(obj, indent=1, sort_keys=True) + "\n")


def read_json(path: str | Path, default: Any = None) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def secret_values(environ: dict[str, str] | None = None) -> list[str]:
    env = os.environ if environ is None else environ
    vals = [v for k, v in env.items() if any(w in k.upper() for w in _SECRET_WORDS) and isinstance(v, str) and len(v) >= 4]
    return sorted(set(vals), key=len, reverse=True)


def redact(text: str, environ: dict[str, str] | None = None) -> str:
    for v in secret_values(environ):
        text = text.replace(v, "***")
    return text


# ---------------------------------------------------------------- config parsing / validation


def parse_env_text(text: str) -> dict[str, str]:
    """Parse a dotenv-style KEY=VALUE file without executing shell syntax or expanding secrets."""
    out: dict[str, str] = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise OwnerError(1, f"env line {lineno} has no '='")
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*", key):
            raise OwnerError(1, f"invalid env key {key!r} on line {lineno}")
        if key in out:
            raise OwnerError(1, f"duplicate env key {key}")
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        out[key] = val
    return out


def _bool(raw: str, name: str) -> bool:
    if raw not in ("True", "False"):
        raise OwnerError(1, f"{name} must be True or False, got {raw!r}")
    return raw == "True"


def _int(raw: str, name: str) -> int:
    if not re.fullmatch(r"-?\d+", raw):
        raise OwnerError(1, f"{name} must be an integer, got {raw!r}")
    return int(raw)


def _hours(raw: str, name: str) -> float:
    try:
        val = float(raw)
    except ValueError:
        raise OwnerError(1, f"{name} must be a number, got {raw!r}") from None
    if not math.isfinite(val):
        raise OwnerError(1, f"{name} must be finite")
    return val


def validate_env(mapping: dict[str, str]) -> dict[str, Any]:
    unknown = sorted(set(mapping) - set(ENV_KEYS))
    if unknown:
        raise OwnerError(1, f"unknown keys in hf-job.env: {', '.join(unknown)}")
    missing = [k for k in ENV_KEYS if k not in mapping]
    if missing:
        raise OwnerError(1, f"missing keys in hf-job.env: {', '.join(missing)}")
    for k, v in mapping.items():
        if any(w in k.upper() for w in _SECRET_WORDS):
            raise OwnerError(1, f"{k} is not allowed in hf-job.env (tokens go only via --secrets HF_TOKEN)")
        low = v.lower()
        if low.endswith((".wav", ".flac", ".mp3")) or low.startswith(("/input", "/recordings")) or "/recordings/" in low:
            raise OwnerError(1, f"{k} looks like a recording path or audio payload; hf-job.env holds configuration only")

    consent = _bool(mapping["CONSENT_CONFIRMED"], "CONSENT_CONFIRMED")
    if not consent:
        raise OwnerError(1, "CONSENT_CONFIRMED must be True (G-004 consent is required)")
    if mapping["ATTESTATION"] != ATTESTATION:
        raise OwnerError(1, "ATTESTATION does not match the exact D-045 consent sentence")
    platform_expected = mapping["PLATFORM_EXPECTED"]
    if platform_expected != PLATFORM:
        raise OwnerError(1, f"PLATFORM_EXPECTED is {platform_expected!r}, expected 'hf_jobs'")
    voice = mapping["VOICE"]
    if not re.fullmatch(r"[a-z0-9-]+", voice):
        raise OwnerError(1, f"VOICE {voice!r} is not lower-case letters, digits and '-'")
    commit = mapping["EXPECTED_COMMIT"]
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise OwnerError(1, "EXPECTED_COMMIT must be a full 40-hex commit SHA")
    run = _int(mapping["RUN"], "RUN")
    epochs = _int(mapping["EPOCHS"], "EPOCHS")
    speaker_id = _int(mapping["SPEAKER_ID"], "SPEAKER_ID")
    if run < 1 or epochs <= 0 or epochs % 10 != 0 or speaker_id < 0:
        raise OwnerError(1, "RUN and SPEAKER_ID must be non-negative/positive and EPOCHS a positive multiple of 10")
    prior_voice = _hours(mapping["PRIOR_VOICE_GPU_HOURS"], "PRIOR_VOICE_GPU_HOURS")
    prior_hf = _hours(mapping["PRIOR_HF_JOB_HOURS"], "PRIOR_HF_JOB_HOURS")
    killed = _hours(mapping["KILLED_HOURS"], "KILLED_HOURS")
    if prior_voice < 0 or prior_hf < 0:
        raise OwnerError(1, "prior hour values must be non-negative")
    if killed != 0.0:
        raise OwnerError(1, "KILLED_HOURS must be 0.0 on HF Jobs (killed Jobs are reported as budget-job lines)")
    if mapping["PRUNE"] != "":
        raise OwnerError(1, "PRUNE must be empty on HF Jobs (prune: is Kaggle-only)")
    job_timeout = _int(mapping["JOB_TIMEOUT_SECONDS"], "JOB_TIMEOUT_SECONDS")
    self_stop = _int(mapping["SELF_STOP_SECONDS"], "SELF_STOP_SECONDS")
    if job_timeout <= 0 or self_stop <= 0 or self_stop >= job_timeout:
        raise OwnerError(1, "require 0 < SELF_STOP_SECONDS < JOB_TIMEOUT_SECONDS")

    return {
        "CONSENT_CONFIRMED": True,
        "ATTESTATION": mapping["ATTESTATION"],
        "VOICE": voice, "RUN": run, "EXPECTED_COMMIT": commit,
        "RESUME": _bool(mapping["RESUME"], "RESUME"),
        "PLATFORM_EXPECTED": PLATFORM,
        "PRIOR_VOICE_GPU_HOURS": dec4(ceil4(prior_voice)),
        "PRIOR_HF_JOB_HOURS": dec4(ceil4(prior_hf)),
        "KILLED_HOURS": 0.0,
        "PRUNE": "",
        "DEREVERB": _bool(mapping["DEREVERB"], "DEREVERB"),
        "EPOCHS": epochs, "SPEAKER_ID": speaker_id,
        "GUIDE": mapping["GUIDE"],
        "JOB_TIMEOUT_SECONDS": job_timeout, "SELF_STOP_SECONDS": self_stop,
    }


# ---------------------------------------------------------------- billed time and budget-job lines


def job_billable_secs(started: bool, total_secs: int | None, timeout_secs: int) -> int | None:
    """D-035 HF rule: 0 before start; min(total_secs, timeout_secs) when started and available; None = unavailable."""
    if timeout_secs <= 0:
        raise ValueError("timeout_secs must be positive")
    if not started:
        return 0
    if total_secs is None:
        return None
    if total_secs < 0:
        raise ValueError("total_secs cannot be negative")
    return min(int(total_secs), int(timeout_secs))


def billed_minutes(billable_secs: int | None, timeout_secs: int) -> int:
    secs = timeout_secs if billable_secs is None else billable_secs
    return math.ceil(secs / 60)


def billed_hours_value(billable_secs: int | None, timeout_secs: int) -> float:
    """Round each Job up to billed minutes, then convert with the 4-decimal round-up rule."""
    return dec4(ceil4(billed_minutes(billable_secs, timeout_secs) / 60.0))


_BUDGET_JOB_RE = re.compile(
    r"^budget-job: ([0-9a-f]{24}) (COMPLETED|ERROR|CANCELED|DELETED) (unavailable|\d+) (\d+)$"
)


def format_budget_job_line(entry: dict[str, Any]) -> str:
    bs = "unavailable" if entry.get("billable_secs") is None else str(int(entry["billable_secs"]))
    return f"budget-job: {entry['id']} {entry['status']} {bs} {int(entry['timeout_secs'])}"


def parse_budget_job_lines(lines: Iterable[str]) -> list[dict[str, Any]]:
    clean = [ln.strip() for ln in lines if ln.strip()]
    if clean == ["budget-job: none"]:
        return []
    if "budget-job: none" in clean:
        raise ValueError("budget-job: none cannot be combined with other budget-job lines")
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for ln in clean:
        m = _BUDGET_JOB_RE.match(ln)
        if not m:
            raise ValueError(f"malformed budget-job line: {ln!r}")
        jid, status, raw_secs, raw_timeout = m.groups()
        timeout = int(raw_timeout)
        if timeout <= 0:
            raise ValueError(f"budget-job timeout must be positive for {jid}")
        if jid in seen:
            raise ValueError(f"duplicate job ID {jid} in one response")
        seen.add(jid)
        bs = None if raw_secs == "unavailable" else int(raw_secs)
        out.append({
            "id": jid, "status": status, "billable_secs": bs, "timeout_secs": timeout,
            "billed_hours": billed_hours_value(bs, timeout),
        })
    return out


def launch_timeouts(spent_hours: float, budget_hours: int = BUDGET_HOURS, canary: bool = False) -> tuple[int, int]:
    """Return (JOB_TIMEOUT_SECONDS, SELF_STOP_SECONDS) from integer ten-thousandths of remaining budget."""
    spent_units = ceil4(spent_hours)
    rem_units = budget_hours * 10000 - spent_units
    # floor(rem_units / 10000 hours * 3600 s/h) with exact integer arithmetic
    rem_seconds = (rem_units * 3600) // 10000
    if canary:
        timeout = min(3600, rem_seconds)
        stop = min(1800, timeout - 60)
        if timeout <= 0 or stop <= 0:
            raise OwnerError(1, f"budget exhausted for canary: remaining budget after spent {dec4(spent_units)} h is not positive")
        return timeout, stop
    timeout = min(36000, rem_seconds)
    stop = min(32400, timeout - 3600)
    # Require at least one hour of training window left after the one-hour export/evaluation reserve.
    if timeout <= 0 or stop <= 0 or timeout < 7200:
        raise OwnerError(11, f"budget exhausted for full launch: remaining budget {dec4(rem_units)} h leaves <2 h before reserve")
    return timeout, stop


# ---------------------------------------------------------------- HF JobInfo normalisation (attribute or dict)


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def job_view(job: Any, fallback_timeout: int | None = None) -> dict[str, Any]:
    """Normalise huggingface_hub JobInfo (or a test double) into plain fields without logging secrets."""
    jid = str(_get(job, "id", ""))
    owner = _get(job, "owner")
    owner_name = owner.get("name") if isinstance(owner, dict) else _get(owner, "name")
    labels = _get(job, "labels") or {}
    status = _get(job, "status")
    stage = status.get("stage") if isinstance(status, dict) else _get(status, "stage")
    durations = _get(job, "durations")
    total_secs = durations.get("totalSecs", durations.get("total_secs")) if isinstance(durations, dict) else (
        _get(durations, "total_secs") if durations is not None else None
    )
    env = _get(job, "environment") or {}
    timeout = None
    for cand in (env.get("JOB_TIMEOUT_SECONDS") if isinstance(env, dict) else None, _get(job, "timeout")):
        try:
            c = int(cand)
            if c > 0:
                timeout = c
                break
        except (TypeError, ValueError):
            pass
    if timeout is None:
        timeout = fallback_timeout
    created = _get(job, "created_at")
    started = _get(job, "started_at")
    return {
        "id": jid,
        "owner": owner_name,
        "labels": dict(labels),
        "stage": str(getattr(stage, "value", stage)) if stage is not None else "",
        "started": started is not None,
        "total_secs": int(total_secs) if total_secs is not None else None,
        "timeout_secs": timeout,
        "created_sort": created.isoformat() if hasattr(created, "isoformat") else str(created or ""),
        "created_raw": created,
    }


def job_accounting(view: dict[str, Any]) -> tuple[int | None, int, float]:
    """Return (billable_secs, timeout_secs, billed_hours) for a normalised job_view dict."""
    t = view.get("timeout_secs")
    if not t or int(t) <= 0:
        raise ValueError(f"job {view.get('id')} has no positive timeout_secs")
    t = int(t)
    bs = job_billable_secs(view["started"], view["total_secs"], t)
    # Live/finalisation callers that need the timeout fallback pass total_secs already substituted;
    # for `report` bs=None means 'unavailable' and is billed at full timeout below.
    hours = billed_hours_value(bs, t)
    return bs, t, hours


def sort_jobs_oldest(views: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    out = list(views)
    try:
        return sorted(out, key=lambda v: v.get("created_raw") or 0)
    except TypeError:
        return sorted(out, key=lambda v: v.get("created_sort", ""))


def report_lines(views: list[dict[str, Any]]) -> list[str]:
    """Turn job_view dicts (verified terminal, labels checked by caller) into oldest-first budget-job lines."""
    if not views:
        return ["budget-job: none"]
    lines = []
    for v in sort_jobs_oldest(views):
        stage = v["stage"]
        if stage not in TERMINAL_STAGES:
            raise OwnerError(80, f"job {v['id']} is not terminal (stage {stage or 'unknown'}): wait for it or cancel it first")
        t = v["timeout_secs"]
        if not t or int(t) <= 0:
            raise OwnerError(80, f"job {v['id']} has no readable positive timeout")
        bs = job_billable_secs(v["started"], v["total_secs"], int(t))
        lines.append(format_budget_job_line({
            "id": v["id"], "status": stage, "billable_secs": bs, "timeout_secs": int(t),
        }))
    return lines


# ---------------------------------------------------------------- ledger replay and totals


def _killed_units(rec: dict[str, Any]) -> int:
    total = 0
    for v in rec.get("versions", []) or []:
        if "killed_hours" in v:
            total += ceil4(float(v["killed_hours"]))
    if "killed_hours" in rec and not rec.get("versions"):
        total += ceil4(float(rec["killed_hours"]))
    return total


def replay_ledger(issues: list[dict[str, Any]], colab_units: int | None = None, kaggle_units: int | None = None) -> dict[str, Any]:
    """Recompute colab, kaggle, hf_jobs, unlogged and total (in integer 10^-4 h) from issue records.

    Colab/Kaggle keep their existing platform_hours (last record on that platform); HF Jobs replays unique Job IDs
    in issue order, enforcing earliest-issue ownership and non-decreasing per-record platform_hours.
    """
    col_units = 0
    kag_units = 0
    owned: dict[str, tuple[int, int]] = {}   # job id -> (billed_hours_units, timeout_secs)
    last_hf_platform_units = 0
    prev_hf_record_units = 0
    per_issue_hf: list[int] = []
    unlogged_units = 0

    for rec in issues:
        plat = rec.get("platform")
        if plat == "colab" and "platform_hours" in rec:
            col_units = ceil4(float(rec["platform_hours"]))
        elif plat == "kaggle" and "platform_hours" in rec:
            kag_units = ceil4(float(rec["platform_hours"]))
        unlogged_units += _killed_units(rec)
        if plat == "hf_jobs":
            jobs = rec.get("jobs")
            if jobs is None:
                # A legacy/omitted jobs list on an hf record keeps the prior cumulative figure.
                cum = last_hf_platform_units
            else:
                for j in jobs:
                    jid = j["id"]
                    h_units = ceil4(float(j["billed_hours"]))
                    t_secs = int(j["timeout_secs"])
                    bs = j.get("billable_secs")
                    # Recompute billed_hours from raw fields so stored float rounding cannot drift
                    bs_eff = None if bs is None else int(bs)
                    expected_h = ceil4(billed_minutes(bs_eff, t_secs) / 60.0)
                    if h_units != expected_h:
                        h_units = expected_h
                    if jid in owned:
                        prev_h, prev_t = owned[jid]
                        # Same owning issue re-entry is handled by replacement before replay; reaching the same ID
                        # twice inside the replayed list means it was repeated in a LATER issue.
                        raise ValueError(f"job ID {jid} already belongs to an earlier issue")
                    owned[jid] = (h_units, t_secs)
                cum = sum(v[0] for v in owned.values())
            if cum < prev_hf_record_units and not rec.get("unverified"):
                raise ValueError(f"hf_jobs platform_hours decreased from {dec4(prev_hf_record_units)} to {dec4(cum)}")
            last_hf_platform_units = cum
            prev_hf_record_units = max(prev_hf_record_units, cum)
            per_issue_hf.append(cum)

    hf_units = sum(v[0] for v in owned.values())
    if per_issue_hf and not hf_units == last_hf_platform_units:
        # With valid earliest-issue ownership the last cumulative figure equals the unique sum.
        hf_units = last_hf_platform_units
    total_units = col_units + kag_units + hf_units + unlogged_units
    return {
        "units": {"colab": col_units, "kaggle": kag_units, "hf_jobs": hf_units, "unlogged": unlogged_units, "total": total_units},
        "issues_hf_platform": per_issue_hf,
        "last_hf_units": last_hf_platform_units,
    }


def set_hf_issue_record(ledger: dict[str, Any] | None, record: dict[str, Any], allow_unverified_shrink: bool = False) -> dict[str, Any]:
    """Insert or replace an HF Jobs issue record in place and validate the D-035 replay rules.

    For a replacement of an already-recorded issue:
    - an already counted Job ID cannot be removed from its owning issue;
    - an existing Job's timeout cannot change and its billable duration cannot be lowered;
    - the recomputed record's platform_hours cannot decrease relative to its previous verified value.
    """
    base = dict(ledger or {})
    issues = [dict(r) for r in base.get("issues", [])]
    key = record["issue"]
    replaced_index = next((i for i, r in enumerate(issues) if r.get("issue") == key), None)
    if replaced_index is not None:
        old = issues[replaced_index]
        if old.get("platform") != "hf_jobs":
            raise ValueError(f"{key} is not an hf_jobs record")
        old_jobs = {j["id"] for j in old.get("jobs", [])} if False else {j["id"]: j for j in old.get("jobs", [])}
        new_jobs = {j["id"]: j for j in record.get("jobs", [])}
        for jid, oj in old_jobs.items():
            if jid not in new_jobs:
                raise ValueError(f"correction to {key} cannot remove already counted job {jid}")
            nj = new_jobs[jid]
            if int(nj["timeout_secs"]) != int(oj["timeout_secs"]):
                raise ValueError(f"correction to {key} changes timeout of job {jid}")
            old_bill = oj.get("billable_secs")
            old_min = billed_minutes(None if old_bill is None else int(old_bill), int(oj["timeout_secs"]))
            new_bill = nj.get("billable_secs")
            new_min = billed_minutes(None if new_bill is None else int(new_bill), int(nj["timeout_secs"]))
            if new_min < old_min:
                raise ValueError(f"correction to {key} lowers billed duration of job {jid}")
        trial = issues[:]
        trial[replaced_index] = record
        res = replay_ledger(trial)
        pos_in_hf = sum(1 for r in trial[:replaced_index] if r.get("platform") == "hf_jobs")
        new_hf_units = res["issues_hf_platform"][pos_in_hf]
        old_res = replay_ledger(issues)
        old_hf_units = old_res["issues_hf_platform"][pos_in_hf]
        if new_hf_units < old_hf_units and not (record.get("unverified") and allow_unverified_shrink):
            raise ValueError(f"correction to {key} lowers platform_hours ({dec4(old_hf_units)} -> {dec4(new_hf_units)})")
        issues[replaced_index] = record
    else:
        # New issue: every Job ID must be brand new across all earlier records.
        prior_ids = {j["id"] for r in issues for j in (r.get("jobs") or [])}
        dup = prior_ids & {j["id"] for j in record.get("jobs", [])}
        if dup:
            raise ValueError(f"job ID(s) {', '.join(sorted(dup))} already belong to an earlier issue")
        issues.append(dict(record))
        trial = issues
        res = replay_ledger(trial)

    res = replay_ledger(issues)
    # Write back each HF record's recomputed cumulative platform_hours
    idx = 0
    for i, r in enumerate(issues):
        if r.get("platform") == "hf_jobs":
            r["platform_hours"] = dec4(res["issues_hf_platform"][idx])
            issues[i] = r
            idx += 1
    u = res["units"]
    return {
        "colab": dec4(u["colab"]), "kaggle": dec4(u["kaggle"]), "hf_jobs": dec4(u["hf_jobs"]),
        "unlogged": dec4(u["unlogged"]), "total": dec4(u["total"]), "issues": issues,
    }


def normalise_ledger_totals(ledger: dict[str, Any] | None) -> dict[str, Any]:
    """Return an existing ledger with hf_jobs added (0.0 when missing) and the five totals recomputed consistently."""
    base = dict(ledger or {})
    issues = [dict(r) for r in base.get("issues", [])]
    # Non-HF records keep their platform_hours; replay fills totals without demanding new fields on old records.
    col_rec = [r for r in issues if r.get("platform") == "colab"]
    kag_rec = [r for r in issues if r.get("platform") == "kaggle"]
    col_units = ceil4(float(col_rec[-1]["platform_hours"])) if col_rec else 0
    kag_units = ceil4(float(kag_rec[-1]["platform_hours"])) if kag_rec else 0
    res = replay_ledger(issues)
    hf_units = res["units"]["hf_jobs"]
    # Recompute from raw job fields via billed_minutes to avoid float drift in hf sum
    owned_h: dict[str, int] = {}
    for r in issues:
        for j in (r.get("jobs") or []):
            owned_h.setdefault(j["id"], ceil4(billed_minutes(j.get("billable_secs"), int(j["timeout_secs"])) / 60.0))
    hf_units = sum(owned_h.values())
    unlog_units = sum(_killed_units(r) for r in issues)
    total_units = col_units + kag_units + hf_units + unlog_units
    return {
        "colab": dec4(col_units), "kaggle": dec4(kag_units), "hf_jobs": dec4(hf_units),
        "unlogged": dec4(unlog_units), "total": dec4(total_units), "issues": issues,
    }


# ---------------------------------------------------------------- reconciliation of hf-jobs.json with report


def reconcile_uploaded_jobs(uploaded_jobs: list[dict[str, Any]], report_jobs: list[dict[str, Any]]) -> None:
    """S-017 action 2a reconciliation between uploaded hf-jobs.json `jobs` and the response's parsed jobs.

    - report IDs must be unique and terminal (parse already enforces terminal/unique); check oldest-first caller side.
    - every uploaded record that exists for an earlier Job must be present in report and have matching status/duration
      (timeout must match); the finalising Job (identified by a provisional status not in TERMINAL_STAGES, or a single
      mismatching entry whose ID is last in report) may be superseded in either direction by the terminal response.
    - killed Jobs that never wrote a record are not required to be in uploaded_jobs.
    """
    up_ids = [j["id"] for j in uploaded_jobs]
    if len(set(up_ids)) != len(up_ids):
        raise ValueError("uploaded hf-jobs.json contains duplicate job IDs")
    rep_by_id = {j["id"]: j for j in report_jobs}
    nonterminal_up = [j for j in uploaded_jobs if j.get("status") not in TERMINAL_STAGES]
    for uj in uploaded_jobs:
        jid = uj["id"]
        if jid not in rep_by_id:
            raise ValueError(f"uploaded job {jid} is missing from the budget-job response")
        rj = rep_by_id[jid]
        if int(uj["timeout_secs"]) != int(rj["timeout_secs"]):
            raise ValueError(f"uploaded job {jid} timeout differs from response")
        if uj.get("status") in TERMINAL_STAGES:
            if uj["status"] != rj["status"] or ceil4(float(uj["billed_hours"])) != ceil4(float(rj["billed_hours"])):
                # Only the single finalising Job may differ from the terminal response (e.g. ended ERROR on timeout write)
                if uj is not (nonterminal_up[-1] if nonterminal_up else uploaded_jobs[-1]):
                    raise ValueError(f"earlier terminal job {jid} record does not match the response")
    if nonterminal_up and nonterminal_up[-1]["id"] != report_jobs[-1]["id"] and len(report_jobs) > 1:
        # The provisional RUNNING record must belong to the final Job in oldest-first launch order
        raise ValueError("provisional RUNNING record in hf-jobs.json is not the last job of the response")


# ---------------------------------------------------------------- Live budget inside a Job


class LiveBudget:
    """D-045 live provider-time budget: checks concurrency/owner labels and computes the current voice total."""

    def __init__(self, api: Any, voice: str, job_id: str, cfg: dict[str, Any], expected_owner: str):
        self.api = api
        self.voice = voice
        self.job_id = job_id
        self.cfg = cfg
        self.expected_owner = expected_owner
        self.baseline_done = False
        self.last_seen_voice_units = 0
        self.cached_terminal_units: int | None = None
        self.own_timeout = int(cfg["JOB_TIMEOUT_SECONDS"])

    def _sum_views(self, views: list[dict[str, Any]], own_included: bool) -> int:
        unique: dict[str, dict[str, Any]] = {}
        for v in views:
            if v["owner"] != self.expected_owner:
                raise OwnerError(80, f"listed job {v['id']} belongs to owner {v['owner']!r}, not {self.expected_owner!r}")
            if v["labels"].get("singvst_voice") != self.voice:
                raise OwnerError(80, f"listed job {v['id']} lacks singvst_voice={self.voice} label")
            if v["stage"] not in TERMINAL_STAGES and v["id"] != self.job_id:
                raise OwnerError(80, f"another nonterminal Job {v['id']} ({v['stage']}) exists for voice {self.voice}")
            t = v["timeout_secs"]
            if not t or int(t) <= 0:
                raise OwnerError(80, f"job {v['id']} has no positive timeout for live budget accounting")
            if not v["started"]:
                secs = 0
                units = 0
            else:
                bs = job_billable_secs(True, v["total_secs"], int(t))
                units = ceil4(billed_hours_value(bs, int(t)))
            unique[v["id"]] = {"units": units, "stage": v["stage"], "t": int(t)}
        prior_units = ceil4(self.cfg["PRIOR_VOICE_GPU_HOURS"])
        killed_units = ceil4(self.cfg["KILLED_HOURS"])
        prior_hf_units = ceil4(self.cfg["PRIOR_HF_JOB_HOURS"])
        server_hf_units = sum(x["units"] for x in unique.values())
        voice_units = prior_units + killed_units + max(prior_hf_units, server_hf_units)
        # Cache terminal jobs only (excluding current running job) for transient-failure fallback
        self._last_terminal_units = sum(x["units"] for k, x in unique.items() if x["stage"] in TERMINAL_STAGES)
        return voice_units

    def voice_total_units(self) -> int:
        try:
            listed = list(self.api.list_jobs(labels={"singvst_voice": self.voice}))
            views = [job_view(j, fallback_timeout=self.own_timeout if getattr(j, "id", None) == self.job_id else None) for j in listed]
            ids = {v["id"] for v in views}
            own_job = self.api.inspect_job(job_id=self.job_id)
            own_view = job_view(own_job, fallback_timeout=self.own_timeout)
            if own_view["id"] not in ids:
                views.append(own_view)
            else:
                # Use the direct inspect of our own job for freshest started/total fields
                views = [own_view if v["id"] == self.job_id else v for v in views]
            units = self._sum_views(views, True)
            self.baseline_done = True
            self.last_seen_voice_units = max(self.last_seen_voice_units, units)
            self.cached_terminal_units = getattr(self, "_last_terminal_units", 0)
            return self.last_seen_voice_units
        except OwnerError:
            raise
        except Exception as exc:
            if not self.baseline_done:
                raise OwnerError(80, f"cannot obtain live labelled Job list / own duration at start: {type(exc).__name__}") from None
            fallback = (self.cached_terminal_units or 0) + ceil4(self.own_timeout / 3600.0)
            base = ceil4(self.cfg["PRIOR_VOICE_GPU_HOURS"]) + ceil4(self.cfg["KILLED_HOURS"])
            units = base + max(ceil4(self.cfg["PRIOR_HF_JOB_HOURS"]), fallback)
            self.last_seen_voice_units = max(self.last_seen_voice_units, units)
            return self.last_seen_voice_units

    def voice_total_hours(self) -> float:
        return dec4(self.voice_total_units())

    def check_before_stage(self) -> None:
        self.voice_total_units()
