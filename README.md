# gritic-phylogicndt

This package installs the GRITIC fork of PhylogicNDT for use in `gritic-pipeline`. Its source distribution contains a VCDIFF patch. When pip or uv builds the wheel, it fetches a pinned revision of Broad’s PhylogicNDT, applies the patch with `pyxdelta`, and packages the reconstructed Python modules and data files. A cached wheel can be installed directly.

## Install

Use Python 3.13 or newer and Git. From a checkout of this repository, run one of the following in the intended environment.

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

The first wheel build needs access to Broad’s public Git repository and can occur during dependency resolution. To use an existing clone instead, set `GRITIC_PHYLOGICNDT_UPSTREAM` to its absolute path. The builder reads the pinned commit from Git, so local working-tree changes do not affect the result. A fully offline install also needs the Python build and runtime dependencies available locally.

## Licence

The patch source distribution is available under the [MIT licence](LICENSE).

Broad’s licence covers the original PhylogicNDT source. As an end user, you may modify that source only for your own non-commercial research. Redistribution of PhylogicNDT or a modified copy requires prior written permission from Broad. Publications using its results must include appropriate attribution. [PhylogicNDT licence and citation](https://github.com/broadinstitute/PhylogicNDT/blob/e47fb0765d20892f4d19191cca0c407c21abd50b/LICENSE)

## Release inputs

The patch package uses the fork’s version, `0.1.0`. It reconstructs fork commit `17788b821cf39a1736d411f781916e3c87263fdc` from Broad commit `e47fb0765d20892f4d19191cca0c407c21abd50b`. The builder verifies all three SHA-256 digests before extracting the target archive. [Upstream revision](https://github.com/broadinstitute/PhylogicNDT/tree/e47fb0765d20892f4d19191cca0c407c21abd50b) · [Build-time digests](reconstruct.py)

To reproduce the delta, set `upstream` and `fork` to the respective clone paths and run the following in an empty work directory. This release used Git 2.54.0 and xdelta3 3.2.2.

```sh
git -C "$upstream" -c core.autocrlf=false -c tar.umask=0022 archive --format=tar e47fb0765d20892f4d19191cca0c407c21abd50b > upstream.tar
git -C "$fork" -c core.autocrlf=false -c tar.umask=0022 archive --format=tar 17788b821cf39a1736d411f781916e3c87263fdc > target.tar
unset XDELTA
xdelta3 -e -9 -a -A -S none -D -R -B 16777216 -W 16777216 -s upstream.tar target.tar phylogicndt.vcdiff
```

To build the patch source distribution from this repository with the Python `build` frontend, run `python -m build --sdist`. The resulting archive in `dist/` contains the patch, build backend, packaging metadata, README, and licence. Hatchling builds the wheel from the reconstructed fork’s own `pyproject.toml` and includes its application code, resources and Broad licence.

The packaging regression tests check the source distribution’s contents and licence, the wheel’s metadata, and every installed application file against the verified source. From the checkout, run `python -m pytest tests` with `pytest`, `build`, the Hatchling version range in `pyproject.toml`, and `pyxdelta==0.3.0` installed. The wheel test accepts the same local-clone override as the installer.
