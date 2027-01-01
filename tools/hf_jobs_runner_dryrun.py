#!/usr/bin/env python3
"""Offline dry run and scenario checks for D-045's tools/hf_jobs_runner.py (standard library only).

Runs without GPU, network, HF credentials, torch or Jupyter. Never writes outside temporary directories and
never writes into the repository. Exits 0 and prints `0 failure(s)` only when every scenario passes.

Usage: python3.12 tools/hf_jobs_runner_dryrun.py
"""
from __future__ import annotations

import contextlib
import datetime
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import types
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
for p in (str(TOOLS), str(ROOT / "python")):
    if p not in sys.path:
        sys.path.insert(0, p)

import hf_job_common as C  # noqa: E402
import hf_jobs_runner as R  # noqa: E402

UTC = datetime.timezone.utc


def base_env(commit: str = "a" * 40) -> dict[str, str]:
    return {
        "CONSENT_CONFIRMED": "True", "ATTESTATION": C.ATTESTATION, "VOICE": "myvoice", "RUN": "3",
        "EXPECTED_COMMIT": commit, "RESUME": "False", "PLATFORM_EXPECTED": "hf_jobs",
        "PRIOR_VOICE_GPU_HOURS": "0.0", "PRIOR_HF_JOB_HOURS": "0.0", "KILLED_HOURS": "0.0", "PRUNE": "",
        "DEREVERB": "False", "EPOCHS": "200", "SPEAKER_ID": "0", "GUIDE": "tiger",
        "JOB_TIMEOUT_SECONDS": "36000", "SELF_STOP_SECONDS": "32400",
    }


def must_owner(fn, code=None, contains=None):
    try:
        fn()
    except C.OwnerError as exc:
        if code is not None:
            assert int(exc.code) == code, f"expected owner code {code}, got {exc.code}: {exc}"
        if contains:
            assert contains.lower() in exc.message.lower(), f"{contains!r} not in {exc.message}"
        return exc
    raise AssertionError(f"expected OwnerError({code}), nothing raised")


def make_job(jid: str, *, voice: str = "myvoice", run: str = "3", stage: str = "COMPLETED", started: bool = True,
             total: int | None = 120, timeout: int = 36000, created: datetime.datetime | None = None,
             env_extra: dict[str, str] | None = None, owner: str = "owner1", voice_label: str | None = None):
    env = base_env()
    if env_extra:
        env.update(env_extra)
    env["JOB_TIMEOUT_SECONDS"] = str(timeout)
    labels = {"singvst_voice": voice_label if voice_label is not None else voice, "singvst_run": str(run)}
    dt = created or datetime.datetime(2026, 12, 31, 1, 0, tzinfo=UTC)
    return types.SimpleNamespace(
        id=jid, owner=types.SimpleNamespace(id="u1", name=owner, type="user"), labels=labels,
        status=types.SimpleNamespace(stage=stage, message=None),
        durations=types.SimpleNamespace(scheduling_secs=5 if started else None, running_secs=(total - 5 if (started and total is not None and total > 5) else total) if started else None, total_secs=total),
        environment=env, started_at=(dt + datetime.timedelta(seconds=10) if started else None),
        created_at=dt, flavor="t4-medium",
    )


class FakeApi:
    def __init__(self, jobs=(), owner: str = "owner1"):
        self.jobs = list(jobs)
        self.owner = owner
        self.fail_list = False
        self.fail_inspect: set[str] = set()
        self.ignore_labels = False
        self.list_calls = 0

    def whoami(self):
        return {"name": self.owner}

    def list_jobs(self, labels=None, **kw):
        self.list_calls += 1
        if self.fail_list:
            raise RuntimeError("simulated list_jobs network failure")
        if self.ignore_labels:
            return list(self.jobs)
        return [j for j in self.jobs if all(j.labels.get(k) == v for k, v in (labels or {}).items())]

    def inspect_job(self, job_id, **kw):
        if job_id in self.fail_inspect:
            raise RuntimeError("simulated inspect_job failure")
        for j in self.jobs:
            if j.id == job_id:
                return j
        raise RuntimeError(f"job {job_id} not found")


def expect_value_error(fn, contains=None):
    try:
        fn()
    except ValueError as exc:
        if contains:
            assert contains.lower() in str(exc).lower(), f"{contains!r} not in {exc}"
        return
    raise AssertionError("expected ValueError, nothing raised")


# ---------------------------------------------------------------- scenarios


def s01_env_validation():
    raw = C.parse_env_text("\n".join(f"{k}='{v}'" if k == "ATTESTATION" else f"{k}={v}" for k, v in base_env().items()))
    assert raw["ATTESTATION"] == C.ATTESTATION
    cfg = C.validate_env(raw)
    assert cfg["RUN"] == 3 and isinstance(cfg["RUN"], int) and cfg["RESUME"] is False and cfg["PLATFORM_EXPECTED"] == "hf_jobs"
    # Unquoted apostrophes also round-trip via HF's dotenv parser style
    unq = C.parse_env_text(f"ATTESTATION={C.ATTESTATION}\n")
    assert unq["ATTESTATION"] == C.ATTESTATION

    cases = []
    m = base_env(); m["ATTESTATION"] = "yes I consent"; cases.append((m, "ATTESTATION"))
    m = base_env(); m.pop("ATTESTATION"); cases.append((m, "missing"))
    m = base_env(); m["EXPECTED_COMMIT"] = "abc123"; cases.append((m, "40-hex"))
    m = base_env(); m["SOMETHING_ELSE"] = "1"; cases.append((m, "unknown"))
    m = base_env(); m["HF_TOKEN"] = "should-not-be-in-file"; cases.append((m, None))
    m = base_env(); m["CONSENT_CONFIRMED"] = "False"; cases.append((m, None))
    m = base_env(); m["RESUME"] = "yes"; cases.append((m, "True or False"))
    m = base_env(); m["PLATFORM_EXPECTED"] = "kaggle"; cases.append((m, "hf_jobs"))
    m = base_env(); m["KILLED_HOURS"] = "0.25"; cases.append((m, "KILLED_HOURS"))
    m = base_env(); m["PRIOR_VOICE_GPU_HOURS"] = "-0.01"; cases.append((m, "non-negative"))
    m = base_env(); m["PRIOR_HF_JOB_HOURS"] = "nan"; cases.append((m, "finite"))
    m = base_env(); m["PRUNE"] = "exp1"; cases.append((m, "PRUNE"))
    m = base_env(); m["EPOCHS"] = "205"; cases.append((m, "multiple of 10"))
    m = base_env(); m["JOB_TIMEOUT_SECONDS"] = "3600"; m["SELF_STOP_SECONDS"] = "3600"; cases.append((m, None))
    m = base_env(); m["GUIDE"] = "voice.wav"; cases.append((m, "recording"))
    for m, frag in cases:
        must_owner(lambda m=m: C.validate_env(m), 1, frag)
    # HF_JOB_TIMEOUT mismatch and missing inside real job
    good_cfg = C.validate_env(base_env())
    env_ok = {"HF_JOB_ID": "b" * 24, "HF_JOB_TIMEOUT": "36000"}
    R.check_timeout_env(good_cfg, env_ok)
    must_owner(lambda: R.check_timeout_env(good_cfg, {"HF_JOB_ID": "b" * 24, "HF_JOB_TIMEOUT": "1800"}), 4)
    must_owner(lambda: R.check_timeout_env(good_cfg, {"HF_JOB_ID": "b" * 24}), 4)
    R.check_timeout_env(good_cfg, {})  # non-job dry environment has neither var


