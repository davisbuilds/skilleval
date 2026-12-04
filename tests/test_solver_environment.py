"""Task environments: prepared dependency trees cloned into the solver workspace.

No model requests. Live toolchain reads are exercised by a real host attempt.
"""

from __future__ import annotations

import json
import os
import sys
import tarfile
import tomllib
from pathlib import Path

import pytest
from test_host_solver import SOLVER_FAKE, solver_inputs  # noqa: F401

from skilleval import codex_host, evidence
from skilleval import solver_environment as task_environment
from skilleval.codex_runner import _reads_confined, run_host_solver
from skilleval.errors import SkillEvalError
from skilleval.execution_profiles import CODEX_HOST_SOLVER
from skilleval.identity import file_digest


def _template(tmp_path: Path, **overrides: object) -> Path:
    template = tmp_path / "template"
    toolchain = tmp_path / "toolchain"
    (toolchain / "bin").mkdir(parents=True)
    site = template / ".venv/lib/python3.12/site-packages"
    site.mkdir(parents=True)
    (site / "_project.pth").write_text(f"{template}/src\n")
    (site / "__editable___project_finder.py").write_text(f"MAPPING = {{'p': '{template}/p'}}\n")
    (template / ".venv/bin").mkdir()
    (template / ".venv/bin/pytest").write_text(f"#!{template}/.venv/bin/python\nrun\n")
    shims = template / "frontend/node_modules/.bin"
    shims.mkdir(parents=True)
    (shims / "vitest").write_text(f'NODE_PATH="{template}/frontend/node_modules/.pnpm"\n')
    (template / "frontend/node_modules/pkg.js").write_text(f"// {template} stays\n")
    (template / "frontend/node_modules/link").symlink_to("pkg.js")
    spec = {
        "schema_version": 1,
        "entries": [".venv", "frontend/node_modules"],
        "read_roots": [str(toolchain)],
        "path": [str(toolchain / "bin")],
        "variables": {"GOPROXY": "off", "UV_NO_SYNC": "1"},
        **overrides,
    }
    (template / "environment.json").write_text(json.dumps(spec))
    return template


def test_install_clones_entries_and_relocates_launchers(tmp_path: Path) -> None:
    environment = task_environment.load(_template(tmp_path))
    work = tmp_path / "work"
    work.mkdir()
    installed = task_environment.install(environment, work)
    assert installed == (".venv", "frontend/node_modules")
    site = work / ".venv/lib/python3.12/site-packages"
    assert (site / "_project.pth").read_text() == f"{work}/src\n"
    assert str(work / "p") in (site / "__editable___project_finder.py").read_text()
    assert (work / ".venv/bin/pytest").read_text().startswith(f"#!{work}/.venv/bin/python")
    shim = (work / "frontend/node_modules/.bin/vitest").read_text()
    assert str(tmp_path / "template") not in shim and str(work) in shim
    assert str(tmp_path / "template") in (work / "frontend/node_modules/pkg.js").read_text()
    assert os.readlink(work / "frontend/node_modules/link") == "pkg.js"
    assert (
        (tmp_path / "template/.venv/bin/pytest")
        .read_text()
        .startswith(f"#!{tmp_path / 'template'}")
    )
    assert task_environment.remove(work, installed) == []
    assert not (work / ".venv").exists() and not (work / "frontend/node_modules").exists()
    assert (work / "frontend").is_dir()


@pytest.mark.parametrize(
    ("override", "message"),
    [
        ({"entries": ["../escape"]}, "entry"),
        ({"entries": ["missing"]}, "entry"),
        ({"read_roots": [str(Path.home())]}, "read root"),
        ({"read_roots": ["/"]}, "read root"),
        ({"read_roots": ["relative"]}, "read root"),
        ({"path": ["/elsewhere/bin"]}, "path"),
        ({"variables": {"OPENAI_API_KEY": "x"}}, "variable"),
        ({"variables": {"GOPROXY": "off\nEVIL=1"}}, "variable"),
        ({"schema_version": 2}, "schema"),
    ],
)
def test_load_refuses_unsafe_declarations(tmp_path: Path, override: dict, message: str) -> None:
    with pytest.raises(SkillEvalError, match=message):
        task_environment.load(_template(tmp_path, **override))


