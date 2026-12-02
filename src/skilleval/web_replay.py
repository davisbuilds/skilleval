"""Source-text continuity observations; opaque replay identities remain diagnostic only."""

from __future__ import annotations

import hashlib
import json
from bisect import bisect_right
from pathlib import Path
from typing import Any, Literal, cast

from skilleval import evidence
from skilleval.errors import SkillEvalError
from skilleval.grading import _read_regular

LIMIT = 256


def _identity(item: dict[str, Any]) -> dict[str, Any]:
    identifier = item.get("id")
    encrypted = item.get("encrypted_content")
    raw = encrypted.encode("utf-8") if isinstance(encrypted, str) else b""
    return {
        "id": identifier if isinstance(identifier, str) and len(identifier) <= 256 else None,
        "encrypted_bytes": len(raw),
        "encrypted_sha256": hashlib.sha256(raw).hexdigest() if raw else None,
    }


def request_observation(body: dict[str, Any]) -> dict[str, Any]:
    items = body.get("input")
    web: list[dict[str, Any]] = []
    outputs: list[int] = []
    web_count = output_count = 0
    for index, item in enumerate(items if isinstance(items, list) else []):
        if not isinstance(item, dict):
            continue
        if item.get("type") == "web_search_call":
            web_count += 1
            if len(web) < LIMIT:
                web.append({"item_index": index, **_identity(item)})
        elif item.get("type") in {"function_call_output", "custom_tool_call_output"}:
            output_count += 1
            if len(outputs) < LIMIT:
                outputs.append(index)
    return {
        "web_items": web,
        "web_items_omitted": web_count - len(web),
        "local_output_indexes": outputs,
        "local_outputs_omitted": output_count - len(outputs),
    }


def compare_replay(rollout: bytes, requests: list[dict[str, Any]]) -> dict[str, Any]:
    returned: list[dict[str, Any]] = []
    parse_errors = omitted = 0
    for line_number, line in enumerate(rollout.splitlines(), 1):
        try:
            record = json.loads(line)
            item = record.get("payload") if isinstance(record, dict) else None
            if (
                not isinstance(record, dict)
                or record.get("type") != "response_item"
                or not isinstance(item, dict)
                or item.get("type") != "web_search_call"
                or item.get("status") != "completed"
            ):
                continue
            if len(returned) < LIMIT:
                returned.append({"rollout_line": line_number, **_identity(item)})
            else:
                omitted += 1
        except (ValueError, UnicodeError, RecursionError):
            parse_errors += 1
    by_identity = {
        (item["id"], item["encrypted_bytes"], item["encrypted_sha256"]): item
        for item in returned
        if item["id"] and item["encrypted_bytes"] and item["encrypted_sha256"]
    }
    matches: list[dict[str, Any]] = []
    match_count = 0
    for request in requests:
        observed = request.get("web_replay", {})
        outputs = sorted(
            index for index in observed.get("local_output_indexes", []) if type(index) is int
        )
        for item in observed.get("web_items", []):
            index = item.get("item_index")
            if type(index) is not int or index < 0:
                continue
            output = bisect_right(outputs, index)
            identity = (item.get("id"), item.get("encrypted_bytes"), item.get("encrypted_sha256"))
            original = by_identity.get(identity)
            if original is None or output == len(outputs):
                continue
            match_count += 1
            if len(matches) < LIMIT:
                matches.append(
                    {
                        **original,
                        "request_index": request.get("index"),
                        "web_item_index": index,
                        "local_output_index": outputs[output],
                    }
                )
    return {
        "schema_version": 1,
        "opaque_context_preserved": bool(matches) and parse_errors == 0,
        "returned_web_items": returned,
        "returned_web_items_omitted": omitted,
        "rollout_parse_errors": parse_errors,
        "matches": matches,
        "matches_omitted": match_count - len(matches),
        "request_observations": len(requests),
        "basis": "Same nonempty encrypted web item identity in native response and broker input "
        "before a later local tool output; opaque context preservation, not source truth.",
    }


def _read_run(run: Path) -> tuple[dict[str, Any], dict[str, Any], bytes, dict[str, bytes]]:
    from skilleval.judge import _run_files
    from skilleval.runner import _member

    original = json.loads(_read_regular(run / "native-run.json", 4 * 1024 * 1024))
    mode = original.get("mode")
    if mode not in {"review", "repair", "judge"}:
        raise SkillEvalError("invalid replay observation native mode")
    receipt, retained, artifacts = _run_files(
        run, mode=cast(Literal["review", "repair", "judge"], mode)
    )
    audit = (
        json.loads(retained["native-audit.json"]) if "native-audit.json" in retained else receipt
    )
    metadata = audit.get("native_rollouts", {})
    if receipt.get("native_rollouts") != metadata:
        raise SkillEvalError("native rollout metadata differs from retained audit")
    primary = [
        entry
        for entry in metadata.get("files", [])
        if entry.get("coverage", {}).get("status") == "retained"
    ]
    if metadata.get("status") != "retained" or len(primary) != 1:
        raise SkillEvalError("web replay observation requires a retained primary native rollout")
    path = primary[0]["path"]
    manifest = json.loads(retained["artifacts.json"])
    entry = next((item for item in manifest["entries"] if item["path"] == path), None)
    if (
        not path.startswith("codex-home/sessions/")
        or not path.endswith(".jsonl")
        or entry is None
        or any(primary[0].get(key) != value for key, value in entry.items())
    ):
        raise SkillEvalError("native replay rollout differs from validated artifact manifest")
    raw = _member(run / "artifacts.tar", path, evidence.MAX_FILE_BYTES)
    return receipt, audit, raw, artifacts


