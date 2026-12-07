"""Native host Codex execution with private, disposable context."""

from __future__ import annotations

import hashlib
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any

from skilleval import codex_host, evidence, runner
from skilleval.accounting import PriceSchedule, normalize_codex_usage
from skilleval.budgets import native_deadline
from skilleval.errors import SkillEvalError
from skilleval.execution_profiles import (
    CODEX_EFFORTS,
    CODEX_HOST,
    CODEX_HOST_SOLVER,
    ExecutionProfile,
)
from skilleval.harnesses.codex import parse_codex_jsonl
from skilleval.identity import file_digest
from skilleval.lifecycle import LifecycleInterruptedError, interrupt_scope
from skilleval.native_process import _execute_native
from skilleval.solver_environment import SolverEnvironment
from skilleval.solver_environment import install as install_environment
from skilleval.solver_environment import remove as remove_environment
from skilleval.task_transfer import _snapshot_files, _tar
from skilleval.treatments import (
    _read_tree,
    check_task_baseline,
    install_skill,
    observe_consultation,
)

host_identity = codex_host.host_identity
MAX_BYTES = 64 * 1024 * 1024
MAX_FILES = 10_000


def _effective_settings(
    summary: dict[str, Any],
    thread: str | None,
    work: Path,
    model: str,
    effort: str,
    profile: ExecutionProfile = CODEX_HOST,
    codex_home: Path | None = None,
    extra_reads: tuple[str, ...] = (),
) -> dict[str, Any]:
    contexts = (
        [row for row in summary.get("turn_contexts", []) if row.get("thread_id") == thread]
        if thread
        else []
    )
    metadata = [row for row in summary.get("session_metadata", []) if row.get("id") == thread]
    defaults = profile.host_defaults()
    reasons = []
    if not contexts or not metadata or summary.get("parse_errors"):
        return {"status": "unavailable", "reasons": ["matched native settings evidence incomplete"]}
    if any(row.get("model_provider") != "openai" for row in metadata):
        reasons.append("native provider differs from the OpenAI baseline")
    for row in contexts:
        settings = row["settings"]
        expected = {
            "cwd": str(work),
            "model": model,
            "effort": effort,
            "approval_policy": defaults.approval_policy,
            "approvals_reviewer": defaults.approvals_reviewer,
        }
        if any(settings.get(key) != value for key, value in expected.items()):
            reasons.append("native model, effort, directory or approval settings differ")
        permissions = settings.get("permission_profile", {})
        filesystem = permissions.get("file_system", {})
        entries = filesystem.get("entries", [])
        writes = [entry.get("path") for entry in entries if entry.get("access") == "write"]
        allowed = [
            {"type": "path", "path": str(work)},
            {"type": "special", "value": {"kind": "slash_tmp"}},
            {"type": "special", "value": {"kind": "tmpdir"}},
        ]
        if profile.host_isolation is not None:
            allowed = [allowed[0], allowed[2]]
        if (
            permissions.get("type") != "managed"
            or filesystem.get("type") != "restricted"
            or permissions.get("network")
            != ("enabled" if defaults.network_access else "restricted")
            or allowed[0] not in writes
            or any(value not in allowed for value in writes)
        ):
            reasons.append("native filesystem or network permissions differ from baseline")
        if profile.host_isolation is not None and not _reads_confined(
            entries, profile, codex_home, extra_reads
        ):
            reasons.append("native read permissions exceed the isolation allowlist")
    return {
        "status": "mismatch" if reasons else "matched",
        "reasons": sorted(set(reasons)),
        "thread_id": thread,
        "basis": "native session_meta and turn_context readback",
        "unobserved": ["service tier", "hosted search configuration", "provider billing"],
    }


def _reads_confined(
    entries: list[Any],
    profile: ExecutionProfile,
    codex_home: Path | None,
    extra_reads: tuple[str, ...] = (),
) -> bool:
    isolation = profile.host_isolation
    if isolation is None or codex_home is None:
        return False
    allowed = [
        {"type": "special", "value": {"kind": "minimal"}},
        *({"type": "path", "path": root} for root in (*isolation.read_roots, *extra_reads)),
        {"type": "path", "path": str(codex_home / "skills")},
    ]
    helper = str(codex_home / "tmp") + "/"
    denials = {
        entry["path"].get("path")
        for entry in entries
        if isinstance(entry, dict)
        and entry.get("access") == "deny"
        and isinstance(entry.get("path"), dict)
    }
    if any(path not in denials for path in isolation.denied):
        return False
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("access") != "read":
            continue
        path = entry.get("path")
        if path in allowed:
            continue
        if (
            isinstance(path, dict)
            and path.get("type") == "path"
            and isinstance(path.get("path"), str)
            and path["path"].startswith(helper)
            and ".." not in Path(path["path"]).parts
        ):
            continue
        return False
    return True


