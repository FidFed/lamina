# Lamina · Optional structure warning

A large orientation score can occur on a cube of random noise. This advisory asks a separate question. Do the CT gradients have one clear dominant axis? Display **“No clear dominant direction. Check that the crop contains distinguishable papyrus layers.”** when `low_structure` is true. Directional noise and imaging artefacts can escape this warning. Never use the absence of a warning to confirm papyrus, a correct direction or a readable layer.

## Integration

Include [structure.js](structure.js) as a classic script in the worker. After the regular estimator succeeds and before transferring its input buffer, run the following lines. Both functions receive a `Uint8Array` of 128³ voxels, ZYX with X fastest. Neither function needs filenames or labels.

~~~js
const prediction = evaluate(cube);
const structure = globalThis.laminaStructure(cube);
postMessage({ prediction, structure, cube }, [cube.buffer]);
~~~

Keep `structure` separate from `prediction`. The latter retains its original direction, score and warnings. Neither the existing WebAssembly binary nor its wrapper has changed. A caller that transfers a subarray should first isolate the 2,097,152 input bytes if the underlying buffer includes other material.

The routine computes the six distinct entries of the initial structure tensor in Lamina. It uses the even coordinates from 4 through 122 on each axis after separable smoothing and computes eigenvalues by Jacobi rotations. Its scratch arrays use 138,720 bytes. A low gap means that two or more directions compete, or the tensor has no energy. The output is a plain object.

| Field | Meaning |
| --- | --- |
| `gap` | Largest eigenvalue minus second largest, divided by the trace. Zero for zero trace. Range 0 to 1. |
| `low_structure` | True when `gap < 0.10`. Recommended as an inspection prompt only. |

The threshold was chosen using synthetic tests. The [local plan](PLAN.md) fixes the rule and describes the evaluation. The initial 75 cubes had been examined previously for orientation performance. No real data were used to set this threshold.

## Measurements

| Anonymous cubes | Count | Structure warnings | Existing weak scores | New warnings with score above or at 0.003 in magnitude | Lowest gap | Median gap | Median extra time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Confirmation | 75 | 0 | 10 | 0 | 0.24742 | 0.49185 | 4.89 ms |
| Additional | 43 | 1 | 11 | 1 | 0.02755 | 0.51991 | 4.87 ms |
| Combined | 118 | 1 | 21 | 1 | 0.02755 | 0.50206 | 4.88 ms |

The [aggregate report](verified.json) uses Node.js 26.5.0 on Windows x64. Each extra time is the median of five calls. The pooled 95th percentile of those medians was 5.26 ms. The median original computation took 106.06 ms, making the advisory about 4.6% extra on this machine. A cold call on a synthetic cube took 14.98 ms. The [independent NumPy check](crosscheck.json) using the original tensor routine returned the same warning counts, and differences in the five summary statistics were below 10⁻¹⁵. No reference labels were read. These results count warnings and computational costs only.

### Synthetic behaviour

For the specific NumPy example `default_rng(42).integers(0, 256, (128,)*3, dtype=np.uint8)`, the original score is +0.00356757. The gap is 0.00037330 and the advisory triggers. Among [112 synthetic isotropic noise controls](synthetic.json), including correlated fields, all 112 triggered. This includes all 29 that met the original score threshold. The 112 controls were part of threshold selection. In a [separate set of 64 random cubes](independent-noise.json) generated after freezing the rule with a different generator, all 64 triggered, including the 15 meeting the original score threshold.

The [three web examples](phantoms.json) produced gaps of 0.27248, 0.27255 and 0.94045. The fibreless example has a clear gradient axis and a weak score for ordering, which illustrates why the two warnings are distinct.

[Stress tests](stress.json) show important limits. Severe isotropic smoothing at a Gaussian scale of 12 voxels escaped the warning in 2 of 12 cases. Anisotropic noise can produce one strong gradient direction. Across 24 random fields smoothed more in Z and Y than X, none triggered the structure warning and 8 passed both original checks. A step edge or a ramp can also have a gap of one. Conversely, competing layers, curvature and low contrast can reduce the gap even on a useful sample.

## Reproduce locally

Run from this directory. The first command requires only Node.js. The second additionally uses the sibling `webcpu` folder. Each optional output path must be new.

~~~sh
node test.cjs
node test.cjs independent-replica.json
~~~

For the calibration and stress tests use Python, NumPy and Node.js. The scripts compute the separate NumPy reference on each synthetic input. The original measurements used NumPy 2.3.5.

~~~sh
python -B synthetic.py synthetic-replica.json
python -B stress.py stress-replica.json
~~~

The following internal checks also require the original unlabelled NPY collections under `../conferma/anonimi` and `../esterni/anonimi`. The second compares the original `../evidence/entry/local_order.py` tensor against the saved `verified.json`. All results are aggregated. No scans accompany this script.

~~~sh
node verify.cjs verification-replica.json
python -B crosscheck.py crosscheck-replica.json
~~~