def s02_billing_vectors_and_lines():
    # Exact synthetic accounting vectors from research/spikes/hf-jobs-amendment-03/output.txt
    b1 = C.job_billable_secs(True, 61, 36000)
    assert b1 == 61 and C.billed_hours_value(b1, 36000) == 0.0334
    b2 = C.job_billable_secs(True, 3620, 36000)
    assert b2 == 3620 and C.billed_hours_value(b2, 36000) == 1.0167
    assert C.billed_hours_value(3600, 36000) == 1.0  # running_secs alone would wrongly omit the 20 startup seconds
    b3 = C.job_billable_secs(True, None, 1800)
    assert b3 is None and C.billed_hours_value(b3, 1800) == 0.5
    b4 = C.job_billable_secs(False, 30, 1800)
    assert b4 == 0 and C.billed_hours_value(b4, 1800) == 0.0
    b5 = C.job_billable_secs(True, 99999, 36000)
    assert b5 == 36000 and C.billed_hours_value(b5, 36000) == 10.0
    total = sum(round(x * 10000) for x in (0.0334, 1.0167, 0.5, 0.0))
    assert total == 15501 and C.dec4(total) == 1.5501

    sample = [
        {"id": "1" * 24, "status": "COMPLETED", "billable_secs": 61, "timeout_secs": 36000},
        {"id": "2" * 24, "status": "ERROR", "billable_secs": 3620, "timeout_secs": 36000},
        {"id": "3" * 24, "status": "CANCELED", "billable_secs": None, "timeout_secs": 1800},
        {"id": "4" * 24, "status": "DELETED", "billable_secs": 0, "timeout_secs": 1800},
    ]
    lines = [C.format_budget_job_line(j) for j in sample]
    parsed = C.parse_budget_job_lines(lines)
    assert [p["billed_hours"] for p in parsed] == [0.0334, 1.0167, 0.5, 0.0]
    assert parsed[2]["billable_secs"] is None and parsed[3]["billable_secs"] == 0
    assert C.parse_budget_job_lines(["budget-job: none"]) == []
    for bad in (
        ["budget-job: none", lines[0]],
        ["budget-job: " + "1" * 24 + " RUNNING 10 1800"],
        ["budget-job: " + "1" * 24 + " canceled 10 1800"],
        ["budget-job: short COMPLETED 10 1800"],
        ["budget-job: " + "1" * 24 + " COMPLETED 10 0"],
        [lines[0], lines[0]],
        ["hours-used: 0.5"],
        ["budget-job: " + "1" * 24 + " COMPLETED -5 1800"],
    ):
        try:
            C.parse_budget_job_lines(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"bad budget-job input accepted: {bad}")


def s03_launch_timeouts():
    assert C.launch_timeouts(0.0) == (36000, 32400)
    assert C.launch_timeouts(0.0, canary=True) == (3600, 1800)
    # Spent 10.5 h -> 34200 s remaining: timeout = min(36000, 34200), self-stop = timeout - 3600 (since < 32400)
    assert C.launch_timeouts(10.5) == (34200, 30600)
    assert C.launch_timeouts(0.5, canary=True) == (3600, 1800)
    # Integer floor on 4-decimal spent hours without float drift
    exp_rem = ((200000 - C.ceil4(0.0334)) * 3600) // 10000
    t, s = C.launch_timeouts(0.0334)
    assert t == min(36000, exp_rem) and s == min(32400, t - 3600)
    # Remaining < 2 h before reserve -> budget-exhausted (owner path), never launches with tiny timeout
    must_owner(lambda: C.launch_timeouts(18.5), 11, "budget exhausted")
    must_owner(lambda: C.launch_timeouts(20.0), 11)
    must_owner(lambda: C.launch_timeouts(19.99, canary=True), 1, "canary")


