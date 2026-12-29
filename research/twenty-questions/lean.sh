set -eu
export LEAN_PATH=.
lean --version
for f in Auto Partition Optimal Adaptive Intent Locality Boundary Twelve Packed Bound Cert Hard Verify Lower Threshold Law;do
  lean -s262144 -o "$f.olean" "$PWD/$f.lean"
done
for f in Auto Partition Optimal Packed; do lean -c "$f.c" "$f.lean";done
leanc -DLEAN_EXPORTING -O3 -shared -fPIC Auto.c Partition.c Optimal.c Packed.c -o Packed.so
for f in Ten Eleven;do time lean --plugin=$PWD/Packed.so -s262144 -DwarningAsError=true -o $f.olean "$PWD/$f.lean" ||exit 1;done
