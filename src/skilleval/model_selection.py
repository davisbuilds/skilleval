"""Explicit model selection checks for the existing native catalog route."""

import re
from pathlib import Path
from typing import Any

from skilleval._vendor import openbench_gateway as _vendor
from skilleval.errors import SkillEvalError
from skilleval.grading import _read_regular


def validate_model_effort(model: str, effort: str) -> None:
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}", model):
        raise SkillEvalError("invalid native model")
    if not isinstance(effort, str) or effort not in {"low", "medium", "high", "xhigh", "max"}:
        raise SkillEvalError("invalid native reasoning effort")


def selected_entry(catalog: object, model: str) -> dict[str, Any]:
    if not isinstance(catalog, dict) or not isinstance(catalog.get("models"), list):
        raise SkillEvalError("invalid native model catalog")
    entries = [
        entry
        for entry in catalog["models"]
        if isinstance(entry, dict) and entry.get("slug") == model
    ]
    if len(entries) != 1:
        raise SkillEvalError("native model catalog requires one selected model entry")
    entry = entries[0]
    if entry.get("use_responses_lite") is not True or entry.get("tool_mode") != "code_mode_only":
        raise SkillEvalError("native model catalog differs from supported route")
    return entry


def validate_selection(catalog: Path, model: str, effort: str) -> None:
    validate_model_effort(model, effort)
    try:
        value = _vendor._json(_read_regular(catalog, 16 * 1024 * 1024))
    except (ValueError, TypeError, UnicodeError, RecursionError):
        raise SkillEvalError("invalid native model catalog") from None
    entry = selected_entry(value, model)
    levels = entry.get("supported_reasoning_levels")
    if not isinstance(levels, list) or not any(
        isinstance(level, dict) and level.get("effort") == effort for level in levels
    ):
        raise SkillEvalError("selected native reasoning effort is unsupported by catalog")
