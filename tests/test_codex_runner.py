from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from skilleval import evidence
from skilleval.codex_runner import run_host_research
from skilleval.errors import SkillEvalError
from skilleval.identity import file_digest
from skilleval.judge import _run_files


@pytest.fixture
def native_inputs(tmp_path: Path) -> tuple[Path, Path, Path]:
    source = tmp_path / "source"
    source.mkdir()
    (source / "brief.md").write_text("Research the question using public sources.\n")
    bundle = tmp_path / "input"
    evidence.snapshot(source, bundle)
    auth = tmp_path / "owner-auth.json"
    auth.write_text("PRIVATE AUTH SENTINEL")
    auth.chmod(0o600)
    binary = tmp_path / "codex"
    binary.write_text(
        f"#!{sys.executable}\n"
        + """import json, os, pathlib, sys, time, tomllib
if "--version" in sys.argv:
    print("codex-cli 0.172.0")
    raise SystemExit
if "--help" in sys.argv:
    print("--no-daemon --approve-for-me --ignore-rules --strict-config")
    raise SystemExit
cfg = tomllib.loads((pathlib.Path(os.environ["CODEX_HOME"]) / "config.toml").read_text())
assert "OPENAI_API_KEY" not in os.environ
assert "CODEX_ACCESS_TOKEN" not in os.environ
assert os.environ["HOME"] != str(pathlib.Path.home().parent)
auth = pathlib.Path(os.environ["CODEX_HOME"]) / "auth.json"
assert auth.is_symlink()
assert "PRIVATE AUTH SENTINEL" in auth.read_text()
assert "--approve-for-me" in sys.argv
assert "--no-daemon" in sys.argv
assert "--ignore-rules" in sys.argv
assert "-s" not in sys.argv
assert cfg["service_tier"] == "default"
assert cfg["sandbox_workspace_write"]["network_access"] is True
assert "model_catalog_json" not in cfg
assert "model_provider" not in cfg
prompt = sys.stdin.read()
work = pathlib.Path.cwd()
(work / "report.md").write_text("Source-supported research answer.\\n")
print(json.dumps({"type":"thread.started","thread_id":"test-thread"}), flush=True)
print(json.dumps({"type":"turn.started"}), flush=True)
sessions = pathlib.Path(os.environ["CODEX_HOME"]) / "sessions" / "2026" / "12" / "02"
sessions.mkdir(parents=True)
records = [
    {"type":"session_meta","payload":{"id":"test-thread","cli_version":"0.172.0","model_provider":"openai","history_mode":"paginated"}},
    {"type":"turn_context","payload":{"turn_id":"test-turn","cwd":str(work),"approval_policy":"on-request","approvals_reviewer":"auto_review","permission_profile":{"type":"managed","file_system":{"type":"restricted","entries":[{"path":{"type":"path","path":str(work)},"access":"write"}]},"network":"enabled"},"model":cfg["model"],"effort":cfg["model_reasoning_effort"]}},
]
if prompt == "mismatch":
    records[1]["payload"]["approvals_reviewer"] = "user"
if prompt == "missing":
    records = []
(sessions / "rollout-test.jsonl").write_text("".join(json.dumps(x)+"\\n" for x in records))
if prompt == "wait":
    time.sleep(30)
if prompt == "link":
    (work / "stolen.txt").symlink_to(auth)
final = pathlib.Path(sys.argv[sys.argv.index("-o") + 1])
final.write_text("Completed research.\\n")
usage = {"input_tokens":100,"cached_input_tokens":20,"output_tokens":10}
print(json.dumps({"type":"turn.completed","usage":usage}), flush=True)
"""
    )
    binary.chmod(0o700)
    return bundle, binary, auth


def _run(native_inputs: tuple[Path, Path, Path], output: Path, **overrides: object) -> dict:
    bundle, binary, auth = native_inputs
    kwargs = {
        "prompt": "research",
        "codex_binary": binary,
        "auth_file": auth,
        "model": "gpt-6.1-sol",
        "expected_digest": file_digest(bundle / "manifest.json"),
    }
    kwargs.update(overrides)
    return run_host_research(bundle, output, **kwargs)


