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

## Plan Review
**Status**: complete
**When**: 2026-12-12 00:56 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: needs-work

**Issue**: #39 — add-distro: a work-tree path containing a newline is misread
**Plan**: `.agent/work-plans/issue-39/plan.md` at `afc8586`
**Branch**: `feature/issue-39`

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | One PR: gitenv, update, add_distro, tests, CHANGELOG. |
| Issue alignment | Good | Takes option 1 as the issue review and checkpoint asked; covers the key-shaped tail and says how sync/switch behave on refusal. Serves: "Project has no goals document; falls under `docs/design.md#adding-a-distro` (move safeguards) and the work-tree checks of sync/switch." |
| File targeting | Good | All callers of `work_trees` named (add_distro 377/551, worktree_holding callers, url-change 1672); the existing expectation at `test_add_distro_flat.py:1441` is listed. |
| Consequences | Good | Message changes flow to the one existing test; GIT_MINIMUM unchanged so README/design stay. |
| Principle alignment | Needs work | Fail closed: met. "Enforce what matters, as simply as possible" / "Only what's needed": step 3 (stray-line + full record grammar + record count) is sound if implemented strictly, but a much smaller check closes the same case as safely (finding 1). |
| ADR compliance | Good | No ADRs in this repo. |
| ROS conventions | N/A | Not a ROS package. |

### Findings

1. **[Principle alignment] Medium** — Step 3's three-part check is sound but disproportionate. Every linked path old git lists is the content of `<common>/worktrees/<id>/gitdir` (rtrimmed, `/.git` stripped), and the main path comes from the common dir; verified on git 2.53 that `gitdir` holds the raw newline (`.../a\nHEAD x/.git\n`). So on git < 2.36: refuse if the common dir path, or any `gitdir` content with its trailing newline removed, contains `\n`; otherwise no listed path contains a newline and the existing line parser is exact. This reads the same files `_git_dirs` (and the plan's count) already read, is not a second parser of the list (the #36 objection to option 3), and replaces the grammar, stray-line and count logic and most of their injection tests with one test per side. If the grammar route is kept anyway, see 2-4.
2. **[Approach] Low** — Count rule must mirror git's `get_linked_worktree`: git skips an entry whose `gitdir` is missing, empty or unreadable (verified: an emptied `gitdir` drops the entry from the list), and a non-directory entry. "Holding a `gitdir` file" counts an empty one and falsely refuses; count entries whose `gitdir` reads non-empty. Also state explicitly that a missing `worktrees/` dir counts as 0 (the plan's "entries cannot be read, refuse" could be read as refusing every repo with no linked work trees); `_git_dirs` already does this right.
3. **[Approach] Low** — Grammar must be strict on alternatives: `bare` iff no `HEAD`; at most one of `branch`/`detached`/`bare`; `HEAD` may stand with neither `branch` nor `detached` (git prints that for an unreadable HEAD ref). Otherwise a bare main path ending in `\nHEAD x` (followed by the real `bare`) or a valid-but-unusual record is misjudged. Submodule common dirs (`.git/modules/x`) are fine since the count uses `--git-common-dir`; locked reasons are C-quoted by git and prunable reasons are fixed git text, so neither can inject lines.
4. **[Tests] Low** — The real-git test cannot use plain `git worktree add <dir-with-newline>`: git derives a branch name from the basename and fails ("not a valid branch name"). Use `--detach` or `-b <name>`.
5. **[Approach] Info** — Either old-git check has a list-then-scan race (a work tree added or removed between the two reads); it can only refuse falsely except in a contrived concurrent remove-plus-newline case. Acceptable; no action.

### Summary

The plan is correct, complete and fail-closed; the version seam, refusal reasons and caller coverage are good. The old-git branch works but is heavier than needed: a newline scan of the common dir and `gitdir` files closes the case as safely with far less code and tests. Small fix before implementation.

### Recommended Actions

- [ ] Replace step 3 (a/b/c) with the `gitdir`/common-dir newline scan on git < 2.36, or record why the grammar route is kept.
- [ ] If the grammar route stays: count only entries with a non-empty readable `gitdir`, treat a missing `worktrees/` as 0, and make the record grammar strict on `bare`/`HEAD`/`branch`/`detached` alternatives.
- [ ] Real-git newline test: create the work tree with `--detach` (or `-b`).

## Checkpoint
**Status**: complete
**When**: 2026-12-12 00:57 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (plan review asked for a smaller old-git check; first revise)
**After**: plan
**Decision**: revise

Revise the plan per the review: on git before 2.36, replace steps 3a-3c (stray lines, record grammar, record count) with the review's finding 1, a newline check on the paths old git lists from: refuse when the common-dir path contains a newline, or any `<common>/worktrees/<id>/gitdir` holds a newline once its one trailing newline is removed; otherwise the existing line parser reads the list exactly. A missing `worktrees/` directory is no refusal; an unreadable entry fails closed. Keep `-z` on 2.36+, the version seam, the refusal reasons and messages, and the CHANGELOG. Real-git tests create the work tree with `--detach` (finding 4). Drop the grammar and count tests that no longer apply. This reads the admin files only to test for a newline, not to parse the list, so it is not the second parser #36 ruled out.

## Plan Authored
**Status**: complete
**When**: 2026-12-12 00:57 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-39/plan.md` at `e5ce0aa`

Revision per the plan review and checkpoint: on git before 2.36 the grammar and count checks are replaced by a newline scan of the common-dir path and each `worktrees/<id>/gitdir`; `-z` on 2.36+, the version seam, refusal reasons and CHANGELOG are kept. Real-git test uses `worktree add --detach`; grammar and count tests dropped.