def s04_ledger_replay():
    repo_led = json.loads((ROOT / "results" / "myvoice" / "ledger.json").read_text(encoding="utf-8"))
    norm = C.normalise_ledger_totals(repo_led)
    assert len(norm["issues"]) == len(repo_led["issues"])
    assert abs((norm["colab"] + norm["kaggle"] + norm["hf_jobs"] + norm["unlogged"]) - norm["total"]) < 1e-9
    # Live ledger totals must equal its own replayed totals (values evolve as real Jobs are recorded).
    live_rep = C.replay_ledger(repo_led["issues"])
    for _k in ("colab", "kaggle", "hf_jobs", "unlogged", "total"):
        assert abs(norm[_k] - C.dec4(live_rep["units"][_k])) < 1e-9, _k

    # Fixed-vector synthetic scenario runs on an isolated empty baseline, independent of live repo history.
    switch_rec = {
        "issue": "run2.3", "run": 2, "platform": "kaggle", "switch_to": "hf_jobs", "prior": 0.0,
        "platform_hours": 0.0, "versions": [{"no_gpu": True}], "unverified": False,
    }
    led = {"colab": 0.0, "kaggle": 0.0, "hf_jobs": 0.0, "unlogged": 0.0, "total": 0.0, "issues": []}
    led["issues"] = led["issues"] + [switch_rec]
    led = C.normalise_ledger_totals(led)
    assert led["issues"][-1]["switch_to"] == "hf_jobs" and led["total"] == 0.0 and led["hf_jobs"] == 0.0

    # Add RUN 3 issue with 4 unique jobs summing to 1.5501 h
    jobs = C.parse_budget_job_lines([
        f"budget-job: {'1'*24} COMPLETED 61 36000",
        f"budget-job: {'2'*24} ERROR 3620 36000",
        f"budget-job: {'3'*24} CANCELED unavailable 1800",
        f"budget-job: {'4'*24} DELETED 0 1800",
    ])
    r3_1 = {"issue": "run3.1", "run": 3, "platform": "hf_jobs", "prior": 0.0, "platform_hours": 0.0,
            "jobs": jobs, "unverified": False}
    led = C.set_hf_issue_record(led, r3_1)
    assert led["hf_jobs"] == 1.5501 and led["total"] == 1.5501
    assert led["issues"][-1]["platform_hours"] == 1.5501

    # budget-job: none on a later issue keeps previous cumulative HF figure
    r3_2 = {"issue": "run3.2", "run": 3, "platform": "hf_jobs", "prior": 0.0, "platform_hours": 0.0,
            "jobs": [], "unverified": False}
    led = C.set_hf_issue_record(led, r3_2)
    assert led["hf_jobs"] == 1.5501 and led["issues"][-1]["platform_hours"] == 1.5501

    # Re-entry on run3.2: adding a new job raises cumulative figure; lowering platform_hours / dropping IDs fails on run3.1
    extra_job = C.parse_budget_job_lines([f"budget-job: {'5'*24} COMPLETED 30 1800"])
    led_add = C.set_hf_issue_record(led, {**r3_2, "jobs": extra_job})
    assert led_add["hf_jobs"] == round(1.5501 + extra_job[0]["billed_hours"], 4)

    # Corrections to run3.1 (not last HF record — replace index still replayed in issue order)
    trimmed = {**r3_1, "jobs": r3_1["jobs"][:3]}
    expect_value_error(lambda: C.set_hf_issue_record(led, trimmed), "remove")
    lowered = [dict(j) for j in jobs]
    lowered[0] = {**lowered[0], "billable_secs": 30, "billed_hours": C.billed_hours_value(30, 36000)}
    expect_value_error(lambda: C.set_hf_issue_record(led, {**r3_1, "jobs": lowered}), "lowers")
    reto = [dict(j) for j in jobs]
    reto[0] = {**reto[0], "timeout_secs": 7200}
    expect_value_error(lambda: C.set_hf_issue_record(led, {**r3_1, "jobs": reto}), "timeout")
    # Reusing a Job ID in a different issue is rejected
    dup_issue = {"issue": "run3.9", "run": 3, "platform": "hf_jobs", "prior": 0.0, "platform_hours": 0.0,
                 "jobs": [jobs[0]], "unverified": False}
    expect_value_error(lambda: C.set_hf_issue_record(led, dup_issue), "already belong")
    # A valid duration INCREASE on the owning issue is accepted and raises the cumulative total
    raised_jobs = [dict(j) for j in jobs]
    raised_jobs[0] = {**raised_jobs[0], "billable_secs": 121, "billed_hours": C.billed_hours_value(121, 36000)}
    led_up = C.set_hf_issue_record(led, {**r3_1, "jobs": raised_jobs})
    assert led_up["hf_jobs"] > 1.5501
    # Independent stage-based budget-voice.json value is not touched by ledger billed additions (different measure)
    assert "budget-voice" not in led


def s05_report_fake_api():
    t0 = datetime.datetime(2026, 12, 31, 1, 0, tzinfo=UTC)
    t1 = t0 + datetime.timedelta(minutes=10)
    t2 = t1 + datetime.timedelta(minutes=10)
    ja = make_job("a" * 24, stage="DELETED", started=False, total=30, timeout=1800, created=t0)
    jb = make_job("b" * 24, stage="COMPLETED", started=True, total=61, timeout=36000, created=t1)
    jc = make_job("c" * 24, stage="ERROR", started=True, total=None, timeout=1800, created=t2)
    api = FakeApi([jc, ja, jb])  # deliberately unsorted like server pages

    with tempfile.TemporaryDirectory(prefix="hf-rep-") as tmp:
        lp = Path(tmp) / "ledger.json"
        lines = R.cmd_report(["b" * 24, "c" * 24, "a" * 24, "b" * 24], "myvoice", 3, api=api, ledger_path=lp)
        # Duplicated --job-id flag is deduplicated; order oldest first (ja, jb, jc)
        assert len(lines) == 3
        assert lines[0] == f"budget-job: {'a'*24} DELETED 0 1800", lines
        assert lines[1] == f"budget-job: {'b'*24} COMPLETED 61 36000", lines
        assert lines[2] == f"budget-job: {'c'*24} ERROR unavailable 1800", lines
        joined = "\n".join(lines)
        assert "running" not in joined.lower() and "token" not in joined.lower()

        # Omitting the canary/failed Job ID is caught by list_jobs set equality
        must_owner(lambda: R.cmd_report(["a" * 24, "b" * 24], "myvoice", 3, api=api, ledger_path=lp), 80, "missing")

        # Nonterminal Job is rejected until terminal
        jr = make_job("d" * 24, stage="RUNNING", started=True, total=200, timeout=36000, created=t2 + datetime.timedelta(minutes=5))
        api.jobs.append(jr)
        must_owner(lambda: R.cmd_report(["a" * 24, "b" * 24, "c" * 24, "d" * 24], "myvoice", 3, api=api, ledger_path=lp), 80, "not terminal")
        api.jobs.remove(jr)

        # Label mismatch on RUN (job labelled run 99 is filtered from server set -> set mismatch caught)
        j_other_run = make_job("e" * 24, run="99", stage="COMPLETED", timeout=1800, created=t2)
        api.jobs.append(j_other_run)
        must_owner(lambda: R.cmd_report(["a" * 24, "b" * 24, "c" * 24, "e" * 24], "myvoice", 3, api=api, ledger_path=lp), 80)
        api.jobs.remove(j_other_run)

        # Job ID already counted in an earlier ledger issue is excluded from expected set and rejected when re-reported
        prior_led = {
            "colab": 0.0, "kaggle": 0.0, "hf_jobs": 0.0334, "unlogged": 0.0, "total": 0.0334,
            "issues": [{"issue": "run3.1", "run": 3, "platform": "hf_jobs", "prior": 0.0, "platform_hours": 0.0334,
                        "jobs": [{"id": "a" * 24, "status": "DELETED", "billable_secs": 0, "timeout_secs": 1800, "billed_hours": 0.0}],
                        "unverified": False}],
        }
        lp.write_text(json.dumps(prior_led), encoding="utf-8")
        lines2 = R.cmd_report(["b" * 24, "c" * 24], "myvoice", 3, api=api, ledger_path=lp)
        assert len(lines2) == 2 and all(not ln.startswith(f"budget-job: {'a'*24}") for ln in lines2)
        must_owner(lambda: R.cmd_report(["a" * 24, "b" * 24, "c" * 24], "myvoice", 3, api=api, ledger_path=lp), 80)

        # With zero supplied IDs and no unledgered server Jobs on a fresh RUN, prints budget-job: none
        api_none = FakeApi([])
        assert R.cmd_report([], "myvoice", 4, api=api_none, ledger_path=Path(tmp) / "none.json") == ["budget-job: none"]

    # Token redaction helper and stored-login preference (never leak secret env values)
    sec = "hf_FAKE_SECRET_SENTINEL_987654321"
    assert sec not in C.redact(f"error token={sec} here", {"HF_TOKEN": sec})
    assert C.redact(f"error token={sec} here", {"HF_TOKEN": sec}) == "error token=*** here"
    # stored_login_token strips env tokens when calling huggingface_hub's get_token and restores them afterwards
    fake_utils = types.ModuleType("huggingface_hub.utils")
    seen = {}
    def fake_get_token():
        seen["HF_TOKEN_seen"] = os.environ.get("HF_TOKEN")
        return "stored-login-token-value"
    fake_utils.get_token = fake_get_token
    old_mod = sys.modules.get("huggingface_hub.utils")
    had_hf = os.environ.get("HF_TOKEN")
    try:
        sys.modules["huggingface_hub.utils"] = fake_utils
        os.environ["HF_TOKEN"] = "env-should-not-override"
        tok = R.stored_login_token()
        assert tok == "stored-login-token-value"
        assert seen["HF_TOKEN_seen"] is None
        assert os.environ["HF_TOKEN"] == "env-should-not-override"
    finally:
        if old_mod is not None:
            sys.modules["huggingface_hub.utils"] = old_mod
        else:
            sys.modules.pop("huggingface_hub.utils", None)
        if had_hf is None:
            os.environ.pop("HF_TOKEN", None)
        else:
            os.environ["HF_TOKEN"] = had_hf


