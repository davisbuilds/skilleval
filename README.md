# skilleval

Find out whether the agent skills you keep installed earn the context they
consume and change outcomes on your own work.

Skilleval is a local-first evaluation toolkit for people choosing, maintaining,
or studying agent skills. It compares the same agent with and without skills on
tasks taken from real work, preserves each attempt, and reports outcomes
alongside tokens, cost and time.

**Status: experimental, and changing direction.** As of 2026-12-08 the project
is moving to a staged design: a no-cost inventory of what each installed skill
costs and whether it activates, then a comparison of a whole installed stack
against none and against an inert stack, then single-skill follow-ups. It is
also moving execution onto a maintained runner instead of its own. The
[decision record](docs/project/DECISIONS.md) owns that design and the three
checks that precede any build; the [roadmap](docs/project/ROADMAP.md) owns the
sequence. No skill comparison has been completed, so nothing here establishes
that a skill helps. The sections below describe the existing tooling, most of
which is frozen or on hold.

## What it does

- **Freeze the comparison.** Capture task context and complete skill packages;
  pin the model, harness, environment, prompt difference, and budget policy.
- **Validate the task environment.** Run baseline/reference checks in fresh VMs;
  keep known failures, skipped coverage, and missing capabilities visible.
- **Retain what happened.** Preserve prompts, outputs, file changes, failures,
  retries, usage, and cleanup evidence in separate records.
- **Grade outcomes.** Combine task-specific executable observations with static
  or investigative semantic judgments, citations, and unresolved verdicts.
- **Compare quality and consumption.** Link delivered artifacts and judgments
  with task-agent usage, conditional cost estimates, and timing. Keep judge spend
  separate and missing telemetry unknown.

For specification-to-implementation comparisons, the explicit
[agent-assisted synthesis pipeline](docs/system/SYNTHESIS.md) investigates selected
retained evidence and produces a local results view. It records the agent's
analysis and invocation provenance, keeps canonical accounting separate, and
routes only material residual questions to the operator.

Research/document tasks can use [host-native Codex research](docs/system/RESEARCH.md)
with a selected installed binary, native auth and fresh context. Imported code
execution uses native Codex in fresh smolvm guests and a bounded host inference
gateway. Judges and synthesis also support
[Claude Code subscription / Opus](docs/system/CLAUDE-JUDGES.md), with the native
client on the host and investigation tools confined to a fresh VM. The selected skill is the treatment; ordinary task
context and capabilities stay comparable. Natural discovery and explicit
invocation are separate treatments. See the [vision](docs/project/VISION.md) for
the comparison principles and [roadmap](docs/project/ROADMAP.md) for priorities.

## Start locally

