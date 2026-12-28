#!/usr/bin/env bash
set -euo pipefail
root=$1
v=$2
scene=$3
shift 3
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
for seed in "$@"; do
  mkdir "$d/$seed"
  echo "v=$v scene=$scene seed=$seed"
  octave-cli -qf --path "$root/ekfslam_v$v" --eval "trajectory($v,$seed,$scene,'$d/$seed')"
  /usr/bin/python3 predict.py "$d/$seed/inputs" > "$d/$seed/pred"
  sha256sum "$d/$seed/pred" "$d/$seed/labels"
done
/usr/bin/python3 score.py "$d"/*
