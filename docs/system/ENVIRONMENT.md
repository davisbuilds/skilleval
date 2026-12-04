# Environment admission and recovery

> **Frozen** by [DR-2026-12-04](../project/DECISIONS.md#dr-2026-12-04-single-skill-v0-before-platform-breadth):
> bug fixes only until its revisit trigger is met.

Environment admission binds a set of observed controls to exact local inputs.
It covers the bounded native control route, not a scored study, a calibrated
grader, skill consultation, or longer review workloads. Each underlying probe
continues to report `admitted: false`; only the separate admission command can
assemble and check the required evidence.

The [native development runner](NATIVE.md) shares this lifecycle and records its
own complete workload evidence. `native qualify` never consumes a bounded seal
as permission for scored work, and successful reviews or judges do not expand
that seal's scope. Admission and active lifecycle recovery retain exact full-source
identity checks. Completed task-environment evidence has the narrower reuse
contract below; preserve every original evidence generation.

## Identity and invalidation

Admission requires new offline task, authenticated native, and adversarial
lifecycle receipts. Each captures the same host, complete unpacked smolvm
distribution, and relevant control source identities before execution and checks
them again afterward. The distribution includes the launcher, binaries,
libraries, guest agent root filesystem, and disk templates. Symlinks in the
guest root filesystem are inventoried as link text and never followed into host
files. Sparse templates use a fingerprint of their logical size, allocated
extent offsets, and allocated bytes; even allocation-layout changes invalidate
the evidence conservatively.

The task evidence, image archive, reconstructed Git workspace, commands, catalog,
observed harness version, model/effort, gateway, rendered guest configuration,
and retained evidence artifacts must agree. The exact observed Codex version is
bound even when a newer stable minor or patch version is eligible for fresh
qualification. Old receipts missing these captures remain historical evidence;
they cannot be upgraded by assigning current hashes afterward.

This is a trusted local operator and filesystem evidence boundary. Hashes detect
changes relative to a retained digest; they are not signatures or proof against
an operator who can replace both evidence and its expected digest. These opt-in
controls currently require the complete source checkout and unpacked runtime.
They do not claim installed-wheel or cross-host runtime qualification.

## Completed task-environment readiness

Schema-2/3 [task validation](TASKS.md#readiness-reuse-and-invalidation) separates the
conditions executed in the VM from current host interpretation. Its execution
contract binds image and frozen case identities, execution profile, ordered
cases/lanes, case IDs/roles, lane IDs, argv and deadlines. Each shared-case receipt retains both
the full original identity and a named `task-environment-v1` readiness projection
covering the runtime/host, controller Python implementation/version, and applicable
execution sources.

`ENVIRONMENT_SOURCES` in `identity.py` owns the common source footprint:
`task_environment.py` executes the validation route; `task_transfer.py` prepares
and transfers frozen files; `task_validation_guest.py` supervises commands;
`native_process.py` owns shared pipe collection and transfer-path bounds;
`lifecycle.py`, `qualification.py` and `evidence.py` own VM configuration,
launch/cleanup, image inspection and byte verification. `solver-isolated-v1` also
binds `solver_boundary.py`, including identity, filesystem/dependency projection
and namespace teardown. `native-root-v1` keeps its separate execution profile.
These are conservative whole-module fingerprints: unrelated edits within a named
module still require execution. There is no per-function semantic cache.

Independent `lane-v1` execution uses a fresh lifecycle per check and the
`task-environment-lanes-v1` projection, which additionally binds
`lane_validation.py`. Schema-3 aggregates reference each original execution;
there is no invented single full identity for a mixture of reused/new lanes.
`lane_readiness.py` interprets and selects retained observations; current readers
recheck its contracts instead of treating its source hash as a VM dependency.
The shared-case executor refactor changes its whole-module fingerprint once;
older evidence remains readable but requires fresh execution for current readiness.

Current parsers and expectations replay retained complete process evidence.
Briefs, grader/edit scope, explanatory prose, pricing and native reporting or
accounting do not change task-suite execution when the execution contract and
applicable source footprint agree. The [invalidation decision table](TASKS.md#readiness-reuse-and-invalidation)
owns the required rerun or replay. Original package bytes/digest remain required,
but their retired grading dependencies need not remain live; the selected package
and its inputs are fully validated. Original status and coverage disclosures stay
visible alongside the selected expectations and disclosures.

This reuse applies only to completed task-environment observations. Schema-1
receipts retain exact original package/full-identity requirements and need one
fresh schema-2 validation before using the narrower contract. Frozen study plans
still bind their full execution identity and may need a new plan. Active VM
cleanup/recovery and admission checks keep their existing full-identity guards.
No age-based expiry or persistent cache is introduced, and a reusable task receipt
does not establish general environment support, task quality or scored admission.

## Task capture and baseline fidelity

The [task-package contract](TASKS.md) makes these requirements explicit for repair
and document tasks. Its validation command runs declared checks in fresh offline
VMs and records expected exceptions, incomplete observations and coverage gaps.
Packaged development dispatch rechecks the selected validation and execution
identity. This is task-specific evidence, separate from scored runtime admission.

Qualify the task's ordinary commands separately from runtime isolation and checker
polarity. A source tree that imports successfully or passes one focused test can
still omit ordinary assets, historical objects or tool-dependent coverage. The
[receipt-admission example](../../examples/repair/receipt-admission/environment.md)
records a concrete baseline/reference comparison and its remaining limits.

Freeze source at an explicit revision and retain bytes, executable modes, required
assets and usable Git context. Inspect dependencies reached through tests **and
fixtures**: a manifest can name a historical verifier commit that the test source
does not mention. A shallow checkout's reachable history may omit those objects.
Record any excluded working-tree paths and the exact validation lanes that remain
unsupported; an entire directory called `data` or `experiments` is not inherently
unrelated to the task.

Construct fresh Git metadata from a constrained object inventory. Preserve the
required commit/tree closures and shallow boundaries without copying unrelated
refs, reflogs, configuration, alternates or the full source repository object
store. Establish known-positive object reads before asserting that a later repair
commit or its distinctive blobs are absent. Keep reference repairs outside the
solver capture, in a separate control generation.

Run untouched and reference source under the same pinned image, shell invocation,
working directory and declared environment. Record the effective UID/GID, username,
Python/platform and tool resolution. A launcher environment is not necessarily a
tool-shell environment: a login shell can change PATH. If an identity comparison
is needed, first establish that both identities can access the same source and
actually execute the target tests; an import error is not a passing control.

Retain complete, bounded stdout/stderr, command exits, deadlines, log hashes, test
identities, failures and skips. Verify source before and after execution and compare
the common test population separately from reference-added tests. A command that
exits zero with every task skipped validates no tasks. A diagnostic controller's
successful collection is not a successful test suite. Retain shared baseline
failures rather than patching historical tests or silently excluding them.

Capture corrections create new inputs, contracts and evidence generations. Old
agent attempts keep their original input identities; improved environment evidence
does not retroactively qualify them. A full pipeline also needs artifact-budget
checks: before/after source packets plus investigation copies can exceed native
collection limits even when a solver's single working tree fits.

## Run and check

Use a pinned local Docker-save image containing the task and harness dependencies.
The current native control profile uses two vCPUs and 2 GiB of guest memory.
The prepared task plan must include Git reconstruction and explicit task checks.
Run offline qualification with `--capture-identity`, then the authenticated
[native control](GATEWAY.md#run-the-explicit-control), retaining new output paths
and every failed attempt. The separate credential-free lifecycle probe exercises
execution timeout, detached guest work, fresh workspace/session state, and
controller interruption:

Supply an applicable retained authenticated native report for the seal. Creating
one is a separate, explicit provider operation described in
[native qualification](GATEWAY.md#run-the-explicit-control); an unchanged receipt
does not need to be regenerated merely to use a new output directory.

```sh
set -eu
umask 077
uv run skilleval storage init
qualification_dir="$(uv run skilleval storage path experiments environment-qualification-v1 --plain)"
mkdir "$qualification_dir"
native_report="/path/to/existing/native-authenticated/report.json"
uv run skilleval qualification run /path/to/private/task-plan.json --capture-identity \
  --runtime /path/to/smolvm --output "$qualification_dir/offline"
uv run python scripts/qualify-lifecycle.py \
  --runtime /path/to/smolvm --image /path/to/task-image.tar \
  --image-sha256 ARCHIVE_SHA256 --output "$qualification_dir/lifecycle"
uv run skilleval admission seal --plan /path/to/private/task-plan.json \
  --offline "$qualification_dir/offline/report.json" \
  --native "$native_report" \
  --lifecycle "$qualification_dir/lifecycle/report.json" \
  --catalog /path/to/models.json --runtime /path/to/smolvm \
  --output "$qualification_dir/environment-admission.json"
uv run skilleval admission check "$qualification_dir/environment-admission.json" \
  --sha256 RETAINED_ADMISSION_SHA256
```

Sealing validates the evidence before writing a new snapshot. Checking requires
the separately retained snapshot digest and rechecks its receipts, artifacts,
current source, runtime, task, image, and configuration. Missing, partial,
inconsistent, or changed evidence refuses admission. CLI help owns the exact
arguments. No command launches scored work, and ordinary checks launch no VMs.

## Recovery owns the whole VM

An execution timeout is not evidence that detached guest processes have stopped.
Whole-machine teardown owns their termination. The lifecycle control observes a
guest heartbeat over a narrowly scoped receive-only socket, checks a known
positive before termination, then pairs heartbeat silence with same-state
machine inventory absence. Fresh-machine checks first establish real workspace
and session markers, then check that another VM created from the same image
cannot see them.

Identity-capturing offline and native controls share the lifecycle recovery
implementation with development reviews and judges. It writes and fsyncs a
private `recovery.json` before create can
have effects. The ticket preserves the machine name and isolated HOME/XDG paths.
Cleanup requires a working inventory that observed the target, successful
stop/delete, and observed absence before removing the runtime HOME. Failures
retain the state and ticket. Controller termination does not imply guest cleanup;
an explicit recovery command uses the retained namespace:

```sh
uv run skilleval qualification recover "/path/to/existing/qualification-output"
```

Recovery is idempotent after a completed cleanup. It refuses drifted identities
or malformed tickets; retain the original runtime distribution and control-source
revision for recovery, and inspect state instead of deleting directories by
guesswork. Run recovery only after the original controller has stopped. There is
no concurrent controller lock or watchdog service. SIGKILL and host failure
cannot run Python cleanup; the durable ticket supports later recovery, not an
automatic guarantee after host loss.

Do not query smolvm through a retired runtime HOME after cleanup. Even a late
`machine exec` query that returns "vm not found" can initialize an empty database
and cache directory again. Inspect the retained ticket and filesystem first;
progress observers must stop with their controller. A recreated empty namespace
does not mean the deleted VM survived, and still needs scoped cleanup.

## Launch verification and timings

Each `Lifecycle.prepare` inventories the runtime and control source once, then
verifies the source image while copying it into private staging. It retains the
source image identity. `Lifecycle.create` independently rechecks the staged image
immediately before invoking the runtime, and captures a fresh execution identity.
There is no persistent verification cache. A preparation error removes only the
output and runtime HOME created by that call; preexisting paths remain untouched.
After a create attempt, the durable recovery ticket owns cleanup as above.

New lifecycle tickets include optional `timings_seconds` in monotonic wall seconds:

| Field | Scope |
| --- | --- |
| `prepare_identity` | Runtime, host and control-source inventory |
| `prepare_image_copy_verify` | Source image verification and staging copy |
| `prepare_total` | Complete prepare through initial durable registration |
| `create_identity` | Fresh inventory before create |
| `create_image_verify` | Independent staged image verification |
| `create_total` | Complete create, including runtime probes, VM create/start and known-present inventory |

Components are included in their respective totals; do not add them to the totals.
Totals exclude the final write of timing metadata. A reached create phase records
its duration even if it fails; an unreached phase is absent. Failed preparation
leaves no ticket. Legacy tickets and other paths using `Lifecycle.register`
directly need not contain these fields. Missing timings are unknown, never zero.
These diagnostics do not change agent-time or task-quality measurements.

## Image retention

Keep each reusable source image outside run output directories, preferably in a
dedicated image directory. Preparation verifies and copies it to the run's
`runtime-state/image.tar`; the runtime consumes that independent staging copy.
After whole-machine cleanup and runtime HOME removal, the controller removes the
staging copy only when both it and the retained source still match the recorded
image identity. Active runs, failed cleanup, identity drift, changed copies, and
missing or changed source images retain staging for inspection or recovery.
This policy applies to offline qualification, native controls, reviews, and judges.
Copies exist while runs are active; there is no shared mutable image file or new
global cache. Distinct source image versions remain operator-owned.

To inspect older runs or retry retained copies, name each run directory explicitly:

```sh
uv run skilleval storage prune "/path/to/existing/run-one" "/path/to/existing/run-two"
uv run skilleval storage prune "/path/to/existing/run-one" "/path/to/existing/run-two" --apply
```

The default is read-only preview; `--apply` removes only verified staging archives.
JSON output includes per-run eligibility/refusal, image identity, retained source,
and logical/allocated byte counts. Exit 1 means at least one target was refused or
an operation failed; other targets may have completed. Repeated application is
safe. Applied actions and refusals have separate `image-retention.json` receipts;
original reports, recovery tickets, logs, task artifacts and assessments are not
rewritten. Run this after the original controllers have stopped. It does not run
smolvm, recover VMs, or infer cleanup from a directory's age.

Historical recovery tickets can be inspected without the current control-source
identity matching: pruning reads their terminal cleanup evidence and checks the
retained image bytes, but neither recovers nor upgrades the old runtime evidence.
Legacy qualification reports without tickets require explicit successful
stop/delete records and an absent runtime HOME. A malformed ticket never falls
back to a legacy report. Admission checks need the original image and recorded
artifacts, not a completed run's disposable image copy. Changes to retention code
still invalidate prior admission through the control-source fingerprint.

Measure storage with allocated bytes as well as apparent file lengths. Sparse
VM templates can have large logical capacities while occupying little disk;
removing staging copies does not modify those runtime-bound templates.

Completed-run checker, validation and native tooling archives have a separate
`storage prune-staging` preview/apply path with producer and recovery checks.
Qualification tooling remains required by admission. The [storage reference](STORAGE.md)
owns durable locations, the exact staging allowlist, retained native rollouts,
legacy paths, and source-checkout cleanup. Neither cleanup command expires
canonical evidence, judgments, failed attempts or pending audits.
