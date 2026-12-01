"""Frozen model selection preserves legacy plans and binds dispatch accounting."""

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest
from test_runner import route as route
from test_study import prepared as prepared

from skilleval import runner, study
from skilleval.errors import SkillEvalError


def _write(path: Path, value: dict[str, Any]) -> str:
    raw = json.dumps(value).encode()
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def test_custom_selection_is_frozen_and_dispatched(
    prepared: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    source = json.loads(prepared["plan_path"].read_text())
    schedule = json.loads(Path("examples/pricing/gpt-6.1-sol-standard-2026-10-28.json").read_text())
    schedule["model"] = "gpt-6.2-terra"
    catalog = prepared["plan_path"].with_name("terra-catalog.json")
    catalog.write_text(
        json.dumps(
            {
                "models": [
                    {
                        "slug": "gpt-6.2-terra",
                        "use_responses_lite": True,
                        "tool_mode": "code_mode_only",
                        "supported_reasoning_levels": [{"effort": "high"}],
                    }
                ]
            }
        )
    )
    selected_digest = study.file_digest(catalog)
    spec = study.StudySpec.model_validate_json(
        json.dumps(
            {
                **source["spec"],
                "catalog": str(catalog),
                "catalog_sha256": selected_digest,
                "model": "gpt-6.2-terra",
                "effort": "high",
                "price_schedule": schedule,
            }
        )
    )
    invalid = spec.model_copy(update={"effort": "max"})
    with pytest.raises(SkillEvalError, match="unsupported by catalog"):
        study.prepare_study(invalid, prepared["plan_path"].with_name("invalid-plan.json"))
    destination = prepared["plan_path"].with_name("terra-plan.json")
    receipt = study.prepare_study(spec, destination)
    plan, frozen = study._plan(destination, receipt["sha256"])
    assert plan["model"] == frozen.model == "gpt-6.2-terra"
    assert plan["effort"] == frozen.effort == "high"
    assert plan["catalog_sha256"] == frozen.catalog_sha256 == selected_digest
    calls = []

    def stopped_native(*args: Any, **kwargs: Any) -> dict[str, Any]:
        calls.append(kwargs)
        raise SkillEvalError("controlled pre-launch stop")

    monkeypatch.setattr(runner, "run_native", stopped_native)
    prepared.update(plan_path=destination, expected_sha256=receipt["sha256"])
    result = study.run_study(**prepared, development=True)
    assert calls and all(call["model"] == "gpt-6.2-terra" for call in calls)
    assert all(call["effort"] == "high" for call in calls)
    assert all(call["catalog_sha256"] == selected_digest for call in calls)
    for cell in result["cells"]:
        for attempt in cell["attempts"]:
            dispatch = json.loads((Path(attempt["path"]) / "dispatch.json").read_text())
            assert dispatch["native_expected"]["model"] == "gpt-6.2-terra"
            assert dispatch["native_expected"]["catalog_sha256"] == selected_digest
            assert attempt["cost"]["schedule"]["model"] == "gpt-6.2-terra"


@pytest.mark.parametrize("version", [1, 2, 3, 4])
def test_legacy_model_contract_does_not_acquire_custom_selection(
    prepared: dict[str, Any], version: int
) -> None:
    path = prepared["plan_path"]
    plan = json.loads(path.read_text())
    plan["schema_version"] = version
    plan.pop("catalog_sha256", None)
    for key in ("model", "effort", "catalog_sha256"):
        plan["spec"].pop(key, None)
    if version < 4:
        plan.pop("acceptance_policy")
    if version < 3:
        for task in plan["spec"]["tasks"]:
            task.pop("mode")
    if version == 1:
        for key in ("invocation_policy", "price_schedule"):
            plan["spec"].pop(key)
        for key in ("invocations", "skill_name"):
            plan.pop(key)
    digest = _write(path, plan)
    original = path.read_bytes()
    _, spec = study._plan(path, digest)
    assert (spec.model, spec.effort) == (study.MODEL, study.EFFORT)
    assert path.read_bytes() == original
    plan["spec"]["model"] = plan["model"] = "gpt-6.2-terra"
    digest = _write(path, plan)
    with pytest.raises(SkillEvalError, match="model"):
        study._plan(path, digest)


def test_selected_price_schedule_and_legacy_admission(prepared: dict[str, Any]) -> None:
    plan = json.loads(prepared["plan_path"].read_text())
    values = {**plan["spec"], "model": "gpt-6.2-terra"}
    schedule = json.loads(Path("examples/pricing/gpt-6.1-sol-standard-2026-10-28.json").read_text())
    schedule["model"] = "gpt-6.2-terra"
    spec = study.StudySpec.model_validate_json(json.dumps({**values, "price_schedule": schedule}))
    assert spec.price_schedule is not None and spec.price_schedule.model == spec.model
    with pytest.raises(ValueError, match=r"admission.*model"):
        study.StudySpec.model_validate_json(
            json.dumps({**values, "admission": "/unread/seal.json", "admission_sha256": "a" * 64})
        )


@pytest.mark.parametrize("field", ["model", "effort", "catalog_sha256"])
def test_model_bindings_cannot_drift_in_plan_or_dispatch(
    prepared: dict[str, Any], monkeypatch: pytest.MonkeyPatch, field: str
) -> None:
    path = prepared["plan_path"]
    plan = json.loads(path.read_text())
    original = path.read_bytes()
    plan[field] = "b" * 64 if field == "catalog_sha256" else "different"
    with pytest.raises(SkillEvalError, match="differs"):
        study._plan(path, _write(path, plan))
    path.write_bytes(original)

    def stopped_native(*args: Any, **kwargs: Any) -> dict[str, Any]:
        raise SkillEvalError("controlled pre-launch stop")

    monkeypatch.setattr(runner, "run_native", stopped_native)
    result = study.run_study(**prepared, development=True)
    dispatch_path = Path(result["cells"][0]["attempts"][0]["path"]) / "dispatch.json"
    dispatch = json.loads(dispatch_path.read_text())
    dispatch["native_expected"][field] = plan[field]
    _write(dispatch_path, dispatch)
    with pytest.raises(SkillEvalError, match="dispatch model selection"):
        study.report_study(path, prepared["expected_sha256"], prepared["output"])
