"""Bounded native search request validation; transport destinations stay host-owned."""

from __future__ import annotations

from typing import Any, cast

from skilleval._vendor import openbench_gateway as _vendor

COMMAND_FIELDS = {
    "search_query": ({"q", "recency", "domains"}, {"q"}),
    "literature_search_query": ({"q", "recency", "domains"}, {"q"}),
    "image_query": ({"q", "recency", "domains"}, {"q"}),
    "open": ({"ref_id", "lineno"}, {"ref_id"}),
    "click": ({"ref_id", "id"}, {"ref_id", "id"}),
    "find": ({"ref_id", "pattern"}, {"ref_id", "pattern"}),
    "screenshot": ({"ref_id", "pageno"}, {"ref_id", "pageno"}),
    "finance": ({"ticker", "type", "market"}, {"ticker", "type"}),
    "weather": ({"location", "start", "duration"}, {"location"}),
    "sports": (
        {"tool", "fn", "league", "team", "opponent", "date_from", "date_to", "num_games", "locale"},
        {"fn", "league"},
    ),
    "time": ({"utc_offset"}, {"utc_offset"}),
}
INTEGER_FIELDS = {"recency", "lineno", "id", "pageno", "duration", "num_games"}


def _keys(value: object, allowed: set[str], required: set[str] | None = None) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) - allowed or not (required or set()) <= set(value):
        raise ValueError("unsupported search shape")
    return value


def _text(value: object) -> None:
    if not isinstance(value, str):
        raise ValueError("invalid search text")


def _uint(value: object) -> None:
    if type(value) is not int or not 0 <= value <= 2**64 - 1:
        raise ValueError("invalid search integer")


def _strings(value: object) -> None:
    if not isinstance(value, list):
        raise ValueError("invalid search list")
    for item in value:
        _text(item)


def _commands(value: object) -> None:
    commands = _keys(value, set(COMMAND_FIELDS) | {"response_length"})
    for name, operations in commands.items():
        if name == "response_length":
            if operations not in ("short", "medium", "long"):
                raise ValueError("invalid search response length")
            continue
        if not isinstance(operations, list):
            raise ValueError("invalid search operations")
        allowed, required = COMMAND_FIELDS[name]
        for operation in operations:
            for field, field_value in _keys(operation, allowed, required).items():
                if field in INTEGER_FIELDS:
                    _uint(field_value)
                elif field == "domains":
                    _strings(field_value)
                else:
                    _text(field_value)


def _input(value: object) -> None:
    if isinstance(value, str):
        return
    if not isinstance(value, list):
        raise ValueError("invalid search history")
    for item in value:
        message = _keys(
            item,
            {
                "type",
                "id",
                "status",
                "role",
                "content",
                "phase",
                "internal_chat_message_metadata_passthrough",
            },
            {"role", "content"},
        )
        if message.get("type", "message") != "message" or message["role"] not in (
            "user",
            "assistant",
        ):
            raise ValueError("search history requires visible messages")
        if not isinstance(message["content"], list):
            raise ValueError("invalid search content")
        for part in message["content"]:
            part = _keys(part, {"type", "text", "annotations", "logprobs"}, {"type", "text"})
            if part["type"] not in ("input_text", "output_text"):
                raise ValueError("search context requires text")
            _text(part["text"])


def _settings(value: object) -> None:
    settings = _keys(
        value,
        {
            "user_location",
            "search_context_size",
            "filters",
            "image_settings",
            "allowed_callers",
            "external_web_access",
        },
    )
    if settings.get("external_web_access") is not True:
        raise ValueError("search requires the explicit live capability")
    if settings.get("allowed_callers", ["direct"]) != ["direct"]:
        raise ValueError("unsupported search caller")
    if "search_context_size" in settings and settings["search_context_size"] not in (
        "low",
        "medium",
        "high",
    ):
        raise ValueError("invalid search context size")
    if "user_location" in settings:
        location = _keys(
            settings["user_location"], {"type", "country", "region", "city", "timezone"}, {"type"}
        )
        if location["type"] != "approximate":
            raise ValueError("invalid search location")
        for item in location.values():
            _text(item)
    if "filters" in settings:
        for item in _keys(settings["filters"], {"allowed_domains", "blocked_domains"}).values():
            _strings(item)
    if "image_settings" in settings:
        image = _keys(settings["image_settings"], {"max_results", "caption"})
        if "max_results" in image:
            _uint(image["max_results"])
        if "caption" in image and type(image["caption"]) is not bool:
            raise ValueError("invalid image caption setting")


def validate_search_body(raw: bytes, config: object) -> dict[str, Any]:
    """Validate the pinned native protocol without rewriting the forwarded bytes."""
    try:
        profile = cast(_vendor.GatewayConfig, config)
        if len(raw) > profile.max_body_bytes:
            raise ValueError("oversized search request")
        body = _keys(
            _vendor._json(raw),
            {"id", "model", "reasoning", "input", "commands", "settings", "max_output_tokens"},
            {"id", "model", "commands", "settings"},
        )
        _text(body["id"])
        if not body["id"] or body["model"] != profile.model:
            raise ValueError("search model mismatch")
        if body.get("reasoning") is not None:
            reasoning = _keys(body["reasoning"], {"effort", "summary", "context"}, {"effort"})
            if reasoning["effort"] != profile.effort:
                raise ValueError("search effort mismatch")
        if "input" in body:
            _input(body["input"])
        _commands(body["commands"])
        _settings(body["settings"])
        if "max_output_tokens" in body:
            _uint(body["max_output_tokens"])
        return body
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError, AttributeError):
        raise ValueError("request violates search policy") from None