def _search_capacity_retry(row: dict[str, Any]) -> bool:
    return (
        row.get("event") == "rejected"
        and row.get("code") == "concurrency_limit"
        and row.get("status") == 503
    )


def _forwarding_complete(
    receipt: dict[str, Any], audit: dict[str, Any], *, allow_search_capacity_retry: bool = False
) -> bool:
    requests = audit.get("request_observations", [])
    ledger = audit.get("broker_receipts", [])
    forwarded = [row for row in ledger if row.get("event") == "request"]
    complete = (
        receipt.get("status") == "completed"
        and audit.get("broker_clean") is True
        and not audit.get("protocol_rejections")
        and not audit.get("request_budget", {}).get("observation_failure")
        and bool(forwarded)
        and len(forwarded) == len(requests)
        and not any(row.get("context_error") for row in requests)
        and all(
            row.get("outcome") == "complete" and row.get("upstream_status") == 200
            for row in forwarded
        )
        and not any(
            (
                row.get("event")
                in {"rejected", "request_observation_failed", "request_observation_limit"}
                or row.get("outcome") == "refused"
            )
            and not (allow_search_capacity_retry and _search_capacity_retry(row))
            for row in ledger
        )
    )
    return complete


def inspect_opaque_run(run: Path) -> dict[str, Any]:
    receipt, audit, raw, _ = _read_run(run)
    result = compare_replay(raw, audit.get("request_observations", []))
    result["matching_replay_observed"] = result["opaque_context_preserved"]
    result["completed_forwarding_observed"] = _forwarding_complete(receipt, audit)
    result["opaque_context_preserved"] = (
        result["matching_replay_observed"] and result["completed_forwarding_observed"]
    )
    result["basis"] = (
        "Legacy opaque item replay diagnostic; does not establish source-text continuity."
    )
    return result


def _text_identity(text: str) -> dict[str, Any]:
    raw = text.encode("utf-8")
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def _text_fragments(value: Any, depth: int = 0) -> list[str]:
    if depth > 6:
        return []
    result: list[str] = []
    if isinstance(value, str):
        result.append(value)
        candidates = list(dict.fromkeys([value, *value.splitlines()[:LIMIT]]))
        for candidate in candidates:
            try:
                decoded = json.loads(candidate)
            except (ValueError, UnicodeError, RecursionError):
                continue
            if decoded != value:
                result.extend(_text_fragments(decoded, depth + 1))
    elif isinstance(value, dict):
        for nested in list(value.values())[:LIMIT]:
            result.extend(_text_fragments(nested, depth + 1))
    elif isinstance(value, list):
        for nested in value[:LIMIT]:
            result.extend(_text_fragments(nested, depth + 1))
    return list(dict.fromkeys(result))[:LIMIT]


def _tool_fragments(items: list[Any]) -> list[tuple[dict[str, Any], str]]:
    result: list[tuple[dict[str, Any], str]] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict) or item.get("type") not in {
            "function_call_output",
            "custom_tool_call_output",
        }:
            continue
        call_id = item.get("call_id")
        for text in _text_fragments(item.get("output")):
            identity = _text_identity(text)
            result.append(
                (
                    {
                        "item_index": index,
                        "call_id": call_id
                        if isinstance(call_id, str) and len(call_id) <= 256
                        else None,
                        "fragment_bytes": identity["bytes"],
                        "fragment_sha256": identity["sha256"],
                    },
                    text,
                )
            )
            if len(result) >= LIMIT:
                return result
    return result


def source_request_observation(
    body: dict[str, Any], sources: list[tuple[str, int]]
) -> dict[str, Any]:
    items = body.get("input")
    fragments = _tool_fragments(items if isinstance(items, list) else [])
    matches = []
    for metadata, text in fragments:
        for output, request_id in sources:
            if not output.strip():
                continue
            representations = [
                (output, "literal"),
                (json.dumps(output, ensure_ascii=False)[1:-1], "json-string"),
                (json.dumps(output, ensure_ascii=True)[1:-1], "json-string"),
            ]
            located = next(
                (
                    (text.find(value), value, encoding)
                    for value, encoding in representations
                    if text.find(value) >= 0
                ),
                None,
            )
            if located is None:
                continue
            offset, encoded, encoding = located
            identity = _text_identity(output)
            matches.append(
                {
                    **metadata,
                    "search_request_id": request_id,
                    "output_bytes": identity["bytes"],
                    "output_sha256": identity["sha256"],
                    "source_start": offset,
                    "source_end": offset + len(encoded),
                    "source_encoding": encoding,
                }
            )
            if len(matches) >= LIMIT:
                break
        if len(matches) >= LIMIT:
            break
    return {
        "source_items": matches,
        "tool_outputs": [metadata for metadata, _ in fragments],
        "diagnostic_sample_limit": LIMIT,
        "source_items_omitted": None,
        "tool_outputs_omitted": None,
    }