def s06_live_budget_rules():
    t0 = datetime.datetime(2026, 12, 31, 1, 0, tzinfo=UTC)
    # Canary terminal billed 600 s -> 10 min -> 0.1667 h; current running billed 300 s -> 5 min -> 0.0834 h
    can = make_job("1" * 24, stage="COMPLETED", started=True, total=600, timeout=3600, created=t0)
    cur = make_job("2" * 24, stage="RUNNING", started=True, total=300, timeout=36000, created=t0 + datetime.timedelta(minutes=30))
    api = FakeApi([can, cur])
    base = C.validate_env(base_env())
    lb = C.LiveBudget(api, "myvoice", "2" * 24, base, "owner1")
    units = lb.voice_total_units()
    assert units == C.ceil4(0.1667) + C.ceil4(0.0834), units  # current Job counted once inside server_hf_hours, not twice
    assert lb.voice_total_hours() == 0.2501

    # Ledger floor (PRIOR_HF_JOB_HOURS) higher than server sum is kept via max(...) without double-adding current Job
    base_floor = C.validate_env({**base_env(), "PRIOR_HF_JOB_HOURS": "2.0"})
    lb_floor = C.LiveBudget(api, "myvoice", "2" * 24, base_floor, "owner1")
    assert lb_floor.voice_total_hours() == 2.0

    # Another nonterminal Job for the voice stops this runner (concurrency guard)
    other = make_job("3" * 24, stage="RUNNING", started=True, total=100, timeout=36000, created=t0 + datetime.timedelta(hours=2))
    api.jobs.append(other)
    must_owner(lambda: C.LiveBudget(api, "myvoice", "2" * 24, base, "owner1").voice_total_units(), 80, "nonterminal")
    api.jobs.remove(other)

    # Wrong owner or missing voice label in returned list -> owner: 80
    api_bad_owner = FakeApi([cur, make_job("4" * 24, owner="intruder", voice_label="myvoice")])
    must_owner(lambda: C.LiveBudget(api_bad_owner, "myvoice", "2" * 24, base, "owner1").voice_total_units(), 80, "owner")
    api_bad_label = FakeApi([cur, make_job("5" * 24, voice_label="someone-else")])
    api_bad_label.ignore_labels = True
    must_owner(lambda: C.LiveBudget(api_bad_label, "myvoice", "2" * 24, base, "owner1").voice_total_units(), 80, "label")

    # Failure before a successful baseline stops before heavy training
    api_down = FakeApi([can, cur]); api_down.fail_list = True
    must_owner(lambda: C.LiveBudget(api_down, "myvoice", "2" * 24, base, "owner1").voice_total_units(), 80)

    # Transient failure AFTER baseline uses cached terminal total + current full timeout and never drops below last seen
    lb2 = C.LiveBudget(api, "myvoice", "2" * 24, base, "owner1")
    first = lb2.voice_total_units()
    api.fail_list = True
    after_fail = lb2.voice_total_units()
    expected_fallback = 0 + 0 + max(0, C.ceil4(0.1667) + C.ceil4(36000 / 3600.0))
    assert after_fail == max(first, expected_fallback)
    # Simulate current job previously seen at a higher duration, then transient failure: never decreases
    cur.durations.total_secs = 7200  # 2 h running
    lb3 = C.LiveBudget(api, "myvoice", "2" * 24, base, "owner1")
    api.fail_list = False
    high_seen = lb3.voice_total_units()
    lb3.own_timeout = 600  # make fallback smaller than high_seen to exercise the monotonic max guard
    api.fail_list = True
    assert lb3.voice_total_units() == high_seen


# ---------------------------------------------------------------- full pipeline dry helpers


def _dry_stage_setup(runner: "R.Runner") -> None:
    runner.make_dirs()
    runner.write_params()
    loc = runner.p.local
    (loc / "build-render" / "cli").mkdir(parents=True, exist_ok=True)
    for fn in ("singvst-render", "cmudict.dict", "onnxruntime-LICENSE.txt", "libonnxruntime.so.1"):
        (loc / "build-render" / "cli" / fn).write_text(f"dry {fn}\n", encoding="utf-8")
    vb = runner.root / "voicebank"
    vb.mkdir(parents=True, exist_ok=True)
    (vb / "tiger").mkdir(exist_ok=True)
    (vb / "tiger" / "marker.txt").write_text("dry tiger marker\n", encoding="utf-8")
    env_dir = runner.run_dir / "out" / "env"
    env_dir.mkdir(parents=True, exist_ok=True)
    (env_dir / f"{runner.SESSION}.freeze.txt").write_text("dry-run==0.0\n", encoding="utf-8")
    (env_dir / f"{runner.SESSION}.json").write_text(json.dumps({"python": "3.12.0", "image": C.IMAGE_REF}) + "\n", encoding="utf-8")


def _fake_body_for(stage_name: str, outputs: list[Path]):
    def body():
        for o in outputs:
            o.parent.mkdir(parents=True, exist_ok=True)
            if o.suffix in (".json", ".txt", ".pth"):
                o.write_text(f"dry-output {stage_name} {o.name}\n", encoding="utf-8")
            else:
                o.mkdir(parents=True, exist_ok=True)
                (o / "content.txt").write_text(f"dry-dir {stage_name}\n", encoding="utf-8")
                if stage_name == "prepare":
                    seg = o / "segments"
                    seg.mkdir(exist_ok=True)
                    (seg / "seg0.wav").write_bytes(b"dry-seg")
        if stage_name == "evaluate":
            ev = outputs[0]
            for fn in ("report.json", "report.json.provenance.json", "verdict.json", "spread.json", "ceiling.json"):
                (ev / fn).write_text(json.dumps({"dry": stage_name, "file": fn}) + "\n", encoding="utf-8")
    return body


