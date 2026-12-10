"""Host research studies preserve pairing, durable evidence and legacy VM contracts."""

import hashlib
import io
import json
import sys
import tarfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from skilleval import evidence, runner, study, treatments
from skilleval.errors import SkillEvalError


@pytest.fixture
def host_study(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    source = tmp_path / "research"
    source.mkdir()
    (source / "BRIEF.md").write_text("Investigate the supplied research question.\n")
    captured = evidence.snapshot(source, tmp_path / "input")
    skill = tmp_path / "skill"
    skill.mkdir()
    (skill / "SKILL.md").write_text(
        "---\nname: study-research\ndescription: Research a question.\n---\n"
        "Check sources and counterevidence before presenting conclusions.\n"
    )
    skill_bundle = tmp_path / "skill-bundle"
    treatment = treatments.capture_skill(
        skill,
        None,
        skill_bundle,
        source_url="https://example.invalid/research",
        source_revision="authored-v1",
    )
    binary = tmp_path / "codex"
    binary.write_text("native test identity\n")
    identity = {
        "execution_profile": "codex-host-research-v1",
        "codex_binary": str(binary),
        "binary_sha256": study.file_digest(binary),
        "codex_version": "codex-cli 0.164.0",
        "native_version": {"observed_version": "0.164.0"},
        "launch_policy_sha256": "a" * 64,
    }
    calls: list[dict[str, Any]] = []
    adapter = SimpleNamespace(
        host_identity=lambda selected, profile=None: {
            **identity,
            "execution_profile": profile.name if profile else identity["execution_profile"],
        }
    )
    monkeypatch.setitem(sys.modules, "skilleval.codex_runner", adapter)
    spec = study.StudySpec(
        study_id="host-research",
        execution_profile="codex-host-research-v1",
        codex_binary=str(binary),
        tasks=(
            study.StudyTask(
                mode="repair",
                task_id="question",
                input_bundle=str(tmp_path / "input"),
                input_sha256=captured["manifest_sha256"],
                prompt="Investigate the question.",
            ),
        ),
        skill_bundle=str(skill_bundle),
        skill_sha256=treatment["manifest_sha256"],
        model="gpt-6.1-sol",
        effort="high",
        web_search=True,
        order_seed=17,
    )
    return {
        "spec": spec,
        "plan_path": tmp_path / "plan.json",
        "output": tmp_path / "study",
        "identity": identity,
        "adapter": adapter,
        "calls": calls,
    }


def test_host_plan_freezes_native_route_without_vm_inputs(
    host_study: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbid(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("host studies must not inspect a VM or catalog")

    monkeypatch.setattr(study, "snapshot_identity", forbid)
    monkeypatch.setattr(study, "_image_archive", forbid)
    result = study.prepare_study(host_study["spec"], host_study["plan_path"])
    plan = json.loads(host_study["plan_path"].read_text())
    assert plan["schema_version"] == 6
    assert plan["execution_profile"] == "codex-host-research-v1"
    assert plan["identity"] == host_study["identity"]
    for key in (
        "runtime",
        "image",
        "image_sha256",
        "catalog",
        "catalog_sha256",
        "max_requests_per_attempt",
    ):
        assert key not in plan["spec"]
    assert result["maximum_provider_requests"] is None
    _, loaded = study._plan(host_study["plan_path"], result["sha256"])
    assert loaded.execution_profile == "codex-host-research-v1"


@pytest.mark.parametrize(
    "change",
    [
        {"runtime": "/unused/runtime"},
        {"image": "/unused/image"},
        {"catalog": "/unused/catalog"},
        {"catalog_sha256": "a" * 64},
        {"max_requests_per_attempt": 1},
        {"codex_binary": None},
        {"admission": "/unused/admission", "admission_sha256": "a" * 64},
    ],
)
def test_host_profile_refuses_vm_and_broker_contracts(
    host_study: dict[str, Any],
    change: dict[str, Any],
) -> None:
    data = host_study["spec"].model_dump(mode="json")
    data.update(change)
    with pytest.raises(ValueError):
        study.StudySpec.model_validate_json(json.dumps(data))


def test_host_profile_requires_unpackaged_document_output(host_study: dict[str, Any]) -> None:
    data = host_study["spec"].model_dump(mode="json")
    data["tasks"][0]["mode"] = "review"
    with pytest.raises(ValueError):
        study.StudySpec.model_validate_json(json.dumps(data))
    data["tasks"][0]["mode"] = "repair"
    data["tasks"][0].update(
        package="/unused/package",
        package_sha256="a" * 64,
        environment_validation="/unused/validation",
        environment_validation_sha256="b" * 64,
    )
    with pytest.raises(ValueError):
        study.StudySpec.model_validate_json(json.dumps(data))


def _native_runner(host_study: dict[str, Any], profile: str = "codex-host-research-v1") -> None:
    def run(input_bundle: Path, output: Path, **kwargs: Any) -> dict[str, Any]:
        host_study["calls"].append(kwargs)
        output.mkdir()
        final = b"Research result with declared evidence gaps.\n"
        events = b'{"type":"turn.completed"}\n'
        (output / "prompt.txt").write_text(kwargs["prompt"])
        (output / "final.txt").write_bytes(final)
        (output / "events.jsonl").write_bytes(events)
        with tarfile.open(output / "artifacts.tar", "w") as archive:
            for name, raw in {
                "evidence/final.txt": final,
                "evidence/events.jsonl": events,
                "task/report.md": final,
            }.items():
                info = tarfile.TarInfo(name)
                info.size = len(raw)
                archive.addfile(info, io.BytesIO(raw))
        manifest = runner.validate_artifacts(output / "artifacts.tar", 64 * 1024 * 1024, 10000)
        runner._exclusive(output / "artifacts.json", runner._json(manifest))
        report = {
            "schema_version": 1,
            "kind": "skilleval-native-run",
            "mode": "repair",
            "status": "completed",
            "execution_profile": profile,
            "host_identity": kwargs["expected_identity"],
            "identity": kwargs["expected_identity"],
            "codex_identity": host_study["identity"]["native_version"],
            "model": kwargs["model"],
            "effort": kwargs["effort"],
            "web_search": kwargs["web_search"],
            "native_timeout_seconds": kwargs["native_timeout_seconds"],
            "input_digest": runner.snapshot_digest(input_bundle),
            "prompt_sha256": hashlib.sha256(kwargs["prompt"].encode()).hexdigest(),
            "copied_input": {"sha256": runner.snapshot_digest(input_bundle), "files": []},
            "skill_treatment": {"manifest_sha256": kwargs["skill_digest"]},
            "cleanup_complete": True,
            "events": "events.jsonl",
            "final_text": "final.txt",
            "artifacts": {
                "archive": "artifacts.tar",
                "manifest": "artifacts.json",
                "sha256": manifest["sha256"],
                "manifest_sha256": study.file_digest(output / "artifacts.json"),
            },
        }
        runner._publish_receipt(output, report)
        return report

    attribute = "run_host_solver" if profile == "codex-host-solver-v1" else "run_host_research"
    setattr(host_study["adapter"], attribute, run)


def test_host_pair_dispatches_exact_arms_and_replays_retained_artifacts(
    host_study: dict[str, Any],
) -> None:
    _native_runner(host_study)
    prepared = study.prepare_study(host_study["spec"], host_study["plan_path"])
    args = {
        "plan_path": host_study["plan_path"],
        "expected_sha256": prepared["sha256"],
        "output": host_study["output"],
        "development": True,
    }
    result = study.run_study(**args)
    assert result["status"] == "complete"
    assert result["primary_completed_cells"] == 2
    assert result["pairs"][0]["harness_comparable"] is True
    calls = {call["arm"]: call for call in host_study["calls"]}
    assert calls["absent"]["prompt"] == "Investigate the question."
    assert calls["available"]["prompt"] == (
        "Use $study-research for this task.\n\nInvestigate the question."
    )
    assert calls["absent"]["skill_bundle"] is None
    assert calls["available"]["skill_digest"] == host_study["spec"].skill_sha256
    assert all(call["expected_identity"] == host_study["identity"] for call in calls.values())
    assert all(cell["primary"]["request_count"] is None for cell in result["cells"])
    assert study.run_study(**args) == result
    assert len(host_study["calls"]) == 2


def test_changed_host_identity_refuses_dispatch(host_study: dict[str, Any]) -> None:
    _native_runner(host_study)
    prepared = study.prepare_study(host_study["spec"], host_study["plan_path"])
    host_study["identity"]["binary_sha256"] = "b" * 64
    with pytest.raises(SkillEvalError, match="identity changed"):
        study.run_study(
            host_study["plan_path"],
            prepared["sha256"],
            host_study["output"],
            development=True,
        )
    assert not host_study["calls"]


def test_old_plan_schema_cannot_select_host_route(host_study: dict[str, Any]) -> None:
    study.prepare_study(host_study["spec"], host_study["plan_path"])
    plan = json.loads(host_study["plan_path"].read_text())
    plan["schema_version"] = 5
    raw = json.dumps(plan).encode()
    host_study["plan_path"].write_bytes(raw)
    with pytest.raises(SkillEvalError, match="legacy"):
        study._plan(host_study["plan_path"], hashlib.sha256(raw).hexdigest())


@pytest.mark.parametrize("field", ["codex_binary", "native_timeout_seconds", "web_search"])
def test_host_plan_requires_frozen_native_policy(
    host_study: dict[str, Any],
    field: str,
) -> None:
    study.prepare_study(host_study["spec"], host_study["plan_path"])
    plan = json.loads(host_study["plan_path"].read_text())
    del plan["spec"][field]
    raw = json.dumps(plan).encode()
    host_study["plan_path"].write_bytes(raw)
    with pytest.raises(SkillEvalError, match="execution bindings"):
        study._plan(host_study["plan_path"], hashlib.sha256(raw).hexdigest())


def test_host_cleanup_requires_receipt_after_native_work_begins(
    host_study: dict[str, Any],
) -> None:
    native = host_study["output"] / "attempts" / "cell-00001" / "attempt-001" / "native"
    native.mkdir(parents=True)
    study._new(
        native.parent / "dispatch.json",
        {
            "native_expected": {"execution_profile": "codex-host-research-v1"},
        },
    )
    assert study._clean_native(native) is False
    study._new(native / "native-run.json", {"cleanup_complete": False})
    assert study._clean_native(native) is False


def test_host_plan_accepts_installed_binary_symlink(
    host_study: dict[str, Any], tmp_path: Path
) -> None:
    link = tmp_path / "installed-codex"
    link.symlink_to(host_study["identity"]["codex_binary"])
    spec = host_study["spec"].model_copy(update={"codex_binary": str(link)})
    result = study.prepare_study(spec, host_study["plan_path"])
    _, frozen = study._plan(host_study["plan_path"], result["sha256"])
    assert frozen.codex_binary == str(link.resolve())


def test_standalone_host_cleanup_requires_receipt_and_removed_context(tmp_path: Path) -> None:
    native = tmp_path / "standalone"
    native.mkdir()
    context = tmp_path / "context"
    context.mkdir()
    receipt = native / "native-run.json"
    record = {
        "execution_profile": "codex-host-research-v1",
        "cleanup_complete": False,
        "host_context_path": str(context),
    }
    receipt.write_text(json.dumps(record))
    assert study._clean_native(native) is False
    record["cleanup_complete"] = True
    receipt.write_text(json.dumps(record))
    assert study._clean_native(native) is False
    context.rmdir()
    assert study._clean_native(native) is True


def _solver_spec(host_study: dict[str, Any], **changes: Any) -> study.StudySpec:
    data = host_study["spec"].model_dump(mode="json")
    data.update({"study_id": "host-solver", "execution_profile": "codex-host-solver-v1", **changes})
    data.pop("web_search", None)
    if "web_search" in changes:
        data["web_search"] = changes["web_search"]
    return study.StudySpec.model_validate_json(json.dumps(data))


def test_solver_plan_freezes_its_own_route(host_study: dict[str, Any]) -> None:
    result = study.prepare_study(_solver_spec(host_study), host_study["plan_path"])
    plan = json.loads(host_study["plan_path"].read_text())
    assert plan["execution_profile"] == "codex-host-solver-v1"
    assert plan["identity"]["execution_profile"] == "codex-host-solver-v1"
    assert plan["spec"]["web_search"] is False
    _, loaded = study._plan(host_study["plan_path"], result["sha256"])
    assert loaded.execution.host_isolation is not None


def test_solver_plan_refuses_web_search(host_study: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match="web search"):
        _solver_spec(host_study, web_search=True)


def test_solver_pair_dispatches_through_the_solver_runner(host_study: dict[str, Any]) -> None:
    _native_runner(host_study, "codex-host-solver-v1")
    host_study["adapter"].run_host_research = lambda *args, **kwargs: pytest.fail(
        "solver plans must not dispatch through the research runner"
    )
    prepared = study.prepare_study(_solver_spec(host_study), host_study["plan_path"])
    result = study.run_study(
        host_study["plan_path"], prepared["sha256"], host_study["output"], development=True
    )
    assert result["status"] == "complete"
    assert result["pairs"][0]["harness_comparable"] is True
    assert {call["arm"] for call in host_study["calls"]} == {"absent", "available"}
    assert all(call["web_search"] is False for call in host_study["calls"])


def test_solver_cleanup_requires_removed_context(tmp_path: Path) -> None:
    native = tmp_path / "solver"
    native.mkdir()
    context = tmp_path / "context"
    context.mkdir()
    record = {
        "execution_profile": "codex-host-solver-v1",
        "cleanup_complete": True,
        "host_context_path": str(context),
    }
    (native / "native-run.json").write_text(json.dumps(record))
    assert study._clean_native(native) is False
    context.rmdir()
    assert study._clean_native(native) is True
