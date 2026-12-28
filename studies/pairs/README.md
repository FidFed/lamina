# Can we recover the layer order without the winding number?

Pair 3 is a small example of the problem. The original grid for site 006 runs against the public stack. Its neighbour in this comparison, site 007, runs with the stack. Both use the same grid format, the same scanner volume and nearly parallel in-plane column directions. These are disjoint sites on a single scroll.

| Site | Column azimuth | Original estimate | Edge estimate | Correlation in grid order | Correlation after ordering |
| --- | ---: | --- | --- | ---: | ---: |
| 006 | −166.06° | Abstain | Reverse | −0.234 | 0.987 |
| 007 | −165.40° | Keep | Keep | 0.986 | 0.986 |

## Try one real patch

Run the following from the root of a clean Lamina checkout. Python 3.12 is the tested version. The first command checks the stored records offline with the standard library. The second prints a download estimate without contacting any server.

~~~sh
python -I -B studies/pairs/verify.py
python -B studies/pairs/reproduce.py --site 006
~~~

For the images, use an environment with the [numerical and image packages](../ordered/orientamenti-nuovi/privato/requirements.txt). The last command retrieves missing public objects directly from the Vesuvius Challenge S3 collection without credentials. It writes the cache and results **outside the checkout**. Use a new directory for the output and keep the data private. For patch 006 the maximum transfer is 19,616,151 bytes.

~~~sh
python -m pip install -r studies/ordered/orientamenti-nuovi/privato/requirements.txt
python -B studies/pairs/reproduce.py --site 006 --cache ../lamina-cache --fetch --keep ../lamina-006
~~~

Open **../lamina-006/view-006.html** locally. Move the slider from layer 04 to layer 14. Compare the third panel against the first two. The middle layer is unchanged. Correlation here describes a whole stack. Minor differences from the reference can come from the alignment, interpolation and rounding.

With [the offline demo](../../index.html), choose **Use your own files**. Select ct.npy from ../lamina-006/anonimi/006 and x.tif, y.tif, z.tif and meta.json from the mesh subfolder. You can also drag all five files together into the upload area. Enter **7.91 µm**. Expect eight reverse votes, one uncertain sample and 17 output TIFF images. The files are processed on your own device. The independently generated CLI outputs are in ../lamina-006/ordered/006.

For the other member replace 006 by 007 in the command and use a fresh output directory. To run the entire comparison use the following command. The first pass may transfer up to **229,956,781 bytes** for 188 distinct objects. No file is fetched without the fetch flag. A cache entry is accepted only if its size and SHA-256 match [the inventory](files.json). The command fails if the source changes. The second pass below is offline, reuses the same cache, checks the results and discards generated images after testing.

~~~sh
python -B studies/pairs/reproduce.py --all --cache ../lamina-cache --fetch --keep ../lamina-pairs
python -B studies/pairs/reproduce.py --all --cache ../lamina-cache
~~~

## What this checks

These are new locations on a familiar roll, PHerc 0172, volume 20241024131838 at 7.91 µm. Each 6 × 6 vertex mesh represents 25 cells and yields a 100 × 100 image per layer. All 12 native meshes came from the same tifxyz_flattened archive family. No patch failed registration. We intentionally paired opposite geometric signs with in-plane column azimuth differences of at most 1.94°. The selection used full-grid geometry and metadata before the new CT and stack intensities were opened. It cannot measure the prevalence of reversed orders in the collection.

| Information available | Rule | Agreements | Disagreements | Abstentions |
| --- | --- | ---: | ---: | ---: |
| Shared format only | Keep every patch | 6 | 6 | 0 |
| Shared format only | Reverse every patch | 6 | 6 | 0 |
| Local geometry | Best of 18 component signs | 9 | 3 | 0 |
| Local CT and grid | Original estimator | 10 | 0 | 2 |
| Local CT and grid | Edge estimator | 12 | 0 | 0 |
| Full file name | Keep below winding 88, reverse from 88 | 12 | 0 | 0 |

