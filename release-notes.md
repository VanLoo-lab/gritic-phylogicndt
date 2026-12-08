# gritic-phylogicndt release notes

## Do you need to rerun anything?

| If you ran | With | What was wrong or has changed |
| --- | --- | --- |
| 0.1.3 or earlier | `--impute` on one sample | Mutations were counted twice. |
| 0.1.3 or earlier | `--impute` on several samples with `calc_ccf` | A mutation whose CCF could not be calculated in one sample was given CCF 0 there. |
| 0.1.3 or earlier | re-clustering a `mut_ccfs.txt` table with `post-clustering` | Mutations left out of the new fit could keep an old cluster number. |
| 0.1.1 or earlier | `calc_ccf` and an allele copy number that is a fraction below 1, as is common in PURPLE data | Mutation CCFs tended to be too low, usually slightly but by 0.2 or more for some, because the calculation allowed for the mutation being in cells that had lost the allele. Clusters can change. |
| 0.1.0 | `calc_ccf` and high-depth or amplified mutations | Some were left out of the fit. |

`calc_ccf` and `post-clustering` are values of `--maf_input_type`.

## 0.1.4

### Changed

- Copy numbers are compared with CCF bins without a rounding tolerance. For example, `0.09999999999999998` stops at CCF 0.09 rather than 0.10. Values with up to four decimal places are unaffected.
- Duplicate rows for a mutation that disagree are an error. Previously the first usable row was kept. Identical rows still count once.
- Two samples with the same `sample_id` are an error.
- Negative, fractional or unreadable read counts are an error in precomputed-histogram and `mut_ccfs.txt` input.

### Fixed

- `--impute` on a single sample no longer counts mutations twice.
- With `calc_ccf` and several samples, a mutation whose CCF cannot be calculated in one sample is left out of all of them, including `<patient>.unclustered.txt`. Previously `--impute` gave it a CCF of 0 in that sample. A CCF cannot be calculated when a copy number or read count is missing, both allele copy numbers are zero, or the copy number is too small for any CCF bin.
- Re-clustering a `mut_ccfs.txt` table no longer gives left-out mutations an old cluster number or fails with `KeyError`.
- A run with only one usable mutation stops with a clear message.
- `Patient.preprocess_samples()` can be run again after adding a sample.
- The header of `<cohort>.log_odds.tsv` from `LeagueModel` matches its columns, so reading the file by column name gives the right values. Column positions are unchanged, and rows no longer end with a tab.

### Removed

- `calc_ccf.ccf_dist_from_params`, `Patient.make_ND_histogram` and `BuildTree.ClusteringResults`.

## 0.1.3

### Changed

- Read counts such as `2.9`, `-0.5` or `.` are an error. Rows with empty or `NA` counts are still skipped.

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
- Result tables are written only when complete.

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
