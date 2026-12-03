import json
from pathlib import Path

import pytest

from skilleval.errors import SkillEvalError
from skilleval.model_selection import validate_selection


def entry(model: str = "gpt-6.2-sol") -> dict:
    return {
        "slug": model,
        "supported_reasoning_levels": [{"effort": "high"}],
        "tool_mode": "code_mode_only",
        "use_responses_lite": True,
        "shell_type": "unified_exec",
    }


def test_selected_catalog_model_and_effort_are_required(tmp_path: Path) -> None:
    catalog = tmp_path / "models.json"
    catalog.write_text(json.dumps({"models": [entry()]}))
    validate_selection(catalog, "gpt-6.2-sol", "high")
    with pytest.raises(SkillEvalError, match="catalog"):
        validate_selection(catalog, "gpt-6.1-terra", "high")
    with pytest.raises(SkillEvalError, match="effort"):
        validate_selection(catalog, "gpt-6.2-sol", "low")


@pytest.mark.parametrize(
    "models",
    [
        [entry(), entry()],
        [entry() | {"tool_mode": "code_mode"}],
        [entry() | {"use_responses_lite": False}],
        [entry() | {"supported_reasoning_levels": None}],
    ],
)
def test_ambiguous_or_incompatible_catalog_is_refused(tmp_path: Path, models: list) -> None:
    catalog = tmp_path / "models.json"
    catalog.write_text(json.dumps({"models": models}))
    with pytest.raises(SkillEvalError):
        validate_selection(catalog, "gpt-6.2-sol", "high")
