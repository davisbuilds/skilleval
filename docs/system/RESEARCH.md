# Research tasks and judgments

> **Frozen** by [DR-2026-12-04](../project/DECISIONS.md#dr-2026-12-04-single-skill-v0-before-platform-breadth):
> bug fixes only until its revisit trigger is met.

Research can use the host-native `codex-host-research-v1` profile or the retained
VM route. Both collect writable document outputs. Research questions and
task-specific acceptance criteria remain separate inputs; selecting a route does
not establish task quality or skill effectiveness.
The [execution registry](ARCHITECTURE.md#runtime-and-harness) owns route
capabilities and the host Codex baseline settings; it does not select a model or
add qualification requirements.

## Host-native research

`skilleval native research` runs the explicitly selected installed Codex binary
through ordinary `codex exec --json` and subscription authentication. It requires no
custom inference gateway, model catalog, VM runtime, image or VM preflight.
Select the model explicitly; reasoning defaults to `high`, the deadline to 1800
seconds, and live web search to enabled. `--no-web-search` disables search for
that run. Keep model, effort, search policy and time budget equal across arms.

```sh
uv run skilleval native research FROZEN_RESEARCH_INPUT \
  --sha256 INPUT_MANIFEST_SHA256 --prompt TASK_PROMPT_FILE \
  --codex-binary /absolute/path/to/codex --model SELECTED_MODEL \
  --output FRESH_RUN_DIRECTORY
```

The optional `--auth-file` selects an existing native authentication file;
otherwise the runner locates the owner's native Codex auth. The fresh
`CODEX_HOME` links that file so native refresh remains owned by Codex. The
collector excludes the credential store from retained evidence. This route does
not install or change the owner's global configuration.

Each run gets fresh `HOME`, `CODEX_HOME` and work directories outside the
development workspace. Only the captured task and selected treatment enter that
context; global workspace instructions, memories, plugins, apps and unrelated
skills are excluded from context discovery. The native profile uses host
`workspace-write` with network access, `on-request` approvals and the automatic
approval reviewer, default service tier and pragmatic personality. System and
managed policy still applies. Fresh homes establish context hygiene, not full
host filesystem read isolation or a VM boundary. Use the VM route for imported
code execution.

The runner retains requested configuration and native effective-settings
observations. Completion requires matched native model, reasoning and permission
readback; missing or overridden settings leave a partial execution record. Service
tier and full hosted-search configuration are requested settings, not independently
observed provider guarantees. The implementation's native
auth-link behavior follows the reviewed official Codex 0.172.0
[file storage](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/login/src/auth/storage_file.rs)
and [commit locking](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/login/src/auth/storage_commit.rs)
paths. Those source references do not establish equivalence to a selected binary
or a successful live run.

Supply `--skill-bundle` and `--skill-sha256` together to make the pinned skill
available; omit both for the absent arm. The direct command preserves the supplied
prompt. Paired [study plans](STUDIES.md) freeze the explicit skill invocation and
each arm's prompt. Initially host studies accept unpackaged `repair` snapshots
for research/document output only. Packaged executable tasks keep their VM
environment-validation path.

The raw exec JSONL stream, native persisted session files, final text and
collected files remain distinct observations. Rollout metadata can report a
paginated history format; the runner retains those files without calling a
thread-read API or fetching history pages. Retrieval coverage remains unknown,
including missing or truncated retrieval details. There is no RPC transcript,
gateway request ledger or independent billing measurement.
See [ACCOUNTING.md](ACCOUNTING.md) and [STORAGE.md](STORAGE.md).

The artifact envelope remains compatible with retained document/report readers.
The ordinary `artifact collect` route accepts the host-native cleanup receipt
and collected files; it does not require a VM recovery ticket for this profile.
This does not add a host-native judge: existing Codex VM and Claude judge routes
remain unchanged. Prepare, run and record assessments through their existing
contracts.

## VM native search

Add `--web-search` to `skilleval native qualify`. For a paired study, set
`"web_search": true` in the study spec before freezing the plan. The setting
applies to both arms and every attempt. The default is disabled, including when
reading older plans. Changing it requires a new plan.

Search uses Codex's native hosted tool and the existing host-selected ChatGPT
login. No separate search API key is required. The VM still has no external
network access, host credentials, or host configuration. Local shell commands
remain inside the existing solver boundary. Hosted search happens at the model
provider, through the fixed inference gateway.

The default catalog selects Responses Lite, which does not admit
hosted web search. Opting in derives a guest catalog with `use_responses_lite`
disabled for the selected model and uses regular Responses at the same fixed
upstream. The explicitly selected model, reasoning effort and native tool mode are preserved. The
original catalog remains unchanged; the native receipt records the source and
effective catalog identities and the adaptation. Existing offline runs retain
their original catalog and transport defaults. [GATEWAY.md](GATEWAY.md) owns the
protocol and credential boundaries.

This flag currently supports Codex tasks and investigative research judges.
Claude can assess supplied research evidence with search disabled; a Claude
native-search route needs its own capability qualification.

## Select a research assessment

Use the ordinary artifact collection/check workflow, then select these fields
in a document assessment spec:

```json
{
  "assessment_kind": "document",
  "rubric_profile": "research-v1",
  "investigation": true,
  "web_search": true,
  "tool_evidence_policy": "execution-context-v3"
}
```

This fragment supplements the exact task, result and mechanical-check references
required by `skilleval schema document-assessment-spec`. Prepare it with
`skilleval artifact prepare-assessment`, then `capture` the packet directory into
a fresh input snapshot whose digest matches the prepared `input_digest`.
Run that snapshot and prepared prompt using judge mode,
the investigative policy and `--web-search`; then record the assessment. The
recorder requires the executed web-search policy to match the prepared packet.
Static assessment and other document profiles cannot opt into web search.

The five criteria are factual support, coverage, reasoning and applicability,
uncertainty and limits, and usefulness. Each returns satisfied, violated or
unresolved with reasoning and retained evidence citations. Requirement-level
judgments can additionally bind a task's frozen acceptance map. Existing document
and specification profiles keep their original schemas and packet bytes.

The judge checks consequential uncited claims as well as citations. It may use
native search to verify source support, find counterevidence and investigate
omissions. It records consulted URLs, relevant excerpts and access limitations
under the retained investigation directory. A source stating something is distinct
from establishing its truth or applicability. Valid alternatives and warranted
inconclusion remain acceptable; more citations or longer reports earn no credit
by themselves. See [CALIBRATION.md](CALIBRATION.md) for authored control cases and
the limits of structural validation.

## Evidence and accounting limits

The VM route retains raw app-server records, canonical events and native session
rollouts; the host route retains raw exec events and native persisted sessions.
These contain the search actions and citation metadata each client exposes.
Research assessment packets include bounded web-action observations, with
omission/truncation limits.
These records can establish observed queries, page openings and reported sources;
they are not an exact transcript of every page passage supplied by hosted search.

The judge's source excerpts and notes are model-authored investigation artifacts,
not authenticated page captures. Citation validation establishes retained-file
identity and line ranges, not the truth of those notes. Preserve inaccessible
sources and unresolved claims. A judge can resolve claims from content it actually
inspects; lack of a full authenticated capture alone is not an evidence failure.
Later verification can encounter a changed page;
record that distinction rather than retroactively changing the original evidence.

Within each pair, runs use the same model, effort, search setting, context and
budget policy. A comparison across models uses separately frozen studies sharing
the task and skill inputs; compare ON minus OFF within each model before
describing differences between models. One pair per model does not establish a
model-specific skill effect. Run them close together and retain their order and times. The live web
and provider retrieval can still differ between attempts; this is a limit on
reproducibility, not a reason to silently supply one arm's results to the other.

Native token and time accounting still applies. Model-token API-equivalent
estimates exclude unobserved hosted-search charges and do not establish actual
subscription costs. Judge consumption remains separate. [ACCOUNTING.md](ACCOUNTING.md)
owns the price and telemetry contract.

## VM route qualification

`uv run python scripts/qualify-research.py --help` describes the explicit runtime,
image, catalog, auth and fresh output inputs. The control exercises native search,
page opening, a subsequent local tool call, report collection, mechanical checks,
and a web-enabled research judge with retained records and VM cleanup. Ordinary
tests and `scripts/check` never launch this workflow or read credentials.

This small authored control qualifies the execution and recording path. It does
not establish independent grader reliability or represent a skill ON/OFF study.
Choose the real research question and its task-specific criteria separately.
It supplies no qualification for the host-native profile. Ordinary deterministic
tests cover host orchestration without a live model call; live native capability
and effective context still require separately retained execution evidence.
