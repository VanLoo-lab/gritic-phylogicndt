"""Regression checks for the files and metadata shipped by the patch backend."""

import tarfile
from pathlib import Path
from zipfile import ZipFile

import patch_backend


def test_sdist_and_metadata_do_not_need_upstream(tmp_path, monkeypatch):
    monkeypatch.chdir(patch_backend.ROOT)
    monkeypatch.setenv("GRITIC_PHYLOGICNDT_UPSTREAM", str(tmp_path / "absent"))
    info = tmp_path / patch_backend.prepare_metadata_for_build_wheel(tmp_path)
    sdist = tmp_path / patch_backend.build_sdist(str(tmp_path))
    with tarfile.open(sdist) as archive:
        root = sdist.name.removesuffix(".tar.gz")
        files = {
            Path(member.name).relative_to(root).as_posix(): member
            for member in archive if member.isfile()
        }
        # Hatchling can also include the checkout's Git ignore rules.
        assert files.keys() - {".gitignore"} == {
            "LICENSE", "PKG-INFO", "README.md", "patch_backend.py", "phylogicndt.vcdiff",
            "pyproject.toml", "reconstruct.py",
        }
        assert archive.extractfile(files["PKG-INFO"]).read() == (info / "METADATA").read_bytes()


def test_wheel_matches_verified_source(tmp_path):
    info = tmp_path / patch_backend.prepare_metadata_for_build_wheel(tmp_path)
    wheel = tmp_path / patch_backend.build_wheel(tmp_path, metadata_directory=info)
    with ZipFile(wheel) as archive, patch_backend.reconstructed_source() as source:
        package = source / "gritic_phylogicndt"
        expected = {p.relative_to(source).as_posix(): p for p in package.rglob("*") if p.is_file()}
        installed = {name for name in archive.namelist() if name.startswith("gritic_phylogicndt/")}
        assert installed == expected.keys()
        for name, path in expected.items():
            assert archive.read(name) == path.read_bytes(), name
        assert archive.read(f"{info.name}/licenses/LICENSE") == (source / "LICENSE").read_bytes()
        assert archive.read(f"{info.name}/METADATA") == (info / "METADATA").read_bytes()
