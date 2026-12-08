# gritic-phylogicndt release notes

## 0.1.4

- `calc_ccf` now determines the inclusive subclonal-deletion bin cutoff directly against the 101-bin grid without boundary tolerance, and removes the unused `ccf_dist_from_params` helper.
- Mutations whose CCF calculation fails in any sample (missing or non-finite copy number, missing read counts, zero total copy number, or positive copy number below grid resolution) are now blacklisted across all samples rather than imputed as CCF 0 under `--impute`.
- Within each sample's mutation table, matching duplicate rows for the same variant now count once while conflicting duplicates report an error naming both input lines and the differing fields. Clustering now requires at least two distinct eligible mutations after filtering and sample concordance.
- Reference and alternate read counts are now parsed directly as exact nonnegative integers using `Decimal` across `calc_ccf`, precomputed (`tab`), and post-clustering tables (preserving integers above `2**53` and rejecting negative, fractional, non-finite, or unparseable counts). Missing required alt/ref count columns in `calc_ccf` mode raise explicit `KeyError` messages.
- Sample information files (`.sif`) and `Patient` now reject duplicate `sample_id` values across `Cluster`, `BuildTree`, `CellPopulation`, and `Timing`. `Patient.preprocess_samples()` now resets prior concordance and obsolete imputations cleanly without duplicating single-sample `--impute` inputs, `ClusterEngine` resets stale cluster assignments on re-clustering, `Patient._make_ND_histogram()` raises `RuntimeError` if called before preprocessing, and dead legacy code (`Patient.make_ND_histogram`, `BuildTree.ClusteringResults`) has been removed.
- The 0.1.4 patch installer builds a wheel containing the updated fork.

## 0.1.3

- `calc_ccf` now builds its 101-bin grid as `k / 100` (matching the table schema) and snaps 1-ULP boundary roundoff near `AF = 1` so exact copy-number endpoints at unit purity keep their probability mass.
- `--maf_input_type calc_ccf` now validates read counts as finite nonnegative integers before converting (rejecting negative fractions such as `-0.5`, non-integers such as `2.9`, and `inf` with row-specific errors), keeps stored mutation counts consistent with the columns used for CCF calculation, and skips rows whose positive copy number has no supported bin on the 101-bin CCF grid with a warning.
- `Cluster` now reports a clear error when no eligible mutations remain after filtering or multi-sample concordance instead of failing with an `IndexError`.
- The 0.1.3 patch installer builds a wheel containing the updated fork.

## 0.1.2

- `calc_ccf` now evaluates its Beta density and binomial multiplicity weights in log space so high-depth and amplified mutations no longer underflow to `NaN` histograms during `--maf_input_type calc_ccf` clustering.
- For fractional allele copy numbers below `1` (subclonal deletions), `calc_ccf` now retains only the copy-retaining component up to and including `CCF = local_cn`, dropping the biologically impossible zero-copy component.
- `--maf_input_type calc_ccf` now requires finite sample purity in `(0, 1]` and nonnegative allele copy numbers and read counts. Rows with zero copy number on both alleles (`local_cn_a1 = 0`, `local_cn_a2 = 0`) are skipped with a row-specific warning, matching the handling of non-finite copy numbers.
- The 0.1.2 patch installer builds a wheel containing the updated fork.

## 0.1.1

- `Cluster` now accepts only the standard 101-bin cancer cell fraction (CCF) grid, from 0 to 1 in steps of 0.01. Omit `--grid_size` or pass `--grid_size 101`. Runs that previously requested another grid size should be repeated on the standard grid. The old interpolation could lose probability mass and write rows shorter than their headers.
- Precomputed CCF histograms must have all 101 bin coordinates and finite, nonnegative probabilities with total mass within 0.001 of one. Malformed rows and incompatible grids now produce an error before clustering. The interval writer checks the histogram and limits its search to the available bins. Each CCF table is published only after all its rows pass validation.
- Large clusters now retain unit probability mass when their CCFs are summarized. For events timed before whole-genome doubling, the timing model prevents rounding from producing negative probabilities.
- The 0.1.1 patch installer builds a wheel containing the corrected fork.
- Source builds preserve CRLF metadata header boundaries and enforce agreement between the declared dynamic fields and installer metadata. Upstream reconstruction failures identify the local clone setting. The release procedure verifies the same candidate SHA-256 against its matching installer revision on each intended platform.

