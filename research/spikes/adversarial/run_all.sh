#!/usr/bin/env bash
# S-ADVERSARIAL probe runner: compiles core with ASan+UBSan (no cmake needed) and runs each C++ case under timeout 600.
# Usage: bash research/spikes/adversarial/run_all.sh <repo_root> <work_dir> <python_bin> <ort_root> [json_include]
set -uo pipefail
R=${1:-$(pwd)}
W=${2:-/tmp/adv-work}
PY=${3:-/tmp/venv-mutate/bin/python}
ORT=${4:-/tmp/deps/ort}
JSON_INC=${5:-/tmp/deps/json/single_include}
OUT="$R/research/spikes/adversarial/outputs"
mkdir -p "$W" "$OUT" /tmp/build-asan/objs

LIB=/tmp/build-asan/libsingvst_core.a
if [ ! -f "$LIB" ]; then
  ls "$R"/core/src/*.cpp | xargs -P 2 -I {} nice -n 10 bash -c 'src="$1"; shift; g++ "$@" -c "$src" -o "/tmp/build-asan/objs/$(basename "$src" .cpp).o"' _ {} -std=c++20 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all -DORT_API_MANUAL_INIT -DSINGVST_ORT_VERSION='"1.31.0"' -I"$R/core/include" -I"$ORT/include" -I"$JSON_INC" -pthread || exit 1
  ar rcs "$LIB" /tmp/build-asan/objs/*.o || exit 1
fi
gcc -shared -fPIC "$R/research/spikes/adversarial/cpp_dummy.c" -o "$W/libdummy.so"
nice -n 10 g++ -std=c++20 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all \
  -DORT_API_MANUAL_INIT -DSINGVST_ORT_VERSION='"1.31.0"' \
  -I"$R/core/include" -I"$ORT/include" -I"$JSON_INC" \
  "$R/research/spikes/adversarial/cpp_boundary_probe.cpp" "$LIB" -lpthread -ldl \
  -o /tmp/build-asan/cpp_boundary_probe || { echo "PROBE COMPILE FAILED" | tee "$OUT/compile-error.txt"; exit 1; }

"$PY" "$R/research/spikes/adversarial/make_hostile_assets.py" "$R" "$W" > "$OUT/assets.txt" 2>&1
echo "assets exit=$?" >> "$OUT/assets.txt"

for c in lyrics lyrics_deep midi voice voice_deep jsonstate jsonstate_deep takecache ortlib onnx cancel; do
  f="$OUT/cpp-$c.txt"
  timeout 600 env ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 \
    /tmp/build-asan/cpp_boundary_probe "$c" "$R" "$W" "$ORT/lib/libonnxruntime.so.1.31.0" "$W/libdummy.so" > "$f" 2>&1
  rc=$?
  echo "EXIT_CODE=$rc" >> "$f"
  echo "case $c exit=$rc lines=$(wc -l < "$f")"
done

timeout 600 "$PY" "$R/research/spikes/adversarial/python_probes.py" "$R" "$W" > "$OUT/python-probes.txt" 2>&1
rc=$?
echo "EXIT_CODE=$rc" >> "$OUT/python-probes.txt"
echo "python probes exit=$rc lines=$(wc -l < "$OUT/python-probes.txt")"
