---
issue: 17
---

# Issue #17 — Publish repos-manifest on PyPI

## Issue Review
**Status**: complete
**When**: 2026-12-08 13:01 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Issue**: #17

### Scope Assessment

**Well-scoped?** Yes — one workflow file, metadata and version in `pyproject.toml`, and the README's "Installing" section fit one PR. The "Done when" line needs the owner's three steps after merge (accounts, pending publishers, the `v0.2.0` tag on a commit that holds the workflow), so the PR itself can only reach "ready to publish"; the plan should say which part the PR closes and which the owner's tag push closes.
**Right repo?** Yes — the package, its metadata and its CI live in rolker/repos-manifest; nothing here belongs in the workspace.
**Serves**: README.md#Goals (the tool installed on a machine so a project can be set up with it); roadmap acceptance case 2 ("the instructions include installing repos-manifest") and the Direction line "The tool lives in its own repo and can be installed as a package" — `docs/design.md`: no section covers installing or releasing; the nearest is `docs/design.md#what-the-tools-rely-on`.
**Design picture?** No change — publishing changes how the tool reaches a machine, not how its parts fit. The extras (`vcs`, `test`) and `--version` read from package metadata (`docs/design.md#commands`) already hold for a PyPI install.
**Dependencies**: none identified. Owner steps 1-2 must be done before the tag push, not before the PR.

### Principle Alignment

| Principle | Status | Notes |
|---|---|---|
| A change includes its consequences | Action needed | The SPDX form `license = "Apache-2.0"` with `license-files` (PEP 639) needs setuptools 77 or later, but `[build-system] requires = ["setuptools>=68"]`; raise the floor in the same change, and give no `License ::` classifier beside the SPDX expression (setuptools 77+ rejects or deprecates the pair). |
| Only what's needed | Watch | "TestPyPI first" doubles the owner's setup (second account, second pending publisher, second environment). Worth it only if the trial runs before the real tag; see the recommendation on how the two are triggered. |
| Test what breaks | Watch | With ci_wait=never and the workflow running only on a `v*` tag, a packaging error (bad metadata, README that `twine check` rejects) shows first at release time. A build + `twine check` on pull requests is cheap and catches it earlier; the plan should decide whether to add it. |
| Verify before claiming | Watch | The PR cannot show the upload works. Its description should say what was run locally (`python -m build`, `twine check dist/*`, install of the built wheel in a fresh venv with `repos-manifest --version`) and that the publish step is unrun until the owner's tag. |
| Ask about what matters, and show how much | OK | The owner's steps are listed separately and the irreversible point (a PyPI version can never be reused) is stated, with `0.2.0` chosen for it. |
| Look for prior art before building | OK | PyPI trusted publishing with `pypa/gh-action-pypi-publish` is the standard path; no stored token. |

### ADR Applicability

| ADR | Triggered | Notes |
|---|---|---|
| 0002 — Worktree isolation | Yes | Work in `worktrees/issue-repos-manifest-17` on `feature/issue-17`; already set up. |
| 0005 — Layered enforcement | Watch | The release workflow is CI, not a rule check; no new enforcement is added. |
| 0009 — Python package management | Yes | Local `build`/`twine` checks go in a venv, never a bare `pip install`. |
| 0013 — progress.md entries | Yes | This entry and later phases write through `review_progress.sh persist`. |

### Consequences

- `README.md` "Installing": the `@v0.1.0` git URLs (four lines) and "The package is not published on PyPI yet" become false; the git route kept for unreleased work should name `main` (or the ref it means), not `v0.1.0`.
- `pyproject.toml`: `version`, `license`, `[build-system]` floor, `[project.urls]`, classifiers.
- `docs/roadmap.md`: the Direction line "The tool lives in its own repo and can be installed as a package" has an empty Check cell; it can gain one, or be left until the owner's upload.
- `tests/test_cli.py` uses a sample version string only; no test pins `0.1.0`.

### Recommendations

- Raise `[build-system] requires` to `setuptools>=77` with the SPDX `license` and `license-files = ["LICENSE"]`, and leave out any `License ::` classifier.
- Decide how TestPyPI runs "first": a `workflow_dispatch` run that uploads to TestPyPI only (environment `testpypi`), and the `v*` tag that uploads to PyPI only (environment `pypi`). A tag that uploads to both in one run tries nothing before the real upload, and a failed TestPyPI step would block the name reservation. Name the TestPyPI environment in the issue's owner steps once settled.
- Have the release job refuse when the tag (`v0.2.0`) and the built version differ, since the version comes from `pyproject.toml` and a mismatched upload cannot be taken back.
- The README is the PyPI long description; its 14 relative links (`docs/spec.md`, ...) do not resolve on pypi.org. Either make them absolute GitHub URLs or accept broken links on the PyPI page; the plan should choose.
- Owner (not the PR): consider a required-reviewer protection rule on the `pypi` environment, so a pushed tag waits for a click before upload.

