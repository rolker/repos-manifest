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

## Plan Review
**Status**: complete
**When**: 2026-12-12 00:59 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: needs-work

**Issue**: #39 — add-distro: a work-tree path containing a newline is misread
**Plan**: `.agent/work-plans/issue-39/plan.md` at `e5ce0aa`
**Branch**: `feature/issue-39`

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | One PR: gitenv, update, add_distro, tests, CHANGELOG. |
| Issue alignment | Good | The revision does what the checkpoint asked: steps 3a-3c are replaced by the newline check; a missing `worktrees/` is no refusal; an unreadable entry fails closed; `-z` on 2.36+, the version seam, the refusal reasons and messages and the CHANGELOG are kept; the real-git test uses `worktree add --detach`; grammar and count tests are gone. Serves: "Project has no goals document; falls under `docs/design.md#adding-a-distro` (move safeguards) and the work-tree checks of sync/switch." |
| File targeting | Good | Unchanged from the first review; all callers named. |
| Consequences | Good | Message change flows to `test_add_distro_flat.py:1441`; `GIT_MINIMUM` unchanged. |
| Principle alignment | Needs work | Fail closed holds for linked work trees, but the common-dir half as written can miss the main path (finding 1). Otherwise minimal and simple. |
| ADR compliance | Good | No ADRs in this repo. |
| ROS conventions | N/A | Not a ROS package. |

### Findings

1. **[Approach] Medium** — "refuse when the common-dir path (`--git-common-dir`) contains `\n`" must test the resolved path, not the command's output. From the main work tree `git rev-parse --git-common-dir` prints `.git` (checked on git 2.53 in a repo at `.../a\nb`: output `.git\n`), so the raw output never shows a newline in the repo's own directory, which is exactly the main path old git lists (2.35: `strbuf_add_real_path(get_git_common_dir())` minus `/.git`; 2.23: `strbuf_add_absolute_path`, i.e. from the physical cwd without resolving a `.git` link). Also `Git.out` strips all surrounding whitespace, so a common dir whose name ends in a newline (bare or `--separate-git-dir`) loses it. Fix: take the output from `git.run`, drop only its one trailing newline, and test both `os.path.realpath(git.place / common)` and the unresolved `os.path.abspath(os.path.realpath(git.place) / common)` (the 2.23 form); `_git_dirs` already resolves the same way. State this in step 3 and add a test where the main work tree's directory has the newline and the list is run from it (the most common case, which the current test list does not cover).
2. **[Approach] Low** — On git 2.23 (`get_linked_worktree` up to at least the 2.2x line) a `gitdir` whose content does not end in `/.git` is listed as `absolute_path(".")`, the physical path of the work tree git runs in, not the file's content. Test that path too (`os.path.realpath(git.place)` after git's chdir to the top, i.e. `--show-toplevel` resolved); one more string in the same check. 2.35 lists the trimmed content as is, which the plan covers.
3. **[Approach] Low** — Match git's skips for entries, or say why not: git iterates every name in `worktrees/` and skips any whose `gitdir` it cannot read or reads as empty (`strbuf_read_file <= 0`), so a non-directory `worktrees/<id>` and a missing `gitdir` are never listed and cannot be misread. The plan's "an entry whose `gitdir` cannot be read fails closed" would refuse a repo with a stray file in `worktrees/` or a leftover entry with no `gitdir`. Suggest: skip a non-directory entry and a `gitdir` that does not exist (as `_git_dirs` skips non-directories), refuse on any other read error. Refusing is safe, so this is false refusals only.
4. **[Approach] Info** — Relative `gitdir` contents (written by git 2.48+ with `worktree.useRelativePaths`) are resolved only by git that also has `-z`; git before 2.36 lists the trimmed content verbatim, so a newline is listed iff the content holds one and the check is exact for them. A newline in an ancestor shared by the repo and the work tree may be absent from the relative content; old git then lists the relative string without it, so nothing is misread. Sound; no action.
5. **[Approach] Info** — Removing one trailing newline is sound against git's `strbuf_rtrim` (all trailing whitespace): the listed path is a prefix of the content ending before that whitespace, so any newline in it survives the removal; extra trailing newlines only refuse falsely. Mirroring `rtrim` would remove those false refusals; optional.

