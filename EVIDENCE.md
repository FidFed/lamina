# What the layer-order checks measure

The aim is to reproduce the positive layer direction of a public stack from CT texture, or alert a segmenter when the evidence is weak. Only the geometry of the chosen input window is used to locate each cube. The orientation estimator receives 128³ uint8 voxels in ZYX order. It does not see the grid, collection name, coordinates, centreline or published layers. The surface workflow combines nine local calls. The cube.html diagnostic shows a single call. See [STACKS.md](STACKS.md) for the later edge estimator used in index.html.

## Two preplanned comparisons on single cubes

Plans were written locally and held separately from the numerical reference keys. They were not registered with an outside organisation. The selection programs excluded a conservative high-Z region, rejected overlapping CT blocks and avoided selection based on orientation scores or ink. For each experiment, predictions on numbered cubes were saved before the direction key was opened for scoring. Adjacent samples and samples from the same object can be dependent.

Each cell below gives agreement with the order of the public stack, a discrepancy, or an abstention, in that order. The primary method uses the original texture score and abstains when its absolute value is below 0.003. No sample in either experiment triggered the near-vertical warning. Agreement means a strictly positive dot product with the reference. The reference reproduces an index convention. It does not establish which surface carried writing.

| Separate areas on previously studied objects | Available | Original | Two-scale variant |
|---|---:|---:|---:|
| PHerc0009B, fragment | 16 | 5 / 5 / 6 | 4 / 4 / 8 |
| PHerc0800, scroll | 20 | 19 / 0 / 1 | 19 / 0 / 1 |
| **Preselected primary pair** | **36** | **24 / 5 / 7** | **23 / 4 / 9** |
| PHerc0500P2, fragment | 19 | 14 / 2 / 3 | 14 / 2 / 3 |
| PHerc0211, scroll | 20 | 20 / 0 / 0 | 19 / 0 / 1 |
| **All four objects** | **75** | **58 / 7 / 10** | **56 / 6 / 13** |

Five of 80 scheduled cases lacked a required public object and were left out without substitution. The variant had removed all four known mistakes on the 196 development sites with ordered references. It underperformed the practical target here. On the primary pair it covered 75% of sites with 85.19% agreement. The targets were 80% and 95%. Keeping the 27 strongest original scores also gave 23 agreements. Within each of the four objects, the percentage of accepted suggestions that agreed did not change. The original method remains the default.

| Additional scrolls without a listed centreline for the chosen scan | Available | Original | Two-scale variant |
|---|---:|---:|---:|
| PHerc0306B | 22 | 16 / 2 / 4 | 13 / 2 / 7 |
| PHerc0343 | 19 | 10 / 2 / 7 | 7 / 2 / 10 |
| PHerc0841 | 2 | 2 / 0 / 0 | 2 / 0 / 0 |
| **Together** | **43** | **28 / 4 / 11** | **22 / 4 / 17** |

Eight of 51 candidates on these three scrolls failed a predeclared 0.90 central registration correlation requirement and were not replaced. Our original method on these cubes gave 74.4% coverage and 87.5% agreement. Both missed the targets. Only two positions on PHerc0841 were evaluable, fewer than the required four. **All four source grids here were wound the same way.** For someone who has those grids, a fixed reversal would agree on all 43 sites, including all 32 sites with a suggestion. The first study is separate. Its two scrolls had 39 agreements from 39 suggestions and its two fragments had 19 from 26. The difference between types of material is descriptive.

## Check the records

From the repository root run these commands with Python 3.12. They use the standard library only. Every decision is available, including four accepted errors on the new scrolls. The [first plan](evidence/rettifica/PIANO.md) and [second plan](evidence/riprovare/PROTOCOLLO-ROTOLI.md) are preserved in Italian, along with the independent [first audit](evidence/rettifica/confronto/README.md) and [second audit](evidence/ROTOLI.md).

~~~sh
python -B evidence/riprovare/recheck.py
python -B evidence/riprovare/judge_extra.py
python -B evidence/riprovare/verify_extra.py
~~~

To reconstruct both input sets from public data, use Python 3.12 with NumPy 2.3.5 and Pillow 13.0.0. Use a single BLAS thread for the reference comparisons. The two explicit download commands fetch about 478 MB total. Use new output paths. The original numerical reports stay unchanged. See the [first acquisition guide](evidence/conferma/PROVENIENZA.md) and [second acquisition guide](evidence/esterni/PROVENIENZA.md) for all sources and licences.

~~~sh
python -B evidence/conferma/ricostruisci.py run_one --download --reselect
python -B evidence/conferma/independent_check.py run_one
python -B evidence/riprovare/blind.py run_one/anonimi run_one/predictions.json --check-every
python -B evidence/riprovare/judge.py --predictions run_one/predictions.json --references run_one/riferimenti.json
python -B evidence/esterni/ricostruisci.py run_two --download --reselect
python -B evidence/esterni/independent_check.py run_two
python -B evidence/riprovare/blind_extra.py run_two/anonimi run_two/predictions.json
python -B evidence/riprovare/judge_extra.py --predictions run_two/predictions.json --references run_two/riferimenti.json
~~~

These commands test the original single-cube method, kept byte-identical in the evaluation folder for reproducibility. The nine-vote tool has separate tests on 13 small surfaces as described in the [main guide](README.md). Rotations, reflections and portability comparisons do not increase the number of independent objects. A signal near the threshold may differ across numerical platforms.

## Two separate checks on the input

The browser [structure warning](noise/README.md) asks whether local gradients have an obvious main direction. It changes no predicted signs, scores or abstentions in the tables. The rule was calibrated with artificial volumes and triggered on 1 of 118 CT samples. In a separate check, 64 of 64 random volumes triggered it. All 24 tests of strongly directional noise escaped the warning, including eight that passed the ordering checks. Always inspect the image.

The local command line tools accept [--require-chunks](CHUNKS.md). Missing CT chunks in unsharded local stores may otherwise be silently replaced by fill values. This option checks availability, which is different from checking contents or geometry. Do not select it when omitted chunks are intentional.

## Why these checks matter for use

* Inspect whether the cube contains a real, coherent sheet. Even a high score can be a false signal, including in random noise.
* Use existing verified layer order whenever available. Consider this a local second opinion in its absence. An abstention is a request for inspection. It does not identify a blank page.
* Avoid extrapolating from small, regular patches to folds, worn fragments or an entire scroll. The method gives an orientation hypothesis. It cannot certify legibility or discover a letter by itself.
