---
issue: 11
---

# Issue #11 — Add license headers to the source files

## Issue Review
**Status**: complete
**When**: 2026-12-08 11:45 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)

**Issue**: #11

### Scope Assessment

**Well-scoped?** Yes — one mechanical PR: a comment header on each Python file. The issue leaves one decision open (do the tests get headers); see Recommendations. The "22 modules" count is right (`src/repos_manifest/` has 22 `.py` files); the tests are 40 more.
**Right repo?** Yes — the licence and the source files are this project's.
**Serves**: none stated — the project's docs (`docs/design.md`, `docs/roadmap.md`) name no goal this serves; it is hygiene from the audit's checklist (queued in `docs/roadmap.md` under Onboarding).
**Design picture?** No change — a comment line does not change how the parts fit.
**Dependencies**: none identified.

### Principle Alignment

| Principle | Status | Notes |
|---|---|---|
| Only what's needed | OK | One SPDX line per file is the smallest header that states the licence; a full Apache boilerplate block would add 10+ lines to 62 files for no more information. |
| Put each thing at the level it applies to | OK | The header is per file, where the file is copied from. |

### ADR Applicability

| ADR | Triggered | Notes |
|---|---|---|
| None | No | No workspace ADR concerns licence headers in a project's sources. |

### Consequences

