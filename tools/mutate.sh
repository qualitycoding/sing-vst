#!/usr/bin/env bash
# S-MUTATE (D-044): mutmut 3.8.1 over the eight toolkit modules, built from research/spikes/mutmut/run.sh.
# Usage (repository root): bash tools/mutate.sh [impl checkout]
set -euo pipefail
IMPL=$(cd "${1:-$(pwd)}" && pwd)
ROOT=$(cd "$IMPL/.." && pwd)
VENV=${VENV:-$ROOT/venv-mutate}
WORK=${WORK:-$ROOT/mutate-work}
PY=$(command -v python3.12 || command -v python3)

if [ ! -x "$VENV/bin/python" ]; then
  "$PY" -m venv "$VENV"
fi
"$VENV/bin/pip" install -q --no-deps -r "$IMPL/python/requirements-lock.txt"
"$VENV/bin/pip" install -q --no-deps -r "$IMPL/python/requirements-mutate.txt"
"$VENV/bin/pip" check
"$VENV/bin/python" -c "import pytest; assert pytest.__version__ == '9.1.1', pytest.__version__; print('pytest', pytest.__version__)"
"$VENV/bin/python" -m pip show mutmut | grep -E '^(Name|Version)'

rm -rf "$WORK"
mkdir -p "$WORK/src" "$WORK/tests" "$WORK/python"
cp -r "$IMPL/python/singvst_train" "$WORK/src/"
cp -r "$IMPL/tests/python" "$IMPL/tests/fixtures" "$WORK/tests/"
cp -r "$IMPL/eval" "$WORK/"
cp "$IMPL/python/requirements-lock.txt" "$WORK/python/"
cp "$IMPL/pytest.ini" "$WORK/"
cat > "$WORK/setup.cfg" <<'CFG'
[mutmut]
source_paths=
    src/singvst_train/pipeline.py
    src/singvst_train/prepare.py
    src/singvst_train/metrics.py
    src/singvst_train/pack.py
    src/singvst_train/rvc_files.py
    src/singvst_train/security.py
    src/singvst_train/provenance.py
    src/singvst_train/cli.py
pytest_add_cli_args_test_selection=
    tests/python/test_pipeline.py
    tests/python/test_prepare.py
    tests/python/test_metrics.py
    tests/python/test_pack.py
    tests/python/test_rvc_files.py
    tests/python/test_security.py
    tests/python/test_provenance.py
    tests/python/test_cli.py
also_copy=
    pytest.ini
    tests/python
    tests/fixtures
    eval
    python
pytest_add_cli_args=
    -m
    not torch and not voice and not network and not binary
    -p
    no:cacheprovider
CFG
cp "$WORK/setup.cfg" "$WORK/python/"
echo "$WORK/mutants/src" > "$("$VENV/bin/python" -c 'import site; print(site.getsitepackages()[0])')/singvst-mutants.pth"
git -C "$WORK" init -q
git -C "$WORK" -c user.name=mutate -c user.email=mutate@localhost commit -q --allow-empty -m workspace

echo "== setup.cfg"; cat "$WORK/setup.cfg"
cd "$WORK"
taskset -c 0 nice -n 19 "$VENV/bin/mutmut" run --max-children 1 > run.log 2>&1
echo "== mutmut run exit 0; last line:"; tail -1 run.log | tr '\r' '\n' | tail -1
echo "== results by status, all modules"
"$VENV/bin/mutmut" results --all true > results.txt
sed -E 's/^.*: //' results.txt | sort | uniq -c
echo "== per module (score = (killed + timeout) / total; 'no tests' = mutated code no selected test reaches)"
printf "%-11s %5s %6s %7s %8s %8s %6s\n" module total killed timeout survived no_tests score
sed -E 's/^ *singvst_train\.([a-z_]+)\..*: (.*)$/\1|\2/' results.txt | awk -F'|' '{t[$1]++; s[$1"|"$2]++} END {for (m in t) {k=s[m"|killed"]+0; to=s[m"|timeout"]+0; sv=s[m"|survived"]+0; nt=s[m"|no tests"]+0; printf "%-11s %5d %6d %7d %8d %8d %6.3f\n", m, t[m], k, to, sv, nt, (k+to)/t[m]}}' | sort
echo "== D-044 gate scope: the seven library modules (cli.py is scored on its own)"
grep -v '^ *singvst_train\.cli\.' results.txt | awk '{n++; if ($NF=="killed" || $NF=="timeout") k++} END {printf "mutants %d, killed+timeout %d, score %.3f\n", n, k, k/n}'
grep '^ *singvst_train\.cli\.' results.txt | awk '{n++; if ($NF=="killed" || $NF=="timeout") k++} END {printf "cli.py mutants %d, killed+timeout %d, score %.3f\n", n, k, k/n}'
