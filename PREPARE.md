# Prepare one local patch for the stack viewer

Use **prepare_web.py** when you already have a local level-zero CT scan and
a matching tifxyz mesh. Choose one small rectangular patch of the mesh.
The tool reads the selected region and creates five files for
**index.html**. It does not need a browser, a network connection,
a compiler or model weights. Inputs remain unchanged.

## Quick start

Run the command in the toolkit directory with its Python dependencies
available. Use a fresh output directory with an existing parent outside
the two inputs. The example uses an OME-Zarr group with level **0**,
isotropic spatial metadata and a mesh with a scale in **meta.json**.

~~~sh
python prepare_web.py scan.zarr sheet.tifxyz review --cells 120 84 5 5
~~~

For a direct Zarr array without spatial metadata, specify its **actual**
isotropic spacing in micrometres. To choose a pitch explicitly, add
**--pixels-per-cell**. Here 9.362 µm and 20 pixels per cell are example
values. Confirm the spacing, level and registration for your scan first.

~~~sh
python prepare_web.py scan.zarr/0 sheet.tifxyz review --cells 120 84 5 5 --um 9.362 --pixels-per-cell 20
~~~

1. Interpret **--cells TOP LEFT HEIGHT WIDTH** as zero-based *cell*
   coordinates. Row numbers increase downwards, column numbers to the
   right. The example includes vertex rows 120 through 125 and columns
   84 through 89, both inclusive. These are grid indices, independent of
   CT slice numbers and output pixel indices.
2. Open **index.html** locally in Chrome. Select the five files
   together from **review**. They are **ct.npy**, **x.tif**, **y.tif**,
   **z.tif** and **meta.json**. Keep the files together and do not mix
   patches. The CT crop and its geometry can still be sensitive. The
   viewer checks the binary files against the digests in **meta.json**.
   These can detect a mixed set but cannot establish its provenance.
3. Use the voxel spacing printed by the command. Leave pitch blank to
   use the generated mesh scale. If a mismatch is reported, reselect the
   complete set and check both settings. Five by five cells at pitch 20 yield
   100 × 100 pixels per layer. Seven or eight cells at pitch 16 also fit
   if covered by the nine vote cubes.
4. Review the nine votes and the proposed order. Preparation checks
   geometry and availability. It does not preselect favourable signals.
   The viewer can still abstain on a complete area. No stack should be
   used when the result is an abstention.

## Input and availability

* The scan must be a **local** unsigned 8- or 16-bit Zarr array in Z,Y,X
  order or a group whose numeric level **0** is such an array. A direct
  array is treated as level zero. Its physical origin defaults to zero.
  Supply a group when its original translation matters. Only scalar
  isotropic spacing between 7.5 and 10.5 µm is supported. Preserve the
  original polarity and bit range. The scroll axis should follow Z.
* Each mesh coordinate is already an X, Y or Z **voxel index** in this
  exact scan level. Physical coordinates, another pyramid level or a
  global grid paired with a previously cropped scan require registration
  before using this tool. No registration is inferred.
* Supply exactly one **x.tif**, **y.tif**, **z.tif** or the corresponding
  **.tiff** files. Each is a single, top-left grayscale float32 image.
  Shapes must match. Standard uncompressed strips are read by row for just
  the selected rectangle. Other supported lossless layouts use Pillow
  and are limited to 16,777,216 pixels per coordinate plane. Pillow's
  image-size checks still apply. Mesh scale must specify a reciprocal
  integer pitch on each axis, for example [0.05, 0.05] for pitch 20.
  An explicit pitch overrides that setting.
* Every selected vertex must be finite and inside the CT volume. Missing
  vertices outside the rectangle are harmless. Negative sentinels, holes
  or degenerate geometry in the selected region are rejected. There must
  be at least three cells on each axis, nine distinct 128³ vote origins
  and enough room for every full vote cube. The tool checks all 17 depths
  using the same geometry as the renderer. Each interpolation neighbourhood
  must fit within at least one of the inspected cubes. It neither pads CT
  edges nor fills missing vertices.
* The browser accepts at most 512 pixels on either output axis, pitch
  from 1 through 128 and 67,108,864 cropped voxels. CT output is streamed
  in bands. A source Zarr chunk must still fit in memory when decompressed.

