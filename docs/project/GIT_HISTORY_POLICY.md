# Repository and CI policy

Skilleval uses a public GitHub repository with `main` as its default branch.
Merge commits are the default; rebase merges are allowed, squash merges are
disabled, and merged branches are deleted. Package-registry (PyPI) publication
is not configured; GitHub Releases publish source archives and release notes
only after a maintainer merges a reviewed release PR.

Changes to `main` go through pull requests. Require up-to-date branches and these
stable check names, including for administrators:

| Required check | Scope |
| --- | --- |
| `Checks (ubuntu-24.04)` | Locked install, commit classification, deterministic gate, package build |
| `Checks (macos-15)` | Same checks and build on hosted macOS |
| `Workflow audit` | Locked, isolated zizmor workflow audit |
| `Secret scan` | Controlled scanner build and complete fetched-history scan |

Require resolved review conversations; block force pushes and branch deletion.
The sole maintainer can merge after checks without another human approval.
Request Codex review when available and resolve actionable findings; its absence
is not a substitute for maintainer review. Check names and branch protection
must change together. Query live GitHub settings when verifying enforcement;
this document defines policy rather than proving service state.

The workflows in [`.github/workflows`](../../.github/workflows) own execution.
Validation workflows use hosted runners, read-only repository permissions, pinned
actions and toolchains, and no private runners or model credentials. Linux/macOS
deterministic checks do not qualify native VM execution on either platform.
Actions cannot approve pull requests. Repository security settings enable secret
scanning, push protection, dependency alerts, and automated security-update
proposals where supported; these complement the required scanner.

The local pre-push gate is `scripts/check`. Check PR commit subjects locally
against `origin/main` with
`uv run --locked python scripts/check_commit_subjects.py origin/main`. CI sets
its pytest worker count per runner image through `PYTEST_WORKERS`. For
workflow/tool changes, also run the [CI-tool checks](../../tools/ci/README.md).
Exact toolchain inputs need manual maintenance; Dependabot owns the configured
uv, npm, and action updates. Keep the eight-day update cooldown aligned with the
seven-day installation quarantine.

## Commit classification and SemVer

Because squash merging is disabled, retained non-merge commits on `main` feed
Release Please. Every non-merge commit subject must follow Conventional Commits:
`type(scope): description` (scope optional). Allowed types are `feat`, `fix`,
`perf`, `refactor`, `docs`, `test`, `build`, `ci`, `chore`, `style`, and
`revert`. Reword Git-generated revert subjects to `revert: ...`.

| Change | Subject | Before `1.0.0` | At/after `1.0.0` |
| --- | --- | --- | --- |
| Compatible user-visible feature | `feat:` | Minor (`0.X.0`) | Minor |
| Bug fix, performance fix, or user-visible revert | `fix:` / `perf:` / `revert:` | Patch (`0.x.Y`) | Patch |
| Incompatible CLI, record, or behavior change | Any type with `!` or `BREAKING CHANGE:` footer | Minor (`0.X.0`) | Major |
| Non-runtime maintenance | `docs:`, `test:`, `ci:`, `chore:`, `build:`, `style:`, `refactor:` | No release alone | No release alone |

`scripts/check_commit_subjects.py` enforces subject syntax in CI across every
PR commit (`pull_request`), every pushed `main` range plus the complete
unreleased `main` history (`push`), and the complete unreleased history on
manual dispatch (`workflow_dispatch`). Unreleased checks start from the real
`v<manifest version>` tag when present, or fall back to `bootstrap-sha` before
the first tag exists. Missing, zero, empty, or non-ancestor ranges fail closed;
a later valid push cannot mask an earlier unclassified commit on `main`. Syntax
checks do not judge compatibility intent; reviewers verify that breaking changes
carry `!` or a `BREAKING CHANGE:` footer and migration notes.

Package SemVer applies to the Python `skilleval` distribution (`pyproject.toml`
owns `[project].version`, kept in sync with the root `skilleval` entry in
`uv.lock` and `.release-please-manifest.json`; `skilleval.__version__` and
`skilleval --version` read installed package metadata; the private review UI's
`package.json` is unversioned). Keep package SemVer separate from internal
record `schema_version` numbers, rubric versions, and pinned harness/runtime
baselines. Graduating to `1.0.0` is an explicit maintainer decision.

## Release automation

[Release Please](../../release-please-config.json) proposes version and
`CHANGELOG.md` updates in a release PR and creates `vX.Y.Z` tags and GitHub
Releases after that PR merges and passes `main` CI.

- **Bootstrap boundary:** `bootstrap-sha` is
  `07ac6407f6a1588c9ee2eaca3b2fb2ce6ed7b956`, and
  [`.release-please-manifest.json`](../../.release-please-manifest.json) holds
  the unreleased `0.1.0` package baseline without fabricating earlier tags.
  For the first release, Release Please synthesizes a `v0.1.0` comparison link
  even though that tag does not exist; replace that boundary with the real
  bootstrap SHA in `CHANGELOG.md` and the release PR body before merging.
- **Workflow boundary:**
  [`.github/workflows/release-please.yml`](../../.github/workflows/release-please.yml)
  runs only via `workflow_run` after successful same-repository `main` push `CI`.
  It checks that `heads/main` still matches the tested SHA (a point-in-time
  preflight, not a lock), never checks out event-head code or loads its
  artifacts, and serializes runs with `cancel-in-progress: false`.
- **Credentials:** The release job requests a repository-scoped GitHub App
  installation token (`Contents`, `Issues`, and `Pull requests` write plus
  `Metadata` read) using Actions variable `RELEASE_APP_CLIENT_ID` and secret
  `RELEASE_APP_PRIVATE_KEY`. An App token lets generated release PRs trigger CI.
- **Review and recovery:** Release PRs follow normal review and required checks
  and are never auto-merged. Review proposed versions, `uv.lock`, `CHANGELOG.md`,
  and the PR body (used for published release notes) before merging. If an
  unclassified commit lands on `main`, keep release writes paused and do not
  rewrite published history or silently advance `bootstrap-sha`; resolve it
  through an owner-reviewed change. Fix pending metadata in the release PR, and
  correct a published release with a follow-up release rather than rewriting
  published tags.

Before a first publication, review the intended tree, history, notices, and any
published artifacts. Later changes use proportionate diff and publication-boundary
review. Raw captures, runtime files, model traces, and human-audit packets remain
outside tracked source. A green CI run does not authorize publishing those files
or establish skill effectiveness or grader reliability.
