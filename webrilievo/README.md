# Lamina for a worker, with the experimental edge vote

This local build keeps the original orientation and adds a second estimate
from the same CT cube. Pass the matching JavaScript and WebAssembly together.
The library has no network code and the binary has no host imports.

## Calling the library

Load `lamina.js` as a classic script in a dedicated worker. Give it the
trusted bytes of `lamina.wasm` as a `Uint8Array` or `ArrayBuffer`.

~~~js
const ready = createLamina(wasmBytes);
onmessage = async ({ data }) => {
  const evaluate = await ready;
  const prediction = evaluate(data.cube);
  postMessage({ task: data.task, prediction });
};
~~~

The existing Lamina viewer worker already forwards `prediction` intact,
including `prediction.edge`. No second estimator or extra input is needed.
When building that viewer, point its CPU source directory at this directory,
use the new pinned binary digest and keep the existing third-party notice
step. This change alone preserves what an old UI displays. Exposing the
second vote in the UI or JSON export requires reading the nested object.
The demo sources have been left untouched.

Each synchronous call takes a `Uint8Array` with exactly 2,097,152 elements.
The order is Z,Y,X with X fastest, 128 samples on each side. Strip any file
header first. Convert full-range uint16 data by rounding each intensity
divided by 257. Use isotropic voxels, preserve intensity polarity and align
Z to the scroll axis. Wrong types raise `TypeError`, malformed lengths or
constant cubes raise `RangeError`. Each instance works serially and has its
own 10,223,616-byte linear memory. The wrapper clears the private input,
result and scratch region even after an estimation error. It leaves caller
memory unchanged. Neither the browser nor the operating system promises
secure erasure.

| Output | Meaning |
|---|---|
| `normal_zyx`, `score`, `ambiguous`, `near_vertical_axis` | Original one-scale result. Its low-signal cut remains 0.003. |
| `edge.normal_zyx` | Unit vector in Z,Y,X towards estimated increasing stack index. |
| `edge.score` | Signed vote in the same canonical frame as the original. |
| `edge.density` | The original score, reused exactly. |
| `edge.edge_1`, `edge.edge_2`, `edge.curvature` | Two directional first-derivative votes and one second-derivative vote. |
| `edge.confidence`, `edge.abstain` | Absolute score and a strict test against 0.001. The margin is not a probability. |
| `edge.near_vertical_axis` | Absolute Z component of the original floating-point frame exceeds 0.90. This warning is separate from abstention. |

Withhold the corresponding direction when `ambiguous` or `edge.abstain`
is true. The old axis warning continues to use the normalised vector. The
new one follows the Python reference and uses the frame before normalisation.
Near a threshold or for an ill-conditioned frame, rounding can affect a
decision. A direction can be wrong even at a large margin. No claim about
physical recto, ink detection or material identification follows.

## Computation

The two estimators share the tensor, frame, regularised surface, resampled
view, mean and standard deviation. The original C++ statistic is evaluated
first. Local copies of `rigid.hpp` and `curved.hpp` expose the normalisation
parameters and invoke `edge.hpp` before releasing the view. The extra pass
normalises only the interior and stencil halo in the existing buffer,
skipping unused odd/odd sites. It accumulates 96 × 36 × 36 samples with
float32 stencil arithmetic and float64 sums. The two directions can differ
only in sign. The combined score is

~~~text
(density + edge_1 + edge_2 + 0.25 * curvature) / 3.25
~~~

The first five exported doubles retain the legacy layout. The paired
JavaScript checks for 15 doubles to reject an accidental old binary.

## Rebuild and verify

Run these commands from this directory. Rebuilding requires Python 3 and
local Zig 0.15.2. The compiler cache in `.build` is disposable and should
be omitted from distributions. Node.js is sufficient for the eight
standalone synthetic probes and the malformed input checks.

~~~sh
python build.py --zig /path/to/zig --output replica.wasm
node test.cjs
~~~

The optional comparison command uses NumPy and the pinned local Python
references, the original browser binary and JS, three viewer phantoms and
the two approved collections of anonymised arrays. It requires the project
directory layout. Reconstruct the two original anonymised sets under evidence/conferma and evidence/esterni before adding --real. Choose a new output file.

~~~sh
node --v8-pool-size=1 test.cjs --legacy --worker --python python --real --out comparison.json
~~~

The worker test executes the viewer's original worker template with a Node
message-port shim. It checks structured output, transfer of the cube and
exact equality to direct library calls. This tests the worker code in Node,
without launching a browser. The comparison reads each real cube after
checking the manifest and voxel digest. Only bytes enter the two algorithms.
No reference stack labels are used. The output holds aggregate comparisons,
no voxel data or per-cube predictions. It measures numerical reproduction.
These collections were previously used for development and cannot establish
independent accuracy.

## Recorded comparison

[check.json](check.json) records the local Windows x64 run with Node 26.5.0
and NumPy 2.3.5. All 129 cubes passed. The four original fields matched the
previous WebAssembly implementation exactly. Every new normal, abstention
and axis warning matched Python. The maximum absolute errors below concern
the new signed score. No stack labels were consulted.

| Inputs | Cubes | Old low signal | Edge abstentions | Maximum score error |
|---|---:|---:|---:|---:|
| Analytical probes and noise | 8 | 2 | 1 | 5.38 × 10⁻⁸ |
| Viewer phantoms through the worker | 3 | 1 | 1 | 1.08 × 10⁻⁸ |
| Confirmation collection | 75 | 10 | 9 | 1.91 × 10⁻⁸ |
| External development collection | 43 | 11 | 2 | 1.30 × 10⁻⁸ |

Across the 118 CT cubes, the maximum absolute difference in any individual
score term was below 4.51 × 10⁻⁸. The original and edge signs differed in
15 cases, including low-signal estimates. A reduction in abstentions does
not demonstrate an improvement in accuracy. The test rejected 12 malformed
or constant inputs, checked nonzero offsets and repeatability across
instances, and rejected the previous binary paired with the new interface.
Two builds with Zig 0.15.2 on this machine produced the same 24,396 bytes.

The WebAssembly runtime notices in [NOTICE.txt](NOTICE.txt) are unchanged.
Keep them with the binary. No licence for the new project code is granted here.

| File | SHA-256 |
|---|---|
| lamina.wasm | d9a6e3ff10152eff074cd8341280b5292f7b6876d8025b612d338ec2245a7bd6 |
| lamina.js | 7acb6dcbaa74f7d47bbfd869d822a8b32b353e009e045302e66e042382b3d0f9 |
| edge_order.py, reference | 67a63a0fd9cf2a99c5a4069f72623117d7f980533c5d8da154bece8567035cfb |
| local_order.py, reference | f4c2af7dc4ddf98bcac4cc043b5592c06ec1c17734a77083461ad8e7311e0987 |
| Original curved.hpp before local changes | 849e4d52fea70dd34322c45b9d07cde8ec3678244b4077fd546a855e27907379 |
| Original rigid.hpp before local changes | c04fb5490349111e763356dde3445a435fe2355da72cb580c5a878b174556d97 |
