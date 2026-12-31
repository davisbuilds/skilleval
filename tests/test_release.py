"""Local release metadata and lockfile alignment checks."""

import importlib.metadata
import json
import re
import tomllib
from pathlib import Path

import skilleval

ROOT = Path(__file__).resolve().parents[1]


def test_release_baseline_lockfile_and_runtime_version_agree() -> None:
    """Package metadata, release manifest, root lockfile entry, and runtime version agree."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    manifest = json.loads((ROOT / ".release-please-manifest.json").read_text())
    packages = tomllib.loads((ROOT / "uv.lock").read_text())["package"]
    root_package = next(package for package in packages if package["name"] == project["name"])
    installed = importlib.metadata.version(project["name"])

    assert project["version"] == manifest["."] == root_package["version"] == installed
    assert skilleval.__version__ == installed


def test_release_please_config_targets_root_uv_lock_package() -> None:
    """Release Please config carries a full bootstrap SHA and updates the root uv.lock entry."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    config = json.loads((ROOT / "release-please-config.json").read_text())

    assert re.fullmatch(r"[0-9a-f]{40}", config["bootstrap-sha"])
    package_config = config["packages"]["."]
    assert package_config["release-type"] == "python"
    assert package_config["bump-minor-pre-major"] is True
    assert package_config["bump-patch-for-minor-pre-major"] is False
    assert {
        "type": "toml",
        "path": "uv.lock",
        "jsonpath": f"$.package[?(@.name.value=='{project['name']}')].version",
    } in package_config["extra-files"]