def inspect_run(run: Path, *, local_marker: str | None = None) -> dict[str, Any]:
    receipt, audit, raw, artifacts = _read_run(run)
    ledger = [
        row
        for row in audit.get("broker_receipts", [])
        if row.get("event") == "search_request"
        and row.get("outcome") == "completed"
        and row.get("upstream_status") == 200
        and row.get("output_bytes", 0) > 0
    ]
    source_identities = {
        (row.get("request_id"), row.get("output_bytes"), row.get("output_sha256")) for row in ledger
    }
    native: dict[tuple[Any, ...], tuple[int, str]] = {}
    markers: set[tuple[Any, ...]] = set()
    for line, record_raw in enumerate(raw.splitlines(), 1):
        record = json.loads(record_raw)
        if record.get("type") != "response_item":
            continue
        for metadata, text in _tool_fragments([record.get("payload")]):
            key = (metadata["call_id"], metadata["fragment_bytes"], metadata["fragment_sha256"])
            native[key] = (line, text)
            if local_marker and local_marker in text.splitlines():
                markers.add(key)
    matches: list[dict[str, Any]] = []
    replayed_matches: list[dict[str, Any]] = []
    preserved: list[str] = []
    for request in audit.get("request_observations", []):
        observed = request.get("source_content", {})
        outputs = observed.get("tool_outputs", [])
        for source in observed.get("source_items", []):
            identity = (
                source.get("search_request_id"),
                source.get("output_bytes"),
                source.get("output_sha256"),
            )
            key = (
                source.get("call_id"),
                source.get("fragment_bytes"),
                source.get("fragment_sha256"),
            )
            returned = native.get(key)
            if identity not in source_identities or returned is None:
                continue
            line, text = returned
            start, end = source.get("source_start"), source.get("source_end")
            if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(text):
                continue
            original = text[start:end]
            if source.get("source_encoding", "literal") == "json-string":
                try:
                    original = json.loads('"' + original + '"')
                except (ValueError, UnicodeError, RecursionError):
                    continue
            elif source.get("source_encoding", "literal") != "literal":
                continue
            if not original.strip():
                continue
            expected = _text_identity(original)
            if (expected["bytes"], expected["sha256"]) != identity[1:]:
                continue
            replayed_matches.append(
                {**source, "request_index": request.get("index"), "rollout_line": line}
            )
            later = [
                item
                for item in outputs
                if item.get("item_index", -1) > source["item_index"]
                and (
                    not local_marker
                    or (
                        item.get("call_id"),
                        item.get("fragment_bytes"),
                        item.get("fragment_sha256"),
                    )
                    in markers
                )
            ]
            if not later:
                continue
            preserved.append(original)
            matches.append(
                {
                    **source,
                    "request_index": request.get("index"),
                    "rollout_line": line,
                    "local_output_index": later[0]["item_index"],
                }
            )
    report = artifacts.get("task/report.md", b"").decode("utf-8", errors="replace")
    quotes = [
        line.removeprefix(">").strip() for line in report.splitlines() if line.startswith(">")
    ]
    quote_matches = [
        quote
        for quote in quotes
        if len(quote) >= 40
        and any(" ".join(quote.split()) in " ".join(source.split()) for source in preserved)
    ]
    complete = _forwarding_complete(receipt, audit, allow_search_capacity_retry=True)
    capacity_retries = sum(_search_capacity_retry(row) for row in audit.get("broker_receipts", []))
    return {
        "schema_version": 2,
        "source_content_replayed": bool(replayed_matches) and complete,
        "source_content_preserved": bool(matches) and complete,
        "report_source_excerpt_matched": bool(quote_matches) and complete,
        "matches": matches[:LIMIT],
        "replayed_matches": replayed_matches[:LIMIT],
        "report_excerpt_identities": [_text_identity(q) for q in quote_matches],
        "completed_forwarding_observed": complete,
        "search_capacity_retries_observed": capacity_retries,
        "tolerated_search_capacity_retries": capacity_retries if complete else 0,
        "forwarding_basis": (
            "No per-body ledger hash. Every observed inference body must correspond countwise "
            "to a completed HTTP-200 inference forward, with clean broker/receipt and no "
            "protocol, context or observation errors. Only concurrency_limit HTTP-503 "
            "rejections are tolerated under that equality: a rejected inference body would "
            "produce an unmatched inference observation. Other refusals remain disqualifying."
        ),
        "specific_local_marker_required": local_marker is not None,
        "successful_search_requests": len(ledger),
        "command_types": sorted({kind for row in ledger for kind in row.get("command_types", [])}),
        "basis": "Host-observed decoded search output matched to native tool-output text and "
        "an inference tool history containing a later tool output (the specified local marker "
        "when required). Source excerpts "
        "demonstrate text continuity, not factual truth or agent comprehension.",
    }