### Summary

The revision does what the checkpoint asked and the `gitdir` half of the newline check is sound, including relative contents. The common-dir half, read literally, tests `--git-common-dir`'s output, which is `.git` from the main work tree and so misses the main case; it must test the resolved paths git itself lists. A small wording and test change before implementation.

### Recommended Actions

- [ ] Step 3: test the resolved common dir (realpath, and the unresolved absolute form for 2.23) taken from `git.run` with one trailing newline removed, not the stripped `--git-common-dir` output; add a test with the newline in the main work tree's own directory, run from there.
- [ ] Step 3: also test the physical path of the current work tree top (old git lists it for a `gitdir` not ending in `/.git`).
- [ ] Step 3: skip non-directory `worktrees/<id>` entries and a missing `gitdir` as git does; refuse only on other read errors (or record why every unreadable entry refuses).

## Checkpoint
**Status**: complete
**When**: 2026-12-12 01:00 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (second plan review found the main-work-tree case missed; second host revise in a row, so the next plan answer is the owner's unless the review approves)
**After**: plan
**Decision**: revise

Revise per the second plan review's findings 1 to 3:
- F1: test the paths old git lists for the main work tree, not the raw `--git-common-dir` output. Read it with `git.run` and remove only one trailing newline (`Git.out` strips all whitespace); test both `realpath(git.place / common)` (2.35) and the unresolved absolute form (2.23). Add a test with the newline in the main work tree's directory, run from that work tree.
- F2: also test the physical path of the work tree git runs in (`realpath(git.place)`), which 2.23 lists when a `gitdir` content does not end in `/.git`.
- F3: skip a `worktrees/<id>` that is not a directory and an entry with no `gitdir` file, as git does; refuse on any other read error.
Simplest correct form is fine: on old git, refuse when any of these candidate paths contains a newline.

## Plan Authored
**Status**: complete
**When**: 2026-12-12 01:00 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-39/plan.md` at `9d32899`

Second revision per the plan review's findings 1 to 3: the old-git newline check now tests the main work tree's resolved and unresolved paths (common dir read via `git.run`, one trailing newline removed), the physical path of the current work tree, and skips non-directory entries and entries with no `gitdir`, refusing on other read errors; added tests including a newline in the main work tree's own directory.

## Plan Review
**Status**: complete
**When**: 2026-12-12 01:02 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: ready

**Issue**: #39 — add-distro: a work-tree path containing a newline is misread
**Plan**: `.agent/work-plans/issue-39/plan.md` at `9d32899`
**Branch**: `feature/issue-39`

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | One PR: gitenv, update, add_distro, tests, CHANGELOG. |
| Issue alignment | Good | Closes the checkpoint's F1-F3. F1: common dir read via `git.run`, one trailing newline removed, both `realpath(git.place / common)` (2.35) and the unresolved `abspath(join(realpath(git.place), common))` (2.23) tested; test with the newline in the main work tree's own directory, run from there. F2: `realpath(git.place)` tested. F3: non-directory entries and entries with no `gitdir` skipped, other read errors refuse; tests for each. Serves: "Project has no goals document; falls under `docs/design.md#adding-a-distro` (move safeguards) and the work-tree checks of sync/switch." |
| File targeting | Good | Unchanged; all `work_trees` callers named. |
| Consequences | Good | Message change flows to `test_add_distro_flat.py:1441`; `GIT_MINIMUM` unchanged. |
| Principle alignment | Good | Fail closed; one newline scan over the paths old git lists, no second parser. |
| ADR compliance | Good | No ADRs in this repo. |
| ROS conventions | N/A | Not a ROS package. |

Coverage of git 2.23-2.35 `worktree list --porcelain`: the main path is the absolute (2.23) or real (later) common dir with `/.git` or `/.` stripped, a prefix of a tested candidate; a linked path is the rtrimmed `gitdir` content minus `/.git` (a prefix of the tested content), or `absolute_path(".")` (the tested work-tree top) when the content does not end in `/.git`; git skips unreadable or empty `gitdir` entries, which the plan skips or refuses (false refusals only). Other porcelain lines (`HEAD`, `branch`, `locked` C-quoted, `prunable` fixed text) cannot carry a raw newline. Covered, with the one narrow exception in finding 1.

### Findings

1. **[Approach] Low (take during implementation)** — Git 2.23's `strbuf_add_absolute_path` (used for the main path before git switched to the real path, and for `absolute_path(".")`) builds a relative path from `$PWD`, not `getcwd()`, when `$PWD` is set, differs from the cwd and names the same directory (same dev/inode). `git -C` does not reset `$PWD`, and `Git.env` passes the person's own. So with the person's shell in a symlinked path to the repo top whose name holds a newline, old git can list a path none of the candidates contains: a misread, though contrived. One-line fix: drop `PWD` from the environment of the old-git list and `--git-common-dir` calls (git then uses `getcwd()`, which the candidates match), or also test the `$PWD`-joined form when `$PWD` names git's cwd.
2. **[Approach] Suggestion** — `realpath(git.place)` stands for git's cwd after setup. It is the work-tree top for every current caller (`Git(top)`, `Git(here)` in the add-distro walk, update.py's repo places), but a repo with `core.worktree` makes git chdir elsewhere. Adding `git rev-parse --show-toplevel` (read via `git.run`, one trailing newline removed; physical) as a further candidate when it succeeds would make F2 independent of where `Git` is pointed. Only matters for a hand-made `gitdir` not ending in `/.git`; optional.
3. **[Tests] Suggestion** — The empty-`gitdir` entry (git skips it) is accepted by the plan's rule (no newline in empty content); a one-line test for it would pin that, matching the earlier review's note.

