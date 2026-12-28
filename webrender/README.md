# Lamina for a local CT patch

The renderer accepts one cropped scan and the x, y and z planes of a
rectangular tifxyz patch in the same local voxel coordinates. It samples
nine locations with the experimental edge estimator. When votes agree and
the inspected cubes cover every sample, it produces 17 unsigned TIFF images.
All data stays in memory. There is no file chooser, archive writer or network
access in the two browser scripts.

## Worker integration

Insert the matching `lamina.js`, `render.js` and optionally `phantom.js`
as classic scripts in a dedicated worker. Use trusted bytes of the paired
`lamina.wasm`. The library needs WebAssembly compilation and Web Crypto
SHA-256 in a secure context. The caller is responsible for a suitable CSP,
the worker lifecycle and file selection. No dynamic JavaScript evaluation
or remote import is needed.

~~~js
const ready = createLamina(wasmBytes);
onmessage = async ({ data }) => {
  const { task } = data;
  try {
    const input = data.demo ? laminaPhantom(data.demo) : data.input;
    const evaluate = await ready;
    const out = await LaminaRender.render(input, evaluate, progress => {
      postMessage({ task, progress });
    });
    const transfer = out.layers
      ? [...out.layers, ...out.tiffs].map(a => a.buffer) : [];
    postMessage({ task, ...out }, transfer);
  } catch (error) {
    postMessage({ task, error: error.code || "engine" });
  }
};
~~~

Process one task at a time to bound memory. Reject excessive file sizes
**before** calling `file.arrayBuffer()`. Accept exactly one file per required
axis from one selected mesh folder. Ignore unrelated files. Do not silently
choose between duplicate coordinate planes.

| API | Behaviour |
|---|---|
| `LaminaRender.inspect(input)` | Synchronously validates the array, coordinate files, spacing and output size. Returns `{shape,dtype,vertices,pitch,width,height,um}`. Further coherence and coverage checks run during rendering. |
| `await LaminaRender.render(input, evaluate, onProgress)` | Returns `{info,report,layers,tiffs}`. The optional callback receives `{stage,done,total}` after each of nine votes and each completed layer. Stage is `vote` or `layer`. |
| `LaminaRender.writeTiff(layer,width,height)` | Encodes one row-major Uint8Array or Uint16Array in the same grayscale TIFF layout as the reference Pillow exporter. |
| `LaminaRender.limits` | Read-only limits on bytes, voxels and rendered dimensions. |
| `laminaPhantom(mode,options)` | Makes an example input entirely from deterministic synthetic signals. Available in `phantom.js`. |

Pass `input = {scan,x,y,z,meta,um,pitch}`. Each file is a Uint8Array
containing the entire file including its header. Array views with nonzero
offsets are accepted. SharedArrayBuffer is excluded. The renderer snapshots
each unique vote crop at its original precision before the first callback or
await. It never writes to the input. Raw scanned voxels are not included in
the output.

* `scan` must be a C-order 3D NumPy array in Z,Y,X order, X fastest. NPY
  1.0, 2.0 and 3.0 with the three standard header fields are accepted.
  Supply unsigned 8-bit or explicitly little- or big-endian unsigned
  16-bit integers. Headers are limited to 65,536 bytes. Each axis must
  have at least 128 samples. The maximum is 67,108,864 voxels and
  134,283,276 total bytes. No object data, pickle, Fortran order, NPZ,
  signed integers, additional axes or trailing bytes.
* `x,y,z` must be three equal-sized single-channel grayscale float32 TIFF
  images. Each may occupy up to 2,097,152 bytes. Classic TIFF in either
  byte order, one or several uncompressed strips, top-left orientation,
  and BlackIsZero are supported. No tiled storage, BigTIFF, predictors,
  compression, multiple pages, colour channels or subimages. Each
  coordinate is a finite voxel index between zero and the last voxel of
  its axis, inclusive. Supply a complete cropped grid with no holes.
  The first coordinate image holds X even though the scan starts with Z.
* `um` is the isotropic scan spacing in micrometres, from 7.5 through
  10.5. Keep Z aligned to the scroll axis. Coordinates are already local
  and no global translation, level resampling or rotation is inferred.
* `pitch` is an integer from 1 through 128, in pixels per cell. If omitted,
  supply `meta` as a UTF-8 JSON file of up to 65,536 bytes with a two-element
  `scale` array. The two positive scales must agree to 10⁻⁷ and be reciprocal
  to an integer pitch within the reference tolerance. For example,
  `{"scale":[0.05,0.05]}` gives 20 pixels per cell. Explicit pitch overrides
  scale. Output width and height are limited separately to 512 pixels.

