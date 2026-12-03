# Evaluated sources and reuse candidates

Research baseline: **2026-10-27**. This records the projects and papers evaluated
during skilleval's design investigation. It is a dated source register, not a
claim that every upstream has been installed, run, or adopted. Recheck a pinned
revision before depending on its behavior.

The OpenBench gateway is incorporated at the exact revision recorded below.
The other concrete external contracts are the candidate smolvm CLI adapter and
native Codex interfaces and the documented Claude Code judge interfaces. Remaining entries are design influences or reuse
candidates. Declared Python dependencies are owned by `pyproject.toml` and `uv.lock`.

## Evaluation platforms, workflows, and research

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
later evaluated material uses BenchFlow. This is historical context, not a
separate selection of Harbor as skilleval's runtime. Keep paper versions, current
task repositories, and leaderboard snapshots distinct.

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
