"""Content-free identities for hosted-web context crossing a local tool boundary."""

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


def inspect_run(run: Path) -> dict[str, Any]:
    from skilleval.judge import _run_files
    from skilleval.runner import _member

    original = json.loads(_read_regular(run / "native-run.json", 4 * 1024 * 1024))
    mode = original.get("mode")
    if mode not in {"review", "repair", "judge"}:
        raise SkillEvalError("invalid replay observation native mode")
    receipt, retained, _ = _run_files(run, mode=cast(Literal["review", "repair", "judge"], mode))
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
    requests = audit.get("request_observations", [])
    result = compare_replay(raw, requests)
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
            row.get("event")
            in {"rejected", "request_observation_failed", "request_observation_limit"}
            or row.get("outcome") == "refused"
            for row in ledger
        )
    )
    result["matching_replay_observed"] = result["opaque_context_preserved"]
    result["completed_forwarding_observed"] = complete
    result["opaque_context_preserved"] = result["matching_replay_observed"] and complete
    result["forwarding_basis"] = (
        "Broker ledger has no per-body hash: require one completed HTTP-200 request per observed "
        "body, clean broker/receipt, and no protocol rejection or observation error."
    )
    return result
