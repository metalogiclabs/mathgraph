#!/usr/bin/env bash
set -euo pipefail
work=$1
lab=$2
core=$3
study=$(cd "$(dirname "$0")" && pwd)
product=$(git -C "$study" rev-parse --show-toplevel)
mkdir -p "$work"
python -m venv "$work/tools"
python -m venv "$work/apatch"
"$work/tools/bin/python" -m pip -q install "$product" 'rosbags==0.11.11' 'mcap==1.7.0' 'mcap-ros2-support==0.7.0' 'numpy==2.3.5' 'pydantic==2.13.4' 'foxglove-sdk==0.32.1' 'rtoml==0.14.0' 'fsspec==2026.9.0' 'PyYAML==6.0.3' 'typing_extensions==4.16.0' 'lz4==4.4.5' 'zstandard==0.25.0'
"$work/apatch/bin/python" -m pip -q install 'apatch==0.8.55' 'trustchain==3.3.0'
"$work/tools/bin/python" -m pip -q download --only-binary=:all: --no-deps --dest "$work/wheels" mcap==1.7.0 mcap-ros2-support==0.7.0
"$work/tools/bin/python" -m pip freeze > "$work/observer-packages.txt"
"$work/apatch/bin/python" -m pip freeze > "$work/apatch-packages.txt"
"$work/tools/bin/python" -B "$study/field_trial.py" --lab "$lab" --core "$core" --wheels "$work/wheels" --apatch "$work/apatch/bin/apatch" --work "$work/subject" --out "$work/result"
"$work/tools/bin/python" -B "$study/probe_matrix.py" released "$work/subject/.mathgraph/independent" "$work/result/portable-released.json"
PYTHONPATH="$work/subject/python/mcap:$work/subject/python/mcap-ros2-support" "$work/tools/bin/python" -B "$study/probe_matrix.py" repaired "$work/subject/.mathgraph/independent" "$work/result/portable-repaired.json"