def _fake_t_p20(self):
    xml = self.run_dir / "out" / "eval" / "t-p20.xml"
    xml.parent.mkdir(parents=True, exist_ok=True)
    xml.write_text('<?xml version="1.0"?><testsuite tests="1"><testcase name="test_P20_evaluation_procedure_produces_a_complete_measured_report"/></testsuite>\n', encoding="utf-8")
    self.timed("t-p20", lambda: self.stage_int.__setitem__("t-p20", self.stage_int.get("t-p20", 0) + 1))


def run_dry_pipeline_once(
    tmp: Path,
    cfg_overrides: dict[str, str] | None = None,
    api: FakeApi | None = None,
    fail_in_stage: str | None = None,
    fail_exc: Exception | None = None,
) -> tuple[str, "R.Runner", str]:
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    raw = tmp / "input"
    raw.mkdir(parents=True, exist_ok=True)
    for i in range(3):
        (raw / f"rec{i}.wav").write_bytes(b"RIFF" + bytes([i]) * 64)  # dummy placeholder bytes in /tmp only, never git
    paths = R.Paths(root=tmp / "output", raw=raw, singvst=ROOT, work=tmp / "work")

    over = dict(cfg_overrides or {})
    job_id_ov = over.pop("_JOB_ID", None)
    merged = {**base_env(commit), **over}
    cfg = C.validate_env(merged)
    job_id = job_id_ov or uuid_hex()
    env_map = {**merged, "PATH": os.environ.get("PATH", os.defpath), "HF_JOB_ID": job_id, "HF_JOB_OWNER": "owner1", "HF_JOB_TIMEOUT": str(cfg["JOB_TIMEOUT_SECONDS"]),
               "HF_TOKEN": "hf_FAKE_SECRET_SENTINEL_11111111", "HF_JOB_FLAVOR": "t4-medium"}
    if api is None:
        api = FakeApi([])
    # Ensure FakeApi knows about this Job for inspect_job in LiveBudget and finalise manifests
    cur_obj = make_job(job_id, stage="RUNNING", started=True, total=180, timeout=cfg["JOB_TIMEOUT_SECONDS"],
                       created=datetime.datetime(2026, 12, 31, 2, 0, tzinfo=UTC), env_extra=merged)
    api.jobs = [j for j in api.jobs if j.id != job_id] + [cur_obj]
    api.owner = "owner1"

    ref_runner = R.Runner(cfg, paths, api=None, environ=env_map)
    ref_stages = ref_runner.make_stages()
    bodies = {}
    for s in ref_stages:
        if fail_in_stage == s.name:
            exc = fail_exc or RuntimeError("synthetic stage failure\nsecond line must not be used")
            def boom(e=exc):
                raise e
            bodies[s.name] = boom
        else:
            bodies[s.name] = _fake_body_for(s.name, list(s.outputs))

    r = R.Runner(cfg, paths, api=api, environ=env_map, stage_bodies=bodies, setup_hook=_dry_stage_setup)
    r.job_id = job_id
    r.live = C.LiveBudget(api, cfg["VOICE"], job_id, cfg, "owner1")
    r._dry_io = {s.name: (list(s.inputs), list(s.outputs)) for s in ref_stages}
    r.run_t_p20 = types.MethodType(_fake_t_p20, r)

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        outcome = r.run_pipeline()
    text = buf.getvalue()
    assert "hf_FAKE_SECRET_SENTINEL_11111111" not in text, "secret value leaked into runner output"
    return outcome, r, text


_counter = [0]
def uuid_hex() -> str:
    _counter[0] += 1
    return f"{_counter[0]:024x}"


def _assert_full_outputs_valid(r: "R.Runner", api: FakeApi, ledger_path: Path) -> None:
    root, run = r.root, r.run_dir
    budget = json.loads((run / "out" / "budget.json").read_text(encoding="utf-8"))
    bv = json.loads((root / "budget-voice.json").read_text(encoding="utf-8"))
    assert abs(budget["gpu_hours"] - sum(s["gpu_hours"] for s in budget["sessions"])) < 1e-6
    assert abs(budget["gpu_hours"] - bv["runs"][str(r.cfg["RUN"])]) < 1e-6
    for s in budget["sessions"]:
        assert abs(s["gpu_hours"] - sum(s["stage_hours"].values())) < 1e-6
    assert budget["gpu_hours"] > 0
    sessions = budget["sessions"]
    assert "train" in sessions[0]["stages_run"] or budget.get("stopped_by_budget") is not None
    commits = json.loads((run / "state" / "commits.json").read_text(encoding="utf-8"))
    for st in ("split", "prepare", "rvc-preprocess", "rvc-f0", "rvc-features", "rvc-files", "train", "export", "render-bin", "pack", "evaluate"):
        assert commits.get(st) == r.cfg["EXPECTED_COMMIT"], f"commits.json missing {st}"
        assert (run / "state" / f"{st}.done").is_file()
    params = json.loads((run / "params.json").read_text(encoding="utf-8"))
    assert params["PLATFORM"] == "hf_jobs" and set(params) == {"VOICE", "RUN", "PLATFORM", "DEREVERB", "EPOCHS", "SPEAKER_ID", "GUIDE"}

    upload = root / f"upload-run{r.cfg['RUN']}.tar"
    out_tar = root / f"out-run{r.cfg['RUN']}.tar"
    for arc in (upload, out_tar):
        side = Path(str(arc) + ".sha256").read_text(encoding="utf-8").split()[0]
        assert side == C.sha256_file(arc), f"sidecar mismatch for {arc.name}"

    with tempfile.TemporaryDirectory(prefix="hf-untar-") as ex:
        ex_p = Path(ex)
        with tarfile.open(upload) as tf:
            members = tf.getmembers()
            for m in members:
                assert m.isreg() and not os.path.isabs(m.name) and ".." not in Path(m.name).parts
            names = {m.name for m in members}
            assert "upload-run" not in " ".join(names) and ".sha256" not in " ".join(names)
            tf.extractall(ex_p, filter="data")
        fh = json.loads((ex_p / "final-hashes.json").read_text(encoding="utf-8"))
        assert fh["algorithm"] == "sha256"
        other_regular = {m.name for m in members if m.name != "final-hashes.json"}
        assert set(fh["members"].keys()) == other_regular
        assert "hf-jobs.json" in fh["members"] and "final-hashes.json" not in fh["members"]
        for rel, digest in fh["members"].items():
            assert C.sha256_file(ex_p / rel) == digest

    hj = json.loads((run / "hf-jobs.json").read_text(encoding="utf-8"))
    assert hj["run"] == r.cfg["RUN"]
    job_ids = [j["id"] for j in hj["jobs"]]
    assert len(job_ids) == len(set(job_ids)) and r.job_id in job_ids
    for j in hj["jobs"]:
        assert set(j) == {"id", "expected_commit", "params_sha256", "status", "billable_secs", "timeout_secs", "billed_hours", "resumable", "failure_code"}
        assert int(j["timeout_secs"]) > 0

    # Early manifest remained immutable (not overwritten by final state)
    early = json.loads((run / "jobs" / f"{r.job_id}.json").read_text(encoding="utf-8"))
    assert early["status"] == "RUNNING" and "end" not in early and early["params_sha256"] == r.params_hash

    # Owner terminal report after finalising Job ends COMPLETED -> reconciliation passes even though hf-jobs.json says RUNNING
    cur = [j for j in api.jobs if j.id == r.job_id][0]
    cur.status.stage = "COMPLETED"
    cur.durations.total_secs = 3600
    all_run_ids = [j.id for j in api.jobs if j.labels.get("singvst_voice") == r.cfg["VOICE"] and j.labels.get("singvst_run") == str(r.cfg["RUN"])]
    lines = R.cmd_report(all_run_ids, r.cfg["VOICE"], r.cfg["RUN"], api=api, ledger_path=ledger_path)
    assert len(lines) == len(set(all_run_ids)) and all(ln.startswith("budget-job: ") for ln in lines)
    parsed = C.parse_budget_job_lines(lines)
    C.reconcile_uploaded_jobs(hj["jobs"], parsed)

    # Negative control: dropping a job from the response reconciliation or corrupting an earlier terminal record fails
    if any(j["id"] != r.job_id for j in hj["jobs"]):
        corrupt = json.loads(json.dumps(hj["jobs"]))
        earlier_idx = next(i for i, j in enumerate(corrupt) if j["id"] != r.job_id)
        corrupt[earlier_idx]["billed_hours"] = 99.0
        expect_value_error(lambda: C.reconcile_uploaded_jobs(corrupt, parsed))


