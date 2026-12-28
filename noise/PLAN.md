# Lamina structure warning · Fixed evaluation plan

This local plan is dated 28 December 2026. Earlier work examined scores and orientation results on the 75 confirmation cubes. Neither those data nor the 43 additional cubes were used for selection of the structure warning. Only synthetic controls were used to set the threshold. This check is descriptive and is separate from tests of orientation accuracy.

## Fixed warning

Compute the same 3 by 3 tensor as the initial raw CT step in Lamina. Use centred differences after separable [1, 2, 1] smoothing and pool gradient outer products at even indices 4 through 122 inclusive on each axis. Order its eigenvalues largest first. The gap is (largest − second largest) / trace, or zero when the trace vanishes. Issue a separate advisory exactly when gap < 0.10. Never use this advisory to change an orientation, suppress a returned prediction or modify either of the original warnings.

The candidate 0.10 was retained after checking synthetic data. Under a tensor consisting of isotropic noise plus one directional component, this ratio is the trace fraction contributed by that component. A value of 0.10 corresponds to 40%, 30%, 30% of total gradient energy in the three eigendirections in that simplified model. No claim is made that this model always fits a real CT cube.

The largest gap among the 112 isotropic noise controls was 0.04969 rounded up. The smallest among four strong fibrous phantoms was 0.19265 rounded down. Low-contrast phantoms with amplitude 8 against white noise of standard deviation 18 were all below 0.10. Increasing amplitude to 12 brought all four above it. This is a conservative prompt for inspection. Anisotropically filtered random fields, steps or gradients can have high values even in the absence of sheets. A low value can also reflect conflicting sheet orientations.

| Frozen record | SHA-256 |
| --- | --- |
| structure.js | 38df25ec34627aeebdc8a2e92ec3865613f85628685ba8d3c4f632979c253581 |
| synthetic.py | 0692dbccf63682be1439908d7d7709b4acbec037ab5180abe8e44d26974025d1 |
| probe.cjs | 98d33a4f2ba0192899244b5549443c3bba2638f171fe0ccc6cf76585cf05d519 |
| synthetic.json | 86da2d8de55e186f7f821fd536fd1e32b4b6adef6145c4cdf5e42afca4391443 |
| phantoms.json | 84db72f51ddd6b9a12ebd9f054f7cd4de17bf5cf0619fd05bd51bc02de779846 |

## Evaluation

Use only 75 unlabelled NPY cubes from the first collection and 43 unlabelled NPY cubes from the second. Enumerate local files for loading only. No path, ID, position, source object or other metadata enters either algorithm. Validate shape, type and uniqueness. Use the fixed WebAssembly release to count how many new warnings occur on already weak scores and on scores at or above the existing 0.003 threshold. Record the distributions and timings per collection and pooled, including the median and 95th percentile. Time five structure calls per block, alternating before and after the main estimator on successive blocks. Use the median per block and a single main estimator call. Warm up on synthetic data. Exclude file I/O and checksums from timings.

This evaluation measures how often an advisory would appear and the extra computation. No labels are examined. It cannot measure specificity for real papyrus, orientation accuracy, improved reading or the probability that a sheet is present. Keep the software and threshold fixed after observing the counts, and report adverse results as well.