### Summary

The revision closes the second review's findings 1 to 3 as the checkpoint lists them, and the old-git newline check now covers every path git 2.23 to 2.35 lists, except the contrived `$PWD`-symlink case in finding 1, which a one-line environment change closes during implementation. Ready for implementation.

### Recommended Actions

- [ ] Implementation: clear `PWD` for the old-git `worktree list` and `--git-common-dir` calls (or test the `$PWD` form), finding 1.
- [ ] Optional: `--show-toplevel` as an extra candidate; empty-`gitdir` test.

## Checkpoint
**Status**: complete
**When**: 2026-12-12 01:37 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: plan
**Decision**: proceed

Owner: "Proceed (Recommended)", to "Go ahead to implementation with F1 to F3 passed on?" (asked because the host had answered revise twice in a row). Directions for the implement pass, from the third plan review: F1 remove `PWD` from the environment for the old-git `worktree list` and `--git-common-dir` calls; F2 also test `git rev-parse --show-toplevel` as a candidate path; F3 a test that an empty `gitdir` entry is accepted.

## Implementation
**Status**: complete
**When**: 2026-12-12 02:00 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Branch**: feature/issue-39 at `c3c62ce`

- `gitenv.py`: `GIT_WORKTREE_Z = (2, 36)`, `parse_git_version` (used by `require_git_version` too); comment notes `-z` is optional from 2.36.
- `update.py`: `git_version(git)` (asked once per `Git`, None = old); `work_trees_why` (with `work_trees` as its list half): git 2.36+ uses `worktree list --porcelain -z`; older or unknown git reads the plain list only after `_admin_paths_have_newline` finds no newline in the common dir (resolved and unresolved forms, one closing newline off), `realpath(git.place)`, `--show-toplevel` (F2), or any `worktrees/<id>/gitdir` (non-directory entries and missing `gitdir` skipped, other read errors refuse). The old-git list, `--git-common-dir` and `--show-toplevel` calls run without `PWD` (F1, via a new `Git.run(unset=...)`). `worktree_holding` and the url-change walk carry the reason.
- `add_distro.py`: both `work_trees` refusals carry the reason; the bare-repo and no-common-dir refusals keep their wording (no list is read there).
- Tests: new `tests/test_work_trees.py` (37 tests: version table and seam, `-z` present/absent, PWD unset, newline paths read whole on new git, every old-git candidate and skip/refuse case incl. empty `gitdir` accepted (F3), real repos with a newline in the main directory and in a linked work tree, forced old and new); `test_add_distro_flat.py` move test with a newline work tree at 2.35 and 2.36, two tests repointed to `work_trees_why`; `test_update_safety.py` allows `--version` as a read-only git call. CHANGELOG entry.
- Results: related suites 398 passed; full suite serially 2599 passed, 2 failed — only the two `test_cli.py` version tests that fail when the package is not installed. Pre-commit hooks pass.

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-12 02:18 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**Branch**: feature/issue-39 at `19a227e`
**Base**: main
**Depth**: Deep (reason: 200+ changed lines; 922 incl. plan files, ~530 in src/tests)
**Must-fix**: 1 | **Suggestions**: 4
**Round**: 1 | **Ship**: continue — round 1: 1 must-fix; first round always re-reviews after fixes

