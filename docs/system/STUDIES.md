# Development study orchestration

The study controller runs explicit native review, repair, and document comparisons while
independent grader audit remains pending. It never grants scored admission or
converts an execution status into a correctness score. Judge reliability controls and native
assessment recording remain separate workflows.

For a specification followed by fresh vanilla implementation, use the bounded
[handoff workflow](HANDOFFS.md). It binds an explicitly selected writer artifact
to its original baseline and records stage and combined consumption separately
from semantic quality and judge overhead.

New plans default to explicit-use ON/OFF. Schema-1 plans retain natural availability;
schema-2 plans retain their declared invocation policy. Both older versions remain
review-only. Schema-3 and -4 plans retain their fixed GPT-6.1 Sol/high model
route and catalog contract. Versions 1–4 reject model-selection fields added by schema 5; retained
bytes are never upgraded. Native usage normalization, optional conditional
pricing and descriptive efficiency reporting are implemented; the
[accounting contract](ACCOUNTING.md) states their semantics and remaining limits.
Live development verification on 2026-10-28 completed both arms, matched core
usage against broker receipts and observed the full ON skill body in the first
provider request. No execution status or efficiency difference establishes task
quality or skill benefit.

## Host-native research plans

Schema-6 plans select `"execution_profile": "codex-host-research-v1"` and an
explicit `codex_binary`. These freeze the installed binary and profile identity
instead of runtime, image and catalog inputs. Supply the model and effort
explicitly and select `"web_search": true` for live research. Both arms retain
the same model, effort, search capability and deadline; the controller freezes
the selected skill and prompt difference as for VM comparisons.

Host plans initially accept unpackaged tasks in writable-file mode (`repair`)
for research/document outputs. They reject VM/catalog/admission fields, broker
request budgets and packaged tasks. Packaged executable tasks keep their VM
environment-validation contract. Host plans use the existing exploratory
`legacy-unmapped` acceptance policy and do not acquire grader validity from
native execution.

