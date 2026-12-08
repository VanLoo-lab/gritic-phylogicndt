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
TARGET_COMMIT = "fbf82bd830cd8938e051d42f28c4ddd68a8aef5f"
UPSTREAM_SHA256 = "b3853eb84e880f14d079938f237dce3072e619fb4169d730b5b00d0f13476f5b"
PATCH_SHA256 = "a94ab8ae5aea6ff10079687706973a9d39701412ad1e44977391f15b194412c3"
TARGET_SHA256 = "70f99907c5daa156e567d17d19c9e7b7c26454df683ea6ddddc4b3f1ad7ffb2e"
PATCH_FILE = Path(__file__).resolve().with_name("phylogicndt.vcdiff")


def _verify(path: Path, expected: str) -> None:
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"{path.name}: expected SHA-256 {expected}, got {actual}")


def _archive_upstream(work: Path, output: Path) -> None:
    local = os.environ.get("GRITIC_PHYLOGICNDT_UPSTREAM")
    if local is not None and not Path(local).is_absolute():
        raise ValueError("GRITIC_PHYLOGICNDT_UPSTREAM must be an absolute path to a Git clone")

    # Build hooks can inherit the enclosing checkout's repository and object
    # paths. Leave the caller's transport configuration available to the fetch.
    env = os.environ.copy()
    for name in (
        "GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_IMPLICIT_WORK_TREE",
        "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_QUARANTINE_PATH", "GIT_SHALLOW_FILE", "GIT_GRAFT_FILE", "GIT_NAMESPACE",
        "GIT_REPLACE_REF_BASE", "GIT_PREFIX", "GIT_ATTR_SOURCE",
    ):
        env.pop(name, None)
    repository = work / "upstream.git"
    subprocess.run(
        ["git", "init", "--bare", "--quiet", "--object-format=sha1", "--template=", repository],
        env=env, check=True,
    )
    if local is None:
        subprocess.run(
            ["git", "-C", repository, "-c", "protocol.version=2", "fetch",
             "--depth=1", "--no-tags", UPSTREAM_URL, UPSTREAM_COMMIT],
            env={**env, "GIT_TERMINAL_PROMPT": "0"}, check=True,
        )
    else:
        # Read the clone's objects through the empty repository. This also
        # handles linked worktrees and ignores the clone's info/attributes.
        objects = subprocess.check_output(
            ["git", "-C", local, "rev-parse", "--git-path", "objects"], env=env,
        )
        env["GIT_OBJECT_DIRECTORY"] = str(Path(local) / os.fsdecode(objects.rstrip(b"\r\n")))
    subprocess.run(
        ["git", "-C", repository, "-c", "core.autocrlf=false", "-c", "tar.umask=0022",
         "-c", f"core.attributesFile={os.devnull}", "archive", "--format=tar",
         f"--output={output}", UPSTREAM_COMMIT],
        env={**env, "GIT_ATTR_NOSYSTEM": "1"}, check=True,
    )


@contextmanager
def reconstructed_source() -> Iterator[Path]:
    """Yield the extracted source for TARGET_COMMIT, then remove the temporary tree."""
    _verify(PATCH_FILE, PATCH_SHA256)
    with tempfile.TemporaryDirectory(prefix="gritic-phylogicndt-") as temporary:
        work = Path(temporary)
        source = work / "upstream.tar"
        target = work / "target.tar"
        try:
            _archive_upstream(work, source)
            _verify(source, UPSTREAM_SHA256)
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            local = os.environ.get("GRITIC_PHYLOGICNDT_UPSTREAM")
            raise RuntimeError(
                f"Could not obtain verified upstream commit {UPSTREAM_COMMIT}: {exc}. "
                f"Set GRITIC_PHYLOGICNDT_UPSTREAM to the absolute path of a Git clone "
                f"containing this commit (currently {local!r})."
            ) from exc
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
