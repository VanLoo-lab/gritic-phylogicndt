"""PEP 517 backend for the patch source distribution."""

import shutil
from pathlib import Path

from hatchling.build import build_sdist
from hatchling.builders.wheel import WheelBuilder

from reconstruct import reconstructed_source


ROOT = Path(__file__).resolve().parent
__all__ = ["build_sdist", "build_wheel", "get_requires_for_build_wheel", "prepare_metadata_for_build_wheel"]


def get_requires_for_build_wheel(config_settings=None):
    return ["pyxdelta==0.3.0"]


def prepare_metadata_for_build_wheel(metadata_directory, config_settings=None):
    """Let resolvers read dependencies without fetching the upstream source."""
    builder = WheelBuilder(str(ROOT))
    directory = Path(metadata_directory) / f"{builder.artifact_project_id}.dist-info"
    directory.mkdir(exist_ok=True)
    metadata = builder.config.core_metadata_constructor(builder.metadata)
    (directory / "METADATA").write_bytes(metadata.encode("utf-8"))
    return directory.name


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    with reconstructed_source() as source:
        # Use the patch release's metadata alongside the verified fork code.
        for filename in ("pyproject.toml", "README.md"):
            shutil.copyfile(ROOT / filename, source / filename)
        builder = WheelBuilder(str(source))
        wheel = next(builder.build(directory=str(Path(wheel_directory).resolve()), versions=["standard"]))
        return Path(wheel).name
