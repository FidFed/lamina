# Stack direction on real scrolls

This study checks a local suggestion about the order of samples through a small surface. It does not establish a correct physical face, localise ink or demonstrate a gain in legible text. The estimator was designed for upright rolls. Neither the edge estimator nor its threshold has independent validation on fragments. The original viewer, fragment checks and earlier failures are described in [EVIDENCE.md](EVIDENCE.md).

## How to read the comparison

The surface input has three coordinate planes, in X, Y, Z order. A positive offset samples along the column tangent crossed with the row tangent. The Lamina predictor only sees a local CT cube. It extracts a smoothed, curved frame, compares fibre texture through the layers using intensity and first and second differences, and returns a signed unit vector. The edge vote combines the density term, two first differences and one quarter of the second difference with a divisor of 3.25. It withholds a vote below a magnitude of 0.001 or an absolute cosine of 0.50 against the local mesh normal. These thresholds apply to different quantities and never express probabilities. See the [implementation](edge_order.py), [paired computation](webrilievo/README.md) and [sampling limits](webrender/README.md).

The final direction requires at least five usable votes from nine positions at the quarter indices of each grid axis and agreement by at least 80% of those votes. Adjacent cubes overlap. No stack is emitted on an abstention. Each rendered pixel must have all eight trilinear neighbours inside at least one inspected cube.

The plans and anonymous predictions for the studies below were fixed locally before comparison with the separate numerical keys. There is no independent timestamp or external registry. These are small, purposefully selected samples with dependencies within sources and rolls. Study records and scripts under studies preserve their original local names and working notes in Italian, including earlier working-copy notices. No CT or mesh pixels are supplied. A source access script only downloads data when intentionally run with the documented flags. Inspect the resource terms, storage needs and region constraints before reconstruction. No download is needed for either viewer or for verifying the included numerical records.

## Ordered stacks on four rolls

We planned 24 patches on four previously examined rolls and deliberately included grids in both directions. Six failed the registration criterion without replacement. Each reference was checked against the public stack in its registered geometry, then transferred to the input patch and checked against both orders directly. This checks an index convention with a shared source. The program had no access to the published stack, axis or source name. Its 17-layer result is compared to the same patch of the public stack. A second sampler also checked the CT interpolation values exactly.

| Method | Agreed | Disagreed | Withheld |
|---|---:|---:|---:|
| Always follow the grid | 9 | 9 | 0 |
| Always reverse | 9 | 9 | 0 |
| Original estimator | 16 | 1 | 1 |
| Edge estimator | 16 | 0 | 2 |
| Archive-type rule chosen after inspection | 18 | 0 | 0 |

The original estimator reversed 013 incorrectly. The edge version kept 013 and withheld a correct keep at 012. Both withheld 003. Among the 16 edge answers, there were eight in each direction. All 272 TIFFs matched the independently sampled values, covering 2,720,000 pixels. Reversing the columns of each input preserved abstentions and flipped all directions. Restricting to the first five planned sites per roll left 15 available, with 13 agreements and two abstentions. The plan clarification and exclusions are preserved with the numerical records.

![Depth comparison for all 18 registered patches](profiles.svg)

The figure is descriptive. It was designed after scoring. It reports spatial mean intensity in each layer. For the correlations we instead subtracted each pixel's mean along depth and formed the normalised inner product of all 17 × 100 × 100 values per patch. Regridding used the public stack's coordinates. The two central positions are averaged when a reference has even depth. Among only the 16 answered patches, mean correlation was 0.981 for the emitted stacks, 0.398 when always keeping the grid and 0.391 when always reversing it. The comparison conditions on successful registration and a decision. A rule learned from archive type after analysis identified every reference direction, and a rule based on the scan height alone matched 17 of 18. Respect an established archive convention.

[Plan](studies/ordered/prova-native/PROTOCOLLO.md) · [Clarification](studies/ordered/prova-native/NOTA.md) · [Local record](studies/ordered/prova-native/COMMIT.txt) · [All outcomes](studies/ordered/prova-native/esiti.json) · [Provenance](studies/ordered/orientamenti-nuovi/privato/PROVENIENZA.md)

## Local axis on archived HerculeX HX4 grids

These are separate, deprecated surfaces with no verified independent stack. There were 18 planned sites. One CT chunk was unavailable (HTTP 404). Each of the six selected strips across PHerc0125, PHerc0358 and PHerc0826 contains both radial signs. We selected regular areas with strong radial components. The reference asks whether the local mesh normal points towards the published axis at that depth. Folds and disconnected pieces can invalidate this approximation.

| Method | Towards the local axis | Away | Withheld |
|---|---:|---:|---:|
| Always follow the grid | 8 | 9 | 0 |
| Always reverse | 9 | 8 | 0 |
| Best constant choice per strip with full access to labels | 9 | 8 | 0 |
| Archived surface vectors | 8 | 9 | 0 |
| Original estimator | 14 | 0 | 3 |
| Edge estimator | 15 | 0 | 2 |