def test_launch_grants_declared_reads_path_and_variables(tmp_path: Path) -> None:
    environment = task_environment.load(_template(tmp_path))
    work = tmp_path / "work"
    work.mkdir()
    auth = tmp_path / "auth.json"
    auth.write_text("opaque")
    fake = tmp_path / "codex"
    fake.write_text("#!/bin/sh\n")
    fake.chmod(0o700)
    _, variables = codex_host.launch_context(
        fake,
        work,
        tmp_path / "home",
        tmp_path / "codex-home",
        auth,
        tmp_path / "final.txt",
        web_search=False,
        profile=CODEX_HOST_SOLVER,
        environment=environment,
    )
    config = tomllib.loads((tmp_path / "codex-home/config.toml").read_text())
    assert config["permissions"]["solver"]["filesystem"][str(tmp_path / "toolchain")] == "read"
    assert variables["PATH"].startswith(str(tmp_path / "toolchain/bin") + ":/opt/homebrew/bin")
    assert variables["GOPROXY"] == "off" and variables["UV_NO_SYNC"] == "1"
    assert variables["GOCACHE"] == str(tmp_path / "home/tmp/go-build")
    assert variables["UV_CACHE_DIR"] == str(tmp_path / "home/tmp/uv-cache")


def test_readback_accepts_only_declared_environment_roots(tmp_path: Path) -> None:
    codex_home = tmp_path / "codex-home"
    declared = {"type": "path", "path": "/toolchain"}
    entries = [
        {"path": declared, "access": "read"},
        *(
            {"path": {"type": "path", "path": path}, "access": "deny"}
            for path in ("/private/tmp", "/private/var/tmp")
        ),
    ]
    assert not _reads_confined(entries, CODEX_HOST_SOLVER, codex_home)
    assert _reads_confined(entries, CODEX_HOST_SOLVER, codex_home, ("/toolchain",))
    assert not _reads_confined(entries, CODEX_HOST_SOLVER, codex_home, ("/other",))


def test_solver_run_records_environment_and_collects_only_task_files(
    solver_inputs: tuple[Path, Path, Path],  # noqa: F811
    tmp_path: Path,
) -> None:
    bundle, fake, auth = solver_inputs
    environment = task_environment.load(_template(tmp_path))
    report = run_host_solver(
        bundle,
        tmp_path / "run",
        prompt="Fix the bug.",
        codex_binary=fake,
        auth_file=auth,
        model="gpt-6-luna",
        web_search=False,
        expected_digest=file_digest(bundle / "manifest.json"),
        environment=environment,
    )
    assert report["status"] == "completed", report.get("error")
    assert report["effective_settings"]["status"] == "matched"
    assert report["solver_environment"]["sha256"] == environment.digest
    assert report["solver_environment"]["entries"] == [".venv", "frontend/node_modules"]
    with tarfile.open(tmp_path / "run/artifacts.tar") as archive:
        paths = archive.getnames()
    assert "task/fix.txt" in paths
    assert not any(".venv" in path or "node_modules" in path for path in paths)


def test_remove_never_follows_solver_planted_links(tmp_path: Path) -> None:
    environment = task_environment.load(_template(tmp_path))
    work = tmp_path / "work"
    work.mkdir()
    installed = task_environment.install(environment, work)
    outside = tmp_path / "outside"
    (outside / "node_modules").mkdir(parents=True)
    (outside / "node_modules/keep.js").write_text("operator data")
    (outside / ".venv").mkdir()
    (outside / ".venv/keep").write_text("operator data")
    task_environment._remove_entry(work, "frontend/node_modules")
    (work / "frontend").rmdir()
    (work / "frontend").symlink_to(outside)
    task_environment._remove_entry(work, ".venv")
    (work / ".venv").symlink_to(outside / ".venv")
    refused = task_environment.remove(work, installed)
    assert refused == ["frontend/node_modules"]
    assert (outside / "node_modules/keep.js").read_text() == "operator data"
    assert (outside / ".venv/keep").read_text() == "operator data"
    assert not (work / ".venv").is_symlink() and not (work / ".venv").exists()


