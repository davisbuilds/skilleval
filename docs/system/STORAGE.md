# Storage and retention

Run data outlives source branches. An evaluation attempt creates a fresh output
directory and a disposable execution context; it does not create a Git worktree.
Worktrees are implementation checkouts and can be removed after their changes
land and their evidence remains readable.

The external store separates evidence lifetime from branch lifetime. Keep unique
observations and the inputs needed to use them; remove reproducible copies when
their job is done. Moving clutter out of `.local/` is not itself retention:
experiments need a purpose and a retirement decision. Cleanup follows dependency
and evidence value, not age, apparent disk size, or whether a run succeeded.

## Durable locations

```sh
uv run skilleval storage init
experiment_dir="$(uv run skilleval storage path experiments debugging-v1 --plain)"
mkdir "$experiment_dir"
printf '%s\n' '{"schema_version": 1, "class": "study", "purpose": "debugging ON/OFF"}' \
  > "$experiment_dir/experiment.json"
# Pass fresh child paths such as "$experiment_dir/study" to --output.
```

Root precedence is `--root`, then `SKILLEVAL_DATA_HOME`, then the platform default:
`~/Library/Application Support/skilleval` on macOS or
`${XDG_DATA_HOME:-~/.local/share}/skilleval` elsewhere. Overrides must be absolute.
Windows is unsupported. Initialization refuses Git checkouts, unrelated nonempty
directories, and symlink ancestors. The root and its groups are private (0700).
Repeated initialization preserves existing artifacts.

| Group | Contents |
| --- | --- |
| `experiments` | Studies, all attempts, native runs, checks and selected/unselected judgments |
| `captures` | Immutable task/skill snapshots and original source material |
| `images` | Canonical pinned images shared by runs |
| `tools` | Pinned runtime distributions and model catalogs |
| `audits` | Human-review packets, inventories and maintenance receipts |

`storage path GROUP [NAME]` returns JSON; `--plain` prints only the path. It does
not create or reserve an output, launch a runtime, or change existing `--output`
semantics. Choose a fresh experiment name for a new generation. Keep full paths
quoted in shell commands. Record outputs stay immutable; retries get new paths.

