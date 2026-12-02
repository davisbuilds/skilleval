"""Real filesystem/process controls for host launch policy; no model requests."""

import hashlib
import json
import os
import stat
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest

from skilleval import codex_host
from skilleval.errors import SkillEvalError


def binary(tmp_path: Path) -> Path:
    target = tmp_path / "codex"
    target.write_text(
        f"#!{sys.executable}\nimport json,os,sys\n"
        "if '--version' in sys.argv: print('codex-cli 0.172.0')\n"
        "elif '--help' in sys.argv: print('--no-daemon --approve-for-me --ignore-rules')\n"
        "else: print(json.dumps({'argv':sys.argv[1:],'env':dict(os.environ)}))\n"
    )
    target.chmod(0o700)
    return target


def launch(tmp_path: Path, **changes: Any) -> tuple[list[str], dict[str, str]]:
    executable = binary(tmp_path)
    work = tmp_path / "work"
    work.mkdir()
    auth = tmp_path / "managed-auth.json"
    auth.write_bytes(b"opaque credentials, deliberately not JSON")
    codex_home = tmp_path / "codex-home"
    treatment = codex_home / "skills" / "research" / "SKILL.md"
    treatment.parent.mkdir(parents=True)
    treatment.write_text("faithful treatment bytes")
    return codex_host.launch_context(
        executable,
        work,
        tmp_path / "home",
        codex_home,
        auth,
        tmp_path / "final.txt",
        **changes,
    )


def test_native_launch_uses_fresh_context_and_shared_opaque_auth(tmp_path: Path) -> None:
    argv, environment = launch(tmp_path)
    assert argv[1:3] == ["--no-daemon", "exec"]
    assert "--approve-for-me" in argv
    assert "--ignore-rules" in argv
    assert "--ignore-user-config" not in argv
    assert "--ephemeral" not in argv
    assert "--add-dir" not in argv
    assert argv[-1] == "-"
    config_path = tmp_path / "codex-home" / "config.toml"
    config = tomllib.loads(config_path.read_text())
    assert config["approval_policy"] == "on-request"
    assert config["approvals_reviewer"] == "auto_review"
    assert config["sandbox_mode"] == "workspace-write"
    assert config["sandbox_workspace_write"] == {"network_access": True}
    assert config["service_tier"] == "default"
    assert config["personality"] == "pragmatic"
    assert config["model_reasoning_effort"] == "high"
    assert config["web_search"] == "live"
    assert config["skills"]["bundled"]["enabled"] is False
    assert config["features"] == dict.fromkeys(("memories", "apps", "plugins", "hooks"), False)
    assert (
        not {"model_provider", "model_catalog_json", "model_auto_compact_token_limit"}
        & config.keys()
    )
    link = tmp_path / "codex-home" / "auth.json"
    assert link.is_symlink()
    assert link.resolve() == tmp_path / "managed-auth.json"
    assert link.read_bytes() == b"opaque credentials, deliberately not JSON"
    assert (
        tmp_path / "codex-home/skills/research/SKILL.md"
    ).read_text() == "faithful treatment bytes"
    assert environment["HOME"] == str(tmp_path / "home")
    assert environment["CODEX_HOME"] == str(tmp_path / "codex-home")
    assert stat.S_IMODE(config_path.stat().st_mode) == 0o600
    assert stat.S_IMODE((tmp_path / "home").stat().st_mode) == 0o700


def test_real_child_receives_only_declared_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("CODEX_API_KEY", "OPENAI_API_KEY", "CODEX_ACCESS_TOKEN", "HTTPS_PROXY", "ENV"):
        monkeypatch.setenv(name, "poison")
    argv, environment = launch(tmp_path, web_search=False)
    observed = json.loads(subprocess.check_output(argv, env=environment))
    assert observed["env"]["HOME"] == str(tmp_path / "home")
    assert not any(value == "poison" for value in observed["env"].values())
    assert (
        tomllib.loads((tmp_path / "codex-home/config.toml").read_text())["web_search"] == "disabled"
    )


def test_identity_is_stable_and_tracks_binary_changes(tmp_path: Path) -> None:
    executable = binary(tmp_path)
    first = codex_host.host_identity(executable)
    assert first == codex_host.host_identity(executable)
    assert first["execution_profile"] == codex_host.EXECUTION_PROFILE
    assert first["codex_binary"] == str(executable.resolve())
    assert first["binary_sha256"] == hashlib.sha256(executable.read_bytes()).hexdigest()
    assert first["codex_version"] == "codex-cli 0.172.0"
    assert first["native_version"]["observed_version"] == "0.172.0"
    executable.write_text(executable.read_text() + "\n")
    assert first != codex_host.host_identity(executable)