### Actions
- [ ] The SPDX form `license = "Apache-2.0"` with `license-files` (PEP 639) needs setuptools 77 or later, but `[build-system] requires = ["setuptools>=68"]`; raise the floor in the same change, and give no `License ::` classifier beside the SPDX expression (setuptools 77+ rejects or deprecates the pair).
- [ ] Raise `[build-system] requires` to `setuptools>=77` with the SPDX `license` and `license-files = ["LICENSE"]`, and leave out any `License ::` classifier.
- [ ] Decide how TestPyPI runs "first": a `workflow_dispatch` run that uploads to TestPyPI only (environment `testpypi`), and the `v*` tag that uploads to PyPI only (environment `pypi`). A tag that uploads to both in one run tries nothing before the real upload, and a failed TestPyPI step would block the name reservation. Name the TestPyPI environment in the issue's owner steps once settled.
- [ ] Have the release job refuse when the tag (`v0.2.0`) and the built version differ, since the version comes from `pyproject.toml` and a mismatched upload cannot be taken back.
- [ ] The README is the PyPI long description; its 14 relative links (`docs/spec.md`, ...) do not resolve on pypi.org. Either make them absolute GitHub URLs or accept broken links on the PyPI page; the plan should choose.
- [ ] Owner (not the PR): consider a required-reviewer protection rule on the `pypi` environment, so a pushed tag waits for a click before upload.