## 0.1.0

Changes since Broad PhylogicNDT `e47fb07`.

### Updating an existing run command

| In scripts written for Broad PhylogicNDT | With gritic-phylogicndt 0.1.0 |
| --- | --- |
| `python PhylogicNDT.py Cluster -i CASE -sif CASE.sif` | Run `gritic-phylogicndt Cluster -i CASE -sif CASE.sif`. Use `python -m gritic_phylogicndt` to select the interpreter explicitly. |
| Imports such as `from data.Patient import Patient` | Use `from gritic_phylogicndt.data.Patient import Patient`. The analysis tools, data readers, output writers and utilities now share the `gritic_phylogicndt` namespace. |
| Running from a source checkout and looking beside `PhylogicNDT.py` for the log | Run from a writable analysis directory. The command now writes `phylogicndt.log` there alongside the results. |
| Providing ABSOLUTE `.RData` files | Mutation histograms can still be imported with `Rscript` on the path. Export copy-number segments as an ABSOLUTE `.segtab.txt` or another supported tab-delimited segment table. |

- The installed command provides `Cluster`, `BuildTree`, `CellPopulation`, `GrowthKinetics`, `PhylogicSim`, `Timing` (also `SinglePatientTiming`) and `LeagueModel`. Running it without a subcommand now prints help and exits successfully. Python callers can use `gritic_phylogicndt.cli.main(argv)`. The CLI now loads the selected analysis module at dispatch. Importing the CLI leaves the caller’s arguments and logging configuration alone.
- The shared `--seed` option now initializes both Python’s and NumPy’s random generators. This extends seeded execution to simulation, timing and cohort ranking. Python 2 and Python 3 can produce different draws from the same seed.

### Mutation input and clustering

- `Cluster -s` now honors `--maf_input_type` for samples given on the command line, including `calc_ccf`. The sample information file reader now skips blank rows. The mutation-table reader skips leading blank lines and comments and reports an error if it reaches the end of the file before the header. The default blacklist path for Python callers now resolves to the packaged SNV blacklist.
- The reader now accepts precomputed CCF histograms when either read count is missing. The minimum-depth filter applies when both counts are available. Direct `TumorSample` construction now uses the CLI default of 8 reads. Python callers can pass `min_coverage=None` to disable this filter.
- Allele-specific copy numbers from `local_cn_a1` and `local_cn_a2` now survive clustering output and reload through the `Allelic_CN_minor` and `Allelic_CN_major` columns. Missing copy numbers stay missing. When calculating CCFs from counts, rows with non-finite allele copy numbers are skipped with a warning. For fractional major-allele copy number, `calc_ccf` now clears the entire infeasible tail of the second subclonal histogram component before normalization.
- The Dirichlet-process sampler now uses SciPy’s vectorized `logsumexp` to calculate marginal likelihoods and normalize the prior-weighted histogram across each sample’s CCF bins. These reductions replace row-by-row Python calls and the optional `sselogsumexp` implementation. Regression tests compare both the reductions and seeded cluster assignments with the row-wise calculation. The concentration-prior fit now skips zero-probability bins before taking logarithms.
- `Cluster --grid_size` now reaches the patient and sample objects. Rebinning, offsets between samples’ histograms and conversion of peak bins to CCF use the configured grid. The standard input and output tables use 101 bins. Use the default 101-bin grid with `--maf_input_type calc_ccf`.
- After fitting, a single reassignment pass now considers events set aside in **any** sample, including low-depth mutations, indels held out of fitting and copy-number events. For an event observed in every sample, it combines the overlap with each cluster’s CCF distributions across samples and records the chosen cluster and its sample-specific CCF distribution. An event blacklisted in any sample is excluded. Events missing from a sample or incompatible with every cluster appear in `<patient>.unclustered.txt` for the samples where they were observed.

