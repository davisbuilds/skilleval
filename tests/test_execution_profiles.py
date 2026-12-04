"""Execution selection and unchanged native launch contracts."""

import json
from pathlib import Path

from test_codex_host import launch

from skilleval.codex_host import host_identity


def test_native_launch_matches_pre_registry_baseline(tmp_path: Path) -> None:
    expected = json.loads((Path(__file__).parent / "fixtures/codex-host-baseline.json").read_text())
    argv, environment = launch(tmp_path)
    assert [value.replace(str(tmp_path), "CONTEXT") for value in argv] == expected["argv"]
    assert {
        key: value.replace(str(tmp_path), "CONTEXT") for key, value in environment.items()
    } == expected["environment"]
    assert (tmp_path / "codex-home/config.toml").read_text() == expected["config"]
    assert host_identity(tmp_path / "codex")["launch_policy_sha256"] == expected["policy_sha256"]


def test_profiles_distinguish_routes_roles_and_native_capabilities() -> None:
    from skilleval.execution_profiles import (
        CLAUDE_VM,
        CODEX_HOST,
        CODEX_VM,
        EXECUTION_PROFILES,
        resolve_execution_profile,
    )
    from skilleval.judge_profiles import resolve_profile

    assert len(EXECUTION_PROFILES) == 4
    assert resolve_execution_profile() is CODEX_VM
    assert resolve_execution_profile("codex-host-research-v1") is CODEX_HOST
    solver = resolve_execution_profile("codex-host-solver-v1")
    assert solver.runner == "codex-host" and solver.roles == ("task",)
    assert not solver.web_search and not solver.requires_vm and solver.skill_treatment
    assert resolve_profile("codex-sol").execution is CODEX_VM
    assert resolve_profile("claude-opus").execution is CLAUDE_VM
    assert CODEX_VM.roles == ("task", "judge")
    assert CODEX_HOST.roles == ("task",)
    assert CLAUDE_VM.roles == ("judge",)
    assert not CODEX_HOST.requires_vm and not CODEX_HOST.broker_requests
    assert CODEX_VM.requires_vm and CODEX_VM.broker_requests
    assert CLAUDE_VM.requires_vm and not CLAUDE_VM.broker_requests
    assert CODEX_HOST.web_search and CODEX_VM.web_search and not CLAUDE_VM.web_search


def test_unknown_execution_is_not_a_vm_fallback() -> None:
    import pytest

    from skilleval.errors import SkillEvalError
    from skilleval.execution_profiles import judge_execution, resolve_execution_profile

    with pytest.raises(SkillEvalError, match="unsupported execution profile"):
        resolve_execution_profile("typo")
    with pytest.raises(SkillEvalError, match="one supported execution"):
        judge_execution("unsupported")


def test_canonical_defaults_change_rendered_and_recorded_settings(
    tmp_path: Path, monkeypatch
) -> None:
    import tomllib
    from dataclasses import replace

    from skilleval import codex_host
    from skilleval.execution_profiles import CODEX_HOST
    from skilleval.identity import object_digest

    profile = replace(
        CODEX_HOST,
        codex_host_defaults=replace(
            CODEX_HOST.host_defaults(),
            personality="none",
            service_tier="priority",
            ignore_rules=False,
            excluded_features=("memories",),
        ),
    )
    monkeypatch.setattr(codex_host, "CODEX_HOST", profile)
    argv, _ = launch(tmp_path)
    config = tomllib.loads((tmp_path / "codex-home/config.toml").read_text())
    assert config["personality"] == "none"
    assert config["service_tier"] == "priority"
    assert config["features"] == {"memories": False}
    assert "--ignore-rules" not in argv
    policy = profile.host_policy()
    assert policy["personality"] == "none" and policy["service_tier"] == "priority"
    assert policy["ignore_rules"] is False
    assert host_identity(tmp_path / "codex")["launch_policy_sha256"] == object_digest(policy)


def test_registry_is_frozen_and_execution_identity_covers_it(tmp_path: Path) -> None:
    from dataclasses import FrozenInstanceError

    import pytest
    from test_codex_host import binary

    from skilleval.execution_profiles import CODEX_HOST, EXECUTION_PROFILES
    from skilleval.identity import SOURCES

    with pytest.raises(TypeError):
        EXECUTION_PROFILES["extra"] = CODEX_HOST
    with pytest.raises(FrozenInstanceError):
        CODEX_HOST.name = "changed"
    assert "execution_profiles.py" in host_identity(binary(tmp_path))["execution_sources"]
    assert "src/skilleval/execution_profiles.py" in SOURCES
