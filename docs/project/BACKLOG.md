# Backlog

Ordered by the next evidence gap. Phase dependencies are in [ROADMAP.md](ROADMAP.md).

## Conventions

- State the gap and why it matters. Add a useful next step or revisit trigger
  where helpful. Date and source volatile claims or label them unmeasured
  hypotheses. Fix small blocking issues inline and retain durable unresolved
  work here.
- Before starting, check that the gap still exists and that its evidence,
  assumptions, and revisit trigger apply. Agents can investigate and propose
  designs directly from an entry. Use **Decision needed** for a choice that
  requires the maintainer and say when it matters. Gather the evidence needed
  to support that choice. Approval for a live run, spend, or merge follows its
  own policy.
  Add **Done when** when selected work needs an observable completion boundary.
- Use an issue when persistent discussion or coordination helps. Keep details
  in one place and keep private provenance outside public entries and issues.
- When related work lands, refresh the evidence, retain any unresolved
  remainder, or remove the resolved entry. The roadmap owns selected direction,
  owning references retain durable rationale, and Git records shipped work.
- A line `Queue: ready (verified <short-sha>, YYYY-MM-DD)` in an entry means
  the maintainer approved it for unattended agent work after its premise was
  verified at that commit. It belongs to the nearest heading above it, so a
  marked entry gets its own `###` heading. Only the maintainer's triage adds
  it; agents never add it on their own. Remove it when the premise changes or
  the entry needs a decision.

## Now: checks before building

