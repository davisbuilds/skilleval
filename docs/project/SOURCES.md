# Evaluated sources and reuse candidates

This is a dated source register. An entry does not claim that an upstream has
been installed, run or adopted. Recheck a pinned revision before depending on
its behavior. Two research passes are recorded: a field survey on
**2026-12-07**, below, and the original design investigation of **2026-10-27**
after it. Where they disagree, the survey is newer.

The only incorporated external code is the OpenBench gateway, at the exact
revision recorded below. Declared Python dependencies are owned by
`pyproject.toml` and `uv.lock`.

## Field survey (2026-12-07)

[DR-2026-12-08](DECISIONS.md#dr-2026-12-08-measure-an-installed-skill-stack-in-stages-on-borrowed-infrastructure)
rests on this survey. It asked what already exists for running coding-agent
tasks, building tasks from real commits, and measuring skill effects. The
earlier pass treated most of these as design influences and missed several that
existed at the time.

How entries were checked: **source** means source files were read at the upstream
head; **docs** means official documentation was read; **paper** means the paper's
text was read through a summarizing fetch, so figures were extracted, not copied
by hand; **abstract** means only the abstract. Repository existence, license and
last push were confirmed through the GitHub API on 2026-12-07, and the listed
arXiv identifiers and titles through the arXiv API on 2026-12-08. No candidate
was run end to end. Treat every figure as reported by its authors.

### Runners and isolation

| Source | What it provides | Limits found | Checked |
| --- | --- | --- | --- |
| [Harbor](https://github.com/harbor-framework/harbor) v0.28.0, Apache-2.0 | Task directories with an environment, instruction, reference solution and tests; a container per trial; a separate verifier that receives tests after the agent finishes; per-phase network modes; a per-job skill option with a recorded digest; Codex and Claude Code adapters. The Codex adapter can upload a subscription login file | The subscription route is in source and absent from the agent docs. Codex runs without its own sandbox inside the container. Network enforcement on Docker changed across recent releases and has open issues. Telemetry is on by default | source, docs |
| [BenchFlow](https://github.com/benchflow-ai/benchflow) v0.10.5, Apache-2.0 | Skill arms, a recorded skill mode and results paired by task; network policies on Docker; runs SkillsBench | Drives Codex through an adapter pinned to an older client. A subscription login bypasses its model proxy, so budgets are refused and usage is agent-reported. Small user base | source, docs |
| [Inspect AI](https://inspect.aisi.org.uk/) with [inspect_swe](https://github.com/meridianlabs-ai/inspect_swe), MIT | Sandboxed tasks with no network by default; inference leaves through a host bridge | Its Codex agent requires API-key authentication. No subscription-login route was found | source, docs |
| [SWE-bench harness](https://github.com/SWE-bench/SWE-bench), MIT | Image builds, grading and log parsers | A grader, not an agent runner. ARM64 support is described as experimental | source |
| [Docker Sandboxes](https://docs.docker.com/ai/sandboxes/) | A micro-VM per sandbox with outbound traffic denied by default; a login token kept on the host | Proprietary CLI. Headless Codex runs and per-run policy were not confirmed | docs |
| [Apple container](https://github.com/apple/container), Apache-2.0 | One lightweight VM per container | Bring your own runner. Not tested | docs |
| METR Vivaria and Task Standard | Archived; the README points to Inspect | Not a candidate | source |

Harbor is the candidate for the
[runner check](DECISIONS.md#dr-2026-12-08-measure-an-installed-skill-stack-in-stages-on-borrowed-infrastructure).
The check passed on 2026-12-09 with Harbor 0.27.0 (0.28.0 was inside the
seven-day release cooldown) on a local container VM: allowlist enforcement held
during the agent phase, the subscription login worked, and `--skill` reached
Codex's natural discovery. Harbor's adapter copies the login into the container
and never writes it back. Its installed-version check reads merged stdout and
stderr, so a warning from a pre-installed Codex reads as the version; task images
must leave no Codex state behind. Adopted on 2026-12-09 as a separately locked
tool project, [tools/harbor](../../tools/harbor/README.md), with a canary for
upgrades.

### Building and validating tasks from commits

| Source | Method worth using | Checked |
| --- | --- | --- |
| [SWE-bench](https://arxiv.org/abs/2310.06770) and its harness | Fail-to-pass tests fail before the fix and pass after; pass-to-pass tests pass in both. A task needs at least one fail-to-pass test, and "resolved" means every test in both sets passes. Sets are computed per test from real runs, so a suite need not be green | paper, source |
| [SWE-Bench Pro V2](https://arxiv.org/abs/2610.24206) | Keep tests fixed and repair the brief: add required behaviour and the interface names the tests call, then confirm that a blind solver passes from the brief alone. Restore every path the test patch touches before grading | paper |
| [Why we no longer evaluate SWE-bench Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/) | Audits found many tasks whose tests were narrower or wider than the brief, and verbatim recall of reference patches | docs |
| [METR, 2026-03-10](https://metr.org/notes/2026-03-10-many-swe-bench-passing-prs-would-not-be-merged-into-main/) | Maintainer merge decisions ran about 24 points below test-pass rates. Passing tests is not the same as acceptable work | docs |
| [RepoLaunch](https://arxiv.org/abs/2603.05026), MIT | An agent builds a repository at a commit into an image with test commands and a log parser | paper; private or local repositories undocumented |

Mining pipelines built for public GitHub at scale solve a volume problem this
project does not have. Several small tools derive tasks from local commits; all
are recent and single-author, and none was inspected beyond its README.

### Measured skill and context-file effects

| Source | Design | Reported result | Checked |
| --- | --- | --- | --- |
| [SWE-Skills-Bench](https://arxiv.org/abs/2603.15401) v2 | 98 skills, explicit invocation, two coding agents | Mean pass-rate change +0.34 points; 92 of 98 with no significant effect, 4 help, 2 harm | paper |
| [SkillsBench](https://arxiv.org/abs/2602.12670) v4 | Curated task-specific skills, discovered and not named, 87 tasks | About +16.6 points overall, smaller for software engineering; some tasks negative | paper |
| [Signal or Noise?](https://arxiv.org/abs/2608.23067) | Injected skills against a length-matched irrelevant control, web development | Slightly negative pass-rate effects; large token increases; part of the loss attributable to length alone | paper |
| [Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988) | Context files on repository tasks, four agents | No significant success change; cost up about 20% | paper |
| [skill-placebo](https://github.com/simonether/skill-placebo), MIT | Popular skill collections against a same-length placebo, pre-registered | Pass-rate differences of −3 to +7 points with intervals near ±10, and one collection 20 points lower; the placebo alone raised cost | README |
| [Vercel, 2026-01-27](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals) | Framework tasks, skill versus a context-file index | The skill went uninvoked in 56% of cases | docs |
| [Tessl, proposed framework](https://tessl.io/blog/a-proposed-framework-for-evaluating-skills-research-eng-blog) and [paper](https://arxiv.org/abs/2606.17819) | Generated tasks graded by a rubric judge | Unforced activation 41% against 98% forced; about 30% of generated tasks leaked grading criteria; gains are rubric points, not test results | docs, paper |
| [How Well Do Agentic Skills Work in the Wild](https://arxiv.org/abs/2604.04323) | Forced versus retrieved skills | Skills loaded in 62% of trajectories; most of the forced gain disappears under retrieval | paper |

No published result grades a debugging-discipline skill on bug-fix tasks with
executable tests.

### Skill-comparison tools

| Source | What it does | Limits found | Checked |
| --- | --- | --- | --- |
| [placebo](https://github.com/liebesleid1905/placebo), Apache-2.0 | Static scan of listing cost, overlaps and broken references; trigger tests; a three-arm trial on tasks mined from a repository's history with paired bootstrap intervals and an equivalence test | Very small project. The commit's new tests sit in the workspace, the commit message is the prompt, and runs use git worktrees with the user's own setup, not isolation | README |
| [NVIDIA SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator), Apache-2.0 | Static validation and harness-compatibility checks without a model; a live tier measuring paired skill lift on Harbor | Described upstream as experimental. The live tier generates its own cases unless given a dataset | README |
| [agent-skill-eval](https://github.com/tardigrde/agent-skill-eval), MIT | With and without comparison, repeated runs, trigger rate, a Harbor container per trial | Very small project | README |
| [Anthropic skill-creator](https://github.com/anthropics/skills) | With-skill against baseline per authored prompt; trigger tests; flags assertions that do not discriminate | Tasks and grader come from the skill's own author | docs |
| [Tessl](https://docs.tessl.io/improving-your-skills/evaluate-skill-quality-using-scenarios) | Hosted scenarios generated from commits, graded by a rubric judge | Hosted and rubric-only; does not run a repository's tests | docs |

### Statistics

| Source | Use | Checked |
| --- | --- | --- |
| [Adding Error Bars to Evals](https://arxiv.org/abs/2411.00640) | Paired differences, clustered uncertainty, and choosing repetitions against between-task variance | paper |
| [Don't Use the CLT in LLM Evals With Fewer Than a Few Hundred Datapoints](https://arxiv.org/abs/2503.01747) | Exact or Bayesian intervals and hierarchical models for small samples | paper |
| [On Randomness in Agentic Evals](https://arxiv.org/abs/2602.07150) | Run-to-run variance of coding agents on repeated attempts | paper |

## Design investigation (2026-10-27)

The sections from here down record the original investigation and the material
incorporated from it. They are kept for provenance.

### Evaluation platforms, workflows, and research

| Source | What we evaluated / may adopt | Boundary for skilleval |
| --- | --- | --- |
| [Tessl scenario evaluation](https://docs.tessl.io/improving-your-skills/evaluate-skill-quality-using-scenarios), [variant comparisons](https://docs.tessl.io/improving-your-skills/comparing-with-test-variants) | Deriving inspectable tasks from real commits/PRs; reusable fixtures; explicit skill variants; repeated outcomes and review UI | Hosted product reference. Preserve ordinary repository context and distinguish forced activation from natural discovery. No Tessl service integration is selected. |
| [SkillsBench / BenchFlow](https://github.com/benchflow-ai/skillsbench), [task authoring](https://github.com/benchflow-ai/skillsbench/blob/main/CONTRIBUTING.md), [paper v4](https://arxiv.org/html/2602.12670v4) | Task/environment/skill/oracle/verifier packaging; identical conditions for paired runs; executable outcome checks | Candidate task-package ideas, not a replacement for environment qualification. Published task selection for observable skill effects should not define skilleval's representative workload. |
| [adewale/skill-eval-harness](https://github.com/adewale/skill-eval-harness), [inspected runner](https://github.com/adewale/skill-eval-harness/blob/0cc7392473c3d8e2e7de7412239ba39229101604/skill_benchmark.py) | Paired identities, repeated cases, holdouts, missing-pair diagnostics, script oracles, semantic judgments, comparison exports | Candidate measurement/analysis logic. The inspected built-in Codex answer route uses a read-only sandbox; qualify writable repository execution separately and audit statistical assumptions before reuse. |
| [Anthropic skill-creator workflow](https://github.com/anthropics/skills/blob/dbd4588f9e1033efb41dad4bef2f7947c8993d44/skills/skill-creator/SKILL.md), [grader](https://github.com/anthropics/skills/blob/dbd4588f9e1033efb41dad4bef2f7947c8993d44/skills/skill-creator/agents/grader.md) | Matched tasks, produced artifacts, evidence-backed assertion grading, human feedback, and comparison presentation | Candidate grader/UI patterns. Its supplied-skill-path workflow is a distinct treatment from native discovery, and it does not itself establish VM isolation. Preserve missing telemetry rather than defaulting it to zero. |
| [gstack overlay benchmark](https://github.com/garrytan/gstack/blob/1f246e3505eac788abf570d1e3f552ef939bee7f/docs/OVERLAY_BENCHMARK_CONTRACT.md), [workspace controls](https://github.com/garrytan/gstack/blob/1f246e3505eac788abf570d1e3f552ef939bee7f/test/helpers/overlay-workspace.ts) | Fresh workspaces, independent executable oracles, full attempt records, and separation of validity, correctness, and comparative benefit | Candidate controls. Appended instruction overlays and narrow fixtures do not establish effects of installing a skill on representative work. Baseline saturation remains an informative outcome. |
| [SWE-Skills-Bench paper](https://arxiv.org/html/2603.15401v1) | Fixed repository states and requirement-to-test traceability for skill-relevant tasks | Methodology reference. Runnable author artifacts were not established during the investigation; do not depend on an unverified implementation or treat generated verifiers as independently correct. |
| [WebDev-Skills-Bench paper](https://arxiv.org/html/2608.23067v1), [released analysis artifacts](https://anonymous.4open.science/r/webdev-skills-bench-1C32/) | No-skill, target-skill, length-matched irrelevant-context controls, component ablations, and repeats | Experimental-design reference. Prompt injection is a different treatment from natural discovery. The inspected release did not establish complete trajectory/harness reproduction. |

The [original SkillsBench paper](https://arxiv.org/html/2602.12670v1) used Harbor;
later evaluated material uses BenchFlow. Keep paper versions, current task
repositories, and leaderboard snapshots distinct.

The shared [task-package workflow](../system/TASKS.md) now implements selected
ideas independently: explicit environments and baseline/reference controls
(SkillsBench/Harbor), inspectable fixtures and treatment variants (Tessl),
artifact-centered semantic assessment and human review (Anthropic/Engram), and
separate execution, correctness and comparison records (gstack). This records
design adoption, not copied implementation or equivalent upstream behavior.
Harbor's [task environment](https://docs.harborframework.com/tasks/environment),
[reference solution](https://docs.harborframework.com/tasks/solution), and
[separate verifier](https://docs.harborframework.com/tasks/separate-verifier)
contracts were rechecked on 2026-10-29. Skilleval retains its own smolvm lifecycle
and observation/verdict boundary.

## Native research execution

The host research profile uses the installed OpenAI Codex client directly.
Official [0.172.0 CLI options](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/utils/cli/src/shared_options.rs)
and [native exec event projection](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/exec/src/event_processor_with_jsonl_output.rs)
informed launch settings and token interpretation. Native authentication owns
refresh; [file storage](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/login/src/auth/storage_file.rs)
and [commit locking](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/login/src/auth/storage_commit.rs)
support the host-only auth symlink. These are interface references, not copied
implementation or a custom provider transport. See [RESEARCH.md](../system/RESEARCH.md).

## Measurement and acceptance design

Methodology pass: **2026-11-05**. These primary sources informed
[measurement design](MEASUREMENT.md) and the original operator acceptance-map
implementation. They supply methods to evaluate, not certification of skilleval's
tasks or graders. No implementation was copied from these sources.

| Source | Adopted principle or next application | Limit |
| --- | --- | --- |
| [Mislevy, Almond and Lukas, evidence-centered design (CSE 632, 2004)](https://cresst.org/wp-content/uploads/R632.pdf) | Connect claims about successful work to observations and situations that can supply evidence; record the argument explicitly | Adaptation of an educational assessment framework, not a calibrated ability model. |
| [Wallach et al., ICML 2025 measurement position paper](https://proceedings.mlr.press/v267/wallach25a.html) | Separate concept definition, instrument construction, population selection and validity evidence | A reproducible map or check does not establish that it measures the intended work. |
| [SWE-Lancer, v1](https://arxiv.org/html/2502.12115v1) | Start from real work records and engineer-reviewed workflow checks; avoid selecting tasks only because existing tests make them convenient | Its paid-task population is not automatically representative of another user's work. |
| [SWE-Bench Pro V2, v1](https://arxiv.org/html/2610.24206v1) | Independent implementation from the brief without the reference fix; review instruction sufficiency and grader defects | Authors' maintenance method, not independent validation of that benchmark. Its policy of retaining tests is not a rule to preserve defective checks here. |
| [Anthropic, Demystifying evals for AI agents (2026-01-09)](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) | Combine objective observations, semantic judgments and expert calibration; retain valid alternatives and unknown outcomes | Practitioner guidance does not replace representative independent labels or evidence-packet audits. |
| [Evan Miller, Adding Error Bars to Evals, v1](https://arxiv.org/html/2411.00640v1), [METR long-task methods (2025-03-19)](https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/) | Paired task differences, repetitions summarized within task, clustered uncertainty, and sample allocation based on useful effect and precision | Analysis remains future work; a selected pilot or many related probes cannot support population inference. |

Research assessment also draws on [ResearchRubrics, v1](https://arxiv.org/html/2511.07685v1)
for task-specific criteria and [DeepResearch Bench](https://arxiv.org/abs/2506.11763)
for separating report quality from citation support. These are methodological
influences, not copied implementations or evidence that skilleval's research
grader is independently reliable. The original inquiry supplies acceptance;
reference similarity and citation volume do not define success.

## Runtime and harness contracts

| Source | Current decision / possible reuse | Qualification still needed |
| --- | --- | --- |
| [smolvm](https://github.com/smol-machines/smolvm), [v1.32.3 CLI](https://github.com/smol-machines/smolvm/blob/v1.32.3/src/cli/machine.rs), [pack resolver](https://github.com/smol-machines/smolvm/blob/v1.32.3/src/data/pack_ref.rs) | Preferred runtime candidate; adapter pins this version, restricts registry execution to explicit Docker Hub OCI references, and also supports pinned local Docker-save archives | Actual task fidelity, isolation, lifecycle, transport, and recovery. Packed-image policy inheritance motivated the route restriction; subprocess fixtures are not runtime proof. |
| [smolvm credential substitution](https://github.com/smol-machines/smolvm/blob/main/docs/credential-substitution.md), [SDK restore issue #1989](https://github.com/smol-machines/smolvm/issues/1989) | Sources evaluated for credential routing and network-policy pitfalls | Confirm the chosen Codex transport/authentication route. Do not assume a credential proxy or packed restore path preserves the requested policy. |
| [Colima](https://github.com/abiosoft/colima), [configuration](https://colima.run/docs/configuration/) | Used for a dedicated no-host-mount image builder; retained as an execution alternative if smolvm fails qualification | No fallback adapter implemented. Dedicated profiles, per-attempt state, credential/network scope, and cleanup need the same effective-boundary checks. |
| [Codex noninteractive mode](https://learn.chatgpt.com/docs/non-interactive-mode), [app-server](https://learn.chatgpt.com/docs/app-server), [pinned protocol source](https://github.com/openai/codex/tree/6aaac694803004a63c6f393d153c96d22521a6b9/codex-rs/app-server-protocol) | Legacy exec parser and native app-server adapter with 0.164.0 as the baseline; stable same-major updates may enter fresh qualification. Independent controller implements isolated persistent threads, external sandbox declarations and typed event conversion; rollout persistence and summary support checked against the pinned source on 2026-11-06 | Qualify actual permissions, tools, context and accounting. Stdio app-server has a different session source from exec; source inspection does not prove binary equivalence. Raw RPC and derived events retain distinct provenance. |
| [Codex explicit skill invocation](https://learn.chatgpt.com/docs/build-skills), [terminal usage source](https://github.com/openai/codex/blob/1c0c45bfc372fb7d7d581508fdef5eef8235eab7/codex-rs/exec/src/event_processor_with_jsonl_output.rs#L118-L128), [OpenAI API pricing](https://developers.openai.com/api/docs/pricing) | Reviewed 2026-10-28 for native explicit-use treatment, cumulative usage semantics and an optional dated API-equivalent price scenario; independent local implementation | [Accounting](../system/ACCOUNTING.md) owns the observation and pricing limits. Source inspection is not binary equivalence; missing cache details and actual charges remain unknown. |
| [Pi](https://github.com/earendil-works/pi), [CLI integration](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/cli-integration.md) | Later native harness through JSON/RPC interfaces | Keep Pi's native agent/resources and compare ON/OFF within Pi. Avoid silently substituting SDK defaults or confounding skill treatment with harness choice. |

The solver boundary was rechecked on **2026-10-30** against smolvm 1.32.3's
[VSOCK listener](https://github.com/smol-machines/smolvm/blob/d36ff1e30d07b224c83017cc0cc3e7f6f3f3bc7e/crates/smolvm-agent/src/vsock.rs)
and [agent dispatch](https://github.com/smol-machines/smolvm/blob/d36ff1e30d07b224c83017cc0cc3e7f6f3f3bc7e/crates/smolvm-agent/src/main.rs),
Linux's [seccomp contract](https://www.kernel.org/doc/html/latest/userspace-api/seccomp_filter.html)
and [io_uring socket implementation](https://github.com/torvalds/linux/blob/v6.18/io_uring/net.c#L1738).
The local namespace/UID/transport filter is original implementation. Actual
unprivileged Ping reachability motivated AF_VSOCK and io_uring denial; hiding
controller files alone was insufficient. [Task presentation](../system/TASK-PRESENTATION.md)
owns the resulting contract and limits.

Colima 0.10.3 and Lima 2.2.1 remain alternatives. The inspected
[Colima forwarding type](https://github.com/abiosoft/colima/blob/00f6c297e92a82c04a4ab507db0a61435650d7e8/environment/vm/lima/limaconfig/config.go)
does not expose Lima's reverse-socket field, so the current inference transport
would need an explicit, qualified bridge. Standard container isolation offers
a broader maintained syscall policy, but switching engines still needs actual
solver/control separation and lifecycle proof. Revisit if representative tool
support or maintenance of the present boundary becomes fragile.

## Existing project precedents

These public repositories were also inspected. Their visibility was checked
against GitHub on the research date; no private sibling checkout is required to
use skilleval.

| Source | Candidate or influence | Adoption status |
| --- | --- | --- |
| [Dojo](https://github.com/davisbuilds/dojo) | Versioned skill packaging, discovery contracts, portable references, attribution, and distinction between routing checks and task quality | Conceptual input; skill bundles remain independently versioned experimental inputs. No runtime dependency. |
| [OpenBench upstream](https://github.com/minghinmatthewlam/openbench) and [public fork](https://github.com/davisbuilds/openbench) | Task extraction/fidelity, attempt lifecycle, runtime controls, result handling, and a bounded native inference gateway | Gateway implementation incorporated from the exact revision below; task/runner machinery remains a selective reuse candidate. No whole-runner adoption or runtime dependency on another checkout. |
| [Engram](https://github.com/davisbuilds/engram), [curation](https://github.com/davisbuilds/engram/tree/main/internal/curate) | Agent semantic judgment plus deterministic admissibility checks; evidence-bound proposals; separate observation, consumption, and benefit | Architectural influence on the original native judge and deterministic recorder; no Engram implementation copied. Structural acceptance is not semantic calibration. Skilleval must establish its own grader reliability. |

Earlier private capture/accounting experiments and frozen task exports informed
evidence preservation, failure accounting, and historical import contracts. Their
raw data and detailed provenance stay outside the public source tree. Public
tests use authored examples; historical imports are development material, never
new holdouts merely because they were copied into a new project.

## Incorporated OpenBench gateway

`src/skilleval/_vendor/openbench_gateway.py` is adapted from
[`obench/sandbox_gateway.py` at commit
39fec903f1e73bd3e8e3b15cacefbcce051bd1a6](https://github.com/davisbuilds/openbench/blob/39fec903f1e73bd3e8e3b15cacefbcce051bd1a6/obench/sandbox_gateway.py).
The original upstream file's SHA-256 is
`ed02f42cc52a22cfd16d49e3d639a27ce66de0b3bc3a9f41758c646bb26aed48`.
A narrow local compatibility patch accepts empty `annotations` and `logprobs`
on replayed assistant text, preserving native request bytes while refusing
nonempty metadata and hosted capabilities. The pinned Codex wire format and a
real rejected follow-up request established the need for this adaptation.
The adjacent `OPENBENCH_LICENSE` retains the MIT permission and copyright notice,
Copyright (c) 2026 Matthew Lam. Selected real-socket tests were adapted from the
same revision's
[`obench/tests/test_sandbox_gateway.py`](https://github.com/davisbuilds/openbench/blob/39fec903f1e73bd3e8e3b15cacefbcce051bd1a6/obench/tests/test_sandbox_gateway.py).

`skilleval.gateway` owns the local typed adaptation: explicit host authentication,
expiry checks, qualification ceilings, bounded receipts, cleanup, and the pinned
native guest profile. The upstream broker CLI is not the supported host entry
point. See [GATEWAY.md](../system/GATEWAY.md) for that boundary and renewal rules.
This is source adoption, not an endorsement, live provider proof, or evidence of
runtime isolation. The public calibration corpus was newly authored for this
repository and does not copy private review content.

The tiny repair-assessment controls in `examples/repair/assessment-v1` are newly
authored here. They contain no imported implementation or private task content;
they exercise grader behavior rather than representative task performance.

The [product-page example](../../examples/document/product-page/README.md) adds
an authored writing commission, mechanical observer and distinct control drafts.
Its external product input is the complete [AgentMonitor README and license at
fe6f461](https://github.com/davisbuilds/agentmonitor/tree/fe6f46138cad1191606ad0df5985f8fd3b5eb42d).
The skill treatment is the complete [Corey Haines copywriting 2.3.1 subtree at
e85f3cb](https://github.com/coreyhaines31/marketingskills/tree/e85f3cbc2e4a79bf33b2a12e9bdd9087d414735b/skills/copywriting),
with its root MIT license and embedded attribution. A separate
[Profound MIT notice](https://github.com/retieedra-profound/skills-marketing-library/blob/80293f156c27d3f90aedebfb3c27309769b2eec6/LICENSE)
is retained for the upstream-attributed adaptation; its notice revision does not
establish the original adaptation's historical revision. Embedded Manchester
Academic Phrasebank/Plain English attribution remains intact. No broader rights
clearance is inferred. These public repositories and exact source bytes were
verified on 2026-10-29; captures and live outputs remain external. No product or
skill implementation is copied into the tracked example, and the example is
neither a customer-research finding nor evidence of conversion improvement.

## How adoption is recorded

Original skilleval work uses [Apache-2.0](../../LICENSE). The incorporated gateway
and adapted gateway tests retain their [MIT notice](../../src/skilleval/_vendor/OPENBENCH_LICENSE).
[NOTICE](../../NOTICE) records that distribution boundary. External task and skill
inputs keep their own terms; the project license does not relicense captures.

The 2026-10-28 receipt-admission development seed uses OpenBench's public
[parent source](https://github.com/davisbuilds/openbench/tree/2afa7b355a48f8aa6f81eb071db9114ffdbca02b)
and [historical repair](https://github.com/davisbuilds/openbench/commit/47e49af284218f3cb9c116ca2aa20bbbe30f7afa)
as separate controls. Source exports retain the original MIT notice and remain
outside tracked examples. The brief and observation fixtures in
`examples/repair/receipt-admission` are newly authored against those public
contracts; they do not copy the historical implementation or tests. The worker
separates raw observations from host verdicts, informed by the evaluated confined
worker design. It is an independent smolvm implementation, not adoption of
OpenBench's Docker/Harbor runner. [Repair documentation](../system/REPAIRS.md)
states the fixture and security limits. The versioned worker correction adds
production replay identity fields after semantic investigation exposed a false
rejection; original fixture bytes remain available for earlier evidence. The separate
[environment record](../../examples/repair/receipt-admission/environment.md)
documents restored ordinary dependencies, required historical object closures and
baseline/reference validation. Imported source and raw evidence remain external;
no additional implementation was copied into the public package.

Select a component from this register only when its phase needs it. For a
selected component, record its exact public source/revision, intended use, and
local owner. Check the license, any NOTICE or file-level terms, and the tests at
that revision before copying code, prompts, assets, or fixtures, or declaring it
as a dependency. Retain required notices with incorporated material and add a
concise README acknowledgement.
Attribution is not a substitute for permission or license compatibility.

Record whether a change is a dependency, copied implementation, adaptation, or
independent implementation informed by a design. Keep meaningful upstream tests
where applicable, add skilleval-specific controls, and state remaining limits.
Do not present a candidate as adopted, a source inspection as a successful run,
or upstream benchmark results as evidence of skilleval's effectiveness.

## Claude judge interface sources

The [Claude judge reference](../system/CLAUDE-JUDGES.md#primary-references) links
the primary CLI, configuration, authentication, model and usage contracts used
for the subscription-native adapter. The implementation is local; no third-party
Claude adapter code was copied. Existing native login remains with Claude Code,
and MCP tools dispatch into the existing VM boundary. This is a distinct profile,
not an assertion of equivalence with the Codex guest-native route.