### Findings
- [x] (must-fix) `Git.run` decodes with `encoding=` (text mode), so subprocess turns `\r` and `\r\n` into `\n`: on 2.36+ a `-z` path with `\r` is read altered; on older git a path like `a\rworktree /evil` passes the byte-level `\n` scan and the list splits into a spurious `/evil` work tree (reproduced with real git, version forced to 2.35). Read the work-tree list and the path probes as bytes, decode with surrogateescape without newline translation, treat `\r` like `\n` in the old-git check, and add real-git `\r` tests (gemini + codex, confirmed) — `src/repos_manifest/update.py:157`
- [x] (suggestion) List-then-scan race can accept a misread, not only refuse falsely as the plan says: a newline work tree removed or moved between `worktree list` and the scan leaves the ambiguous output accepted. Scan before and after the list, or document the window (codex rated must-fix; gemini, Claude adversarial suggestion) — `src/repos_manifest/update.py:824`
- [x] (suggestion) Version notes in comments are off: the real-path main work tree came in 2.29 (not 2.35), and the $PWD use and the cwd fallback for a gitdir not ending in `/.git` apply only to 2.23-2.28 — `src/repos_manifest/update.py:861`, `:822`
- [x] (suggestion) New-git move test compares the unresolved `outside` path to git's output, which uses the real path; fails if the basetemp is under a symlink. Compare realpaths — `tests/test_add_distro_flat.py:1478`
- [x] (suggestion) A failed `git --version` (e.g. `-C` place missing) is cached as None on the `Git`, sending a new git down the old-git path for its life; fails closed, so only a needless refusal. Consider not caching a failure — `src/repos_manifest/update.py:793`

## Implementation
**Status**: complete
**When**: 2026-12-12 02:40 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-39 at `088d1bc`
**Addressed**: Local Review (Pre-Push) at `19a227e` (2026-12-12 02:18 -05:00)
**Commits**: 54034db, 1745e36, ff1282d, 094d10e, 088d1bc

### Actions
- [x] (must-fix) `\r` turned into `\n` by text-mode decoding: `Git.run(exact=True)` reads bytes and decodes UTF-8/surrogateescape with no newline translation; used for both work-tree lists and the `rev-parse` path probes; the old-git check refuses `\r` like `\n` (`_breaks_a_line`); real-git tests with `x\rworktree /evil` (new git reads it whole, old git refuses), a main work tree with `\r`, a gitdir with `\r`, and an exact run keeping `\r` (4 of them fail without the fix) — `src/repos_manifest/update.py:157`
- [x] (suggestion) list-then-scan race: old git's admin paths are read before and after the list (`_admin_paths` returns them, None when unreadable); refused when either read fails, has a newline or `\r`, or the two differ; tests for a work tree added, removed, moved, and a newline one removed during the list — `src/repos_manifest/update.py:833`
- [x] (suggestion) version notes corrected: main work tree at the real path from 2.29 (absolute before); `$PWD` use and the cwd fallback only in 2.23-2.28; the test comment too — `src/repos_manifest/update.py:833`, `:880`
- [x] (suggestion) new-git move test compares `os.path.realpath(outside)`; checked with a basetemp under a symlink — `tests/test_add_distro_flat.py:1478`
- [x] (suggestion) a failed or unparsed `git --version` is not cached; only a read version is kept (`version_asked` removed); tests for both — `src/repos_manifest/update.py:793`

