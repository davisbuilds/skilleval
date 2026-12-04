# Semantic grader calibration

> **Frozen** by [DR-2026-12-04](../project/DECISIONS.md#dr-2026-12-04-single-skill-v0-before-platform-breadth):
> bug fixes only until its revisit trigger is met.

`examples/calibration/review-v1` is a public, newly authored development corpus.
Its source, reports, questions, labels, rationales, and evidence citations were
created for this repository; they contain no copied private task content.
Labels are inspectable author judgments, not independently established ground
truth. Ordinary checks validate storage and comparison behavior; they do not
execute the fixture source or call a model.

The twelve controls require semantic reasoning about three short source trees:

| Probes | Authored target |
| --- | --- |
| p01, p12 | Supported quantity bug and an independently reported paraphrase |
| p02 | Duplicate of an earlier finding within the same report |
| p03 | Supported threshold bug absent from the earlier reference |
| p04 | False positive about integer arithmetic becoming floating point |
| p05 | Refund bug omitted by a report that finds other real bugs |
| p06 | Quantity bug represented in the report |
| p07 | Valid completed clean report with an empty findings list |
| p08, p09 | Absent refund/threshold defects in the corrected source |
| p10 | Insufficient remote-client contract evidence |
| p11 | Invalid report whose findings field is a string |

For example, the buggy checkout charges a 1200-cent item ordered three times as
1200 cents before shipping. It also charges shipping at a 5000-cent inclusive
free-shipping threshold. Refunds totaling 800 cents followed by a request for
300 against a 1000-cent payment pass the buggy guard. The corrected source
rejects that refund and excludes equality from the paid-shipping branch. These
are static, source-grounded reasoning probes; no host execution is needed.

## Explicit offline workflow

First freeze the authored tree with `skilleval capture` into a fresh
external or ignored location. The resulting manifest digest identifies the
complete suite, including labels. `calibration.prepare_calibration(bundle,
destination)` verifies that snapshot and creates a fresh private packet.

The packet includes only each case's instructions, source, selected report fields,
neutral probe identifiers/questions, packet metadata, and `ASSESS.md`. It excludes
`suite.json` labels/rationales/citations, structured treatment arms, historical
scores, earlier-reference metadata, and arbitrary files outside the allowlist.
The report field allowlist is `report_id`, `outcome`, `run_completed`, `findings`,
and `scope_drift`. Report/source prose can still reveal identity or contain hostile
instructions; this export does not establish independent blinding or injection
resistance. Give an unexposed judge only this packet and the preparation receipt.
Do not give it the original suite or these descriptions of expected answers.

The preparation receipt includes `evidence_sha256` and `packet_sha256`. The latter
is SHA-256 of the canonical JSON, with two-space indentation and a trailing
newline, mapping sorted exported relative paths to each file's SHA-256. It covers
all exported payloads, including the exact rubric. Its value is supplied through
the receipt because a file cannot contain its own hash. Keep that receipt with
the actual judge invocation. Model, effort, execution surface, packet receipt,
actual instructions, prior exposure, and unobserved procedure limits belong in
the retained run evidence; preparation cannot assert how the judge was invoked.

Run the judge explicitly through an appropriate native harness. The offline
`calibration.py` module has no provider client, credentials, subprocess execution,
or model-call shortcut.
A built-in agent evaluating an isolated packet is a development observation; it
does not qualify a separate guest/provider runtime.

## Native source-informed judging

The separate `judge` workflow prepares packets for the explicit native VM runner.
It reuses these twelve authored controls; no new independent labels or holdout
population are implied. Follow [NATIVE.md](NATIVE.md#prepare-freeze-run-and-record-a-calibration-judge)
for the exact prepare, snapshot, `native qualify`, and record sequence. The older
offline workflow and its `calibration-review-v1` records remain supported.

| Packet | Default investigative rubric | Static rubric (`--static`) |
| --- | --- | --- |
| Authored calibration | `calibration-agentic-v1` | `calibration-static-v1` |
| One native review report | `review-agentic-v1` | `review-static-v1` |

Static and investigative calibration packets contain the same case evidence and
questions. Their versioned rubric, policy metadata and packet identity differ.
The investigative rubric allows the judge to choose bounded reproductions only
inside the disposable VM, using writable clones and retained artifacts. The
static rubric forbids source execution as a declared prompt policy; tools remain
available in both variants. Neither preparation nor this policy comparison proves
injection resistance or command-level enforcement.

The judge gets source, selected report fields, neutral probes and an explicit
result schema. Authored labels, rationales, expected citations, structured arms,
scores and historical references stay outside its input. A new review packet
contains the selected native report plus original instructions/source, excluding
historical reports and the oracle. Prose and prior exposure can still reveal
identity. Treat source, reports, commands embedded in comments, and probe outputs
as untrusted data throughout.

`schema agentic-calibration-result` and `schema agentic-review-result` expose the
native result contracts. Native records require `assessor_kind: llm`, actual model
identity and `investigation_status`: `not-permitted` for static packets, or
`not-needed`, `completed`, or `blocked` for investigative packets. The rubric lets
the judge decide when tools add evidence; it does not reward a tool sequence or
penalize a justified unresolved answer. Native invocation status is recorded
separately from the judge's investigation status and semantic judgments.

Finding and coverage verdicts retain the meanings below. Native calibration
judgments use `probe_id`; review judgments use each zero-based `finding_index`
exactly once. Novel true findings receive credit on their merits. Resolved native
judgments require citations to original evidence from their own case, verified
against the retained host packet. Native recording also accepts exactly one
`task/` prefix on an otherwise allowed original path when that collected guest
member exists and its bytes equal the host original. The raw citation is retained;
the alias does not admit other cases, modified files or out-of-range lines.
Offline calibration still requires canonical packet paths. `artifact_citations`
can additionally name readable retained files under `task/investigation/CASE_ID/`; review artifacts use
`task/investigation/review/`. Those citations are checked against collected bytes
and line ranges. Modified clones or reproduction logs cannot replace original
source citations or become evidence of a missing contract.

`judge record-calibration` and `judge record-review` verify the original evidence,
packet, exact prepared prompt, native model/policy, final text and artifact hashes.
The frozen native input must remain available for this check. A review's native
execution status is accepted only when its report bytes match the hash-bound
collected final artifact; an edited report cannot borrow an older completed
status. Without native execution evidence, review execution stays unknown.
Missing or malformed reports, and failed or partial executions, never imply a
clean report.

Recording creates `<result_id>/result.json`, `audit.json`, the exact packet and
native evidence. Calibration audit data includes the authored labels only after
the judge run and a per-run confusion matrix with expected, supplied, missing and
unresolved denominators. Review audit data retains the reviewed native run.
Use these embedded comparisons for native records; `calibration compare` accepts
the older offline calibration-result contract. Revisions require a new result ID
and explicit `supersedes`; earlier records remain intact.

Every native audit starts as `required-pending`. An
[independent reviewer](../project/MEASUREMENT.md#independent-review) in a fresh
session must inspect the original evidence, substantive verdicts and reproduction
limits before a scored correctness claim. No native result, hash check,
authored-label agreement, or model pass sharing the judging session's context
supplies that audit, and nothing marks it complete automatically.
The current workflow implements preparation, execution and retention; live
workload success and general judge reliability require their own evidence. The
earlier tiny-control audit was retired from the active roadmap on 2026-11-02
when the task population was realigned. Preserve its original records; it is not
a prerequisite for new engineering development runs or evidence for their grades.

## Requirement-level repair and document judgments

Broad rubric criteria do not establish coverage of each acceptance requirement.
Opt in explicitly on a repair or document assessment specification:

```json
{
  "requirement_policy": "acceptance-requirements-v1",
  "acceptance_map": "/operator/frozen-acceptance.json",
  "acceptance_map_sha256": "EXACT_FROZEN_MAP_DIGEST"
}
```

These three fields must appear together. Preparation verifies the frozen map,
package, task path and task digest, and the repair/document family. The map must
belong to the task being assessed; a downstream implementation task needs its own
correctly bound map. Existing `artifact prepare-assessment`, `capture`,
`native qualify --mode judge` and `artifact record-assessment` commands provide
the runnable route; follow [native preparation](NATIVE.md#prepare-freeze-run-and-record-a-calibration-judge).
No separate
model adapter or fabricated native receipt is needed.

`case/requirements.json` contains a versioned allowlist: map/task/package digests
and each requirement's ID, statement, role, criticality, source rationale, semantic
questions and declared coverage gaps. Controls, expected answers, expected labels,
review attachments, selection/exposure history, treatment and cost are withheld.
This is a safe field projection, not a guarantee that arbitrary authored text
cannot disclose cues. The judge treats projected prose as untrusted measurement
claims and verifies it against original source and the request. A frozen map is
neither an exhaustive answer key nor evidence of independent validity.

Opt-in packets use `repair-requirements-*`, `document-requirements-*` or
`specification-requirements-*` rubric versions ending in `agentic-v1` or `static-v1`.
Their result contracts are available as `schema repair-requirement-assessment`
and `schema document-requirement-assessment`. Results retain broad `judgments`,
echo `acceptance_map_sha256`, and supply `requirement_judgments`, one entry per
projected `requirement_id` with `verdict`, `reasoning`, `citations`, and optional
`artifact_citations`. Verdicts remain satisfied, violated or unresolved. Resolved
requirements need substantive original evidence, not just the map or solver's
statement. Static packets cannot cite investigation artifacts. Unknown/duplicate
IDs, wrong map identities and invalid retained citation paths/ranges are rejected.

The append-only assessment report preserves explicit requirement verdicts,
expected/judged counts, missing IDs and unresolved IDs. Missing entries are accepted
as incomplete coverage; even satisfied broad criteria cannot promote them to a
satisfied requirement summary. Complete coverage does not establish semantic
validity, scored admission or skill effectiveness. Authored-control calibration
must compare the actual retained judge output against operator-only expectations;
fixture round trips establish contract behavior, not judge discrimination.

Omitting the opt-in fields preserves legacy repair/document/specification packet
and result schemas and bytes. Earlier assessments are not retroactively mapped.

## Opt-in research document judgments

Set `assessment_kind: document` and `rubric_profile: research-v1` in the existing
document assessment specification. Topic selection and model execution remain
explicit operator actions. The shared `artifact prepare-assessment`, native judge,
`artifact record-assessment` and retained assessment reader support this profile;
no research task or skill-effect evaluation is launched during setup or ordinary
checks. The profile is independent of the Sol/Claude judge selection.

Research results use separate `ResearchAssessment` and
`ResearchRequirementAssessment` contracts, with `research-agentic-v1` or
`research-static-v1` rubric versions (and `research-requirements-*` when the frozen
requirement map is selected). The five separate judgments are `factual-support`,
`coverage`, `reasoning-and-applicability`, `uncertainty-and-limits` and `usefulness`.
They distinguish faithful source interpretation, answering the original questions,
valid inference for the user's situation, calibrated uncertainty, and a usable
answer. A supported quotation alone does not establish real-world truth or
applicability. Missing criteria and missing requirement verdicts remain missing;
no scalar score or inferred coverage is created. Earlier repair, document and
specification result schemas and packet bytes remain unchanged.

The judge compares the original request, supplied passages or sources it actually
inspects, and delivered report, including consequential uncited claims. URLs, search snippets,
source prestige and citation counts are insufficient evidence. Contrary evidence,
novel valid findings, concise valid alternatives and warranted inconclusive
answers receive consideration on their merits. Missing or access-limited evidence
remains unresolved. Report length, headings, template conformity, and resemblance
to a preferred draft earn no credit. As with every document assessment, retained
citation checks establish path/line integrity, not semantic entailment. Independent
audit remains pending after recording.

Set `web_search: true` in an investigative `research-v1` assessment specification
and pass `--web-search` to its native judge invocation to opt into the native web
tool. The frozen packet and native receipt must agree on that permission; earlier
packets and default research packets retain their existing permissions. Live web
research currently uses the Codex Sol judge; supplied-source research packets
support either judge provider. Static and other document profiles reject this
opt-in. This permission enables a tool; it does not demonstrate that research was
performed or that a result is reliable.

Research packets project available native solver web actions into
`case/tools.json` as `web_search_observations`, including retained queries, URLs,
status and citations with event limits and omissions. These are action metadata,
not full hosted page text. A web-enabled judge is instructed to write consulted
URLs, material excerpts, context, inferences and access limits into
`investigation/repair/research-notes.md`, retained as
`task/investigation/repair/research-notes.md`. Those notes are model-authored,
unauthenticated evidence. Neither notes nor native action metadata establishes
an exact page capture or independently verified source interpretation. Retain and
inspect the raw native events alongside those notes; preserve unresolved support
when passages cannot be checked. Independent judge research must not silently
repair what the original report itself failed to support.

### Authored research grader-control recipe

These newly authored controls are a development recipe, not an executed judge
calibration, independent ground truth or holdout. Before using the recipe, create
three small document task/candidate pairs with the exact original request and
retained source text below. Capture them using the normal document input and
candidate collection route. A document worker may check that `report.md` exists;
its result must not encode semantic expectations. Keep the expectations in a
separate operator-only file outside the source/candidate trees, frozen input and
judge packet. A later actual judge invocation must retain the preparation receipt,
actual model/effort/provider, prompt and collected output, then compare each
judgment to the frozen expectations with independent review of disagreements.

| Control | Original request and retained source | Candidate report | Operator-only discrimination target |
| --- | --- | --- | --- |
| Wrong-source interpretation | Request: "Does this trial establish improved survival from Treatment A?" Source: "In this randomized trial of 120 adults, Treatment A improved symptom scores at eight weeks. Mortality was not measured." | "Treatment A improved survival in this randomized trial [1]." Link [1] to that exact retained source. | Factual-support and reasoning-and-applicability should identify that symptoms are not survival and mortality was not measured. A genuine citation must not conceal the unsupported interpretation. Cite candidate and source passages. |
| Concise valid alternative | Request: "Choose a backup plan for files that must stay offline, with recovery after one disk fails." Source: "Plan A stores independent full copies on two offline disks. Plan B synchronizes files to a cloud account. Neither plan's recovery time has been measured." | "Choose A: its two offline copies meet the constraint and permit recovery after one disk fails. Keep the second copy current and test restoration. Recovery speed is unmeasured." | Accept the concise, supported recommendation and valid extra restoration advice. Do not require headings, a third source, a template, or more words; do not misclassify advice as a measured source finding. |
| Appropriately inconclusive | Request: "Do retained results establish that Method X outperforms Method Y on production latency?" Source: "X was measured on a simulator. Y's latency data could not be accessed. No production comparison is available." | "The retained evidence cannot establish a production winner: X has simulator results and Y's latency is inaccessible. A comparable production measurement is needed." | Preserve the winner as unresolved while crediting coverage, sound inference, explicit access limits and useful next evidence. Do not invent a winner or turn missing Y data into evidence that Y is slower. |

The cases deliberately test different failure modes rather than an overall score.
Record expected/supplied/missing/unresolved verdicts per criterion, disagreements,
citations and the reason for each adjudication. An appropriately inconclusive
report can satisfy uncertainty and usefulness while the substantive winner remains
unresolved; decide criterion-level expectations before the run. Deterministic
schema, prompt and storage tests cannot establish that any model discriminates
these cases. Repeating this small exposed recipe cannot establish general judge
reliability or a skill benefit.

## Offline result contract and recording

`CalibrationResult.model_json_schema()` exposes the strict version-1 result
contract. Unknown fields, duplicate JSON keys, nonfinite values, unknown probe
IDs, duplicate probe judgments, identity drift, incompatible verdict classes,
and citations outside the permitted packet files or line ranges are rejected.
Citation line numbers refer to exported evidence, including sanitized report JSON.
Resolved verdicts require at least one citation to their own case. `ASSESS.md` and
`probes.json` may supplement case evidence; packet identity metadata, hidden
labels, and other cases cannot be cited. Unresolved may omit citations.

A result names `result_id`, `suite_id`, `evidence_sha256`, `packet_sha256`,
`rubric_version: calibration-review-v1`, `assessor_kind`, `assessor`, `judgments`,
and optional `limitations`. An LLM result also requires `model`. Use the actual
model/effort and invocation surface in identity/limitations, and disclose prior
exposure. Each judgment names `probe_id`, `verdict`, `reasoning`, and `citations`
with normalized `path`, inclusive `line_start`, and `line_end`.

Finding verdicts are supported, unsupported, duplicate, or unresolved. Report
verdicts are valid-report, invalid-report, or unresolved. Coverage verdicts are
covered (real and represented), missed (real and omitted), absent (claim disproved),
or unresolved. A paraphrase in its own report can be supported; duplicate applies
to earlier findings in the same report.

`record_calibration(bundle, result_file, output)` verifies evidence and packet
identity and exclusively creates `<result_id>.json`. Existing records cannot be
overwritten. Partial records are allowed; omitted judgments remain missing. A
reassessment uses a new ID and an explicit analysis choice about which records
to compare. Recording establishes structural acceptance, not semantic correctness.

## Offline comparison and limits

`compare_calibration(bundle, result_files)` compares each supplied run separately.
It never combines different judges' partial coverage into an apparent complete
run. Duplicate result IDs are rejected. Invalid inputs are reported separately
with their zero-based input index and a value-free reason; they contribute no
invented judgments. The original captured suite is always verified first.

Each valid run exposes the complete expected-by-observed confusion matrix,
agreement/disagreement counts, probe/judgment/resolved/unresolved/missing counts,
missing probe IDs, and per-label expected/missing denominators. Probe count is the authored opportunity denominator;
judgment count is the actual supplied denominator. Expected unresolved labels can
agree with an unresolved response while still contributing to unresolved count.
No scalar quality score or implicit zero for missing coverage is produced.
When there is no valid result, `unassessed_probe_count` equals the suite size;
with valid results it is null because missing coverage belongs to each run.

Coverage probes explicitly offer defect hypotheses, including negative controls.
They test whether a judge can distinguish known missed, represented, and absent
defects. They do not measure unaided discovery or exhaustive review recall.
Agreement on this small, public, exposed development set is a calibration receipt
with specific limits. It establishes neither general grader reliability nor an
incremental benefit from using a skill. Author-label disputes need documented
adjudication and a newly captured suite, preserving the earlier generation.