def test_context_refuses_existing_personal_state_and_auth_links(tmp_path: Path) -> None:
    launch(tmp_path)
    with pytest.raises(SkillEvalError):
        codex_host.launch_context(
            tmp_path / "codex",
            tmp_path / "work",
            tmp_path / "home",
            tmp_path / "codex-home",
            tmp_path / "managed-auth.json",
            tmp_path / "final.txt",
        )
    (tmp_path / "auth-link").symlink_to(tmp_path / "managed-auth.json")
    with pytest.raises(SkillEvalError):
        codex_host.launch_context(
            tmp_path / "codex",
            tmp_path / "work",
            tmp_path / "other-home",
            tmp_path / "other-codex",
            tmp_path / "auth-link",
            tmp_path / "other-final.txt",
        )


def test_rollouts_collect_only_native_sessions_and_enforce_limits(tmp_path: Path) -> None:
    session = tmp_path / "sessions/2026/12/02/rollout-native.jsonl"
    session.parent.mkdir(parents=True)
    session.write_bytes(b'{"type":"session_meta","payload":{"id":"native"}}\n')
    (tmp_path / "auth.json").write_bytes(b"do not retain")
    (tmp_path / "sessions/index.json").write_bytes(b"do not retain")
    streams = codex_host.collect_rollouts(tmp_path)
    assert streams == {"sessions/2026/12/02/rollout-native.jsonl": session.read_bytes()}
    with pytest.raises(SkillEvalError):
        codex_host.collect_rollouts(tmp_path, max_bytes=1)
    session.unlink()
    session.symlink_to(tmp_path / "auth.json")
    with pytest.raises(SkillEvalError):
        codex_host.collect_rollouts(tmp_path)


def test_summary_retains_observed_settings_and_unknown_coverage() -> None:
    context = {
        "turn_id": "turn-one",
        "cwd": "/task",
        "model": "chosen",
        "effort": "high",
        "approval_policy": "on-request",
        "approvals_reviewer": "auto_review",
        "permission_profile": {"type": "managed", "network": "enabled"},
    }
    rows = [
        {
            "type": "session_meta",
            "payload": {
                "id": "native",
                "cli_version": "0.172.0",
                "history_mode": "paginated",
                "model_provider": "openai",
            },
        },
        {"type": "turn_context", "payload": context},
        {
            "type": "token_usage_record",
            "payload": {"response_id": "r1", "usage": {"input_tokens": 4}},
        },
    ]
    raw = b"".join(json.dumps(row).encode() + b"\n" for row in rows)
    result = codex_host.summarize_rollouts({"rollout.jsonl": raw})
    assert result["turn_contexts"][0]["settings"] == context
    assert result["turn_contexts"][0]["thread_id"] == "native"
    assert result["session_metadata"][0]["id"] == "native"
    assert result["observed_history_modes"] == ["paginated"]
    assert result["token_usage_record_count"] == 1
    assert result["retrieval_coverage"] == "unknown"
    assert result["parse_errors"] == []
    missing = codex_host.summarize_rollouts({"bad.jsonl": b"{bad\n"})
    assert missing["settings_status"] == "missing"
    assert missing["parse_errors"]


def test_identity_refuses_missing_native_launch_options(tmp_path: Path) -> None:
    executable = binary(tmp_path)
    executable.write_text(executable.read_text().replace("--no-daemon ", ""))
    with pytest.raises(SkillEvalError, match="required host launch options"):
        codex_host.host_identity(executable)


def test_existing_foreign_codex_home_is_rejected_before_auth_link(tmp_path: Path) -> None:
    executable = binary(tmp_path)
    work = tmp_path / "work"
    work.mkdir()
    auth = tmp_path / "managed-auth.json"
    auth.write_text("opaque")
    codex_home = tmp_path / "codex-home"
    codex_home.mkdir()
    (codex_home / "AGENTS.md").write_text("personal instructions")
    with pytest.raises(SkillEvalError, match="unrelated context"):
        codex_host.launch_context(
            executable, work, tmp_path / "home", codex_home, auth, tmp_path / "final"
        )
    assert not (codex_home / "auth.json").exists()
    assert auth.read_text() == "opaque"


def test_rollout_fifo_is_refused_without_waiting_for_a_writer(tmp_path: Path) -> None:
    fifo = tmp_path / "sessions/2026/12/02/rollout-fifo.jsonl"
    fifo.parent.mkdir(parents=True)
    os.mkfifo(fifo)
    with pytest.raises(SkillEvalError, match="not a regular file"):
        codex_host.collect_rollouts(tmp_path)
