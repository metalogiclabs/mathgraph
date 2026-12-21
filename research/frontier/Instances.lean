import Stop
open Frontier
set_option maxHeartbeats 16000000
set_option maxRecDepth 8192
def a0 : List Nat := [0, 2, 4, 8, 16]
def w0 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete0 : cert 1 a0 w0 = true := by decide +kernel
def a1 : List Nat := [0, 2, 4, 16, 8]
def w1 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete1 : cert 1 a1 w1 = true := by decide +kernel
def a2 : List Nat := [0, 2, 8, 4, 16]
def w2 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete2 : cert 1 a2 w2 = true := by decide +kernel
def a3 : List Nat := [0, 2, 4, 8, 16]
def w3 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete3 : cert 1 a3 w3 = true := by decide +kernel
def a4 : List Nat := [0, 2, 16, 4, 8]
def w4 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete4 : cert 1 a4 w4 = true := by decide +kernel
def a5 : List Nat := [0, 514, 2048, 4, 64, 32, 16, 8, 1024, 256, 4096, 128]
def w5 : List Word := [[], [514], [514, 4], [514, 4, 8], [514, 4, 8, 16], [514, 4, 8, 16, 32], [514, 4, 8, 16, 32, 64], [514, 4, 8, 16, 32, 64, 128], [514, 4, 8, 16, 32, 64, 128, 256], [514, 4, 8, 16, 32, 64, 128, 256, 514], [514, 4, 8, 16, 32, 64, 128, 256, 514, 1024], [514, 4, 8, 16, 32, 64, 128, 256, 514, 1024, 2048], [514, 4, 8, 16, 32, 64, 128, 256, 514, 1024, 2048, 4096]]
theorem complete5 : cert 1 a5 w5 = true := by decide +kernel
def a6 : List Nat := [0, 2, 4, 128, 8, 32, 64, 16]
def w6 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64], [2, 4, 8, 16, 32, 64, 128]]
theorem complete6 : cert 1 a6 w6 = true := by decide +kernel
def a7 : List Nat := [0, 2, 16, 4, 8]
def w7 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete7 : cert 1 a7 w7 = true := by decide +kernel
def a8 : List Nat := [0, 2, 16, 4, 8]
def w8 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete8 : cert 1 a8 w8 = true := by decide +kernel
def a9 : List Nat := [0, 2, 4, 16, 8]
def w9 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete9 : cert 1 a9 w9 = true := by decide +kernel
def a10 : List Nat := [0, 2, 8, 4, 16]
def w10 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete10 : cert 1 a10 w10 = true := by decide +kernel
def a11 : List Nat := [0, 2, 4, 16, 8]
def w11 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete11 : cert 1 a11 w11 = true := by decide +kernel
def a12 : List Nat := [0, 2, 8, 64, 4, 16, 32]
def w12 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64]]
theorem complete12 : cert 1 a12 w12 = true := by decide +kernel
def a13 : List Nat := [0, 2, 28]
def w13 : List Word := [[], [2], [2, 28], [2, 28, 28], [2, 28, 28, 28]]
theorem complete13 : cert 1 a13 w13 = true := by decide +kernel
def a14 : List Nat := [0, 2, 16, 4, 8, 32]
def w14 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32]]
theorem complete14 : cert 1 a14 w14 = true := by decide +kernel
def a15 : List Nat := [0, 2, 4, 16, 8]
def w15 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete15 : cert 1 a15 w15 = true := by decide +kernel
def a16 : List Nat := [0, 2, 4, 8, 16]
def w16 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete16 : cert 1 a16 w16 = true := by decide +kernel
def a17 : List Nat := [0, 130, 4, 512, 16, 8, 1024, 64, 32, 256]
def w17 : List Word := [[], [130], [130, 4], [130, 4, 8], [130, 4, 8, 16], [130, 4, 8, 16, 32], [130, 4, 8, 16, 32, 64], [130, 4, 8, 16, 32, 64, 130], [130, 4, 8, 16, 32, 64, 130, 256], [130, 4, 8, 16, 32, 64, 130, 256, 512], [130, 4, 8, 16, 32, 64, 130, 256, 512, 1024]]
theorem complete17 : cert 1 a17 w17 = true := by decide +kernel
def a18 : List Nat := [0, 2, 8, 4, 16]
def w18 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete18 : cert 1 a18 w18 = true := by decide +kernel
def a19 : List Nat := [0, 2, 136, 4, 32, 64, 16]
def w19 : List Word := [[], [2], [2, 4], [2, 4, 136], [2, 4, 136, 16], [2, 4, 136, 16, 32], [2, 4, 136, 16, 32, 64], [2, 4, 136, 16, 32, 64, 136]]
theorem complete19 : cert 1 a19 w19 = true := by decide +kernel
def a20 : List Nat := [0, 2, 36, 16, 8]
def w20 : List Word := [[], [2], [2, 36], [2, 36, 8], [2, 36, 8, 16], [2, 36, 8, 16, 36]]
theorem complete20 : cert 1 a20 w20 = true := by decide +kernel
def a21 : List Nat := [0, 2, 8, 4, 16]
def w21 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete21 : cert 1 a21 w21 = true := by decide +kernel
def a22 : List Nat := [0, 2, 8, 4, 16]
def w22 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete22 : cert 1 a22 w22 = true := by decide +kernel
def a23 : List Nat := [0, 2, 16, 4, 8]
def w23 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete23 : cert 1 a23 w23 = true := by decide +kernel
def a24 : List Nat := [0, 2, 8, 4, 16]
def w24 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete24 : cert 1 a24 w24 = true := by decide +kernel
def a25 : List Nat := [0, 2, 8, 4, 16]
def w25 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete25 : cert 1 a25 w25 = true := by decide +kernel
def a26 : List Nat := [0, 2, 16, 4, 8]
def w26 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete26 : cert 1 a26 w26 = true := by decide +kernel
def a27 : List Nat := [0, 2, 16, 32, 4, 8]
def w27 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32]]
theorem complete27 : cert 1 a27 w27 = true := by decide +kernel
def a28 : List Nat := [0, 2, 16, 4, 8]
def w28 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete28 : cert 1 a28 w28 = true := by decide +kernel
def a29 : List Nat := [0, 2, 8, 32, 64, 4, 128, 16]
def w29 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64], [2, 4, 8, 16, 32, 64, 128]]
theorem complete29 : cert 1 a29 w29 = true := by decide +kernel
def a30 : List Nat := [0, 2, 8, 16, 32, 4]
def w30 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32]]
theorem complete30 : cert 1 a30 w30 = true := by decide +kernel
def a31 : List Nat := [0, 2, 72, 16, 32, 4]
def w31 : List Word := [[], [2], [2, 4], [2, 4, 72], [2, 4, 72, 16], [2, 4, 72, 16, 32], [2, 4, 72, 16, 32, 72]]
theorem complete31 : cert 1 a31 w31 = true := by decide +kernel
def a32 : List Nat := [0, 2, 32, 8, 128, 4, 16, 64]
def w32 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64], [2, 4, 8, 16, 32, 64, 128]]
theorem complete32 : cert 1 a32 w32 = true := by decide +kernel
def a33 : List Nat := [0, 258, 32, 8, 128, 4, 16, 64, 2560, 1024]
def w33 : List Word := [[], [258], [258, 4], [258, 4, 8], [258, 4, 8, 16], [258, 4, 8, 16, 32], [258, 4, 8, 16, 32, 64], [258, 4, 8, 16, 32, 64, 128], [258, 4, 8, 16, 32, 64, 128, 258], [258, 4, 8, 16, 32, 64, 128, 258, 2560], [258, 4, 8, 16, 32, 64, 128, 258, 2560, 1024], [258, 4, 8, 16, 32, 64, 128, 258, 2560, 1024, 2560]]
theorem complete33 : cert 1 a33 w33 = true := by decide +kernel
def a34 : List Nat := [0, 2, 72, 4, 32, 16]
def w34 : List Word := [[], [2], [2, 4], [2, 4, 72], [2, 4, 72, 16], [2, 4, 72, 16, 32], [2, 4, 72, 16, 32, 72]]
theorem complete34 : cert 1 a34 w34 = true := by decide +kernel
def a35 : List Nat := [0, 2, 8, 528, 128, 4, 64, 32, 256]
def w35 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 528], [2, 4, 8, 528, 32], [2, 4, 8, 528, 32, 64], [2, 4, 8, 528, 32, 64, 128], [2, 4, 8, 528, 32, 64, 128, 256], [2, 4, 8, 528, 32, 64, 128, 256, 528]]
theorem complete35 : cert 1 a35 w35 = true := by decide +kernel
def a36 : List Nat := [0, 2, 2048, 8, 528, 128, 4, 1088, 32, 8192, 32768, 16384, 256, 4096]
def w36 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 528], [2, 4, 8, 528, 32], [2, 4, 8, 528, 32, 1088], [2, 4, 8, 528, 32, 1088, 128], [2, 4, 8, 528, 32, 1088, 128, 256], [2, 4, 8, 528, 32, 1088, 128, 256, 528], [2, 4, 8, 528, 32, 1088, 128, 256, 528, 1088], [2, 4, 8, 528, 32, 1088, 128, 256, 528, 1088, 2048], [2, 4, 8, 528, 32, 1088, 128, 256, 528, 1088, 2048, 4096], [2, 4, 8, 528, 32, 1088, 128, 256, 528, 1088, 2048, 4096, 8192], [2, 4, 8, 528, 32, 1088, 128, 256, 528, 1088, 2048, 4096, 8192, 16384], [2, 4, 8, 528, 32, 1088, 128, 256, 528, 1088, 2048, 4096, 8192, 16384, 32768]]
theorem complete36 : cert 1 a36 w36 = true := by decide +kernel
def a37 : List Nat := [0, 2, 8, 16912, 2176, 4, 8256, 32, 5120, 256]
def w37 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16912], [2, 4, 8, 16912, 32], [2, 4, 8, 16912, 32, 8256], [2, 4, 8, 16912, 32, 8256, 2176], [2, 4, 8, 16912, 32, 8256, 2176, 256], [2, 4, 8, 16912, 32, 8256, 2176, 256, 16912], [2, 4, 8, 16912, 32, 8256, 2176, 256, 16912, 5120], [2, 4, 8, 16912, 32, 8256, 2176, 256, 16912, 5120, 2176], [2, 4, 8, 16912, 32, 8256, 2176, 256, 16912, 5120, 2176, 5120], [2, 4, 8, 16912, 32, 8256, 2176, 256, 16912, 5120, 2176, 5120, 8256], [2, 4, 8, 16912, 32, 8256, 2176, 256, 16912, 5120, 2176, 5120, 8256, 16912]]
theorem complete37 : cert 1 a37 w37 = true := by decide +kernel
def a38 : List Nat := [0, 2, 16, 8, 4, 32]
def w38 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32]]
theorem complete38 : cert 1 a38 w38 = true := by decide +kernel
def a39 : List Nat := [0, 2, 8, 4, 16]
def w39 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete39 : cert 1 a39 w39 = true := by decide +kernel
def a40 : List Nat := [0, 2, 128, 32, 16, 1088, 8, 4, 256, 512]
def w40 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 1088], [2, 4, 8, 16, 32, 1088, 128], [2, 4, 8, 16, 32, 1088, 128, 256], [2, 4, 8, 16, 32, 1088, 128, 256, 512], [2, 4, 8, 16, 32, 1088, 128, 256, 512, 1088]]
theorem complete40 : cert 1 a40 w40 = true := by decide +kernel
def a41 : List Nat := [0, 2, 128, 32, 1024, 528, 64, 8, 4, 256]
def w41 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 528], [2, 4, 8, 528, 32], [2, 4, 8, 528, 32, 64], [2, 4, 8, 528, 32, 64, 128], [2, 4, 8, 528, 32, 64, 128, 256], [2, 4, 8, 528, 32, 64, 128, 256, 528], [2, 4, 8, 528, 32, 64, 128, 256, 528, 1024]]
theorem complete41 : cert 1 a41 w41 = true := by decide +kernel
def a42 : List Nat := [0, 2, 128, 32, 16, 64, 8, 4, 1024, 256, 512]
def w42 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64], [2, 4, 8, 16, 32, 64, 128], [2, 4, 8, 16, 32, 64, 128, 256], [2, 4, 8, 16, 32, 64, 128, 256, 512], [2, 4, 8, 16, 32, 64, 128, 256, 512, 1024]]
theorem complete42 : cert 1 a42 w42 = true := by decide +kernel
def a43 : List Nat := [0, 2, 128, 32, 528, 64, 1024, 8, 4, 256]
def w43 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 528], [2, 4, 8, 528, 32], [2, 4, 8, 528, 32, 64], [2, 4, 8, 528, 32, 64, 128], [2, 4, 8, 528, 32, 64, 128, 256], [2, 4, 8, 528, 32, 64, 128, 256, 528], [2, 4, 8, 528, 32, 64, 128, 256, 528, 1024]]
theorem complete43 : cert 1 a43 w43 = true := by decide +kernel
def a44 : List Nat := [0, 2, 128, 32, 16, 64, 8, 4, 1024, 256, 512]
def w44 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64], [2, 4, 8, 16, 32, 64, 128], [2, 4, 8, 16, 32, 64, 128, 256], [2, 4, 8, 16, 32, 64, 128, 256, 512], [2, 4, 8, 16, 32, 64, 128, 256, 512, 1024]]
theorem complete44 : cert 1 a44 w44 = true := by decide +kernel
def a45 : List Nat := [0, 2, 128, 32, 16, 64, 8, 516, 1024, 256]
def w45 : List Word := [[], [2], [2, 516], [2, 516, 8], [2, 516, 8, 16], [2, 516, 8, 16, 32], [2, 516, 8, 16, 32, 64], [2, 516, 8, 16, 32, 64, 128], [2, 516, 8, 16, 32, 64, 128, 256], [2, 516, 8, 16, 32, 64, 128, 256, 516], [2, 516, 8, 16, 32, 64, 128, 256, 516, 1024]]
theorem complete45 : cert 1 a45 w45 = true := by decide +kernel
def a46 : List Nat := [0, 2, 16, 8, 4]
def w46 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete46 : cert 1 a46 w46 = true := by decide +kernel
def a47 : List Nat := [0, 2, 16, 8, 4, 32]
def w47 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32]]
theorem complete47 : cert 1 a47 w47 = true := by decide +kernel
def a48 : List Nat := [0, 2, 8, 4, 16]
def w48 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete48 : cert 1 a48 w48 = true := by decide +kernel
def a49 : List Nat := [0, 2, 16, 4, 8, 32]
def w49 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32]]
theorem complete49 : cert 1 a49 w49 = true := by decide +kernel
def a50 : List Nat := [0, 2, 4, 16, 8]
def w50 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete50 : cert 1 a50 w50 = true := by decide +kernel
def a51 : List Nat := [0, 2, 4, 8, 16]
def w51 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete51 : cert 1 a51 w51 = true := by decide +kernel
def a52 : List Nat := [0, 2, 4, 8, 16]
def w52 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete52 : cert 1 a52 w52 = true := by decide +kernel
def a53 : List Nat := [0, 2, 32, 4, 16, 8]
def w53 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32]]
theorem complete53 : cert 1 a53 w53 = true := by decide +kernel
def a54 : List Nat := [0, 2, 128, 512, 32, 64, 4, 16, 256, 8]
def w54 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64], [2, 4, 8, 16, 32, 64, 128], [2, 4, 8, 16, 32, 64, 128, 256], [2, 4, 8, 16, 32, 64, 128, 256, 512]]
theorem complete54 : cert 1 a54 w54 = true := by decide +kernel
def a55 : List Nat := [0, 256, 2, 16384, 672, 8192, 4, 1024, 65536, 34824, 16, 131072, 4160]
def w55 : List Word := [[], [2], [2, 4], [2, 4, 34824], [2, 4, 34824, 16], [2, 4, 34824, 16, 672], [2, 4, 34824, 16, 672, 4160], [2, 4, 34824, 16, 672, 4160, 672], [2, 4, 34824, 16, 672, 4160, 672, 256], [2, 4, 34824, 16, 672, 4160, 672, 256, 672], [2, 4, 34824, 16, 672, 4160, 672, 256, 672, 1024], [2, 4, 34824, 16, 672, 4160, 672, 256, 672, 1024, 34824], [2, 4, 34824, 16, 672, 4160, 672, 256, 672, 1024, 34824, 4160], [2, 4, 34824, 16, 672, 4160, 672, 256, 672, 1024, 34824, 4160, 8192], [2, 4, 34824, 16, 672, 4160, 672, 256, 672, 1024, 34824, 4160, 8192, 16384], [2, 4, 34824, 16, 672, 4160, 672, 256, 672, 1024, 34824, 4160, 8192, 16384, 34824], [2, 4, 34824, 16, 672, 4160, 672, 256, 672, 1024, 34824, 4160, 8192, 16384, 34824, 65536], [2, 4, 34824, 16, 672, 4160, 672, 256, 672, 1024, 34824, 4160, 8192, 16384, 34824, 65536, 131072]]
theorem complete55 : cert 1 a55 w55 = true := by decide +kernel
def a56 : List Nat := [0, 2, 128, 4, 8, 32, 64, 16]
def w56 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64], [2, 4, 8, 16, 32, 64, 128]]
theorem complete56 : cert 1 a56 w56 = true := by decide +kernel
def a57 : List Nat := [0, 2, 32, 4, 16, 128, 8, 64]
def w57 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64], [2, 4, 8, 16, 32, 64, 128]]
theorem complete57 : cert 1 a57 w57 = true := by decide +kernel
def a58 : List Nat := [0, 2, 32, 2052, 16, 640, 8, 1024, 64, 256]
def w58 : List Word := [[], [2], [2, 2052], [2, 2052, 8], [2, 2052, 8, 16], [2, 2052, 8, 16, 32], [2, 2052, 8, 16, 32, 64], [2, 2052, 8, 16, 32, 64, 640], [2, 2052, 8, 16, 32, 64, 640, 256], [2, 2052, 8, 16, 32, 64, 640, 256, 640], [2, 2052, 8, 16, 32, 64, 640, 256, 640, 1024], [2, 2052, 8, 16, 32, 64, 640, 256, 640, 1024, 2052]]
theorem complete58 : cert 1 a58 w58 = true := by decide +kernel
def a59 : List Nat := [0, 2, 16, 4, 8]
def w59 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete59 : cert 1 a59 w59 = true := by decide +kernel
def a60 : List Nat := [0, 2, 16, 4, 8]
def w60 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete60 : cert 1 a60 w60 = true := by decide +kernel
def a61 : List Nat := [0, 2, 4, 64, 32, 16, 8]
def w61 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64]]
theorem complete61 : cert 1 a61 w61 = true := by decide +kernel
def a62 : List Nat := [0, 2, 4, 16, 8]
def w62 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete62 : cert 1 a62 w62 = true := by decide +kernel
def a63 : List Nat := [0, 2, 16, 4, 8]
def w63 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete63 : cert 1 a63 w63 = true := by decide +kernel
def a64 : List Nat := [0, 2, 16, 8, 4]
def w64 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete64 : cert 1 a64 w64 = true := by decide +kernel
def a65 : List Nat := [0, 2, 16, 8, 4]
def w65 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete65 : cert 1 a65 w65 = true := by decide +kernel
def a66 : List Nat := [0, 2, 8, 4, 16]
def w66 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete66 : cert 1 a66 w66 = true := by decide +kernel
def a67 : List Nat := [0, 2, 4, 8, 16]
def w67 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete67 : cert 1 a67 w67 = true := by decide +kernel
def a68 : List Nat := [0, 2, 512, 64, 32, 4, 8, 256, 16, 128]
def w68 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64], [2, 4, 8, 16, 32, 64, 128], [2, 4, 8, 16, 32, 64, 128, 256], [2, 4, 8, 16, 32, 64, 128, 256, 512]]
theorem complete68 : cert 1 a68 w68 = true := by decide +kernel
def a69 : List Nat := [0, 2, 64, 8, 32, 4, 128, 16]
def w69 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64], [2, 4, 8, 16, 32, 64, 128]]
theorem complete69 : cert 1 a69 w69 = true := by decide +kernel
def a70 : List Nat := [0, 2, 16, 8, 4]
def w70 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete70 : cert 1 a70 w70 = true := by decide +kernel
def a71 : List Nat := [0, 2, 16, 8, 32, 4]
def w71 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32]]
theorem complete71 : cert 1 a71 w71 = true := by decide +kernel
def a72 : List Nat := [0, 2, 16, 512, 8, 32, 128, 4, 256, 64]
def w72 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64], [2, 4, 8, 16, 32, 64, 128], [2, 4, 8, 16, 32, 64, 128, 256], [2, 4, 8, 16, 32, 64, 128, 256, 512]]
theorem complete72 : cert 1 a72 w72 = true := by decide +kernel
def a73 : List Nat := [0, 2, 16, 512, 256, 8, 64, 128, 4, 32]
def w73 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64], [2, 4, 8, 16, 32, 64, 128], [2, 4, 8, 16, 32, 64, 128, 256], [2, 4, 8, 16, 32, 64, 128, 256, 512]]
theorem complete73 : cert 1 a73 w73 = true := by decide +kernel
def a74 : List Nat := [0, 2, 8, 4, 16]
def w74 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete74 : cert 1 a74 w74 = true := by decide +kernel
def a75 : List Nat := [0, 2, 16, 4, 8]
def w75 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete75 : cert 1 a75 w75 = true := by decide +kernel
def a76 : List Nat := [0, 2, 16, 4, 8]
def w76 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete76 : cert 1 a76 w76 = true := by decide +kernel
def a77 : List Nat := [0, 2, 8, 4, 16]
def w77 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete77 : cert 1 a77 w77 = true := by decide +kernel
def a78 : List Nat := [0, 2, 8, 4, 16]
def w78 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete78 : cert 1 a78 w78 = true := by decide +kernel
def a79 : List Nat := [0, 2, 8, 4, 16]
def w79 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete79 : cert 1 a79 w79 = true := by decide +kernel
def a80 : List Nat := [0, 2, 16, 8, 4]
def w80 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete80 : cert 1 a80 w80 = true := by decide +kernel
def a81 : List Nat := [0, 2, 8, 4, 16]
def w81 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete81 : cert 1 a81 w81 = true := by decide +kernel
def a82 : List Nat := [0, 2, 144, 32, 4, 64, 8]
def w82 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 144], [2, 4, 8, 144, 32], [2, 4, 8, 144, 32, 64], [2, 4, 8, 144, 32, 64, 144]]
theorem complete82 : cert 1 a82 w82 = true := by decide +kernel
def a83 : List Nat := [0, 2, 8, 4]
def w83 : List Word := [[], [2], [2, 4], [2, 4, 8]]
theorem complete83 : cert 1 a83 w83 = true := by decide +kernel
def a84 : List Nat := [0, 2, 16, 8, 4]
def w84 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete84 : cert 1 a84 w84 = true := by decide +kernel
def a85 : List Nat := [0, 2, 16, 8, 4]
def w85 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete85 : cert 1 a85 w85 = true := by decide +kernel
def a86 : List Nat := [0, 2, 16, 8, 32, 4]
def w86 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32]]
theorem complete86 : cert 1 a86 w86 = true := by decide +kernel
def a87 : List Nat := [0, 2, 8, 16, 4]
def w87 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete87 : cert 1 a87 w87 = true := by decide +kernel
def a88 : List Nat := [0, 2, 8, 16, 4]
def w88 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete88 : cert 1 a88 w88 = true := by decide +kernel
def a89 : List Nat := [0, 2, 32, 8, 16, 4]
def w89 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32]]
theorem complete89 : cert 1 a89 w89 = true := by decide +kernel
def a90 : List Nat := [0, 2, 8, 16, 4]
def w90 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete90 : cert 1 a90 w90 = true := by decide +kernel
def a91 : List Nat := [0, 2, 8, 4, 16]
def w91 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete91 : cert 1 a91 w91 = true := by decide +kernel
def a92 : List Nat := [0, 2, 16, 8, 4]
def w92 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete92 : cert 1 a92 w92 = true := by decide +kernel
def a93 : List Nat := [0, 2, 8, 4, 16]
def w93 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete93 : cert 1 a93 w93 = true := by decide +kernel
def a94 : List Nat := [0, 2, 16, 8, 4]
def w94 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete94 : cert 1 a94 w94 = true := by decide +kernel
def a95 : List Nat := [0, 34, 64, 16, 8, 4]
def w95 : List Word := [[], [34], [34, 4], [34, 4, 8], [34, 4, 8, 16], [34, 4, 8, 16, 34], [34, 4, 8, 16, 34, 64]]
theorem complete95 : cert 1 a95 w95 = true := by decide +kernel
def a96 : List Nat := [0, 34, 16, 64, 8, 4, 128]
def w96 : List Word := [[], [34], [34, 4], [34, 4, 8], [34, 4, 8, 16], [34, 4, 8, 16, 34], [34, 4, 8, 16, 34, 64], [34, 4, 8, 16, 34, 64, 128]]
theorem complete96 : cert 1 a96 w96 = true := by decide +kernel
def a97 : List Nat := [0, 258, 1024, 32, 512, 20, 128, 2048, 64, 8]
def w97 : List Word := [[], [258], [258, 20], [258, 20, 8], [258, 20, 8, 20], [258, 20, 8, 20, 32], [258, 20, 8, 20, 32, 64], [258, 20, 8, 20, 32, 64, 128], [258, 20, 8, 20, 32, 64, 128, 258], [258, 20, 8, 20, 32, 64, 128, 258, 512], [258, 20, 8, 20, 32, 64, 128, 258, 512, 1024], [258, 20, 8, 20, 32, 64, 128, 258, 512, 1024, 2048]]
theorem complete97 : cert 1 a97 w97 = true := by decide +kernel
def a98 : List Nat := [0, 2, 16, 8, 4]
def w98 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete98 : cert 1 a98 w98 = true := by decide +kernel
def a99 : List Nat := [0, 2, 48, 8, 4]
def w99 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 48], [2, 4, 8, 48, 48]]
theorem complete99 : cert 1 a99 w99 = true := by decide +kernel
def a100 : List Nat := [0, 2, 16, 32, 1024, 256, 128, 512, 64, 4, 8]
def w100 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16], [2, 4, 8, 16, 32], [2, 4, 8, 16, 32, 64], [2, 4, 8, 16, 32, 64, 128], [2, 4, 8, 16, 32, 64, 128, 256], [2, 4, 8, 16, 32, 64, 128, 256, 512], [2, 4, 8, 16, 32, 64, 128, 256, 512, 1024]]
theorem complete100 : cert 1 a100 w100 = true := by decide +kernel
def a101 : List Nat := [0, 2, 8, 16, 4]
def w101 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete101 : cert 1 a101 w101 = true := by decide +kernel
def a102 : List Nat := [0, 2, 8, 16, 4]
def w102 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete102 : cert 1 a102 w102 = true := by decide +kernel
def a103 : List Nat := [0, 2, 136, 64, 16, 32, 4, 256]
def w103 : List Word := [[], [2], [2, 4], [2, 4, 136], [2, 4, 136, 16], [2, 4, 136, 16, 32], [2, 4, 136, 16, 32, 64], [2, 4, 136, 16, 32, 64, 136], [2, 4, 136, 16, 32, 64, 136, 256]]
theorem complete103 : cert 1 a103 w103 = true := by decide +kernel
def a104 : List Nat := [0, 2, 8, 16, 4]
def w104 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete104 : cert 1 a104 w104 = true := by decide +kernel
def a105 : List Nat := [0, 2, 16, 8, 4]
def w105 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete105 : cert 1 a105 w105 = true := by decide +kernel
def a106 : List Nat := [0, 2, 16, 8, 4]
def w106 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete106 : cert 1 a106 w106 = true := by decide +kernel
def a107 : List Nat := [0, 546, 4096, 128, 1024, 16, 8, 256, 64, 4, 2048]
def w107 : List Word := [[], [546], [546, 4], [546, 4, 8], [546, 4, 8, 16], [546, 4, 8, 16, 546], [546, 4, 8, 16, 546, 64], [546, 4, 8, 16, 546, 64, 128], [546, 4, 8, 16, 546, 64, 128, 256], [546, 4, 8, 16, 546, 64, 128, 256, 546], [546, 4, 8, 16, 546, 64, 128, 256, 546, 1024], [546, 4, 8, 16, 546, 64, 128, 256, 546, 1024, 2048], [546, 4, 8, 16, 546, 64, 128, 256, 546, 1024, 2048, 4096]]
theorem complete107 : cert 1 a107 w107 = true := by decide +kernel
def a108 : List Nat := [0, 34, 128, 16, 8, 64, 4, 256]
def w108 : List Word := [[], [34], [34, 4], [34, 4, 8], [34, 4, 8, 16], [34, 4, 8, 16, 34], [34, 4, 8, 16, 34, 64], [34, 4, 8, 16, 34, 64, 128], [34, 4, 8, 16, 34, 64, 128, 256]]
theorem complete108 : cert 1 a108 w108 = true := by decide +kernel
def a109 : List Nat := [0, 2, 16, 8, 4]
def w109 : List Word := [[], [2], [2, 4], [2, 4, 8], [2, 4, 8, 16]]
theorem complete109 : cert 1 a109 w109 = true := by decide +kernel
def a110 : List Nat := [0, 1024, 2, 5, 512, 16, 32, 8, 128, 256, 2048, 64, 8192, 4096]
def w110 : List Word := [[], [0], [5], [5, 2], [5, 2, 5], [5, 2, 5, 8], [5, 2, 5, 8, 16], [5, 2, 5, 8, 16, 32], [5, 2, 5, 8, 16, 32, 64], [5, 2, 5, 8, 16, 32, 64, 128], [5, 2, 5, 8, 16, 32, 64, 128, 256], [5, 2, 5, 8, 16, 32, 64, 128, 256, 512], [5, 2, 5, 8, 16, 32, 64, 128, 256, 512, 1024], [5, 2, 5, 8, 16, 32, 64, 128, 256, 512, 1024, 2048], [5, 2, 5, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096], [5, 2, 5, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192]]
theorem complete110 : cert 16384 a110 w110 = true := by decide +kernel
def a111 : List Nat := [0, 512, 2, 1, 256, 16, 64, 12, 128, 1024, 32, 4096, 2048]
def w111 : List Word := [[], [0], [1], [1, 2], [1, 2, 12], [1, 2, 12, 12], [1, 2, 12, 12, 16], [1, 2, 12, 12, 16, 32], [1, 2, 12, 12, 16, 32, 64], [1, 2, 12, 12, 16, 32, 64, 128], [1, 2, 12, 12, 16, 32, 64, 128, 256], [1, 2, 12, 12, 16, 32, 64, 128, 256, 512], [1, 2, 12, 12, 16, 32, 64, 128, 256, 512, 1024], [1, 2, 12, 12, 16, 32, 64, 128, 256, 512, 1024, 2048], [1, 2, 12, 12, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096]]
theorem complete111 : cert 8192 a111 w111 = true := by decide +kernel
