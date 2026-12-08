# Plan: Add license headers to the source files

## Issue

https://github.com/rolker/repos-manifest/issues/11

## Context

The project is Apache-2.0 (`LICENSE`, `pyproject.toml`), but none of the 62 tracked `.py` files says so. The issue review's four Actions (confirmed at the issue-actions checkpoint) set the scope: one SPDX line per file, no copyright line, and a test that keeps new files honest.

## Approach

1. **Prepend the header** — insert `# SPDX-License-Identifier: Apache-2.0` as line 1 of the 22 modules in `src/repos_manifest/` and the 40 `.py` files under `tests/` (`conftest.py`, `githttp.py`, `helpers.py`, `status_cases.py`, `test_*.py`). A one-off script in the session scratchpad does it (skip a file already starting with the line; no file has a shebang or is empty), then it is deleted. The line sits above the module docstring as a comment, so `__doc__` is unchanged. Fixture data (`.repos`, `.txt`) is untouched.
2. **Add the guard test** — new `tests/test_license_headers.py` (itself starting with the SPDX line). It lists `git ls-files '*.py'` from the repository root (found from `__file__`), skips with a message if git or the work tree is unavailable, and fails naming every file whose first line is not exactly the SPDX line.
3. **Run the hooks** — `pre-commit run --all-files` (black and flake8 at line length 100 accept a leading comment).
4. **Run targeted tests only** (the full suite takes about 16 minutes): `pytest tests/test_license_headers.py tests/test_documents.py tests/test_cli.py -q`. Header-only edits cannot change behaviour, and a syntax slip would show at import in these. Also `python -m compileall -q src tests`. No parallel flag is needed.
5. **Check the diff is header-only** — `git diff --stat` shows +1 line in each of 62 files, plus the new test; `git diff -U0 | grep '^[-+]' | grep -v SPDX` shows only the new test and diff markers.
6. **Roadmap** — remove the #11 row from the `## Onboarding` table in `docs/roadmap.md` (the table holds open rows only). It is the table's only row, so the whole `## Onboarding` section goes with it.

## Files to Change

| File | Change |
|------|--------|
| `src/repos_manifest/*.py` (22) | Add SPDX line as line 1 |
| `tests/*.py` (40) | Add SPDX line as line 1 |
| `tests/test_license_headers.py` | New: every tracked `.py` starts with the SPDX line |
| `docs/roadmap.md` | Remove the #11 row and the `## Onboarding` section it leaves empty |

## Prior Art

The SPDX short-identifier convention (as REUSE and licence scanners expect) is taken. The full Apache boilerplate block and a copyright line are rejected: ten more lines per file add no information, and the issue names no holder or year. The project's other tests (`tests/test_documents.py`) already check repo files, so the guard follows that pattern.

## Serves

Project goals: [README.md#Goals](../../../../README.md#goals), the line "The tools are one way to use a manifest. Anyone can pick the ones they want, or write their own against the specification." A license line in each file lets a file that is picked up and copied keep its terms. Otherwise this is onboarding hygiene queued in `docs/roadmap.md#onboarding`. Design document `docs/design.md`: no section covers licensing.

## Design Picture

No change to the design picture; `docs/design.md` describes behaviour, not file headers.

## Principles Self-Check

| Principle | Consideration |
|---|---|
| Only what's needed | One line per file, no copyright line, one small test. |
| Put each thing at the level it applies to | The header is per file, where the file is copied from. |
| Enforce what matters, as simply as possible | The test enforces the rule rather than leaving it to a note. |

## ADR Compliance

| ADR | Triggered | How addressed |
|---|---|---|
| None | No | No workspace ADR concerns licence headers in a project's sources. |

## Consequences

| If we change... | Also update... | Included in plan? |
|---|---|---|
| `.py` file first lines | Nothing reads them: `__doc__` is unchanged, `test_documents.py` covers only README.md and docs/*.md | Yes (checked in step 4) |
| New `.py` files later | Must carry the line | Yes (guard test) |

## Open Questions

- None. The owner may veto the choices listed at the checkpoint: tests included, no copyright line, the new test.

## Estimated Scope

Single PR.