- Each module's docstring is its first statement. The header goes above it as `#` comment lines, so `__doc__` is unchanged; no file has a shebang.
- Black and flake8 (line length 100) accept comment lines before a docstring; run `pre-commit run --all-files` to confirm.
- `tests/test_documents.py` checks README.md and docs/*.md only; headers in `.py` files are not affected. Do not mention workspace tooling in any header.
- `pyproject.toml` says `license = { text = "Apache-2.0" }`, so the SPDX id matches it.

### Recommendations

- Use `# SPDX-License-Identifier: Apache-2.0` as the first line of every `src/repos_manifest/*.py` (22 files), above the docstring.
- Add the same line to the 40 test `.py` files (a header on all `.py` files is one rule and is what a licence scanner such as REUSE expects); leave the `.repos`, `.txt` fixture data alone.
- Skip a copyright line unless the owner names the holder and year; the issue says "if wanted", and a wrong holder is worse than none.
- Add a small test that every tracked `.py` file starts with the SPDX line, so a new module cannot miss it.

### Actions
- [ ] Use `# SPDX-License-Identifier: Apache-2.0` as the first line of every `src/repos_manifest/*.py` (22 files), above the docstring.
- [ ] Add the same line to the 40 test `.py` files (a header on all `.py` files is one rule and is what a licence scanner such as REUSE expects); leave the `.repos`, `.txt` fixture data alone.
- [ ] Skip a copyright line unless the owner names the holder and year; the issue says "if wanted", and a wrong holder is worse than none.
- [ ] Add a small test that every tracked `.py` file starts with the SPDX line, so a new module cannot miss it.

## Checkpoint
**Status**: complete
**When**: 2026-12-08 11:44 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (the four Actions are within the issue's scope: its body asks for SPDX lines and leaves the tests and a copyright line open)
**After**: issue-actions
**Decision**: proceed

The plan takes the review's four Actions: the SPDX line first in the 22 modules and in the 40 test files, no copyright line, and a test that every tracked .py file starts with the SPDX line. Listed for the owner's veto: tests included, no copyright line, the new test.

## Plan Authored
**Status**: complete
**When**: 2026-12-08 11:44 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-11/plan.md` at `a752922`

Prepend `# SPDX-License-Identifier: Apache-2.0` to all 62 tracked .py files (22 modules, 40 test files) with no copyright line, and add tests/test_license_headers.py to fail on any tracked .py file missing it. Verify with pre-commit and targeted tests (new test, test_documents, test_cli, compileall), not the 16-minute full suite.

## Plan Review
**Status**: complete
**When**: 2026-12-08 11:47 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: needs-work

**Issue**: #11 — Add license headers to the source files
**Plan**: `.agent/work-plans/issue-11/plan.md` at `a752922`
**Branch**: `feature/issue-11`

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | One mechanical PR: 62 one-line edits plus one new test and a roadmap row. Counts checked: `git ls-files '*.py'` gives 62 (22 in `src/repos_manifest/`, 40 in `tests/`); no file has a shebang or is empty. |
| Issue alignment | Needs work | All four issue-review Actions are taken (SPDX line in modules and tests, fixtures untouched, no copyright line, guard test). Plan's Serves line, as written: "Project goals: none written. Design document `docs/design.md`: no section covers licensing." That is wrong on the goals half: `project_setting.sh doc repos-manifest goals` gives `README.md#Goals`, which exists (see finding 1). |
| File targeting | Good | Right files. `tests/fixtures/stub_colcon/colcon` is a bash script, not `.py`, and is correctly outside the `*.py` rule. |
| Consequences | Good | `__doc__` unchanged, black/flake8 accept a leading comment, `test_documents.py` covers only Markdown. Nothing else reads first lines. |
| Principle alignment | Good | Only what's needed (one line, no boilerplate); Test what breaks (the guard fails on any file without the line, so it fails before the change and passes after); Keep one current design (no design change stated, correctly); Prior art (SPDX/REUSE taken, full boilerplate rejected). The self-check calls a principle "Enforcement over documentation"; its current name is "Enforce what matters, as simply as possible" (nit). |
| ADR compliance | Good | No ADR triggered. |
| ROS conventions | N/A | Python tooling, no ROS interfaces. |

### Findings

1. **[Issue alignment / Serves]** — The plan says the project has no written goals, but the project records its goals at `README.md#Goals` (`project_setting.sh doc repos-manifest goals`). Correct the `## Serves` line to cite `README.md#Goals` and name the goal the work serves (closest: "This repo holds the specification of the manifest format and a set of tools ... Anyone can pick the ones they want, or write their own" — a per-file licence line lets a picked-up file carry its terms), or state plainly that it serves no listed goal and is onboarding hygiene queued in `docs/roadmap.md#onboarding`. The design half ("no section of `docs/design.md` covers licensing") is right. **Must-fix.**
2. **[File targeting]** — Step 6 is conditional ("if the roadmap's convention calls for it"). The roadmap holds open rows only ("picked up like any other open roadmap row"); make it concrete: remove the #11 row from the Onboarding table (and the section, if it is left empty) in the implementing PR. Should-fix.
3. **[Principle alignment]** — Rename "Enforcement over documentation" in the self-check to "Enforce what matters, as simply as possible". Nit.

### Summary

The approach is sound, minimal and tested, and needs no structural change. The Serves line misstates that the project has no goals; correct it against `README.md#Goals` before implementation.

### Recommended Actions

- [ ] Rewrite the plan's `## Serves` line to cite `README.md#Goals` (naming the goal served, or saying it serves none listed and is onboarding hygiene).
- [ ] Make step 6 concrete: remove the #11 row from `docs/roadmap.md`'s Onboarding table (and the empty section) in the PR.
- [ ] Use the current principle name "Enforce what matters, as simply as possible" in the self-check.

## Checkpoint
**Status**: complete
**When**: 2026-12-08 11:45 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (the review's must-fix and should-fix are wording in plan.md, not changes to the approach; time comes before another plan round)
**After**: plan
**Decision**: proceed

The Plan Review (c6d871f) found the approach sound. Its three items go to the implement pass as directions, to be fixed in plan.md in the same pass:
- must-fix: the Serves line cites README.md#Goals (a license line in each file keeps a copied file's terms; else say it serves no listed goal and is onboarding hygiene from the roadmap).
- should-fix: step 6 removes the #11 row from the roadmap's Onboarding table, and the section if it is left empty.
- nit: the principle's current name is "Enforce what matters, as simply as possible".
Listed for the owner's veto: proceeding without a second plan review.

## Implementation
**Status**: complete
**When**: 2026-12-08 11:46 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Branch**: feature/issue-11 at `49ce5d6`

- e1ac462: plan.md fixed per the Plan Review: Serves cites README.md#Goals ("Anyone can pick the ones they want...") with onboarding hygiene as the fallback; step 6 made concrete; principle renamed "Enforce what matters, as simply as possible".
- 08a6a29: `# SPDX-License-Identifier: Apache-2.0` added as line 1 of all 62 tracked `.py` files (22 in src/repos_manifest/, 40 in tests/); `git diff --stat` showed 62 files, 62 insertions, no other lines. New `tests/test_license_headers.py` checks every `git ls-files '*.py'` file starts with the line (skips without git or a work tree).
- 49ce5d6: removed the #11 row and the now-empty `## Onboarding` section from docs/roadmap.md.
- `python -m compileall -q src tests`: ok.
- `pytest tests/test_license_headers.py tests/test_documents.py tests/test_cli.py -q`: 64 passed in 0.82s.
- `pre-commit run --all-files`: all hooks passed (black, flake8 included).
- Full suite not run (about 16 minutes); header-only edits, per plan step 4.

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-08 11:48 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**Branch**: feature/issue-11 at `08e69bf`
**Base**: main
**Depth**: Deep (reason: 66 files, 311 changed lines; mechanical header-only change)
**Must-fix**: 0 | **Suggestions**: 4
**Round**: 1 | **Ship**: recommended — no must-fix findings; remaining suggestions can be applied or tracked

### Findings
- [ ] (suggestion) Guard test skips on any git error and fails (not skips) inside an enclosing repo; check show-toplevel == ROOT, then fail on git errors — `tests/test_license_headers.py:18`
- [ ] (suggestion) Use `git ls-files -z` and skip tracked-but-deleted paths — `tests/test_license_headers.py:19`
- [ ] (suggestion) Serves section links the removed `docs/roadmap.md#onboarding` — `.agent/work-plans/issue-11/plan.md:35`
- [ ] (suggestion) **When** timestamps out of order (Plan Authored 11:55 after Plan Review/Implementation) — `.agent/work-plans/issue-11/progress.md:67`

## Checkpoint
**Status**: complete
**When**: 2026-12-08 11:49 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (round 1 approved with no must-fix; Ship recommended)
**After**: publish
**Decision**: publish

The four suggestions stay open for the owner at the findings and merge question: two on the guard test's git handling (tests/test_license_headers.py:18, :19), one stale link in plan.md, one on progress.md timestamps.

## Integrated Review
**Status**: complete
**When**: 2026-12-08 11:50 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #15 at `f2b0ff0`
**Sources**: 2 (Local Review (Pre-Push) @ `08e69bf` (covers f2b0ff0 via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

### Findings
- [x] (low, Local Review (Pre-Push) @ 08e69bf) Guard test skips on any non-zero `git ls-files` exit, so a git failure in CI (e.g. a "dubious ownership" refusal in a container) silently turns the guard off; and an untracked copy inside an enclosing repo fails with "found no Python files" instead of skipping. Skip only when `git rev-parse --show-toplevel` is not ROOT (or git is absent); fail on any other git error — `tests/test_license_headers.py`
- [x] (nit, Local Review (Pre-Push) @ 08e69bf) `git ls-files "*.py"` without `-z` returns C-quoted names for unusual paths, and a tracked file deleted in the work tree makes `open()` raise instead of being skipped; use `-z`, split on NUL, and skip paths that do not exist — `tests/test_license_headers.py`
- [x] (nit, Local Review (Pre-Push) @ 08e69bf) Several **When** fields disagree with their commit times: Plan Authored says 11:55 (committed 11:44), Issue Review 11:45 (committed 11:43), Plan Review 11:47 (committed 11:45); the timeline reads out of order. Correct the Plan Authored time at least — `.agent/work-plans/issue-11/progress.md`

### False positives
- (Local Review (Pre-Push) @ 08e69bf) Plan's Serves section links the removed `docs/roadmap.md#onboarding` — plan.md is a pre-implementation record: the anchor existed when the plan was written, and the plan's own file table lists removing that section as part of this change; plan wording need not track the implementation.

## Checkpoint
**Status**: complete
**When**: 2026-12-08 11:50 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (finding 1 is a real gap in the guard this PR adds: a git error turns it off silently; the fix is small)
**After**: findings
**Decision**: address

Fix the three valid findings of the Integrated Review (3689e09): the guard test skips only when git is missing or the checkout is not the project's own top level, and fails on any other git error; it reads `git ls-files -z` and skips tracked paths that do not exist; the Plan Authored **When** is corrected. Finding 4 (the plan's link) was judged a false positive.

## Implementation
**Status**: complete
**When**: 2026-12-08 11:51 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #15 at `25fd3a1`
**Addressed**: Integrated Review at `f2b0ff0` (2026-12-08 11:50 -05:00)
**Commits**: 2e060b8, 8254745, 25fd3a1

### Actions
- [x] Guard test skips only when git is absent, the directory is not a git work tree, or `git rev-parse --show-toplevel` is not ROOT (a copy inside another repo); any other git error fails the test — `tests/test_license_headers.py`
- [x] Guard test reads `git ls-files -z '*.py'`, splits on NUL, and skips tracked paths missing from the work tree — `tests/test_license_headers.py`
- [x] Plan Authored **When** corrected to its commit time, 11:44 -05:00 — `.agent/work-plans/issue-11/progress.md:67`
- Finding 4 (plan's link to the removed roadmap section) left as is: false positive per the Integrated Review and the host's checkpoint.

### Checks
- `PYTHONPATH=src python3 -m pytest -q tests/test_license_headers.py tests/test_documents.py`: 12 passed.
- By hand: git missing from PATH: skipped ("git is not installed"); tree copied inside another git repo: skipped ("inside another git work tree"); copy in no repo: skipped ("not a git work tree"); corrupt .git/index: failed (CalledProcessError from git ls-files); tracked file deleted in the work tree: passed (path skipped). A dubious-ownership refusal could not be produced as one user; it takes the fail path because its message is not "not a git repository".

## Local Review
**Status**: complete
**When**: 2026-12-08 11:52 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #15 at `dab1b84`
**Depth**: Deep (reason: fix-round convergence check per handoff; whole diff 66 files, +394 -9)
**Must-fix**: 0 | **Suggestions**: 0

Scope: the fix diff `08e69bf..dab1b84` against the Integrated Review (3689e09). Cross-model: skipped (convergence check, per handoff). All three valid findings resolved: (1) the guard skips only when git is absent, the directory is not a git work tree, or the top level is not ROOT, and fails on any other git error; checked by hand: a copy nested in another repo skips, a copy in no repo skips; (2) `git ls-files -z` split on NUL, missing tracked paths skipped; (3) Plan Authored **When** now 11:44 -05:00, its commit time. `PYTHONPATH=src python3 -m pytest -q tests/test_license_headers.py`: 1 passed. CI pending at review time.

### Findings
- [ ] No issues found. LGTM.

## Integrated Review
**Status**: complete
**When**: 2026-12-08 11:53 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #15 at `e92cb6d`
**Sources**: 2 (Local Review @ `dab1b84` (covers e92cb6d via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

No pull-request reviews or conversation comments; no Copilot review was requested. The PR-mode Local Review at `dab1b84` approved the fix pass with no findings. The stale Local Review (Pre-Push) at `08e69bf` (4 open boxes) was ruled on in the Integrated Review at `f2b0ff0` (commit 3689e09): three valid findings, all fixed in 2e060b8, 8254745, 25fd3a1 and re-verified here against `tests/test_license_headers.py` and the Plan Authored **When**; one false positive (plan's roadmap link). CI (pre-commit, tests on Python 3.10 and 3.14) pending at triage; `ci_wait` is `never`.

### Findings
None.

### False positives
None new.

## Local Review
**Status**: complete
**When**: 2026-12-08 11:54 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #15 at `b1603c0`
**Depth**: Standard (reason: cold read, cross-model only: codex, per handoff)
**Must-fix**: 0 | **Suggestions**: 1

Codex ran (EXIT=0) on the PR diff only and found no must-fix. Lead checks: every
tracked `.py` file starts with the SPDX line, the source/test changes are the header
line only plus the new guard test, `tests/test_license_headers.py` passes. Codex's
second point (tracked `.py` symlinks would be followed or skipped) was dropped as
speculative: the repo tracks no symlinks.

### Findings
- [ ] (suggestion) `top.stdout.strip()` also strips whitespace from the checkout path; use `.rstrip("\n")` so a path ending in a space is not skipped as "another work tree" — `tests/test_license_headers.py:31`

## Integrated Review
**Status**: complete
**When**: 2026-12-08 11:55 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #15 at `fbebc51`
**Sources**: 2 (Local Review @ `b1603c0` (covers fbebc51 via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

No pull-request reviews or conversation comments; no Copilot review was requested. The cold-read Local Review at `b1603c0` (codex, approved) left one suggestion, confirmed against the code: line 31 builds the toplevel path from `top.stdout.strip()`, which drops trailing spaces of a checkout path, so the guard test would skip itself in a folder whose name ends in a space. The stale Local Review (Pre-Push) at `08e69bf` was ruled on earlier (Integrated Review at `f2b0ff0`, commit 3689e09). CI (pre-commit, tests on Python 3.10 and 3.14) pending at triage; `ci_wait` is `never`.

### Findings
- [x] (suggestion, Local Review @ `b1603c0`) `Path(top.stdout.strip())` strips whitespace from the checkout path; use `top.stdout.rstrip("\n")` so a path ending in a space is not skipped as "another work tree" — `tests/test_license_headers.py:31`

### False positives
None new.

## Checkpoint
**Status**: complete
**When**: 2026-12-08 11:57 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: findings
**Decision**: address

The owner chose "Fix it first" for the one open suggestion of the Integrated Review (07975e9): `tests/test_license_headers.py:31` strips all whitespace from the checkout path, so a folder name ending in a space makes the guard skip; use `.rstrip("\n")`.

## Implementation
**Status**: complete
**When**: 2026-12-08 11:57 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #15 at `19ba288`
**Addressed**: Integrated Review at `fbebc51` (2026-12-08 11:55 -05:00)
**Commits**: 19ba288

### Actions
- [x] Read the checkout path with `top.stdout.rstrip("\n")` instead of `.strip()`, so a path ending in a space is not skipped as another work tree; no other path in the test is stripped (line 48 already strips only `\n`) — `tests/test_license_headers.py:31`

### Checks
- `PYTHONPATH=src python3 -m pytest -q tests/test_license_headers.py`: 1 passed
- By hand, a clone in a scratchpad folder whose name ends in a space: with the fix, 1 passed; with the old line, 1 skipped ("inside another git work tree"). Clone removed.

## Local Review
**Status**: complete
**When**: 2026-12-08 11:58 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #15 at `d4a4776`
**Depth**: Light (reason: round 3 convergence check per handoff)
**Must-fix**: 0 | **Suggestions**: 0

Cross-model: skipped (round-3 convergence check, per handoff). Scope: the Integrated Review 07975e9 finding (`tests/test_license_headers.py:31` stripped all whitespace from the checkout path) and `git diff fbebc51..d4a4776 -- tests/`. The fix `.strip()` -> `.rstrip("\n")` keeps leading/trailing spaces in the path and drops only git's newline terminator (text=True normalizes CRLF), so the finding is resolved; the line introduces nothing new. `PYTHONPATH=src python3 -m pytest -q tests/test_license_headers.py`: 1 passed; pyflakes clean.

### Findings
- [ ] No issues found. LGTM.

## Integrated Review
**Status**: complete
**When**: 2026-12-08 11:59 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #15 at `47063bd`
**Sources**: 2 (Local Review @ `d4a4776` (covers 47063bd via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

The one open finding of the Integrated Review at `07975e9` (`tests/test_license_headers.py:31` stripped all whitespace from the checkout path) is fixed in 19ba288: the line now reads `top.stdout.rstrip("\n")`, confirmed in the code at head. The round-3 Local Review at `d4a4776` approved with no findings. No pull-request reviews or conversation comments (no Copilot review was requested). Dropped entries `08e69bf` (Local Review (Pre-Push)) and `b1603c0` (Local Review) are stale and were already ruled on in 3689e09, b1603c0 and 07975e9; not re-listed. CI (pre-commit, tests 3.10, tests 3.14) was still running at triage; `ci_wait` is `never`, recorded as read.

### Findings
None.

### False positives
None.

## Checkpoint
**Status**: complete
**When**: 2026-12-08 12:04 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: merge
**Decision**: merge

The owner answered "Merge" at the merge checkpoint, with no open findings, the cold read done, and CI not yet run on the head (ci_wait=never).
