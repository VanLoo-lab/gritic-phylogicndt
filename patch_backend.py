"""PEP 517 backend for the patch source distribution."""

import tomllib
from pathlib import Path

from hatchling.builders.sdist import SdistBuilder
from hatchling.builders.wheel import WheelBuilder

from reconstruct import reconstructed_source


ROOT = Path(__file__).resolve().parent


def build_sdist(sdist_directory, config_settings=None):
    with (ROOT / "pyproject.toml").open("rb") as stream:
        config = tomllib.load(stream)
    project = config["project"]
    dynamic_fields = project.pop("dynamic")
    project.update(config["tool"]["patch"]["sdist-metadata"])

    builder = SdistBuilder(str(ROOT), config=config)
    # Resolve the patch's values, then mark them as variable for wheels built from this sdist.
    builder.metadata.validate_fields()
    builder.metadata.core.dynamic.extend(dynamic_fields)
    archive = next(builder.build(directory=str(Path(sdist_directory).resolve()), versions=["standard"]))
    return Path(archive).name


def get_requires_for_build_wheel(config_settings=None):
    return ["pyxdelta==0.3.0"]


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    with reconstructed_source() as source:
        builder = WheelBuilder(str(source))
        wheel = next(builder.build(directory=str(Path(wheel_directory).resolve()), versions=["standard"]))
        return Path(wheel).name
