from pathlib import Path


def pytest_addoption(parser):
    parser.addoption(
        "--patch-sdist", type=Path, metavar="PATH",
        help="Run the packaging checks against this exact patch source archive.",
    )
