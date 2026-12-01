"""Explicit native hosted-search compatibility; no alternate network transport."""

from __future__ import annotations

import json
import math
from typing import Any, cast

from skilleval._vendor import openbench_gateway as _vendor
from skilleval.errors import SkillEvalError
from skilleval.model_selection import selected_entry

MODEL = "gpt-6.1-sol"


def _keys(value: object, allowed: set[str], required: set[str]) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) - allowed or not required <= set(value):
        raise ValueError("unsupported native web shape")
    return value


def _text(value: object, *, maximum: int = 16384) -> None:
    if not isinstance(value, str) or not value or len(value) > maximum:
        raise ValueError("invalid native web text")


def _web_tool(value: dict[str, Any]) -> None:
    _keys(
        value,
        {"type", "external_web_access", "search_content_types"},
        {"type", "external_web_access"},
    )
    if value["type"] != "web_search" or value["external_web_access"] is not True:
        raise ValueError("invalid native web tool")
    if "search_content_types" in value and value["search_content_types"] != ["text", "image"]:
        raise ValueError("unsupported native web content types")


def _web_history(value: dict[str, Any]) -> None:
    _keys(value, {"type", "id", "status", "action", "encrypted_content"}, {"type"})
    for key in ("id", "encrypted_content"):
        if key in value:
            _text(value[key], maximum=8 * 1024 * 1024 if key == "encrypted_content" else 256)
    if "status" in value:
        _text(value["status"], maximum=256)
    if "action" not in value:
        return
    action = value["action"]
    if not isinstance(action, dict):
        raise ValueError("invalid native web action")
    kind = action.get("type")
    if kind == "search":
        _keys(action, {"type", "query", "queries"}, {"type"})
        if "query" in action:
            _text(action["query"])
        if "queries" in action:
            queries = action["queries"]
            if not isinstance(queries, list) or len(queries) > 32:
                raise ValueError("invalid native web queries")
            for query in queries:
                _text(query)
    elif kind in {"open_page", "find_in_page"}:
        allowed = {"type", "url", "pattern"} if kind == "find_in_page" else {"type", "url"}
        _keys(action, allowed, {"type"})
        if "url" in action:
            _text(action["url"])
        if "pattern" in action:
            _text(action["pattern"])
    else:
        raise ValueError("unsupported native web action")


def _annotations(value: object, text: object) -> None:
    if not isinstance(value, list) or len(value) > 512 or not isinstance(text, str):
        raise ValueError("invalid native citations")
    for annotation in value:
        item = _keys(
            annotation,
            {"type", "start_index", "end_index", "title", "url"},
            {"type", "start_index", "end_index", "title", "url"},
        )
        if item["type"] != "url_citation":
            raise ValueError("unsupported native citation")
        _text(item["title"])
        _text(item["url"])
        start, end = item["start_index"], item["end_index"]
        # WHY: The wire offsets can count encoded characters; bound them by UTF-8
        # bytes rather than assuming Python codepoint offsets are equivalent.
        if (
            type(start) is not int
            or type(end) is not int
            or not 0 <= start <= end <= len(text.encode("utf-8"))
        ):
            raise ValueError("invalid native citation offsets")


