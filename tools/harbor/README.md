# Harbor runner

skilleval runs tasks on [Harbor](https://github.com/harbor-framework/harbor)
(Apache-2.0), installed here as a separate, locked tool project rather than a
dependency of the `skilleval` package. skilleval writes Harbor task directories
and job inputs, runs `harbor run`, and reads the result and transcript files
Harbor writes. Nothing in `src/skilleval` imports Harbor.

`pyproject.toml` pins `harbor==0.27.0` and `uv.lock` pins every distribution
hash, under the same seven-day release quarantine as the rest of the repository.

```sh
uv sync --project tools/harbor --locked
HARBOR_TELEMETRY=0 uv run --project tools/harbor --locked harbor --version
```

Always set `HARBOR_TELEMETRY=0`; Harbor reports usage by default.

## Container engine

Runs need a Linux Docker engine whose kernel supports nftables `fib`, which
Harbor's egress sidecar uses for `allowlist` and `no-network` modes. The
maintainer uses a dedicated Colima profile (`vz`, virtiofs) that mounts only the
active experiment directory, with `autoActivate: false` so starting it does not
change the stored default Docker context. Select it per command with
`DOCKER_CONTEXT`.

## Canary

Run the canary after any Harbor, engine or profile change, before relying on
the new setup. It needs no model account and makes no model calls.

```sh
uv run --project tools/harbor --locked python tools/harbor/canary.py \
  --jobs-dir /absolute/new/directory --docker-context CONTEXT
```

It refuses to run when the installed Harbor differs from the pin, then checks:

| Task | Agent | Expected reward | Shows |
| --- | --- | --- | --- |
| `canary/fix` | `nop` | 0 | The verifier fails an unchanged task |
| `canary/fix` | `oracle` | 1 | The reference solution and verifier work |
| `canary/network` | `oracle` | 1 | During the agent phase only the allowlisted login and model hosts answer; the verifier phase has no network |

The network task's reward drops to 0 when the agent allowlist is widened
(`--allow-agent-host example.com`), which was checked on 2026-12-09.

## Upgrading

Dependabot proposes Harbor updates after an eight-day cooldown. Before merging
one, run the canary on the updated lock and read Harbor's changelog for changes
to the Codex adapter, network enforcement and result files.

## Known adapter behaviour (0.27.0)

- The Codex adapter uploads the subscription login file into the container and
  never writes it back. A refresh inside a run would leave the host copy stale.
  The solver can read that file.
  Until the AGENTS.md credential guardrail is amended, run only agents that need
  no login, such as `nop` and `oracle`.
- The installed-version check reads merged stdout and stderr. A task image that
  pre-installs Codex must leave no Codex state behind (for example, remove
  `/root/.codex` after a build-time `codex --version`), or a startup warning is
  read as the version and Harbor tries to download Codex.
- The verifier runs as root.