Seven kept and eight reversed stacks pointed towards the local axis. The other two cases (001 and 007) received no answer. Only **6 of these 15 answers matched the normals supplied with HX4**. At the nine disagreements, the published vector and the radial direction were almost opposite. From these 17 deliberately selected cases one cannot estimate how frequent this difference is, infer a fault in an upstream tool or identify a physically correct side. In particular a simple rule based on grid rows, found after locking the data, matches every archived direction. The two references test different questions. Do not pool these observations with the ordered stack results. The 255 emitted TIFFs, covering 3,198,720 pixels, matched a separate numerical sampler in the selected order.

[Plan](studies/hx/prova-hx/PROTOCOLLO.md) · [Local record](studies/hx/prova-hx/COMMIT.txt) · [Outcomes](studies/hx/prova-hx/esiti.json) · [Data and licence](studies/hx/orientamenti-hx/privato/PROVENIENZA.md)

## Single-cube control

Development included 247 single cubes. Next, 82 of 89 new sites on seven previously studied rolls passed registration. The original method agreed on 65, disagreed on 3 and abstained on 14. The edge method agreed on 72, disagreed on 3 and abstained on 7. Six of the seven extra agreements came from one roll. At 68 answered positions common to both methods, the counts were 65 and 67. A constant reversal matched all 82. The edge version is an option for small scroll surfaces without trustworthy winding. No advantage is claimed over available metadata, the use of a known axis, full-surface algorithms or existing ink readers.

[Single-cube protocol](studies/cubes/riserve-test/OBIETTIVO.md) · [Local record](studies/cubes/riserve-test/COMMIT.txt) · [Provenance](studies/cubes/riserve/privato/PROVENIENZA.md)

## Reproduction from a fresh checkout

The instructions below use paths from the root. Python 3.12.14, NumPy 2.3.5, Pillow 13.0.0, zarr 3.1.5 and Node 26 were used locally. Pin numerical libraries to one thread. Use a fresh destination for each rebuild. Offline checks on the numerical records are available without CT access.

~~~sh
python -B verify_release.py
python -B studies/cubes/riserve-test/measure.py 3ec755a885afb8e975e133ef3153da6816ff116142f6850944dc6f607e126f2f
~~~

For full reconstruction, follow the source documents linked for the relevant study. For the ordered study the authors of the local test used 336 public objects, about 474 MB. For HX4 the frozen input list uses 196 objects or ranges, about 382 MB. In each source folder, use a fresh destination named prova. The resulting anonimi subdirectory contains one local CT crop and one mesh directory per case. Full scoring commands, including the recorded digests, are in the respective study guides.

* [Ordered stacks and site-by-site comparison](studies/ordered/LEGGIMI.md)
* [Archived HX4 grids and the radial proxy](studies/hx/LEGGIMI.md)
* [Single-cube experiment](studies/cubes/LEGGIMI.md)

To compare the browser engine's numerical results to the frozen Python output, run the following with the reconstructed anonymous inputs. Each flag can be used separately. The comparison covers votes, exclusions, source digests, signs, scores, geometry, pixel digests and complete TIFF byte digests.

~~~sh
node webrender/cases.cjs --ordered studies/ordered/orientamenti-nuovi/privato/prova/anonimi --hx studies/hx/orientamenti-hx/privato/prova/anonimi
~~~

To regenerate the figure from rebuilt data, run the ordered procedure with the directory name ripetizione inside studies/ordered. Then use the commands below from the root. The intermediate arrays contain image data. Keep them on your local machine.

~~~sh
python -B studies/ordered/prova-native/plates.py --raw studies/ordered/ripetizione --metrics replay.json --arrays local-images.json
python -B webstack/profiles.py --arrays local-images.json --measurements replay.json
~~~

Re-running the profile program checks byte equality if its output files already exist. In a separate local test, Chrome file inputs loaded 35 actual patches and the browser ZIPs reproduced 527 Python TIFF digests. The 315 sample records agreed on votes, status and crop digests. This is a software check on the same data. The comparison does not imply 527 independent tests of the method.

## Source credit

Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker, W. Brent Seales. *Vesuvius Challenge - CT Scans of Herculaneum Papyri*. Vesuvius Challenge. [Source](https://registry.opendata.aws/vesuvius-challenge-herculaneum-scrolls/) · [Terms](https://creativecommons.org/licenses/by-nc/4.0/). [Archived HX4 collection](https://huggingface.co/datasets/broekzak/herculex_sheets) · [HerculeX](https://github.com/adambetka2/HerculeX).

Changes include crop selection, translation of coordinates, resampling, registration checks, directional tests, correlations and visualisation of aggregated intensity. Data-derived measurements, coordinates, surface metadata and figures retain the source terms, separate from the software. No interpretation of text is presented.
