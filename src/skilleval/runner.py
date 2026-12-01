"""Opt-in native Codex tasks in fresh network-off smolVMs.

The source input is a pinned, source-only ``evidence.snapshot``. This route
executes imported bytes only inside the VM and cannot grant scored admission.
Guest files are untrusted evidence, retained as a bounded archive and never
extracted on the host. Ordinary checks never call this entry point.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import stat
import sys
import tarfile
import threading
import time
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path, PurePosixPath
from typing import Any, Literal

from skilleval import (
    app_server,
    context_guard,
    evidence,
    guest_runner,
    native_process,
    solver_boundary,
)
from skilleval._vendor import openbench_gateway as vendor
from skilleval.accounting import normalize_codex_usage
from skilleval.budgets import MIN_GATEWAY_HEADROOM_SECONDS, TASK_TIMEOUT_SECONDS, native_deadline
from skilleval.errors import SkillEvalError
from skilleval.gateway import (
    EFFORT,
    MAX_REQUEST_OBSERVATIONS,
    MODEL,
    GatewayLimits,
    HostAuth,
    RequestObservationLimitError,
    TestTransport,
    broker_scope,
    codex_provider_config,
    load_chatgpt_auth,
    native_limits,
)
from skilleval.gateway import (
    validate_body as validate_inference_body,
)
from skilleval.harnesses.codex import codex_version_identity, parse_codex_jsonl
from skilleval.identity import file_digest
from skilleval.lifecycle import (
    Lifecycle,
    LifecycleInterruptedError,
    interrupt_scope,
    successful,
)
from skilleval.qualification import _invoke
from skilleval.task_transfer import _PREPARE_TASK_PROGRAM as _PREPARE_TASK_PROGRAM
from skilleval.task_transfer import GUEST_ROOT as GUEST_ROOT
from skilleval.task_transfer import GUEST_TOOLING as GUEST_TOOLING
from skilleval.task_transfer import GUEST_WORK as GUEST_WORK
from skilleval.task_transfer import NATIVE_PAX_PATH_BYTES as NATIVE_PAX_PATH_BYTES
from skilleval.task_transfer import _snapshot_files as _snapshot_files
from skilleval.task_transfer import _tar as _tar
from skilleval.task_transfer import preparation_argv as preparation_argv

CATALOG_SHA256 = "943ca7fe1d19ed019054158303f0dbbd80b3bef43b3aa425a71aa7cb3fb52c2b"
DEFAULT_LIMITS = native_limits(TASK_TIMEOUT_SECONDS)
MAX_ARTIFACT_BYTES = 256 * 1024 * 1024
MAX_ARTIFACT_FILES = 10_000
MAX_NATIVE_AUDIT_BYTES = evidence.MAX_FILE_BYTES

_VERSION_PROGRAM = """
import pathlib,subprocess,sys,tempfile
with tempfile.TemporaryDirectory(prefix='skilleval-version-') as home:
    result=subprocess.run(['codex','--version'],capture_output=True,timeout=15,cwd='/',
        env={'PATH':'/usr/local/bin:/usr/bin:/bin','HOME':home,'CODEX_HOME':home+'/codex-home',
             'LANG':'C.UTF-8'})
    sys.stdout.buffer.write(result.stdout)
    sys.stderr.buffer.write(result.stderr)
    sys.exit(result.returncode)
