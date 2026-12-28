#!/usr/bin/env bash
set -euo pipefail
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
for v in 1 2; do
  cp -R "$1/ekfslam_v$v" "$d/test$v"
  echo "EKF v$v, pristine"
  check() { octave-cli -qf --path "$d/test$v" --eval "bailey_check($v)"; }
  if check > "$d/log" 2>&1; then
    echo "Expected sequential defect absent"; exit 1
  fi
  cat "$d/log"
  grep -q 'Passed batch=1' "$d/log"
  grep -q "'RR' undefined" "$d/log"
  grep -q 'single_update' "$d/log"
  python3 - "$d/test$v/update.m" <<'PY'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
s = p.read_bytes()
assert s.count(b',RR,') == 2
i = s.rindex(b',RR,')
assert s.rindex(b'single_update') < i
p.write_bytes(s[:i] + b',R,' + s[i+4:])
PY
  echo "EKF v$v, temporary one-argument repair"
  check
done
