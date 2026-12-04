"""Frozen, sequential development studies. No scored dispatch or automatic recovery."""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import random
import re
import tempfile
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, model_validator

from skilleval import evidence, runner
from skilleval.accounting import PriceSchedule, estimate_api_equivalent_cost
from skilleval.admission import check_admission
from skilleval.budgets import LEGACY_STUDY_TIMEOUT_SECONDS, TASK_TIMEOUT_SECONDS
from skilleval.contracts import Digest, Identifier, Record
from skilleval.efficiency import efficiency_ledger, pair_efficiency
from skilleval.errors import SkillEvalError
from skilleval.execution_profiles import (
    CODEX_EFFORTS,
    EXECUTION_PROFILES,
    ExecutionProfile,
    resolve_execution_profile,
)
from skilleval.gateway import EFFORT, MAX_REQUESTS, MODEL, NATIVE_REQUEST_BACKSTOP, native_limits
from skilleval.grading import _read_regular
from skilleval.identity import file_digest, object_digest, snapshot_identity
from skilleval.lifecycle import LifecycleInterruptedError, interrupt_scope
from skilleval.qualification import _image_archive
from skilleval.treatments import _verified_skill, check_task_baseline

HOST_PROFILES = frozenset(
    name for name, profile in EXECUTION_PROFILES.items() if profile.runner == "codex-host"
)


class StudyTask(Record):
    mode: Literal["review", "repair"] = "review"
    task_id: Identifier
    input_bundle: str = Field(min_length=1)
    input_sha256: Digest
    prompt: str = Field(min_length=1, max_length=262144)
    package: str | None = None
    package_sha256: Digest | None = None
    environment_validation: str | None = None
    environment_validation_sha256: Digest | None = None
    acceptance_map: str | None = Field(default=None, min_length=1, exclude_if=lambda x: x is None)
    acceptance_map_sha256: Digest | None = Field(default=None, exclude_if=lambda x: x is None)

    @model_validator(mode="after")
    def package_bindings(self) -> StudyTask:
        refs = (
            self.package,
            self.package_sha256,
            self.environment_validation,
            self.environment_validation_sha256,
        )
        if any(x is not None for x in refs) and not all(x is not None for x in refs):
            raise ValueError(
                "task package requires its selected environment validation and digests"
            )
        if (self.acceptance_map is None) != (self.acceptance_map_sha256 is None):
            raise ValueError("acceptance map requires its independently retained digest")
        return self