**Chunk-file checks are on by default.** The optional **--require-chunks**
switch makes the default explicit. All chunk files intersecting the saved
rectangular volume must be present, including corners outside the vote
cubes. Other parts of a partial local store may be absent. Strict mode
supports unsharded local regular Zarr v2 and v3 stores through the supplied
chunk guard. A missing required chunk returns exit status 3 without
publishing a partial bundle. Other invalid inputs produce an error. Fix
the copy or select a smaller fully available area before retrying.

Only if the producer has confirmed that implicit fill is intentional,
**--allow-implicit-fill** disables chunk presence checks. It emits a warning
and records this policy in the metadata. Ordinary Zarr reads cannot tell
deliberately omitted fill from missing CT. Use a trusted, stationary local
snapshot. A nonempty chunk file alone cannot prove its contents are correct.
Do not use the tool on mutable, untrusted or remotely mounted directories.

## Coordinates and re-export

The NPY array is C-contiguous with X fastest. It preserves all original
intensities, including the low bits of uint16. Unsigned 16-bit output uses
little-endian storage. Only the subsequent predictor converts a vote cube
to bytes. Layer interpolation retains the original bit depth. The output
TIFFs store float32 **coordinates**. Reopening them and adding the integer
offset must recover the chosen source vertices exactly. The program also
checks that translating the grid preserves all nine floored vote origins.

The generated **meta.json** contains the browser's scale pair and a
**lamina** record, version 1. Keep this file when exporting results. It
contains no source path, scan name or original mesh identifier.

| Field under lamina | Interpretation |
|---|---|
| cells_yxhw | Original grid top, left, height and width in cells |
| level, source_shape_zyx | Source pyramid level and scan dimensions |
| origin_zyx, stop_zyx_exclusive | Start and exclusive stop of the cropped scan in source voxels |
| shape_zyx, dtype | Stored array dimensions and unsigned type |
| spacing_um, pixels_per_cell | Isotropic scan spacing and chosen sampling pitch |
| source_origin_zyx_um, crop_origin_zyx_um | Physical position of voxel zero in the source and crop, relative to available metadata |
| vote_origins_zyx | Nine **local** 128³ cube origins in row-major vote order |
| chunk_policy | require_files or allow_implicit_fill |
| sha256 | Digests of the four binary files, including their file headers |

For a selected source patch let \(o\) be **origin_zyx**. Add \(o\) to a
local Z,Y,X point to recover the source voxel index. For a mesh vertex or
an XYZ centre, add the reversed vector \(o[::-1]\). This translation never
changes a normal vector. Add the first two entries of **cells_yxhw** to a
local vote's **cell_yx** to recover the source cell. Do not shift values
already reported in source coordinates a second time.

The viewer writes the original vote origins to
**order.json → browser.registration.vote_origins_source_zyx** for a
verified five-file set. The per-sample **origin_zyx** remains local, as
does the sample's **center_zyx_um** relative to the cropped array. Add
**crop_origin_zyx_um** once to a local centre in micrometres to obtain
its position in the source physical coordinate system.

For example, to map each stored local vote origin back to the original
array and locate the physical centre of its 128³ cube, run the following
in Python.

~~~python
import json
from pathlib import Path
import numpy as np

info = json.loads(Path("review/meta.json").read_bytes())["lamina"]
origins = np.asarray(info["vote_origins_zyx"])
source_origins = origins + info["origin_zyx"]
centres_um = info["crop_origin_zyx_um"] + info["spacing_um"] * (origins + 63.5)
~~~

For output row \(r\), column \(c\) and pitch \(p\), evaluate the original
mesh at continuous row \(TOP+(r+0.5)/p\) and column \(LEFT+(c+0.5)/p\).
Interpolate the four vertices bilinearly. Form the unit normal from the
column derivative crossed with the row derivative in XYZ. For layer
\(k=0,\ldots,16\), move \(k-8\) voxels along this normal for **keep**,
or \(8-k\) voxels for **reverse**. The centre layer always has index 8.
Use trilinear CT interpolation and nearest-even integer rounding. If
reconstructing exact TIFF bytes, use the local geometry directly to avoid
changing floating-point rounding near a half-integer.

## Offline test

With the included method modules, NumPy, Pillow and Zarr available, run

~~~sh
python -B -m unittest -v test_prepare_web
~~~

The tests generate temporary synthetic data only. They check unsigned
volumes, exact coordinate translations, big-endian uint16 input, compressed
coordinate images, OME spacing and origin, weak signal, missing files,
missing vertices and output protection. Tested with Python 3.12, NumPy
2.3.5, Pillow 13.0.0 and zarr-python 3.1.5.
