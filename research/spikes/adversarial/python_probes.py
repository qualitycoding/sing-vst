"""S-ADVERSARIAL Python boundary probes: notebook state.tar restore, params.json handling, validate_env, toolkit CLI/files.

Notebook helper functions are AST-extracted from tools/notebook_cells/c03_helpers.py so importing this module never
executes notebook top-level cells. `owner_stop` is stubbed to raise RuntimeError with the identical code/message prefix.
"""
import ast
import hashlib
import io
import json
import os
import pathlib
import re
import shutil
import sys
import tarfile
import glob

R = pathlib.Path(sys.argv[1]).resolve()
W = pathlib.Path(sys.argv[2]).resolve()
sys.path.insert(0, str(R / "python"))
sys.path.insert(0, str(R / "tools"))

W.mkdir(parents=True, exist_ok=True)


def report(label, fn):
    try:
        print(f"{label} -> RETURNED {fn()}")
    except SystemExit as e:
        print(f"{label} -> SystemExit code={e.code}")
    except Exception as e:
        print(f"{label} -> {type(e).__name__}: {str(e)[:160]}")


src_path = R / "tools" / "notebook_cells" / "c03_helpers.py"
tree = ast.parse(src_path.read_text(encoding="utf-8"), filename=str(src_path))
wanted = {"_safe_member", "_sha256_file", "restore_state"}
body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in wanted]
assert len(body) == 3, [getattr(n, "name", None) for n in body]
ns = {
    "__builtins__": __builtins__,
    "Path": pathlib.Path, "glob": glob, "hashlib": hashlib, "os": os, "re": re,
    "shutil": shutil, "tarfile": tarfile, "PRUNE": "", "WORKING": str(W / "work-default"),
    "owner_stop": lambda cell, msg: (_ for _ in ()).throw(RuntimeError(f"owner_stop({cell}): {msg}")),
}
exec(compile(ast.Module(body=body, type_ignores=[]), str(src_path), "exec"), ns)
print("AST-extracted functions from c03_helpers.py:", sorted(wanted))


def tar_case(label, member_fn, bad_sha=False, resume=True, tag="t"):
    root = W / f"tar-{tag}-{abs(hash(label)) % 10**8}"
    if root.exists():
        shutil.rmtree(root)
    vdir = root / "input" / "ver1"
    vdir.mkdir(parents=True)
    tp = vdir / "state.tar"
    with tarfile.open(tp, "w") as tf:
        member_fn(tf)
    digest = "0" * 64 if bad_sha else hashlib.sha256(tp.read_bytes()).hexdigest()
    (vdir / "state.tar.sha256").write_text(digest + "\n", encoding="utf-8")
    work = root / "work"
    ns["WORKING"] = str(work)

    def go():
        got = ns["restore_state"](str(root / "input"), resume)
        outside = (root / "escape.txt").exists() or (pathlib.Path("/") / "abs-escape.txt").exists()
        entries = sorted(p.name for p in work.iterdir()) if work.is_dir() else []
        return f"sha={got[:12]} outside_escaped={outside} work_entries={entries}"

    report(label, go)


def regular(tf, name="run5/a.txt", data=b"hello\n"):
    ti = tarfile.TarInfo(name)
    ti.size = len(data)
    tf.addfile(ti, io.BytesIO(data))


tar_case("state.tar valid regular member", lambda tf: regular(tf))
tar_case("state.tar '../escape.txt' traversal member", lambda tf: regular(tf, "../escape.txt"))
tar_case("state.tar absolute '/abs-escape.txt' member", lambda tf: regular(tf, "/abs-escape.txt"))


def sym(tf):
    ti = tarfile.TarInfo("link")
    ti.type = tarfile.SYMTYPE
    ti.linkname = "/etc/passwd"
    tf.addfile(ti)


def hlink(tf):
    ti = tarfile.TarInfo("hl")
    ti.type = tarfile.LNKTYPE
    ti.linkname = "/etc/passwd"
    tf.addfile(ti)


def fifo(tf):
    ti = tarfile.TarInfo("pipe")
    ti.type = tarfile.FIFOTYPE
    tf.addfile(ti)


