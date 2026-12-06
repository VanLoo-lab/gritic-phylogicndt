"""Reconstruct the pinned GRITIC fork for the wheel build."""

import hashlib
import os
import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


UPSTREAM_URL = "https://github.com/broadinstitute/PhylogicNDT.git"
UPSTREAM_COMMIT = "e47fb0765d20892f4d19191cca0c407c21abd50b"
TARGET_COMMIT = "17788b821cf39a1736d411f781916e3c87263fdc"
UPSTREAM_SHA256 = "b3853eb84e880f14d079938f237dce3072e619fb4169d730b5b00d0f13476f5b"
PATCH_SHA256 = "102bc059a960a52bc9573e5759ea28ac2646906e2e57383429a816ed486ba0c7"
TARGET_SHA256 = "867a1267eb51ccd5bdf8055b10ab955906c458fa5899c2720840a1e5c41cbb9d"
PATCH_FILE = Path(__file__).resolve().with_name("phylogicndt.vcdiff")


def _verify(path: Path, expected: str) -> None:
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"{path.name}: expected SHA-256 {expected}, got {actual}")


def _archive_upstream(work: Path, output: Path) -> None:
    local = os.environ.get("GRITIC_PHYLOGICNDT_UPSTREAM")
    if local:
        repository = Path(local).expanduser().resolve(strict=True)
    else:
        repository = work / "upstream.git"
        subprocess.run(["git", "init", "--bare", "--quiet", repository], check=True)
        subprocess.run(
            ["git", "-C", repository, "fetch", "--depth=1", "--no-tags", UPSTREAM_URL,
             UPSTREAM_COMMIT],
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, check=True,
        )
    subprocess.run(
        ["git", "-C", repository, "-c", "core.autocrlf=false", "-c", "tar.umask=0022",
         "-c", f"core.attributesFile={os.devnull}", "archive", "--format=tar",
         f"--output={output}", UPSTREAM_COMMIT],
        env={**os.environ, "GIT_ATTR_NOSYSTEM": "1"}, check=True,
    )


@contextmanager
def reconstructed_source() -> Iterator[Path]:
    """Yield the extracted source for TARGET_COMMIT, then remove the temporary tree."""
    _verify(PATCH_FILE, PATCH_SHA256)
    with tempfile.TemporaryDirectory(prefix="gritic-phylogicndt-") as temporary:
        work = Path(temporary)
        source = work / "upstream.tar"
        target = work / "target.tar"
        _archive_upstream(work, source)
        _verify(source, UPSTREAM_SHA256)
        # pyxdelta reads XDELTA as command-line options. Isolate it from the caller's settings.
        decoder_env = os.environ.copy()
        decoder_env.pop("XDELTA", None)
        subprocess.run(
            [sys.executable, "-B", Path(__file__).resolve(), source, PATCH_FILE, target],
            env=decoder_env, check=True,
        )
        _verify(target, TARGET_SHA256)
        tree = work / "source"
        tree.mkdir()
        with tarfile.open(target, "r:") as archive:
            archive.extractall(tree, filter="data")
        yield tree


if __name__ == "__main__":
    import pyxdelta

    source, patch, target = sys.argv[1:]
    if not pyxdelta.decode(infile=source, patchfile=patch, outfile=target):
        sys.exit(f"pyxdelta failed to reconstruct fork commit {TARGET_COMMIT}")
