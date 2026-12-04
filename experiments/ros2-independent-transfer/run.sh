#!/usr/bin/env bash
set -euo pipefail
field=$1
frozen=$2
out=$3
here=$(cd "$(dirname "$0")" && pwd)
py="$field/tools/bin/python"
current="$here/../ros2-consumer-field/check_recordings.py"
scorer="$here/../ros2-recording-transfer/score.py"
mkdir -p "$out"
"$py" -B "$here/layout_control.py" "$current"
for decoder in released repaired; do
  if [[ $decoder == repaired ]]; then
    export PYTHONPATH="$field/subject/python/mcap:$field/subject/python/mcap-ros2-support"
  else
    unset PYTHONPATH
  fi
  "$py" -B "$here/blind.py" "$out/input" "$frozen" "$scorer" "$out/blind-$decoder.json"
  "$py" -B "$here/diagnose.py" "$out/input" "$current" "$out/diagnosed-$decoder.json"
done
