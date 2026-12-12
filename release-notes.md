# gritic-phylogicndt release notes

## Do you need to rerun anything?

| If you ran | With | What to do |
| --- | --- | --- |
| 0.1.3 or earlier | `--impute` on one sample | Rerun `Cluster` from the original mutation inputs. Older runs counted mutations twice, and re-clustering their `mut_ccfs.txt` can carry those duplicates into the new fit. |
| 0.1.3 or earlier | `--impute` on several samples with `calc_ccf` | Rerun from the original inputs if a mutation was skipped in one sample but had an eligible observation in another. Older runs could impute it as CCF 0 in the first sample. Version 0.1.4 excludes it across the patient. |
| 0.1.3 or earlier | re-clustering a `mut_ccfs.txt` table with `post-clustering` | Repeat the fit in 0.1.4 to clear old cluster numbers from mutations excluded from the new fit. |
| 0.1.3 or earlier | `LeagueModel` followed by an analysis that read `<cohort>.log_odds.tsv` by column name | Repair the header and rows as described below, then repeat the downstream analysis. The existing model fit can be reused. |
| 0.1.1 or earlier | `calc_ccf` and an allele copy number between 0 and 1, as is common in PURPLE data | Recompute CCFs and rerun clustering. The correction for cells that lost the allele can shift a mutation's estimated CCF in either direction and change its cluster assignment. |
| 0.1.0 | `calc_ccf` and high-depth or amplified mutations | Rerun from the original mutation inputs if these mutations were left out of the fit. |
| 0.1.0 | `Cluster` with a nonstandard `--grid_size` | Rerun with `--grid_size 101`. Older runs using other grid sizes could write malformed CCF tables. |

`calc_ccf` and `post-clustering` are values of `--maf_input_type`.

To repair an older `LeagueModel` log-odds TSV, keep the six data columns in their existing order and remove the trailing tab from each data row. Use the following tab-separated header.

```text
cohort	event	perm_run	log_odds_early	event_split	type
```

## 0.4.12

This release updates the package version from 0.4.10 to 0.4.12 solely to synchronize its version number with the rest of the GRITIC suite. There are no functional changes from 0.4.10.

## 0.4.10

This release updates the package version from 0.4.8 to 0.4.10 solely to synchronize its version number with the rest of the GRITIC suite. There are no functional changes from 0.4.8.

## 0.4.8

This release updates the package version from 0.4.7 to 0.4.8 solely to synchronize its version number with the rest of the GRITIC suite. There are no functional changes from 0.4.7.

## 0.4.7

This release updates the package version from 0.4.6 to 0.4.7 solely to synchronize its version number with the rest of the GRITIC suite. There are no functional changes from 0.4.6.

## 0.4.6

This release updates the package version from 0.4.5 to 0.4.6 solely to synchronize its version number with the rest of the GRITIC suite. There are no functional changes from 0.4.5.

## 0.4.5

This release updates the package version from 0.1.4 to 0.4.5 solely to synchronize its version number with the rest of the GRITIC suite. There are no functional changes from 0.1.4.

## 0.1.4

### Changed

- Copy numbers are compared with CCF bins without a rounding tolerance. For example, `0.09999999999999998` stops at CCF 0.09 rather than 0.10. Values with up to four decimal places are unaffected.
- When loading original mutation counts or precomputed CCF histograms, matching rows for the same mutation in one sample count once. Conflicting rows are an error. Previously the first usable row was kept. The `post-clustering` reader still expects one row per sample and mutation in `mut_ccfs.txt`.
- Two samples with the same `sample_id` are an error.
- Negative, fractional or unreadable read counts are an error in precomputed-histogram and `mut_ccfs.txt` input.

### Fixed

- A single-sample `--impute` run now counts each eligible mutation once when starting from the original mutation inputs.
- With `calc_ccf`, a mutation skipped because of missing or non-finite copy number, missing read counts, zero copy number on both alleles, or a fit with no supported CCF bin at very low copy number is excluded across the patient, including from `<patient>.unclustered.txt`. Previously, if another sample had an eligible observation, `--impute` could give the skipped mutation a CCF of 0 in the affected sample. Errors that stopped the run during validation never reached imputation.
- Re-clustering a `mut_ccfs.txt` table no longer gives left-out mutations an old cluster number or fails with `KeyError`.
- A run with only one usable mutation stops with a clear message.
- `Patient.preprocess_samples()` can be run again after adding a sample.
- The header of `<cohort>.log_odds.tsv` from `LeagueModel` matches its columns, so reading the file by column name gives the right values. Column positions are unchanged, and rows no longer end with a tab.