def _boundary(profile: ExecutionProfile) -> dict[str, str]:
    if profile.host_isolation is None:
        return {
            "artifact_provenance": "host-native research workspace and native client records",
            "authority": "native workspace-write with network and automatic approval review",
            "context_boundary": "fresh discovery context; not filesystem read isolation",
        }
    return {
        "artifact_provenance": "host-native solver workspace and native client records",
        "authority": "native workspace-write without network or approval escalation",
        "context_boundary": (
            "fresh discovery context; native sandbox reads limited to the workspace, "
            "toolchain roots, platform minimum and installed skill"
        ),
    }


def _collect(work: Path, context: Path, output: Path) -> dict[str, Any]:
    streams = codex_host.collect_rollouts(context / "codex-home")
    collection_error = None
    try:
        entries = [("task/" + name, data, mode) for name, data, mode in _read_tree(work)]
        reserved = (
            sum(len(raw) for raw in streams.values())
            + sum(
                (output / name).stat().st_size
                for name in ("events.jsonl", "final.txt", "stderr.log")
            )
            + 4096 * (len(entries) + len(streams) + 4)
            + 10240
        )
        if (
            len(entries) > MAX_FILES - len(streams) - 4
            or sum(len(data) for _, data, _ in entries) + reserved > MAX_BYTES
        ):
            raise SkillEvalError("task artifact limit exceeded")
    except SkillEvalError:
        entries = []
        collection_error = "native research task artifacts unreadable, unsafe or over limit"
    entries.extend(("codex-home/" + name, data, False) for name, data in streams.items())
    entries.append(
        ("evidence/filesystem-links.json", b"null" if collection_error else b"[]", False)
    )
    entries.extend(
        ("evidence/" + name, (output / name).read_bytes(), False)
        for name in ("events.jsonl", "final.txt", "stderr.log")
    )
    if (
        len(entries) > MAX_FILES
        or sum(len(data) for _, data, _ in entries) > MAX_BYTES - 1024 * 1024
    ):
        raise SkillEvalError("native research artifact limit exceeded")
    _tar(output / "artifacts.tar", entries)
    manifest = runner.validate_artifacts(output / "artifacts.tar", MAX_BYTES, MAX_FILES)
    runner._exclusive(output / "artifacts.json", runner._json(manifest))
    return {
        "collection_error": collection_error,
        "artifacts": {
            "archive": "artifacts.tar",
            "sha256": manifest["sha256"],
            "manifest": "artifacts.json",
            "manifest_sha256": file_digest(output / "artifacts.json"),
        },
        "native_rollouts": {
            "status": "retained" if streams else "unavailable",
            "files": [
                {
                    "path": "codex-home/" + name,
                    "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                }
                for name, raw in streams.items()
            ],
            **codex_host.summarize_rollouts(streams),
        },
    }


def run_host_research(input_bundle: Path, output: Path, **kwargs: Any) -> dict[str, Any]:
    """Run trusted research work through native Codex with ordinary host reads."""
    return run_host_task(input_bundle, output, profile=CODEX_HOST, **kwargs)


def run_host_solver(input_bundle: Path, output: Path, **kwargs: Any) -> dict[str, Any]:
    """Run an imported-code task through native Codex with read-restricted context."""
    return run_host_task(input_bundle, output, profile=CODEX_HOST_SOLVER, **kwargs)


def run_host_task(
    input_bundle: Path,
    output: Path,
    *,
    profile: ExecutionProfile,
    prompt: str,
    codex_binary: Path,
    model: str,
    effort: str = "high",
    auth_file: Path | None = None,
    arm: str = "absent",
    skill_bundle: Path | None = None,
    skill_digest: str | None = None,
    web_search: bool = True,
    native_timeout_seconds: int = 1800,
    price_schedule: PriceSchedule | None = None,
    expected_identity: dict[str, Any] | None = None,
    expected_digest: str | None = None,
    environment: SolverEnvironment | None = None,
) -> dict[str, Any]:
    """Run one native host Codex attempt under the selected profile's boundary."""
    if (
        not isinstance(prompt, str)
        or not prompt.strip()
        or len(prompt.encode()) > 1024 * 1024
        or not isinstance(model, str)
        or not model.strip()
        or model != model.strip()
        or effort not in CODEX_EFFORTS
        or type(web_search) is not bool
        or arm not in {"absent", "available"}
        or (skill_bundle is None) != (skill_digest is None)
        or (arm == "available") != (skill_bundle is not None)
        or (price_schedule is not None and price_schedule.model != model)
        or (profile.host_isolation is not None and web_search)
        or profile.runner != "codex-host"
    ):
        raise SkillEvalError("invalid native host invocation")
    deadline = native_deadline("repair", native_timeout_seconds)
    input_bundle, output = evidence._paths(input_bundle, output)
    digest = expected_digest or file_digest(input_bundle / "manifest.json")
    manifest, files = _snapshot_files(input_bundle, digest)
    check_task_baseline(input_bundle)
    identity = host_identity(codex_binary, profile)
    if expected_identity is not None and identity != expected_identity:
        raise SkillEvalError("native research host identity changed after study preparation")
    binary = Path(identity["codex_binary"])
    auth = (auth_file if auth_file is not None else Path.home() / ".codex" / "auth.json").absolute()
    started = time.monotonic()
    output.mkdir(mode=0o700)
    context: Path | None = None
    installed: tuple[str, ...] = ()
    parsed = parse_codex_jsonl("")
    timings: dict[str, Any] = {
        "schema_version": 1,
        "agent_seconds": None,
        "setup_seconds": None,
        "collection_seconds": None,
        "cleanup_seconds": None,
        "total_seconds": None,
        "agent_basis": "host monotonic native Codex subprocess lifetime including termination",
        "host_basis": "host monotonic setup, collection and cleanup; excludes receipt publication",
    }
    report: dict[str, Any] = {
        "schema_version": 1,
        "kind": "skilleval-native-run",
        "mode": "repair",
        "execution_profile": profile.name,
        "harness": "codex",
        "status": "partial",
        "scope": "development-only",
        "admitted": False,
        "scored_admitted": False,
        "identity": identity,
        "host_identity": identity,
        "codex_identity": identity["native_version"],
        "model": model,
        "effort": effort,
        "web_search": web_search,
        "native_timeout_seconds": deadline,
        "input_digest": digest,
        "original_input": {"path": str(input_bundle), "sha256": digest},
        "copied_input": {"sha256": digest, "files": manifest["files"]},
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
        "prompt": "prompt.txt",
        "task_quality": "unassessed",
        "skill_treatment": {"arm": arm, "skill_bundle": None},
        "skill_consultation": "unknown",
        "provider_requests": "unknown",
        "provider_reconciliation": "unavailable-native-subscription",
        "usage": None,
        "capture_policy": "codex-exec-native-host-v1",
        "solver_environment": environment.receipt() if environment else None,
        **_boundary(profile),
        "cleanup_complete": False,
    }
    runner._exclusive(output / "prompt.txt", prompt.encode())
    try:
        with interrupt_scope():
            context = Path(tempfile.mkdtemp(prefix="agent-work-")).resolve()
            report["host_context_path"] = str(context)
            work = context / "work"
            work.mkdir(mode=0o700)
            for name, data, executable in files:
                target = work / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                target.chmod(0o700 if executable else 0o600)
            if environment is not None:
                installed = install_environment(environment, work)
            if skill_bundle is not None and skill_digest is not None:
                report["skill_treatment"] = {
                    "arm": arm,
                    **install_skill(skill_bundle, skill_digest, context / "codex-home"),
                }
            argv, launch_variables = codex_host.launch_context(
                binary,
                work,
                context / "home",
                context / "codex-home",
                auth,
                output / "final.txt",
                model=model,
                effort=effort,
                web_search=web_search,
                profile=profile,
                environment=environment,
            )
            runner._exclusive(
                output / "launch.json",
                runner._json({"argv": argv, "environment": launch_variables}),
            )
            runner._exclusive(
                output / "config.toml", (context / "codex-home/config.toml").read_bytes()
            )
            report["host_launch"] = {
                name: {"sha256": file_digest(output / name)}
                for name in ("launch.json", "config.toml")
            }
            timings["setup_seconds"] = time.monotonic() - started
            process = _execute_native(
                argv,
                launch_variables,
                output / "prompt.txt",
                work,
                output,
                deadline,
                stream_limit_bytes=evidence.MAX_FILE_BYTES,
            )
            report["process"] = process
            timings["agent_seconds"] = process["agent_elapsed_seconds"]
            report["status"] = "timed-out" if process["timed_out"] else "failed"
    except (SkillEvalError, LifecycleInterruptedError, OSError, ValueError) as error:
        report["error"] = str(error) if isinstance(error, SkillEvalError) else type(error).__name__
    finally:
        collection_started = time.monotonic()
        try:
            for name in ("events.jsonl", "final.txt", "stderr.log"):
                if not (output / name).exists():
                    runner._exclusive(output / name, b"")
            report.update(final_text="final.txt", events="events.jsonl")
            parsed = parse_codex_jsonl((output / "events.jsonl").read_text())
            report["execution"] = runner._execution_metadata(parsed)
            report["usage"] = runner._usage(parsed["usage"])
            if context is not None:
                refused = remove_environment(context / "work", installed)
                report.update(_collect(context / "work", context, output))
                if refused:
                    report["environment_cleanup_refused"] = refused
                    report["error"] = report.get("error") or (
                        "solver environment cleanup refused a linked parent"
                    )
                if report["collection_error"]:
                    report["error"] = report["collection_error"]
                report["effective_settings"] = _effective_settings(
                    report["native_rollouts"],
                    parsed.get("thread_id"),
                    context / "work",
                    model,
                    effort,
                    profile,
                    context / "codex-home",
                    environment.read_roots if environment else (),
                )
                if (
                    parsed["execution_status"] == "completed"
                    and report["effective_settings"]["status"] != "matched"
                ):
                    raise SkillEvalError("native research effective settings not confirmed")
            if skill_bundle is not None and skill_digest is not None and context is not None:
                skill_name = report["skill_treatment"].get("skill_name")
                if skill_name:
                    report["skill_consultation"] = observe_consultation(
                        parsed["events"],
                        skill_bundle,
                        skill_digest,
                        str(context / "codex-home/skills" / skill_name / "SKILL.md"),
                    )
            report["commands"], report["command_count"] = runner._command_metadata(parsed["events"])
            report["commands_omitted"] = report["command_count"] - len(report["commands"])
            evidence.verify(input_bundle, digest)
            report["original_input_unchanged"] = True
            if host_identity(binary, profile) != identity:
                raise SkillEvalError("native executable or launch policy changed during research")
            process = report.get("process", {})
            if (
                not report.get("error")
                and process.get("returncode") == 0
                and process.get("timed_out") is False
                and process.get("output_limit_reached") is False
                and process.get("pipe_drain_incomplete") is False
                and parsed["execution_status"] == "completed"
                and not parsed["errors"]
                and not parsed["parse_errors"]
                and (output / "final.txt").read_bytes().strip()
            ):
                report["status"] = "completed"
        except (SkillEvalError, OSError, ValueError) as error:
            report["error"] = (
                str(error) if isinstance(error, SkillEvalError) else type(error).__name__
            )
        timings["collection_seconds"] = time.monotonic() - collection_started
        cleanup_started = time.monotonic()
        try:
            if context is not None:
                shutil.rmtree(context)
            report["cleanup_complete"] = context is None or not context.exists()
        except OSError:
            report["error"] = "native research host context cleanup incomplete"
        timings["cleanup_seconds"] = time.monotonic() - cleanup_started
        timings["total_seconds"] = time.monotonic() - started
        report["timings"] = timings
        errors = list(parsed["parse_errors"])
        if report.get("process", {}).get("output_limit_reached") or report.get("process", {}).get(
            "pipe_drain_incomplete"
        ):
            errors.append({"error": "native stream collection incomplete"})
        report["usage_accounting"] = normalize_codex_usage(
            parsed["events"],
            codex_identity=identity["native_version"],
            model=model,
            provider_observations=None,
            parse_errors=errors,
        )
        if report.get("error") or not report["cleanup_complete"]:
            report["status"] = "partial"
        runner._publish_receipt(output, report)
    return report