def s07_full_pipeline_and_canary():
    with tempfile.TemporaryDirectory(prefix="hf-dry-full-") as tmp_s:
        tmp = Path(tmp_s)
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()

        # 1. Canary run first: writes only under root/canary/<id>/ and never creates the voice run root
        can_id = "c" * 24
        t0 = datetime.datetime(2026, 12, 31, 1, 0, tzinfo=UTC)
        can_obj = make_job(can_id, stage="RUNNING", started=True, total=600, timeout=1800, created=t0)
        api = FakeApi([can_obj])

        can_env_strings = {**base_env(commit), "JOB_TIMEOUT_SECONDS": "1800", "SELF_STOP_SECONDS": "1200"}
        can_cfg = C.validate_env(can_env_strings)
        can_environ = {**can_env_strings, "HF_JOB_ID": can_id, "HF_JOB_TIMEOUT": "1800", "HF_JOB_OWNER": "owner1",
                       "HF_TOKEN": "hf_FAKE_SECRET_SENTINEL_22222222", "HF_JOB_FLAVOR": "t4-medium"}
        paths = R.Paths(root=tmp / "output", raw=tmp / "input", singvst=ROOT, work=tmp / "work")

        def fake_probe(runner, _paths):
            assert not (paths.root / "run3").exists(), "canary touched voice run root before probe"
            return {
                "python": "3.12.11", "torch": "2.7.1+cu128", "cuda": "12.8", "arch_list": ["sm_75"],
                "gpu_name": "Tesla T4", "gpu_vram_gib": 15.0, "ram_gib": 30.0, "root_free_gib": 350.0,
                "tools": {"nvcc": "12.8", "cmake": "3.22", "g++": "11.4", "ffmpeg": "4.4", "curl": "7.81.0"},
                "cuda_op_ok": True, "render_bin_build_ok": True, "check_voice_last_line": "ok fixture voice",
            }

        buf_c = io.StringIO()
        with contextlib.redirect_stdout(buf_c):
            c_res = R.run_canary(can_cfg, paths, api=api, environ=can_environ, probe_func=fake_probe)
        assert c_res["passed"] is True and c_res["gpu_name"] == "Tesla T4"
        assert "hf_FAKE_SECRET_SENTINEL_22222222" not in buf_c.getvalue()
        cj_path = tmp / "output" / "canary" / can_id / "canary.json"
        assert cj_path.is_file() and json.loads(cj_path.read_text(encoding="utf-8"))["passed"] is True
        assert not (tmp / "output" / "run3").exists(), "canary created the voice run root"

        # Canary terminal now: billed 1200 s (20 min) -> 0.3334 h, enters run's hf-jobs.json via list_jobs
        can_obj.status.stage = "COMPLETED"
        can_obj.durations.total_secs = 1200

        # 2. Full run with RESUME=False succeeds after canary (canary state does not trip run-root guard)
        outcome, r, out_text = run_dry_pipeline_once(tmp, {"RUN": "3", "RESUME": "False", "PRIOR_HF_JOB_HOURS": "0.0"}, api=api)
        assert outcome == "ok", f"dry run outcome {outcome}: {out_text[-2000:]}"
        assert r.job_id in [j["id"] for j in json.loads((r.run_dir / "hf-jobs.json").read_text())["jobs"]]
        ids_in_manifest = [j["id"] for j in json.loads((r.run_dir / "hf-jobs.json").read_text())["jobs"]]
        assert can_id in ids_in_manifest, "hf-jobs.json must cover the canary Job as well as the run Job"
        _assert_full_outputs_valid(r, api, tmp / "no-ledger.json")


def s08_resume_guards():
    with tempfile.TemporaryDirectory(prefix="hf-dry-res-") as tmp_s:
        tmp = Path(tmp_s)
        out1, r1, text1 = run_dry_pipeline_once(tmp, {"RUN": "3", "RESUME": "False"})
        assert out1 == "ok", text1[-1500:]
        first_job_id = r1.job_id
        first_budget = (r1.run_dir / "out" / "budget.json").read_bytes()

        # RESUME=False again on the same root -> owner: 3, no state deleted
        out2, r2, text2 = run_dry_pipeline_once(tmp, {"RUN": "3", "RESUME": "False", "_JOB_ID": "e" * 24})
        assert out2 == "owner" and r2.stop_reason.startswith("owner: 3"), (out2, r2.stop_reason)
        assert "owner: 3" in text2 and (r1.run_dir / "out" / "budget.json").exists()

        # RESUME=True on a brand new root with no prior state -> owner: 3, never starts from scratch
        # Use a fresh output root explicitly for the true no-prior-state test
        fresh_dir = tmp / "completely-new"
        out_fresh, r_fresh, _ = run_dry_pipeline_once(fresh_dir, {"RUN": "3", "RESUME": "True"})
        assert out_fresh == "owner" and r_fresh.stop_reason.startswith("owner: 3"), (out_fresh, r_fresh.stop_reason)

        # RESUME=True on the completed run root: validates prior manifest and params, sets restored_from, resumes cleanly
        out3, r3, text3 = run_dry_pipeline_once(tmp, {"RUN": "3", "RESUME": "True", "_JOB_ID": "f" * 24})
        assert out3 == "ok", text3[-1500:]
        b = json.loads((r3.run_dir / "out" / "budget.json").read_text())
        newest = b["sessions"][-1]
        assert newest["restored_from"] == first_job_id and newest["seq"] == 2, newest
        assert first_budget != (r3.run_dir / "out" / "budget.json").read_bytes()  # appended session 2; prior entry preserved
        prior_entry = next(s for s in b["sessions"] if s["start"] == r1.session_entry["start"])
        assert prior_entry["end"] is not None

        # RESUME=True with changed run params stops with owner: 3 (params.json mismatch)
        out4, r4, _ = run_dry_pipeline_once(tmp, {"RUN": "3", "RESUME": "True", "EPOCHS": "210", "_JOB_ID": "9" * 24})
        assert out4 == "owner" and r4.stop_reason.startswith("owner: 3"), (out4, r4.stop_reason)


