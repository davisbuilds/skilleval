import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from skilleval import cli, codex_runner


def research_arguments(tmp_path: Path) -> list[str]:
    prompt = tmp_path / "prompt.txt"
    prompt.write_text("Research the question and write report.md.\n")
    return [
        "native",
        "research",
        str(tmp_path / "bundle"),
        "--sha256",
        "a" * 64,
        "--prompt",
        str(prompt),
        "--codex-binary",
        str(tmp_path / "codex"),
        "--model",
        "selected-model",
        "--output",
        str(tmp_path / "run"),
    ]


def test_host_research_help_needs_no_native_runtime_or_auth() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "skilleval", "native", "research", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert not result.stderr
    assert "--codex-binary" in result.stdout
    assert "--no-web-search" in result.stdout
    assert "--runtime" not in result.stdout
    assert "--catalog" not in result.stdout


@pytest.mark.parametrize(
    "option", ["--sha256", "--prompt", "--codex-binary", "--model", "--output"]
)
def test_host_research_requires_explicit_inputs(tmp_path: Path, option: str) -> None:
    arguments = research_arguments(tmp_path)
    position = arguments.index(option)
    del arguments[position : position + 2]
    with pytest.raises(SystemExit) as failure:
        cli.parser().parse_args(arguments)
    assert failure.value.code == 2


def test_host_research_dispatch_needs_no_vm_or_auth_arguments(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    observed: dict[str, Any] = {}

    def run(input_bundle: Path, output: Path, **kwargs: Any) -> dict[str, Any]:
        observed.update(input_bundle=input_bundle, output=output, **kwargs)
        return {"status": "completed", "execution_profile": "codex-host-research-v1"}

    monkeypatch.setattr(codex_runner, "run_host_research", run)
    assert cli.main(research_arguments(tmp_path)) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "completed"
    assert observed == {
        "input_bundle": tmp_path / "bundle",
        "output": tmp_path / "run",
        "prompt": "Research the question and write report.md.\n",
        "codex_binary": tmp_path / "codex",
        "model": "selected-model",
        "effort": "high",
        "auth_file": None,
        "arm": "absent",
        "skill_bundle": None,
        "skill_digest": None,
        "web_search": True,
        "native_timeout_seconds": 1800,
        "expected_digest": "a" * 64,
    }


def test_host_research_dispatch_preserves_explicit_treatment_and_policy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    observed: dict[str, Any] = {}

    def run(input_bundle: Path, output: Path, **kwargs: Any) -> dict[str, Any]:
        observed.update(kwargs)
        return {"status": "completed"}

    monkeypatch.setattr(codex_runner, "run_host_research", run)
    arguments = [
        *research_arguments(tmp_path),
        "--auth-file",
        str(tmp_path / "native-auth.json"),
        "--effort",
        "medium",
        "--timeout-seconds",
        "120",
        "--skill-bundle",
        str(tmp_path / "skill"),
        "--skill-sha256",
        "b" * 64,
        "--no-web-search",
    ]
    assert cli.main(arguments) == 0
    assert observed["arm"] == "available"
    assert observed["auth_file"] == tmp_path / "native-auth.json"
    assert observed["skill_bundle"] == tmp_path / "skill"
    assert observed["skill_digest"] == "b" * 64
    assert observed["effort"] == "medium"
    assert observed["native_timeout_seconds"] == 120
    assert observed["web_search"] is False


def test_host_research_refuses_unpinned_skill_before_runner_access(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def unexpected(*args: Any, **kwargs: Any) -> dict[str, Any]:
        pytest.fail("runner must not receive an unpinned treatment")

    monkeypatch.setattr(codex_runner, "run_host_research", unexpected)
    assert cli.main([*research_arguments(tmp_path), "--skill-bundle", "skill"]) == 2
    captured = capsys.readouterr()
    assert not captured.out
    assert "both --skill-bundle and --skill-sha256" in captured.err


def test_study_parser_allows_host_native_auth_discovery() -> None:
    args = cli.parser().parse_args(
        ["study", "run", "plan.json", "--sha256", "a" * 64, "--output", "run", "--development"]
    )
    assert args.auth_file is None