def test_failed_install_keeps_task_files_and_removes_its_own_clones(tmp_path: Path) -> None:
    template = _template(tmp_path, entries=[".venv", "deps"])
    (template / "deps").mkdir()
    environment = task_environment.load(template)
    work = tmp_path / "work"
    (work / "deps").mkdir(parents=True)
    (work / "deps/task.txt").write_text("task data")
    with pytest.raises(SkillEvalError, match="collides"):
        task_environment.install(environment, work)
    assert (work / "deps/task.txt").read_text() == "task data"
    assert not (work / ".venv").exists()


def test_solver_run_retains_task_files_when_environment_setup_fails(tmp_path: Path) -> None:
    source = tmp_path / "source"
    (source / "deps").mkdir(parents=True)
    (source / "deps/task.txt").write_text("task data\n")
    bundle = tmp_path / "input"
    evidence.snapshot(source, bundle)
    auth = tmp_path / "owner-auth.json"
    auth.write_text("opaque")
    fake = tmp_path / "codex"
    fake.write_text(f"#!{sys.executable}\n" + SOLVER_FAKE)
    fake.chmod(0o700)
    template = _template(tmp_path, entries=[".venv", "deps"])
    (template / "deps").mkdir()
    report = run_host_solver(
        bundle,
        tmp_path / "run",
        prompt="Fix the bug.",
        codex_binary=fake,
        auth_file=auth,
        model="gpt-6-luna",
        web_search=False,
        expected_digest=file_digest(bundle / "manifest.json"),
        environment=task_environment.load(template),
    )
    assert "collides" in report["error"]
    with tarfile.open(tmp_path / "run/artifacts.tar") as archive:
        assert "task/deps/task.txt" in archive.getnames()


def test_solver_run_refuses_cleanup_through_a_planted_link(
    solver_inputs: tuple[Path, Path, Path],  # noqa: F811
    tmp_path: Path,
) -> None:
    bundle, fake, auth = solver_inputs
    outside = tmp_path / "outside"
    (outside / "node_modules").mkdir(parents=True)
    (outside / "node_modules/keep.js").write_text("operator data")
    report = run_host_solver(
        bundle,
        tmp_path / "run",
        prompt=f"Fix the bug.\nRELINK {outside}\n",
        codex_binary=fake,
        auth_file=auth,
        model="gpt-6-luna",
        web_search=False,
        expected_digest=file_digest(bundle / "manifest.json"),
        environment=task_environment.load(_template(tmp_path)),
    )
    assert (outside / "node_modules/keep.js").read_text() == "operator data"
    assert report["environment_cleanup_refused"] == ["frontend/node_modules"]
    assert report["status"] != "completed"
    assert report["error"]


def test_digest_binds_prepared_entry_bytes(tmp_path: Path) -> None:
    template = _template(tmp_path)
    before = task_environment.load(template)
    (template / "frontend/node_modules/pkg.js").write_text("// changed dependency\n")
    after = task_environment.load(template)
    assert after.digest != before.digest
    assert after.receipt()["entries_sha256"] != before.receipt()["entries_sha256"]


def test_install_refuses_entries_changed_after_load(tmp_path: Path) -> None:
    template = _template(tmp_path)
    environment = task_environment.load(template)
    (template / "frontend/node_modules/pkg.js").write_text("// changed dependency\n")
    work = tmp_path / "work"
    work.mkdir()
    (work / "app.py").write_text("task\n")
    with pytest.raises(SkillEvalError, match="changed"):
        task_environment.install(environment, work)
    assert not (work / ".venv").exists() and not (work / "frontend/node_modules").exists()
    assert (work / "app.py").read_text() == "task\n"