The 18 alternatives are the two signs of the median of each XYZ component of the column tangent, row tangent and unit normal over 25 cells. We report the best rule after scoring. It uses the Z component of the column tangent. These alternatives do not exhaust geometric methods. The winding threshold was identified during preparation and documented in advance. It applies to this sample. Known conventions or reliable global geometry should take priority.

![All twelve centred correlations and mean intensity profiles](profiles.svg)

Correlations compare each pixel's 17 intensities after centring over depth. The means across sites are 0.406 for fixed native order, 0.438 for fixed reversal and 0.985 for the output. The curves instead show spatial means at each depth. Scales are shared within a row. The dot marks the first layer. Registration is part of the selection of valid controls, so correlation is descriptive.

A separate size check helps explain the narrow use case. The [proposed auto-flip option in Volume Cartographer](https://github.com/ScrollPrize/villa/pull/3161) at [revision 5848937](https://github.com/ScrollPrize/villa/blob/5848937cbbdc3863862111a59393a8a05ec8f04a/volume-cartographer/apps/src/vc_render_tifxyz.cpp#L1755-L1774) requires at least 100 represented cells. Each isolated grid here has at most 25. This only compares input coverage. We did not run the full renderer. On an entire surface the method has different information.

## How we checked the answer

The [preparation plan](PIANO.md) and [scoring protocol](PROTOCOLLO.md) are preserved in Italian. The [selection](selection.json) lists positions and match seeds. The [release used for prediction](https://github.com/FidFed/lamina/commit/b93affd7264dce56b2dd262af6dd143c31bcc39a) was already fixed. Local predictions saw a CT crop and translated mesh. The 96 CT objects were obtained before the 38 reference-stack objects. [Recorded hashes](COMMIT.json) were passed to the reference step before opening those stack data. These are procedural checks, without an external timestamp or independent human adjudication.

The [reference](reference.json) combines the transformation between the native and registered surface with the order in published 33-layer stacks. The central 17 layers are used for profile comparison. The method looks for the direction in which grid order agrees with the archive. This is not a measurement of the actual ink-bearing face. The archive comparison uses the same CT source. Nine votes within a patch overlap and do not count as nine independent trials.

The [original scorer](record/assess.py) stopped because the short segment identifier was numeric. The [corrected scorer](record/assess_columns.py) reads the separate winding field and checks the full path. The [note](NOTA.md) records the change. Predictions and criteria were unchanged. The record directory preserves source files from the original workspace for inspection. Use the two commands above for a portable replay.

* The offline verifier recomputes votes from stored vectors, site decisions, local sign controls and the figure. It needs no scans.
* The data replay reconstructs the fixed 12 inputs from their public source objects. It recomputes the original and edge decisions, mirrors the grid columns and checks reference alignment, signs, pixel values, TIFF digests and profile correlations. An independent interpolation matched all 2,040,000 output pixels in 204 TIFFs. These are matches to the sampler given the same input and direction. Correlation against the archived stack is a different measurement.
* A subsequent geometry check examines candidate bilinear cell pairs whose coordinate boxes overlap within three voxels per axis. The unnormalised normal of each bilinear cell is affine in its two parameters. Checking all 16 corner dot products per pair bounds the sign throughout both cells. All 27,504 integer products for 1,719 candidate pairs had the expected sign. This is an extra check on the same twelve sites.
* A [JavaScript replay](replay.json) reproduced 108 crop digests, 105 usable votes and 204 TIFF digests. This is a software check.

These deliberately balanced cases cannot establish a general success rate or show an improvement in the legibility of writing. See the [other tests and counterexamples](../../STACKS.md).

## Credits and terms

Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker, W. Brent Seales. *Vesuvius Challenge – CT Scans of Herculaneum Papyri*. Vesuvius Challenge, 2026. [Collection](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/) · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).

We selected patches, translated grids, resampled intensities, registered published stacks, compared signs and aggregated depth profiles. Coordinates, source metadata, derived measurements, figures and any locally generated images remain subject to the source terms. The [MIT licence](../../LICENSE) applies to original software. No CT volumes or papyrus images are hosted in this supplement.