`study run --auth-file` is optional for host plans and defaults to the owner's
native Codex auth. VM Codex plans still require an explicit auth file. Host
dispatch calls the [host research runner](RESEARCH.md#host-native-research),
which creates fresh host context for every attempt; it does not run VM preflight.
Planning records identities without launching Codex or reading credentials.
Native auth, permission, retrieval-coverage and accounting limits apply to every
attempt. Reports preserve the execution profile; do not pool host and VM runs as
if their capability and measurement boundaries were identical.

Versions 1–5 retain their VM routes and serialized meanings. Schema 6 is specific
to host research; it does not reinterpret an older plan or establish a
host-native judge. Existing assessment and report-selection workflows remain
separate from task execution.

## Freeze and execute a VM plan

`schema study-spec` owns the exact input contract. Start from
`examples/studies/development.template.json`, supplying frozen native task
snapshots, their separately retained digests, a captured skill bundle, and the
explicit runtime/image/catalog paths. Source images and task bundles stay outside
run directories. The common task brief is unchanged across arms. The native route
defaults to GPT-6.1 Sol/high and its pinned catalog. Optional `model`, `effort`,
and `catalog_sha256` select one model route for the entire study. An omitted
catalog digest selects the legacy pinned digest; a custom catalog must supply its
exact digest. Custom selections must be admitted by the selected catalog. Both
arms retain the same selection; use separate studies to compare models. The
observed Codex version remains in each outcome.
Duplicate task snapshots are repetitions, not independent task IDs.

VM research studies can set `"web_search": true` before preparation. The frozen
capability applies identically to both arms and every attempt; omitted/false
keeps native search disabled. Dispatch and readback reject a changed capability.
[RESEARCH.md](RESEARCH.md) owns the native route, evidence visibility and live-web
comparability limits.

```sh
set -eu
umask 077
uv run skilleval storage init
study_dir="$(uv run skilleval storage path experiments study-example-v1 --plain)"
mkdir "$study_dir"
uv run skilleval study prepare /path/to/private/study-spec.json \
  --output "$study_dir/study-plan.json"
uv run skilleval study run "$study_dir/study-plan.json" --sha256 PLAN_SHA256 \
  --output "$study_dir/run" --auth-file /explicit/host/auth.json --development
uv run skilleval study report "$study_dir/study-plan.json" --sha256 PLAN_SHA256 \
  --output "$study_dir/run"
```

Planning does not launch a VM or read credentials. It freezes prompt/task/skill
identities, runtime and control-source fingerprints, image identity, native
budgets, optional price schedule, retry limit, and expanded dispatch order. New
schema-5 plans freeze the model, reasoning effort and catalog digest alongside
each task's `mode` (`review` or `repair`), the skill name and each arm's exact
invocation:

- OFF (`absent`) receives the original task prompt without the selected skill.
- ON (`available`) installs the complete captured package and prefixes that prompt
  with `Use $skill-name for this task.` followed by a blank line.

This is an explicit request through the native harness, not a guarantee of
consultation or successful application. Missing read observations remain unknown;
explicit native injection can expose the complete body without a separate read.
The native receipt retains request-exposure observations independently of reads.
Selecting `natural-availability` keeps both prompts identical. Schema-1 plans
remain natural-availability comparisons and cannot acquire invocation or pricing
policies by reinterpretation; retain their original bytes and digests.
Schema-2 plans keep their existing invocation and pricing policies. Neither older
plan version can acquire a repair task by reinterpretation.

Document tasks use the same writable-file mode (`repair`) with a separate family
in the [task package](TASKS.md). Optional package references bind the task to its
baseline/reference environment-validation receipt; preparation and each dispatch
check that receipt against current execution identity. Existing unpackaged plans
remain readable and do not acquire validation retroactively.

Schema-4 and newer plans also freeze `acceptance_policy`. Prefer `mapped-acceptance-v1`
when repair/document acceptance criteria are ready to freeze, and supply each
task's `acceptance_map` and `acceptance_map_sha256`. Every mapped task must have a
matching package, environment validation and
[acceptance map](TASKS.md#operator-acceptance-maps). Preparation and
every dispatch, including retries, verify map bindings, field routes and attachment
bytes. A changed map or attachment requires a fresh preparation. These checks do
not authenticate a reviewer or establish semantic validity.

The default `legacy-unmapped` policy also supports exploratory pairs with
provisional criteria and declared coverage gaps. Its historical name does not
prohibit new exploratory runs. It is explicit in new plans/reports and cannot
select map references; exploratory execution does not establish assessed quality.
Plan versions 1–3 retain their historical meanings and reject new acceptance fields. Full maps
never enter task-agent prompts, snapshots or native-receipt expectations.
A separately selected semantic assessment can export the versioned requirement
allowlist to its judge packet; control labels and other operator metadata remain
withheld. See [requirement judgments](CALIBRATION.md#requirement-level-repair-and-document-judgments).
Operator dispatch/report metadata retains the policy and selected path/digest.
Readback, resume and reconciliation check dispatch metadata against the frozen
plan. The Markdown comparison also displays the policy and map references, with
validity explicitly unassessed.
Historical reporting uses the frozen references without requiring the external map
to remain readable; `inspect-acceptance` separately verifies its retained contents.
Existing check acceptance and judgment selection semantics do not change.
The review-mode development template selects `legacy-unmapped`; use packaged
repair/document tasks to select the mapped policy.

Task/repetition blocks are shuffled with the declared seed; each adjacent pair
has randomly ordered absent and available arms. Execution is sequential.

Preparation receipts, dispatch expectations and schema-5 reports retain the selected
model, effort and catalog digest. Readback checks those bindings; native receipts
must agree. Cost accounting uses the selected model identity, and a supplied
price schedule must cover that exact model. Missing rates or usage remain unknown.

An optional `price_schedule` is embedded in the study spec and frozen plan;
`null` leaves cost unknown. `schema price-schedule` owns its fields. The dated
[standard API scenario](../../examples/pricing/gpt-6.1-sol-standard-2026-10-28.json)
is an example input, not an observed charge or a claim about subscription billing.
Preserve its source, retrieval date and applicability limits when selecting it.

Retain the returned plan digest separately. Changed inputs or code require a new
plan. Before every attempt, including retries, the controller rechecks the frozen
inputs and current execution identity. If the spec includes an admission path and
digest, it also revalidates the seal at that boundary and checks the selected
runtime/image/catalog route. Existing admission seals cover only the legacy
model/effort/catalog selection; custom selections cannot use them. A bounded-control
seal still does not qualify a new task, grader or scored campaign. Omitting the seal is permitted only for explicit
development runs. There is no scored override or automated human-audit approval.

The preparation receipt reports reserved attempt and provider-request ceilings.
Each attempt has the native execution timeout and gateway limits. VM setup and
teardown have their existing individual limits; this does not impose a separate
whole-study wall-clock deadline or infer a token/currency budget from missing
provider telemetry. Output parent directories must already exist.

New study specifications default `native_timeout_seconds` to 1,800 seconds
(30 minutes), also the task ceiling. Preparation freezes the explicit deadline;
both arms use it and derive gateway lifetime with the native runner's separate
setup allowance and headroom. Setup cannot silently reduce the native budget:
insufficient remaining gateway lifetime refuses dispatch.
Older frozen plans keep their recorded value. Schema-1, -2 or -3 plans that omitted
the field retain the historical 600-second interpretation on readback; changing
the default does not upgrade their budget. Judge runs are separate and default
to a 900-second deadline. Changed budgets require fresh plans and applicable
environment evidence before another comparison.

`max_requests_per_attempt` defaults to an explicit emergency backstop of 1,024
and accepts values from 1 through 1,024. The 30-minute task deadline is the primary
execution limit; the request cap is not a task-calibrated efficiency budget.
Existing frozen plans retain explicit values and the historical missing-field
interpretation of 32, without rewriting their bytes. Native request-budget
diagnostics flow into the attempt summary: admitted provider calls, `request_limit`
refusals, retained observation count and any observer-cap failure are separate.
A configured quota stop does not become evidence of task correctness or skill
benefit. Missing diagnostics in older receipts remain missing.

## Attempts, interruption and recovery

One local controller holds a nonblocking process lock on a study output. Different
study outputs are not coordinated by a global scheduler. A complete dispatch
record is published and synced before native execution starts. Attempts have
separate fresh directories, never overwritten; retries consume the prespecified
per-cell limit and retain earlier failures. Unpublished temporary reservations
cannot have launched a VM and are not counted as attempts.

Host research uses native process-group teardown and disposable-context cleanup.
A completed host cleanup receipt is required to continue; VM recovery commands
do not apply to that profile. Inspect the recorded context path and owned native
process after an abrupt controller loss. There is no host-wide descendant-isolation
or automatic recovery claim.

For VM studies, SIGTERM or keyboard interruption stops further dispatch. A crashed controller
leaves its attempt unfinished, and resume refuses to silently repeat it. The
existing native recovery ticket owns VM cleanup. Stop the old controller, recover
any retained VM, then reconcile:

```sh
uv run skilleval qualification recover "/path/to/existing/native-attempt"
uv run skilleval study reconcile "$study_dir/study-plan.json" --sha256 PLAN_SHA256 \
  --output "$study_dir/run"
```

Reconciliation inspects terminal cleanup evidence without launching a VM or
reading credentials. It appends an outcome or a recovery sidecar; original native
evidence and earlier outcomes stay unchanged. Unknown elapsed time after a crash
stays null. Run the same `study run` command to continue eligible remaining cells.
Recovery still requires the original runtime/control-source identity. Neither the
lock nor reconciliation is a host-loss watchdog or automatic recovery service.

## Reporting and assessment policy

Primary comparisons always use the first attempt for each cell. A successful
retry cannot replace an earlier failure in that comparison. All later attempts,
unstarted cells and incomplete cleanup remain visible. Descriptive paired
efficiency differences use ON minus OFF and require clean completed first attempts
with matching non-null observed harness identities. Each token/time difference
requires its own complete observations; cost differences additionally require
identical frozen schedules. Missing values stay null. The legacy whole-attempt
elapsed difference includes infrastructure work; guest agent time and host stage
timings are separate observations, not interchangeable durations.

New `dispatch.json` records include optional `preflight_timings_seconds`:
`identity` measures a fresh runtime/control-source inventory, `inputs` measures
frozen input and selected environment-receipt validation, and `admission` appears
only when an admission seal is selected. `total` includes those phases and the
skill-name binding check. These are monotonic wall seconds; components are nested
inside the total. Plan decoding, dispatch-record publication and native execution
are outside this scope. A refused preflight does not publish an attempt record.
Legacy attempts without the field remain readable; missing timings are unknown.

Preparation and each dispatch reuse one fresh identity across the selected
validation cases. This reuse ends with the operation: retries, lifecycle create
and recovery still take fresh inventories. Dispatch checks existing environment
receipts; it does not rerun their task suites. Preflight diagnostics remain
separate from solver efficiency and the existing whole-attempt elapsed time.
See [launch timings](ENVIRONMENT.md#launch-verification-and-timings) for the
subsequent VM setup phases.

The operational ledger includes every recorded attempt, including failures,
unfinished attempts and retries. It reports known subtotals and unknown counts;
an incomplete subtotal is not a total. Different schedules remain separate, and
unstarted cells are not zero-cost observations. See [accounting](ACCOUNTING.md)
for native/provider reconciliation, cache limitations, pricing and timing scopes.

Artifact checks and explicitly selected repair/document assessments can be attached
with `--outcomes "$study_dir/outcomes-selection.json" --outcomes-sha256 DIGEST`
to the same study report command; see [repair reporting](REPAIRS.md).
Add `--review-output "$study_dir/comparison.md"` to write a fresh Markdown index of delivered
files, judgments, and consumption; see [readable comparisons](TASKS.md#inspect-quality-and-consumption).
Audit-backed task quality, scalar quality differences and uncertainty are not
estimated. Native completion, a skill read, a parseable judgment or a stable judge
is not correctness or skill benefit.
Historical audit packets remain frozen; the earlier tiny-control audit is no
longer an active prerequisite after task realignment. Before scored studies, extend admission to
the actual task/treatment/dispatch route, resolve independent grader validation,
and freeze duplicate/severity/coverage and assessment-selection policies. Known
defect probes do not measure exhaustive review recall.

The [repair workflow](REPAIRS.md) binds the corresponding task contract to collected
source bytes, scopes edits, and checks a candidate in a separate offline VM.
Checking remains an explicit operation outside the study's task-agent loop; its
results and optional native judgments are linked without overwriting native
outcomes. Judge consumption stays separate; pending audit remains explicit.
The [candidate register](../project/PILOT-CANDIDATES.md) records the selected
completed-session debugging task and proposed expansion. One exposed engineering
task does not establish a representative evaluation population.
