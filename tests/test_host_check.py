"""Host checks: one command on a candidate inside the host solver sandbox.

No model requests. The fake Codex enforces rendered grants on path arguments only;
the real seatbelt is exercised by live base and reference controls.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from test_host_solver import SOLVER_FAKE, solver_inputs  # noqa: F401
from test_solver_environment import _template

from skilleval import evidence, solver_environment
from skilleval.codex_runner import run_host_solver
from skilleval.errors import SkillEvalError
from skilleval.host_check import run_host_check
from skilleval.identity import file_digest

CHECK = (
    "import pathlib, sys\n"
    "ok = pathlib.Path('app.py').read_text() == 'fixed\\n'\n"
    "print('hidden check', 'ok' if ok else 'bug')\n"
    "sys.exit(0 if ok else 1)\n"
)


def _fake(tmp_path: Path, body: str = SOLVER_FAKE) -> Path:
    fake = tmp_path / "codex"
    fake.write_text(f"#!{sys.executable}\n" + body)
    fake.chmod(0o700)
    return fake


def _snapshot(tmp_path: Path, name: str, files: dict[str, str]) -> tuple[Path, str]:
    source = tmp_path / f"{name}-source"
    for path, text in files.items():
        (source / path).parent.mkdir(parents=True, exist_ok=True)
        (source / path).write_text(text)
    bundle = tmp_path / name
    return bundle, evidence.snapshot(source, bundle)["manifest_sha256"]


def _check(tmp_path: Path, candidate: tuple[Path, str], output: str, **options: object) -> dict:
    overlay = _snapshot(tmp_path, f"overlay-{output}", {"tests/check.py": CHECK})
    return run_host_check(
        tmp_path / output,
        argv=[sys.executable, "tests/check.py"],
        codex_binary=options.pop("codex_binary", None) or _fake(tmp_path),
        snapshot=candidate[0],
        snapshot_sha256=candidate[1],
        overlay=overlay[0],
        overlay_sha256=overlay[1],
        **options,
    )


def test_check_separates_base_from_fixed_candidates(tmp_path: Path) -> None:
    base = _check(tmp_path, _snapshot(tmp_path, "base", {"app.py": "bug\n"}), "base-check")
    fixed = _check(tmp_path, _snapshot(tmp_path, "fixed", {"app.py": "fixed\n"}), "fixed-check")
    assert (base["status"], base["passed"], base["returncode"]) == ("completed", False, 1)
    assert (fixed["status"], fixed["passed"], fixed["returncode"]) == ("completed", True, 0)
    assert fixed["boundary"] == {"outside_read": "denied", "workspace_read": "allowed"}
    assert "hidden check ok" in (tmp_path / "fixed-check/stdout.log").read_text()
    assert fixed["cleanup_complete"] and not Path(fixed["host_context_path"]).exists()
    stored = json.loads((tmp_path / "fixed-check/host-check.json").read_text())
    assert stored["kind"] == "skilleval-host-check" and stored["inference_requests"] == 0
    assert stored["candidate"]["sha256"] and stored["overlay_sha256"]


def test_check_refuses_to_run_when_the_boundary_is_not_effective(tmp_path: Path) -> None:
    unenforced = SOLVER_FAKE.replace("SANDBOX_ENFORCED = True", "SANDBOX_ENFORCED = False")
    open_fake = _fake(tmp_path, unenforced)
    report = _check(
        tmp_path,
        _snapshot(tmp_path, "fixed", {"app.py": "fixed\n"}),
        "open-check",
        codex_binary=open_fake,
    )
    assert report["status"] == "incomplete" and report["passed"] is None
    assert report["boundary"]["outside_read"] == "allowed"
    assert not (tmp_path / "open-check/stdout.log").exists()


def test_check_uses_the_prepared_environment_and_removes_it(tmp_path: Path) -> None:
    environment = solver_environment.load(_template(tmp_path))
    probe = "import pathlib, sys\nsys.exit(0 if pathlib.Path('.venv/bin/pytest').exists() else 1)\n"
    candidate = _snapshot(tmp_path, "cand", {"app.py": "fixed\n", "probe.py": probe})
    report = run_host_check(
        tmp_path / "env-check",
        argv=[sys.executable, "probe.py"],
        codex_binary=_fake(tmp_path),
        snapshot=candidate[0],
        snapshot_sha256=candidate[1],
        environment=environment,
    )
    assert report["passed"] is True
    assert report["solver_environment"]["sha256"] == environment.digest


def test_check_reports_a_timeout_as_not_passed(tmp_path: Path) -> None:
    candidate = _snapshot(tmp_path, "slow", {"app.py": "fixed\n"})
    report = run_host_check(
        tmp_path / "slow-check",
        argv=[sys.executable, "-c", "import time; time.sleep(30)"],
        codex_binary=_fake(tmp_path),
        snapshot=candidate[0],
        snapshot_sha256=candidate[1],
        timeout_seconds=1,
    )
    assert report["status"] == "completed" and report["timed_out"] and report["passed"] is False


def test_check_reads_the_candidate_from_a_solver_run(
    solver_inputs: tuple[Path, Path, Path],  # noqa: F811
    tmp_path: Path,
) -> None:
    bundle, fake, auth = solver_inputs
    run_host_solver(
        bundle,
        tmp_path / "run",
        prompt="Fix the bug.",
        codex_binary=fake,
        auth_file=auth,
        model="gpt-6-luna",
        web_search=False,
        expected_digest=file_digest(bundle / "manifest.json"),
    )
    report = run_host_check(
        tmp_path / "run-check",
        argv=[sys.executable, "-c", "import pathlib; assert pathlib.Path('fix.txt').exists()"],
        codex_binary=fake,
        run=tmp_path / "run",
    )
    assert report["passed"] is True
    assert report["candidate"]["kind"] == "native-run"
    assert report["candidate"]["sha256"] == file_digest(tmp_path / "run/native-run.json")


def test_check_needs_exactly_one_candidate_and_a_fresh_output(tmp_path: Path) -> None:
    candidate = _snapshot(tmp_path, "cand", {"app.py": "fixed\n"})
    with pytest.raises(SkillEvalError, match="candidate"):
        run_host_check(tmp_path / "none", argv=["true"], codex_binary=_fake(tmp_path))
    (tmp_path / "taken").mkdir()
    with pytest.raises((SkillEvalError, FileExistsError)):
        run_host_check(
            tmp_path / "taken",
            argv=["true"],
            codex_binary=_fake(tmp_path),
            snapshot=candidate[0],
            snapshot_sha256=candidate[1],
        )


def test_cli_check_exit_code_follows_the_command(tmp_path: Path) -> None:
    from skilleval.cli import main

    fake = _fake(tmp_path)
    overlay = _snapshot(tmp_path, "overlay", {"tests/check.py": CHECK})
    for name, text, code in (("base", "bug\n", 1), ("fixed", "fixed\n", 0)):
        bundle, digest = _snapshot(tmp_path, name, {"app.py": text})
        arguments = [
            "native", "check", "--codex-binary", str(fake), "--snapshot", str(bundle),
            "--snapshot-sha256", digest, "--overlay", str(overlay[0]),
            "--overlay-sha256", overlay[1], "--output", str(tmp_path / f"{name}-cli"),
            "--", sys.executable, "tests/check.py",
        ]  # fmt: skip
        assert main(arguments) == code
        stored = json.loads((tmp_path / f"{name}-cli/host-check.json").read_text())
        assert stored["argv"] == [sys.executable, "tests/check.py"]