The error codes are `scan`, `npy`, `tiff`, `meta`, `pitch`, `spacing`,
`size`, `geometry`, `coverage`, `engine` and `crypto`. A malformed input,
an incoherent surface or insufficient interpolation coverage rejects the
promise. A vote abstention resolves it normally with both image arrays null.

## Result and limitations

Each vote uses the centre of one cell at quarter, half or three-quarter
indices on each grid axis. Invalid, out-of-bounds, duplicate and uniform
crops are excluded. The predictor receives an unsigned 128³ cube. For
16-bit data the conversion rounds intensity divided by 257. A vote needs
an absolute edge score of at least 0.001 and an absolute normal cosine
of at least 0.5. Near-vertical-axis warnings remain separate from voting.
The decision requires five valid votes and 80% agreement among valid votes.

The report includes the nine sample records, exclusion reasons, digests,
counts and `decision` of `keep`, `reverse` or `abstain`. It follows
`orient_mesh.py --edge` and `render_patch.py --edge` at level zero.
An output stack contains 17 separate typed arrays in `layers` and the
corresponding 17 complete byte streams in `tiffs`. Assign filenames
`00.tif` through `16.tif` and save the serialised report as `order.json`.
Each hash in `report.tiff_sha256` covers the complete TIFF file. The middle
surface is layer 08. Sampling uses bilinear cell geometry, a column-cross-row
normal in XYZ, trilinear intensities and nearest-even rounding. The eight
interpolation neighbours must fit within a single inspected cube. Rendering
preserves the input bit depth, including low bits of unsigned 16-bit voxels.

The reported side is a suggestion about increasing stack order. Prefer an
existing verified registration. A confident estimate may still be wrong.
Adjacent vote crops can overlap substantially. A count of agreeing votes is
not a probability or a set of independent replications.

## Examples and checks

`laminaPhantom("demo")` produces an inclined five-by-five-cell surface,
with a deterministic density wave, changing fibre texture and noise.
`laminaPhantom("flip")` preserves the scan and reverses the order of mesh
columns. `laminaPhantom("weak")` has depth contrast and no transverse texture.
The default examples give nine keep votes, nine reverse votes and nine
weak-signal exclusions, respectively. For a wider 16-bit example use
`laminaPhantom("demo",{uint16:true,cells:8,pitch:16})`.

Run the standalone checks from this folder with recent Node and the paired
JS and WebAssembly here or in the sibling `webrilievo` folder.

~~~sh
node check-inputs.cjs
node check-bounds.cjs
node check-synthetic.cjs
~~~

Compare the five synthetic examples to the included Python implementation.
An optional second check requires the local data reconstructed following
[the study guide](../STACKS.md). Use actual folders in place of PATH1
and PATH2. The two sets are independent options.

~~~sh
node check-synthetic.cjs --python python
node cases.cjs --ordered PATH1 --hx PATH2
~~~

| Local run | Result |
|---|---|
| [Python comparison on real patches](real.json) | 18 of 18 decisions matched, with 8 keep, 8 reverse and 2 abstentions. All 162 crop hashes, per-sample votes and exclusions agreed. All 272 TIFF files were byte-identical across 2,720,000 pixels. Maximum absolute score difference was below 1.19 × 10⁻⁸. |
| [Synthetic comparison](synthetic.json) | All 45 samples and 68 TIFF hashes matched Python, including 34 uint16 TIFFs on seven- and eight-cell grids at pitch 16. The flipped grid also produced the horizontal reflection of every default output. |
| [Invalid inputs and boundaries](inputs.json) | 84 invalid or unsupported cases rejected. Five quorum cases, nonzero offsets, snapshots, byte orders, multiple strips, NPY versions and ties-to-even verified. |
| [Output sizes](bounds.json) | A fixed mock vote isolated the interpolation and encoder on 512×512, 128×112 and 119×102 outputs. |

The earlier Python comparison recorded centres with unit voxel spacing.
The replay converts only these descriptive coordinates to 9.362 µm per
voxel for comparison. That nominal value tests the conversion of coordinates.
The source-specific physical resolutions must be checked separately. These checks reproduce calculations
and cannot independently validate the true order of the papyrus layers.
No CT files are bundled. Retain the accompanying WebAssembly runtime notice
when embedding the paired engine.
