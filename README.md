# gritic-phylogicndt

This package installs the GRITIC fork of PhylogicNDT for use in `gritic-pipeline`. [Release notes](release-notes.md)

## Install

Use Python 3.13 or newer. Installing from source also requires Git. From a checkout of this repository, run one of the following in the intended environment.

```sh
python -m pip install .
# or
uv pip install .
```

To install directly from the GitHub repository, use either command below.

```sh
python -m pip install 'git+https://github.com/VanLoo-lab/gritic-phylogicndt.git'
# or
uv pip install 'git+https://github.com/VanLoo-lab/gritic-phylogicndt.git'
```

Run `gritic-phylogicndt Cluster --help` to check the installation. The Python import is `gritic_phylogicndt`.

The first source build downloads the required revision of Broad’s PhylogicNDT. For an offline build, set `GRITIC_PHYLOGICNDT_UPSTREAM` to the absolute path of a local PhylogicNDT clone containing that revision and make the Python build and runtime dependencies available locally. A cached wheel can be installed directly.

## Licence

The patch source distribution is available under the [MIT licence](LICENSE).

Broad’s licence covers the original PhylogicNDT source. As an end user, you may modify that source only for your own non-commercial research. Redistribution of PhylogicNDT or a modified copy requires prior written permission from Broad. Publications using its results must include appropriate attribution. [PhylogicNDT licence and citation](https://github.com/broadinstitute/PhylogicNDT/blob/e47fb0765d20892f4d19191cca0c407c21abd50b/LICENSE)
