---
status: in-progress
updated: 2026-12-04
---

# Roadmap

Build a useful evaluator for independently supplied skills. The first comparison
is explicit skill ON/OFF on relevant tasks, measuring task quality and outcomes
alongside actual consumption. The [vision](VISION.md) owns the principles;
[backlog](BACKLOG.md) owns concrete unresolved work.

## Current foundation

The CLI supports immutable captures, task/environment packages, native Codex
execution, review/repair/document artifacts, independent offline checks, and
static or investigative semantic judgments. Judges and synthesis can select
[Claude Code subscription / Opus](../system/CLAUDE-JUDGES.md); task agents retain
the Codex route. Development studies freeze paired
inputs and budgets, preserve every attempt, and produce readable artifact and
usage comparisons. [Task packages](../system/TASKS.md) and
[study orchestration](../system/STUDIES.md) own those contracts.
Operator acceptance maps now bind declared requirements to exact probe fields,
semantic questions, controls and coverage gaps. Mapped plans freeze their identities
without exposing them to solvers. [Measurement design](MEASUREMENT.md) owns source
work selection and validation; structural map checks do not establish validity.

Runtime controls cover bounded filesystem/network behavior, task fidelity,
termination, recovery, and cleanup on the tested smolvm route. Admission is tied
to exact execution identities. Native context controls now exercise production
OFF/ON/fresh OFF, declared defaults, contamination detection and preflight refusal;
their [scope](../system/NATIVE.md#operator-state-and-effective-context) remains
separate from scored admission. Judge controls cover authored labels and selected
repeat/order/perturbation cases. The [solver boundary](../system/TASK-PRESENTATION.md)
now separates filesystem/process authority and denies guest management transport,
with working native task controls. App-server now declares external enforcement
and produces restricted-network wording in captured requests. Generic filesystem
wording remains an upstream limitation. Representative task/image coverage,
independent semantic audit and scored-study admission
remain pending. Development workflows can progress while those gates
are open; they cannot become scored trials by relabeling their results.

Run data now has a [durable storage layout](../system/STORAGE.md) outside
implementation checkouts. Native runs retain guest-local session rollouts with
explicit reasoning-summary coverage; guarded staging cleanup preserves replay
evidence. Each experiment is classed as a `study` or `scratch`; `storage status`
shows entries, consumers and outside locators, and `storage retire` deletes an
unreferenced entry with a receipt. Legacy locators stay in place until supported
relocation exists. Stores are per host and not backed up.

The [source register](SOURCES.md) records adopted ideas and implementation:
SkillsBench/Harbor packaging, Tessl fixtures and explicit variants,
Anthropic/Engram assessment patterns, gstack's separation of validity and benefit,
and the adapted OpenBench gateway. External skills remain experimental inputs.

## Now: single-skill v0

[DR-2026-12-04](DECISIONS.md#dr-2026-12-04-single-skill-v0-before-platform-breadth)
narrows the project to one credible ON/OFF result for one skill before any
further breadth. The decision record owns the v0 design, the frozen subsystems
and their revisit triggers. Work in this order:

1. **Host-native repair route and canary.** `codex-host-solver-v1` runs Codex
   solvers on the host with fresh context and a read-restricted native sandbox.
   Prepared solver environments give it each task's installed dependencies and
   toolchain without granting the template. Its live canary passed on 2026-12-04
   with Codex 0.171.0, with and without a prepared environment. Hidden checks
   still run in the VM; moving them to the host is part of the task screen.
2. **Task screen.** Choose about 15 real bug fixes with fail-to-pass tests under a
   written selection rule: 3 for development and about 12 frozen for evaluation.
   Keep rejected candidates and reasons. Select on task properties, never on arm
   outcomes, and prefer work published after the model's training cutoff.
3. **One run command.** Run a frozen plan unattended under a provider quota
   reserve, a start-time cutoff and per-attempt timeouts. Retain every attempt.
4. **Development pilot.** Run the 3 development tasks to find infeasible briefs,
   ceiling effects and check defects. Revisions after this pilot apply only to
   the evaluation set, before it is frozen.
5. **Evaluation run and report.** Run 3 repetitions per arm under the
   diagnosing-bugs skill for each of three Codex model tiers at one effort
   ([amendment](DECISIONS.md#amendments-to-this-decision)). Use executable checks
   as the primary outcome, one blind non-gating judge, and a fresh-session audit
   of discordant pairs plus a sample. Report paired outcome and cost differences
   with uncertainty.

The research pilot, linked-stage handoffs, the VM route and the results view are
frozen. Earlier development evidence keeps its stated limits.

## Next: repeated, interpretable comparisons

These requirements apply to v0 and to every later study.

Freeze task selection, exposure history, complete skill bytes, model/harness,
environment, budgets, primary outcomes, retry policy, and assessment selection
before dispatch. Keep ordinary context and capabilities comparable and vary only
the declared treatment. Randomize adjacent matched runs and retain unsuccessful
attempts and missing observations.

Define the sampling frame and keep task/rubric development separate from held-out
effect estimation. Use pilot variance, the smallest useful effect and desired
precision to choose independent tasks and repetitions; six related probes are
not six tasks. Report paired quality, failure, token, cost, and timing differences with
uncertainty that respects task/repository clustering. Judge spend stays separate;
conditional API-equivalent estimates are not observed subscription charges.
Inconclusive or saturated comparisons are useful outcomes.

Scored dispatch requires both applicable full-workload environment evidence and
independently supported grader reliability. A bounded runtime seal, parseable
judgment, model agreement, or successful skill read cannot satisfy those gates.

After v0, extend to more skills or a second population only when the v0 report
shows the instrument works. The results view, synthesis pipeline and VM readiness
reuse stay frozen until their [revisit triggers](DECISIONS.md#frozen-subsystems-and-revisit-triggers)
are met.

## Later

Claude solvers, cross-provider judges and other harnesses follow a completed v0
report. Expand to multi-skill/workflow treatments, natural discovery and the pi harness.
Protected holdouts, additional task families, and automation follow the same
evidence and accounting contracts.
A universal leaderboard and automatic skill optimization are outside the initial
scope.

## Development observations informing this sequence

These are maintainer-observed development results through 2026-12-01. Raw runs
remain outside the public source tree; this summary is not a reproducible public
benchmark release or an effectiveness claim.

- The repair capture reproduces 2,006 baseline and 2,010 reference tests, each with
  two declared root-sensitive failures and eight skips. This restored missing
  context/history while leaving environment coverage gaps visible. See the
  [task environment record](../../examples/repair/receipt-admission/environment.md).
- Semantic investigation found an observation-fixture defect in the first repair
  comparison. Corrected checks accepted both repairs; original workers, results,
  and judgments remain separate. The earlier apparent difference was not a valid
  functional advantage.
- Two distinct supported writing drafts and a format-valid false-cost claim
  matched ten prespecified authored judge expectations. One subsequent ON/OFF
  pair passed mechanical checks and all four document criteria in both arms.
  ON read the skill and used 98,644 total tokens and 49.10 agent seconds; OFF used
  58,335 tokens and 38.04 seconds. This rubric recorded no quality advantage in
  that pair; independent audit and repeat evidence remain missing.
- Three `deep-research` generations on 2026-12-01 stopped at source-content
  controls or an interrupt before any task attempts finished. They produced no
  completed research pair.

These observations support better fixtures, representative task selection, and
independent audit as the next work. Detailed implementation history remains in Git.