def s09_failure_codes_and_budget_paths():
    # Unexpected exception in train stage -> failed: 11 <first line only>, exit-worthy outcome 'failed'
    with tempfile.TemporaryDirectory(prefix="hf-dry-fail-") as tmp:
        out, r, text = run_dry_pipeline_once(
            Path(tmp), {"RUN": "3", "RESUME": "False"}, fail_in_stage="train",
            fail_exc=RuntimeError("CUDA exploded badly\nTraceback secrets must not replace first line"),
        )
        assert out == "failed" and r.stop_reason == "failed: 11 CUDA exploded badly", r.stop_reason
        assert "failed: 11 CUDA exploded badly" in text and "second line" not in r.stop_reason
        hj = json.loads((r.run_dir / "hf-jobs.json").read_text())
        me = next(j for j in hj["jobs"] if j["id"] == r.job_id)
        assert me["failure_code"] == 11 and me["resumable"] is False

    # Owner stop in split (code 7) -> owner: 7 and outcome 'owner' (Job can exit 0 cleanly)
    with tempfile.TemporaryDirectory(prefix="hf-dry-own-") as tmp:
        out, r, text = run_dry_pipeline_once(
            Path(tmp), {"RUN": "3", "RESUME": "False"}, fail_in_stage="split",
            fail_exc=C.OwnerError(7, "too little audio: supply at least 10 recordings"),
        )
        assert out == "owner" and r.stop_reason.startswith("owner: 7 too little audio"), r.stop_reason

    # BudgetStop -> budget: no checkpoint (preserves G-004 budget-exhausted meaning)
    with tempfile.TemporaryDirectory(prefix="hf-dry-bud-") as tmp:
        out, r, text = run_dry_pipeline_once(
            Path(tmp), {"RUN": "3", "RESUME": "False"}, fail_in_stage="train", fail_exc=C.BudgetStop(),
        )
        assert out == "budget" and r.stop_reason == "budget: no checkpoint", r.stop_reason

    # Self-stop timer: SELF_STOP_SECONDS tiny so stage 2 raises SessionEnd -> clean resumable stop with closed budget entry
    with tempfile.TemporaryDirectory(prefix="hf-dry-sess-") as tmp:
        out, r, text = run_dry_pipeline_once(
            Path(tmp), {"RUN": "3", "RESUME": "False"}, fail_in_stage="train", fail_exc=C.SessionEnd(),
        )
        assert out == "session-end" and "start a new session" in r.stop_reason
        b = json.loads((r.run_dir / "out" / "budget.json").read_text())
        assert all(s["end"] is not None for s in b["sessions"]), "session entry must be closed on session-end"

    # Live budget concurrency stop before heavy stages -> owner: 80
    with tempfile.TemporaryDirectory(prefix="hf-dry-lb-") as tmp:
        other_id = "7" * 24
        other_job = make_job(other_id, stage="RUNNING", started=True, total=10, timeout=36000,
                             created=datetime.datetime(2026, 12, 31, 3, 0, tzinfo=UTC))
        # Pre-seed FakeApi via a tiny wrapper: run_dry_pipeline_once creates api when None, so construct and pass our own
        api = FakeApi([other_job])
        out, r, text = run_dry_pipeline_once(Path(tmp), {"RUN": "3", "RESUME": "False"}, api=api)
        # Both other_job and this run's job are RUNNING; whichever runner runs sees the OTHER nonterminal job -> owner: 80
        assert out == "owner" and r.stop_reason.startswith("owner: 80"), (out, r.stop_reason)


def s10_redaction_and_cli_report():
    # Runner.sh redacts secret env values from subprocess stdout before printing/recording
    with tempfile.TemporaryDirectory(prefix="hf-dry-red-") as tmp:
        outcome, r, _ = run_dry_pipeline_once(Path(tmp), {"RUN": "3", "RESUME": "False"}, fail_in_stage="train",
                                              fail_exc=C.OwnerError(7, "stop early for redaction test"))
        # Use the Runner's sh directly with a secret-bearing env value
        sentinel = "hf_ULTRASECRET_TOKEN_VALUE_42424242"
        r.environ["HF_TOKEN"] = sentinel
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc, out = r.sh('printf "token is %s\\n" "$HF_TOKEN"', "/")
        assert rc == 0 and sentinel not in out and "***" in out and sentinel not in buf.getvalue()

    # CLI `report` entry point formatting/exit code with patched cmd_report (offline)
    fake_lines = [f"budget-job: {'a'*24} COMPLETED 61 36000"]
    orig = R.cmd_report
    try:
        R.cmd_report = lambda *a, **kw: fake_lines
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = R.main(["report", "--job-id", "a" * 24, "--voice", "myvoice", "--run", "3"])
        assert rc == 0 and buf.getvalue().splitlines() == fake_lines
        R.cmd_report = lambda *a, **kw: (_ for _ in ()).throw(C.OwnerError(80, "job not terminal"))
        rc2 = R.main(["report", "--job-id", "a" * 24, "--voice", "myvoice", "--run", "3"])
        assert rc2 == 3
    finally:
        R.cmd_report = orig


