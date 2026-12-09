---
status: in-progress
updated: 2026-12-09
---

# Roadmap

Show whether an installed skill stack earns the context it consumes and changes
outcomes on the maintainer's own work, then do the same for public skill
collections. The [vision](VISION.md) owns the principles,
[decisions](DECISIONS.md) own the current design, and [backlog](BACKLOG.md) owns
concrete unresolved work.

## Now: three checks before building

[DR-2026-12-08](DECISIONS.md#dr-2026-12-08-measure-an-installed-skill-stack-in-stages-on-borrowed-infrastructure)
replaced the single-skill study before it was dispatched and set a staged design
on borrowed infrastructure. Nothing new is built until three checks report:

1. **Inventory of the installed stack.** Reported 2026-12-09; see the
   observations below.
2. **Runner check.** Passed 2026-12-09 on Harbor, now adopted as a separately
   pinned tool ([tools/harbor](../../tools/harbor/README.md)); see the
   observations below.
3. **Task-supply check.** Validate a sample of mined fix commits automatically,
   with no hand reading, and report the yield and rejection reasons.

## Next: stack comparison

After the checks, write the plan and record it as an amendment to the decision:
tasks, arms (no skills, installed stack, inert stack of the same size), outcomes
and the verdict rule, all fixed before any arm runs. Then:

1. **Task generator.** Turn a maintainer's fix commits into the adopted runner's
   task format, with fail-to-pass and pass-to-pass sets computed in the grading
   environment. The 13 validated tasks seed the pool.
2. **Run** under the quota reserve, with activation recorded per attempt.
3. **Report** verdicts per the decision record, with cost, intervals, failures
   and what the study could not detect.
4. **Retire** the code an adopted runner replaces, in a separate change that
   names the replay capability lost.

## Then

- Public skill collections as alternative stacks on the same tasks.
- Single-skill comparisons with explicit invocation, for skills that activate
  and plausibly affect code.
- Task kinds beyond bug fixes, for skills whose effect hidden tests cannot show.

## What exists

The CLI supports immutable captures, task and environment packages, native Codex
execution, review/repair/document artifacts, independent offline checks, and
static or investigative semantic judgments. Development studies freeze paired
inputs and budgets and preserve every attempt. [Task packages](../system/TASKS.md),
[study orchestration](../system/STUDIES.md) and
[measurement design](MEASUREMENT.md) own those contracts.

`codex-host-solver-v1` runs solvers on the host in a read-restricted native
sandbox with prepared task environments, and `native check` runs a hidden test on
a candidate in that sandbox. This route passed its live canary on 2026-12-04. It
takes bug fixes only and remains the fallback until a retirement change replaces it
with Harbor.

The VM route, Claude judges, linked-stage handoffs, the research route, the
results view, authored calibration controls and retention tooling are frozen
under [DR-2026-12-04](DECISIONS.md#frozen-subsystems-and-revisit-triggers).
Run data lives in a [durable store](../system/STORAGE.md) outside checkouts. The
[source register](SOURCES.md) records surveyed projects and adopted material.

## Requirements for every comparison

These apply to the stack comparison and to every later study.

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

Extend to a second population only when the stack comparison's report shows the
instrument works. Frozen subsystems stay frozen until their
[revisit triggers](DECISIONS.md#frozen-subsystems-and-revisit-triggers) are met.

## Later

Claude solvers, cross-provider judges and other harnesses follow a completed
stack comparison. Protected holdouts, additional task families and automation
follow the same evidence and accounting contracts. A universal leaderboard and
automatic skill optimization are outside the initial scope.

## Development observations informing this sequence

These are maintainer-observed development results through 2026-12-09. Raw runs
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

- The single-skill study's preparation (2026-12-04 to 2026-12-07) validated 13
  bug-fix tasks from the maintainer's repositories through `native check`. A
  one-attempt screen with the lowest-cost model, no skill, solved 6 of the 12
  tasks that gave a clean reading. One task was excluded because its tests need
  a local listener, which the sandbox denies.
- A per-file probe of one task's suite in the sandbox passed 121 of 146 test
  files at the base, identically on a repeat and with the reference fix. Of the
  25 failures, 22 open a local listener. Adding synthetic Git history recovered
  one file. The 121 files run as one command in 5 seconds.
- A simulation of the planned design (10 tasks, 3 repetitions per arm) detects
  an 18-point pass-rate gain about one time in six.

- The inventory (2026-12-09, 30 days, two machines) found the 25 installed
  skills add about 1,900 listing tokens per Codex request and about 1,500 per
  Claude Code request; bodies are 750 to 2,600 tokens. Descriptions barely
  overlap. Codex reads skills unprompted: test-strategy,
  verify-before-complete, local-review and diagnose dominate, mostly inside
  subagents on one machine and in automated runs on the other. Three skills
  were never read. Claude Code is counted only through explicit Skill-tool
  calls, so its activation is a lower bound.
- The runner check (2026-12-09) ran the listener-dependent task on Harbor in a
  local Linux ARM64 VM. 23 of the 25 files that fail in the host sandbox pass;
  the three remaining base failures fail with the reference fix too and leave
  the pass-to-pass set (142 files). The base scored 0 and the reference fix 1.
  With the subscription login, the agent phase reached only the two login and
  model hosts, and the mid-tier model solved the task in 3 minutes 22 seconds
  after reading the skill added for the run, unprompted.

These observations led to the staged design and the decision to borrow execution.
Detailed implementation history remains in Git.
