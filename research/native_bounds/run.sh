set -euo pipefail
mkdir -p out
lean -o Native.olean Native.lean | tee out/proof.log
