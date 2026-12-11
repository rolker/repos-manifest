---
issue: 36
---

# Issue #36 — Follow-ups from PR 35 (add-distro move safeguards): outside work tree in build output, unsearchable dirs, chown advice, signal guard

## Issue Review
**Status**: complete
**When**: 2026-12-10 12:00 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)

**Issue**: #36

### Scope Assessment

**Well-scoped?** Yes, with a Watch: six independent small fixes, all in `src/repos_manifest/add_distro.py` (plus one wording line in `docs/design.md`). One PR is workable; the first (refuse an outside linked work tree) is the only one with a design choice.
**Right repo?** Yes: every item is in this repository's `add-distro`.
**Serves**: none stated; the roadmap line "The defects kept from the triage of deferred suggestions are fixed (#6)" and `docs/design.md#adding-a-distro` / `#refusals` are the nearest fit. This repo keeps no goals file.
**Design picture?** Changes `docs/design.md` Adding a distro / Refusals: the refusal for an outside linked work tree, the unsearchable-directory refusal, the two-step chown advice, and the "not a layer" wording (line 347) all describe behaviour the design states.
**Dependencies**: none identified. Issue #1 runs in parallel and may touch `add_distro.py` (manifest read paths); expect only merge-level overlap.

Checked against main (777c5f3): all six cited spots exist as described (`add_distro.py` 410-419 skips OUTPUT_DIRS in the work-tree walk; 745 uses `os.path.isdir`; 633-635 gives a lone chown line; 1142 sets `run.moving` outside `signals_held()`; 1229 chdir precedes `require_tools()`).

### Principle Alignment

| Principle | Status | Notes |
|---|---|---|
| Keep one current design | Action needed | Update `docs/design.md` (Adding a distro, Refusals, line ~347) in the same PR as each behaviour change, and CHANGELOG. |
| Tests with behaviour | Watch | Each fix needs a regression test, notably the signal-guard ordering and the relative-PATH tool lookup. |
| Only what's needed | Watch | Item 3's "collapse chown lines per package" is optional; keep it small or drop it. |

### ADR Applicability

| ADR | Triggered | Notes |
|---|---|---|
| ADR-0017 design document is the current picture | Yes | See the design row. |
| Others | No | None apply. |

### Consequences

- Design doc and CHANGELOG updates as above.

### Recommendations

- Item 1: keep the skip of removed output, but refuse when a linked work tree of a repo in it lies outside the removed output (the issue's option); refusing is safer than losing commits.
- Item 2: refuse (not just warn) for an unsearchable top-level directory, since the move would otherwise leave a layer behind silently.
- Item 4: move `run.moving = move.adding` inside `signals_held()`.
- Item 6: resolve tools (`require_tools()`) before `os.chdir(system)`; this is simpler than skipping relative PATH entries.
- Item 3 and 5: name `chmod u+rwx` and `sudo chown` together; add "or, if it is not a layer of this system, move it out of the way" to the message and `docs/design.md`.

### Actions
- [ ] Update `docs/design.md` (Adding a distro, Refusals, line ~347) in the same PR as each behaviour change, and CHANGELOG.
- [ ] Item 1: keep the skip of removed output, but refuse when a linked work tree of a repo in it lies outside the removed output (the issue's option); refusing is safer than losing commits.
- [ ] Item 2: refuse (not just warn) for an unsearchable top-level directory, since the move would otherwise leave a layer behind silently.
- [ ] Item 4: move `run.moving = move.adding` inside `signals_held()`.
- [ ] Item 6: resolve tools (`require_tools()`) before `os.chdir(system)`; this is simpler than skipping relative PATH entries.
- [ ] Item 3 and 5: name `chmod u+rwx` and `sudo chown` together; add "or, if it is not a layer of this system, move it out of the way" to the message and `docs/design.md`.

## Checkpoint
**Status**: complete
**When**: 2026-12-10 19:14 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (the one Action, docs/design.md and CHANGELOG updated in the same PR, changes no scope)
**After**: issue-actions
**Decision**: proceed

The review's Action asks that docs/design.md and CHANGELOG.md be updated in the same pull request as each behaviour change; that goes into the plan. No scope change.

## Plan Authored
**Status**: complete
**When**: 2026-12-10 19:15 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-36/plan.md` at `6d6711f`

Six fixes in add_distro.py (refuse outside linked work tree and unsearchable dirs, two-step chown/chmod advice, run.moving inside signals_held, require_tools before chdir, not-a-layer wording), one test each, design.md and CHANGELOG in the same PR. No open questions for the owner.
