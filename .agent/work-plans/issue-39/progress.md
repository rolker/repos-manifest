---
issue: 39
---

# Issue #39 — add-distro: a work-tree path containing a newline is misread

## Issue Review
**Status**: complete
**When**: 2026-12-12 00:53 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)

**Issue**: #39

### Scope Assessment

**Well-scoped?** Yes. One function, `work_trees` in `src/repos_manifest/update.py`, plus tests and a CHANGELOG line. It is a small PR.
**Right repo?** Yes. The bug is in this project.
**Serves**: none written down (the project has no goals section); it keeps add-distro's move check and `update`'s holder check reading work trees correctly, under `docs/design.md#adding-a-distro`.
**Design picture?** No change, unless the git minimum rises (option 2): then `docs/design.md` (lines ~1344, 2593, 2613) and `README.md:175` name 2.23 and would change.
**Dependencies**: none open. It follows PR 38 (issue 36).

Note on reach: `work_trees` is shared. It feeds `add_distro._outside_work_trees` and `add_distro.py:377`, and `worktree_holding` in `update.py` (sync, switch and friends). A fix there changes all of them, not only add-distro.

### Principle Alignment

| Principle | Status | Notes |
|---|---|---|
| Fail closed / refuse rather than guess | OK | Option 1 matches it: `-z` on git 2.36+, and on older git refuse (return None) when the output cannot be read with certainty. |
| Only what's needed | Watch | Option 2 (raise `GIT_MINIMUM` to 2.36) drops Ubuntu 22.04 (git 2.34) and 20.04 (2.25) for a rare case, and touches README and design docs. Option 3 (read `worktrees/*/gitdir`) means a second parser beside `_linked` readers that already exist, and was ruled out in #36 as too large. |
| Consistency of stated minimum | Watch | If `-z` is used conditionally, `gitenv.py` needs a second constant or a version check next to `GIT_MINIMUM`, and the comment at `gitenv.py:130` should say `-z` is optional from 2.36. |

### ADR Applicability

| ADR | Triggered | Notes |
|---|---|---|
| None found for this project | No | Not checked beyond the project's docs; no ADR directory in this repo. |

### Consequences

- Tests for a path containing a newline (a real `git worktree add` into such a directory) on both the `-z` path and the older-git refusal path (the latter by forcing the version check).
- CHANGELOG entry.
- Option 2 only: README.md:175 and the three `docs/design.md` spots naming 2.23.

### Recommendations

- Take option 1, with the older-git branch cheap and closed: on git before 2.36, read the plain output and return None (the existing "git cannot list them" refusal) if any non-empty line does not start with a known porcelain key (`worktree `, `HEAD `, `branch `, `detached`, `bare`, `locked`, `prunable`). A newline in a path leaves a stray line, so this refuses it without a new parser. On 2.36+, run with `-z` and split on NUL.
- Check the `-z` format when writing it: records are NUL-terminated fields and a blank NUL separates work trees; the current loop keys on line prefixes and will need to split on `\0` instead of `\n`.
- Decide the version test in `gitenv.py` (a parsed version tuple, since `Git` may not know the version at `work_trees` call time) rather than probing by trying `-z` and falling back on failure, which would hide a real failure.
- Keep the fix in `work_trees` so `worktree_holding` gets it too, and say so in the CHANGELOG.

### Actions
- [ ] Take option 1, with the older-git branch cheap and closed: on git before 2.36, read the plain output and return None (the existing "git cannot list them" refusal) if any non-empty line does not start with a known porcelain key (`worktree `, `HEAD `, `branch `, `detached`, `bare`, `locked`, `prunable`). A newline in a path leaves a stray line, so this refuses it without a new parser. On 2.36+, run with `-z` and split on NUL.
- [ ] Check the `-z` format when writing it: records are NUL-terminated fields and a blank NUL separates work trees; the current loop keys on line prefixes and will need to split on `\0` instead of `\n`.
- [ ] Decide the version test in `gitenv.py` (a parsed version tuple, since `Git` may not know the version at `work_trees` call time) rather than probing by trying `-z` and falling back on failure, which would hide a real failure.
- [ ] Keep the fix in `work_trees` so `worktree_holding` gets it too, and say so in the CHANGELOG.

## Checkpoint
**Status**: complete
**When**: 2026-12-12 00:53 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (the actions choose among the issue's own options; no scope change)
**After**: issue-actions
**Decision**: proceed

The four actions take the issue's option 1 (`-z` on git 2.36+, fail closed on older git) and say how; none adds or drops a behaviour the issue asks for. The plan should also cover a newline'd path whose tail itself begins with a known porcelain key (the stray-line check alone would not catch it), and say how `sync`/`switch` (through `worktree_holding`) behave when the list is refused on old git.

## Plan Authored
**Status**: complete
**When**: 2026-12-12 00:55 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-39/plan.md` at `afc8586`

Option 1: `-z` on git 2.36+ chosen from a parsed version; on older git the plain list is accepted only if it passes a stray-line check, a strict record grammar and a record-count check against `worktrees/*`, which also closes `/a\nHEAD x` and fake-record paths. Refusals carry a reason that `worktree_holding` (sync/switch) and add-distro's move show. Tests patch one version seam and use canned output, so none depends on the host git.