### Checks
- `tests/test_work_trees.py tests/test_add_distro_flat.py tests/test_update_safety.py`: 259 passed
- Full suite, serial: 2 failed, 2612 passed in 984.43s (the two `test_cli.py` version tests, which fail when the package is not installed)

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-12 02:57 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**Branch**: feature/issue-39 at `f2bd0f4`
**Base**: main
**Depth**: Deep (reason: 200+ changed lines; 1125 incl. plan files; whole-branch classification at fix round)
**Must-fix**: 0 | **Suggestions**: 4
**Round**: 2 | **Ship**: recommended — no must-fix findings; remaining suggestions can be applied or tracked

Round 1's must-fix (`\r` turned into `\n` by text-mode decoding) and its four suggestions are fixed and confirmed. Static analysis (flake8, black with the project's config) is clean. Full suite run serially: 2612 passed, 2 failed (the two `test_cli.py` version tests that fail when the package is not installed). The Claude adversarial reviewer checked git's source from 2.23 to 2.36 and ran the branch against real git 2.25: every case either reads the list correctly or refuses it. Gemini and codex both rated the `..` collapse in the common dir a must-fix. It did not reproduce on real git 2.25: git real-paths a `.git` file and a `commondir` file, and `require_git` strips `GIT_DIR`. So it is downgraded to a defence-in-depth suggestion. Codex rated the add-then-undo race a must-fix. It is a suggestion here, because it needs another writer to change `.git/worktrees` twice within milliseconds. Dropped as noise or out of scope: the `isdir` check swallowing an OSError (git skips the same entry), the second scan running needlessly, `git init -b` in the tests (used across the repo), `\r\n` gitdir over-refusal (it refuses, so it fails safe), and text-mode `rev-parse` reads in `add_distro.py` that the diff does not touch.

### Findings
- [x] (suggestion) The before/after scans miss an add and its undo that both finish while git lists, so the docstring's "is not misread" claims too much; name the window instead (codex: must-fix; Claude adversarial: suggestion) — `src/repos_manifest/update.py:823`
- [x] (suggestion) Also test the raw `--git-common-dir` output, since `realpath` and `abspath` collapse `..`; git 2.23-2.28 keep it. Not reachable today (git real-paths `.git` and `commondir` files, and `GIT_DIR` is stripped), so this is defence in depth (gemini, codex) — `src/repos_manifest/update.py:892`
- [x] (suggestion) When the version cannot be read and git is 2.48 or later with `worktree.useRelativePaths`, git resolves a relative `gitdir` through a symlink, so a path it lists may not appear in the content tested. Unlikely, because `git --version` rarely fails while `worktree list` works (codex, gemini) — `src/repos_manifest/update.py:914`
- [x] (suggestion) When the admin paths cannot be read (`rev-parse` fails, or `worktrees/` is unreadable), the refusal still says the list "lists a work-tree path with a newline"; say that it cannot be checked (Claude adversarial) — `src/repos_manifest/update.py:842`

## Checkpoint
**Status**: complete
**When**: 2026-12-12 02:58 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (round 2 approved with four cheap suggestions; fix them before publish rather than carry them to the merge question)
**After**: publish
**Decision**: address

Address round 2's four suggestions: (1) the docstring at update.py:823 claims more than the before/after read ensures; state the remaining window (a newline work tree added and removed again while git lists) honestly. (2) update.py:892 also check the raw `--git-common-dir` output (one trailing newline removed) as a candidate path, defence in depth. (3) update.py:914, when the version is unknown, a relative `gitdir` content: resolve it against its entry directory and check the resolved path too. (4) update.py:842 the refusal when the admin paths cannot be read says the list cannot be checked, not that it holds a newline.

## Implementation
**Status**: complete
**When**: 2026-12-12 03:18 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-39 at `385e1a8`
**Addressed**: Local Review (Pre-Push) at `f2bd0f4` (2026-12-12 02:57 -05:00)
**Commits**: 76f4f7b, cdc2886, 3b3d3ce, 385e1a8

