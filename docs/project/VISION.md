# Vision

Skilleval should answer a practical question for someone who keeps agent skills
installed: do these skills earn the context they consume, and do they change
outcomes on the work I actually delegate? Every installed skill adds its listing
to every request and its body when it activates. That cost is certain. The
benefit has to be shown. Compare the same agent with and without the skills on
realistic, relevant work, measuring outcomes alongside tokens, cost and time.
The first audience is a person deciding which skills to keep, revise or remove.
Claims about skills in general come second.

This is a standalone evaluator for independently supplied skills from any source.
No particular skill collection is privileged, and comparing an adaptation with
its upstream version is outside the initial scope. Source popularity can motivate
selection; it does not establish quality or effectiveness.

Work in stages, cheapest first. An inventory measures what every installed skill
costs per request, how skills overlap, and how often each activates in real
sessions. A stack comparison then runs the whole installed stack against no
skills and against an inert stack of the same size. A collection from another
author is an alternative stack on the same tasks. Single-skill comparisons
follow only for skills that activate and plausibly affect the work.
[DR-2026-12-08](DECISIONS.md#dr-2026-12-08-measure-an-installed-skill-stack-in-stages-on-borrowed-infrastructure)
owns the current design.

Be explicit about what a study can detect. Published comparisons find that most
skills change pass rates by a few points at most, while cost changes are easy to
measure. A small study can show that a skill does not activate, harms, or clearly
helps, and what it costs. It cannot separate a small gain from none. Calling a
skill's effect negligible needs a margin declared in advance and an interval
inside it; otherwise the outcome is inconclusive, and a report says so beside
each verdict.

Evaluate each skill as its author shipped it, preserving its references, scripts,
assets and required resources. If a package requires a broader workflow, evaluate
it within that workflow or defer it; do not remove required behavior and call the
result an evaluation of the original skill. A single workflow skill can be
evaluated through its artifact and that artifact's downstream use. Declare which
stage receives the skill and keep downstream capabilities comparable.

The unit of work is a reproducible task with an explicit environment and evidence
contract. The unit of comparison is a matched experiment with a vanilla baseline,
a precisely identified skill treatment, repeated attempts, and separately
versioned assessments. Preserve execution failures, missing observations, novel
findings, and inconclusive comparisons. Natural discovery and explicit invocation
are different treatments and answer different questions. A stack comparison
installs the skills and lets the agent discover them, because that is how the
context cost is paid. A single-skill comparison may name the skill through the
harness's supported invocation route, as a best case; its OFF arm supplies the
same task without that skill or request. Record which treatment a result used
and whether each attempt activated a skill. Include an inert arm of matching
size, so an effect of added context is not credited to a skill's content. Keep
the task brief, ordinary repository guidance, environment, model/effort,
capabilities and budget policy comparable. Freeze the complete skill packages
and any invocation difference. If supplied helpers change capabilities, declare
that package treatment rather than attributing its whole effect to prose. Record
consultation failures without discarding them.

Task-specific context exclusions are an explicit intervention, not the default
meaning of vanilla. When prior artifacts are deliberately withheld, freeze the
same selection for both arms and retain the removed-file inventory, reasons and
source identity outside solver input. Prevent retrieval through imported Git
history, retain ordinary project instructions, and qualify the resulting task.
Interpret results within that selected context; withholding examples does not
establish that a model lacks familiarity with their conventions.

Operator machine state is outside the experimental input. Host parent-directory
and global instructions, personal skills, memories, plugins, hooks, configuration,
shell state and prior sessions must not enter either arm. The captured task
repository's ordinary instructions remain part of the shared input; inspect any
dependencies on unavailable external guidance before selecting the task. Record
the effective harness context and validate contamination controls on the actual
execution route, including a known-positive case. A fresh directory or an
unmatched text search alone does not establish isolation.

Review tasks supplied the first implementation and exposed historical cases
developed the instrument. The evaluation population must now follow each selected
skill's intended work and plausible contribution. Choose meaningful tasks and
independent outcome criteria before looking at treatment results; do not turn
skill instructions into a checklist that rewards their own use. Small authored
grader controls are sanity checks, not representative task evidence. General
effectiveness claims need a task population with declared repository and language mix, difficulty, natural
versus seeded defects, and exposure history. A convenient case collection alone
does not establish representativeness.

Use development pilots to identify ceiling effects, infeasible tasks and grader
gaps, then freeze separate evaluation tasks. Do not select the final population
only from vanilla failures or skill wins. Measure ordinary and challenging work
separately where relevant; difficulty alone is not relevance. Support the task
and grader adapters required by selected skills rather than forcing every task
into a review report.

Workflow skills may improve requirements, scope decisions, verification, or
handoffs even when both agents can implement the underlying feature. Observe
those behaviors in retained work, and judge their usefulness against the user's
need. Following the skill's procedure, producing more documentation, or matching
its template is not sufficient evidence of improvement. When a spec or plan is
the deliverable, assess both the artifact and the resulting work where practical;
judge implementation against the original need and repository contracts rather
than allowing a generated artifact to redefine success.

Prefer outstanding maintainer work that can yield a useful contribution. Freeze
the source, ordinary context, dependencies and acceptance contract before running
each arm in an isolated environment. Preserve that experimental baseline when a
candidate later becomes a real contribution: review, integration adjustments and
publication happen separately and cannot rewrite the recorded result.

Quality and efficiency are joint outcomes. Report task-specific quality, accepted
outcomes, failure rates, token categories, cost and elapsed time separately, with
paired differences and uncertainty. Include skill loading and subsequent context
overhead in task-agent usage. Keep evaluation/judge spend separate; retain failures
and retry costs under the declared attempt policy. An early cheap failure is not
an efficiency win, and higher quality at higher cost is an explicit tradeoff.
For linked stages, retain stage-level consumption and the combined cost of
producing and using the artifact, including clarification and rework.

Validate usage semantics at the observed harness/provider version before summing
or pricing them; cached tokens, per-turn observations and totals can overlap.
Preserve missing fields as unknown. Distinguish provider-reported charges from
estimates using a dated, source-backed rate schedule; a price-equivalent estimate
for subscription-backed execution is not an observed bill. Separate agent time
from environment setup, cleanup and grading. Compare under the same budget ceilings
while retaining actual consumption, cache behavior and all attempts.

Success means a maintainer can inspect why a run was valid, why a judgment was
made, and what a comparison can support. A result can be useful when it shows no
clear difference. Generic methodological overlap with vanilla is a legitimate
outcome, not a reason to change the scoring after seeing results.

The project owns as little as the question needs: deriving tasks from a
maintainer's own commits, defining the comparison arms, and reporting what a
result supports. It borrows execution, isolation, agent adapters, transcript
capture, task-validity rules, statistics and static skill checks from maintained
projects, and records each adoption with its source and license. Skills remain
independently versioned inputs. Repositories providing task evidence remain
independent projects. Do not depend on sibling checkouts.

Executable checks establish objective outcomes where possible. Semantic judges
assess claims against source and observations, with evidence citations and an
unresolved option. Independent agent review in fresh sessions handles disagreement,
novelty, and calibration samples, escalating to human adjudication only when
[necessary](MEASUREMENT.md#independent-review). No lexical matcher or model judge
alone is the authority on review quality. Judge reliability must itself be
measured before a score is used to rank skills.

Initial non-goals: a universal benchmark leaderboard, automatic skill optimization,
multi-tenant hosted execution, an agent framework, a task runner, or an isolation
engine. Python owns the experiment core; TypeScript is reserved for a later
evidence and review UI; native task tooling remains in its original language.