### Removed

- `calc_ccf.ccf_dist_from_params`, `Patient.make_ND_histogram` and `BuildTree.ClusteringResults`.

## 0.1.3

### Changed

- In `calc_ccf` input, read counts such as `2.9`, `-0.5` or `.` are an error. Rows with empty or `NA` counts are skipped. In 0.1.3, precomputed histograms could still load with missing counts, and a supplied count such as `2.9` could be truncated to `2`.

### Fixed

- At purity 1, rounding error no longer drops the CCF bin equal to a mutation's copy number.
- A copy number too small for any CCF bin skips the mutation with a warning instead of stopping the run.
- A run with no usable mutations gives a clear error instead of `IndexError`.
- When a table has both `t_alt_count` and `observed_alt`, the output and the depth filter use the same count as the CCF calculation.

## 0.1.2

### Changed

- For an allele with a copy number between 0 and 1, `calc_ccf` no longer allows for the mutation being in cells that have lost the allele. CCFs and clusters can differ from earlier releases.
- Mutations with zero copy number on both alleles are skipped with a warning.
- Purity outside (0, 1], or a negative copy number or read count, is an error.

### Fixed

- High-depth and amplified mutations no longer stop a `calc_ccf` run.

## 0.1.1

### Changed

- `--grid_size` must be 101. Other sizes wrote malformed tables.
- CCF histograms must have all 101 bins, no negative or non-numeric values and a total within 0.001 of 1. Invalid histograms are an error. Previously some were skipped with a warning.
- `Cluster` publishes each CCF output table after all its rows have been written. `Timing` writes its TSVs directly, so an interrupted run can leave a partial timing table.

### Fixed

- CCF distributions of very large clusters sum to 1.
- `Timing` no longer produces slightly negative probabilities for losses before whole-genome doubling.

## 0.1.0

First release of the GRITIC fork, based on Broad PhylogicNDT `e47fb07`. It needs Python 3.13 or later and installs with pip or uv. Broad's licence covers the installed application. [Installation](README.md#install) · [Licensing](README.md#licence)

### Upgrading from Broad PhylogicNDT

| Broad PhylogicNDT | gritic-phylogicndt |
| --- | --- |
| `python PhylogicNDT.py Cluster ...` | `gritic-phylogicndt Cluster ...` or `python -m gritic_phylogicndt Cluster ...` |
| `from data.Patient import Patient` | `from gritic_phylogicndt.data.Patient import Patient` |
| Log written beside `PhylogicNDT.py` | `phylogicndt.log` written to the directory you run from |
| Copy-number segments read from `.RData` | Export an ABSOLUTE `.segtab.txt` or another tab-delimited segment table. Mutations can still be read from `.RData` if `Rscript` is available. |
| Docker install | pip or uv. The `Dockerfile` has been removed. |

### Changed

- The same seed does not reproduce Python 2 results, because Python 3 draws different random numbers.
- Low-depth mutations, indels and copy-number events are assigned to clusters whichever sample set them aside, not only the first. Blacklisted events are excluded, and events that cannot be placed are listed in `<patient>.unclustered.txt`.
- HTML reports show the most common tree and any sampled at least 10 times, instead of every sampled tree.
- `--seed` also applies to `Timing`, `PhylogicSim` and `LeagueModel`.
- Creating a `TumorSample` directly applies the 8-read minimum depth. Pass `min_coverage=None` to turn it off.
- `NDHistogram.iteritems()` is renamed to `items()`.
- `make_sim_ccfs_1D` requires per-mutation copy numbers and multiplicities.

### Fixed

- `calc_ccf` no longer leaves excess probability above the cutoff for fractional major-allele copy numbers. This can change the number of clusters.
- `mut_ccfs.txt` reports allele copy numbers instead of `nan`.
- Standalone `CellPopulation` and `Timing -s` run.
- `GrowthKinetics` uses the times given with `-t`, which were ignored.
- `LeagueModel` no longer favours one of the events tied on points in a simulated season. Tied events now take consecutive ranks in random order.
- `Cluster -s` applies `--maf_input_type`.
- `Cluster` accepts blank lines in the sample file and comment lines at the top of a mutation table.
- Precomputed histograms load when a read count is missing.
- Tree reports no longer require a `.cnvs.txt` file.
- `PhylogicSim` writes correct file paths and each sample's own purity to its sample file.

### Removed

- `Event_Pair` and the `mult_ar` argument of the simulation functions.
