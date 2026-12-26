set -euo pipefail
mkdir -p out
lean --version
lean -o Native.olean Native.lean | tee out/proof.log
node experiment.js "${1:-dev.json}" | tee out/qualification.log
LEAN_PATH=. lean out/Cases.lean | tee -a out/proof.log
! grep -E 'sorryAx|sorry|^axiom ' out/proof.log
sha256sum Native.lean learn.js semantics.js experiment.js driver.cpp out/Cases.lean out/*.json > out/manifest
