# Orient a native sheet normal from CT texture

`recto_adapter.py` takes the unsigned local axis returned by [vc_reader.sheet_normal](https://github.com/ScrollPrize/villa/blob/9adb258d71716921549a73e20a0c6a15cc195cf9/vc_reader/src/vc_reader/sheet_normal.py) and a signed direction estimated by Lamina on the same crop. It preserves the native axis and eigengap. It chooses one of the two signs or returns an explicit abstention. The adapter depends only on NumPy.

The positive stack direction is the predicted inward direction, towards the recto in the reference layer stacks. This is a local hypothesis. It does not locate a particular sheet or establish which surface contains ink. Folds, near-vertical normals and mixed orientations within one cube can make the hypothesis unreliable. Two locally aligned axes can still agree on the wrong physical side.

**Use a separate sheet-presence check.** These guards can accept pure noise. For example, the synthetic cube `np.random.default_rng(42).integers(256, size=(128,)*3, dtype=np.uint8)` at ZYX origin `[5, 9, 10]` passed in our CPU comparison, with a texture score of 0.00357, absolute cosine 0.750 and native gap 0.0407. An accepted orientation is meaningful only where the input actually contains a locally coherent sheet.

## One observation

~~~python
import numpy as np
from recto_adapter import orient_sheet_normals

native = np.array([0.6, -0.8, 0., 0.41], dtype=np.float32)  # XYZ, gap
curved = dict(normal_zyx=[0., 0.8, -0.6], score=-0.018, ambiguous=False)
r = orient_sheet_normals(native, curved["normal_zyx"], curved["score"],
                         ambiguous=curved["ambiguous"])
assert r.accepted and r.sign == -1
np.testing.assert_array_equal(r.outward_xyz_gap, native)
np.testing.assert_array_equal(r.inward_xyz_gap[:3], -native[:3])
assert r.inward_xyz_gap[3] == native[3]
~~~

For these inputs the score is negative and the Lamina vector already points towards the predicted recto. Applying the score sign again would undo the prediction. The adapter uses the absolute score only to decide whether to abstain. It converts the vector from ZYX to XYZ once and multiplies the native XYZ components by the sign of the normalized dot product.

| Input | One sample | Batch |
|---|---|---|
| Native XYZ plus relative principal eigengap | `(4,)` | `(B,4)` |
| Lamina signed normal in ZYX order | `(3,)` | `(B,3)` |
| Texture score | scalar | `(B,)` |
| Optional ambiguity flag | boolean | `(B,)` booleans |

Inputs must be paired at the same sample locations. The adapter never broadcasts a single decision across a batch. It leaves the inputs untouched.

| Output | Meaning |
|---|---|
| `unoriented_xyz_gap` | Independent copy of the input axis and gap, including rejected rows |
| `accepted`, `status` | Boolean decision and its reason, per row |
| `sign` | Native XYZ multiplier for inward, either +1 or −1. Zero means abstention |
| `inward_xyz_gap`, also `recto_xyz_gap` | Positive stack direction in native XYZ+gap layout |
| `outward_xyz_gap` | Opposite direction with the same gap |
| `cosine` | Dot product before sign transfer, normalized. NaN for invalid inputs |
| `normal_convention` | `"inward"` for the default signed view |

**Use only rows with `accepted == True`.** Both signed outputs are all zero on abstention. The original axis is available separately for sign-invariant consumers. The status has the following precedence.

| Status | Trigger |
|---|---|
| `invalid_axis` | Native XYZ length outside 1 ± 0.001, missing signal, or gap outside (0.000001, 1.00001] |
| `invalid_side` | Lamina direction length outside 1 ± 0.001, or nonfinite score |
| `weak_signal` | Explicit ambiguity, zero score or magnitude below `min_strength` (default 0.003) |
| `axis_disagreement` | Orthogonal axes or absolute cosine below `min_abs_dot` (default 0.5) |
| `ok` | Accepted orientation |

The alignment threshold is a geometric guard chosen for this adapter. It rejects axes more than 60° apart after their best sign alignment. Neither the score nor the cosine is a calibrated probability. The gap belongs to the native estimator and measures axis separation, not the reliability of its sign.

## Batch use with an existing Villa installation

Prepare aligned 128³ uint8 crops, each with its true **integer voxel origin** in ZYX order, at the same level used to read the crop. Lamina is intended for approximately isotropic 8–10 µm data. This example starts with an array `cubes` shaped `(B,128,128,128)`, an integer array `origins_zyx` shaped `(B,3)` and the matching list `curved` of Lamina output dictionaries. For the compact NumPy estimator use `local_order.estimate(cube)` for each crop.

~~~python
from vc_reader.sheet_normal import sheet_normals
from recto_adapter import sheet_normal_inputs, orient_sheet_normals

patches, offsets = sheet_normal_inputs(cubes, origins_zyx)
native = sheet_normals(patches, offsets_xyz=offsets)
result = orient_sheet_normals(
    native, [v["normal_zyx"] for v in curved], [v["score"] for v in curved],
    ambiguous=[v["ambiguous"] for v in curved])
indices = result.accepted.nonzero()[0]
directions_xyz = result.inward_xyz_gap[indices, :3]
~~~

Use small batches to bound memory. The native [sampling recipe](https://github.com/ScrollPrize/villa/blob/9adb258d71716921549a73e20a0c6a15cc195cf9/vc_reader/src/cpp/sheet_normal/normal.hpp#L22-L47) anchors each 109³ context on a global three-voxel lattice. A query at `origin + 63.5` starts locally at `9 - origin % 3` along each array axis. The XYZ offsets from the lattice are `(origin_zyx % 3 + 0.5)[::-1]`. Using a fixed centred slice for all crops changes the input to the native estimator. No padding or rescaling is performed.

Keep the signed array and validity mask together. The upstream [fiber solution convention](https://github.com/ScrollPrize/villa/blob/9adb258d71716921549a73e20a0c6a15cc195cf9/vesuvius/src/vesuvius/neural_tracing/fiber_trace_3d/fiber_normal_convention.py) is inward. Historical solutions can be outward. A [fiber sign solve](https://github.com/ScrollPrize/villa/blob/9adb258d71716921549a73e20a0c6a15cc195cf9/vesuvius/src/vesuvius/neural_tracing/fiber_trace_3d/fiber_normal_sign.py) also needs a graph, identifiers and prior metadata. These per-query vectors are not a complete solver input. [Packed normal interpolation](https://github.com/ScrollPrize/villa/blob/9adb258d71716921549a73e20a0c6a15cc195cf9/volume-cartographer/docs/packed-normal-inputs.md) is sign-invariant and will discard the side information.

## Reproduce the native comparison without building all of Villa

The optional `villa_probe.cpp` uses the real upstream CPU implementation, recipe `ct-anisotropic-1-24-4-grid3-r48-v4`. Its standard input is exactly one 128³ unsigned byte array in C-order ZYX. Its three arguments are the crop's integer origin Z, Y, X. It only uses the origin for the native sampling lattice. It prints one JSON object with `normal_xyz_gap`, `local_start_zyx`, `offsets_xyz` and `recipe`. The two upstream headers are used without edits.

Point `VILLA` to an existing checkout of [ScrollPrize/villa at 9adb258d71716921549a73e20a0c6a15cc195cf9](https://github.com/ScrollPrize/villa/tree/9adb258d71716921549a73e20a0c6a15cc195cf9). Only [normal.hpp](https://github.com/ScrollPrize/villa/blob/9adb258d71716921549a73e20a0c6a15cc195cf9/vc_reader/src/cpp/sheet_normal/normal.hpp), [symmetric_eigen.hpp](https://github.com/ScrollPrize/villa/blob/9adb258d71716921549a73e20a0c6a15cc195cf9/vc_reader/src/cpp/symmetric_eigen.hpp) and the [upstream MIT notice](https://github.com/ScrollPrize/villa/blob/9adb258d71716921549a73e20a0c6a15cc195cf9/LICENSE) are needed in their original relative locations. Keep the upstream copyright and permission notice with copies or substantial portions of the upstream software. No data or model weights are required for these tests.

~~~sh
python -m unittest -v test_recto_adapter
python verify_villa.py "$VILLA"
c++ -O2 -std=c++20 -ffp-contract=off -I"$VILLA/vc_reader/src/cpp" villa_probe.cpp -o villa_probe
VILLA_PROBE="$PWD/villa_probe" python -m unittest -v test_recto_adapter
~~~

The first run skips only the optional binary check. The second includes a uniform crop and three synthetic step edges. The tests also check all 27 possible lattice residues, sign reversal, unchanged gap, invalid inputs and non-mutating behavior. The verifier checks the three upstream files against recorded SHA-256 digests offline.

~~~python
import json
import subprocess
import numpy as np
from recto_adapter import orient_sheet_normals

def compare_one(cube, origin_zyx, lamina_exe, villa_exe):
    if cube.shape != (128,)*3 or cube.dtype != np.uint8:
        raise ValueError("use one 128³ uint8 CT crop")
    data = np.ascontiguousarray(cube).tobytes()
    def run(cmd):
        return json.loads(subprocess.run(cmd, input=data, capture_output=True,
                                         check=True, timeout=30).stdout)
    side = run([lamina_exe])
    probe = run([villa_exe, *map(str, origin_zyx)])
    native = np.array(probe["normal_xyz_gap"], dtype=np.float32)
    return orient_sheet_normals(native, side["normal_zyx"], side["score"],
                                ambiguous=side["ambiguous"])
~~~

For real-data evaluation report acceptance and abstention counts before accuracy. Compare native numerical sign, radial orientation if available, and the texture sign on identical accepted rows. For an independent reference in ZYX order, reverse it to XYZ first. Use the same signed dot product metric for all methods. Keep radial proxies separate from direct stack references. An arbitrary eigensolver sign serves only as a control. The native estimator promises an unsigned axis.
