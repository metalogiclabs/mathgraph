#!/usr/bin/env bash
set -euo pipefail
dir=$1
python -m venv "$dir/checks"
"$dir/checks/bin/pip" -q install --no-deps .
"$dir/checks/bin/pip" -q install 'mcap==1.7.0' 'pydantic==2.13.4' 'foxglove-sdk==0.32.1' 'rtoml==0.14.0' 'fsspec==2026.9.0' 'PyYAML==6.0.3' 'typing_extensions==4.16.0' 'lz4==4.4.5' 'zstandard==0.25.0'
python -m venv "$dir/apatch"
"$dir/apatch/bin/pip" -q install 'apatch==0.8.55' 'trustchain==3.3.0'