## Checkpoint
**Status**: complete
**When**: 2026-12-08 13:02 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (every action is mechanism within the issue's scope; none changes what the work is for)
**After**: issue-actions
**Decision**: proceed

Directions for the plan, from the Issue Review's actions and questions:
- Raise the setuptools floor to what the SPDX `license` string with `license-files` needs (77 or later); no `License ::` classifier.
- TestPyPI by a `workflow_dispatch` run (environment `testpypi`), PyPI only by a pushed `v*` tag (environment `pypi`), so a TestPyPI problem never blocks the real upload and the trial runs before it.
- The release job fails before any upload when the tag does not match the built version.
- README links made absolute GitHub URLs, so the PyPI page's links work; the git install route names `main`; "not published on PyPI yet" goes.
- The pull-request job also builds the package and runs `twine check`, so a packaging error shows on the PR, not at release.
- "Done when" splits: the PR is done when the package is ready to publish; the upload is the owner's (accounts, pending publishers, the tag).

## Plan Authored
**Status**: complete
**When**: 2026-12-08 13:03 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Plan**: `.agent/work-plans/issue-17/plan.md` at `c75ca9c`

New `.github/workflows/release.yml`: build, `twine check`, and a tag/version guard, then TestPyPI on a manual dispatch (environment `testpypi`) and PyPI on a pushed `v*` tag (environment `pypi`), both through `pypa/gh-action-pypi-publish` with `id-token: write`; a `package` build check on PRs in `test.yml`; `pyproject.toml` at 0.2.0 with the SPDX license (setuptools>=77), URLs and classifiers; README links made absolute and install lines for PyPI. The plan holds the exact pending-publisher fields in one table; the upload is the owner's after merge.

## Plan Review
**Status**: complete
**When**: 2026-12-08 13:06 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: ready

**Issue**: #17 — Publish repos-manifest on PyPI
**Plan**: `.agent/work-plans/issue-17/plan.md` at `c75ca9c`
**Branch**: `feature/issue-17`

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | Five files (one new workflow, one CI job, metadata, README, one comment); one PR. |
| Issue alignment | Good | Every Checkpoint direction is in the plan: setuptools>=77 with SPDX `license` + `license-files` and no `License ::` classifier; TestPyPI on `workflow_dispatch` (env `testpypi`), PyPI only on a `v*` tag (env `pypi`); tag/version guard before upload; absolute README links; `package` build + `twine check` on PRs; Done-when split between PR and owner. Serves: "README.md#Goals (the tool installed on a machine to set up a project); roadmap acceptance case 2 and the Direction line ...; design section: none covers releasing, nearest `docs/design.md#what-the-tools-rely-on`". |
| File targeting | Good | Grep confirms the only stale "not published" text is README 248/252-264/299 and the `sync.py` comment at line 68; no non-.py package data under `src/`, so no MANIFEST.in is needed. |
| Consequences | Good | Roadmap Check cell deferred to after the upload, stated. |
| Principle alignment | Good | Prior art (PyPA guide) cited; minimal; PR check + guard as the tests; unrun upload stated. |
| ADR compliance | Good | 0002, 0009 (scratchpad venv), 0013. |
| ROS conventions | N/A | Python packaging only. |

Pending-publisher values: the plan's table (workflow `release.yml`, environments `pypi` / `testpypi`, owner `rolker`, repo `repos-manifest`, project `repos-manifest`) matches the file name and the `environment:` keys of the planned jobs exactly. Nothing in the plan would make the owner's form values wrong.

### Findings

1. **[Issue alignment] (medium, owner-facing)** — A pending publisher does not reserve the name: PyPI creates the project only on the first upload, and a pending publisher is dropped if someone else registers `repos-manifest` first. The name is held only after the `v0.2.0` tag run succeeds. The PR description / owner steps should say so, so the owner keeps the gap between the forms and the tag short.
2. **[Consequences] (low, owner-facing)** — If the owner adds protection to the `pypi` environment, a "deployment branches and tags" rule limited to selected branches must also allow the tag pattern `v*`, or the tag job is refused. A required reviewer alone is fine. Worth one line beside the optional-reviewer note.
3. **[Approach] (low)** — The guard checks only `repos_manifest-<ver>.tar.gz`. That is the right name: setuptools 77 writes PEP 625 normalised sdist names, and the wheel is `repos_manifest-<ver>-py3-none-any.whl`. A tag such as `v0.2.0-rc1` fails the guard because the version normalises to `0.2.0rc1`, which is the safe direction. Optionally check that the wheel exists too.
4. **[Approach] (low)** — In the publish jobs, download the artifact to `dist/` (the action's default `packages-dir`). Follow current PyPA practice: `persist-credentials: false` on checkout, and the job-level `permissions: id-token: write` (which replaces the top-level `contents: read` for that job; enough for artifact download). `release/v1` produces PEP 740 attestations by default under trusted publishing, so nothing is needed for them; do not disable them.
5. **[Approach] (info)** — `twine check --strict` on Metadata-Version 2.4 (`License-Expression`, `License-File`) needs twine >= 6.1. The unpinned `pip install build twine` gets a current one; if versions are pinned, pin at or above that.

### Summary

The plan carries out the Checkpoint's directions, and its publisher table matches the workflow and environment names the jobs will use. The findings are refinements and owner notes; none blocks implementation.

### Recommended Actions

- [ ] State in the owner steps / PR description that the name is reserved only by the first PyPI upload (the tag run), not by the pending publisher.
- [ ] Note that any deployment-branch rule on the `pypi` environment must allow tags `v*`.
- [ ] Download the artifact into `dist/`; `persist-credentials: false` on checkout; leave attestations on.
- [ ] Optionally have the guard check the wheel name as well as the sdist.

## Checkpoint
**Status**: complete
**When**: 2026-12-08 13:05 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (plan review verdict ready; its findings are workflow details and owner notes, none changes scope)
**After**: plan
**Decision**: proceed

Fold the Plan Review's findings into the implementation: in release.yml, download the build artifact into `dist/`, `persist-credentials: false` on checkout, `permissions: id-token: write` on each publish job only, attestations left on; any twine pin at 6.1 or later. The PR description says plainly that the pending publisher does not hold the name, only the first upload does, and that a branch rule on the `pypi` environment must allow `v*` tags.

## Implementation
**Status**: complete
**When**: 2026-12-08 13:07 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

Implemented `.agent/work-plans/issue-17/plan.md` (c75ca9c) with the Plan Review checkpoint's additions.

### What changed

- `pyproject.toml`: version `0.2.0`; `setuptools>=77`; `license = "Apache-2.0"`, `license-files = ["LICENSE"]`, no `License ::` classifier; `[project.urls]` Homepage/Repository/Issues; classifiers as planned (Alpha, Console, Developers, POSIX Linux, Python 3 and 3.10-3.14, Build Tools).
- `.github/workflows/release.yml` (new): triggers `push` tags `v*` and `workflow_dispatch`; top-level `permissions: contents: read`. Job `build`: checkout with `persist-credentials: false`, Python 3.12, `pip install build 'twine>=6.1'`, `python -m build`, `twine check --strict dist/*`, on a tag a guard that both `dist/repos_manifest-<ver>.tar.gz` and `dist/repos_manifest-<ver>-py3-none-any.whl` exist, then `upload-artifact` of `dist/`. Job `publish-testpypi` (dispatch only, environment `testpypi`) and job `publish-pypi` (`v*` tag only, environment `pypi`): each has `permissions: id-token: write` at job level only, downloads the artifact into `dist/`, and runs `pypa/gh-action-pypi-publish@release/v1` (TestPyPI with `repository-url: https://test.pypi.org/legacy/` and `skip-existing: true`). Attestations left at their default (on).
- `.github/workflows/test.yml`: new `package` job on pull requests and pushes (build + `twine check --strict`, `twine>=6.1`); the header comment now says a PR runs pre-commit and the package check.
- `README.md`: the 14 relative `docs/...` links are absolute `https://github.com/rolker/repos-manifest/blob/main/...` URLs (anchors kept); "Installing" leads with `pipx install repos-manifest`, the venv `pip` line, and the `[vcs]` forms; a pre-1.0 note; the git route names `@main`; "not published on PyPI yet" and the "Lines that install ... from PyPI come with its first release" line removed.
- `src/repos_manifest/sync.py`: comment above `VCS_HINT` rewritten; the hint text is unchanged.

### Commits

- `3dd6b8d` Package metadata for PyPI: 0.2.0, SPDX license, URLs, classifiers
- `ef3a3b7` Add release workflow: TestPyPI on manual run, PyPI on v* tag
- `fe63806` CI: build and twine check the package on pull requests
- `db3bc7d` README: install from PyPI, absolute links for the PyPI page
- `b9a918f` sync: the VCS_HINT comment no longer says the tool is unpublished

### Checks

- `python -m build` (scratchpad venv): sdist and wheel `repos_manifest-0.2.0` built; METADATA is 2.4 with `License-Expression: Apache-2.0`, `License-File: LICENSE`, the three Project-URLs.
- `twine check --strict` (twine 7.0.0): both PASSED.
- Wheel installed in a fresh scratchpad venv: `repos-manifest --version` prints `0.2.0`; `--help` runs.
- Tag guard run locally against the built dist: `v0.2.0` passes; `v0.2.1` and `v0.2.0-rc1` fail.
- Workflow YAML: actionlint is not installed (installing it was refused by the permission classifier), so both files were checked by a YAML parse: they parse, with the jobs, triggers, `if:`, `needs:`, environments and job-level permissions as intended. Neither workflow has run on GitHub.
- pre-commit on all five changed files: all hooks passed.
- pytest on tests/test_cli.py, tests/test_documents.py, tests/test_license_headers.py, tests/test_init_refusals.py (pins the hint), tests/test_vcs_lookup.py (reads `sync.VCS_HINT`): 112 passed. Full suite not run.

### Not done here

- No upload ran: TestPyPI waits for the owner's manual run of `release.yml`, PyPI for the `v0.2.0` tag. For the PR description: a pending publisher does not hold the name, only the first PyPI upload does; a deployment-branch rule on the `pypi` environment must allow `v*` tags.
- `docs/roadmap.md` Direction Check cell left for after the upload, as planned.

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-08 13:11 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**Branch**: feature/issue-17 at `d1c792a`
**Base**: origin/main
**Depth**: Deep (reason: release workflow holding OIDC publish authority, plus CI change; 186 lines over 5 files)
**Must-fix**: 0 | **Suggestions**: 5
**Round**: 1 | **Ship**: recommended — no must-fix findings; remaining suggestions can be applied or tracked

Specialists: static (YAML parse; yamllint and actionlint not installed), governance, plan drift (none: diff matches plan.md), Claude adversarial (local build, twine check, classifier check: no must-fix), cross-model gemini (complete, 7 suggestions) and codex (complete, 1 must-fix on GitHub settings outside the diff, kept here as a suggestion plus an owner call). Checked and fine: trigger/if/needs combinations (a tag runs build then PyPI only; a dispatch from any branch or tag runs build then TestPyPI only), the tag guard fails closed (`v0.2`, `v0.2.0-rc1`, `vfoo` all stop before the artifact), artifact handoff into `dist/`, job-level `id-token: write` replacing `contents: read`, PEP 639 metadata, no relative links left in README.

### Findings
- [x] (suggestion) A `v*` tag on any commit, not only one on main, publishes to PyPI for good; the repo has no `pypi` environment and no tag ruleset. Add an ancestry check in `build` (`fetch-depth: 0`, `git merge-base --is-ancestor "$GITHUB_SHA" origin/main`) and/or have the owner create `pypi` with a `v*`-tags deployment rule and a required reviewer before the first tag (codex, Claude adversarial, lead) — `.github/workflows/release.yml:44`, `:89`
- [x] (suggestion) TestPyPI with `skip-existing: true` reports green on a re-trial of the same version and leaves the old build there; a manual run from a non-main branch can also claim the version first, so main's later trial is skipped. Restrict `publish-testpypi` to `refs/heads/main`, or say in the comment that a re-trial needs a new (e.g. `.devN`) version (gemini, codex, Claude adversarial, lead) — `.github/workflows/release.yml:65`, `:83`
- [x] (suggestion) The `package` job comment says it catches "a README PyPI cannot render", but `twine check` does not render `text/markdown`; it checks the metadata only. Reword the comment (gemini) — `.github/workflows/test.yml:48`
- [x] (suggestion) Neither CI nor the release build installs the built wheel and runs `repos-manifest --version`; a broken entry point or missing module would pass `twine check` and reach PyPI. A two-line smoke step in `build` / `package` covers it (gemini) — `.github/workflows/release.yml:40`
- [x] (suggestion) The PyPI job has no recovery for a partial upload (wheel accepted, sdist not): a re-run stops on the existing file. Note the manual recovery (re-run once with `skip-existing: true`) in the comment or the PR description (codex, Claude adversarial) — `.github/workflows/release.yml:105`

## Checkpoint
**Status**: complete
**When**: 2026-12-08 13:11 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (the five suggestions are small and in the diff; the first guards an upload that can never be undone)
**After**: publish
**Decision**: address

Address all five suggestions of the Local Review (Pre-Push) at 3559a7e:
1. The PyPI job publishes only a tag whose commit is on main: fetch main and check `git merge-base --is-ancestor "$GITHUB_SHA" origin/main` before the build is uploaded; the GitHub environment rules stay the owner's choice, named in the PR.
2. The TestPyPI job runs only from `refs/heads/main`; the comment says a re-trial of a version already on TestPyPI is skipped, so a new trial needs a new version.
3. test.yml's comment no longer claims twine check renders the README.
4. The build job installs the built wheel in a fresh venv and runs `repos-manifest --version` (matching the version) and `--help` before the artifact is uploaded.
5. A comment by the PyPI step says how to recover from a partial upload (upload the missing file by hand with twine, or the next patch version).

## Implementation
**Status**: complete
**When**: 2026-12-08 13:13 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-17 at `3d764c5`
**Addressed**: Local Review (Pre-Push) at `d1c792a` (2026-12-08 13:11 -05:00)
**Commits**: c1089a7, f3e90dc, 6c6847c, c7f6285, 3d764c5

### Actions
- [x] PyPI publishes only a tag on a commit of main: `build` checks out with `fetch-depth: 0` and, on a tag push, fails closed when `origin/main` is missing or `git merge-base --is-ancestor "${GITHUB_SHA}^{commit}" origin/main` fails. The `pypi` environment rules (deployment rule, required reviewer) stay the owner's choice, to be named in the PR — `.github/workflows/release.yml:27`
- [x] TestPyPI job runs only on a manual run from `refs/heads/main`; the comment says a re-trial of a version already there is skipped and needs a new version; header comment updated — `.github/workflows/release.yml:83`, `:98`
- [x] test.yml `package` comment no longer says twine check renders the README — `.github/workflows/test.yml:48`
- [x] `build` and `package` install the wheel in a fresh venv and run `repos-manifest --version` (must equal pyproject's version) and `--help` before upload — `.github/workflows/release.yml:61`, `.github/workflows/test.yml:75`
- [x] Comment by the PyPI upload step names the recovery from a partial upload (upload the missing file by hand with twine, or the next patch version) — `.github/workflows/release.yml:125`

### Checks
- Ancestry step run locally in a scratch clone: commit on main (96773a0) exit 0; annotated tag on it exit 0; branch commit d1c792a exit 1 ("not on main"); unknown SHA exit 1; shallow single-branch clone without origin/main exit 1 ("origin/main was not fetched").
- Wheel step run locally on a fresh build of 0.2.0: exit 0; with pyproject bumped to 0.2.1 against the 0.2.0 wheel: exit 1 (version mismatch).
- Both workflow files parse (PyYAML); job `if`s and step order checked. actionlint/yamllint not installed. Pre-commit hooks ran on every commit. Full suite not run (host's direction; no Python source changed).

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-08 13:17 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**Branch**: feature/issue-17 at `56580db`
**Base**: origin/main
**Depth**: Deep (reason: release workflow holding OIDC publish authority, plus CI change; whole-diff classification, fix round 3559a7e..HEAD reviewed in full)
**Must-fix**: 0 | **Suggestions**: 3
**Round**: 2 | **Ship**: recommended — no must-fix findings; remaining suggestions can be applied or tracked

Round-1 suggestions: all five resolved (ancestry check on tag push, TestPyPI only from main with re-trial comment, test.yml comment reworded, wheel smoke step in build and package, partial-upload recovery comment). Specialists: static (both files parse; shellcheck clean on the new run blocks; yamllint/actionlint not installed), governance and plan drift (the fixes are the Checkpoint's five decisions, no other change), Claude adversarial (no must-fix; checked checkout fetch-depth 0 gives origin/main on a tag push, `^{commit}` with annotated tags in a scratch clone, `bash -e` behaviour, bare `--version` from installed metadata), cross-model gemini (complete, 4 suggestions; 2 false positives: `python -m build` builds the wheel from the sdist, so the wheel smoke test covers the sdist's contents, and the package job pins 3.12, so tomllib is there) and codex (complete, 1 must-fix taken as suggestion 1: the policy belongs to the owner's `pypi` environment, already the owner call to name in the PR, and before merge no commit but this branch has release.yml at all).

### Findings
- [ ] (suggestion) The ancestry check guards against mistakes but does not secure the release. A tag's run uses the release.yml at the tagged commit, so an off-main commit with an edited workflow skips the check. The real boundary is the `pypi` environment (required reviewer, `v*` deployment rule) and/or a tag ruleset; say so in the comment and in the PR's owner call (codex, gemini) — `.github/workflows/release.yml:31`
- [ ] (suggestion) The TestPyPI gate: `==` in Actions expressions ignores case, so a manual run on a branch `Main` also uploads; restricting the `testpypi` environment to main closes it. The re-trial comment could also say the `.devN` version has to be committed to main and set back before the tag (codex, gemini, Claude adversarial) — `.github/workflows/release.yml:98`, `:113`
- [ ] (suggestion) The partial-upload recovery runs `twine upload` by hand, which needs a PyPI API token (project-scoped) that trusted publishing never gives a maintainer; name that prerequisite (codex) — `.github/workflows/release.yml:141`

## Checkpoint
**Status**: complete
**When**: 2026-12-08 13:17 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (round 2 approved with no must-fix; its three suggestions are comment wording and an owner setting, carried to triage rather than a third pre-push round)
**After**: publish
**Decision**: publish

Carried to triage: the round-2 Local Review's three suggestions (b64a189): say in release.yml that the main check guards against mistakes and the `pypi` environment is the real protection; the TestPyPI gate's case-insensitive compare and the `.devN` re-trial note; the partial-upload recovery needs a project-scoped token.

## Integrated Review
**Status**: complete
**When**: 2026-12-08 13:18 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #18 at `14566c0`
**Sources**: 2 (Local Review (Pre-Push) @ `56580db` (covers 14566c0 via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

CI at head (run 48128550563, ci_wait `never`, recorded as read): `package` in progress (first run of the new job, no result yet), `pre-commit` in progress, `tests` skipped by design (`if: github.event_name == 'push'`; PRs run only pre-commit and package). No PR reviews or conversation comments; no Copilot review requested. All three findings verified still present in `.github/workflows/release.yml` at head (only progress.md changed since 56580db).

### Findings
- [x] (suggestion, Local Review (Pre-Push) @ 56580db) The tag-on-main ancestry check guards against mistakes, not attacks: a tag's run uses release.yml at the tagged commit, so an off-main commit with an edited workflow skips it. Say in the comment (and the PR's owner call) that the real boundary is the `pypi` environment (required reviewer, `v*` deployment rule) and/or a tag ruleset — `.github/workflows/release.yml:31`
- [x] (suggestion, Local Review (Pre-Push) @ 56580db) TestPyPI gate: `==` in Actions expressions is case-insensitive, so a manual run on branch `Main` also uploads; restrict the `testpypi` environment to main (repo setting, owner action) and have the re-trial comment say the `.devN` version must be committed to main and set back before tagging — `.github/workflows/release.yml:98`, `:113`
- [x] (suggestion, Local Review (Pre-Push) @ 56580db) The partial-upload recovery runs `twine upload` by hand, which needs a project-scoped PyPI API token that trusted publishing never gives a maintainer; name that prerequisite in the comment — `.github/workflows/release.yml:141`

### False positives

## Checkpoint
**Status**: complete
**When**: 2026-12-08 13:18 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (three small comment-level fixes in a workflow that publishes irreversibly; the owner chose to fix suggestions of this size on PRs #15 and #16)
**After**: findings
**Decision**: address

Address the Integrated Review's three findings (d3cb006):
1. release.yml's comment on the tag-on-main check says it guards against mistakes only; the `pypi` environment (required reviewer, `v*` rule) is the protection.
2. In the TestPyPI job, add a first step that fails unless `"$GITHUB_REF" = refs/heads/main` exactly (case-sensitive, in shell), since the expression's `==` ignores case; the re-trial comment says a `.devN` version is committed to main for the trial and set back before tagging.
3. The partial-upload recovery comment says a by-hand `twine upload` needs a project-scoped PyPI API token, made for that and deleted after.

## Implementation
**Status**: complete
**When**: 2026-12-08 13:19 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #18 at `066f2e1`
**Addressed**: Integrated Review at `14566c0` (2026-12-08 13:18 -05:00)
**Commits**: bc5afac, 44c014f, 066f2e1

### Actions
- [x] The tag-on-main check's comment says it guards against mistakes only (a tag's run uses release.yml at the tagged commit); the `pypi` environment (required reviewer, `v*` deployment rule) is the protection — `.github/workflows/release.yml:31-36`
- [x] TestPyPI job: a first step fails unless `"$GITHUB_REF" = refs/heads/main` exactly (shell, case-sensitive), since the job's `==` ignores case; the re-trial comment says a `.devN` version is committed to main for the trial and set back before tagging — `.github/workflows/release.yml:111-118`, `:126-129`
- [x] The partial-upload recovery comment says a by-hand `twine upload` needs a project-scoped PyPI API token, made for it and deleted after — `.github/workflows/release.yml:157-158`

### Checks
- shellcheck (0.x, `-s bash`) on the new run step: clean.
- The step's test by hand: `refs/heads/main` exits 0; `refs/heads/Main` exits 1; `refs/tags/v0.2.0` exits 1.
- release.yml parses (yaml.safe_load) after each change; pre-commit `check yaml` passed on all three commits.
- Full suite not run, as directed. Owner actions still open from the findings: restrict the `testpypi` environment to main, and confirm the `pypi` environment's required reviewer and `v*` rule.

## Local Review
**Status**: complete
**When**: 2026-12-08 13:20 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #18 at `fd0d8de`
**Depth**: Standard (reason: convergence check per handoff; scope: the Integrated Review's three findings at 14566c0/d3cb006 and `git diff d3cb006..fd0d8de -- .github`)
**Must-fix**: 0 | **Suggestions**: 0

Cross-model: skipped (convergence check, per handoff; a Codex cold read follows). All three findings resolved: (1) the tag-on-main comment says it guards against mistakes only and names the `pypi` environment as the protection; (2) the TestPyPI job's new first step compares `$GITHUB_REF` to `refs/heads/main` case-sensitively in shell, has no `if:` and no `continue-on-error` (none anywhere in release.yml), so it always runs and a failure stops the later download and upload steps (default `success()`); the re-trial comment says to commit the `.devN` version to main and set it back before tagging; (3) the recovery comment names the project-scoped PyPI API token. The diff adds nothing beyond these (comments plus one shell step); owner actions on the `testpypi`/`pypi` environment settings remain as recorded.

### Findings
- [ ] No issues found. LGTM.

## Integrated Review
**Status**: complete
**When**: 2026-12-08 13:20 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #18 at `2c0c8fa`
**Sources**: 2 (Local Review @ `fd0d8de` (covers 2c0c8fa via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

Convergence round after the fixes for the Integrated Review at `14566c0`. The Local Review at `fd0d8de` approved with no findings; the three earlier findings are closed in that review and confirmed present at head in `.github/workflows/release.yml` (lines 33, 115, 128, 158). The only open-findings entry left in the timeline, the Local Review (Pre-Push) at `56580db`, is stale and its three suggestions were ruled on and fixed through the Integrated Review at `14566c0`. No PR reviews or conversation comments; no Copilot review requested. CI at head (run 48129027399, ci_wait `never`, recorded as read): `package` and `pre-commit` pending at read time (both passed on the previous head 066f2e1/fd0d8de per host; only progress.md changed since), `tests` skipped by design (push to main only). Owner actions outside the code, named in the PR: restrict the `testpypi` environment to main; confirm the `pypi` environment's required reviewer and `v*` deployment rule.

### Findings

### False positives

## Local Review
**Status**: complete
**When**: 2026-12-08 13:34 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #18 at `c51bf55`
**Depth**: Deep (reason: cold read, cross-model only: codex, per handoff)
**Must-fix**: 0 | **Suggestions**: 3

Codex ran (EXIT=0) on the PR's title, URL and diff only. It raised one must-fix, which the lead downgraded to a suggestion: TestPyPI is a trial index, and dispatching a run needs write access. It also raised a plan-drift note, dropped because the PR body and the workflow header already say the trial is main-only.

### Findings
- [ ] (suggestion) The TestPyPI main-only check lives in the workflow file at the dispatched ref, so a modified branch can skip it. Add a deployment-branch rule (`main` only) on the `testpypi` environment and list it in the owner's steps. — `.github/workflows/release.yml:111`
- [ ] (suggestion) The publish jobs run `pypa/gh-action-pypi-publish@release/v1` and `actions/download-artifact@v4` from mutable refs while holding `id-token: write`. Consider pinning them to commit SHAs. — `.github/workflows/release.yml:160`
- [ ] (suggestion) Once merged, the README on main advertises `pipx install repos-manifest` before 0.2.0 is on PyPI. Keep the tagged-git fallback line until the upload is confirmed, or tag promptly. — `README.md:251`

## Integrated Review
**Status**: complete
**When**: 2026-12-08 13:23 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #18 at `45ef70a`
**Sources**: 2 (Local Review @ `c51bf55` (covers 45ef70a via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

Triage of the Codex cold read (Local Review @ `c51bf55`: approved, 0 must-fix, 3 suggestions). No PR reviews or conversation comments; no Copilot review requested. The Local Review (Pre-Push) at `56580db` is stale and was ruled on in the Integrated Review at `14566c0`. CI at head (run 48129439201): `package` pass, `pre-commit` pass, `tests` skipped by design (push to main only); ci_wait `never`.

Correction to the Integrated Review at `2c0c8fa`: it says the `testpypi` main-only rule is named among the owner's actions in the PR, but the PR body's "The owner's steps" lists only the publishers, the `pypi` environment and the post-merge tag. Hence finding 1.

On finding 2, current PyPA guidance (gh-action-pypi-publish README): the canonical example is `@release/v1`, with a note recommending a tag or full commit SHA "for security and reproducibility", paired with Dependabot. This repo has no `.github/dependabot.yml` and every other action is on a major tag, so a lone SHA pin would go stale unwatched. Worth doing as a follow-up together with Dependabot; not merge-blocking, since the `pypi` environment's required reviewer gates the real upload.

### Findings
- [ ] (suggestion, Local Review @ `c51bf55`) Add an owner step to the PR body: GitHub Settings → Environments → `testpypi`, deployment branches limited to `main`. The in-workflow check at line 113 runs from the dispatched ref, so a modified branch can skip it. PR body only, no code change. — `.github/workflows/release.yml`
- [ ] (suggestion, defer to follow-up, Local Review @ `c51bf55`) Pin `pypa/gh-action-pypi-publish` (and `actions/download-artifact`) in the publish jobs to a full commit SHA and add `.github/dependabot.yml` for `github-actions` to keep the pins current. Open a follow-up issue rather than doing it in this PR. — `.github/workflows/release.yml`

### False positives
- (Local Review @ `c51bf55`) The README on main advertises `pipx install repos-manifest` before 0.2.0 is on PyPI. — This is by design. The tag goes on the merge commit (owner step 3), and that commit's README becomes the PyPI page, so it has to carry the PyPI install line. A "not yet on PyPI" caveat would need a second commit before the tag, or would ship on the PyPI page itself. The gap lasts from merge until the owner runs step 3. During it, `pipx install repos-manifest` fails loudly ("no matching distribution") rather than installing something wrong, and the README already gives the `@main` git route under "Work not yet released" (README.md:268-271).

## Checkpoint
**Status**: complete
**When**: 2026-12-08 13:25 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: findings
**Decision**: merge

The owner answered "Merge", deferring the two open findings of the Integrated Review (76ace22): the `testpypi` environment's main-only rule stays an optional owner step (PR body, step 4); pinning the publish actions to commit SHAs with Dependabot is a follow-up (inbox).
