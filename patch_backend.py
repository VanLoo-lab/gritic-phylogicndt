"""PEP 517 backend for the patch source distribution."""

import copy
import gzip
import io
import os
import tarfile
import tempfile
import tomllib
from pathlib import Path

from hatchling.builders.sdist import SdistBuilder
from hatchling.builders.wheel import WheelBuilder

from reconstruct import reconstructed_source


ROOT = Path(__file__).resolve().parent

DYNAMIC_METADATA_FIELDS = {
    "license": ("License", "License-Expression"),
    "readme": ("Description", "Description-Content-Type"),
    "urls": ("Project-URL",),
}


def _dynamic_headers(dynamic_fields):
    unknown = [field for field in dynamic_fields if field not in DYNAMIC_METADATA_FIELDS]
    if unknown:
        raise ValueError(f"Unsupported dynamic sdist metadata fields: {', '.join(unknown)}")
    return list(dict.fromkeys(
        header
        for field in dynamic_fields
        for header in DYNAMIC_METADATA_FIELDS[field]
    ))


def _add_dynamic_headers(pkg_info_bytes, dynamic_headers):
    text = pkg_info_bytes.decode("utf-8")
    newline = "\r\n" if text.partition("\n")[0].endswith("\r") else "\n"
    head, sep, body = text.partition(newline * 2)
    lines = head.split(newline)
    existing = {
        line.partition(":")[2].strip().lower()
        for line in lines
        if line.lower().startswith("dynamic:")
    }
    additions = [f"Dynamic: {header}" for header in dynamic_headers if header.lower() not in existing]
    if not additions:
        return pkg_info_bytes
    version_index = next(
        (index for index, line in enumerate(lines) if line.lower().startswith("version:")),
        None,
    )
    if version_index is None:
        raise ValueError("PKG-INFO is missing a Version header")
    lines[version_index + 1 : version_index + 1] = additions
    updated = newline.join(lines) + sep + body
    return updated.encode("utf-8")


def _rewrite_sdist_pkg_info(archive_path, dynamic_headers):
    root = archive_path.name.removesuffix(".tar.gz")
    pkg_info_name = f"{root}/PKG-INFO"
    mode = archive_path.stat().st_mode & 0o777

    with tarfile.open(archive_path, "r:gz") as source:
        members = source.getmembers()
        pkg_info_members = [member for member in members if member.name == pkg_info_name]
        if len(pkg_info_members) != 1:
            raise ValueError(f"Expected one {pkg_info_name} entry in {archive_path.name}")
        mtime = int(pkg_info_members[0].mtime)

        fd, tmp_name = tempfile.mkstemp(dir=archive_path.parent, suffix=".tar.gz")
        tmp_path = Path(tmp_name)
        try:
            with (
                os.fdopen(fd, "wb") as raw_out,
                gzip.GzipFile(filename="", mode="wb", fileobj=raw_out, mtime=mtime) as gz_out,
                tarfile.open(fileobj=gz_out, mode="w", format=tarfile.PAX_FORMAT) as dest,
            ):
                for member in members:
                    info = copy.deepcopy(member)
                    if member.name == pkg_info_name:
                        extracted = source.extractfile(member)
                        if extracted is None:
                            raise ValueError(f"{pkg_info_name} is not a regular file")
                        payload = _add_dynamic_headers(extracted.read(), dynamic_headers)
                        info.size = len(payload)
                        info.pax_headers.pop("size", None)
                        dest.addfile(info, io.BytesIO(payload))
                    elif member.isfile():
                        extracted = source.extractfile(member)
                        if extracted is None:
                            raise ValueError(f"{member.name} could not be read")
                        dest.addfile(info, extracted)
                    else:
                        dest.addfile(info)
        except BaseException:
            tmp_path.unlink(missing_ok=True)
            raise

    try:
        tmp_path.chmod(mode)
        tmp_path.replace(archive_path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def build_sdist(sdist_directory, config_settings=None):
    with (ROOT / "pyproject.toml").open("rb") as stream:
        config = tomllib.load(stream)
    project = config["project"]
    dynamic_fields = project.pop("dynamic", [])
    if len(set(dynamic_fields)) != len(dynamic_fields):
        raise ValueError(
            f"project.dynamic contains duplicate entries: {dynamic_fields}"
        )
    overlap = sorted(set(dynamic_fields) & project.keys())
    if overlap:
        raise ValueError(
            f"project.dynamic fields cannot also be set statically under [project]: {overlap}"
        )
    installer_metadata = config["tool"]["patch"]["sdist-metadata"]
    if set(dynamic_fields) != installer_metadata.keys():
        raise ValueError(
            f"project.dynamic {sorted(dynamic_fields)} must match "
            f"tool.patch.sdist-metadata {sorted(installer_metadata)}"
        )
    dynamic_headers = _dynamic_headers(dynamic_fields)
    project.update(installer_metadata)

    builder = SdistBuilder(str(ROOT), config=config)
    archive = Path(next(builder.build(directory=str(Path(sdist_directory).resolve()), versions=["standard"])))
    if dynamic_headers:
        _rewrite_sdist_pkg_info(archive, dynamic_headers)
    return archive.name


def get_requires_for_build_wheel(config_settings=None):
    return ["pyxdelta>=0.3.0,<0.4"]


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    with reconstructed_source() as source:
        builder = WheelBuilder(str(source))
        wheel = next(builder.build(directory=str(Path(wheel_directory).resolve()), versions=["standard"]))
        return Path(wheel).name
