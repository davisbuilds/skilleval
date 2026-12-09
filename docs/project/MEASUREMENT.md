# Measurement design and task acceptance

This reference owns how skilleval chooses useful work and decides what evidence
would justify a comparison. [Task packages](../system/TASKS.md) own the executable
interfaces; [studies](../system/STUDIES.md) own dispatch and accounting. An
acceptance map records a measurement argument. It cannot certify its own validity.

Exploratory development is supported work. Start with the original brief, faithful
repository context, provisional success criteria and known gaps; run useful paired
work and inspect what it produces. A formal acceptance map and independent grader
audit need not precede every exploratory pair. Use `mapped-acceptance-v1` when the
criteria are ready to freeze. Retain all attempts, keep ordinary context and
capabilities comparable, and label revisions made after seeing outcomes. The controller remains
development-only. Scored or general effectiveness claims require independently
supported grading and a prespecified comparison design suited to that claim.

## Start with the decision and the work

State the decision before collecting tasks: for a pinned skill or installed
stack, model and harness, what real work would someone delegate, and what
improvement would make the skills worth the context they consume? Keep accepted
outcomes, serious regressions, verification quality, tokens, time and conditional
cost separate. Specify a combined utility or numeric weights only when a real
decision supplies their meaning, before seeing results.

The starting material is an **ordinary work record**, not a generated list of
assertions. Retain the original request/issue, observable symptom or desired
artifact, relevant discussion, pre-work repository revision, ordinary instructions,
contracts, examples/data and usable environment. Record what was adapted or
omitted and why. Retain reference fixes and upstream tests outside solver input;
they supply evidence about intended behavior, not the only acceptable solution.
Preserve both successful and unsuccessful candidate selections and exclusions.
Ask a task-domain maintainer what would make the result usable or mergeable and
what would require rework. Record ordinary frequency, consequences and review effort
when those properties matter to the intended decision. Separately state why the
task falls within the skill's intended scope and what outcome it could improve;
the skill's preferred procedure is not the acceptance contract.