Initialization does not move old data or configure backup. These files can contain
private source and transcripts; see the [retention policy](#retention-policy) for
what is kept and the absence of backup.

## Retention policy

Every directory under `experiments/` is one experiment. Record its class in an
`experiment.json` at its top level when you create it:

```json
{
  "schema_version": 1,
  "class": "study",
  "purpose": "write-spec ON/OFF pilot",
  "entry": "review/packet.json",
  "depends_on": ["captures/write-spec-v1"]
}
```

| Class | Holds | Kept until |
| --- | --- | --- |
| `study` | Skill ON/OFF comparisons with their attempts, failures, judgments and audits | An explicit operator decision retires it |
| `scratch` | Development byproducts: controls, qualification and readiness runs, probes, sweeps | Its conclusion lives in public docs or a script and nothing references it |

`entry` optionally names the report to open first. `depends_on` lists store
entries the experiment needs beyond the paths its records already name. The
manifest is operator metadata: editing it changes no record, and admission,
studies and reports never read it.

1. Put new durable data in this store. A checkout's `.local/` is for disposable
   scratch, and implementation worktrees should not own retained evidence.
   Shared pinned inputs belong in `captures/`, `images/` and `tools/`. Inspect
   unique untracked/ignored files before removing a checkout, and preserve
   [referenced legacy paths](#legacy-locations) until their consumers retire.
2. Retire a whole experiment, never a favorable subset. Failed attempts stay with
   their study until the study goes.
3. Before retiring, move anything reusable (qualification code, recipes, minimal
   regression fixtures) into the public project without private paths.
4. Each host keeps its own store and checks it with `storage status`. Skilleval
   does not configure backup; without an operator-managed backup, losing a store
   means rerunning. Decide on backup before running a study whose results you
   intend to publish.
5. When replay is no longer worth its bytes but the conclusions are, archive:
   keep a compressed copy of the readable records (reports, judgments, audit
   packets) under `audits/`, then retire the entry and say in the reason that
   replay and rejudgment are lost.

Classify evidence by its role. A superseded standalone development control can
be retired as scratch; an unsuccessful attempt within an ON/OFF comparison stays
with that study. Keep controls that still support current capability claims or
explain unresolved limitations. A newer implementation alone does not make their
observations disposable. Missing classification calls for inspection, not an
assumption that the entry is scratch.

### Status and retirement

```sh
uv run skilleval storage status
uv run skilleval storage retire experiments/probe-v1 --reason "superseded by a portable control"
uv run skilleval storage retire experiments/probe-v1 --reason "superseded by a portable control" --apply
```

`status` is read-only. For each entry in `experiments`, `captures`, `images`
and `tools` it reports class, purpose, file count, allocated and apparent bytes,
and `referenced_by`: the other entries whose records name its absolute path
(plain or URL-encoded) or whose manifest lists it. `external_locators` lists
home-directory paths outside the store that records name, and whether each
still exists. `issues` flags unindexed or invalid manifests and missing
dependencies. References from `audits/` do not count: receipts are history.
The command can return `status: ok` while reporting issues: inspect `issues` and
`unreadable_files`, not just its exit code.

`retire GROUP/NAME` previews by default. It reports `blocked` (exit 1) while
another entry references the target, a study lock inside it is held, a VM
recovery ticket inside it lacks completed cleanup or its runtime HOME still
exists, or any file or directory in the store could not be read. `--apply` keeps the target's study locks held,
appends a `retiring` line to `audits/retirements.jsonl` (entry, class, purpose,
reason, size, outside prefixes, host and time), deletes without following links,
then appends `retired`, or `partial` if deletion stopped. An unwritable receipt
file stops retirement before anything is deleted. A receipt records the deletion;
it cannot restore data.

The reference check reads text, not binary files: a path named only inside an
image, archive or compressed file is invisible to it, and `status` reports how
many binary files it skipped. It also cannot see consumers outside the store.
No reference found is evidence, not proof; inspect the actual readers when a
retirement matters. This is deliberate whole-entry retirement, separate from the
narrow `prune`/`prune-staging` commands below. There is no recursive garbage
collector or age threshold.

An eligible retirement preview means those mechanical checks passed. It does
not decide evidence value or supply operator authorization: even a `study` or an
unindexed entry can be eligible. Apply the policy above within the cleanup scope
already authorized; preserve uncertain or unrelated entries and report why.

Track reusable machinery, portable task/rubric templates, environment recipes,
source pins and authored controls in Git. Keep instantiated private settings,
source captures, native traces, audit answers, generated results, images and
installed binaries in the data store. A public result release needs its own
privacy/license review; an ignored folder is not ready to publish wholesale.

## Closeout routine

Use this when finishing a run family, superseding development controls, retiring
an experiment, or closing out an implementation branch. Reuse a current inventory
when its relevant inputs have not changed. Cleanup does not require another model
call or a new qualification run.

1. **Identify the scope.** Confirm the host, checkout, data root and exact targets.
   Read `storage status` for dependencies and external locators, then inspect
   relevant readers outside its coverage. Check active controllers, services and
   open files; store locks alone do not account for every consumer.
2. **Finish execution cleanup first.** Inspect each affected VM's retained ticket
   and runtime directory. Incomplete cleanup uses the original route's
   [recovery procedure](ENVIRONMENT.md#recovery-owns-the-whole-vm), after its
   controller stops. Keep its runtime, image and control-source revision available
   until recovery completes. Do not query a retired smolvm HOME: that can recreate
   state. Host-native execution has its own cleanup receipts, not VM tickets.
3. **Remove disposable copies.** Preview `storage prune` for per-run image copies
   and `storage prune-staging` for the explicit run directories below, then apply
   eligible removals. Keep their receipts and original evidence. Recovering a VM
   or pruning its staging does not retire shared images or runtime distributions.
   The runtime's sparse disk templates belong to that pinned distribution, even
   when no VM is running; inspect its consumers before retiring it as a unit.
4. **Retire obsolete entries deliberately.** Extract reusable tooling and preserve
   useful conclusions before previewing and applying `storage retire GROUP/NAME`.
   Retire dependent entries before their shared inputs, keeping inputs still used
   elsewhere. For a study, name the whole study being retired and what replay,
   rejudgment or audit capability is lost. A compressed archive is optional, not
   a reason to keep duplicate trees indefinitely.
5. **Close out source checkouts.** Follow the worktree procedure below, then verify
   target absence and retained evidence readability. Inspect per-target receipts:
   a batch may have only partially completed. Keep maintenance receipts and any
   source-recovery archive private under `audits/`; the public docs own reusable
   reasoning, not a host inventory or deletion diary.

### Worktrees and branches

After a PR merges and its applicable merge-commit checks pass, remove the task's
implementation worktree and local branch once they have no remaining consumers.
From outside the target, check its exact path, branch and full commit ID against
the delivered change, plus dependent work and running processes. Inspect tracked
edits, untracked files and ignored files; `.gitignore` is not a deletion policy.
Rebuildable environments and caches can leave with the checkout, but unique
source, handoffs and evidence need a retained home first.

Check `storage status`'s `external_locators` before removal. A legacy record may
need only a directory within an old checkout, but that directory must remain at
its original real path. Do not remove it or replace it with a symlink merely to
make the worktree list tidy. Retain the checkout if preserving that path safely
is unresolved.

Closed or superseded PRs are not merged work. Within an authorized retirement,
preserve any unique commits and dirty/untracked source in a compact private
archive and verify restoration before deleting the only working copy. Inspect
ignored files separately; a Git bundle alone does not include them or dirty
files. Leave unrelated unmerged work alone.

Recheck identity immediately before removal, use Git's worktree/branch operations,
and verify both filesystem and Git registration afterward. Delete a remote branch
only within the authorized scope and after checking its current tip and dependent
PRs. `storage retire` manages store entries; it neither removes Git worktrees nor
establishes that an arbitrary VM profile is disposable.

## Native rollouts

### Host-native research

The `codex-host-research-v1` profile uses fresh temporary `HOME`, `CODEX_HOME` and
work directories outside the development workspace, then retains the raw
`codex exec --json` stream in `events.jsonl`, final text, native persisted session
files and hash-bound collected files in the run output. It does not use an RPC
transport or retain a thread-read API transcript. The owner's native auth file
is linked for Codex refresh, not copied into output or artifact archives. Retain failed and
partial observations with the attempt.

Native session metadata records the observed history mode, including a paginated
format when reported. The runner retains persisted files; it does not fetch
history pages. Retrieval coverage remains unknown, and those files do not
establish a lossless provider transcript or complete hosted-page content. Missing,
truncated and unsupported coverage remains unknown. Native rollouts likewise
reflect the client's persistence policy, including output truncation and any
unavailable reasoning. Do not claim complete retrieval or hidden reasoning from
these artifacts.

Temporary execution directories are cleaned separately from retained evidence.
Fresh context prevents ambient context discovery; it does not establish full
host read isolation. No VM recovery ticket or VM staging-prune claim applies to
this profile. Its retained artifact envelope does not establish a host judge
capability. See [RESEARCH.md](RESEARCH.md) for the native permission boundary.
Ordinary `artifact collect` accepts the completed host-native cleanup receipt
without a VM recovery ticket and retains the collected candidate under the same
task-input and prompt bindings.

### VM runs

VM native runs request a persistent thread inside a fresh guest `CODEX_HOME`.
They do not use the operator's `~/.codex/sessions`, configuration or history.
After namespace teardown, the collector retains guest
`codex-home/sessions/**/*.jsonl` files in `artifacts.tar`; the VM home is then
removed. Raw app-server input/RPC, derived events, final text, usage and cleanup
receipts remain separate evidence. Native JSONL is Codex's selected persistence
representation and can truncate persisted command output (64 KiB in the pinned
source); it is not a lossless copy of inference traffic.

The native audit records the capture policy, matching thread/turn identity,
member hashes and byte sizes, parse status and reasoning coverage. A completed
run requires a matched rollout with terminal turn evidence. An incomplete or
malformed primary rollout prevents completion. Secondary files retain their own
parse-error coverage and cannot count as the matched primary or interrupt the
study merely because a record is malformed.

`model_reasoning_summary = "auto"` requests summaries from the pinned model.
Coverage reports distinguish readable summary text, readable reasoning content,
and opaque encrypted fields. Requested summaries are not guaranteed; absence is
recorded. These are exposed summaries and observable actions, not a complete
record of private internal reasoning. A later judge can compare retained traces,
but that requires its own rubric, blinding policy and validation.

Historical ephemeral runs keep their original RPC/events and cannot acquire
missing native rollouts retroactively. Do not compare capture-policy generations
as if their available evidence were identical. Requesting summaries also changes
the inference configuration: use the same capture/summary policy in both arms of
a new comparison, and establish comparability before pooling older runs.

The opt-in `scripts/qualify-rollout.py` uses the production native route to check
persistence, identity, actual request settings and cleanup. Its default synthetic
response includes a readable-summary positive control; `--auth-file` selects a
bounded real-provider run and reports actual summary availability. Neither is a
skill-effect experiment or scored admission.

Rollouts remain with retained runs. Retiring their experiment removes them;
there is no automatic age-based expiry, including for failed runs or pending
audits. The staging cleanup commands below never delete them.

## Disposable staging

`storage prune RUN...` retains its existing image-only behavior. Native/offline
cleanup already removes a verified per-run image copy after qualified recovery;
the canonical source image remains. See [environment retention](ENVIRONMENT.md#image-retention).

```sh
uv run skilleval storage prune-staging "$experiment_dir/check" "$experiment_dir/native"
uv run skilleval storage prune-staging "$experiment_dir/check" "$experiment_dir/native" --apply
```

The default is a read-only preview. `--apply` rechecks recovery and producer
identity, hashes, filesystem types and stability before deletion, and writes a
separate `staging-retention.json` receipt. It accepts explicit run directories,
not recursive roots or age thresholds. Unsupported, active, unverified or changed
files are retained with a reason; a mixed result reports partial success.

Only these `runtime-state/` copies are eligible:

- `checker-input.tar`, after a bound repair-check producer and recovered VM.
- `validation-input.tar`, after a bound task-validation case and recovered VM.
- `tooling.tar`, after a bound native-run audit and recovered VM.

Qualification tooling remains required by admission and is never eligible.
Independent lane executions live under `executions/CASE/LANE/`. Their local
`lane-execution.json` binds staging cleanup even when an interrupted run never
published an aggregate. Keep that receipt, its original package, raw observations,
validation row and recovery record: later reports reference them directly.
Canonical captures/images, `artifacts.tar`, RPC/events, native rollouts, candidate
patches, reports, recovery tickets and all judgments remain. Unknown files are
not candidates. A later successful recovery can qualify staging from a failed
run without rewriting that run's original report.

Measure allocated bytes as well as apparent file lengths. Sparse VM templates
can have large logical capacities with small disk allocation; copying them with
an unsuitable tool can inflate usage. Neither capacity nor summed APFS file
allocation establishes unique physical bytes freed.

## Legacy locations

Records made before this store existed embed absolute paths into a source
checkout's `.local/` and into old implementation worktrees, and no-follow readers
reject symlink aliases. Moving such a directory therefore breaks replay of every
record that names it. `status` lists these under `external_locators`. Leave a
still-referenced legacy directory at its real path until the experiments naming
it are retired or archived; after that it is ordinary scratch. A non-Git
directory under a worktree root may be one of these: check `external_locators`
before deleting it. Relocation without rewriting frozen records needs a
versioned locator scheme that does not exist yet.
