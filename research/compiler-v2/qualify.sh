#!/usr/bin/env bash
# Stage one graph package and release only after Lean accepts it.
set -euo pipefail
if [[ $# -ne 2 || -e "$2" ]]; then
  echo 'usage: bash qualify.sh INPUT.json NEW_OUTPUT_DIRECTORY' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
dest=$2
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp "$1" "$tmp/input.json"
(
  cd "$tmp"
  python3 "$here/mgc2.py" input.json | tee plans.log
  lean Proof.lean | tee proof.log
  if grep -q sorryAx proof.log; then exit 1; fi
  sha256sum input.json Proof.lean graphs.h plans.json > manifest.sha256
)
mkdir "$dest"
cp "$tmp"/* "$dest/"