### Actions
- [x] (suggestion) docstring no longer claims a change while git lists is never misread; it names the window left (a newline work tree added and removed again, or moved and moved back, between the two reads) — `src/repos_manifest/update.py:823`
- [x] (suggestion) the common dir as git printed it (joined to the work tree, `..` kept) is a candidate too; test with `a\nb/../.git` (fails without the fix) — `src/repos_manifest/update.py:896`
- [x] (suggestion) a relative `gitdir` content is also resolved from its entry directory through any link (realpath) and tested; tests for a link to a newline directory (refused, fails without the fix) and to a plain one (read) — `src/repos_manifest/update.py:925`
- [x] (suggestion) when the paths cannot be read (before or after), the refusal says the list cannot be checked rather than that it holds a newline; the three unreadable-path tests assert the new text — `src/repos_manifest/update.py:844`

### Checks
- `tests/test_work_trees.py tests/test_add_distro_flat.py tests/test_update_safety.py`: 262 passed
- Full suite, serial: 2 failed, 2615 passed in 982.92s (the two `test_cli.py` version tests, which fail when the package is not installed)

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-12 03:22 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**Branch**: feature/issue-39 at `7916f2b`
**Base**: main
**Depth**: Deep (reason: round 3 convergence check per handoff; whole-branch tier Deep, 1198 changed lines)
**Must-fix**: 0 | **Suggestions**: 0
**Round**: 3 | **Ship**: recommended — no must-fix findings; all four round-2 suggestions fixed and confirmed

Scope: round 2's four suggestions and the fix diff since `ee9cf04` (76f4f7b, cdc2886, 3b3d3ce, 385e1a8). Cross-model: skipped (round-3 convergence check, per handoff). All four fixes confirmed: (1) the `work_trees_why` docstring now says a change is refused rather than misread and names the add-then-undo window; (2) the raw common dir (joined, `..` kept) is a candidate; (3) a relative `gitdir` is also resolved from its entry through links (the test's `../../../../lnk` lands at `tmp_path/lnk` as intended); (4) an unreadable before or after read now gets its own "cannot be checked" message, and the three unreadable tests assert it exactly. Mutation check: reverting fixes 2 and 3 makes their two new tests fail. Related suites: 262 passed. flake8 (project args) and black 23.12.1 (line length 100) clean on the changed files.

### Findings
- [ ] No issues found. LGTM.

## Checkpoint
**Status**: complete
**When**: 2026-12-12 03:22 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (round 3 approved with no findings)
**After**: publish
**Decision**: publish

Round 3 convergence check approved, no must-fix and no suggestions open.

