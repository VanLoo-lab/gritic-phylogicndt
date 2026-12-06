"""Regression checks for the files and metadata shipped by the patch backend."""

import tarfile
from email.parser import Parser
from pathlib import Path
from zipfile import ZipFile

from build import ProjectBuilder

from reconstruct import reconstructed_source


PROJECT = Path(__file__).resolve().parents[1]


def test_sdist_does_not_need_upstream(tmp_path, monkeypatch):
    monkeypatch.setenv("GRITIC_PHYLOGICNDT_UPSTREAM", str(tmp_path / "absent"))
    sdist = Path(ProjectBuilder(PROJECT).build("sdist", tmp_path))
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
        metadata = Parser().parsestr(archive.extractfile(files["PKG-INFO"]).read().decode())
        assert metadata["License-Expression"] == "MIT"
        assert metadata.get_all("License-File") == ["LICENSE"]
        assert {"license-expression", "description", "project-url"} <= {
            field.lower() for field in metadata.get_all("Dynamic", [])
        }
        assert metadata.get_payload() == (PROJECT / "README.md").read_text()
        urls = metadata.get_all("Project-URL", [])
        assert "Repository, https://github.com/VanLoo-lab/gritic-phylogicndt" in urls
        license_text = archive.extractfile(files["LICENSE"]).read()
        assert license_text == (PROJECT / "LICENSE").read_bytes()
        assert b"Permission is hereby granted" in license_text


def test_wheel_matches_verified_source(tmp_path):
    sdist = Path(ProjectBuilder(PROJECT).build("sdist", tmp_path))
    with tarfile.open(sdist) as archive:
        archive.extractall(tmp_path, filter="data")
    unpacked = tmp_path / sdist.name.removesuffix(".tar.gz")
    patch_metadata = Parser().parsestr((unpacked / "PKG-INFO").read_text())
    builder = ProjectBuilder(unpacked)
    info = Path(builder.metadata_path(tmp_path))
    wheel = builder.build("wheel", tmp_path, metadata_directory=str(info))
    with ZipFile(wheel) as archive, reconstructed_source() as source:
        package = source / "gritic_phylogicndt"
        expected = {p.relative_to(source).as_posix(): p for p in package.rglob("*") if p.is_file()}
        installed = {name for name in archive.namelist() if name.startswith("gritic_phylogicndt/")}
        assert installed == expected.keys()
        for name, path in expected.items():
            assert archive.read(name) == path.read_bytes(), name
        assert archive.read(f"{info.name}/licenses/LICENSE") == (source / "LICENSE").read_bytes()
        metadata_bytes = archive.read(f"{info.name}/METADATA")
        assert metadata_bytes == (info / "METADATA").read_bytes()
        fork_info = Path(ProjectBuilder(source).metadata_path(tmp_path / "fork"))
        assert metadata_bytes == (fork_info / "METADATA").read_bytes()
        metadata = Parser().parsestr(metadata_bytes.decode())
        dynamic = set(patch_metadata.get_all("Dynamic", []))
        for field in (set(patch_metadata.keys()) | set(metadata.keys())) - dynamic - {"Dynamic"}:
            assert metadata.get_all(field) == patch_metadata.get_all(field), field
        assert metadata["License-Expression"] == "LicenseRef-PhylogicNDT"
        assert metadata.get_all("License-File") == ["LICENSE"]
        assert metadata.get_payload() == (source / "README.md").read_text()