"""


def protocol_shape(raw: bytes) -> dict[str, Any]:
    """Bounded field/type diagnostics; never retain prompt or history values."""
    fields = {
        "type",
        "role",
        "content",
        "summary",
        "encrypted_content",
        "id",
        "status",
        "name",
        "namespace",
        "call_id",
        "arguments",
        "input",
        "output",
        "text",
        "annotations",
        "logprobs",
    }

    def shape(value: Any, depth: int = 0) -> Any:
        if depth > 3:
            return type(value).__name__
        if isinstance(value, dict):
            return {
                "fields": {
                    key: shape(item, depth + 1) for key, item in value.items() if key in fields
                },
                "unknown_field_count": sum(key not in fields for key in value),
            }
        if isinstance(value, list):
            return {
                "length": len(value),
                "items": [shape(item, depth + 1) for item in value[:8]],
                "items_omitted": max(0, len(value) - 8),
            }
        return type(value).__name__

    try:
        value = json.loads(raw)
        result = shape(value.get("input", []) if isinstance(value, dict) else value)
        diagnostics = {
            "shape": result,
            "shape_limits": {"max_depth": 3, "list_items": 8},
            "request_structure": _request_structure(value),
        }
        if len(_json(diagnostics)) > 16_384:
            diagnostics["shape"] = "limit-exceeded"
        return diagnostics
    except (ValueError, RecursionError):
        return {"shape": "invalid-json"}


def _request_structure(value: Any) -> dict[str, Any]:
    """Count all top-level input kinds; only fixed field names and enum values escape."""
    result: dict[str, Any] = {"schema_version": 1, "root_type": type(value).__name__}
    if not isinstance(value, dict):
        return result
    fields = {
        "model",
        "instructions",
        "input",
        "tools",
        "tool_choice",
        "parallel_tool_calls",
        "reasoning",
        "text",
        "store",
        "stream",
        "include",
        "prompt_cache_key",
        "max_output_tokens",
        "service_tier",
        "metadata",
        "previous_response_id",
    }
    result["fields"] = {key: type(item).__name__ for key, item in value.items() if key in fields}
    result["unknown_root_field_count"] = sum(key not in fields for key in value)
    if "input" not in value:
        result["input"] = {"type": "missing"}
        return result
    items = value["input"]
    summary: dict[str, Any] = {"type": type(items).__name__}
    result["input"] = summary
    if not isinstance(items, list):
        return result
    kinds = {
        "message",
        "reasoning",
        "function_call",
        "function_call_output",
        "custom_tool_call",
        "custom_tool_call_output",
        "item_reference",
        "compaction",
        "tool_search_call",
        "tool_search_output",
    }
    roles = {"system", "developer", "user", "assistant", "tool"}
    summary.update(item_count=len(items), non_object_count=0, kind_counts={}, role_counts={})
    for item in items:
        if not isinstance(item, dict):
            summary["non_object_count"] += 1
            continue
        for field, allowed, destination in (
            ("type", kinds, "kind_counts"),
            ("role", roles, "role_counts"),
        ):
            token = item.get(field)
            bucket = (
                "missing"
                if field not in item
                else token
                if isinstance(token, str) and token in allowed
                else "unknown"
            )
            counts = summary[destination]
            counts[bucket] = counts.get(bucket, 0) + 1
    return result


def _json(value: object) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def _content_identity(value: object) -> dict[str, Any]:
    content = value.encode() if isinstance(value, str) else _json(value)
    return {"bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}


def _scalar(value: Any) -> Any:
    if isinstance(value, str):
        return value[:256]
    if value is None or type(value) is bool:
        return value
    if type(value) is int and -(2**63) <= value < 2**63:
        return value
    return None


def _usage(value: Any) -> dict[str, int] | None:
    if not isinstance(value, dict):
        return None
    return {
        key: item
        for key, item in value.items()
        if key in {"input_tokens", "cached_input_tokens", "output_tokens", "total_tokens"}
        and type(item) is int
        and 0 <= item < 2**63
    }


def _execution_metadata(parsed: dict[str, Any]) -> dict[str, Any]:
    """Keep interpretation bounded; complete observations remain in events.jsonl."""
    result = {
        key: _scalar(parsed.get(key))
        for key in (
            "schema_version",
            "harness",
            "adapter",
            "execution_status",
            "task_quality",
            "skill_consultation",
            "thread_id",
        )
    }
    result["usage"] = _usage(parsed["usage"])
    for key in ("usage_observations", "item_outcomes", "errors", "parse_errors"):
        values = parsed[key]
        result[key + "_count"] = len(values)
        result[key + "_omitted"] = max(0, len(values) - 64)
        if key == "usage_observations":
            result[key] = [_usage(value) for value in values[:64]]
        elif key == "item_outcomes":
            result[key] = [
                {
                    field: _scalar(value.get(field))
                    for field in ("id", "type", "status", "exit_code")
                }
                for value in values[:64]
            ]
        elif key == "parse_errors":
            result[key] = [
                {"line": _scalar(value.get("line")), "error": _scalar(value.get("error"))}
                for value in values[:64]
            ]
        else:
            result[key] = [_content_identity(value) for value in values[:64]]
    return result


def _command_metadata(events: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    commands: list[dict[str, Any]] = []
    count = 0
    for index, event in enumerate(events):
        item = event.get("item")
        if (
            event.get("type") != "item.completed"
            or not isinstance(item, dict)
            or item.get("type") != "command_execution"
        ):
            continue
        count += 1
        if len(commands) >= 256:
            continue
        command, output = (
            _content_identity(item.get("command")),
            _content_identity(item.get("aggregated_output")),
        )
        commands.append(
            {
                "event_index": index,
                **{key: _scalar(item.get(key)) for key in ("id", "status", "exit_code")},
                "command_bytes": command["bytes"],
                "command_sha256": command["sha256"],
                "output_bytes": output["bytes"],
                "output_sha256": output["sha256"],
            }
        )
    return commands, count


def _step_metadata(value: dict[str, Any]) -> dict[str, Any]:
    return {
        **{
            key: _scalar(value.get(key))
            for key in (
                "label",
                "action",
                "returncode",
                "timed_out",
                "output_truncated",
                "pipe_drain_incomplete",
            )
            if key in value
        },
        **{
            key + "_identity": _content_identity(value[key])
            for key in ("argv", "stdout", "stderr", "error")
            if key in value
        },
    }


def _publish_receipt(output: Path, report: dict[str, Any]) -> None:
    """Retain full audit metadata separately from the bounded consumer receipt."""
    audit = _json(report)
    report["audit"] = {
        "path": "native-audit.json",
        "bytes": len(audit),
        "sha256": hashlib.sha256(audit).hexdigest(),
    }
    report["identity"] = {**_content_identity(report["identity"]), "audit_field": "identity"}
    copied = report["copied_input"]
    copied["file_count"] = len(copied.pop("files"))
    copied["inventory_audit_field"] = "copied_input.files"
    treatment = report.get("skill_treatment", {})
    if "files" in treatment:
        treatment["file_count"] = len(treatment.pop("files"))
        treatment["inventory_audit_field"] = "skill_treatment.files"
    changes = report.get("input_changes", {})
    for key in ("modified_or_removed", "created"):
        if key in changes:
            values = changes[key]
            changes[key + "_count"] = len(values)
            changes[key + "_omitted"] = max(0, len(values) - 64)
            changes[key] = values[:64]
    for key in ("steps", "cleanup"):
        report[key] = [_step_metadata(value) for value in report.get(key, [])[:64]]
    consultation = report.get("skill_consultation")
    if isinstance(consultation, dict) and "observations" in consultation:
        observations = consultation["observations"]
        consultation["observation_count"] = len(observations)
        consultation["observations_omitted"] = max(0, len(observations) - 64)
        consultation["observations"] = observations[:64]
    if len(_json(report)) > 4 * 1024 * 1024 and report.get("request_observations"):
        # WHY: Growing histories repeat bulky context and protocol metadata. Keep the
        # authoritative observations in the hash-bound audit and retain every
        # request's identity, reasoning and skill-exposure diagnostics inline.
        compact = []
        for index, observation in enumerate(report["request_observations"]):
            metadata = {
                key: observation[key]
                for key in ("context", "shape", "shape_limits", "request_structure")
                if key in observation
            }
            raw = _json(metadata)
            compact.append(
                {
                    **{key: value for key, value in observation.items() if key not in metadata},
                    "metadata_audit": {
                        "field": f"request_observations[{index}]",
                        "fields": list(metadata),
                        "bytes": len(raw),
                        "sha256": hashlib.sha256(raw).hexdigest(),
                    },
                }
            )
        report["request_observations"] = compact
        report["request_observations_compacted"] = True
    if len(audit) > MAX_NATIVE_AUDIT_BYTES or len(_json(report)) > 4 * 1024 * 1024:
        # WHY: Preserve oversized private evidence for the operator, but do not claim
        # a successful record that the append-only grader cannot retain.
        _exclusive(output / "native-audit-overflow.json", audit)
        overflow = {
            "path": "native-audit-overflow.json",
            "bytes": len(audit),
            "sha256": hashlib.sha256(audit).hexdigest(),
        }
        critical = (
            "schema_version",
            "kind",
            "mode",
            "investigation",
            "web_search",
            "effective_catalog_sha256",
            "catalog_adaptation",
            "web_search_profile",
            "scope",
            "admitted",
            "scored_admitted",
            "model",
            "effort",
            "harness",
            "execution_profile",
            "machine_name",
            "input_digest",
            "original_input",
            "original_input_unchanged",
            "copied_input",
            "prompt_sha256",
            "prompt",
            "final_text",
            "events",
            "artifacts",
            "cleanup_complete",
            "recovery",
        )
        kept = {key: report[key] for key in critical if key in report}
        report.clear()
        report.update(kept)
        report.update(
            {
                "status": "partial",
                "error": "native metadata recording limit exceeded",
                "audit_overflow": overflow,
            }
        )
        audit = _json({**report, "metadata_complete": False})
    report["audit"] = {
        "path": "native-audit.json",
        "bytes": len(audit),
        "sha256": hashlib.sha256(audit).hexdigest(),
    }
    _exclusive(output / "native-audit.json", audit)
    _exclusive(output / "native-run.json", _json(report))


def _exclusive(path: Path, content: bytes) -> None:
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "wb") as target:
        target.write(content)
        target.flush()
        os.fsync(target.fileno())


def snapshot_digest(bundle: Path) -> str:
    """Return the manifest digest of an existing generic source-only snapshot."""
    manifest = evidence.verify(bundle)
    if manifest["kind"] != "snapshot":
        raise SkillEvalError("native input must be a source-only generic snapshot")
    with evidence._directory(bundle) as root:
        raw, _ = evidence._read_file(root, "manifest.json", evidence.MAX_MANIFEST_BYTES)
    return hashlib.sha256(raw).hexdigest()


def _native_pax_path(payload: bytes) -> str:
    """Accept one complete local path record before tarfile can expand it."""
    separator = payload.find(b" ")
    if (
        separator < 1
        or not re.fullmatch(rb"[1-9][0-9]*", payload[:separator])
        or int(payload[:separator]) != len(payload)
        or not payload.endswith(b"\n")
    ):
        raise SkillEvalError("invalid native artifact PAX path record")
    record = payload[separator + 1 : -1]
    if not record.startswith(b"path=") or b"\n" in record or b"\0" in record:
        raise SkillEvalError("unsupported native artifact PAX field")
    try:
        path = record[5:].decode("utf-8")
    except UnicodeDecodeError:
        raise SkillEvalError("invalid native artifact PAX path encoding") from None
    if not path:
        raise SkillEvalError("empty native artifact PAX path")
    return path


def _native_tar_headers(source: Any, maximum: int, count: int) -> None:
    """Bound native path-only PAX framing; Docker-save parsing stays separate."""
    length = source.seek(0, os.SEEK_END)
    if length > maximum:
        raise SkillEvalError("native artifact archive exceeds maximum size")
    source.seek(0)
    headers = members = 0
    pending_path = False
    while header := source.read(512):
        if len(header) != 512:
            raise SkillEvalError("truncated native artifact tar header")
        if header == b"\0" * 512:
            if pending_path:
                raise SkillEvalError("dangling native artifact PAX extension")
            while tail := source.read(1024 * 1024):
                if tail.strip(b"\0"):
                    raise SkillEvalError("unexpected data after native artifact archive end")
            source.seek(0)
            return
        headers += 1
        encoded_size = header[124:136].strip(b"\0 ")
        kind = header[156:157]
        if (
            headers > 2 * count
            or kind not in (b"0", b"\0", b"x")
            or not re.fullmatch(rb"[0-7]+", encoded_size)
        ):
            raise SkillEvalError("unsupported native artifact tar header or extension")
        size = int(encoded_size, 8)
        next_header = source.tell() + ((size + 511) // 512) * 512
        if size > maximum or next_header > length:
            raise SkillEvalError("native artifact member exceeds archive bounds")
        if kind == b"x":
            if pending_path or not 1 <= size <= NATIVE_PAX_PATH_BYTES:
                raise SkillEvalError("unsupported native artifact PAX extension")
            _native_pax_path(source.read(size))
            pending_path = True
        else:
            members += 1
            if members > count:
                raise SkillEvalError("native artifact header inventory limit exceeded")
            pending_path = False
        source.seek(next_header)
    raise SkillEvalError("native artifact archive has no end marker")


def validate_artifacts(archive: Path, maximum: int, count: int) -> dict[str, Any]:
    """Validate all archive members before any consumer reads their content.

    Only bounded local PAX path extensions are accepted. Links, sparse/other
    extensions, aliases and noncanonical names are refused.
    Even rejected raw archives remain private evidence; nothing is extracted.
    """
    if archive.is_symlink() or not archive.is_file() or archive.stat().st_size > maximum:
        raise SkillEvalError("native artifact archive exceeds its regular-file limit")
    entries = []
    seen: set[str] = set()
    total = 0
    try:
        descriptor = os.open(archive, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, "rb") as raw:
            if not stat.S_ISREG(os.fstat(raw.fileno()).st_mode):
                raise SkillEvalError("native artifact archive must be regular")
            _native_tar_headers(raw, maximum, count)
        with tarfile.open(archive, "r:") as source:
            for member in source:
                name = member.name
                parts = PurePosixPath(name).parts
                alias = name.casefold()
                if (
                    not member.isreg()
                    or set(member.pax_headers) - {"path"}
                    or (member.pax_headers and member.pax_headers.get("path") != name)
                    or member.sparse is not None
                    or not parts
                    or parts[0] not in {"task", "home", "codex-home", "evidence"}
                    or name != "/".join(parts)
                    or name.startswith("/")
                    or any(part in {"", ".", ".."} for part in parts)
                    or "\\" in name
                    or any(ord(char) < 32 for char in name)
                    or alias in seen
                    or member.mode & 0o7000
                    or member.size < 0
                ):
                    raise SkillEvalError("unsafe native artifact archive member")
                seen.add(alias)
                total += member.size
                if len(seen) > count or total > maximum:
                    raise SkillEvalError("native artifact inventory limit exceeded")
                stream = source.extractfile(member)
                if stream is None:
                    raise SkillEvalError("native artifact member unavailable")
                digest = hashlib.sha256()
                observed = 0
                while block := stream.read(1024 * 1024):
                    observed += len(block)
                    digest.update(block)
                if observed != member.size:
                    raise SkillEvalError("incomplete native artifact bytes")
                entries.append(
                    {
                        "path": name,
                        "size": observed,
                        "sha256": digest.hexdigest(),
                        "executable": bool(member.mode & 0o111),
                    }
                )
    except (OSError, ValueError, tarfile.TarError):
        raise SkillEvalError("invalid native artifact archive") from None
    manifest = {
        "schema_version": 1,
        "kind": "skilleval-native-artifacts",
        "sha256": file_digest(archive),
        "entries": entries,
    }
    if len(_json(manifest)) > evidence.MAX_MANIFEST_BYTES:
        raise SkillEvalError("native artifact manifest exceeds its file limit")
    return manifest


def _member(archive: Path, name: str, maximum: int) -> bytes:
    descriptor = os.open(archive, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as raw:
        if os.fstat(raw.fileno()).st_size > MAX_ARTIFACT_BYTES:
            raise SkillEvalError("native artifact archive exceeds maximum size")
        _native_tar_headers(raw, MAX_ARTIFACT_BYTES, MAX_ARTIFACT_FILES)
    with tarfile.open(archive, "r:") as source:
        info = source.getmember(name)
        if info.size > maximum:
            raise SkillEvalError("native evidence member size limit exceeded")
        stream = source.extractfile(info)
        if stream is None:
            raise SkillEvalError("native evidence member unavailable")
        return stream.read(maximum + 1)


def _rollout_coverage(raw: bytes, thread_id: str | None, turn_id: str | None) -> dict[str, Any]:
    """Describe retained native records, without interpreting encrypted bytes as text."""
    result: dict[str, Any] = {
        "records": 0,
        "parse_error_count": 0,
        "session_matches": 0,
        "session_metadata_records": 0,
        "turn_started": False,
        "turn_terminal": False,
        "response_items": 0,
        "reasoning_items": 0,
        "summary_characters": 0,
        "content_characters": 0,
        "encrypted_reasoning_items": 0,
        "tool_calls": 0,
        "tool_outputs": 0,
        "assistant_messages": 0,
    }
    for line in raw.splitlines():
        try:
            record = json.loads(line)
            if not isinstance(record, dict) or not isinstance(record.get("payload"), dict):
                raise ValueError
            payload = record["payload"]
            kind = record.get("type")
            if not isinstance(kind, str) or (
                kind in {"event_msg", "response_item"} and not isinstance(payload.get("type"), str)
            ):
                raise ValueError
            result["records"] += 1
            if kind == "session_meta":
                result["session_metadata_records"] += 1
                result["session_matches"] += int(
                    isinstance(thread_id, str) and payload.get("id") == thread_id
                )
            elif kind == "event_msg" and payload.get("turn_id") == turn_id and turn_id:
                if payload.get("type") == "task_started":
                    result["turn_started"] = True
                elif payload.get("type") in {"task_complete", "turn_aborted"}:
                    result["turn_terminal"] = True
            elif kind == "response_item":
                result["response_items"] += 1
                item_type = payload.get("type")
                if item_type == "reasoning":
                    result["reasoning_items"] += 1
                    for key in ("summary", "content"):
                        parts = payload.get(key)
                        if parts is None:
                            parts = []
                        if not isinstance(parts, list):
                            raise ValueError
                        for part in parts:
                            if not isinstance(part, dict) or not isinstance(part.get("text"), str):
                                raise ValueError
                            result[key + "_characters"] += len(part["text"])
                    if payload.get("encrypted_content"):
                        if not isinstance(payload["encrypted_content"], str):
                            raise ValueError
                        result["encrypted_reasoning_items"] += 1
                elif item_type in {"function_call", "custom_tool_call", "local_shell_call"}:
                    result["tool_calls"] += 1
                elif item_type in {"function_call_output", "custom_tool_call_output"}:
                    result["tool_outputs"] += 1
                elif (
                    item_type in {"message", "agent_message"} and payload.get("role") == "assistant"
                ):
                    result["assistant_messages"] += 1
        except (ValueError, UnicodeError, RecursionError):
            result["parse_error_count"] += 1
    if raw and not raw.endswith(b"\n"):
        result["parse_error_count"] += 1
    result["readable_summary_observed"] = result["summary_characters"] > 0
    result["readable_content_observed"] = result["content_characters"] > 0
    result["status"] = (
        "retained"
        if result["parse_error_count"] == 0
        and result["session_matches"] == 1
        and result["session_metadata_records"] == 1
        and result["turn_started"]
        and result["turn_terminal"]
        else "incomplete"
    )
    return result


def native_rollouts(
    archive: Path, manifest: dict[str, Any], protocol: dict[str, Any], maximum: int
) -> dict[str, Any]:
    """Inspect VM-local rollout JSONL inside a validated archive; never extract it.

    This reports capture coverage, not reasoning truth, task quality, or a trusted
    guest provenance claim. Legacy results need not carry this new policy field.
    """
    entries = [
        entry
        for entry in manifest["entries"]
        if (entry["path"].startswith("codex-home/sessions/") and entry["path"].endswith(".jsonl"))
    ]
    files: list[dict[str, Any]] = []
    retained = 0
    # WHY: One tar traversal: rescanning the full archive for every rollout would
    # multiply the byte budget by the (up to 10,000) member-count budget.
    wanted = {entry["path"]: entry for entry in entries}
    with tarfile.open(archive, "r:") as source:
        for info in source:
            entry = wanted.get(info.name)
            if entry is None:
                continue
            stream = source.extractfile(info)
            if stream is None or not info.isfile() or info.size > maximum:
                raise SkillEvalError("native rollout member unavailable or too large")
            raw = stream.read(maximum + 1)
            if len(raw) != entry["size"] or hashlib.sha256(raw).hexdigest() != entry["sha256"]:
                raise SkillEvalError("native rollout changed after artifact validation")
            coverage = _rollout_coverage(raw, protocol.get("thread_id"), protocol.get("turn_id"))
            primary = coverage["status"] == "retained"
            retained += primary
            if primary:
                files.insert(0, {**entry, "coverage": coverage})
                del files[64:]
            elif len(files) < 64:
                files.append({**entry, "coverage": coverage})
    status = "retained" if retained == 1 else "missing" if not entries else "incomplete"
    return {
        "schema_version": 1,
        "policy": app_server.CAPTURE_POLICY,
        "status": status,
        "archive": "artifacts.tar",
        "file_count": len(entries),
        "files": files,
        "files_omitted": len(entries) - len(files),
        "primary_thread_id": protocol.get("thread_id"),
        "primary_turn_id": protocol.get("turn_id"),
        "app_server": protocol.get("reasoning"),
        "basis": "guest-authored native JSONL; metadata/turn identity and capture coverage",
    }


def _copy_artifacts(session: Lifecycle, destination: Path, maximum: int) -> dict[str, Any]:
    # WHY: Bound writes made by the host copy client, before inspecting hostile bytes.
    # This trusted controller fragment never imports or executes guest artifacts.
    wrapper = (
        "import os,resource,sys; n=int(sys.argv[1]); "
        "resource.setrlimit(resource.RLIMIT_FSIZE,(n,n)); os.execv(sys.argv[2],sys.argv[2:])"
    )
    result = _invoke(
        [
            sys.executable,
            "-c",
            wrapper,
            str(maximum),
            session.ticket["identity"]["runtime"]["binary"],
            "machine",
            "cp",
            session.machine + ":" + GUEST_ROOT + "/artifacts.tar",
            str(destination),
        ],
        Path(session.ticket["runtime_state"]),
        session.ticket["env"],
        60,
    )
    session.ticket["steps"].append({"label": "collect_artifacts_bounded", **result})
    session.save()
    return result


def _required(result: dict[str, Any], label: str) -> None:
    if not successful(result) or result.get("output_truncated"):
        raise SkillEvalError(f"native runtime step failed: {label}")


def _read_native(archive: Path, maximum: int) -> tuple[dict[str, Any], bytes, bytes]:
    try:
        # WHY: This record includes complete preflight and post-start inventories.
        # Bound it by the artifact budget and the downstream full-audit ceiling,
        # rather than the old small process-status allowance.
        process = json.loads(
            _member(archive, "evidence/process.json", min(maximum, MAX_NATIVE_AUDIT_BYTES))
        )
        try:
            events = _member(archive, "evidence/events.jsonl", maximum)
        except KeyError:
            events = b""
        try:
            final = _member(archive, "evidence/final.txt", maximum)
        except KeyError:
            final = b""
        if not isinstance(process, dict):
            raise ValueError
        return process, events, final
    except (ValueError, KeyError, tarfile.TarError, UnicodeError):
        raise SkillEvalError("native task evidence is incomplete") from None


@interrupt_scope()
def run_native(
    input_bundle: Path,
    expected_digest: str,
    prompt: str,
    output: Path,
    *,
    runtime: Path,
    image: Path,
    image_sha256: str,
    catalog: Path | None = None,
    auth_file: Path | None = None,
    mode: Literal["review", "repair", "judge"] = "review",
    limits: GatewayLimits | None = None,
    native_timeout_seconds: int | None = None,
    max_artifact_bytes: int = 64 * 1024 * 1024,
    max_artifact_files: int = 10_000,
    skill_bundle: Path | None = None,
    skill_digest: str | None = None,
    investigation: bool | None = None,
    synthetic_transport: TestTransport | None = None,
    context_control: Literal["dirty-system"] | None = None,
    judge_profile: str = "codex-sol",
    claude_binary: Path | None = None,
    web_search: bool = False,
    model: str = MODEL,
    effort: str = EFFORT,
    catalog_sha256: str | None = None,
) -> dict[str, Any]:
    """Execute explicitly authorized development work; never creates admission.

    ``input_bundle`` must already exclude hidden labels and unrelated context.
    Prompt contents are retained privately. Neither auth bytes nor host settings
    are mounted/copied. Every call needs a fresh, non-nested output directory.
    A programmatic synthetic transport uses no credential and produces a distinct
    context-control receipt, which task/judgment consumers must reject.
    """
    from skilleval.judge_profiles import resolve_profile

    selected_judge = resolve_profile(judge_profile)
    if selected_judge.name == "claude-opus":
        if (
            mode != "judge"
            or type(investigation) is not bool
            or catalog is not None
            or auth_file is not None
            or limits is not None
            or skill_bundle is not None
            or skill_digest is not None
            or synthetic_transport is not None
            or context_control is not None
            or web_search
            or model != MODEL
            or effort != EFFORT
            or catalog_sha256 is not None
        ):
            raise SkillEvalError(
                "Claude supports judge mode with native subscription login; "
                "Codex catalog, auth, gateway limits, native web search and skill treatments "
                "do not apply"
            )
        from skilleval.claude_runner import run_claude_judge

        return run_claude_judge(
            input_bundle,
            expected_digest,
            prompt,
            output,
            runtime=runtime,
            image=image,
            image_sha256=image_sha256,
            claude_binary=claude_binary,
            investigation=investigation,
            native_timeout_seconds=native_timeout_seconds,
            max_artifact_bytes=max_artifact_bytes,
            max_artifact_files=max_artifact_files,
        )
    if catalog is None or claude_binary is not None:
        raise SkillEvalError("Codex requires its model catalog and no Claude binary")
    if mode == "judge" and (model, effort) != (selected_judge.model, selected_judge.effort):
        raise SkillEvalError("judge model and effort must match its prepared profile")
    selected_catalog_sha256 = catalog_sha256 if catalog_sha256 is not None else CATALOG_SHA256
    if not re.fullmatch(r"[0-9a-f]{64}", selected_catalog_sha256):
        raise SkillEvalError("invalid model catalog digest")
    from skilleval.model_selection import validate_selection

    if (model, effort, selected_catalog_sha256) != (MODEL, EFFORT, CATALOG_SHA256):
        validate_selection(catalog, model, effort)
    started = time.monotonic()
    native_timeout_seconds = native_deadline(mode, native_timeout_seconds)
    if limits is None:
        limits = native_limits(native_timeout_seconds)
    if (
        mode not in {"review", "repair", "judge"}
        or not isinstance(prompt, str)
        or not prompt.strip()
        or len(prompt.encode()) > 1024 * 1024
        or not re.fullmatch(r"[0-9a-f]{64}", expected_digest)
        or native_timeout_seconds + MIN_GATEWAY_HEADROOM_SECONDS > limits.lifetime_seconds
        or type(max_artifact_bytes) is not int
        or not 1024 * 1024 <= max_artifact_bytes <= MAX_ARTIFACT_BYTES
        or type(max_artifact_files) is not int
        or not 1 <= max_artifact_files <= MAX_ARTIFACT_FILES
        or (skill_bundle is None) != (skill_digest is None)
        or (mode == "judge" and type(investigation) is not bool)
        or (mode != "judge" and investigation is not None)
        or (mode == "judge" and skill_bundle is not None)
        or (synthetic_transport is not None and auth_file is not None)
        or (context_control is not None and synthetic_transport is None)
        or context_control not in {None, "dirty-system"}
        or type(web_search) is not bool
        or (web_search and mode == "judge" and investigation is not True)
    ):
        raise SkillEvalError("invalid native workload, deadline, or artifact limit")
    input_bundle, output = evidence._paths(input_bundle, output)
    manifest, files = _snapshot_files(input_bundle, expected_digest)
    from skilleval.treatments import check_task_baseline

    check_task_baseline(input_bundle)
    if file_digest(catalog) != selected_catalog_sha256:
        raise SkillEvalError("native model catalog differs from pinned source")
    if synthetic_transport is None:
        if auth_file is None:
            raise SkillEvalError("native inference requires an explicit auth file")
        auth = load_chatgpt_auth(auth_file, minimum_validity_seconds=limits.lifetime_seconds + 30)
    else:
        auth = HostAuth("synthetic-context-control", "synthetic", time.time() + 3600)
    session = Lifecycle.prepare(output, runtime, image, image_sha256)
    state = Path(session.ticket["runtime_state"])
    report: dict[str, Any] = {
        "schema_version": 1,
        "kind": "skilleval-native-run"
        if synthetic_transport is None
        else "skilleval-native-context-control",
        "inference_mode": "authenticated" if synthetic_transport is None else "synthetic",
        "investigation": investigation,
        "mode": mode,
        "status": "partial",
        "scope": "development-only" if synthetic_transport is None else "context-isolation-control",
        "admitted": False,
        "scored_admitted": False,
        "identity": session.ticket["identity"],
        "input_digest": expected_digest,
        "original_input": {"path": str(input_bundle), "sha256": expected_digest},
        "copied_input": {"sha256": expected_digest, "files": manifest["files"]},
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
        "model": model,
        "effort": effort,
        "capture_policy": app_server.CAPTURE_POLICY,
        "reasoning_summary_requested": "auto",
        "gateway_limits": asdict(limits),
        "native_timeout_seconds": native_timeout_seconds,
        "gateway_budget": {
            "status": "not-started",
            "setup_seconds": None,
            "remaining_seconds": None,
            "required_native_seconds": native_timeout_seconds + MIN_GATEWAY_HEADROOM_SECONDS,
        },
        "artifact_limits": {"bytes": max_artifact_bytes, "files": max_artifact_files},
        "image": session.ticket["image"],
        "machine_name": session.machine,
        "catalog_sha256": selected_catalog_sha256,
        "task_quality": "unassessed",
        "skill_consultation": "unknown",
        "usage": None,
        "artifact_provenance": "guest-authored, not trusted grading labels",
        "recovery": "recovery.json",
        "prompt": "prompt.txt",
    }
    broker = None
    if web_search:
        report["web_search"] = True
    request_records: list[dict[str, Any]] = []
    source_outputs: list[tuple[str, int]] = []
    source_output_bytes = 0
    observation_lock = threading.Lock()
    observation_failure: str | None = None
    protocol_rejections: list[dict[str, Any]] = []
    skill_detector: Callable[[bytes], dict[str, Any]] | None = None
    guest_skill_path: str | None = None
    parsed: dict[str, Any] = {"events": [], "parse_errors": []}
    timings: dict[str, Any] = {
        "schema_version": 1,
        "agent_seconds": None,
        "setup_seconds": None,
        "native_step_seconds": None,
        "collection_seconds": None,
        "cleanup_seconds": None,
        "total_seconds": None,
        "agent_basis": "guest monotonic native subprocess lifetime including termination",
        "host_basis": "host monotonic stages through VM cleanup; excludes receipt publication",
    }
    native_started: float | None = None
    collection_started: float | None = None

    def observe_search_response(text: str, request_id: int) -> None:
        nonlocal source_output_bytes
        with observation_lock:
            size = len(text.encode("utf-8"))
            if source_output_bytes + size > max_artifact_bytes:
                raise RequestObservationLimitError("source output observation limit exceeded")
            source_outputs.append((text, request_id))
            source_output_bytes += size

    def collect_request_observation(raw: bytes) -> None:
        record: dict[str, Any] = {
            "index": len(request_records) + 1,
            "input_sha256": hashlib.sha256(raw).hexdigest(),
            "input_bytes": len(raw),
            **protocol_shape(raw),
        }
        request_records.append(record)
        if synthetic_transport is not None:
            _exclusive(output / f"request-{record['index']}.json", raw)
        try:
            body = json.loads(raw)
            reasoning = body.get("reasoning", {}) if isinstance(body, dict) else {}
            record["reasoning_summary"] = (
                reasoning.get("summary", "omitted")
                if isinstance(reasoning, dict)
                and reasoning.get("summary", "omitted")
                in {"auto", "concise", "detailed", "none", "omitted"}
                else "invalid"
            )
            if web_search:
                from skilleval.web_replay import request_observation, source_request_observation

                record["web_replay"] = request_observation(body)
                record["source_content"] = source_request_observation(body, source_outputs)
            record["context"] = context_guard.request_context(raw)
            context_guard.check_request_context(
                record["context"],
                GUEST_WORK,
                GUEST_ROOT + "/codex-home",
                report.get("skill_treatment", {}).get("skill_name"),
            )
        except (ValueError, KeyError, TypeError, RecursionError) as error:
            record["context_error"] = type(error).__name__
            raise ValueError("native context observation refused") from None
        if skill_detector is not None:
            record.update(skill_detector(raw))
        try:
            validate_inference_body(
                raw,
                vendor.GatewayConfig(
                    model,
                    effort,
                    limits.max_requests,
                    limits.max_body_bytes,
                    limits.timeout_seconds,
                    limits.max_concurrent_requests,
                ),
            )
        except ValueError:
            if len(protocol_rejections) < 4:
                protocol_rejections.append(
                    {"request_index": record["index"], **protocol_shape(raw)}
                )

    def observe_request(raw: bytes) -> None:
        nonlocal observation_failure
        # WHY: Observation includes bodies the broker subsequently refuses, so its
        # capacity is separate from the admitted provider-request allowance.
        with observation_lock:
            if len(request_records) >= MAX_REQUEST_OBSERVATIONS:
                observation_failure = "request_observation_limit"
                raise RequestObservationLimitError("native request observation limit exceeded")
            try:
                collect_request_observation(raw)
            except Exception:
                observation_failure = "request_observation_failed"
                raise

    def require_auth_horizon(required_seconds: float) -> None:
        # WHY: Never refresh credentials or record their expiry: retained evidence must not
        # disclose credential lifetime.
        if (
            not math.isfinite(auth.expires_at)
            or auth.expires_at <= time.time() + required_seconds + 30
        ):
            raise SkillEvalError("ChatGPT authentication unavailable or expired")

    try:
        from skilleval.web_search import effective_catalog

        catalog_bytes = effective_catalog(catalog.read_bytes(), web_search=web_search, model=model)
        if web_search:
            report["effective_catalog_sha256"] = hashlib.sha256(catalog_bytes).hexdigest()
            report["catalog_adaptation"] = "none"
            report["web_search_profile"] = "native-standalone-web-v1"
        config = codex_provider_config(
            8765,
            Path(GUEST_ROOT) / "models.json",
            web_search=web_search,
            model=model,
            effort=effort,
        )
        settings: dict[str, Any] = {
            "native_timeout_seconds": native_timeout_seconds,
            "request_timeout_seconds": limits.timeout_seconds,
            "max_body_bytes": limits.max_body_bytes,
            "max_artifact_bytes": max_artifact_bytes,
            "max_artifact_files": max_artifact_files,
            "context_control": context_control,
            "web_search": web_search,
        }
        entries = [("task/" + name, data, executable) for name, data, executable in files]
        entries += [
            ("native/models.json", catalog_bytes, False),
            ("native/config.toml", config.encode(), False),
            ("native/prompt.txt", prompt.encode(), False),
            ("native/runner.py", Path(guest_runner.__file__).read_bytes(), False),
            ("native/native_process.py", Path(native_process.__file__).read_bytes(), False),
            ("native/app_server.py", Path(app_server.__file__).read_bytes(), False),
            ("native/context_guard.py", Path(context_guard.__file__).read_bytes(), False),
            ("native/solver_boundary.py", Path(solver_boundary.__file__).read_bytes(), False),
        ]
        if web_search:
            entries.extend(
                [
                    ("native/openbench_gateway.py", Path(vendor.__file__).read_bytes(), False),
                    (
                        "native/OPENBENCH_LICENSE",
                        Path(vendor.__file__).with_name("OPENBENCH_LICENSE").read_bytes(),
                        False,
                    ),
                ]
            )
        if skill_bundle is not None and skill_digest is not None:
            from skilleval.treatments import install_skill, request_observer

            skill_home = state / "skill-home"
            report["skill_treatment"] = install_skill(skill_bundle, skill_digest, skill_home)
            guest_skill_path = (
                GUEST_ROOT
                + "/codex-home/skills/"
                + report["skill_treatment"]["skill_name"]
                + "/SKILL.md"
            )
            skill_detector = request_observer(skill_bundle, skill_digest, guest_skill_path)
            with evidence._directory(skill_home) as root:
                entries += [
                    ("native/codex-home/" + name, data, executable)
                    for name, data, executable in evidence._walk(root)
                ]
        else:
            report["skill_treatment"] = {"arm": "absent", "skill_bundle": None}
        settings["expected_codex_home"] = sorted(
            [{"path": "config.toml", **context_guard.identity(config.encode())}]
            + [
                {"path": name.removeprefix("native/codex-home/"), **context_guard.identity(data)}
                for name, data, _ in entries
                if name.startswith("native/codex-home/")
            ],
            key=lambda row: row["path"],
        )
        entries.append(("native/settings.json", _json(settings), False))
        tooling = state / "tooling.tar"
        _tar(tooling, entries)
        report["tooling_sha256"] = file_digest(tooling)
        report["native_config"] = config
        report["native_config_sha256"] = hashlib.sha256(config.encode()).hexdigest()
        _exclusive(output / "prompt.txt", prompt.encode())
        evidence.verify(input_bundle, expected_digest)
        require_auth_horizon(limits.lifetime_seconds)
        # WHY: Start conservatively before broker startup. Its actual expiry is no
        # earlier; VM setup must not consume the reserved native execution time.
        broker_started = time.monotonic()
        with broker_scope(
            auth,
            Path(session.ticket["runtime_home"]) / "b",
            limits=limits,
            request_observer=observe_request,
            search_response_observer=observe_search_response if web_search else None,
            test_transport=synthetic_transport,
            web_search=web_search,
            model=model,
            effort=effort,
        ) as broker:
            session.ticket["config"].update(
                {
                    "observer_socket": str(broker.socket_path),
                    "guest_observer_socket": "/run/inference.sock",
                }
            )
            session.ticket["config_sha256"] = hashlib.sha256(
                json.dumps(session.ticket["config"], sort_keys=True).encode()
            ).hexdigest()
            session.save()
            report["vm_config"] = session.ticket["config"].copy()
            session.create()
            _required(
                session.guest(
                    "codex_version", ["python3", "-c", _VERSION_PROGRAM, "skilleval-version-probe"]
                ),
                "codex_version",
            )
            report["codex_identity"] = codex_version_identity(session.ticket["steps"][-1]["stdout"])
            _required(
                session.invoke(
                    "copy_tooling",
                    ["machine", "cp", str(tooling), session.machine + ":" + GUEST_TOOLING],
                    60,
                ),
                "copy_tooling",
            )
            _required(
                session.guest(
                    "prepare_task",
                    preparation_argv(Path(GUEST_TOOLING), Path(GUEST_WORK), Path(GUEST_ROOT)),
                    60,
                ),
                "prepare_task",
            )
            ready_at = time.monotonic()
            setup_seconds = ready_at - broker_started
            remaining_seconds = max(0.0, limits.lifetime_seconds - setup_seconds)
            required_seconds = native_timeout_seconds + MIN_GATEWAY_HEADROOM_SECONDS
            enough_time = remaining_seconds >= required_seconds
            report["gateway_budget"].update(
                {
                    "status": "ready" if enough_time else "insufficient-time",
                    "setup_seconds": setup_seconds,
                    "remaining_seconds": remaining_seconds,
                }
            )
            if not enough_time:
                raise SkillEvalError("native gateway lifetime exhausted during setup")
            require_auth_horizon(required_seconds)
            native_started = time.monotonic()
            timings["setup_seconds"] = native_started - started
            native = session.guest(
                "native_task",
                ["python3", GUEST_ROOT + "/runner.py", GUEST_ROOT, GUEST_WORK],
                native_timeout_seconds + 30,
            )
            collection_started = time.monotonic()
            timings["native_step_seconds"] = collection_started - native_started
            report["native_controller"] = native
            collection = session.guest(
                "collection_status", ["cat", GUEST_ROOT + "/collection.json"]
            )
            report["collection"] = collection
            _required(collection, "native collection status")
            collection_result = evidence._parse_json(collection["stdout"].encode())
            if not isinstance(collection_result, dict) or collection_result.get("status") not in {
                "complete",
                "failed",
                "limit-exceeded",
            }:
                raise SkillEvalError("invalid native collection status")
            report["collection_result"] = collection_result
            if collection_result["status"] != "complete":
                # WHY: A failed archive is private diagnostic evidence, never an
                # eligible artifact. A copy failure must not mask the cause.
                try:
                    _required(
                        _copy_artifacts(session, output / "artifacts.tar", max_artifact_bytes),
                        "retain failed native archive",
                    )
                    report["failed_artifact"] = {
                        "archive": "artifacts.tar",
                        "sha256": file_digest(output / "artifacts.tar"),
                        "validated": False,
                    }
                except (SkillEvalError, OSError) as copy_error:
                    report["failed_artifact_copy_error"] = type(copy_error).__name__
                error_type = str(collection_result.get("error_type", ""))[:128]
                error = str(collection_result.get("error", ""))[:1024]
                raise SkillEvalError(
                    f"native collection {collection_result['status']}: {error_type}: {error}"
                )
            _required(
                _copy_artifacts(session, output / "artifacts.tar", max_artifact_bytes),
                "collect_artifacts_bounded",
            )
            archive = output / "artifacts.tar"
            artifact_manifest = validate_artifacts(archive, max_artifact_bytes, max_artifact_files)
            _exclusive(output / "artifacts.json", _json(artifact_manifest))
            report["artifacts"] = {
                "archive": "artifacts.tar",
                "sha256": artifact_manifest["sha256"],
                "manifest": "artifacts.json",
                "manifest_sha256": file_digest(output / "artifacts.json"),
            }
            process, raw, final = _read_native(archive, max_artifact_bytes)
            report["context"] = {
                "preflight": process.get("context_preflight"),
                "skills_after": process.get("context_skills_after"),
                "error": process.get("context_error"),
            }
            agent_seconds = process.get("agent_elapsed_seconds")
            if (
                isinstance(agent_seconds, (int, float))
                and not isinstance(agent_seconds, bool)
                and 0 <= agent_seconds <= timings["native_step_seconds"] + 1
                and math.isfinite(agent_seconds)
            ):
                timings["agent_seconds"] = agent_seconds
            _exclusive(output / "events.jsonl", raw)
            _exclusive(output / "final.txt", final)
            report.update({"process": process, "final_text": "final.txt", "events": "events.jsonl"})
            parsed = parse_codex_jsonl(raw.decode("utf-8"))
            parsed["harness"] = "codex-app-server-jsonrpc-v2"
            parsed["adapter"] = "app-server-v2-to-canonical-v1"
            protocol = process.get("protocol", {})
            report["native_rollouts"] = native_rollouts(
                archive, artifact_manifest, protocol, max_artifact_bytes
            )
            if (
                protocol.get("complete") is not True
                or process.get("pipe_drain_incomplete")
                or process.get("output_limit_reached")
            ):
                parsed["parse_errors"].append(
                    {"line": None, "error": "app-server capture or protocol incomplete"}
                )
                parsed["execution_status"] = "unknown"
            for name in ("app-server-rpc.jsonl", "app-server-input.jsonl"):
                _exclusive(output / name, _member(archive, "evidence/" + name, max_artifact_bytes))
            report["native_rpc"] = "app-server-rpc.jsonl"
            report["native_rpc_input"] = "app-server-input.jsonl"
            report["execution"] = _execution_metadata(parsed)
            report["usage"] = _usage(parsed["usage"])
            if (
                skill_bundle is not None
                and skill_digest is not None
                and guest_skill_path is not None
            ):
                from skilleval.treatments import observe_consultation

                report["skill_consultation"] = observe_consultation(
                    parsed["events"], skill_bundle, skill_digest, guest_skill_path
                )
            report["commands"], report["command_count"] = _command_metadata(parsed["events"])
            report["commands_omitted"] = report["command_count"] - len(report["commands"])
            original = {entry["path"]: entry for entry in manifest["files"]}
            after = {
                entry["path"].removeprefix("task/"): entry
                for entry in artifact_manifest["entries"]
                if entry["path"].startswith("task/")
            }
            report["input_changes"] = {
                "basis": "guest-authored archive compared with pinned input",
                "modified_or_removed": sorted(
                    name
                    for name, entry in original.items()
                    if name not in after
                    or any(
                        entry[key] != after[name][key] for key in ("size", "sha256", "executable")
                    )
                ),
                "created": sorted(set(after) - set(original)),
            }
            report["status"] = "timed-out" if process.get("timed_out") else "failed"
            requests = [row for row in broker.receipts if row.get("event") == "request"]
            provider_complete = bool(requests) and all(
                row.get("outcome") == "complete" and row.get("upstream_status") == 200
                for row in requests
            )
            report["provider_complete"] = provider_complete
            # WHY: A native turn can recover from an interrupted provider stream.
            # Require host-observed success, while the full ledger independently
            # determines whether usage accounting is complete.
            provider_response_completed = any(
                row.get("outcome") == "complete" and row.get("upstream_status") == 200
                for row in requests
            )
            if (
                successful(native)
                and process.get("returncode") == 0
                and process.get("timed_out") is False
                and process.get("pipe_drain_incomplete") is False
                and process.get("output_limit_reached") is False
                and process.get("protocol", {}).get("complete") is True
                and process.get("protocol", {}).get("permissions_confirmed") is True
                and report["native_rollouts"]["status"] == "retained"
                and solver_boundary.valid_receipt(process.get("boundary"))
                and process["boundary"]["native_returncode"] == 0
                and parsed["execution_status"] == "completed"
                and not parsed["errors"]
                and not parsed["parse_errors"]
                and final.strip()
                and provider_response_completed
                and process.get("context_preflight", {}).get("status") == "passed"
                and process["context_preflight"].get("initial_codex_home")
                == settings["expected_codex_home"]
                and isinstance(process.get("context_skills_after"), list)
                and request_records
                and observation_failure is None
                and not any("context_error" in row for row in request_records)
            ):
                report["status"] = "completed"
            evidence.verify(input_bundle, expected_digest)
            report["original_input_unchanged"] = True
        report["broker_clean"] = broker.clean
    except (SkillEvalError, LifecycleInterruptedError, OSError, ValueError, KeyError) as error:
        report["error"] = str(error) if isinstance(error, SkillEvalError) else type(error).__name__
    finally:
        try:
            evidence.verify(input_bundle, expected_digest)
            report["original_input_unchanged"] = True
        except (SkillEvalError, OSError):
            report["original_input_unchanged"] = False
            report["error"] = "original pinned input changed during native execution"
        if broker is not None:
            report["broker_receipts"] = broker.receipts
            report["broker_clean"] = broker.clean
            report["request_count"] = sum(row.get("event") == "request" for row in broker.receipts)
            report["search_request_count"] = sum(
                row.get("event") == "search_request" for row in broker.receipts
            )
            report["request_budget"] = {
                "admitted_limit": limits.max_requests,
                "admitted": report["request_count"] + report["search_request_count"],
                "request_limit_rejections": sum(
                    row.get("event") == "rejected" and row.get("code") == "request_limit"
                    for row in broker.receipts
                ),
                "observation_limit": MAX_REQUEST_OBSERVATIONS,
                "observations": len(request_records),
                "observation_limit_rejections": sum(
                    row.get("event") == "rejected"
                    and row.get("code") == "request_observation_limit"
                    for row in broker.receipts
                ),
                "observation_failure": observation_failure,
            }
        report["request_observations"] = request_records
        report["protocol_rejections"] = protocol_rejections
        cleanup_started = time.monotonic()
        if collection_started is not None:
            timings["collection_seconds"] = cleanup_started - collection_started
        elif native_started is None:
            timings["setup_seconds"] = cleanup_started - started
        ticket = session.cleanup()
        timings["cleanup_seconds"] = time.monotonic() - cleanup_started
        timings["total_seconds"] = time.monotonic() - started
        report["timings"] = timings
        report["usage_accounting"] = normalize_codex_usage(
            parsed["events"],
            codex_identity=report.get("codex_identity", {}),
            model=model,
            provider_observations=[
                row for row in report.get("broker_receipts", []) if row.get("event") == "request"
            ],
            parse_errors=parsed["parse_errors"],
            surface="codex-app-server-jsonrpc-v2",
        )
        for key in (
            "cleanup_complete",
            "runtime_home_removed",
            "observed_absent",
            "observer_positive",
            "identity_changed",
            "cleanup",
        ):
            report[key] = ticket.get(key)
        report["steps"] = ticket["steps"]
        if (
            not ticket["cleanup_complete"]
            or report.get("broker_clean") is not True
            or report.get("error")
        ):
            report["status"] = "partial"
        _publish_receipt(output, report)
    return report
