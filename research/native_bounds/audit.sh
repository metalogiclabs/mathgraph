set -euo pipefail
python3 audit.py out-panel.json records.sha256
export LEAN_PATH=.:out
lean -o Minimum.olean Minimum.lean
lean -o out/Cases.olean out/Cases.lean > out/recheck.log
python3 minimal.py > out/Least.lean
lean out/Least.lean | tee out/least.log
if grep -E 'sorryAx|sorry|^axiom ' out/least.log; then exit 1; fi