tar_case("state.tar symlink member to /etc/passwd", sym)
tar_case("state.tar hardlink member to outside", hlink)
tar_case("state.tar fifo device-like member", fifo)
tar_case("state.tar traversal with WRONG sha256 sidecar (digest before extract)", lambda tf: regular(tf, "../escape.txt"), bad_sha=True, tag="badsha")
tar_case("state.tar backslash '..\\win.txt' name on Linux", lambda tf: regular(tf, "..\\win.txt"), tag="bs")
tar_case("state.tar when RESUME=False", lambda tf: regular(tf), resume=False, tag="noresume")

import hf_job_common as C
import hf_jobs_runner_dryrun as D

base = D.base_env()
report("validate_env valid baseline", lambda: C.validate_env(dict(base))["VOICE"])
mutations = [
    ("VOICE shell metacharacters", {"VOICE": "x;touch /tmp/pwn"}),
    ("VOICE path traversal ../", {"VOICE": "../other"}),
    ("unknown secret-like HF_TOKEN key", {"HF_TOKEN": "placeholder-not-a-token"}),
    ("SELF_STOP >= JOB_TIMEOUT", {"SELF_STOP_SECONDS": "36000"}),
    ("negative PRIOR_HF_JOB_HOURS", {"PRIOR_HF_JOB_HOURS": "-1"}),
    ("CONSENT_CONFIRMED False", {"CONSENT_CONFIRMED": "False"}),
    ("RUN=0 non-positive", {"RUN": "0"}),
    ("EPOCHS not multiple of 10", {"EPOCHS": "205"}),
    ("PRUNE recording-like value", {"PRUNE": "/recordings/vocal.wav"}),
]
for name, patch in mutations:
    m = dict(base)
    m.update(patch)
    report(f"validate_env {name}", lambda m=m: C.validate_env(m))


# params.json handling (D-045 runner resume identity and notebook params persistence)
def pj_bad_json():
    p = W / "params-bad.json"
    p.write_text('{"run": 3, "epochs": ', encoding="utf-8")
    return json.loads(p.read_text(encoding="utf-8"))


def pj_changed_params():
    # Same comparison as hf_jobs_runner.py line 417-418 (have_params != self.params -> OwnerError(3))
    have_params = {"voice": "myvoice", "run": 3, "epochs": 200}
    expected = dict(have_params, epochs=201)
    if have_params != expected:
        raise C.OwnerError(3, "parameters changed within run 3: answer `owner-fixed: params`")
    return "accepted"


report("params.json truncated/corrupt JSON on load", pj_bad_json)
report("params.json changed parameters rejected on resume (OwnerError 3)", pj_changed_params)
runner_src = (R / "tools" / "hf_jobs_runner.py").read_text(encoding="utf-8")
print("hf_jobs_runner source check: parses params.json with json.loads and compares equality ->",
      "json.loads(write_params_path.read_text" in runner_src and "if have_params != self.params:" in runner_src)

import singvst_train.cli as cli
import singvst_train.rvc_files as rf

report("cli.main unknown subcommand SystemExit", lambda: cli.main(["definitely-not-a-command"]))


def train_metachar():
    argv = rf.train_command("python", "a$(touch " + str(W / "pwn2") + ")")
    created = (W / "pwn2").exists()
    return f"{argv[:5]} (pwn2 file created? {created})"


report("train_command argv list keeps shell metacharacters literal", train_metachar)

wdir = W / "rvc" / "assets" / "weights"
wdir.mkdir(parents=True, exist_ok=True)
for f in wdir.glob("*.pth"):
    f.unlink()
(wdir / "exp_e10_s99.pth").write_bytes(b"x")
(wdir / "exp_e100_s1.pth").write_bytes(b"x")
(wdir / "exp_e20_s999.pth").write_bytes(b"x")
report("latest_weights picks highest epoch (not lexicographic)", lambda: rf.latest_weights(W / "rvc", "exp").name)
report("latest_weights missing weights raises FileNotFoundError", lambda: rf.latest_weights(W / "rvc", "absent").name)


def traversal_escape():
    before = set((W / "rvc" / "assets").glob("*.pth"))
    p = rf.latest_weights(W / "rvc", "../escape")
    return f"path={p} (contained? {p.resolve().parent == wdir.resolve()})"


report("latest_weights exp_name='../escape' path-traversal check", traversal_escape)
print("shell-metachar pwn file created?", (W / "pwn2").exists(), "pwn touch file created?", pathlib.Path("/tmp/pwn").exists())
print("PYTHON-PROBES-DONE")
