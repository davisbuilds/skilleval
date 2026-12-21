# Decisions

Durable direction decisions, especially negative ones that the source cannot
reveal. Each records its evidence and the conditions that reopen it.
[ROADMAP.md](ROADMAP.md) owns current sequencing; [MEASUREMENT.md](MEASUREMENT.md)
owns comparison design and spend policy.

## DR-2026-12-08: Measure an installed skill stack in stages, on borrowed infrastructure

Status: proposed on 2026-12-08 from the maintainer's stated direction; merging
this record accepts it. It replaces the study design and the run command of
[DR-2026-12-04](#dr-2026-12-04-single-skill-v0-before-platform-breadth) before
any arm was dispatched. That record's narrowing, freezes and guardrail stand.

### Context

DR-2026-12-04 delivered its first two steps. The host-native route passed its
canary, `native check` runs hidden tests inside the solver sandbox, and 13
bug-fix tasks from the maintainer's repositories validated: each hidden test
fails at the base and passes at the reference fix. Five findings arrived before
the first ON/OFF attempt.

- **The planned study could not answer its question.** With 10 evaluation tasks
  and 3 repetitions per arm, a simulated paired comparison detects an 18-point
  pass-rate gain about one time in six, and its 95% interval is about ±18
  points. Detecting a 10-point gain needs roughly 85 tasks at 3 repetitions
  ([Miller](https://arxiv.org/abs/2411.00640)). Cost and time differences are
  continuous and paired, so the same runs estimate them well.
- **Published effects are smaller than that.** A study of 98 skills with explicit
  invocation on two coding agents reports a mean pass-rate change of +0.34
  points, with 92 skills showing no significant effect
  ([SWE-Skills-Bench](https://arxiv.org/abs/2603.15401)). Repository context
  files changed success insignificantly and raised cost by about 20%
  ([Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988)). Gains near 16 points
  come from curated task-specific knowledge
  ([SkillsBench](https://arxiv.org/abs/2602.12670)). Without an explicit
  request, reports put skill activation between 41% and 62% of eligible tasks.
  [SOURCES.md](SOURCES.md#field-survey-2026-12-07) records how each figure was
  checked.
- **The host sandbox bounds task fidelity.** In one task's repository, 25 of 146
  test files fail at the base inside the sandbox, and 22 of those open a local
  listener. The sandbox denies sockets. The host runs real loopback services, so
  opening loopback would let solver code reach them. Each repository also needed
  hand fixes to interpreter paths and read grants.
- **Hand screening, not supply, limits the task count.** Mining found 617
  candidate fix commits that change both tests and source. Reading 49 by hand
  produced the 13 tasks.
- **Maintained projects now cover most of what this repository built.** A
  container runner with separate grading, network policy and per-run skills, the
  fail-to-pass and pass-to-pass validity rules, placebo-controlled skill
  comparisons and static skill checks all exist as open source. None surveyed
  derives hidden-test tasks from a maintainer's own commits and grades them under
  real isolation.

The maintainer restated the objective on 2026-12-08. First: does my own installed
skill stack earn the context it consumes and change outcomes on my own work?
Second: the same for popular public skill collections. General claims come after
both. Subscription login only. Own as little as the objective needs.

### Decision

1. **Unit of evaluation.** The first unit is the installed stack, not one skill.
   A collection from another author is evaluated the same way, as an alternative
   stack on the same tasks.
2. **Three stages, cheapest first.**
   - **Inventory** covers every skill and spends no model quota. It records the
     tokens each skill's listing adds to every request, the size of its body,
     overlapping descriptions, and how often it activates in the maintainer's
     real sessions.
   - **Stack comparison** is one paired study on tasks from the maintainer's own
     commits. Its arms are no skills, the stack installed, and an inert stack of
     the same size. Skills are discovered naturally, because that is how the
     context cost is paid.
   - **Single-skill follow-up** covers only skills that activate and plausibly
     affect code. It names the skill explicitly, as a best case. A skill that
     changes nothing when forced is a candidate to remove.
3. **Verdicts, not point estimates.** A stage reports one of: does not activate,
   costs without a measurable change, harms, helps, or inconclusive. "Costs
   without a measurable change" requires the interval to lie inside an
   equivalence margin fixed in the plan. An interval that spans both zero and a
   worthwhile gain is inconclusive, and is reported with the measured cost and
   the interval; it is not a reason to remove a skill by itself. A gain below
   about 10 points per skill cannot be told from zero at an affordable task
   count, so many pass-rate results will be inconclusive. The plan states how
   the maintainer decides in that case, from cost, activation and judgment. The
   report states this limit beside every verdict.
4. **Outcomes.** Tokens, time, activation, hidden-test pass, pass-to-pass
   regressions and partial fail-to-pass counts are reported separately. Pass rate
   carries an interval and is not the headline of a small study. Behaviour
   changes are evidence about mechanism, not about benefit.
5. **Controls no stage skips.** An inert arm of matching size; activation
   recorded per attempt; pinned model, client and effort; arms interleaved in
   random order in fresh workspaces; tasks, outcomes and the verdict rule written
   before any arm runs; screening runs never reused as arm data.
6. **Tasks.** Tasks come from the maintainer's own fix commits. Validity follows
   the field's rule: fail-to-pass and pass-to-pass sets computed in the grading
   environment itself, at the base and at the reference fix, repeated to drop
   unstable tests. Tests that cannot run there fall out without a hand-kept
   list. Derivation is automated so the pool can reach dozens of tasks. The 13
   validated tasks seed it.
7. **Ownership.** This repository owns three things: deriving tasks from a
   maintainer's commits, defining the arms, and the report. It borrows the
   runner, isolation, agent adapters, transcript capture, validity rules,
   statistics and static checks from maintained projects. Record each adoption
   in [SOURCES.md](SOURCES.md) before depending on it.
8. **Credentials.** Solvers use a subscription login. Evaluation runs use a
   login dedicated to them, never the maintainer's working login.
9. **Three checks precede any build.**

| Check | Passes when | If it fails |
| --- | --- | --- |
| Inventory of the installed stack | Listing cost, body sizes, overlaps and real-session activation are reported for every installed skill | Report which measure is unavailable and why |
| Runner | One task from the repository with listener-based tests runs on the candidate container runner on the maintainer's machine: the image builds, the tests the host sandbox blocks pass, the solver runs on a dedicated subscription login with general internet denied, a skill can be added per run, and usage and transcript are retained | Name the failing property, then choose between another runner, a bare container under existing code, or the host route with its stated limits |
| Task supply | Automated validation runs over a sample of mined candidates with no hand reading, and reports the yield and each rejection reason | The stack comparison uses the tasks that exist and reports what it can detect |

10. **After the checks**, write the stack comparison's plan and record it here
    as an amendment. Retire code that an adopted runner replaces in a separate
    change that names the replay capability lost.

### What this replaces

- The single-skill study in decision 1 of DR-2026-12-04 is not dispatched. Its
  validated tasks, canary evidence and difficulty screen are kept.
- The `skilleval run` command in decision 3 is on hold. An adopted runner
  supplies repeated unattended attempts; the quota reserve still applies.
- "Natural discovery is a later experiment" no longer holds: the stack
  comparison uses it.
- Where a revisit trigger or amendment in DR-2026-12-04 says "v0 is complete",
  read "the stack comparison has reported". The three model tiers carry over as
  strata only if the plan amendment keeps them.

### On hold until the runner check concludes

The host solver route, `native check`, prepared solver environments and the
study controller take bug fixes only. They remain the fallback if no runner
passes.

### Amendments to this decision

- **Credentials (2026-12-09, maintainer).** Decision 8 and the runner check no
  longer require a dedicated login. Runs use the working subscription login, and
  every run records the login's refresh state before and after. A runner that
  copies the login into a container must not refresh it there: dispatch is
  refused, or the host login refreshed first, when the login is near the client's
  refresh point. Add a dedicated login only if a run rotates the working login
  or runs become concurrent.
- **Model (2026-12-09, maintainer).** The stack comparison starts with one
  stratum, the mid-tier Codex model (Terra). Effort stays high, as in the
  earlier screen. Other tiers follow only if the plan amendment adds them.
- **Check results (2026-12-09).** The inventory reported every measure. The
  runner check passed on Harbor; login rotation inside a container was not
  exercised because the login was not near its refresh point. The parts on hold
  stay bug-fix-only until the maintainer decides on adopting Harbor.
  [ROADMAP.md](ROADMAP.md#development-observations-informing-this-sequence)
  summarizes both.
- **Runner (2026-12-09, maintainer).** Harbor is adopted as the runner, pinned at
  0.27.0 in a separate locked tool project ([tools/harbor](../../tools/harbor/README.md))
  rather than as a dependency of the `skilleval` package. skilleval exchanges
  task directories and result files with it. A canary with no model calls runs
  before any Harbor, engine or profile change is relied on. The host solver
  route and the frozen VM route remain until a retirement change lists what they
  provided that Harbor does not: the VM route kept credentials and controller
  files out of the solver's reach, while Harbor's Codex adapter places a copy of
  the login inside the solver's container. Until AGENTS.md's "Keep credentials
  on the host" guardrail is amended to match the credentials amendment above,
  Harbor runs only agents that need no login, such as the canary's.
- **Credential guardrail (2026-12-18, maintainer).** AGENTS.md now allows a
  Harbor run of a login-based agent to copy the working subscription login into
  the solver's container, under the conditions in
  [tools/harbor](../../tools/harbor/README.md#logged-in-runs). This lifts the
  limit at the end of the runner amendment above. The host-only boundary still
  holds everywhere else. Runs may also overlap on the working login while it is
  well short of its refresh point, which replaces the credentials amendment's
  call for a dedicated login once runs become concurrent.
- **Claude Code token (2026-12-20, maintainer).** The same exception covers a
  Claude Code subscription token made for runs and placed in the solver's
  environment, under the conditions in
  [tools/harbor](../../tools/harbor/README.md#logged-in-runs). The token is
  valid for a year and no way to revoke one token is documented.
- **Subagents (2026-12-09, maintainer).** Solvers in the stack comparison may
  start subagents, as in the maintainer's sessions. Skill reads are recorded
  separately for the main run and each subagent.

### Revisit

- No runner passes the check.
- The supply check yields too few tasks for the stack comparison to detect harm
  or a large gain.
- The inventory shows the stack almost never activates in real sessions. The
  stack comparison then measures listing cost alone, and single-skill follow-up
  moves ahead of it.
- Paying per request through an API key becomes acceptable, which widens the
  runner choice and gives exact cost accounting.

## DR-2026-12-04: Single-skill v0 before platform breadth

Status: accepted by the maintainer on 2026-12-04. Decision 1's study design and
decision 3's run command were replaced before dispatch by
[DR-2026-12-08](#dr-2026-12-08-measure-an-installed-skill-stack-in-stages-on-borrowed-infrastructure).
The narrowing, the canary gate, the freezes and the guardrail stand.

### Context

Six weeks in, the project held about 24,000 source lines, 30,000 test lines and
18 system references. It had about four single development pairs, each in a
different task family (review/repair, document, specification-to-implementation,
completed-session repair), and no repeated pair for any skill. Three
`deep-research` generations on 2026-12-01 stopped at source-content controls or
an interrupt before any task attempts finished. The latest needed about 1,200
lines of controller code written for that one run, outside the CLI.
Infrastructure breadth had outrun the evidence it was meant to produce.

The binding constraint on the core question ("does this skill change outcomes,
and at what cost?") is the number of independent tasks a study can afford.
Infrastructure is not the constraint. The VM route makes each new task expensive:
it needs its own image, environment qualification and gateway compatibility.

### Decision

1. **The next milestone is v0:** one credible ON/OFF result for one skill.
   - **Skill:** the captured diagnosing-bugs skill with its complete package.
   - **Tasks:** about 12 evaluation bugs plus 3 development bugs from real fix
     commits, chosen by a rule written before any run. Select on task properties,
     never on arm outcomes. Freeze the evaluation set before dispatch.
   - **Task validity:** a hidden test fails at the base revision and passes at
     the reference fix, and the existing suite's baseline is recorded.
   - **Solver:** Codex, host-native, with a disposable HOME/CODEX_HOME, a fresh
     workspace outside any operator checkout, and the native sandbox. One model
     and effort for the whole study (amended: three model tiers, see
     [amendments](#amendments-to-this-decision)). ON adds the explicit invocation and the
     installed skill; OFF gets the same brief without them. 3 repetitions per
     arm, randomized order.
   - **Outcome:** the primary outcome is that the hidden tests pass and the
     existing suite shows no new failures. The secondary outcome is one blind,
     non-gating static judge with a short task rubric.
   - **Audit:** a fresh-session reviewer covers every discordant pair plus a
     random sample of about 20%, recording its verdicts before seeing the judge's.
   - **Cost:** task-agent tokens by category and agent time per attempt, as the
     harness reports them, plus the nightly quota-window change.
   - **Report:** one markdown report with per-task results, the paired difference
     in pass rate with uncertainty resampled by task, the token and time ratios,
     failures, unknowns and audit disagreements. An inconclusive result is a
     valid outcome.
   - **What v0 can show:** about 12 tasks can detect a large outcome effect and
     estimate cost overhead well. It cannot detect small effects.
2. **Gate on a canary before trusting host-native repair execution.** Plant
   markers in the real HOME configuration, in a sibling checkout and in the data
   store, plus a known-positive marker in the workspace's own instructions. Run
   the solver and inspect the retained evidence. Run checks on agent-written code
   under the same sandbox or in a disposable container. If the canary fails, the
   VM stays the code-task route and v0 shrinks to fewer tasks.
3. **One run command.** `skilleval run` executes a frozen plan unattended. It
   stops starting attempts once the provider's remaining weekly quota reaches a
   reserve, honors a start-time cutoff and a per-attempt timeout, and appends
   attempt records. No run gets its own controller.
4. **Frozen subsystems** keep passing the gate and accept bug fixes only, with
   no new features. Each comes back only on the evidence listed below.
5. **Guardrail:** every pull request names the planned run it unblocks and the
   observed failure that requires it. At most one study is active at a time.
6. **Provider expansion follows v0.** Claude solvers, cross-provider judges and
   other harnesses wait for a completed v0 report.

### Frozen subsystems and revisit triggers

| Subsystem | References | Revisit when |
| --- | --- | --- |
| VM route: smolvm, solver boundary, admission, qualification, lifecycle, lane readiness, gateway and vendored OpenBench | [ENVIRONMENT](../system/ENVIRONMENT.md), [GATEWAY](../system/GATEWAY.md), [NATIVE](../system/NATIVE.md), [TASK-PRESENTATION](../system/TASK-PRESENTATION.md) | The host-native canary shows contamination or the solver reaching grading material, or a selected task needs isolation the native sandbox cannot give |
| Claude subscription judges and VM investigation tools | [CLAUDE-JUDGES](../system/CLAUDE-JUDGES.md) | v0 is complete and provider expansion is selected, or audit disagreements turn on behavioral claims a reproduction would settle |
| Linked-stage handoffs and the operational-metrics pilot | [HANDOFFS](../system/HANDOFFS.md) | v0 is complete and the next skill's value lies in an artifact a later stage consumes |
| Research route and the reusable-agent-learning pilot | [RESEARCH](../system/RESEARCH.md) | As above, plus a judge that can verify claims against retained sources on 2–3 pilot reports |
| Results view and agent synthesis | [RESULTS](../system/RESULTS.md), [SYNTHESIS](../system/SYNTHESIS.md) | Reading markdown reports becomes the review bottleneck, or a second consumer exists |
| Authored calibration and reliability controls | [CALIBRATION](../system/CALIBRATION.md), [RELIABILITY](../system/RELIABILITY.md) | The fresh-session audit finds judge/reviewer disagreements that change outcomes; build controls aimed at that failure class |
| Retention, store index and legacy relocation | [STORAGE](../system/STORAGE.md) | Disk pressure or entry count makes manual closeout costly |

[TASKS](../system/TASKS.md), [REPAIRS](../system/REPAIRS.md),
[SOURCE-CAPTURE](../system/SOURCE-CAPTURE.md), [STUDIES](../system/STUDIES.md),
[ACCOUNTING](../system/ACCOUNTING.md) and [ARCHITECTURE](../system/ARCHITECTURE.md)
stay active and should shrink toward the v0 path as it lands.

**Candidates to cut after v0:**
- the legacy review family (native review reconstruction, its examples and
  citation correction);
- the VM and gateway stack, if v0 completes without them and the canary holds.

Nothing is deleted before then.

### Amendments to earlier decisions

- **Quota (amends 2026-11-26).** A reserve gate on the provider's weekly window,
  plus a maximum number of attempts per night, replaces the pre-run calibration.
  The first night's observed yield sets expectations. The "task pair including
  downstream implementation" unit applies only to specification tasks; v0 counts
  attempts.
- **Executor (amends 2026-11-20).** Provider and model are chosen once per study,
  not per night by headroom, because switching mid-study confounds the
  comparison. Choosing by headroom applies only between studies.
- **Unchanged:** independent review in a fresh session, the same model family
  allowed, and escalating to the maintainer only when necessary.

### Amendments to this decision

- **Model tiers (2026-12-04, maintainer).** "One model and effort" becomes three
  Codex models at one fixed effort: the main coding model, a mid-tier model and a
  low-cost model. Each is its own stratum with the full ON/OFF design and 3
  repetitions, so the study asks whether the skill's effect differs by tier.
  Report each stratum's paired difference; a pooled estimate is secondary. The
  strata belong to the one active v0 study, not three studies, and the model
  never changes within a stratum. This triples the attempts (about 216 for 12
  tasks). If the quota reserve cannot cover every stratum, the main model's
  stratum completes first.
- **Difficulty screens are not arm data.** A vanilla screen of draft tasks with
  one of the study models is task-property evidence only. Dropping the tasks it
  solves pushes that stratum's OFF pass rate toward zero by construction, so any
  such drop is a maintainer decision recorded with its effect on that stratum.

### Revisit

After the v0 report, or if the host-native canary fails.
