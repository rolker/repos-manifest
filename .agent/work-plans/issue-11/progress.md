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
**When**: 2026-12-08 11:55 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-11/plan.md` at `a752922`

Prepend `# SPDX-License-Identifier: Apache-2.0` to all 62 tracked .py files (22 modules, 40 test files) with no copyright line, and add tests/test_license_headers.py to fail on any tracked .py file missing it. Verify with pre-commit and targeted tests (new test, test_documents, test_cli, compileall), not the 16-minute full suite.