def _native_replay(item: dict[str, Any]) -> None:
    kind = item.get("type", "message")
    supported = {
        "message",
        "reasoning",
        "function_call",
        "function_call_output",
        "custom_tool_call",
        "custom_tool_call_output",
        "web_search_call",
    }
    if "internal_chat_message_metadata_passthrough" in item:
        if kind not in supported:
            raise ValueError("unsupported native metadata item")
        metadata = _keys(
            item["internal_chat_message_metadata_passthrough"],
            {"turn_id", "create_time", "content_item_kinds"},
            set(),
        )
        if "turn_id" in metadata:
            _text(metadata["turn_id"], maximum=256)
        if "create_time" in metadata:
            created = metadata["create_time"]
            if (
                type(created) not in {int, float}
                or not 0 <= created <= 1_000_000_000_000
                or not math.isfinite(created)
            ):
                raise ValueError("invalid native creation time")
        if "content_item_kinds" in metadata:
            kinds = metadata["content_item_kinds"]
            content = item.get("content")
            if (
                kind != "message"
                or not isinstance(kinds, list)
                or len(kinds) > 1024
                or not isinstance(content, list)
                or len(kinds) != len(content)
            ):
                raise ValueError("invalid native content classifications")
            for value in kinds:
                _text(value, maximum=256)
        del item["internal_chat_message_metadata_passthrough"]
    if "encrypted_content" in item and kind != "reasoning":
        if kind not in {"message", "function_call", "custom_tool_call", "web_search_call"} or (
            kind == "message" and item.get("role") != "assistant"
        ):
            raise ValueError("unsupported native encrypted item")
        _text(item["encrypted_content"], maximum=8 * 1024 * 1024)
        del item["encrypted_content"]
    if "encrypted_function_args" in item:
        values = item["encrypted_function_args"]
        if kind != "function_call" or not isinstance(values, list) or len(values) > 128:
            raise ValueError("invalid native encrypted arguments")
        for value in values:
            _text(value, maximum=8 * 1024 * 1024)
        del item["encrypted_function_args"]


def validate_web_search_body(raw: bytes, config: object) -> dict[str, Any]:
    """Admit only the native hosted web additions, retaining all base policy checks.

    A validation-only copy removes independently checked web metadata before
    applying the original local-tool validator. The broker forwards ``raw``
    unchanged. No schema, destination, remote reference or tool is expanded by
    the copy operation. The default broker never calls this validator.
    """
    try:
        body = cast(dict[str, Any], _vendor._json(raw))
        shadow = json.loads(json.dumps(body))
        if shadow.get("include") == ["reasoning.encrypted_content", "output.encrypted_content"]:
            shadow["include"] = ["reasoning.encrypted_content"]
        tools = shadow.get("tools", [])
        if not isinstance(tools, list) or len(tools) > 128:
            raise ValueError("invalid tools")
        web_tools = [
            tool for tool in tools if isinstance(tool, dict) and tool.get("type") == "web_search"
        ]
        if len(web_tools) > 1:
            raise ValueError("duplicate native web tool")
        for tool in web_tools:
            _web_tool(tool)
        shadow["tools"] = [tool for tool in tools if tool not in web_tools]
        items = shadow.get("input")
        if not isinstance(items, list):
            raise ValueError("invalid input")
        local_items = []
        for item in items:
            if not isinstance(item, dict):
                raise ValueError("invalid input item")
            _native_replay(item)
            if item.get("type") == "web_search_call":
                _web_history(item)
                continue
            if item.get("type", "message") == "message" and isinstance(item.get("content"), list):
                for part in item["content"]:
                    if (
                        isinstance(part, dict)
                        and part.get("type") == "output_text"
                        and "annotations" in part
                    ):
                        if item.get("role") != "assistant":
                            raise ValueError("native citations require assistant output")
                        _annotations(part["annotations"], part.get("text"))
                        part["annotations"] = []
            local_items.append(item)
        shadow["input"] = local_items
        _vendor.validate_body(json.dumps(shadow).encode(), cast(_vendor.GatewayConfig, config))
        return body
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError, AttributeError):
        raise ValueError("request violates inference policy") from None


def effective_catalog(raw: bytes, *, web_search: bool = False, model: str = MODEL) -> bytes:
    """Derive an opt-in native profile without changing its source catalog."""
    if type(web_search) is not bool:
        raise SkillEvalError("invalid native web search capability")
    if not web_search:
        return raw
    try:
        if len(raw) > 16 * 1024 * 1024:
            raise ValueError
        catalog = _vendor._json(raw)
        entry = selected_entry(catalog, model)
        entry["use_responses_lite"] = False
        return (json.dumps(catalog, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    except (ValueError, TypeError, UnicodeError, RecursionError, SkillEvalError):
        selected = "expected Sol" if model == MODEL else "selected model"
        raise SkillEvalError(f"native web search requires the {selected} catalog entry") from None
