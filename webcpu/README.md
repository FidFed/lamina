# Lamina · Local WebAssembly estimator

The browser library runs the original curved C++ estimator on one raw CT block. Its only inputs are unsigned 8-bit intensities. It returns an estimated direction and two warnings. It does not read ink, locate surfaces or validate the identity of a scan.

## Call from a classic script or worker

Load `lamina.js` as a classic script. Supply the trusted bytes of the accompanying `lamina.wasm` as a `Uint8Array` or `ArrayBuffer`. No modules, installation, network access or filesystem access are needed by the library. It has no WebAssembly imports. Browser policy must permit WebAssembly compilation.

~~~js
// Inside an async function, with the binary and the raw voxels already in memory.
const evaluate = await globalThis.createLamina(wasmBytes);
const result = evaluate(cube);
const { normal_zyx, score, ambiguous, near_vertical_axis } = result;
~~~

Instantiate once and reuse the synchronous function. A dedicated worker keeps a page responsive during computation. Each instance has its own 10,223,616-byte linear memory. It processes one input at a time. The wrapper copies the input and clears its private input, result and scratch region after every call, including an error. It leaves caller-owned data untouched. This does not guarantee erasure of browser or system memory.

The cube must be a `Uint8Array` of exactly 2,097,152 elements. Index a voxel by `(z * 128 + y) * 128 + x`. Remove file headers before calling. For full-range unsigned 16-bit CT, divide each voxel by 257 and round before conversion to bytes. Preserve intensity polarity, use isotropic voxels and align Z with the scroll axis. Wrong types raise `TypeError`. Incorrect length and uniform blocks raise `RangeError`.

| Field | Interpretation |
| --- | --- |
| `normal_zyx` | Three signed numbers forming a unit vector toward the predicted increasing stack index in Z, Y, X order. |
| `score` | Signed fibre statistic relative to a local eigenvector. Compare the returned normals across blocks. A score is not a probability. |
| `ambiguous` | True when the absolute score is below 0.003. Withhold a direction when true. |
| `near_vertical_axis` | True when the absolute Z component of the returned unit vector exceeds 0.90. Review the axial assumption separately. |

A large score can still yield a wrong direction. The convention describes increasing stack order. It does not establish physical recto. The two warnings are separate. The library uses the original one-scale result. It contains no experimental two-scale veto. Close to a decision boundary, rounding or a poorly determined eigenvector can change a sign or flag. The NumPy axis test uses the pre-normalisation float component. This wrapper uses the normalised C++ result.

## Rebuild

Only developers rebuilding the binary need Python 3 and a local Zig 0.15.2 compiler. From this folder, run the following command. The script looks for the original `curved.hpp` and `rigid.hpp` here, in `../fast` or in `../bend`. Use `--headers` to point to a different directory and `--zig` to specify the compiler executable. Use `--output` to save a separate copy.

~~~sh
python build.py --output replica.wasm
~~~

`bridge.cpp` uses the unmodified C++17 curvature implementation. The two small headers in `freestanding` supply declarations and compiler intrinsics. The scratch allocator is specialised for the estimator's single Work object. Zig links its local math routines into the binary. Distribute [the runtime notices](NOTICE.txt) with the binary. The generated `.build` cache is disposable.

The Windows x64 build produced 22,956 bytes. Independent invocations on this machine produced the same binary. SHA-256 digests are shown below.

| File | SHA-256 |
| --- | --- |
| curved.hpp | 849e4d52fea70dd34322c45b9d07cde8ec3678244b4077fd546a855e27907379 |
| rigid.hpp | c04fb5490349111e763356dde3445a435fe2355da72cb580c5a878b174556d97 |
| lamina.wasm | 27bf2315010adce271b6c89bdb4568b0dc7b80b1cc3fb195e39cda1d96281fd2 |
| lamina.js | 343fb07dc370f7cf09d9812313dfc64ed289808954d2c4590a9fefdb81db7f99 |

## Offline checks

From this directory, the first command needs Node.js only. The optional second command compares the synthetic blocks with the NumPy reference. Supply a Python executable with NumPy and `local_order.py` in the parent folder or `../entry`. Add `--native` followed by the path to the native curved command-line executable to compare each computed vector and score.

~~~sh
node test.cjs
node test.cjs --python python --out synthetic-results.json
~~~

Only the internal reproduction command below requires the original 75 anonymised CT cubes under `../conferma/anonimi` and the frozen predictions under `../evidence/riprovare/predictions.json`. These data are separate from the software. The loader checks the prediction digest, the NumPy v1 header and every raw cube digest. It compares with the original Python flag `base_ambiguous`. No reference labels enter the test.

~~~sh
node test.cjs --real --python python --out comparison.json
~~~

[First run](check.json) and [native comparison](native-check.json) were recorded with Node.js 26.5.0 on Windows x64. All 75 real vectors pointed in the same direction as their NumPy equivalents. All 75 low-signal flags and all 75 axis warnings matched. Ten inputs had weak signal. Maximum absolute score difference was below 1.93 × 10⁻⁸ and maximum angular difference was below 10⁻¹³ degrees. The eight synthetic signals also agreed on sign and both warnings. The largest synthetic score difference was below 4.15 × 10⁻⁸. All 12 malformed or uniform test inputs were rejected. Repeated calls and offset views returned the same results.

On a second run with the native executable, all 83 scores, vector components and weak-signal flags matched C++ exactly on this system. Median synchronous evaluation times for the 75 real cubes after warm-up were 96.73 and 100.42 ms. Timings include copying the input and clearing the workspace. They exclude loading, hashing and other implementations. These tests check numerical portability. Agreement with the original algorithm gives no independent evidence of accuracy against stack labels.
