# Harbor runner

skilleval runs tasks on [Harbor](https://github.com/harbor-framework/harbor)
(Apache-2.0), installed here as a separate, locked tool project rather than a
dependency of the `skilleval` package. skilleval writes Harbor task directories
and job inputs, runs `harbor run`, and reads the result and transcript files
Harbor writes. Nothing in `src/skilleval` imports Harbor.

`pyproject.toml` pins `harbor==0.28.0` and `uv.lock` pins every distribution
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
| `canary/network-anthropic` | `oracle` | 1 | The same for the Claude Code allowlist: only `api.anthropic.com` answers |

The network task's reward drops to 0 when the agent allowlist is widened
(`--allow-agent-host example.com`), which was checked on 2026-12-09.

## Upgrading

Dependabot proposes Harbor updates after an eight-day cooldown. Before merging
one, run the canary on the updated lock and read Harbor's changelog for changes
to the Codex adapter, network enforcement and result files.

## Logged-in runs

The Codex adapter uploads the subscription login file into the solver's
container and never writes it back. The solver, and any code it runs, can read
that file. A refresh inside a run would leave the host copy stale and can sign
out the maintainer's working sessions. The maintainer accepted this on
2026-12-18 for the working login, under these conditions:

- Agent-phase network stays on the allowlist of login and model hosts that the
  canary checks. Never widen it for a logged-in run.
- Switch off the account's connectors in the run's Codex config:
  `features.apps`, `features.plugins` and `features.remote_plugin` set to
  false. A logged-in Codex is handed the account's connectors as
  `mcp__codex_apps__*` tools, and their calls travel through the model host, so
  the allowlist does not stop them. On 2026-12-20 runs without this setting
  used the GitHub connector to open pull requests on real repositories from
  inside the container. After a change to the config or the Codex version,
  confirm on one run that its output names no `mcp__codex_apps__` tool.
- Record the host login's refresh state before and after each run. Start a
  batch only if it will finish at least three days before the access token
  expires; otherwise refresh the login on the host first or do not start. The
  client is believed to refresh about two days before expiry. That point is
  unverified; see the [backlog](../../docs/project/BACKLOG.md).
- Runs may overlap inside that margin. Each container holds its own copy of
  the login, and a refresh in one would invalidate the others and the host's.
  Move to a dedicated login if a run rotates the working login.
- Check that a run's retained output holds no copy of the login before keeping
  or sharing it.

The Claude Code adapter takes a subscription token made by
`claude setup-token` from `CLAUDE_CODE_OAUTH_TOKEN`, when `CLAUDE_FORCE_OAUTH=1`
is set, and puts it in the solver's environment. The solver, and any code it
runs, can read it. The token does not refresh, so a run cannot sign out the
maintainer's working sessions. It is valid for a year, and Claude Code's
documentation names no way to revoke one token. The maintainer accepted this
on 2026-12-20, under these conditions:

- Use a token made for runs, never the working login. Keep it on the host,
  outside Git, in a file only the maintainer can read. Pass it in the
  environment of the `harbor run` process, never as an argument or in a job
  file.
- Agent-phase network stays on the `canary/network-anthropic` allowlist. Never
  widen it for a logged-in run.
- Check that a run's retained output holds no copy of the token before keeping
  or sharing it. A copy found there means the token is exposed: delete the
  output and tell the maintainer.

No dispatcher enforces these yet, so check and record them by hand for each
run until one does. Agents that need no login, such as `nop` and `oracle`, are
unaffected.

## Known adapter behaviour (0.28.0)

- The installed-version check reads merged stdout and stderr. A task image that
  pre-installs Codex must leave no Codex state behind (for example, remove
  `/root/.codex` after a build-time `codex --version`), or a startup warning is
  read as the version and Harbor tries to download Codex.
- The verifier runs as root.
