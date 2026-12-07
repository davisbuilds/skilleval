# Decisions

Durable direction decisions, especially negative ones that the source cannot
reveal. Each records its evidence and the conditions that reopen it.
[ROADMAP.md](ROADMAP.md) owns current sequencing; [MEASUREMENT.md](MEASUREMENT.md)
owns comparison design and spend policy.

## DR-2026-12-04: Single-skill v0 before platform breadth

Status: accepted by the maintainer on 2026-12-04.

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
