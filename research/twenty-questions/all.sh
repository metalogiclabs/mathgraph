set -eu
export LEAN_PATH=.
bash lean.sh
lean --plugin=$PWD/Packed.so -s262144 -o First.olean "$PWD/First.lean"
lean -o LocalLimit.olean LocalLimit.lean
lean -o Result.olean Result.lean
