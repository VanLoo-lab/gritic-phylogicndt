"""Regression checks for the files and metadata shipped by the patch backend."""

import tarfile
from email.parser import Parser
from pathlib import Path
from zipfile import ZipFile

import pytest
from build import ProjectBuilder
from packaging.metadata import Metadata

import patch_backend
from reconstruct import reconstructed_source


PROJECT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def patch_sdist(pytestconfig, tmp_path_factory):
    candidate = pytestconfig.getoption("--patch-sdist")
    if candidate is not None:
        return candidate.resolve(strict=True)
    return Path(ProjectBuilder(PROJECT).build("sdist", tmp_path_factory.mktemp("dist")))


def test_sdist_does_not_need_upstream(tmp_path, monkeypatch, patch_sdist):
    monkeypatch.setenv("GRITIC_PHYLOGICNDT_UPSTREAM", str(tmp_path / "absent"))
    with tarfile.open(patch_sdist) as archive:
        root = patch_sdist.name.removesuffix(".tar.gz")
        files = {
            Path(member.name).relative_to(root).as_posix(): member
            for member in archive if member.isfile()
        }
        # Hatchling can also include the checkout's Git ignore rules.
        assert files.keys() - {".gitignore"} == {
            "LICENSE", "PKG-INFO", "README.md", "patch_backend.py", "phylogicndt.vcdiff",
            "pyproject.toml", "reconstruct.py",
        }
        pkg_info_bytes = archive.extractfile(files["PKG-INFO"]).read()
        Metadata.from_email(pkg_info_bytes, validate=True)
        metadata = Parser().parsestr(pkg_info_bytes.decode("utf-8"))
        assert metadata["License-Expression"] == "MIT"
        assert metadata.get_all("License-File") == ["LICENSE"]
        assert {
            "license",
            "license-expression",
            "description",
            "description-content-type",
            "project-url",
        } == {field.lower() for field in metadata.get_all("Dynamic", [])}
        assert metadata.get_payload() == (PROJECT / "README.md").read_text(encoding="utf-8")
        urls = metadata.get_all("Project-URL", [])
        assert "Repository, https://github.com/VanLoo-lab/gritic-phylogicndt" in urls
        license_text = archive.extractfile(files["LICENSE"]).read()
        assert license_text == (PROJECT / "LICENSE").read_bytes()
        assert b"Permission is hereby granted" in license_text

    rebuilt = Path(ProjectBuilder(PROJECT).build("sdist", tmp_path / "rebuild"))
    assert rebuilt.read_bytes() == patch_sdist.read_bytes(), (
        "Candidate differs from this checkout's build. Verify its SHA-256 and installer revision."
    )


def test_wheel_matches_verified_source(tmp_path, patch_sdist):
    with tarfile.open(patch_sdist) as archive:
        archive.extractall(tmp_path, filter="data")
    unpacked = tmp_path / patch_sdist.name.removesuffix(".tar.gz")
    patch_metadata = Parser().parsestr((unpacked / "PKG-INFO").read_text(encoding="utf-8"))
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
        Metadata.from_email(metadata_bytes, validate=True)
        metadata = Parser().parsestr(metadata_bytes.decode("utf-8"))
        dynamic = set(patch_metadata.get_all("Dynamic", []))
        for field in (
            (set(patch_metadata.keys()) | set(metadata.keys()))
            - dynamic
            - {"Dynamic", "Metadata-Version"}
        ):
            assert metadata.get_all(field) == patch_metadata.get_all(field), field
        assert metadata["License-Expression"] == "LicenseRef-PhylogicNDT"
        assert metadata.get_all("License-File") == ["LICENSE"]
        assert metadata.get_payload() == (source / "README.md").read_text(encoding="utf-8")


def test_wheel_build_requirements_and_dynamic_mapping():
    assert ProjectBuilder(PROJECT).get_requires_for_build("wheel") == {"pyxdelta>=0.3.0,<0.4"}
    with pytest.raises(ValueError, match="Unsupported dynamic sdist metadata fields"):
        patch_backend._dynamic_headers(["unknown"])


@pytest.mark.parametrize("newline", ["\r\n", "\n"])
def test_dynamic_header_insertion_preserves_readme(newline):
    headers = newline.join(["Metadata-Version: 2.4", "Version: 0.1.1", "Dynamic: license"])
    body = "Dynamic: Project-URL\nAn apostrophe’s encoding\r\n"
    original = (headers + newline * 2 + body).encode("utf-8")
    updated = patch_backend._add_dynamic_headers(original, ["License", "Project-URL"])
    head, payload = updated.decode("utf-8").split(newline * 2, maxsplit=1)
    assert head.split(newline) == [
        "Metadata-Version: 2.4", "Version: 0.1.1", "Dynamic: Project-URL", "Dynamic: license",
    ]
    assert payload == body
    assert patch_backend._add_dynamic_headers(updated, ["License", "Project-URL"]) == updated


@pytest.mark.parametrize("declared", ['["license"]', '["license", "readme", "urls"]'])
def test_mismatched_dynamic_installer_metadata_fails(tmp_path, monkeypatch, declared):
    (tmp_path / "pyproject.toml").write_text(
        f'[project]\ndynamic = {declared}\n'
        '[tool.patch.sdist-metadata]\nlicense = "MIT"\nreadme = "README.md"\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(patch_backend, "ROOT", tmp_path)
    with pytest.raises(ValueError, match=r"project\.dynamic .* must match tool\.patch\.sdist-metadata"):
        patch_backend.build_sdist(tmp_path / "dist")


def test_duplicate_or_overlapping_dynamic_metadata_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(patch_backend, "ROOT", tmp_path)
    (tmp_path / "pyproject.toml").write_text(
        '[project]\ndynamic = ["license", "license"]\n'
        '[tool.patch.sdist-metadata]\nlicense = "MIT"\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicate entries"):
        patch_backend.build_sdist(tmp_path / "dist")

    (tmp_path / "pyproject.toml").write_text(
        '[project]\nlicense = "Apache-2.0"\ndynamic = ["license"]\n'
        '[tool.patch.sdist-metadata]\nlicense = "MIT"\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="cannot also be set statically"):
        patch_backend.build_sdist(tmp_path / "dist")