## Integrated Review
**Status**: complete
**When**: 2026-12-12 03:23 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #41 at `7725f46`
**Sources**: 2 (Local Review (Pre-Push) @ `7916f2b` (covers `7725f46` via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

No reviews or conversation comments on the PR; no Copilot review requested. The round-3 pre-push review approved with no findings and covers the head through progress-only commits. CI at triage: package pass, pre-commit pending, tests skipped (this project's PR CI runs no tests; `ci_wait` is never).

### Findings
None open.

### False positives
None.

## Local Review
**Status**: complete
**When**: 2026-12-12 03:25 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**PR**: #41 at `7725f46`
**Depth**: Deep (reason: cold read, cross-model only: codex, per handoff)
**Must-fix**: 1 | **Suggestions**: 3

Codex ran (complete). Specialists 5a-5d skipped per the cold-read handoff; findings are Codex's, judged by the lead (two of Codex's three must-fix downgraded to suggestions: a documented, accepted residual race and a contrived unknown-version symlink case).

### Findings
- [x] (must-fix) A relative `worktrees/<id>/gitdir` holding a NUL byte makes `os.path.realpath()` raise `ValueError` (verified on Python 3.14), so a corrupt admin file crashes the caller instead of `_admin_paths` returning None (refusal); catch `ValueError` (or reject `\0`) there — `src/repos_manifest/update.py:931`
- [x] (suggestion) CHANGELOG says an old git's list "is read only when no path it could give has a newline", but the before/after scan leaves the documented window (a newline work tree added/moved and reverted between the scans); soften the claim or name the window — `CHANGELOG.md:7`
- [x] (suggestion) Unknown-version fallback resolves a relative gitdir with its `/.git` still attached, while git 2.48+ strips `/.git` before resolving; a symlinked work-tree dir whose `.git` points elsewhere hides a newline from the scan. Also append the realpath of the gitdir without `/.git` — `src/repos_manifest/update.py:931`
- [x] (suggestion) The bare-repo probe failure (`rev-parse --is-bare-repository` fails) still says "git cannot list its work trees", which names the wrong probe; the plan listed `:500` among the messages to carry a reason — `src/repos_manifest/add_distro.py:500`

## Implementation
**Status**: complete
**When**: 2026-12-12 03:55 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #41 at `4d0220a`
**Addressed**: Local Review at `7725f46` (2026-12-12 03:25 -05:00)
**Commits**: a5618ad, d502683, 1b66d08, 4d0220a

### Actions
- [x] (must-fix) A relative `gitdir` holding a NUL made `os.path.realpath` raise `ValueError`; `_admin_paths` now returns None (list refused), with a test — `src/repos_manifest/update.py:931`
- [x] (suggestion) A relative gitdir is also resolved with `/.git` stripped (as git 2.48+ does), with a test where the `.git` link hides a newline in the work tree's own path — `src/repos_manifest/update.py:931`
- [x] (suggestion) CHANGELOG says the paths are checked before and after the list and names the window left (added and removed, or moved and moved back, between the checks) — `CHANGELOG.md:7`
- [x] (suggestion) The bare-repo probe failure now says git cannot open it to tell whether it is bare (`git rev-parse --is-bare-repository` fails) — `src/repos_manifest/add_distro.py:500`

### Tests
- `tests/test_work_trees.py tests/test_add_distro_flat.py tests/test_update_safety.py`: 264 passed
- Full suite, serially: 2 failed, 2617 passed — the two `test_cli.py` version tests that fail when the package is not installed

## Local Review
**Status**: complete
**When**: 2026-12-12 04:02 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #41 at `81df2bd`
**Depth**: Deep (reason: 200+ changed lines, 1317+/33- over 9 files; whole-diff classification at PR-mode round 2, so a full dispatch: no round-3 handoff words)
**Must-fix**: 0 | **Suggestions**: 3

Specialists: static (flake8 E/W/F clean; black not installed locally, CI pre-commit passes), governance (no concerns), plan drift (none; one-line test_update_safety.py change outside the plan's list), Claude adversarial (1 suggestion), cross-model gemini and codex (both complete). The four fixes from the cold read hold. Related suites: 264 passed. Codex's must-fix on the trailing whitespace was verified with host git 2.53 and kept as a suggestion: it needs an unreadable git version plus a hand-edited `gitdir`. Its must-fix on reading a FIFO or huge `gitdir` was dropped, because git reads the same file in `worktree list`. Also dropped: the old-git integration-test request (`git init -b` is used across the suite) and Gemini's FakeGit `exact` gap.

### Findings
- [ ] (suggestion) The unknown-version fallback does not trim trailing whitespace from a relative `gitdir` the way git does (`strbuf_rtrim`) before resolving it. A `gitdir` of `../../../../link \n`, where `link` points to a work tree whose name holds a newline, gets through, and the list is misread (verified; Codex and Gemini both found it). Resolve `gitdir.rstrip()` too, before taking off `/.git`. — `src/repos_manifest/update.py:933`
- [ ] (suggestion) The `--git-common-dir` failure still says "git cannot list its work trees", which names the wrong probe; word it like the bare-repo message above it. — `src/repos_manifest/add_distro.py:508`
- [ ] (suggestion) The fallback runs `git worktree list` even when the first scan has already refused (`before` is None or holds a newline). If git then fails, that failure's generic reason replaces the actionable one; check `before` first. — `src/repos_manifest/update.py:838`

## Integrated Review
**Status**: complete
**When**: 2026-12-12 04:03 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #41 at `81df2bd`
**Sources**: 2 (Local Review @ `81df2bd`, CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

### Findings
- [x] (suggestion, Local Review @ `81df2bd`) The unknown-version fallback resolves a relative `gitdir` without trimming trailing whitespace the way git does (`strbuf_rtrim`), so a `gitdir` such as `../../../../link \n` whose target names a newline work tree gets through and the list is misread. Resolve `gitdir.rstrip()` as a further candidate (also with `/.git` taken off), and add a test. — `src/repos_manifest/update.py:933`
- [x] (suggestion, Local Review @ `81df2bd`) The `--git-common-dir` failure still says "git cannot list its work trees", naming the wrong probe; word it like the bare-repo message above it (name `git rev-parse --git-common-dir` failing). — `src/repos_manifest/add_distro.py:508`
- [x] (suggestion, Local Review @ `81df2bd`) The fallback runs `git worktree list` before checking whether the first `_admin_paths` read already refused (`before` is None or holds a newline); a git failure then replaces the actionable reason with the generic "`git worktree list` fails". Check `before` before running the list. — `src/repos_manifest/update.py:838`

### False positives

## Checkpoint
**Status**: complete
**When**: 2026-12-12 04:03 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (three small suggestions, one a reproduced misread; fix rather than ask to merge past them)
**After**: findings
**Decision**: address

Fix the three open suggestions of the newest Integrated Review: update.py:933 trim trailing whitespace from a relative gitdir as git does before resolving (with and without /.git), with a test; add_distro.py:508 word the --git-common-dir failure message like the bare-repo one; update.py:838 check the first path read before running git worktree list.

## Implementation
**Status**: complete
**When**: 2026-12-12 04:25 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #41 at `b6f5bf1`
**Addressed**: Integrated Review at `81df2bd` (2026-12-12 04:03 -05:00)
**Commits**: b3f8461, fb38642, b6f5bf1

### Actions
- [x] A relative `gitdir` is also resolved with git's trailing whitespace (space, tab, `\n`, `\r`, as git's `isspace` counts it) trimmed off, with and without `/.git`; parametrized test `test_old_git_trims_a_relative_gitdir_as_git_does` (the `lnk \t` case fails without the fix) — `src/repos_manifest/update.py:933`
- [x] The `--git-common-dir` failure now reads "git cannot find its common git directory (`git rev-parse --git-common-dir` fails), so its work trees cannot be checked, ..."; its test is updated — `src/repos_manifest/add_distro.py:508`
- [x] The first `_admin_paths` read is checked (unreadable, or a newline) before `git worktree list` runs, so a failing list no longer replaces that reason; two new tests, and `test_a_failed_list_says_so` now gives the old git readable paths — `src/repos_manifest/update.py:838`

### Tests
- Related: `tests/test_work_trees.py tests/test_add_distro_flat.py tests/test_update_safety.py`: 268 passed in 136.29s
- Full, serial: 2 failed, 2621 passed in 979.74s; the 2 are the known `test_cli.py` version tests (package not installed)

## Local Review
**Status**: complete
**When**: 2026-12-12 04:28 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #41 at `fe88cc4`
**Depth**: Deep (reason: round 3 convergence check per handoff)
**Must-fix**: 0 | **Suggestions**: 0

Scope: the three suggestions of the round-2 Local Review @ `81df2bd` and their fixes b3f8461, fb38642, b6f5bf1. Cross-model: skipped (round-3 convergence check, per handoff). Static: flake8 E/W/F clean on the changed files. All three fixes hold: the relative `gitdir` is also resolved with git's `isspace` set (space, tab, `\n`, `\r`) trimmed, with and without `/.git`, and an all-whitespace value resolves to the entry without raising; the `--git-common-dir` failure names its probe, test updated; the first `_admin_paths` read is checked before `git worktree list` runs, and the later checks (`after` unreadable, `after != before`) keep the old refusals, since a newline in `after` equal to `before` was already refused. Related suites: 268 passed.

### Findings
- [ ] No issues found. LGTM.

## Integrated Review
**Status**: complete
**When**: 2026-12-12 04:29 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #41 at `fe88cc4`
**Sources**: 2 (Local Review @ `fe88cc4`, CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

No pull-request reviews or conversation comments (no Copilot review requested). The round-3 Local Review @ `fe88cc4` is approved with no findings; the three suggestions of the stale Local Review @ `81df2bd` were closed by the Integrated Review there and fixed in b3f8461, fb38642, b6f5bf1, which the round-3 review verified. CI on `fe88cc4`: pre-commit and package pass; the tests job is skipped (PR CI runs no tests; `ci_wait` is never).

### Findings

### False positives

## Checkpoint
**Status**: complete
**When**: 2026-12-12 13:21 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: merge
**Decision**: merge

Owner: "Merge (Recommended)" to "Merge PR 41, which closes issue 39?"