### Trees, cell populations and growth rates

- Standalone `CellPopulation` now uses the same sample and cluster readers and blacklist threshold as `BuildTree`. It reads the named `edges` column from the first posterior tree in `-t`, skips the synthetic edge above the root, and uses that tree for both sampling and the report. It honors `--seed` and `-ni` and writes constrained CCFs, abundances and the abundance trace across samples.
- The `likelihood` column in `<patient>_build_tree_posteriors.tsv` now contains a JSON array of numbers, including when the sampler produces NumPy scalars. HTML reports now show the most frequent tree even for short runs. Additional trees appear in the selector when they occur in at least 10 posterior iterations. Tree and cell-population reports can be generated without a `.cnvs.txt` file.
- When rounding the mean CCF to two decimal places, summaries now round exact halfway values up. Report abundance sampling uses integer CCF bins, and embedded pie charts are written as PNG regardless of the local Matplotlib save format.
- `GrowthKinetics` now uses the sampling times supplied with `-t` when estimating rates from an abundance trace. Omit `-t` for equally spaced samples or `-w` for constant tumor burden. The fit requires at least two samples and one value per sample for each supplied option. Cluster IDs can be nonconsecutive. Growth-rate plots use a density histogram with a kernel density estimate and close the figure after writing it.

### Timing, cohort rankings and simulation

- `Timing -s` and `SinglePatientTiming -s` now accept samples directly using the timing model’s 101-bin grid. Segment processing and timing round allelic copy numbers halfway between integers away from zero, preserving the Python 2 rule. For example, 2.5 rounds to 3 when calling a gain. Timing processes supporting mutations in a stable order for seeded runs.
- When `LeagueModel` combines per-patient comparison TSVs into `<cohort>.comparisons.tsv`, it now preserves row boundaries even when an input lacks a final newline. The combined file has one header. The command and notebook interface both replace the combined file after parsing succeeds and save the fitted model as a Python 3 pickle. Event selection breaks equal frequencies by event name. Within a simulated season, events with equal scores are now shuffled into distinct ranks. Stable sample and event ordering makes seeded rankings reproducible across Python hash seeds.
- `PhylogicSim` now uses the current NetworkX interfaces for tree generation. The generated sample information file now records each sample’s own purity and the absolute path to its mutation file. For Python callers, `make_sim_ccfs_1D` takes per-mutation copy numbers and multiplicities derived from the supplied segments or the built-in hg19 profile. The unused `mult_ar` argument and `cn_dist_unused` entry in the simulation parameter table have been removed.

### Installation and Python compatibility

- The package now installs with pip or uv on Python 3.13 or later. Runtime minimums are NumPy 2.3, pandas 2.3, SciPy 1.15, scikit-learn 1.7, NetworkX 3.5, Matplotlib 3.11, seaborn 0.13 and intervaltree 3.1. The intervaltree requirement excludes 3.2.0. The wheel includes the blacklist, driver-gene list, cytobands, both HTML templates and the R histogram extractor. [Package requirements](pyproject.toml)
- The public source distribution contains the MIT-licensed patch and build code. Broad’s licence covers the installed application. [Installation](README.md#install) · [Licensing](README.md#licence)
- Python callers now use `NDHistogram.items()` in place of `iteritems()`. The obsolete `Event_Pair` class and `ClusteringResults._create_from_dict` helper have been removed.
- The example analysis and simulation notebooks now run the installed package with their Python 3 kernel’s interpreter.