Ordered by dependency. [DR-2026-12-08](DECISIONS.md#dr-2026-12-08-measure-an-installed-skill-stack-in-stages-on-borrowed-infrastructure)
owns the design; [ROADMAP.md](ROADMAP.md#now-three-checks-before-building) owns
the sequence.

- **Task-supply check:** 617 mined candidates were reduced to 13 tasks by hand
  reading. Validate a sample automatically, with three states per candidate
  (base, base plus the fix's tests, base plus tests plus fix), and report the
  candidate denominator, yield and rejection reasons. In the December 2026
  screen, 49 candidates were read by hand. The 2026-12-09 Harbor check covered
  one listener-dependent task. See the
  [decision](DECISIONS.md#dr-2026-12-08-measure-an-installed-skill-stack-in-stages-on-borrowed-infrastructure)
  and [runner observations](ROADMAP.md#development-observations-informing-this-sequence).
- **Credential guardrail for Harbor** — AGENTS.md says "Keep credentials on the
  host", but the [credentials amendment](DECISIONS.md#amendments-to-this-decision)
  accepts a copy of the working login in the solver's container, which Harbor's
  Codex adapter makes. **Decision needed:** amend the guardrail to match the
  amendment, or keep the host-only boundary and run solvers another way.
  Authenticated Harbor runs wait for it.
- **Login refresh guard** — The 2026-12-09 Harbor 0.27.0 check copied the working
  subscription login into the container and did not exercise refresh. Verify
  the selected client's refresh boundary, record refresh state before and after
  each run, and refuse dispatch or refresh the host login first near that
  boundary. The threshold and behavior near it remain unverified. See the
  [credentials amendment](DECISIONS.md#amendments-to-this-decision).

## Next: stack comparison

Start these after the checks report. Each depends on their results.

- **Plan and verdict rule:** use the checks to propose tasks, arms, outcomes,
  and thresholds. **Decision needed** before dispatch: what counts as "does not
  activate", the equivalence margin for "no measurable change", and how cost
  weighs against a gain too small to detect. **Done when** the decision amendment
  freezes the plan and verdict rule before any arm runs.
- **Inert stack arm:** build a stack with the same listings and body sizes and no
  usable guidance to measure added context separately from skill content.
  Assess whether retaining real descriptions would change activation and
  propose the inert arm in the study plan.
- **Activation telemetry on Codex:** the comparison needs to know, per attempt,
  which skill bodies were read, separately for the main run and each subagent.
  Harbor keeps the native rollout; the runner check found one unprompted read in
  it. Confirm that subagent rollouts are retained too.
- **Task generator:** emit the adopted runner's task format from a fix commit,
  with fail-to-pass and pass-to-pass sets derived from repeated,
  machine-readable per-test results in the verifier environment. The
  [December 2026 host probe](ROADMAP.md#development-observations-informing-this-sequence)
  checked stability at file granularity. Per-test extraction for generated
  runner tasks remains open.
- **Brief or test repair** — Identify tests that assert choices beyond the
  reported symptom. Earlier work adapted tests by hand. The
  [2026-12-07 survey](SOURCES.md#building-and-validating-tasks-from-commits)
  describes retaining test bytes, specifying required behavior and interface
  names in the brief, and checking whether a blind solver can pass. Use the
  task-supply sample to identify recurring mismatches. **Decision needed**
  before generating tasks at scale: when to clarify the brief, adapt the test,
  or exclude the task.
- **Retire replaced code** — After the stack comparison reports, identify the
  study controller, host solver, prepared environment, VM and gateway paths the
  adopted workflow can replace. Follow the
  [retirement sequence](ROADMAP.md#next-stack-comparison) in a separate change
  that names the replay and isolation capability
  lost. Until then those parts take bug fixes only.
- **Verifier user:** the verifier runs as root, so a test that expects a
  permission error can fail at base and leave the pass-to-pass set. This was
  the verifier user in the 2026-12-09 Harbor 0.27.0 check. Record the effective
  user and qualify an unprivileged verifier if selected tasks need it. See the
  [runner pin and adapter notes](https://github.com/davisbuilds/skilleval/pull/56).
- **Verify the Codex version in runner jobs** — The 2026-12-09 Harbor 0.27.0
  adapter notes report that a startup warning can make its version check reject
  the image's preinstalled Codex and attempt a download. Before the stack
  comparison, verify which binary a trial actually launched and retain that
  identity with the attempt. Detect and classify failed or fallback installs
  so every eligible arm uses the pinned client. See the
  [runner pin and adapter notes](https://github.com/davisbuilds/skilleval/pull/56).
- **Skill value outside bug fixes** — Hidden bug-fix tests supply no direct
  assessment of image, note-taking, screenshot or interface-design work. Use the
  stack comparison's activation and consumption observations to decide which
  skills warrant a different task kind. See the [roadmap](ROADMAP.md#then).

## Open

- **Exec stream undercounts host commands** — In the 2026-12-04 Codex 0.171
  canary, `exec --json` emitted one of six code-mode calls and the native rollout
  recorded all six. The host runner still builds `commands` and `command_count`
  from exec events. It also uses those events for skill consultation, whose
  coverage under code mode remains unverified. Before using either in a report,
  reconcile the event stream with retained rollouts and name the observed source.
  See the [canary](../../src/skilleval/host_canary.py) and
  [host runner](../../src/skilleval/codex_runner.py).
- **Judge reliability and label audit:** independently audit authored labels,
  native verdicts and disagreements. The earlier tiny-control audit was retired
  from active work on 2026-11-02 after task realignment. Its records remain
  unchanged and it does not gate the engineering slice. New audits must address
  the selected real tasks. Agreement
  with authored labels does not establish general reliability. The separate
  reliability suite now checks repeat/probe-order stability and within-packet
  paraphrase, anchor, injection and treatment-cue invariance. Expand to isolated
  perturbation sessions and representative cases; shared-packet controls cannot
  isolate contamination or establish general injection resistance.
  Include [independent fresh-session review](MEASUREMENT.md#independent-review) before
  relying on judgments; escalate to the maintainer only under that policy. Native
  audit records carry only a pending status, and study output still calls it a
  human audit; add a way to record a completed independent review, with the
  reviewer's identity, model family and session.
- **Joint quality and efficiency analysis:** connect independently assessed task
  outcomes to consumption and report quality/cost/time tradeoffs with uncertainty.
  Preserve failures, retries and missing observations; keep judge/evaluation spend
  separate. Generalize the development run's manually retained operational judge
  ledger into a supported report including failed/unselected invocations;
  selected-record consumption alone is not total grading cost. Current efficiency
  differences are descriptive, semantic judgments remain unaudited, and no
  uncertainty estimate is implemented. Add independently supported cache
  partition evidence and actual tier/context/charge contracts before broadening
  the conditional API-equivalent scenario; never infer observed charges from it.
  Expose completed-request provider subtotals when native accounting is interrupted;
  currently raw receipts retain them while the normalized report stays unknown.
  The first specification pilot demonstrates this boundary: a request-cap failure
  retains matching provider/native raw input and output totals while canonical
  accounting remains incomplete. Keep diagnostic readback separate from normalized
  totals until a supported failed-attempt accounting contract is verified.
  Distinguish incomplete provider observations from absent observations, and keep
  the unobserved remainder and missing cache partition unknown.
  Prespecify estimands, missing-data policy and repeated-run analysis, with
  uncertainty that respects task/repository clustering.
- **Acceptance validity for scored or general effectiveness claims:** operator maps
  freeze declared source rationale, probe-field and semantic routes, controls, exposure
  and gaps. They do not establish that those requirements are correct or complete.
  Independently review ([fresh-session review](MEASUREMENT.md#independent-review))
  the completed-session map's scope against ordinary work
  records and the corrected packets/lifecycle controls; retain the remaining gaps
  below. Use baseline,
  plausible partial fixes and legitimate alternatives to challenge the grader;
  include independent implementation from the brief where useful. Preserve the
  map's retrospective status and original outcomes. [Measurement design](MEASUREMENT.md)
  owns this procedure. Exploratory development can proceed with provisional
  criteria and declared gaps; map validation does not establish grader validity.
- **General task packages:** protected holdouts, exposure tracking, and
  public/private packaging boundaries for the selected task population. Extend
  repair filename support beyond its initial portable ASCII subset when selected
  repositories require it, preserving path/alias and exact-byte patch guarantees.
- **Assessment selection** — [Study reporting](../system/STUDIES.md#reporting-and-assessment-policy)
  already attaches explicitly selected outcomes to recorded attempts and uses
  first attempts for the primary comparison. Decide how each analysis handles
  branching revisions and divergent valid judgments. Preserve the other records
  alongside the selection.
- **macOS process-group cleanup:** investigate intermittent `PermissionError`
  from `os.killpg` in native timeout cleanup during parallel deterministic tests.
  A development gate on 2026-11-11 hit `EPERM` in the timeout test's second
  process-group stop, after the first stop had terminated the leader; the focused
  rerun, ten instrumented repetitions and a subsequent full gate passed. The
  original process-group state was not captured, so the cause remains unconfirmed.
  It recurred on 2026-12-02 in `test_native_leader_exit_grace_reaps_mcp_owned_client`
  during an automatic-worker-count gate; its focused rerun passed. The failure
  again occurred in unchanged shared cleanup code, with no captured group state.
  On recurrence, capture owned group membership and termination state, then test
  whether redundant teardown can be removed safely. Do not suppress signal failures
  or weaken descendant cleanup based on successful reruns or without a causal
  reproduction. This is separate from the Linux guest namespace teardown and
  independent-lane readiness checks.
- **CI runs the full gate on docs-only changes** — On 2026-12-09 the
  [CI workflow](../../.github/workflows/ci.yml) runs the deterministic gate and
  distribution build on Linux and macOS for every pull request and `main` push.
  Live `main` protection requires both `Checks` contexts, so a workflow-level
  path filter would strand docs-only pull requests. Revisit when CI time or
  queueing slows docs work. Keep a required check result for every pull request
  and run secret scanning and workflow auditing for every change. See the
  [repository policy](GIT_HISTORY_POLICY.md).

### Study report direction is untested end to end

Paired differences in `study report` are meant to be ON minus OFF
(`available - absent`, [`study.py`](../../src/skilleval/study.py) lines
1089-1096). The only end-to-end check uses identical arms
(`tests/test_explicit_study.py:60-86`), so it passes under either sign. On
2026-12-16 at 3cffeea, swapping `pair_efficiency`'s arguments and reversing the
elapsed subtraction left all 96 study, efficiency, acceptance, selection and
native-host tests passing. Next: on the existing prepared-study fixture, make
the arms differ in native usage and timing. Assert the sign of the token, cost
and elapsed deltas, and that each pair joins cells sharing a `pair_id`.
**Done when** that mutation fails the new test.

Queue: ready (verified 3cffeea, 2026-12-16)

## Frozen

These entries belong to subsystems frozen by
[DR-2026-12-04](DECISIONS.md#frozen-subsystems-and-revisit-triggers). Pick one up
only when its subsystem's revisit trigger is met.

- **Research pilot and judgments** — [Host-native research](../system/RESEARCH.md#host-native-research)
  can execute frozen ON/OFF plans. The last [reported pilot generations](ROADMAP.md#development-observations-informing-this-sequence)
  on 2026-12-01 produced no completed pair. When the research revisit trigger is
  met, freeze ordinary context and provisional criteria for the selected
  reusable-agent-learning inquiry and complete an exploratory pair. Keep
  source dates, access failures and disagreements. Existing VM/Claude judges
  use retained evidence with the documented [retrieval limits](../system/RESEARCH.md#evidence-and-accounting-limits).
  Broader research, commissioning and interactive inquiry formation follow the
  pilot.
- **Native-host research judge:** when pilot reports need live source
  verification, add an explicit Codex judge route using native authentication,
  web search and transport with fresh context. Reuse prepared assessment packets,
  rubrics, citation validation and recording; keep judge execution separate from
  task mode and its consumption separate from solver usage. Scope host work to
  research/report assessment; imported code execution retains the VM boundary.
  Retain native evidence and source-access failures without recreating a search
  proxy, broker request tracing or VM qualification prerequisite. Check the
  invocation and record one representative research assessment before using the
  route in a comparison. The custom search bridge in
  [PR #43](https://github.com/davisbuilds/skilleval/pull/43) is superseded by this
  direction; its retained evidence remains historical development evidence.
- **Cross-provider judgment evidence:** qualify Claude/Opus on representative
  retained packets, inspect disagreements with Sol and preserve native-only
  accounting limits. Add cache-write pricing only with an explicit rate contract;
  do not infer cash charges from subscription or client estimates. Solver-side
  Claude comparisons require their own treatment/context qualification; the
  provider-agnostic [review policy](MEASUREMENT.md#independent-review) needs that
  route so task agents, judges and reviewers can each use either provider. Spend
  is subscription quota only, under a quota reserve
  ([model spend](MEASUREMENT.md#model-spend)). Provider expansion follows the
  stack comparison.
- **Synthesis follow-through** — Extend [selection](../system/SYNTHESIS.md#select-evidence)
  beyond specification handoffs when a second consumer needs it. Reuse pinned
  prior responses as inputs where sufficient. Automate response follow-through
  only if repeated use exposes a bottleneck. Preserve original judgments and
  distinguish unresolved evidence from human questions. Cross-packet triage,
  optional artifact comparison and calibration sampling remain deferred.
- **Remaining readiness precision:** whole-module execution fingerprints still
  couple task suites to unrelated changes within shared lifecycle, qualification
  and evidence modules. Revisit further extraction when retained phase timings
  and repeat-validation causes show material cost. Preserve fresh isolation,
  launched-byte verification, cleanup and original receipts when narrowing the
  remaining footprint.
- **Portable native edge controls** — Revisit when renewing the affected harness
  or collection path. Add opt-in controls for an inline image reaching the next
  native request and for a large skill-resource inventory. Current checks cover
  synthetic gateway image parsing and one selected skill resource. Reuse or rerun
  the [2026-10-30 detached-heartbeat deadline control](../system/TASK-PRESENTATION.md#solver-boundary)
  when the solver boundary changes.
- **Interactive clarification:** the first specification pilot delegates bounded
  product choices and runs each stage without live Q&A. Add a bounded conversation
  loop when selected tasks need requirements elicitation: explicit needs-input vs
  completed-artifact states, constrained owner answers separate from the judge,
  consistent information access across arms, full-thread usage and total budgets,
  retained reply identities and interruption evidence. A question-only response
  is incomplete work; classify a missing requirement separately from unnecessary
  deferral before changing the brief. Never improve only one arm mid-run.
- **Specification quality and downstream usefulness:** the selected
  [operational-metrics pilot](../../examples/document/operational-metrics/README.md)
  now has source exclusions, requirement-level specification judgments, authored
  alternatives/defects, browser/API observations, and exact artifact handoffs with
  linked consumption and conditional dollar estimates.
  Independent semantic reliability remains unestablished. Through
  [independent fresh-session review](MEASUREMENT.md#independent-review), audit actual generated
  specifications and disagreements against the original need, including truthful
  blockers, unsupported choices and incomplete delivery. Review the first pair's
  retained downstream observations and requirement judgments, preserving valid
  alternative designs. Authored-control discrimination does not
  establish independent reliability or complete feature coverage. Keep failed
  attempts and stage costs visible, and retain
  experiment evidence separately from any later real contribution.
- **Native capability description and task presentation** — In the 2026-10-30
  audit, Codex 0.164.0 rendered full-filesystem-access prose for the externally
  enforced profile. Recheck the actual permission text and controls on the next
  harness identity, and use upstream support for describing the boundary if
  available. Review task, skill and Git-history inputs for disclosures. If the
  historical review exporter is reused, add a neutral presentation path that
  preserves pinned captures. Qualify runtime trees and required tools for new
  images. See the [presentation audit](../system/TASK-PRESENTATION.md#earlier-audit)
  and [effective solver boundary](../system/TASK-PRESENTATION.md#solver-boundary).
- **Task environment profile and coverage:** the selected completed-session task
  now has [Node environment and outcome controls](../../examples/repair/completed-sessions/environment.md).
  Preserve its shared quota/shutdown failure, platform skips and unsupported lanes.
  The disposable-copy application home is now qualified against real discovery,
  import and Codex initialization; account RPCs were suppressed, so provider quota
  behavior remains outside that control. Preserve the older source-home runs and
  their contradictory scratch constraint as a task-context limitation. New task
  captures still need their own ordinary command and required-tool qualification.
  Receipt-admission remains a historical development seed; its
  [environment record](../../examples/repair/receipt-admission/environment.md)
  preserves root-sensitive failures and skipped capabilities. If revisited,
  rebuild its capture and qualify required lanes under the current solver profile.
  Old diagnostics do not qualify a fresh capture. Imported validation and upstream
  CI platform/version parity remain outside the current scope.
- **Larger judge artifact budgets** — A repair judge can exceed the
  [native file and byte ceilings](../system/REPAIRS.md#assess-the-repair-independently)
  with before/after trees plus investigation copies. Before another judgment
  on the large receipt-admission capture, qualify selective export on the actual
  workload while preserving canonical input identity and citations.
- **Representative repair grader validation:** semantic packets, native recording
  and explicit outcome linking are implemented. Audit representative verdicts,
  fixture suitability and alternative solutions. Use the separate
  [lifecycle controls](../../examples/repair/completed-sessions/lifecycle-v2/README.md)
  for cached archive/plain handover and reader limits; independently review their
  requirement relevance ([fresh-session review](MEASUREMENT.md#independent-review))
  and extend coverage to corrupt replacement and full watcher
  event ordering. Keep supplemental controls separate from the original six checks
  and related lifecycle probes separate from independent tasks. Tiny authored
  controls cannot establish reliability. Treatment metadata masking is not proven
  blinding. Observation workers share candidate imports; test adversarial output
  and independent perturbation sessions before claiming resistance to manipulation.
- **Broader tool-evidence coverage:** `execution-context-v3` retains
  outputless completions, ordinary application-home source text and observable
  command/file-edit chronology while preserving older packet policies. Audit the
  corrected packets against retained raw traces across additional representative
  tasks. The completed-session development pair now has fresh investigative
  assessments using corrected packets and supplementary observations; preserve
  its original judgments and explicit new selections. This closes that replay,
  not independent grader qualification.
  Text filters can still omit legitimate mixed commands or miss indirect treatment
  disclosure. Native file-change events omit arbitrary shell edits; chronology
  does not bind a command to final candidate bytes. Keep missing evidence unknown
  and independently assess verification disagreements before treating them as
  solver failures. Any stronger candidate-binding or blinding claim needs additional
  effective controls, not inference from the event list.
- **Broader judge finalization:** repair/document assessments support one explicit
  line-range correction with original evidence and both linked invocation costs
  retained. Missing citation paths, malformed results and calibration/review
  judgments remain ineligible. Expand only when retained failures justify it;
  preserve mechanical correction separately from semantic reassessment and keep
  all unselected attempts visible in the operational ledger.
- **Representative writing grader validation (deferred):** the document rubric and artifact
  path are implemented, with different valid drafts and a format-valid false-claim
  control. Independently audit judgments on varied real writing tasks and preserve
  disagreements; model agreement on authored drafts does not establish reliability,
  conversion performance or a representative writing population.
- **General review coverage:** extend targeted known-defect probes to an auditable
  missed/novel-defect family contract for real reports. Explicit coverage hypotheses
  do not measure unaided discovery or exhaustive recall. Define duplicate handling
  and severity policy before aggregate scores.
- **Scored study admission:** the development controller now freezes randomized
  paired matrices, checks optional bounded admission before each dispatch, enforces
  per-attempt budgets, retains retries and reports first attempts. Extend the seal
  to retained full-workload/treatment evidence, the applicable native context
  qualification and independent grader qualification before implementing scored
  dispatch. Grader qualification uses [independent review](MEASUREMENT.md#independent-review).
  The [context controls](../system/NATIVE.md#operator-state-and-effective-context)
  cover the tested Codex route; recheck new harness discovery/configuration paths
  and required task capabilities when their identities change. The existing
  bounded seal cannot grant scored admission.
- **Catalog exposure telemetry** — The frozen VM route's detector already
  reports value-free component counts while requiring the name, description and
  full installed path together for a catalog match. The 2026-10-28 explicit-use
  pair matched both catalog and body. The earlier natural-availability mismatch
  remains unresolved. If this route is reused, retain the diagnostics for a
  public skill in a bounded natural-discovery run before supporting aliases or
  changing the detector. See the [detector tests](../../tests/test_exposure.py),
  [observation contract](../system/NATIVE.md#skill-availability-and-consultation)
  and [spend policy](MEASUREMENT.md#model-spend).
- **Recovery supervision:** the controller-interruption controls establish
  explicit same-state recovery, not automatic recovery after host loss. Study
  outputs now have a local controller lock, durable attempt publication and
  explicit reconciliation. Cross-study coordination and host-loss supervision
  remain open. Real runtime stop/delete failures and host reboot
  remain outside the live controls; local fault-injection tests cover the
  refusal/retry contract.
- **Qualification packaging:** the opt-in controls, native runner and admission
  currently require the source checkout and share private package helpers.
  Stabilize those interfaces when supporting installed-wheel qualification,
  preserving independent outcome checks and producer/admission agreement tests.
  The shared task-package/environment contract now covers repair and document
  captures. Extend supported validation formats and environment profiles only
  when selected task families require them; preserve current source/history and
  expected-exception evidence when doing so.
- **Evidence archival and legacy relocation** — Automate readable-record
  archives if manual closeout costs warrant it. `storage status` reports external
  locators and `storage retire` checks readable text and manifest references, with
  archive and binary paths outside its coverage. Relocation still needs a
  versioned lookup that resolves old absolute paths while preserving frozen
  record bytes and no-follow behavior. Keep opaque reasoning separate from
  readable summaries. See [status and retirement](../system/STORAGE.md#status-and-retirement)
  and [legacy locations](../system/STORAGE.md#legacy-locations).
- **OCI portability:** attest media types/effective image policy before permitting
  registries other than explicit Docker Hub references in the pinned adapter.
- **Native runtime portability:** hosted Linux and macOS checks cover the
  deterministic filesystem/process suite. Synthetic subprocess tests cannot
  establish real VM compatibility on either platform; qualify additional runtime
  platforms only when a selected task requires them.