def test_native_research_retains_gradable_artifacts_without_auth(
    native_inputs: tuple[Path, Path, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "DO NOT INHERIT")
    output = tmp_path / "run"
    report = _run(native_inputs, output)
    assert report["status"] == "completed"
    assert report["execution_profile"] == "codex-host-research-v1"
    assert report["cleanup_complete"] is True
    assert report["original_input_unchanged"] is True
    assert report["usage_accounting"]["total_tokens"] == 110
    assert report["usage_accounting"]["provider_reconciliation"]["status"] == "unknown"
    assert report.get("request_count") is None
    receipt, _, artifacts = _run_files(output, mode="repair")
    assert artifacts["task/report.md"].startswith(b"Source-supported")
    assert receipt["host_identity"]["binary_sha256"] == file_digest(native_inputs[1])
    for path in output.rglob("*"):
        if path.is_file():
            assert b"PRIVATE AUTH SENTINEL" not in path.read_bytes()
    assert not Path(report["host_context_path"]).exists()


def test_native_research_timeout_retains_partial_work_and_cleans_context(
    native_inputs: tuple[Path, Path, Path], tmp_path: Path
) -> None:
    report = _run(native_inputs, tmp_path / "timeout", prompt="wait", native_timeout_seconds=1)
    assert report["status"] == "timed-out"
    assert report["cleanup_complete"] is True
    assert report["usage_accounting"]["status"] == "incomplete"
    _, _, artifacts = _run_files(tmp_path / "timeout", mode="repair")
    assert "task/report.md" in artifacts


def test_native_research_does_not_follow_agent_created_links(
    native_inputs: tuple[Path, Path, Path], tmp_path: Path
) -> None:
    output = tmp_path / "linked"
    report = _run(native_inputs, output, prompt="link")
    assert report["status"] == "partial"
    assert report["cleanup_complete"] is True
    assert "artifact" in report["error"]
    assert (output / "artifacts.tar").exists()
    assert report["native_rollouts"]["status"] == "retained"
    assert b"PRIVATE AUTH SENTINEL" not in (output / "artifacts.tar").read_bytes()


def test_native_research_rejects_changed_frozen_input_before_launch(
    native_inputs: tuple[Path, Path, Path], tmp_path: Path
) -> None:
    (native_inputs[0] / "brief.md").chmod(0o600)
    (native_inputs[0] / "brief.md").write_text("Changed input")
    with pytest.raises(SkillEvalError):
        _run(native_inputs, tmp_path / "changed")
    assert not (tmp_path / "changed").exists()


@pytest.mark.parametrize("prompt", ["mismatch", "missing"])
def test_native_settings_must_be_observed_and_match(
    native_inputs: tuple[Path, Path, Path], tmp_path: Path, prompt: str
) -> None:
    report = _run(native_inputs, tmp_path / "bad-settings", prompt=prompt)
    assert report["status"] == "partial"
    assert report["cleanup_complete"] is True
    assert report["effective_settings"]["status"] != "matched"
    assert report["usage_accounting"]["status"] == "complete"


def test_host_report_enters_existing_artifact_grading_path(
    native_inputs: tuple[Path, Path, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from skilleval import repair

    monkeypatch.chdir(tmp_path)
    output = tmp_path / "gradable"
    report = _run(native_inputs, output, auth_file=Path("owner-auth.json"))
    assert report["status"] == "completed"
    worker = tmp_path / "worker.py"
    worker.write_text("raise RuntimeError('VM-only checker must not run here')\n")
    spec = repair.RepairSpec(
        task_id="research",
        input_bundle=str(native_inputs[0]),
        input_sha256=file_digest(native_inputs[0] / "manifest.json"),
        prompt="research",
        editable_paths=("report.md",),
        worker=str(worker),
        worker_sha256=file_digest(worker),
        probes=(repair.RepairProbe(probe_id="report", request={}, expected=True),),
        source_url="https://example.invalid/authored",
        source_revision="authored-v1",
    )
    task = tmp_path / "task.json"
    prepared = repair.prepare_repair(spec, task)
    collected = repair.collect_repair(task, prepared["sha256"], output, tmp_path / "collected")
    assert collected["status"] == "collected"
    record = json.loads((tmp_path / "collected/repair-result.json").read_text())
    assert record["provenance"]["execution_profile"] == "codex-host-research-v1"
    assert record["provenance"]["recovery_sha256"] is None
