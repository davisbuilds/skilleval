"""Fixed execution routes; model choices and task validation stay separate."""

from dataclasses import asdict, dataclass
from types import MappingProxyType
from typing import Any, Literal

from skilleval.errors import SkillEvalError

Role = Literal["task", "judge"]
Runner = Literal["codex-vm", "codex-host", "claude-host-vm"]
CODEX_EFFORTS = frozenset({"minimal", "low", "medium", "high", "xhigh", "max", "ultra"})


@dataclass(frozen=True)
class CodexHostDefaults:
    service_tier: str = "default"
    personality: str = "pragmatic"
    approval_policy: str = "on-request"
    approvals_reviewer: str = "auto_review"
    sandbox_mode: str = "workspace-write"
    network_access: bool = True
    excluded_features: tuple[str, ...] = ("memories", "apps", "plugins", "hooks")
    bundled_skills: bool = False
    ignore_rules: bool = True
    shared_daemon: bool = False
    path: str = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"


@dataclass(frozen=True)
class HostReadIsolation:
    permission_profile: str = "solver"
    read_roots: tuple[str, ...] = ("/opt/homebrew", "/usr/local")
    denied: tuple[str, ...] = ("/private/tmp", "/private/var/tmp")


@dataclass(frozen=True)
class ExecutionProfile:
    name: str
    harness: Literal["codex", "claude-code"]
    runner: Runner
    roles: tuple[Role, ...]
    requires_vm: bool
    web_search: bool
    skill_treatment: bool
    broker_requests: bool
    codex_host_defaults: CodexHostDefaults | None = None
    host_isolation: HostReadIsolation | None = None

    def host_defaults(self) -> CodexHostDefaults:
        if self.codex_host_defaults is None:
            raise SkillEvalError("execution profile has no native Codex host policy")
        return self.codex_host_defaults

    def host_policy(self) -> dict[str, Any]:
        return {
            "execution_profile": self.name,
            "model": "explicit caller selection",
            "model_reasoning_effort": "explicit caller selection; default high",
            "web_search": "explicit caller selection: live or disabled",
            "context": "fresh HOME and CODEX_HOME; managed auth-only symlink",
            "provider_and_compaction": "native defaults",
            **asdict(self.host_defaults()),
            **(
                {"read_isolation": asdict(self.host_isolation)}
                if self.host_isolation is not None
                else {}
            ),
        }


CODEX_VM = ExecutionProfile(
    name="codex-vm-v1",
    harness="codex",
    runner="codex-vm",
    roles=("task", "judge"),
    requires_vm=True,
    web_search=True,
    skill_treatment=True,
    broker_requests=True,
)
CODEX_HOST = ExecutionProfile(
    name="codex-host-research-v1",
    harness="codex",
    runner="codex-host",
    roles=("task",),
    requires_vm=False,
    web_search=True,
    skill_treatment=True,
    broker_requests=False,
    codex_host_defaults=CodexHostDefaults(),
)
CODEX_HOST_SOLVER = ExecutionProfile(
    name="codex-host-solver-v1",
    harness="codex",
    runner="codex-host",
    roles=("task",),
    requires_vm=False,
    web_search=False,
    skill_treatment=True,
    broker_requests=False,
    codex_host_defaults=CodexHostDefaults(
        approval_policy="never", approvals_reviewer="user", network_access=False
    ),
    host_isolation=HostReadIsolation(),
)
CLAUDE_VM = ExecutionProfile(
    name="host-claude-subscription-vm-tools-v1",
    harness="claude-code",
    runner="claude-host-vm",
    roles=("judge",),
    requires_vm=True,
    web_search=False,
    skill_treatment=False,
    broker_requests=False,
)
EXECUTION_PROFILES = MappingProxyType(
    {profile.name: profile for profile in (CODEX_VM, CODEX_HOST, CODEX_HOST_SOLVER, CLAUDE_VM)}
)


def resolve_execution_profile(name: str | None = None) -> ExecutionProfile:
    """An omitted execution profile retains the legacy VM Codex meaning."""
    if name is None:
        return CODEX_VM
    if not isinstance(name, str) or name not in EXECUTION_PROFILES:
        raise SkillEvalError("unsupported execution profile")
    return EXECUTION_PROFILES[name]


def judge_execution(harness: str) -> ExecutionProfile:
    profiles = [
        profile
        for profile in EXECUTION_PROFILES.values()
        if profile.harness == harness and "judge" in profile.roles
    ]
    if len(profiles) != 1:
        raise SkillEvalError("judge harness requires one supported execution profile")
    return profiles[0]
