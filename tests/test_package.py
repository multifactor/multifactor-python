"""The package as PyPI would show it."""

from __future__ import annotations

import tomllib
from pathlib import Path

import multifactor_sdk

ROOT = Path(__file__).resolve().parents[1]


def test_the_readme_starts_with_the_install_line() -> None:
    assert (ROOT / "README.md").read_text(encoding="utf-8").splitlines()[0] == "pip install multifactor-sdk"


def test_the_metadata_gives_the_same_name_and_install_line() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["name"] == "multifactor-sdk"
    assert "pip install multifactor-sdk" in project["description"]
    assert project["license"] == "MIT"


def test_the_version_is_the_one_of_all_eight() -> None:
    assert multifactor_sdk.VERSION == (ROOT.parent / "VERSION").read_text(encoding="utf-8").strip()


def test_it_supports_every_python_its_makers_support() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["requires-python"] == ">=3.11"
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "Python 3.11, 3.12, 3.13, 3.14, and 3.15" in readme