def s11_curl_toolchain_guard():
    """D-046: missing curl stops check_toolchain_and_gpu / run_pipeline with owner: 4 before setup_tiger/start_session."""
    real_which = R.shutil.which

    def which_no_curl(name):
        return None if name == "curl" else (real_which(name) or f"/usr/bin/{name}")

    with tempfile.TemporaryDirectory(prefix="hf-dry-curl-") as tmp_s:
        tmp = Path(tmp_s)
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        raw = tmp / "input"
        raw.mkdir(parents=True, exist_ok=True)
        merged = base_env(commit)
        cfg = C.validate_env(merged)
        job_id = "d" * 24
        env_map = {**merged, "PATH": "/usr/bin:/bin", "HF_JOB_ID": job_id, "HF_JOB_OWNER": "owner1",
                   "HF_JOB_TIMEOUT": str(cfg["JOB_TIMEOUT_SECONDS"]),
                   "HF_TOKEN": "hf_FAKE_SECRET_SENTINEL_33333333", "HF_JOB_FLAVOR": "t4-small"}
        cur_obj = make_job(job_id, stage="RUNNING", started=True, total=60, timeout=cfg["JOB_TIMEOUT_SECONDS"],
                           created=datetime.datetime(2026, 12, 31, 2, 0, tzinfo=UTC), env_extra=merged)
        api = FakeApi([cur_obj])
        paths = R.Paths(root=tmp / "output", raw=raw, singvst=ROOT, work=tmp / "work")
        r = R.Runner(cfg, paths, api=api, environ=env_map)
        r.job_id = job_id
        r.live = C.LiveBudget(api, cfg["VOICE"], job_id, cfg, "owner1")

        called = {"tiger": 0, "session": 0}
        r.setup_tiger = lambda: called.__setitem__("tiger", called["tiger"] + 1)
        r.start_session = lambda: called.__setitem__("session", called["session"] + 1)
        # Stub only the heavy pre-toolchain setup steps so real_setup reaches check_toolchain_and_gpu offline
        r.check_repo_pin = lambda: None
        r.clone_rvc = lambda: None
        r.build_training_venv = lambda: None

        R.shutil.which = which_no_curl
        try:
            must_owner(r.check_toolchain_and_gpu, 4, "curl")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                outcome = r.run_pipeline()
            text = buf.getvalue()
        finally:
            R.shutil.which = real_which

        assert outcome == "owner" and r.stop_reason.startswith("owner: 4"), (outcome, r.stop_reason)
        assert "curl" in r.stop_reason, r.stop_reason
        assert f"owner: 4" in text and "hf_FAKE_SECRET_SENTINEL_33333333" not in text
        assert called == {"tiger": 0, "session": 0}, f"setup_tiger/start_session must not run when curl missing: {called}"


def s12_tiger_pack_nested_layout():
    """run4.1: setup_tiger unzip command matches real nested TIGER_DS_v102_PACK/ inner zip layout and runs cleanly."""
    import io as _io, zipfile as _zf, inspect as _insp
    src = _insp.getsource(R.Runner.setup_tiger)
    inner_rel = "pack/TIGER_DS_v102_PACK/Voice Library/TIGER_DS_v102.zip"
    assert inner_rel in src and "'pack/Voice Library/TIGER_DS_v102.zip'" not in src

    # Build inner zip (extracts to dsacoustic/... directly) and outer zip wrapping it under TIGER_DS_v102_PACK/
    inner_buf = _io.BytesIO()
    with _zf.ZipFile(inner_buf, "w", compression=_zf.ZIP_STORED) as iz:
        iz.writestr("dsacoustic/tiger_acou.onnx", b"FAKE-ONNX-BYTES")
        iz.writestr("character.yaml", b"name: tiger\n")
    inner_bytes = inner_buf.getvalue()
    outer_buf = _io.BytesIO()
    with _zf.ZipFile(outer_buf, "w", compression=_zf.ZIP_STORED) as oz:
        oz.writestr("TIGER_DS_v102_PACK/readme.txt", b"fixture")
        oz.writestr("TIGER_DS_v102_PACK/Voice Library/TIGER_DS_v102.zip", inner_bytes)
    outer_bytes = outer_buf.getvalue()

    class FakeTigRunner:
        def __init__(self, root):
            self.root = root
            self.ran = []
        def archived(self, key, vb, names, download):
            vb.mkdir(parents=True, exist_ok=True)
            (vb / "TIGER_DS_v102_PACK.zip").write_bytes(outer_bytes)
        def sh_ok(self, cmd, cwd):
            self.ran.append(cmd)
            cp = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
            assert cp.returncode == 0, f"cmd failed rc={cp.returncode}: {cmd}\n{cp.stderr}"

    orig_sha = C.sha256_file
    C.sha256_file = lambda p: C.TIGER_SHA256  # offline fixture bypasses network download hash only
    try:
        with tempfile.TemporaryDirectory(prefix="hf-dry-tiger-") as tmp_s:
            fake = FakeTigRunner(Path(tmp_s))
            R.Runner.setup_tiger(fake)
            vb = Path(tmp_s) / "voicebank"
            assert (vb / "tiger" / "dsacoustic" / "tiger_acou.onnx").read_bytes() == b"FAKE-ONNX-BYTES"
            assert (vb / "tiger" / "character.yaml").is_file()
            assert len(fake.ran) == 1 and inner_rel in fake.ran[0]
            # Second call is a no-op once tiger_acou.onnx exists (resumed run skips re-unzip)
            R.Runner.setup_tiger(fake)
            assert len(fake.ran) == 1
    finally:
        C.sha256_file = orig_sha


SCENARIOS = [
    ("config validation (code 1 rules and HF_JOB_TIMEOUT check)", s01_env_validation),
    ("billed-minute accounting vectors and budget-job line grammar", s02_billing_vectors_and_lines),
    ("remaining-budget launch timeout and self-stop formulas", s03_launch_timeouts),
    ("voice ledger hf_jobs replay, unique-ID and non-decrease rules", s04_ledger_replay),
    ("report completeness, terminal/label checks and token hygiene", s05_report_fake_api),
    ("live budget concurrency, owner/label checks and fallbacks", s06_live_budget_rules),
    ("canary isolation and full pipeline upload/hashes/reconciliation", s07_full_pipeline_and_canary),
    ("RESUME=False/True manifest guards and params identity", s08_resume_guards),
    ("stage error codes, budget: no checkpoint, self-stop and code 80", s09_failure_codes_and_budget_paths),
    ("log redaction of TOKEN/SECRET env values and report CLI exit codes", s10_redaction_and_cli_report),
    ("missing curl stops with owner: 4 before setup_tiger and start_session", s11_curl_toolchain_guard),
    ("TIGER pack nested inner zip path extracts tiger/dsacoustic/tiger_acou.onnx", s12_tiger_pack_nested_layout),
]


def run_all(only: str | None = None) -> int:
    failures = 0
    for name, fn in SCENARIOS:
        if only and only not in name and only not in fn.__name__:
            continue
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                fn()
        except Exception as exc:
            failures += 1
            print(f"FAIL {name}: {type(exc).__name__}: {exc}")
            import traceback
            traceback.print_exc()
            print("--- captured output tail ---")
            print(buf.getvalue()[-3000:])
        else:
            print(f"ok   {name}")
    print(f"\n{failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(run_all(sys.argv[1] if len(sys.argv) > 1 else None))
