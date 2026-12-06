# gritic-phylogicndt release notes

## Changes since Broad PhylogicNDT `e47fb07` through 0.1.0

This release reconstructs the GRITIC fork at `17788b8` from Broad’s Python 2 source at `e47fb07`. If you generated cancer cell fraction (CCF) histograms with `calc_ccf` for mutations with fractional major-allele copy number, regenerate those histograms from the read counts and rerun clustering to pick up the correction. Existing histogram files retain their original probabilities. [Broad source revision](https://github.com/broadinstitute/PhylogicNDT/tree/e47fb0765d20892f4d19191cca0c407c21abd50b) · [Revisions used by the patch](reconstruct.py)

### Updating an existing run command

| In scripts written for Broad PhylogicNDT | With gritic-phylogicndt 0.1.0 |
| --- | --- |
| `python PhylogicNDT.py Cluster -i CASE -sif CASE.sif` | Run `gritic-phylogicndt Cluster -i CASE -sif CASE.sif`. Use `python -m gritic_phylogicndt` to select the interpreter explicitly. |
| Imports such as `from data.Patient import Patient` | Use `from gritic_phylogicndt.data.Patient import Patient`. The analysis tools, data readers, output writers and utilities share the `gritic_phylogicndt` namespace. |
| Running from a source checkout and looking beside `PhylogicNDT.py` for the log | Run from a writable analysis directory. The command writes `phylogicndt.log` there alongside the results. |
| Providing ABSOLUTE `.RData` files | Mutation histograms can still be imported with `Rscript` on the path. Export copy-number segments as an ABSOLUTE `.segtab.txt` or another supported tab-delimited segment table. |

- The installed command provides `Cluster`, `BuildTree`, `CellPopulation`, `GrowthKinetics`, `PhylogicSim`, `Timing` (also `SinglePatientTiming`) and `LeagueModel`. Running it without a subcommand prints help and exits successfully. Python callers can use `gritic_phylogicndt.cli.main(argv)`. Importing the CLI leaves the caller’s arguments and logging configuration alone and loads analysis modules only when dispatched.
- The shared `--seed` option initializes both Python’s and NumPy’s random generators. This extends seeded execution to simulation, timing and cohort ranking. Python 2 and Python 3 can produce different draws from the same seed.

### Mutation input and clustering

- `Cluster -s` honors `--maf_input_type` for samples given on the command line, including `calc_ccf`. Sample information files can contain blank rows. The mutation-table reader skips leading blank lines and comments and reports an error if it reaches the end of the file before the header. The default blacklist path for Python callers now resolves to the packaged SNV blacklist.
- Precomputed CCF histograms can be used when either read count is missing. The minimum-depth filter applies when both counts are available. Direct `TumorSample` construction now uses the CLI default of 8 reads. Python callers can pass `min_coverage=None` to disable this filter.
- Allele-specific copy numbers from `local_cn_a1` and `local_cn_a2` survive clustering output and reload through the `Allelic_CN_minor` and `Allelic_CN_major` columns. Missing copy numbers stay missing. When calculating CCFs from counts, rows with non-finite allele copy numbers are skipped with a warning. For fractional major-allele copy number, `calc_ccf` now clears the entire infeasible tail of the second subclonal histogram component before normalization.
- The Dirichlet-process sampler uses SciPy’s vectorized `logsumexp` to calculate marginal likelihoods and normalize the prior-weighted histogram across each sample’s CCF bins. These reductions replace row-by-row Python calls and the optional `sselogsumexp` implementation. Regression tests compare both the reductions and seeded cluster assignments with the row-wise calculation. Fitting the concentration prior skips zero-probability bins before taking logarithms.
- `Cluster --grid_size` now reaches the patient and sample objects. Rebinning, offsets between samples’ histograms and conversion of peak bins to CCF use the configured grid. The standard input and output tables use 101 bins. Use the default 101-bin grid with `--maf_input_type calc_ccf`.
- After fitting, a single reassignment pass considers events set aside in **any** sample, including low-depth mutations, indels held out of fitting and copy-number events. For an event observed in every sample, it combines the overlap with each cluster’s CCF distributions across samples and records the chosen cluster and its sample-specific CCF distribution. An event blacklisted in any sample is excluded. Events missing from a sample or incompatible with every cluster appear in `<patient>.unclustered.txt` for the samples where they were observed.

### Trees, cell populations and growth rates

- Standalone `CellPopulation` uses the same sample and cluster readers and blacklist threshold as `BuildTree`. It reads the named `edges` column from the first posterior tree in `-t`, skips the synthetic edge above the root, and uses that tree for both sampling and the report. It honors `--seed` and `-ni` and writes constrained CCFs, abundances and the abundance trace across samples.
- The `likelihood` column in `<patient>_build_tree_posteriors.tsv` contains a JSON array of numbers, including when the sampler produces NumPy scalars. HTML reports always show the most frequent tree, even for short runs. Additional trees appear in the selector when they occur in at least 10 posterior iterations. Tree and cell-population reports can be generated without a `.cnvs.txt` file.
- CCF summaries round the mean to two decimal places, with exact halfway values rounded up. Report abundance sampling uses integer CCF bins, and embedded pie charts are written as PNG regardless of the local Matplotlib save format.
- `GrowthKinetics` uses the sampling times supplied with `-t` when estimating rates from an abundance trace. Omit `-t` for equally spaced samples or `-w` for constant tumor burden. The fit requires at least two samples and one value per sample for each supplied option. Cluster IDs can be nonconsecutive. Growth-rate plots use a density histogram with a kernel density estimate and close the figure after writing it.

### Timing, cohort rankings and simulation

- `Timing -s` and `SinglePatientTiming -s` accept samples directly using the timing model’s 101-bin grid. Segment processing and timing round allelic copy numbers halfway between integers away from zero, preserving the Python 2 rule. For example, 2.5 rounds to 3 when calling a gain. Timing processes supporting mutations in a stable order for seeded runs.
- `LeagueModel` combines per-patient comparison TSVs into `<cohort>.comparisons.tsv` with one header and intact row boundaries, including when an input lacks a final newline. The command and notebook interface both replace the combined file after parsing succeeds and save the fitted model as a Python 3 pickle. Event selection breaks equal frequencies by event name. Within a simulated season, events with equal scores are shuffled into distinct ranks. Stable sample and event ordering makes seeded rankings reproducible across Python hash seeds.
- `PhylogicSim` generates trees with current NetworkX interfaces. The generated sample information file records each sample’s own purity and the absolute path to its mutation file. For Python callers, `make_sim_ccfs_1D` takes per-mutation copy numbers and multiplicities derived from the supplied segments or the built-in hg19 profile. The unused `mult_ar` argument and `cn_dist_unused` entry in the simulation parameter table have been removed.

### Installation and development

- The Python 2 Dockerfile and `req` file have been replaced by a Hatchling build for Python 3.13 or later. Runtime minimums are NumPy 2.3, pandas 2.3, SciPy 1.15, scikit-learn 1.7, NetworkX 3.5, Matplotlib 3.11, seaborn 0.13 and intervaltree 3.1. The intervaltree requirement excludes 3.2.0. The wheel includes the blacklist, driver-gene list, cytobands, both HTML templates and the R histogram extractor. [Package requirements](pyproject.toml)
- The public source distribution contains the MIT-licensed patch and build code. During wheel creation the backend verifies the upstream archive, applies the VCDIFF with `pyxdelta`, and verifies the reconstructed archive. Hatchling builds the installed application from the fork’s own configuration and includes its Broad license. [Installation](README.md#install) · [Licensing](README.md#licence)
- Development snapshots used the distribution name `PhylogicNDT`, including versions 2.0.0 and 2.0.1. The renamed `gritic-phylogicndt` distribution starts at 0.1.0. For Python callers, `NDHistogram.items()` replaces `iteritems()`. The obsolete `Event_Pair` class and `ClusteringResults._create_from_dict` helper have been removed.
- The example analysis and simulation notebooks run the installed package with their Python 3 kernel’s interpreter. The fork adds regression tests for the CLI and bundled resources, clustering numerics, copy-number handling, model reproducibility, report formats and an end-to-end clustering, tree, cell-population, growth and timing workflow.