Use a source checkout with Python 3.12+ and [uv](https://docs.astral.sh/uv/) 0.9.17+.
For development checks, also use Node from `.node-version`:

```sh
uv sync --locked
npm ci --ignore-scripts
uv run skilleval --help
scripts/check
```

The deterministic gate runs lint, format checks, the comment ratchet
(`scripts/check_comments.py`), type checks, tests, and whitespace checks. It
does not launch VMs, read credentials, or call models. Tests run in
parallel through pytest-xdist with one worker per CPU; set `PYTEST_WORKERS` to a
count, or to `0` to run them serially in one process. Native execution
has been exercised on Apple Silicon macOS with Linux ARM64 guests; this is not a
claim of runtime portability. Windows is unsupported. See
[environment requirements](docs/system/ENVIRONMENT.md).
The installed CLI and [local results view](docs/system/RESULTS.md) use packaged
assets and do not need Node. The UI's browser checks are explicit development
commands, outside the ordinary gate.

Hosted CI runs the deterministic gate and package build on Linux and macOS, plus
workflow auditing and full-history secret scanning. See the
[repository and CI policy](docs/project/GIT_HISTORY_POLICY.md) for required checks
and review expectations.

### Try an offline example

This small authored review fixture demonstrates evidence capture and packet
preparation. It requires no model account or VM. Run once with fresh output paths:

```sh
uv run skilleval storage init
experiment_dir="$(uv run skilleval storage path experiments quickstart-v1 --plain)"
mkdir "$experiment_dir"
uv run skilleval import-review examples/review/legacy --case demo \
  --output "$experiment_dir/evidence" > "$experiment_dir/receipt.json"
uv run skilleval inspect "$experiment_dir/evidence"
uv run skilleval review prepare "$experiment_dir/evidence" \
  --output "$experiment_dir/review"
```

Run data belongs outside source checkouts; the [storage reference](docs/system/STORAGE.md)
explains locations, experiment classes and retirement, retained native sessions,
and preview/apply cleanup. Use its [closeout routine](docs/system/STORAGE.md#closeout-routine)
when finishing runs or removing merged worktrees. Each attempt gets a new output
directory and disposable execution context, without creating a Git worktree.

Inspect the generated review packet and receipt. The original historical report
is retained separately from the task source; preparation does not run or grade an
agent. Keep the receipt's digest separately from its bundle, and use a new output
directory for each preparation. See [evidence boundaries](docs/system/ARCHITECTURE.md#evidence)
for the integrity and privacy limits.

## Run an evaluation

For host-native research, capture the research inputs and keep the task prompt
in an explicit file, then run:

```sh
uv run skilleval native research FROZEN_RESEARCH_INPUT \
  --sha256 INPUT_MANIFEST_SHA256 --prompt TASK_PROMPT_FILE \
  --codex-binary /absolute/path/to/codex --model SELECTED_MODEL \
  --output FRESH_RUN_DIRECTORY
```

This uses native subscription auth, high reasoning and live web search by
default, without a custom gateway, catalog, VM image or VM preflight. It creates
fresh homes and a work directory outside the development workspace, keeping
ambient instructions, memories, plugins, apps and unrelated skills out of context
discovery. The host workspace-write profile permits network access and uses
on-request approvals with native automatic review. Fresh context is not full
host read isolation; system and managed policy still applies. Native receipts
retain observed settings and coverage limits, and deterministic tests do not
establish live capability. See [research execution](docs/system/RESEARCH.md) and
[paired host plans](docs/system/STUDIES.md#host-native-research-plans).

VM evaluation requires explicit local setup: a pinned smolvm runtime,
a prepared dependency image, a compatible Codex binary and model catalog, and a
selected existing host login. These are not supplied by the offline example.
The native profile defaults to `gpt-6.1-sol` with high reasoning. Tasks can select
another model and supported effort from an explicitly hash-pinned Codex catalog;
[study plans](docs/system/STUDIES.md) freeze the same selection for both arms.
Observed harness versions and exact execution identities are retained per run.
VM research tasks can explicitly enable [native web search and research judgments](docs/system/RESEARCH.md)
through that subscription-backed route; existing VM runs default to offline.

1. [Capture and validate a task package](docs/system/TASKS.md). Preserve the task's
   ordinary context and declare unsupported environment capabilities.
2. [Prepare the runtime and inference route](docs/system/ENVIRONMENT.md), using
   the [Python](environments/python-review/README.md) or
   [Node debugging](environments/node-debugging/README.md) image recipe and
   [gateway contract](docs/system/GATEWAY.md).
3. [Freeze and run a development study](docs/system/STUDIES.md). New plans compare
   explicit skill use with the same task without that skill; every attempt is kept.
4. [Collect and check artifacts](docs/system/REPAIRS.md), then record a separate
   semantic judgment using the applicable review, repair, or document rubric.
5. [Inspect the comparison](docs/system/TASKS.md#inspect-quality-and-consumption),
   including delivered files, citations, failures, and
   [usage/cost/time accounting](docs/system/ACCOUNTING.md).

The shared writable-file engine is named `repair` in CLI records; `artifact` is
its command alias, and task packages distinguish repair and document families.
CLI `--help` and `schema KIND` own the exact interfaces. JSON data goes to stdout,
diagnostics to stderr. Exit codes are 0 for success, 1 for a partial/failed
qualification, 2 for invalid input or an operational error, and 130 for interruption.

## Examples and limits

| Example | What it exercises | What it cannot establish |
| --- | --- | --- |
| [Review calibration](examples/calibration/review-v1) | Supported/unsupported findings, duplicates, coverage, and unresolved judgments | Representative review difficulty or independent label truth |
| [Receipt-admission repair](examples/repair/receipt-admission) | Captured repository context, exact edits, baseline/reference controls, and semantic assessment | Broad environment coverage or a skill effect |
| [Completed-session debugging](examples/repair/completed-sessions) | A real Node/SQLite repair, complete diagnosing-bugs skill, ordinary environment checks, and incomplete-repair controls | Concealed-cause discovery, exhaustive correctness, or a skill effect |
| [Product-page writing](examples/document/product-page) | A public product source, complete upstream skill, document checks, and semantic criteria | Conversion gains or a representative writing population |
| [Judge reliability](docs/system/RELIABILITY.md) | Repeat, order, and within-packet perturbation controls | General judge reliability or prompt-injection resistance |

A completed run is an execution observation. A recorded judgment is an assessment
with an audit status. Neither is automatically a correctness claim. Small exposed
controls and single pairs cannot rank skills; representative tasks, independent
audit ([fresh-session review](docs/project/MEASUREMENT.md#independent-review)),
repeats, and uncertainty analysis are still required.
Use the [measurement workflow](docs/project/MEASUREMENT.md) to ground acceptance
in real work and declare provisional criteria and gaps for exploratory pairs.
Independent grader validation and a prespecified comparison design are required
before scored or general effectiveness claims.

Imported code runs inside the guest. Credentials stay on the host behind the
bounded inference gateway. Prompt restrictions are not command-level enforcement,
and a changed runtime/image/source identity invalidates prior admission. Use the
[recovery and retention procedure](docs/system/ENVIRONMENT.md#recovery-owns-the-whole-vm)
for interrupted runs. Never publish raw task captures or traces without reviewing
them: they can contain private code and context even when stored under `.local/`.

## Contributing

Focused fixes, documentation improvements, and grounded evaluation proposals are
welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md), the
[architecture](docs/system/ARCHITECTURE.md), and the
[backlog](docs/project/BACKLOG.md). [AGENTS.md](AGENTS.md) contains the working
agreements and documentation map for coding agents.

Python owns the CLI, execution contracts, evidence, and grading. The TypeScript
[local results view](docs/system/RESULTS.md) shows attributed conclusions, retained
excerpts and only material questions needing human judgment. Responses are saved
separately from original judgments. The pi adapter is later work. Interfaces are provisional; no stable
release or package-registry publication is claimed.

## License and sources

Original project work is licensed under [Apache-2.0](LICENSE). The adapted
OpenBench gateway and associated adapted tests retain their
[MIT notice](src/skilleval/_vendor/OPENBENCH_LICENSE); [NOTICE](NOTICE) records
that boundary. Captured tasks and skill packages keep their own licenses.

The design draws on Tessl, SkillsBench/BenchFlow, Harbor, Anthropic's skill-creator,
adewale's skill-eval-harness, gstack, Dojo, OpenBench, and Engram, alongside the
skill-evaluation papers and runtime/harness references in the
[source register](docs/project/SOURCES.md). That register distinguishes copied
implementation, independent design adoption, and candidates for future use.