class StudySpec(Record):
    study_id: Identifier
    scope: Literal["development-only"] = "development-only"
    tasks: tuple[StudyTask, ...] = Field(min_length=1, max_length=100)
    skill_bundle: str = Field(min_length=1)
    skill_sha256: Digest
    execution_profile: Literal["codex-host-research-v1", "codex-host-solver-v1"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    codex_binary: str | None = Field(
        default=None, min_length=1, exclude_if=lambda value: value is None
    )
    runtime: str | None = Field(default=None, min_length=1, exclude_if=lambda value: value is None)
    image: str | None = Field(default=None, min_length=1, exclude_if=lambda value: value is None)
    image_sha256: Digest | None = Field(default=None, exclude_if=lambda value: value is None)
    catalog: str | None = Field(default=None, min_length=1, exclude_if=lambda value: value is None)
    model: str = Field(default=MODEL, min_length=1)
    effort: str = Field(default=EFFORT, min_length=1)
    catalog_sha256: Digest | None = None
    repetitions: int = Field(default=1, ge=1, le=100)
    order_seed: int = Field(ge=0)
    web_search: bool = Field(default=False, exclude_if=lambda value: not value)
    invocation_policy: Literal["explicit-use", "natural-availability"] = "explicit-use"
    price_schedule: PriceSchedule | None = None
    max_attempts_per_cell: int = Field(default=1, ge=1, le=5)
    native_timeout_seconds: int = Field(default=TASK_TIMEOUT_SECONDS, ge=1, le=TASK_TIMEOUT_SECONDS)
    max_requests_per_attempt: int | None = Field(
        default_factory=lambda values: (
            None if values.get("execution_profile") is not None else NATIVE_REQUEST_BACKSTOP
        ),
        ge=1,
        le=MAX_REQUESTS,
        exclude_if=lambda value: value is None,
    )
    assessment_policy: Literal["unassessed"] = "unassessed"
    primary_attempt_policy: Literal["first-attempt"] = "first-attempt"
    acceptance_policy: Literal["legacy-unmapped", "mapped-acceptance-v1"] = Field(
        default="legacy-unmapped", exclude_if=lambda x: x == "legacy-unmapped"
    )
    admission: str | None = None
    admission_sha256: Digest | None = None

    @property
    def execution(self) -> ExecutionProfile:
        return resolve_execution_profile(self.execution_profile)

    @model_validator(mode="after")
    def distinct_inputs(self) -> StudySpec:
        if not self.execution.requires_vm:
            if self.codex_binary is None:
                raise ValueError("host research requires an existing Codex binary")
            if self.effort not in CODEX_EFFORTS:
                raise ValueError("unsupported native research effort")
            if any(
                value is not None
                for value in (
                    self.runtime,
                    self.image,
                    self.image_sha256,
                    self.catalog,
                    self.catalog_sha256,
                    self.admission,
                    self.admission_sha256,
                )
            ):
                raise ValueError("host research does not use VM, catalog or admission inputs")
            if self.max_requests_per_attempt is not None:
                raise ValueError("host research has no broker request budget")
            if self.execution.host_isolation is not None and self.web_search:
                raise ValueError("read-restricted host solvers cannot enable web search")
            if any(task.mode != "repair" or task.package is not None for task in self.tasks):
                raise ValueError("host research requires unpackaged document-output snapshots")
        elif (
            any(
                value is None
                for value in (
                    self.runtime,
                    self.image,
                    self.image_sha256,
                    self.catalog,
                    self.max_requests_per_attempt,
                )
            )
            or self.codex_binary is not None
        ):
            raise ValueError("VM studies require runtime, image, catalog and request budget")
        mapped = self.acceptance_policy == "mapped-acceptance-v1"
        if mapped and any(
            task.mode != "repair" or task.package is None or task.acceptance_map is None
            for task in self.tasks
        ):
            raise ValueError("mapped acceptance requires every task to be a packaged mapped repair")
        if not mapped and any(task.acceptance_map is not None for task in self.tasks):
            raise ValueError("acceptance maps require the mapped acceptance policy")
        if self.price_schedule is not None and self.price_schedule.model != self.model:
            raise ValueError("price schedule must cover the study model")
        if len({task.task_id for task in self.tasks}) != len(self.tasks):
            raise ValueError("task IDs must be unique")
        if len({task.input_sha256 for task in self.tasks}) != len(self.tasks):
            raise ValueError("duplicate task inputs belong in repetitions, not independent tasks")
        if (self.admission is None) != (self.admission_sha256 is None):
            raise ValueError("admission requires its independently retained digest")
        if self.admission is not None and (
            self.model != MODEL
            or self.effort != EFFORT
            or self.catalog_sha256 not in {None, runner.CATALOG_SHA256}
        ):
            raise ValueError("admission does not cover a custom study model selection")
        if len(self.tasks) * self.repetitions * 2 * self.max_attempts_per_cell > 1000:
            raise ValueError("development study exceeds 1000 reserved attempts")
        return self


def _document(path: Path) -> dict[str, Any]:
    value = evidence._parse_json(_read_regular(path, 16 * 1024 * 1024))
    if not isinstance(value, dict):
        raise SkillEvalError("expected a study JSON object")
    return value


def _new(path: Path, value: dict[str, Any]) -> str:
    """Publish a complete durable record without replacing an earlier record."""
    raw = evidence._json_bytes(value)
    with evidence._directory(path.parent) as directory:
        name = ".study-" + uuid.uuid4().hex
        descriptor = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            os.link(
                name, path.name, src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False
            )
            os.fsync(directory)
        finally:
            os.unlink(name, dir_fd=directory)
    return hashlib.sha256(raw).hexdigest()


def _matrix(spec: StudySpec) -> list[dict[str, Any]]:
    randomizer = random.Random(spec.order_seed)
    blocks = [
        (task.task_id, repetition)
        for repetition in range(1, spec.repetitions + 1)
        for task in spec.tasks
    ]
    randomizer.shuffle(blocks)
    cells: list[dict[str, Any]] = []
    for pair, (task_id, repetition) in enumerate(blocks, 1):
        arms = ["absent", "available"]
        randomizer.shuffle(arms)
        for arm in arms:
            cells.append(
                {
                    "cell_id": f"cell-{len(cells) + 1:05}",
                    "pair_id": f"pair-{pair:05}",
                    "task_id": task_id,
                    "repetition": repetition,
                    "arm": arm,
                }
            )
    return cells


def _invocations(spec: StudySpec, skill_name: str) -> dict[str, dict[str, str]]:
    """Freeze task prompts separately from the minimal selected-skill request."""
    if (
        not isinstance(skill_name, str)
        or re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", skill_name) is None
    ):
        raise SkillEvalError("invalid frozen skill name")
    prefix = (
        f"Use ${skill_name} for this task.\n\n" if spec.invocation_policy == "explicit-use" else ""
    )
    return {
        task.task_id: {"absent": task.prompt, "available": prefix + task.prompt}
        for task in spec.tasks
    }


def _check_inputs(
    spec: StudySpec,
    *,
    identity: dict[str, Any] | None = None,
    readiness: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    for task in spec.tasks:
        manifest = evidence.verify(Path(task.input_bundle), task.input_sha256)
        if manifest["kind"] != "snapshot":
            raise SkillEvalError("study tasks require frozen native input snapshots")
        check_task_baseline(Path(task.input_bundle))
        if task.package is not None:
            from skilleval.repair import load_task
            from skilleval.task_package import (
                check_environment_identity,
                checked_validation,
                readiness_selection,
            )

            assert task.package_sha256 and task.environment_validation
            assert task.environment_validation_sha256
            package, validation = checked_validation(
                Path(task.package),
                task.package_sha256,
                Path(task.environment_validation),
                task.environment_validation_sha256,
            )
            if package.environment.profile != "solver-isolated-v1":
                raise SkillEvalError("native study requires solver-isolated-v1 task validation")
            artifact = load_task(Path(package.task), package.task_sha256)
            if identity is None:
                assert spec.runtime is not None
                identity = snapshot_identity(spec.runtime)
            if (
                task.mode != "repair"
                or artifact.input_sha256 != task.input_sha256
                or artifact.prompt != task.prompt
                or package.environment.image_sha256 != spec.image_sha256
            ):
                raise SkillEvalError("study differs from validated task package or execution route")
            check_environment_identity(validation, package.environment.profile, identity)
            if readiness is not None and validation.get("schema_version") in {2, 3}:
                readiness[task.task_id] = readiness_selection(
                    package, task.package_sha256, validation
                )
            if task.acceptance_map is not None:
                from skilleval.acceptance import load_acceptance

                assert task.acceptance_map_sha256
                selected = load_acceptance(Path(task.acceptance_map), task.acceptance_map_sha256)
                if (
                    Path(selected.package).resolve() != Path(task.package).resolve()
                    or selected.package_sha256 != task.package_sha256
                    or Path(selected.task).resolve() != Path(package.task).resolve()
                    or selected.task_sha256 != package.task_sha256
                ):
                    raise SkillEvalError("acceptance map differs from selected study task package")
                for reference in (
                    *selected.review_evidence,
                    *(c.evidence for c in selected.controls if c.evidence is not None),
                ):
                    _outside_inputs(spec, Path(reference.path))
                _outside_inputs(spec, Path(task.acceptance_map))
    _verified_skill(Path(spec.skill_bundle), spec.skill_sha256)
    if not spec.execution.requires_vm:
        return None
    assert spec.catalog and spec.image and spec.image_sha256
    if file_digest(Path(spec.catalog)) != (spec.catalog_sha256 or runner.CATALOG_SHA256):
        raise SkillEvalError("study model catalog differs from pinned native route")
    if (spec.model, spec.effort, spec.catalog_sha256 or runner.CATALOG_SHA256) != (
        MODEL,
        EFFORT,
        runner.CATALOG_SHA256,
    ):
        from skilleval.model_selection import validate_selection

        validate_selection(Path(spec.catalog), spec.model, spec.effort)
    return _image_archive(Path(spec.image), spec.image_sha256)


def prepare_study(spec: StudySpec, destination: Path) -> dict[str, Any]:
    """Freeze inputs, explicit budgets and expanded order without launching work."""
    data = spec.model_dump(mode="json")
    if spec.execution_profile is None:
        data["catalog_sha256"] = spec.catalog_sha256 or runner.CATALOG_SHA256
    else:
        data.pop("catalog_sha256", None)
    for key in ("skill_bundle", "runtime", "image", "catalog", "admission", "codex_binary"):
        if data.get(key) is not None:
            data[key] = os.path.abspath(data[key])
    if data.get("codex_binary") is not None:
        data["codex_binary"] = str(Path(data["codex_binary"]).resolve(strict=True))
    for task in data["tasks"]:
        task["input_bundle"] = os.path.abspath(task["input_bundle"])
        for key in ("package", "environment_validation", "acceptance_map"):
            if task.get(key) is not None:
                task[key] = os.path.abspath(task[key])
    spec = StudySpec.model_validate_json(json.dumps(data))
    if not spec.execution.requires_vm:
        from skilleval.codex_runner import host_identity

        assert spec.codex_binary is not None
        identity = host_identity(Path(spec.codex_binary), spec.execution)
    else:
        assert spec.runtime is not None
        identity = snapshot_identity(spec.runtime)
    readiness: dict[str, Any] = {}
    image = _check_inputs(spec, identity=identity, readiness=readiness)
    destination = Path(os.path.abspath(destination))
    _outside_inputs(spec, destination)
    skill_manifest, _ = _verified_skill(Path(spec.skill_bundle), spec.skill_sha256)
    skill_name = skill_manifest["meta"]["skill_name"]
    frozen_spec = spec.model_dump(mode="json")
    if spec.execution_profile is not None:
        frozen_spec.pop("catalog_sha256", None)
        frozen_spec["web_search"] = spec.web_search
    value: dict[str, Any] = {
        "schema_version": 6 if spec.execution_profile is not None else 5,
        "kind": "skilleval-study-plan",
        "spec": frozen_spec,
        "acceptance_policy": spec.acceptance_policy,
        "model": spec.model,
        "effort": spec.effort,
        "identity": identity,
        "assignments": _matrix(spec),
        "skill_name": skill_name,
        "invocations": _invocations(spec, skill_name),
    }
    if spec.execution_profile is not None:
        value["execution_profile"] = spec.execution_profile
    else:
        value.update(catalog_sha256=spec.catalog_sha256, image=image)
    if readiness:
        value["environment_readiness"] = readiness
    digest = _new(destination, value)
    cells = len(value["assignments"])
    return {
        "status": "prepared",
        "plan": str(destination),
        "sha256": digest,
        "scope": spec.scope,
        "model": spec.model,
        "effort": spec.effort,
        **(
            {"execution_profile": spec.execution_profile}
            if spec.execution_profile is not None
            else {"catalog_sha256": spec.catalog_sha256}
        ),
        "cells": cells,
        "reserved_attempts": cells * spec.max_attempts_per_cell,
        "maximum_provider_requests": cells
        * spec.max_attempts_per_cell
        * spec.max_requests_per_attempt
        if spec.max_requests_per_attempt is not None
        else None,
    }


def _outside_inputs(spec: StudySpec, target: Path) -> None:
    roots = [Path(task.input_bundle) for task in spec.tasks]
    roots += [Path(spec.skill_bundle)]
    if spec.runtime is not None:
        roots.append(Path(spec.runtime).parent)
    if spec.codex_binary is not None:
        roots.append(Path(spec.codex_binary))
    if any(
        target.resolve() == root.resolve() or target.resolve().is_relative_to(root.resolve())
        for root in roots
    ):
        raise SkillEvalError("study output must be outside input and runtime inventories")


def _plan(path: Path, expected: str) -> tuple[dict[str, Any], StudySpec]:
    raw = _read_regular(path, 16 * 1024 * 1024)
    if hashlib.sha256(raw).hexdigest() != expected:
        raise SkillEvalError("study plan digest differs")
    value = evidence._parse_json(raw)
    if not isinstance(value, dict):
        raise SkillEvalError("expected a study JSON object")
    if value.get("kind") != "skilleval-study-plan" or value.get("schema_version") not in {
        1,
        2,
        3,
        4,
        5,
        6,
    }:
        raise SkillEvalError("unsupported study plan")
    data = dict(value["spec"])
    host = value["schema_version"] == 6
    if not host and any(
        key in value or key in data
        for key in ("execution_profile", "codex_binary", "host_identity")
    ):
        raise SkillEvalError("legacy study plans cannot select host execution")
    if host and (
        value.get("execution_profile") not in HOST_PROFILES
        or data.get("execution_profile") != value["execution_profile"]
        or any(key not in data for key in ("codex_binary", "native_timeout_seconds", "web_search"))
        or any(
            key in data or key in value
            for key in (
                "runtime",
                "image",
                "image_sha256",
                "catalog",
                "catalog_sha256",
                "max_requests_per_attempt",
            )
        )
        or not isinstance(value.get("identity"), dict)
        or value["identity"].get("execution_profile") != value["execution_profile"]
        or value["identity"].get("codex_binary") != data.get("codex_binary")
    ):
        raise SkillEvalError("host study plan has invalid execution bindings")
    if value["schema_version"] < 5:
        if (
            any(key in data for key in ("model", "effort", "catalog_sha256"))
            or "catalog_sha256" in value
        ):
            raise SkillEvalError("legacy study plans cannot change the native model contract")
    elif any(
        key not in data or key not in value
        for key in (("model", "effort") if host else ("model", "effort", "catalog_sha256"))
    ):
        raise SkillEvalError("new study plans must freeze the native model selection")
    elif not host and data["catalog_sha256"] is None:
        raise SkillEvalError("new study plans must freeze the catalog digest")
    if value["schema_version"] < 4 and (
        any(
            key in value or key in data
            for key in ("acceptance_policy", "acceptance_map", "acceptance_map_sha256")
        )
        or any(
            "acceptance_map" in task or "acceptance_map_sha256" in task for task in data["tasks"]
        )
    ):
        raise SkillEvalError("legacy study plans cannot declare acceptance maps or policies")
    # WHY: Frozen schemas 1-3 predate mode-specific defaults. Preserve their historic
    # missing-field interpretation without altering the retained plan bytes.
    data.setdefault("native_timeout_seconds", LEGACY_STUDY_TIMEOUT_SECONDS)
    # WHY: All retained schemas historically interpreted an omitted request cap as
    # 32. New preparation always freezes the current default explicitly.
    if not host:
        data.setdefault("max_requests_per_attempt", 32)
    if value["schema_version"] == 1:
        if "invocation_policy" in data or "price_schedule" in data:
            raise SkillEvalError("legacy plans cannot declare new treatment or pricing policies")
        data["invocation_policy"] = "natural-availability"
    elif "invocation_policy" not in data or "price_schedule" not in data:
        raise SkillEvalError("new plans must freeze invocation and pricing policies")
    if value["schema_version"] < 3 and any("mode" in task for task in data["tasks"]):
        raise SkillEvalError("legacy study plans cannot declare task modes")
    if value["schema_version"] >= 3 and any("mode" not in task for task in data["tasks"]):
        raise SkillEvalError("new study plans must freeze task modes")
    spec = StudySpec.model_validate_json(json.dumps(data))
    if value["schema_version"] >= 4 and value.get("acceptance_policy") != spec.acceptance_policy:
        raise SkillEvalError("frozen acceptance policy differs from study specification")
    if value["schema_version"] >= 2 and value.get("invocations") != _invocations(
        spec, value.get("skill_name", "")
    ):
        raise SkillEvalError("frozen invocation prompts differ from treatment policy")
    if value["assignments"] != _matrix(spec) or (value["model"], value["effort"]) != (
        spec.model,
        spec.effort,
    ):
        raise SkillEvalError("study matrix or native model contract differs")
    if value["schema_version"] < 5 and (value["model"], value["effort"]) != (MODEL, EFFORT):
        raise SkillEvalError("legacy study plans cannot change the native model contract")
    if value["schema_version"] == 5 and value["catalog_sha256"] != spec.catalog_sha256:
        raise SkillEvalError("frozen catalog digest differs from study specification")
    return value, spec


def _dispatch_check(
    plan: dict[str, Any],
    spec: StudySpec,
    *,
    timings: dict[str, float] | None = None,
) -> dict[str, Any] | None:
    # WHY: Reuse an inventory only inside this operation. Each attempt, lifecycle
    # create, and recovery still captures its own fresh identity.
    if timings is None:
        timings = {}
    started = time.monotonic()
    if not spec.execution.requires_vm:
        from skilleval.codex_runner import host_identity

        assert spec.codex_binary is not None
        identity = host_identity(Path(spec.codex_binary), spec.execution)
    else:
        assert spec.runtime is not None
        identity = snapshot_identity(spec.runtime)
    timings["identity"] = time.monotonic() - started
    if identity != plan["identity"]:
        raise SkillEvalError("study inputs or execution identity changed; prepare a new plan")
    inputs_started = time.monotonic()
    readiness: dict[str, Any] = {}
    image = _check_inputs(spec, identity=identity, readiness=readiness)
    if readiness != plan.get("environment_readiness", {}):
        raise SkillEvalError("study environment readiness selection differs from frozen plan")
    timings["inputs"] = time.monotonic() - inputs_started
    if image != plan.get("image"):
        raise SkillEvalError("study inputs or execution identity changed; prepare a new plan")
    if plan["schema_version"] >= 2:
        manifest, _ = _verified_skill(Path(spec.skill_bundle), spec.skill_sha256)
        if manifest["meta"]["skill_name"] != plan["skill_name"]:
            raise SkillEvalError("frozen skill invocation name differs from captured package")
    if spec.admission is None:
        timings["total"] = time.monotonic() - started
        return None
    assert spec.admission_sha256 is not None
    assert spec.catalog is not None
    admission_started = time.monotonic()
    checked = check_admission(Path(spec.admission), spec.admission_sha256)
    seal = _document(Path(spec.admission))
    qualified_plan = _document(Path(seal["inputs"]["plan"]))
    if (
        seal["bindings"]["identity"] != plan["identity"]
        or qualified_plan["image_archive"] != plan["image"]
        or seal["bindings"]["catalog_sha256"] != file_digest(Path(spec.catalog))
    ):
        raise SkillEvalError("admission does not cover this runtime/image/catalog route")
    timings["admission"] = time.monotonic() - admission_started
    timings["total"] = time.monotonic() - started
    return checked


@contextmanager
def _lock(output: Path) -> Iterator[None]:
    with evidence._directory(output) as directory:
        descriptor = os.open(
            ".study.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600, dir_fd=directory
        )
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SkillEvalError("another controller owns this study output") from None
        yield
    finally:
        os.close(descriptor)


def _attempts(output: Path, cell: dict[str, Any]) -> list[Path]:
    parent = output / "attempts" / cell["cell_id"]
    if not parent.exists():
        return []
    with evidence._directory(parent):
        # WHY: A pending directory cannot have launched native work: publication of
        # its complete dispatch record happens before calling the runner.
        paths = sorted(p for p in parent.iterdir() if not p.name.startswith(".pending-"))
        if [p.name for p in paths] != [f"attempt-{i:03}" for i in range(1, len(paths) + 1)]:
            raise SkillEvalError("study attempt sequence is invalid")
        for path in paths:
            with evidence._directory(path):
                pass
    return paths


def _acceptance_metadata(plan: dict[str, Any], spec: StudySpec, task: StudyTask) -> dict[str, Any]:
    if plan["schema_version"] < 4:
        return {}
    return {
        "acceptance_policy": spec.acceptance_policy,
        **(
            {
                "acceptance_map": task.acceptance_map,
                "acceptance_map_sha256": task.acceptance_map_sha256,
            }
            if task.acceptance_map is not None
            else {}
        ),
    }


def _checked_dispatch(
    path: Path,
    plan_sha: str,
    cell: dict[str, Any],
    plan: dict[str, Any],
    spec: StudySpec,
) -> dict[str, Any]:
    """Check retained operator bindings without reloading live acceptance artifacts."""
    dispatch = _document(path / "dispatch.json")
    if dispatch.get("plan_sha256") != plan_sha or dispatch.get("assignment") != cell:
        raise SkillEvalError("attempt belongs to a different plan or assignment")
    task = next(task for task in spec.tasks if task.task_id == cell["task_id"])
    selected = {
        key: dispatch[key]
        for key in ("acceptance_policy", "acceptance_map", "acceptance_map_sha256")
        if key in dispatch
    }
    if selected != _acceptance_metadata(plan, spec, task):
        raise SkillEvalError("dispatch acceptance metadata differs from frozen study plan")
    if dispatch.get("native_expected", {}).get("web_search", False) is not spec.web_search:
        raise SkillEvalError("dispatch web search policy differs from frozen study plan")
    if plan["schema_version"] == 6:
        if dispatch.get("native_expected") != _native_expected(plan, spec, task, cell):
            raise SkillEvalError("dispatch host execution differs from frozen study plan")
    elif plan["schema_version"] >= 5:
        expected = dispatch.get("native_expected", {})
        if any(
            expected.get(key) != getattr(spec, key) for key in ("model", "effort", "catalog_sha256")
        ):
            raise SkillEvalError("dispatch model selection differs from frozen study plan")
    return dispatch


def _native_expected(
    plan: dict[str, Any], spec: StudySpec, task: StudyTask, cell: dict[str, Any]
) -> dict[str, Any]:
    prompt = (
        plan["invocations"][task.task_id][cell["arm"]]
        if plan["schema_version"] >= 2
        else task.prompt
    )
    expected = {
        "mode": task.mode,
        "input_digest": task.input_sha256,
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
        "model": spec.model,
        "effort": spec.effort,
        "native_timeout_seconds": spec.native_timeout_seconds,
        "identity_sha256": object_digest(plan["identity"]),
        "skill_sha256": spec.skill_sha256 if cell["arm"] == "available" else None,
    }
    if spec.execution_profile is not None:
        expected.update(
            execution_profile=spec.execution_profile,
            host_identity=plan["identity"],
            web_search=spec.web_search,
        )
    else:
        expected["image"] = plan["image"]
        if plan["schema_version"] >= 5:
            expected["catalog_sha256"] = spec.catalog_sha256
        if spec.web_search:
            expected["web_search"] = True
    return expected


def _terminal(
    path: Path,
    plan_sha: str,
    cell: dict[str, Any],
    plan: dict[str, Any],
    spec: StudySpec,
) -> dict[str, Any]:
    _checked_dispatch(path, plan_sha, cell, plan, spec)
    if not (path / "outcome.json").exists():
        raise SkillEvalError(
            "unfinished attempt; stop its controller and inspect host cleanup before reconciling"
            if spec.execution_profile is not None
            else "unfinished attempt; stop its controller, recover its VM, then reconcile"
        )
    outcome = _document(path / "outcome.json")
    if outcome.get("dispatch_sha256") != file_digest(path / "dispatch.json"):
        raise SkillEvalError("attempt outcome does not bind its dispatch")
    receipt = outcome.get("native_receipt_sha256")
    if receipt is not None:
        if file_digest(path / "native/native-run.json") != receipt:
            raise SkillEvalError("native attempt receipt changed")
        report = _document(path / "native/native-run.json")
        _check_native(path, report)
        if any(outcome[key] != value for key, value in _summary_fields(report).items()):
            raise SkillEvalError("attempt summary differs from native evidence")
    if "cost" in outcome:
        native = _document(path / "native/native-run.json") if receipt is not None else None
        if outcome["cost"] != _cost(path, native):
            raise SkillEvalError("attempt cost differs from frozen rates and usage evidence")
    if (path / "reconciled-recovery.json").exists():
        recovery = _document(path / "reconciled-recovery.json")
        if (
            recovery.get("outcome_sha256") != file_digest(path / "outcome.json")
            or recovery.get("ticket_sha256") != file_digest(path / "native/recovery.json")
            or not _clean_native(path / "native")
        ):
            raise SkillEvalError("reconciled recovery evidence changed")
        outcome = {**outcome, "cleanup_complete": True, "recovered_after_attempt": True}
    return outcome


def _clean_native(native: Path) -> bool:
    receipt_path = native / "native-run.json"
    receipt = _document(receipt_path) if receipt_path.exists() else {}
    if receipt.get("execution_profile") in HOST_PROFILES:
        context = receipt.get("host_context_path")
        return receipt.get("cleanup_complete") is True and (
            context is None or (isinstance(context, str) and not os.path.lexists(context))
        )
    dispatch = native.parent / "dispatch.json"
    if (
        dispatch.exists()
        and _document(dispatch).get("native_expected", {}).get("execution_profile") in HOST_PROFILES
    ):
        return not native.exists()
    if not (native / "recovery.json").exists():
        # WHY: The native runner durably registers before the first VM mutation.
        return True
    ticket = _document(native / "recovery.json")
    return (
        ticket.get("kind") == "skilleval-lifecycle-recovery"
        and ticket.get("output") == str(native)
        and ticket.get("cleanup_complete") is True
        and ticket.get("runtime_home_removed") is True
        and ticket.get("phase") == "recovered"
        and not os.path.lexists(ticket["runtime_home"])
        and (
            ticket.get("create_attempted") is False
            or (ticket.get("observer_positive") is True and ticket.get("observed_absent") is True)
        )
    )


def _summary_fields(report: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": report["status"],
        "cleanup_complete": report.get("cleanup_complete") is True,
        "usage": report.get("usage"),
        "request_count": report.get("request_count"),
        "skill_consultation": report.get("skill_consultation"),
        "harness_identity": report.get("codex_identity"),
        **{
            key: report[key]
            for key in (
                "usage_accounting",
                "timings",
                "request_budget",
                "web_search",
                "execution_profile",
            )
            if key in report
        },
    }


def _cost(path: Path, report: dict[str, Any] | None) -> dict[str, Any]:
    dispatch = _document(path / "dispatch.json")
    schedule = dispatch.get("price_schedule")
    model = dispatch["native_expected"]["model"]
    usage = (report or {}).get("usage_accounting", {"model": model, "status": "unknown"})
    return estimate_api_equivalent_cost(
        usage,
        PriceSchedule.model_validate_json(json.dumps(schedule)) if schedule is not None else None,
        model=model,
    )


def _check_native(path: Path, report: dict[str, Any]) -> None:
    if report.get("kind") != "skilleval-native-run" or report.get("inference_mode") == "synthetic":
        raise SkillEvalError("study requires a native model run, not a synthetic control")
    expected = _document(path / "dispatch.json")["native_expected"]
    if report.get("web_search", False) is not expected.get("web_search", False):
        raise SkillEvalError("native web search policy differs from dispatched inputs")
    if any(
        report.get(key) != value
        for key, value in expected.items()
        if key not in {"skill_sha256", "identity_sha256"}
    ):
        raise SkillEvalError("native receipt differs from dispatched inputs")
    from skilleval.judge import _native_audit

    audit_raw = _native_audit(path / "native", report)
    native_identity = (
        evidence._parse_json(audit_raw)["identity"]
        if audit_raw is not None
        else report.get("identity")
    )
    if object_digest(native_identity) != expected["identity_sha256"]:
        raise SkillEvalError("native execution identity differs from study plan")
    treatment = report.get("skill_treatment")
    # WHY: A failed setup may precede treatment installation; it cannot become a
    # completed execution through that missing evidence.
    if report.get("status") == "completed":
        from skilleval.judge import _run_files

        _run_files(path / "native", mode=expected["mode"])
        if (
            not isinstance(treatment, dict)
            or treatment.get("manifest_sha256") != expected["skill_sha256"]
        ):
            raise SkillEvalError("native treatment differs from dispatched skill")


def _record_outcome(
    path: Path, report: dict[str, Any] | None, *, elapsed: float | None, error: str | None = None
) -> dict[str, Any]:
    receipt_path = path / "native/native-run.json"
    # WHY: KeyboardInterrupt can propagate after the runner's finally has durably
    # published a receipt. Preserve its actual fields rather than inventing an
    # interrupted summary that contradicts the recorded native result.
    if report is None and receipt_path.exists():
        report = _document(receipt_path)
    if report is not None:
        retained = _document(receipt_path)
        if retained != report:
            raise SkillEvalError("returned native result differs from retained receipt")
        _check_native(path, report)
    value = {
        "schema_version": 1,
        "dispatch_sha256": file_digest(path / "dispatch.json"),
        "native_receipt_sha256": file_digest(receipt_path) if receipt_path.exists() else None,
        "status": "interrupted"
        if error in {"controller-interrupted", "reconciled-after-controller-interruption"}
        else "dispatch-failed",
        "cleanup_complete": _clean_native(path / "native"),
        "elapsed_seconds": elapsed,
        "usage": report.get("usage") if report else None,
        "request_count": report.get("request_count") if report else None,
        "skill_consultation": report.get("skill_consultation") if report else None,
        "harness_identity": report.get("codex_identity") if report else None,
        "task_quality": "unassessed",
        "error_kind": error,
        "cost": _cost(path, report),
    }
    if report is not None:
        value.update(_summary_fields(report))
    _new(path / "outcome.json", value)
    return value


@interrupt_scope()
def run_study(
    plan_path: Path,
    expected_sha256: str,
    output: Path,
    *,
    auth_file: Path | None = None,
    development: bool = False,
) -> dict[str, Any]:
    if not development:
        raise SkillEvalError(
            "scored dispatch unavailable: human audit and full-workload admission are pending; "
            "explicitly select development"
        )
    plan_path, output = Path(os.path.abspath(plan_path)), Path(os.path.abspath(output))
    plan, spec = _plan(plan_path, expected_sha256)
    _outside_inputs(spec, output)
    with evidence._directory(output.parent):
        output.mkdir(mode=0o700, exist_ok=True)
    with _lock(output):
        binding = {"schema_version": 1, "plan": str(plan_path), "plan_sha256": expected_sha256}
        if (output / "study.json").exists():
            if _document(output / "study.json") != binding:
                raise SkillEvalError("study output is already bound to a different plan")
        else:
            if (output / "attempts").exists():
                raise SkillEvalError("unbound study attempt directories")
            _new(output / "study.json", binding)
        tasks = {task.task_id: task for task in spec.tasks}
        for cell in plan["assignments"]:
            attempts = _attempts(output, cell)
            if len(attempts) > spec.max_attempts_per_cell:
                raise SkillEvalError("recorded attempts exceed the frozen study budget")
            previous = [_terminal(path, expected_sha256, cell, plan, spec) for path in attempts]
            if any(not value["cleanup_complete"] for value in previous):
                raise SkillEvalError(
                    "incomplete host cleanup; inspect retained native process evidence"
                    if spec.execution_profile is not None
                    else "incomplete VM cleanup; recover and reconcile before continuing"
                )
            if any(value["status"] == "completed" for value in previous):
                continue
            while len(attempts) < spec.max_attempts_per_cell:
                _plan(plan_path, expected_sha256)
                preflight_timings: dict[str, float] = {}
                admission = _dispatch_check(plan, spec, timings=preflight_timings)
                path = output / "attempts" / cell["cell_id"] / f"attempt-{len(attempts) + 1:03}"
                task = tasks[cell["task_id"]]
                prompt = (
                    plan["invocations"][task.task_id][cell["arm"]]
                    if plan["schema_version"] >= 2
                    else task.prompt
                )
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                expected = _native_expected(plan, spec, task, cell)
                with (
                    evidence._directory(path.parent),
                    tempfile.TemporaryDirectory(prefix=".pending-", dir=path.parent) as temporary,
                ):
                    _new(
                        Path(temporary) / "dispatch.json",
                        {
                            "schema_version": 1,
                            "plan_sha256": expected_sha256,
                            "assignment": cell,
                            "admission": admission,
                            "preflight_timings_seconds": preflight_timings,
                            "scope": "development-only",
                            "native_expected": expected,
                            **_acceptance_metadata(plan, spec, task),
                            "invocation_policy": spec.invocation_policy,
                            "price_schedule": spec.price_schedule.model_dump(mode="json")
                            if spec.price_schedule is not None
                            else None,
                        },
                    )
                    evidence._publish(Path(temporary), path)
                    with evidence._directory(path.parent) as directory:
                        os.fsync(directory)
                attempts.append(path)
                started = time.monotonic()
                report = None
                interrupted = False
                error = None
                try:
                    if spec.execution.runner == "codex-host":
                        if spec.execution.host_isolation is not None:
                            from skilleval.codex_runner import run_host_solver as run_host
                        else:
                            from skilleval.codex_runner import run_host_research as run_host

                        assert spec.codex_binary is not None
                        report = run_host(
                            Path(task.input_bundle),
                            path / "native",
                            prompt=prompt,
                            codex_binary=Path(spec.codex_binary),
                            auth_file=auth_file,
                            arm=cell["arm"],
                            skill_bundle=Path(spec.skill_bundle)
                            if cell["arm"] == "available"
                            else None,
                            skill_digest=spec.skill_sha256 if cell["arm"] == "available" else None,
                            model=spec.model,
                            effort=spec.effort,
                            web_search=spec.web_search,
                            native_timeout_seconds=spec.native_timeout_seconds,
                            price_schedule=spec.price_schedule,
                            expected_identity=plan["identity"],
                            expected_digest=task.input_sha256,
                        )
                    else:
                        assert spec.runtime and spec.image and spec.image_sha256 and spec.catalog
                        assert spec.max_requests_per_attempt is not None
                        report = runner.run_native(
                            Path(task.input_bundle),
                            task.input_sha256,
                            prompt,
                            path / "native",
                            runtime=Path(spec.runtime),
                            image=Path(spec.image),
                            image_sha256=spec.image_sha256,
                            catalog=Path(spec.catalog),
                            model=spec.model,
                            effort=spec.effort,
                            catalog_sha256=spec.catalog_sha256 or runner.CATALOG_SHA256,
                            auth_file=auth_file,
                            mode=task.mode,
                            native_timeout_seconds=spec.native_timeout_seconds,
                            limits=native_limits(
                                spec.native_timeout_seconds,
                                max_requests=spec.max_requests_per_attempt,
                            ),
                            skill_bundle=Path(spec.skill_bundle)
                            if cell["arm"] == "available"
                            else None,
                            skill_digest=spec.skill_sha256 if cell["arm"] == "available" else None,
                            web_search=spec.web_search,
                        )
                    interrupted = report.get("error") == "LifecycleInterruptedError"
                    if interrupted:
                        error = "controller-interrupted"
                except (KeyboardInterrupt, LifecycleInterruptedError):
                    interrupted = True
                    error = "controller-interrupted"
                except (OSError, SkillEvalError) as exc:
                    error = type(exc).__name__
                _checked_dispatch(path, expected_sha256, cell, plan, spec)
                outcome = _record_outcome(
                    path, report, elapsed=time.monotonic() - started, error=error
                )
                if interrupted or not outcome["cleanup_complete"]:
                    return report_study(plan_path, expected_sha256, output)
                if outcome["status"] == "completed":
                    break
    return report_study(plan_path, expected_sha256, output)


def report_study(plan_path: Path, expected_sha256: str, output: Path) -> dict[str, Any]:
    plan_path, output = Path(os.path.abspath(plan_path)), Path(os.path.abspath(output))
    plan, spec = _plan(plan_path, expected_sha256)
    _check_output_binding(plan_path, expected_sha256, output)
    cells = []
    pairs: dict[str, dict[str, Any]] = {}
    for cell in plan["assignments"]:
        rows = []
        for path in _attempts(output, cell):
            if (path / "outcome.json").exists():
                outcome = _terminal(path, expected_sha256, cell, plan, spec)
            else:
                _checked_dispatch(path, expected_sha256, cell, plan, spec)
                outcome = {
                    "status": "unfinished",
                    "cleanup_complete": False,
                    "task_quality": "unassessed",
                }
            rows.append({"path": str(path), **outcome})
        first = rows[0] if rows else None
        primary = (
            first
            if first and first["status"] == "completed" and first["cleanup_complete"]
            else None
        )
        cells.append(
            {
                **cell,
                "attempts": rows,
                "primary": primary,
                "primary_status": first["status"] if first else "not-started",
            }
        )
        pairs.setdefault(cell["pair_id"], {})[cell["arm"]] = primary
    paired: list[dict[str, Any]] = []
    for pair_id, arms in pairs.items():
        both = all(arms.get(arm) is not None for arm in ("absent", "available"))
        comparable = (
            both
            and arms["available"]["harness_identity"] == arms["absent"]["harness_identity"]
            and arms["available"]["harness_identity"] is not None
            and arms["available"].get("execution_profile")
            == arms["absent"].get("execution_profile")
        )
        timed = comparable and all(
            arms[arm]["elapsed_seconds"] is not None for arm in ("absent", "available")
        )
        paired.append(
            {
                "pair_id": pair_id,
                "both_primary_executions_completed": both,
                "harness_comparable": comparable,
                "elapsed_seconds_difference": arms["available"]["elapsed_seconds"]
                - arms["absent"]["elapsed_seconds"]
                if timed
                else None,
                "task_quality_difference": None,
                "efficiency": pair_efficiency(
                    arms.get("available"), arms.get("absent"), comparable=comparable
                ),
            }
        )
    settled = all(
        row["attempts"]
        and (
            row["attempts"][-1]["status"] == "completed"
            or len(row["attempts"]) >= spec.max_attempts_per_cell
        )
        and all(a["cleanup_complete"] for a in row["attempts"])
        for row in cells
    )
    return {
        "schema_version": 1,
        "status": "complete" if settled else "partial",
        "scope": "development-only",
        "scored_admitted": False,
        **(
            {
                "model": spec.model,
                "effort": spec.effort,
                **(
                    {"execution_profile": spec.execution_profile}
                    if spec.execution_profile is not None
                    else {"catalog_sha256": spec.catalog_sha256}
                ),
            }
            if plan["schema_version"] >= 5
            else {}
        ),
        "human_audit": "required-pending",
        "primary_attempt_policy": spec.primary_attempt_policy,
        "invocation_policy": spec.invocation_policy,
        "acceptance_policy": spec.acceptance_policy,
        "acceptance_maps": [
            {
                "task_id": task.task_id,
                "acceptance_map": task.acceptance_map,
                "acceptance_map_sha256": task.acceptance_map_sha256,
                "semantic_validity": "unassessed",
            }
            for task in spec.tasks
            if task.acceptance_map is not None
        ],
        "cells": cells,
        "pairs": paired,
        "efficiency_ledger": efficiency_ledger(cells),
        **(
            {"environment_readiness": plan["environment_readiness"]}
            if "environment_readiness" in plan
            else {}
        ),
        "pair_coverage": {
            "planned": len(paired),
            "harness_comparable": sum(pair["harness_comparable"] for pair in paired),
            "known_token_delta": sum(
                pair["efficiency"]["token_deltas"]["total_tokens"] is not None for pair in paired
            ),
            "known_cost_delta": sum(
                pair["efficiency"]["estimated_api_equivalent_usd_delta"] is not None
                for pair in paired
            ),
            "known_agent_time_delta": sum(
                pair["efficiency"]["timing_deltas_seconds"]["agent_seconds"] is not None
                for pair in paired
            ),
        },
        "planned_cells": len(cells),
        "primary_completed_cells": sum(c["primary"] is not None for c in cells),
        "limits": [
            "Execution completion is not correctness or skill effectiveness.",
            "Elapsed time includes host setup and cleanup; missing usage stays unknown."
            if spec.execution_profile is not None
            else "Elapsed time includes VM setup and teardown; missing usage stays unknown.",
            "Stage timings separate native subprocess time from host setup and cleanup.",
            "Cost is a conditional API-equivalent estimate, not an observed charge.",
            "Descriptive efficiency differences do not establish quality or statistical effects.",
            "Retries remain separate and never replace the first attempt in primary comparisons.",
        ],
    }


def _check_output_binding(plan_path: Path, expected: str, output: Path) -> None:
    if _document(output / "study.json") != {
        "schema_version": 1,
        "plan": str(plan_path),
        "plan_sha256": expected,
    }:
        raise SkillEvalError("study output belongs to a different plan")


def reconcile_study(plan_path: Path, expected_sha256: str, output: Path) -> dict[str, Any]:
    """Record interrupted attempts after cleanup without launching native work."""
    plan_path, output = Path(os.path.abspath(plan_path)), Path(os.path.abspath(output))
    plan, spec = _plan(plan_path, expected_sha256)
    with _lock(output):
        _check_output_binding(plan_path, expected_sha256, output)
        for cell in plan["assignments"]:
            for path in _attempts(output, cell):
                _checked_dispatch(path, expected_sha256, cell, plan, spec)
                if (path / "outcome.json").exists():
                    if not _terminal(path, expected_sha256, cell, plan, spec)["cleanup_complete"]:
                        if not _clean_native(path / "native"):
                            raise SkillEvalError(
                                "host cleanup is incomplete; inspect retained process evidence"
                                if spec.execution_profile is not None
                                else "recover the native VM before reconciling the attempt"
                            )
                        _new(
                            path / "reconciled-recovery.json",
                            {
                                "schema_version": 1,
                                "outcome_sha256": file_digest(path / "outcome.json"),
                                "ticket_sha256": file_digest(path / "native/recovery.json"),
                            },
                        )
                    continue
                if not _clean_native(path / "native"):
                    raise SkillEvalError(
                        "host cleanup is incomplete; inspect retained process evidence"
                        if spec.execution_profile is not None
                        else "recover the native VM before reconciling the attempt"
                    )
                report = (
                    _document(path / "native/native-run.json")
                    if (path / "native/native-run.json").exists()
                    else None
                )
                outcome = _record_outcome(
                    path, report, elapsed=None, error="reconciled-after-controller-interruption"
                )
                if not outcome["cleanup_complete"]:
                    _new(
                        path / "reconciled-recovery.json",
                        {
                            "schema_version": 1,
                            "outcome_sha256": file_digest(path / "outcome.json"),
                            "ticket_sha256": file_digest(path / "native/recovery.json"),
                        },
                    )
    return report_study(plan_path, expected_sha256, output)