SWE-Lancer starts from real paid tasks and uses engineers to build and review
checks of user workflows; its curation avoids restricting candidates to fixes
that already added tests. That selection lesson matters even when a task requires
semantic review. [Construction and curation](https://arxiv.org/html/2502.12115v1#S2.SS2)

Before expanding a suite, describe its sampling frame: repositories, task families,
languages, ordinary versus challenging work, time range, selection/exclusion rules,
and public exposure or prior use. Popular skills or convenient bug fixes do not
establish a representative workload. Cases from one incident or template share
provenance. Keep task development, grader validation and effect-estimation holdouts
separate; do not select the last group from observed vanilla failures or skill wins.

## Build the acceptance argument

Write what successful work means before implementing checks, then connect it to
observable evidence and situations that produce it. This adapts evidence-centered
design's claim/evidence/task relationship; it does not import educational ability
models or imply psychometric calibration. [Mislevy, Almond and Lukas](https://cresst.org/wp-content/uploads/R632.pdf)

For each requirement, record:

- The user-relevant outcome, its source and why it belongs in this task. Distinguish
  an explicit request, existing repository contract and operator-added obligation.
- Its role (`core`, `regression` or `evidence`) separately from its importance
  (`required` or `supporting`). Importance is a declared judgment, not a learned score.
- Concrete observations or a semantic question that could support or refute it.
  Give an exact probe/field route rather than relying on a composite pass flag.
- Normal, boundary, failure and state-transition cases worth inspecting, plus
  omissions and the resulting limit on the claim. Requirements without adequate
  coverage remain gaps even when every implemented probe passes.
- Valid alternative implementations and counterexamples that a grader must
  distinguish. Do not award points for following skill instructions or resembling
  the reference patch.

Audit the mapping in both directions: does each important requirement have useful
coverage, and does every check demand behavior justified by the brief or ordinary
contract? Hidden filenames, incidental ordering and reference-specific helpers can
reject valid work. A passing reference alone does not establish fair acceptance.

The [completed-session template](../../examples/repair/completed-sessions/acceptance-map.template.json)
is a retrospective example. Its ten requirements map six composite probes and
explicitly retain the uncovered cache handover, corrupt replacement and packet
coverage gaps. Neither ten nor six is a sample-size target. The original six-probe
results stay unchanged. Probe counts are diagnostics; this implementation produces
no aggregate requirement-quality score.

Measurement research separates defining the concept, building an instrument and
validating its use. Review whether the map captures the intended work as well as
whether its code executes consistently; reproducibility alone does not settle
relevance or completeness. [Wallach et al.](https://proceedings.mlr.press/v267/wallach25a.html)

## Validate the task and the grader

Reuse relevant checks and retained control evidence when their inputs and boundaries
still apply. Add or repeat controls for changed behavior, missing evidence or a
consequential uncertainty; a fresh calibration exercise is not required per run.
Use the actual production paths and frozen environment for behavioral controls.
Exercise the original defect, reviewed positive/alternative repairs, plausible
incomplete repairs, regressions and unresolved cases. Where useful, perturb one
consequential behavior, generate bounded state transitions, or check invariants
across equivalent inputs. Such related controls challenge an instrument; they do
not become independent tasks. Record expected discrimination separately from the
observed evidence and preserve unsuccessful controls.

Before relying on a grader for scored or general effectiveness claims, obtain
[independent review](#independent-review) of brief sufficiency, scope and acceptance
conditions.
A particularly strong check is an independent implementation
from ordinary task context without seeing the reference solution. SWE-Bench Pro V2
describes this check for repaired instructions. Its specific choice to retain tests
is not a rule to preserve a defective skilleval verifier: correct defects in a new
version with fresh control evidence. [Engineer review](https://arxiv.org/html/2610.24206v1#S3.SS3)

Use deterministic observations for objective behavior and semantic assessment for
claims, completeness, alternatives and consequential omissions. Audit the whole
path from raw execution evidence to judge-visible material; a judge cannot recover
facts filtered out of its packet. Calibrate model judgments against independently
reviewed representative examples. Preserve disagreements, missing evidence and an
unresolved outcome. [Agent evaluation guidance](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)

Track false acceptance, false rejection, unresolved, missing and invalid results
with explicit denominators per criterion/task family. Record disagreement between
independent reviewers as well as judge agreement. Judge repetition tests stability,
not truth; several models may share a mistake. Choose error tolerances appropriate
to the decision and report uncertainty instead of declaring a universal agreement
threshold. An
attached review file establishes provenance only; it is not authenticated independent
approval. Existing [reliability](../system/RELIABILITY.md) and
[calibration](../system/CALIBRATION.md) evidence retain their stated limits.

## Human involvement

Routine evaluation should proceed through judges and bounded agent follow-up.
Investigate factual uncertainty with retained evidence, source inspection or a
targeted check; use another judge when an independent interpretation is likely
to resolve a consequential disagreement. Missing evidence may remain a qualified
unknown without creating a human task. Accept alternative valid solutions when
the brief delegates those choices.

Escalate only material questions that still require owner intent, unavailable
domain knowledge or unresolved interpretation. State the precise question, what
was already checked, why automation cannot settle it, and what the answer changes.
Keep artifact browsing optional and attach relevant excerpts directly. Optional
calibration sampling is separate from this exception queue; it does not become
routine approval homework or a gate on exploratory runs. Stronger reliability
claims still require the independent support described above.

The [local results view](../system/RESULTS.md) implements this presentation and
response boundary over explicitly authored synthesis. Citation validation checks
source identity and excerpt ranges, not the correctness of the synthesis or its
decision to escalate. Operator responses remain separate records.

### Independent review

The maintainer decided on 2026-11-20 that independent review is performed mostly
by agents in fresh review sessions, escalating to the maintainer only when
absolutely necessary. This covers the reviews that gate scored or general claims:
acceptance-map scope and brief sufficiency, representative verdict and label
audits, specification-quality audits and grader qualification for scored admission.

Policy is provider-agnostic: task agents, judges and reviewers may each use the
Codex or Claude route, chosen per study and declared before dispatch. The stack
comparison uses Codex throughout
([DR-2026-12-08](DECISIONS.md#dr-2026-12-08-measure-an-installed-skill-stack-in-stages-on-borrowed-infrastructure)). The invariant
is session independence: the reviewer starts a fresh model session from the
retained evidence, with no exposure to the producing or judging session's context,
and records its own verdicts before seeing the primary judgment. Preserve both
records and their disagreements. The reviewer may come from the same model family
as the artifact and primary judgment or from a different one; same-family
reviewers can share a model's blind spots. The limits above still apply.

Escalate only when:

1. the answer needs owner intent the brief did not delegate, such as whether an
   acceptance requirement or map scope reflects what the maintainer would accept,
   or a criterion change proposed after outcomes were seen;
2. a consequential reviewer disagreement persists (one that would change a
   task-level outcome, an acceptance requirement or an admission decision) after
   both reviewers investigated retained evidence and a targeted check or another
   fresh review pass could not settle it; or
3. no available reviewer can check the deciding evidence (unavailable domain
   knowledge, inaccessible sources, or behavior no retained observation covers)
   and the verdict gates a scored or general claim.

Do not escalate single-judge uncertainty (add a fresh review pass instead),
missing evidence that can remain a qualified unknown, authored-control results or
exploratory pairs. Escalations use the question format
above. Native audit records carry only a pending status and cannot yet record a
completed independent review; see the [backlog](BACKLOG.md).

## Model spend

The maintainer decided on 2026-11-20 how solver and judge runs consume model usage:

- Subscription quota only; no paid API runs. Current routes already enforce this:
  the [Codex gateway](../system/GATEWAY.md) uses an existing ChatGPT login with no
  Platform API-key mode, and [Claude judges](../system/CLAUDE-JUDGES.md) require a
  first-party subscription login with no API-billing fallback. API-equivalent
  estimates remain comparison scenarios, not spend.
- Executor choice is per study and declared before dispatch; no stage is
  permanently assigned to a provider. Switching a study's provider or model
  between nights confounds the comparison, so choose by subscription headroom
  only between studies (amended 2026-12-04). Today judges and synthesis can
  select either route; task agents run only on the Codex route until a Claude
  solver route has its own treatment and context qualification.
- Schedule large runs overnight on the maintainer's always-on Mac mini, in a
  persistent terminal session with logs outside tracked source.
- Every run declares a per-run cap before dispatch.

The cap counts attempts, not tokens. Tokens cannot bound a run in advance. Usage is observed only
after requests complete, interrupted attempts can leave canonical accounting
incomplete, the Claude route keeps one terminal usage snapshot without request
counts, and subscription quota is not denominated in observed tokens. Attempts are
already what the [study controller](../system/STUDIES.md) freezes and enforces: a
plan fixes tasks, repetitions, arms and the retry limit, and its preparation
receipt reports the reserved attempt and provider-request ceilings. Each attempt is
bounded by its native deadline (1,800 seconds by default for task agents, 900 for
judges) and, on the Codex route, `max_requests_per_attempt`.

A run's declared cap therefore states:

- the maximum task-agent attempts, including retries, which is the frozen plan's
  reserved attempt ceiling;
- the maximum judge and synthesis invocations, counted separately and including
  corrections and failed invocations; and
- the worst-case wall-clock those imply under sequential execution (attempts ×
  deadline), which must fit the scheduled window.

The controller enforces the task-agent ceiling through the frozen plan. Separate
judge and synthesis invocations have no run-level counter, so the operator enforces
their declared count. Report observed consumption against the cap afterwards;
missing usage stays unknown. Treat a provider usage-limit stop as an interrupted
run, not a task outcome.

### Quota reserve

The cap exists so an unattended run cannot exhaust the subscription quota the
maintainer needs the next day, and still finishes inside its window. The
maintainer decided on 2026-12-04 to enforce this with a reserve rather than a
pre-run calibration (superseding the 2026-11-26 calibration plan):

- Before each attempt, read the provider's weekly window from the maintainer's
  local usage monitor. Start no attempt when the remaining share is at or below
  the declared reserve, when the reading is missing or stale, or after a
  usage-limit stop in the same run.
- A run also declares a maximum number of attempts and a start-time cutoff. An
  attempt already running is never interrupted.
- Record the quota readings before and after each night. The first night's
  observed yield, in attempts per night, sets expectations for later scheduling.

Count attempts, not task pairs. The earlier "task pair including downstream
implementation" unit applies only to specification-handoff tasks.

## Plan comparisons before dispatch

For an explicit-use effect estimate, define the effect of assigning the skill across
the declared tasks. Exploratory pairs can report descriptive observations while
that design is developing. Do not discard ON attempts because consultation was
not observed.
Pin the skill closure, ordinary context, model/harness/environment, budgets,
first-attempt/retry rules, primary outcomes, exclusions and stopping rule. Preserve
all attempts, failures and unknown consumption. Skill/context overhead belongs in
solver consumption; grading and infrastructure spend remain separate.
This comparison estimates the effect of the supplied skill package. Claims about
which instruction or resource caused the effect require additional controls or
ablations; they are not implied by an ON/OFF difference.

Use paired same-task ON/OFF observations. Summarize repetitions within task and
account for shared repository/task-family provenance in uncertainty estimates.
Choose independent tasks and repetitions from the smallest useful effect and desired
precision/power, informed by variability. Repeating one exposed task cannot establish
transfer. No fixed number of probes, cases or repeats supplies qualification.
[Miller's statistical treatment](https://arxiv.org/html/2411.00640v1)

METR's hierarchical bootstrap across families, tasks and attempts is one concrete
precedent. It does not eliminate external-validity uncertainty or make intervals
reliable with too few independent groups. Until the population and grader support
inference, report task-level descriptive results. [METR methods](https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/)

## What a small study can detect

Size the claim to the sample before running. The figures below come from a
simulation with widely spread task base rates and a paired analysis by task;
they are planning estimates, not measurements of any skill.

| Tasks × repetitions per arm | 95% interval on the pass-rate difference | Chance of detecting a 12-point gain | Chance of detecting an 18-point gain |
| --- | --- | --- | --- |
| 10 × 3 | about ±18 points | 8% | 16% |
| 20 × 3 | about ±13 points | 30% | 66% |
| 40 × 3 | about ±9 points | 68% | 96% |
| 80 × 3 | about ±6 points | 96% | 100% |

More repetitions help less than more tasks, because differences between tasks
dominate the variance. Tasks from one repository are not independent, so a pool
drawn from few repositories is worth fewer tasks than its count. With fewer than
a few hundred observations, prefer exact or Bayesian intervals to normal
approximations ([Don't Use the CLT in LLM Evals](https://arxiv.org/abs/2503.01747)).

Published comparisons put most skills' pass-rate effect within a few points of
zero ([sources](SOURCES.md#field-survey-2026-12-07)). So a small study reports
verdicts it can support: the skill does not activate, costs without a measurable
change, harms, helps, or the result is inconclusive. "No measurable change"
needs a declared equivalence margin; a wide interval around zero is
inconclusive, not evidence of no effect. Token and time differences are
continuous and paired, and reach significance at sample sizes where pass rate
does not.

Include these controls in any skill comparison:

- An inert arm of matching size. Added context alone has shifted both outcomes
  and cost in published placebo-controlled comparisons.
- Activation recorded per attempt. Without an explicit request, reported
  activation ranges from 41% to 62% of eligible tasks, so an unactivated skill
  was never tested.
- Pinned model, client version and effort, recorded from the effective
  configuration and not from the request.
- Arms interleaved in random order, each attempt in a fresh workspace.
- Hidden tests supplied only after the solver finishes, with solver edits to
  test files reverted before grading.
- Matched resources and timeouts across arms.

## Tools and current boundary

Use ordinary issue/PR and Git tooling to retain source work, runtime containers/VMs
to reproduce it, the repository's native tests and database/API/browser observations
to inspect behavior, and bounded mutation/property/state-transition checks where
justified. A readable evidence viewer, reviewer annotations and a versioned manifest
matter more than choosing another all-in-one benchmark runner. Statistical notebooks
or established analysis libraries are appropriate once the analysis and independent
sample units are defined; no new analysis dependency is selected here.

The implemented operator acceptance artifact pins task/package identities, validates
probe IDs and JSON Pointers, records semantic routes and open gaps, and hashes optional
control/review attachments. Mapped study plans recheck it before each dispatch.
Its output always leaves semantic validity unassessed and scored admission false.

An assessment can opt into requirement-level judgments through
[`acceptance-requirements-v1`](../system/CALIBRATION.md#requirement-level-repair-and-document-judgments).
The judge receives a limited projection of the frozen requirements alongside
the original request and source; it must verify those claims rather than treat
the map as ground truth. Reports expose missing and unresolved requirements
separately from the broad rubric verdicts. Neither complete coverage nor agreement
with authored labels supplies independent validity.

The operational-metrics pilot combines source inspection with retained
[browser/API observations](../../examples/document/operational-metrics/downstream/README.md).
Each candidate gets a reviewed interaction driver for its actual design, while
the fixtures and original acceptance contract remain fixed. The observer records
states and side effects; the semantic judge decides what they establish. An
observer failure is not automatically a feature failure. A generated specification
guides the implementer but cannot redefine the downstream acceptance contract.
Unmapped development workflows remain available and are labeled as such; select the
mapped policy when criteria are ready to freeze. Raw result selection,
mechanical acceptance and legacy judge packets retain their existing semantics.

The completed-session development pair now has audited v3 packet readback,
supplementary lifecycle observations, fresh investigative judgments and explicit
outcome selection. Its separate automated source audit is not independent
validation. [Independent review](#independent-review) of task scope, legitimate
alternative repairs and remaining mapped gaps is still needed before relying on that
grader for scored or general effectiveness claims; exploratory comparisons can
proceed with those limits declared.
Keep supported test reports separate from broad completion claims contradicted by
behavior: the latter can overlap the task-contract verdict and must not be counted
as an additional independent defect. Methodology
metadata and retrospective maps do not lift those limits. Independent grader
qualification and a defensible held-out
population remain prerequisites for scored skill-effect claims. Engineering work,
offline checks and exploratory model runs can proceed while those questions are open.
