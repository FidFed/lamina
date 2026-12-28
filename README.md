# Lamina

[Try the browser demo](https://fidfed.github.io/lamina/) · [Results and limitations](STACKS.md) · [Prepare a patch](PREPARE.md) · [Report an issue](https://github.com/FidFed/lamina/issues)

**Local layer order from papyrus CT.** Offline tools for ordering small papyrus CT stacks.

Use Lamina when a small, contiguous papyrus patch has a usable surface but no reliable layer order. The program can recommend a direction or write a 17-slice TIFF stack. It looks for a change in fibre texture through the sheet. No trained weights, centreline, GPU or compiler are needed. Do not override a verified stack order. An incorrect suggestion is possible even at high signal strength.

## Order a small patch in a browser

Open [index.html](index.html) after downloading the file. The English interface includes an Italian option. Use a recent desktop browser with WebAssembly and Web Crypto enabled. It works offline and needs no server, account, model weights or GPU. No CT data are embedded.

1. Choose **Original grid**. Inspect the 3 × 3 vote panel, then click a sample for its score. Use the slider to explore 17 images.
2. Choose **Flipped grid**. The scan is unchanged. Reversing the grid columns flips its normal. The nine votes now reverse the depth order. The ordered stack is the horizontal mirror of the first stack at every depth.
3. Choose **Weak signal**. You can export the JSON record, but no TIFF stack. A missing result calls for inspection.
4. Save the original example files to try the local workflow. Unzip the five files. Choose **Use your own files**, select all five, enter 9.362 µm, and press **Process patch**.

[Single-cube viewer](cube.html) offers a separate diagnostic with an arrow on three orthogonal slices. It uses the original estimator. The patch viewer uses the experimental edge estimator for rolls, corresponding to the **--edge** option in the command-line tools. Keep these two methods separate when comparing results.

## From a local CT and a grid to a reviewable stack

A small surface grid can arrive without a reliable centreline, consistent winding or stored layer order. Lamina estimates which way through the grid points inwards. It requires a coherent sheet and an upright scroll. It can fail on worn fragments, folds, rotations, partial volume effects or noise. Prefer an existing verified order. It estimates through-plane direction only. It does not choose an in-plane reading orientation, identify the ink-bearing face with certainty or recognise text.

Use Python 3.12 with the [dependencies](requirements.txt) for local Zarr and tifxyz data. In this example the first two numbers after **--cells** are the top row and left column, counting from zero. The next two are the patch height and width in cells. Use only a position and spacing that apply to your scan. The CT axis order is ZYX and the three mesh planes are XYZ, in voxel units.

~~~sh
python -m pip install -r requirements.txt
python prepare_web.py scan.zarr/0 patch.tifxyz review --cells 18 14 5 5 --um 9.362
~~~

Open index.html and select all five files from review. Enter the voxel spacing printed by the tool. The [preparation utility](PREPARE.md) checks chunk presence by default, preserves the source location and records four file digests. The viewer checks these digests when the preparation record is present. A digest check catches mixed files. It does not authenticate the source. Keep all five inputs together. The JSON report can contain coordinates and file digests. Treat all exports as derived data.

To run directly from a local scan, choose a fresh destination and run the following. Both invocations estimate the same layer order. The second also renders 17 TIFFs if there is enough agreement.

~~~sh
python orient_mesh.py scan.zarr/0 patch.tifxyz order.json --cells 18 14 5 5 --um 9.362 --edge --require-chunks
python render_patch.py scan.zarr/0 patch.tifxyz ordered --cells 18 14 5 5 --um 9.362 --edge --require-chunks
~~~

The recommended orientation refers to the cross product of the column and row tangents, in XYZ order. Layer 08 follows the fitted surface. Increasing layer index means stepping one voxel along the estimated inward direction. The renderer uses bilinear grid geometry and trilinear intensities. It retains the full unsigned 8-bit or 16-bit pixel precision. The ZIP holds 00.tif to 16.tif and order.json. See the [complete browser input limits](webrender/README.md).

## Can two similar grids need opposite orders?

On PHerc 0172, patches 006 and 007 have the same file type and their in-plane column directions differ by 0.66°. One needs reversing and one does not. Lamina recovered both using only small CT patches and local grids. [Recreate the comparison from public data](studies/pairs/README.md#try-one-real-patch). You can inspect the resulting images locally or pass the five input files to the browser demo.

We deliberately selected six such pairs on one previously examined roll. The edge estimator matched all 12 published orders. The original estimator matched 10 and abstained twice. The best of 18 local axis rules matched nine. **The winding number in the full archive name also resolves all 12.** Use verified metadata where available. This test concerns isolated patches without that context.

![Mean intensity along depth for all six pairs, compared with published stacks.](studies/pairs/profiles.svg)

The two correlations per row use the 17 values of each pixel after subtracting their mean. The curves show spatial averages for each layer, with one common intensity scale per row. See the [source inventory, controls and limits](studies/pairs/README.md).

## How well did it work on four other rolls?

We deliberately looked for grids with both windings on four previously studied rolls. We could register 18 of 24 patches against existing ordered stacks. **Eight keeps and eight reversals agreed with the published order. Two decisions were withheld.** Either constant choice agreed on 9 of 18. An archive-type rule identified after scoring matched all 18. Use known conventions whenever they are reliable.

![All 18 matched patches. Mean intensity at each depth, before and after ordering.](profiles.svg)

The dot at the left of each curve marks layer 00. An empty plot means no stack was exported. Each row has its own vertical scale. The displayed correlations use the per-pixel signal across all layers, so they cannot be read off the curves of spatial means alone. The plots contain no scan images. See [measurements, controls and reproducible steps](STACKS.md), including a separate trial in which the archived normals and local radial direction differed in nine cases.

For a quick numerical verification with no scans, run the following from the project root. Node is needed for the final three checks.

~~~sh
python -B verify_release.py
python -I -B studies/pairs/verify.py
python -B -m unittest test_prepare_web test_mesh test_portable test_patch test_chunk_guard
python -B webstack/profiles.py
node webrender/check-inputs.cjs
node webrender/check-synthetic.cjs --python python
python -B webstack/check_zip.py
~~~


## Choose a workflow

| Input | Output | Command or file |
|---|---|---|
| Local CT crop + three grid planes | Inspect nine votes and export 17 ordered layers | [index.html](index.html) |
| One 128³ local cube | Inspect the estimate and export JSON | [cube.html](cube.html) |
| Local Zarr CT + tifxyz | Nine votes and a decision | orient_mesh.py |
| Local Zarr CT + regular small tifxyz patch | 17 ordered TIFFs if supported | render_patch.py |
| Unsigned vc_reader axis + signed Lamina estimate | Oriented axis with the original gap | [Adapter](adapter/README.md) |

## Try the mesh workflow without scroll data

In a Python environment with NumPy, Pillow and Zarr, start in the directory containing this file. Tested with Python 3.12. The first command is needed only if the dependencies are missing. Only package installation needs a network connection.

~~~sh
python -m pip install -r requirements.txt
python demo_order.py
python -m unittest -v test_mesh test_portable test_patch test_chunk_guard
~~~

The offline demo builds two synthetic opposite windings and a blank control in a temporary directory. Expected output is reverse, keep and abstain. No CT images are downloaded. The tests also check non-overwrite, unsigned 16-bit values and analytic interpolation on a linear ramp.

## One real use case

Suppose a segmenter hands you a patch and a local raw Zarr array at 9.362 µm. Each coordinate in x.tif, y.tif and z.tif must index this exact resolution. The array axes are Z, Y, X. Use an isotropic unsigned byte or full-range unsigned 16-bit scan. The scan axis Z should follow the scroll. Confirm that all expected chunks are actually present. Zarr may substitute fill values in an incomplete store. For unsharded local CT stores, add **--require-chunks** to either reading command. This requests [strict file presence checks](CHUNKS.md) and exits with status 3 without creating any files if a required CT chunk is unavailable. Use it when an absent chunk would indicate a failed copy. Leave it off when implicit fill is intentional.

~~~sh
python orient_mesh.py scan.zarr/0 patch.tifxyz direction.json --um 9.362
python render_patch.py scan.zarr/0 patch.tifxyz my_layers --um 9.362
~~~

A local OME-Zarr group with suitable scale metadata also works. Use the group path with --level 0 and omit --um. For larger surfaces, select a small rectangle with --cells TOP LEFT HEIGHT WIDTH in mesh cells, starting from zero. Add --pixels-per-cell 16 if the scale is unspecified. The renderer is intended for small regular grids with no holes. It refuses to extrapolate outside the sampled CT.

| Result | Operator action |
|---|---|
| keep | Keep the local column-by-row cross product as the direction of increasing depth. |
| reverse | Reverse the layer order. For an equivalent unmodified grid in vc_render_tifxyz, review the --flip-normals option. |
| abstain | Inspect the area. The rendering command exits with status 3 and creates no images. |

When a JSON recommendation is written it retains the individual votes, origins and weak-signal exclusions. A successful render creates a fresh directory with 00.tif through 16.tif. The central surface is layer 08. Check for the final order.json manifest before using the output. It includes a SHA-256 digest for every layer. A failed disk write can leave an incomplete directory. Inputs are never changed.

The small renderer uses the centres of subcells, bilinear interpolation of vertices, analytic normals and trilinear CT interpolation. Its orientation convention is increasing index towards the estimated inward side. It is independent of Volume Cartographer and may sample different points. Do not assume pixel identity with a different interpolation routine.

## How the original vote is made

1. Take a 128³ CT crop around the bilinear centre of a mesh cell. Fit an unsigned sheet frame from smoothed image gradients and estimate a regularised depth deformation from local slopes.
2. Measure whether the difference between the two transverse gradient energies follows a through-sheet density change. This gives a signed normal and a strength. The function in local_order.py uses only CT values.
3. Compare it with the mesh normal. Reject weak texture below 0.003, an absolute cosine under 0.5, degenerate geometry, missing cells, uniform crops and repeated origins.
4. Sample at one quarter, one half and three quarters of each side. Require five of nine votes and at least 80% agreement among votes. A vote fraction is not a calibrated probability.

Use the function directly on a single, already localised crop.

~~~python
from local_order import estimate

result = estimate(crop_zyx_uint8)
if not result["ambiguous"] and not result["near_vertical_axis"]:
    print(result["normal_zyx"])
~~~

Near-vertical normals can make the assumed fibre direction ambiguous. The nine-vote tool follows the frozen thresholds above. For unusual material, inspect the normals too. Strong artificial stripes and featureless noise can mislead this cue. Do not use it to identify whether a sheet exists.

## Earlier measurements with the original estimator

| Test | Result and limit |
|---|---|
| Five small windows of PHerc0139 w035 | All five suggestions match the order of the published layers. All five need reversal, so a constant rule also matches them. The windows are partly overlapping. |
| Eight 5 × 5 grids on two other rolls | Four keep, three reverse, one abstention. Seven agreements against a radial proxy, compared with four for either fixed rule. These are deliberately regular areas selected before prediction. A radial reference can be wrong near folds. |
| Standalone TIFF export | Seven grids gave 119 images. A second implementation using the reference order reproduced every one of 487,424 pixels. The eighth grid produced no stack. Reflecting the seven grids and restoring the column order gave the same images. |
| Transfer to an unsigned vc_reader axis | 151 of 164 regions had a suggestion. 150 matched the published stack directions. One confident error was PHerc0800_raw08. The set includes development examples. Where a trusted centreline existed on 48 comparable regions it gave 48 matches. |
| Separate ink experiment | Mean region AUC changed from 0.836 to 0.869 against averaging the two orders on 24 regions from the detector's training scrolls. A fixed reversal scored 0.870. On 16 fresh patches of two fragments AUC moved from 0.743 to 0.740, missing our target. Three signs were wrong. No general improvement in reading is claimed. |

The NumPy and C++ calculations agreed on the normal sign and the ambiguity flag for 353 distinct CT arrays. Some crops overlap, including sites on the same small grid. This is a portability test, not an accuracy estimate. Median local NumPy time was 0.287 s per cube, excluding I/O. C++ is optional.

~~~sh
c++ -O3 -std=c++17 -ffp-contract=off fast/main.cpp -o lamina
python orient_mesh.py scan.zarr/0 patch.tifxyz fast.json --um 9.362 --native ./lamina
~~~

The optional NumPy-only adapter in adapter/recto_adapter.py takes a native XYZ+gap sheet axis and one signed ZYX estimate. It preserves the axis and gap, adjusts the sign or abstains. See [the adapter guide](adapter/README.md) for examples. In that guide VILLA can point to the included adapter/upstream tree for just the CPU probe. No Volume Cartographer patch is required to run the toolkit.

## Reproduce the small real cases

The two reconstruction scripts are optional. They retrieve only public source objects after an explicit --download. Budget roughly 314 MB in all. Use the documented cache options to stay offline. No original data are bundled. These sparse datasets are only for the listed examples.

~~~sh
python finestre/ricostruisci.py samples_w --download
python miste/ricostruisci.py samples_m --download
python orient_mesh.py samples_w/volume.zarr/0 samples_w/C.tifxyz example.json --um 9.362
python render_patch.py samples_m/PHerc0358/volume.zarr/0 samples_m/PHerc0358/A.tifxyz sample_layers --um 9.362
python patch_eval.py samples_m export-check.json
~~~

Expected results are reverse with six valid votes on w035 window C and a 17 × 64 × 64 stack for PHerc0358 grid A. The report in patch-numpy.json records the comparison. The A–D and E–H labels in samples_m are unrelated to the five w035 labels. No text is transcribed.

## Source and verification

The patch tool uses the [paired engine](webrilievo/README.md). To reproduce the edge browser page with Python and the included WebAssembly, run the following from the root. See [the underlying library](webrender/README.md) for further tests.

~~~sh
python webstack/build.py index.html
node webrilievo/test.cjs --legacy --worker --python python
~~~

### Original single-cube viewer

To rebuild the self-contained page, use the included wasm file or follow the [WebAssembly build instructions](webcpu/README.md), then run the following from the root with Python 3.12.

~~~sh
python weblab/make.py cube.html
node webcpu/test.cjs
node noise/test.cjs
~~~

Node is only needed for the last two commands. The first uses the Python standard library. The [browser notices](webcpu/NOTICE.txt) are also embedded in cube.html. The single-cube evaluation under evidence includes numerical records and instructions for independent verification. Its separate development study refers to earlier experiments and is not part of the production method. The [structure warning](noise/README.md) runs only in the browser. Directional noise can evade it.

## Sources and rights

[Public orientation examples](https://github.com/ScrollPrize/villa/pull/3161) · [HerculeX historical hx4 surfaces, broekzak](https://huggingface.co/datasets/broekzak/herculex_sheets/tree/d9e4df7959bed7b4882ec2e5f2c2c79e214e9738/old) · [Vesuvius Challenge CT data and attribution](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/) · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) · [ink_9um](https://huggingface.co/scrollprize/ink_9um).

Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker, W. Brent Seales. *Vesuvius Challenge – CT Scans of Herculaneum Papyri.* Vesuvius Challenge. CT arrays and grids were cropped, resampled, analysed and compared. The hx4 grids are superseded reconstructions. The original source terms and MIT notices remain applicable. See the [earlier approaches](precedents.md). The data source licence and third-party notices apply separately from any licence on the new code. No upstream endorsement or community adoption is implied.

The development records for PHerc. Paris. 4 reference legacy 2023 surfaces registered to the April 2026 volume (20260411134726). The PHerc. 1667 measurements used a December 2025 scan (20251217075048). For the underlying historical work on the 2023 Scroll 1 surfaces we also acknowledge [EduceLab-Scrolls](https://scrollprize.org/data), © EduceLab / University of Kentucky. See Parsons, S., Parker, C. S., Chapman, C., Hayashida, M., & Seales, W. B. (2023), [EduceLab-Scrolls](https://doi.org/10.48550/arXiv.2304.02084). No CT volumes or surface coordinates from the 2023 scans are redistributed.

The original code is provided under the [MIT license](LICENSE). Third-party software, data and derived measurements retain their respective notices and terms. For CT-derived content see the attribution above and the source-specific notes. No CT volumes, trained weights or real papyrus images are hosted here.

For feedback, a description of the input format, a minimal synthetic example and the observed behaviour are useful. Please keep any private scans, potential text discoveries and personal data out of public issues.
