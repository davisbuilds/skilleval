# Backlog

Ordered by the next evidence gap. Phase dependencies are in [ROADMAP.md](ROADMAP.md).

## Conventions

Entries state the gap and why it matters, with a useful next step or revisit
trigger. Date/source volatile claims or label them unmeasured hypotheses. Fix
small blocking issues inline; retain only durable unresolved work here. Agents
can work directly from an entry. Use an issue when persistent discussion or
coordination helps, keeping one detailed owner rather than parallel checklists.
Remove resolved concerns; roadmap owns selected direction and Git owns routine
shipped history. Private provenance stays outside public entries and issues.

## Now: checks before building

Ordered by dependency. [DR-2026-12-08](DECISIONS.md#dr-2026-12-08-measure-an-installed-skill-stack-in-stages-on-borrowed-infrastructure)
owns the design; [ROADMAP.md](ROADMAP.md#now-three-checks-before-building) owns
the sequence.

- **Adopt Harbor (maintainer decision):** the runner check passed with Harbor
  0.27.0 on a dedicated local container VM. Decide whether skilleval depends on
  the Harbor package or drives a separately pinned Harbor install, and at which
  version. Harbor sends telemetry unless `HARBOR_TELEMETRY=0`.
- **Task-supply check:** 617 mined candidates were reduced to 13 tasks by hand
  reading. Validate a sample automatically, with three states per candidate
  (base, base plus the fix's tests, base plus tests plus fix), and report the
  yield and rejection reasons. The runner check did this for one task with
  Harbor's no-op agent for the base state and its oracle agent for the fix.
- **Login refresh guard:** Harbor copies the subscription login into each
  container and never writes it back. A run made near the client's refresh
  point (about eight days after the last refresh) could refresh inside the
  container and leave the host copy stale. Add a preflight that records the
  refresh state and refuses, or refreshes the host login first, near that
  point. The runner check did not exercise a refresh.

## Next: stack comparison

Start these after the checks report. Each depends on their results.

- **Plan and verdict rule (maintainer decision):** fix the tasks, arms, outcomes
  and thresholds before any arm runs: what counts as "does not activate", the
  equivalence margin for "no measurable change", and how cost weighs against a
  gain too small to detect. Record the plan as an amendment to the decision.
- **Inert stack arm:** build a stack with the same listings and body sizes and no
  usable guidance, so added context is not credited to skill content. Decide
  whether the inert listings keep the real descriptions, since matching
  descriptions invite activation.
- **Activation telemetry on Codex:** the comparison needs to know, per attempt,
  whether any skill body was read. Confirm what the client reports under natural
  discovery; the earlier canary exercised no skill arm.
- **Task generator:** emit the adopted runner's task format from a fix commit,
  with fail-to-pass and pass-to-pass sets computed in the grading environment and
  repeated to drop unstable tests. `native check` and the file-level probe
  established the method on the host route. The field computes these per test,
  which needs each runner's machine-readable output.
- **Brief or test repair (maintainer decision):** when a fix's tests assert
  choices beyond the reported symptom, the current rule adapts the tests by
  hand. Published practice instead keeps tests fixed and adds the required
  behaviour and interface names to the brief, then checks that a blind solver
  can pass from the brief alone. Choose one rule before generating tasks at
  scale.
- **Retire replaced code:** once a runner is adopted, list what it replaces (the
  study controller, the host solver route, prepared environments, the VM and
  gateway stack) and remove it in a change that names the replay capability
  lost. Until then those parts take bug fixes only.
- **Solver subagents:** on the maintainer's main machine most Codex skill reads
  happen inside subagents that interactive sessions start (175 of 287 subagent
  sessions over 30 days read a skill). Decide whether solvers may start
  subagents, since forbidding it removes the setting where the stack does most
  of its work.
- **Verifier user:** the verifier runs as root, so a test that expects a
  permission error fails at base and leaves the pass-to-pass set. Run
  verification as an unprivileged user if such tests matter.
- **Skills hidden tests cannot judge:** image, note-taking, screenshot and
  interface-design skills do not change bug-fix outcomes. Decide per skill
  whether the stack comparison's cost and activation evidence is enough or a
  different task kind is needed.

## Open

- **Exec stream undercounts host commands:** on Codex 0.171 the `--json` exec
  stream emitted 1 of 6 code-mode tool calls in the 2026-12-04 canary, while the
  native rollout recorded all 6. Host-route reports derive `commands`,
  `command_count` and command chronology from that stream, so they undercount.
  Before any report uses command evidence, derive it from retained rollouts, as
  `native canary` now does, and label the source.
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
- **Assessment selection:** choose one declared assessment policy per analysis;
  explicitly handle branching revisions and disagreement. Storage preserves all
  records and does not select a winner.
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
- **CI runs the full gate on docs-only changes:** every push runs the two `Checks`
  jobs (deterministic gate and distribution build on both runner images) even
  when only Markdown changed. Those checks are required by branch protection, so
  a workflow-level `paths-ignore` would leave docs-only pull requests waiting on
  checks that never report. Detect a docs-only change inside the job (a cheap
  first step that exits successfully) or add an always-reporting aggregate check,
  and keep the secret scan and workflow audit running on every change. Revisit
  when CI time or queueing slows docs work; the maintainer asked for this on
  2026-12-04.

## Frozen

These entries belong to subsystems frozen by
[DR-2026-12-04](DECISIONS.md#frozen-subsystems-and-revisit-triggers). Pick one up
only when its subsystem's revisit trigger is met.

- **Research pilot and judgments:** run the selected reusable-agent-learning
  inquiry through fresh host-native `deep-research` ON/OFF plans. Freeze ordinary
  context and provisional task-specific criteria before looking at outcomes.
  Existing research judges retain their separate VM/Claude routes. Broader
  research populations follow this exploratory pilot.
  Native web actions and model-authored source notes do not provide exact hosted
  page captures or independent semantic reliability. Retain access failures,
  source dates and disagreements. Research-architect commissioning/synthesis and
  interactive inquiry formation are separate later comparisons.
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
- **Synthesis follow-through:** the explicit native synthesis pipeline now turns
  selected handoff evidence into an attributed browser review. Extend selection
  adapters beyond specification handoffs and automate response follow-through
  only when repeated use shows the need. Preserve original judgments and
  distinguish unresolved evidence from human questions. Cross-packet triage,
  optional artifact comparison and calibration sampling remain deferred.
- **Remaining readiness precision:** whole-module execution fingerprints still
  couple task suites to unrelated changes within shared lifecycle, qualification
  and evidence modules. Revisit further extraction when retained phase timings
  and repeat-validation causes show material cost. Preserve fresh isolation,
  launched-byte verification, cleanup and original receipts when narrowing the
  remaining footprint.
- **Portable native edge controls:** add opt-in qualification for solver timeout
  with child-heartbeat silence before VM teardown, an inline image reaching the
  next native request, and large skill-resource inventories. Current public
  controls cover normal-completion child reaping and whole-VM recovery; those
  do not establish the timeout boundary. Parser regressions also do not replace
  native-route observations. Revisit when renewing the affected harness or
  collection path; require explicit pinned inputs, fresh output and cleanup.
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
- **Native capability description and task presentation:** the app-server adapter
  declares restricted networking with external enforcement. Codex 0.164.0 still
  renders generic full-filesystem-access prose for that policy; track upstream
  support for describing external boundaries without overriding native prompts.
  Qualify each changed harness identity. The [solver boundary](../system/TASK-PRESENTATION.md)
  now separates controller files/processes and denies management transport;
  this does not sanitize task, skill or Git-history content. Review changed inputs
  and reuse applicable context controls. The historical review exporter needs a
  neutral presentation path without rewriting pinned captures. New images need runtime
  tree checks and required-tool controls; io_uring-only tasks are outside the
  current profile.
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
- **Larger judge artifact budgets:** the historical receipt capture had over 5,300
  files in a before/after source packet. Copying both complete trees for investigation can
  exceed the native 10,000-file ceiling. Qualify selective investigation/export
  behavior on the actual workload before another judge run; retain canonical input
  identity and original citations rather than silently dropping evidence.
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
- **Catalog exposure telemetry:** fresh development evidence observed the complete
  pinned skill body in 14 of 15 broker requests and a successful native read.
  Catalog matching remains unmeasured: the detector requires the exact name,
  description and full installed path in one decoded string. Component counts
  cannot establish that presentation. Capture value-free locator diagnostics with
  a public skill before supporting aliases or broadening the detector, as a
  subscription run under a declared per-run cap ([model spend](MEASUREMENT.md#model-spend)).
  Preserve
  the earlier all-unmatched run as unresolved historical evidence; the new positive
  body control does not explain or repair it. Failed matches do not prove absence.
  An explicit-use pair on 2026-10-28 matched body and metadata in every ON request,
  including the first. That native injection path does not resolve the earlier
  natural-availability catalog mismatch or establish semantic application.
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
- **Evidence archival and legacy relocation:** `storage status`/`retire` cover
  whole-entry retirement; archiving a study's readable records is still a manual
  step, and the reference check cannot see paths inside binary or compressed
  files. Older records embed absolute paths and no-follow readers reject symlink
  aliases, so relocating a legacy directory needs a versioned locator scheme that
  resolves old paths without rewriting frozen records. Keep opaque reasoning
  separate from readable summaries in any trajectory audit.
- **OCI portability:** attest media types/effective image policy before permitting
  registries other than explicit Docker Hub references in the pinned adapter.
- **Native runtime portability:** hosted Linux and macOS checks cover the
  deterministic filesystem/process suite. Synthetic subprocess tests cannot
  establish real VM compatibility on either platform; qualify additional runtime
  platforms only when a selected task requires them.
