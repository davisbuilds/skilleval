"""Check a Harbor install against the behavior skilleval relies on.

Run from the repository root:

    uv run --project tools/harbor --locked python tools/harbor/canary.py \
        --jobs-dir /absolute/new/directory --docker-context colima-skilleval
"""

import argparse
import importlib.metadata
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tomllib

HERE = pathlib.Path(__file__).resolve().parent
EXPECTATIONS = (
    ("fix", "nop", 0.0),
    ("fix", "oracle", 1.0),
    ("network", "oracle", 1.0),
    ("network-anthropic", "oracle", 1.0),
)


def pinned_version() -> str:
    project = tomllib.loads((HERE / "pyproject.toml").read_text())
    (requirement,) = [d for d in project["project"]["dependencies"] if d.startswith("harbor==")]
    return requirement.removeprefix("harbor==")


def trial_reward(job_dir: pathlib.Path) -> tuple[float | None, str | None]:
    trials = [p for p in job_dir.iterdir() if (p / "result.json").is_file()]
    if len(trials) != 1:
        return None, f"expected one trial, found {len(trials)}"
    result = json.loads((trials[0] / "result.json").read_text())
    if result.get("exception_info"):
        return None, str(result["exception_info"])[:300]
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    if "reward" not in rewards:
        return None, "no reward recorded"
    return float(rewards["reward"]), None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--jobs-dir", required=True, type=pathlib.Path)
    parser.add_argument("--docker-context", required=True)
    args = parser.parse_args()
    jobs_dir = args.jobs_dir
    if not jobs_dir.is_absolute() or (jobs_dir.exists() and any(jobs_dir.iterdir())):
        parser.error("--jobs-dir must be an absolute path to a new or empty directory")

    expected = pinned_version()
    installed = importlib.metadata.version("harbor")
    harbor = shutil.which("harbor")
    if installed != expected or harbor is None:
        error = f"harbor {installed} installed, {expected} pinned"
        print(json.dumps({"ok": False, "error": error}))
        return 1

    env = {**os.environ, "HARBOR_TELEMETRY": "0", "DOCKER_CONTEXT": args.docker_context}
    rows = []
    for task, agent, want in EXPECTATIONS:
        job = f"canary-{task}-{agent}"
        log = jobs_dir / f"{job}.log"
        jobs_dir.mkdir(parents=True, exist_ok=True)
        with log.open("w") as handle:
            code = subprocess.run(
                [
                    harbor,
                    "run",
                    "-p",
                    str(HERE / "canary" / task),
                    "-a",
                    agent,
                    "-o",
                    str(jobs_dir),
                    "--job-name",
                    job,
                    "-n",
                    "1",
                    "-k",
                    "1",
                    "-r",
                    "0",
                    "-y",
                ],
                env=env,
                stdout=handle,
                stderr=subprocess.STDOUT,
                check=False,
            ).returncode
        job_dir = jobs_dir / job
        reward, error = trial_reward(job_dir) if job_dir.is_dir() else (None, "no job")
        rows.append(
            {
                "task": task,
                "agent": agent,
                "expected": want,
                "reward": reward,
                "exit_code": code,
                "error": error,
                "ok": code == 0 and reward == want,
            }
        )

    summary = {
        "ok": all(r["ok"] for r in rows),
        "harbor": installed,
        "docker_context": args.docker_context,
        "checks": rows,
    }
    (jobs_dir / "canary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
