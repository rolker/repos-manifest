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

## Plan Review
**Status**: complete
**When**: 2026-12-10 19:16 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: needs-work

**Issue**: #36 — Follow-ups from PR 35 (add-distro move safeguards): outside work tree in build output, unsearchable dirs, chown advice, signal guard
**Plan**: `.agent/work-plans/issue-36/plan.md` at `6d6711f`
**Branch**: `feature/issue-36`

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | Four files, one module; single PR. |
| Issue alignment | Needs work | All six items and the issue review's choices (refuse, not warn) are covered. Serves: "None stated (this repo keeps no goals file); `docs/design.md#adding-a-distro` and `docs/design.md#refusals`; the roadmap line on defects kept from deferred suggestions (#6)." Item 6's approach does not fully fix the defect (finding 3). |
| File targeting | Needs work | Right files, but two existing tests that assert the old behaviour are not named (findings 1, 2). |
| Consequences | Good | design.md, CHANGELOG, and the merge overlap with #1 are listed. |
| Principle alignment | Needs work | Test what breaks: item 6's planned test checks call order, not that a cwd-relative `git` is not used (finding 3). |
| ADR compliance | Good | ADR-0017: design.md updated in the same PR. No other ADR triggered. |
| ROS conventions | N/A | Not ROS code. |

### Findings

1. **[File targeting / Issue alignment]** Item 1 breaks `test_a_repo_in_output_the_move_removes_is_not_checked` (`tests/test_add_distro_flat.py`:1082). That test adds a linked work tree at `tmp_path/fetched-wt`, outside the system, and asserts the move succeeds: the exact case item 1 now refuses. The plan should say to split it: the remote-URL half stays allowed, the outside-work-tree half becomes the new refusal test. Also, item 1's parenthetical contradicts itself ("the dir that moves is not a safe place either: a tree under another moving entry is fine"). A linked work tree under a layer that moves still loses its repo when `build/` is removed, so the rule should be: refuse any linked work tree not below the removed output dir itself. State that rule, and test a tree under a moving layer (refused) as well as one inside the same removed output (allowed).
2. **[File targeting / Issue alignment]** Item 2 reverses `test_an_unsearchable_directory_at_the_root_does_not_stop_the_move` (l.1144). PR 35 deliberately let "a directory of someone else's at the root" through. The plan must name this test as replaced, not just add a new one, and the design/CHANGELOG text should state the reversal. The new message should use `_owned_by_another` advice (sudo chown) when the directory belongs to another user, since `chmod u+rwx` cannot help there; "move it out of the way" may also need sudo. `unrecorded_layers` returns names that feed the "recorded nowhere / run sync" message, so the unsearchable case needs its own return path and message. The plan should say how.
3. **[Issue alignment / Principle alignment]** Item 6: hoisting `require_tools()` before `os.chdir` fixes `beside_python()` (vcs is already absolute through `find_program`). It does not fix git. `require_git` uses `shutil.which("git")` only for its check; later git runs invoke the bare name `"git"` (`update.py`:148, `fetch.py`:261, `sync.py`:193), which `subprocess` resolves against PATH after the chdir. So a relative PATH entry still picks a `git` relative to the system directory. Either make `require_git` use `find_program("git")` (skipping relative entries, the issue's alternative), or sanitize the PATH in the env returned for every git run, or say why that remainder is acceptable. The test should check that the git used is not the cwd-relative one, not only that `require_tools` ran before `os.chdir`. Hoisting also makes a missing tool refuse before `resume_move`, which needs no tools; note it or keep resume first.
4. **[Scope]** Minor: item 3's optional chown-line collapse is left to the implementer. Fine as stated; drop it if it touches more than `_permission_problem`'s callers.

### Summary

The plan covers all six items with the agreed refuse-not-warn choices, docs and tests. Before implementation it must name the two existing tests it reverses, fix item 1's contradictory "outside" rule, and make item 6 actually stop a cwd-relative `git` from being run, not only move the check.

### Recommended Actions

- [ ] Item 1: define "outside" as not below the removed output dir (a tree under a moving layer is refused); split `test_a_repo_in_output_the_move_removes_is_not_checked`.
- [ ] Item 2: replace `test_an_unsearchable_directory_at_the_root_does_not_stop_the_move`; give the unsearchable case its own return/message using `_owned_by_another` advice; state the reversal in design.md/CHANGELOG.
- [ ] Item 6: make git resolution skip relative PATH entries (e.g. `find_program("git")`, or a sanitized PATH in the run env), and test the behaviour, not the call order; decide whether `resume_move` stays ahead of the tool check.

## Checkpoint
**Status**: complete
**When**: 2026-12-10 19:58 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (the plan review found three gaps in the plan; first host revise)
**After**: plan
**Decision**: revise

Revise the plan for the three findings of the Plan Review at 524929b: item 1 splits test_a_repo_in_output_the_move_removes_is_not_checked and refuses any linked work tree not below the removed output itself; item 2 names test_an_unsearchable_directory_at_the_root_does_not_stop_the_move as replaced, states the reversal of PR 35's choice in design.md and CHANGELOG, gives the sudo chown advice for another user's directory, and has its own return value and message; item 6 makes git itself resolve without relative PATH entries (find_program or a cleaned PATH), tests which git runs, and keeps resume_move free of the tool check. Item 2's refuse-not-warn stays (issue review and issue-actions checkpoint), listed for the owner's veto.

## Plan Authored
**Status**: complete
**When**: 2026-12-10 20:10 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-36/plan.md` at `57a8404`

Revised for the plan review at 524929b: item 1 refuses any linked work tree not below the removed output and splits the old test; item 2 replaces the let-through test, has its own return/message with sudo chown advice, reversal documented; item 6 also resolves git through find_program with a shared helper, tests which git runs, and keeps resume_move tool-free.

## Plan Review
**Status**: complete
**When**: 2026-12-10 20:00 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: ready

**Issue**: #36 — Follow-ups from PR 35 (add-distro move safeguards): outside work tree in build output, unsearchable dirs, chown advice, signal guard
**Plan**: `.agent/work-plans/issue-36/plan.md` at `57a8404`
**Branch**: `feature/issue-36`

Second review, after the revision for the Plan Review at 524929b. All three findings are resolved:
- Finding 1: item 1 now states the rule (refuse any linked work tree not below the removed output dir itself, a tree under a moving layer included) and item 7 splits `test_a_repo_in_output_the_move_removes_is_not_checked`, with a refused tree under a moving layer and an allowed one inside the same removed output.
- Finding 2: item 2 has its own return path (`unsearchable`) and message, `_owned_by_another` advice for another user's dir, names `test_an_unsearchable_directory_at_the_root_does_not_stop_the_move` as replaced, and states the reversal of PR 35 in design.md and CHANGELOG; refuse-not-warn is listed for the owner's veto.
- Finding 3: item 6(b) resolves git through `find_program("git")` and has the bare-`git` call sites (`update.py`:148, `fetch.py`:261, `sync.py`:193, all confirmed) run the resolved path through one shared helper; the test checks which git runs, not call order; `resume_move` stays ahead of the tool check.

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | Six files, one PR. The fetch.py change overlaps issue 1's `open_repo` work; small merge, noted. |
| Issue alignment | Good | All six items covered with the issue review's choices. Serves: "None stated (this repo keeps no goals file); `docs/design.md#adding-a-distro` and `docs/design.md#refusals`; the roadmap line on defects kept from deferred suggestions (#6)." |
| File targeting | Good | update.py, fetch.py, sync.py added for item 6; both reversed tests named. |
| Consequences | Good | design.md, CHANGELOG, merge overlap with issue 1 (now add_distro.py and fetch.py). |
| Principle alignment | Good | Test per item, behavioural for item 6; design and CHANGELOG in the same PR; reversal stated. |
| ADR compliance | Good | ADR-0017 only. |
| ROS conventions | N/A | Not ROS code. |

### Findings

1. **[Principle alignment]** Minor, non-blocking: `vcs` (vcstool) runs `git` by bare name itself, with the PATH of the env it is given, so a relative PATH entry can still pick a cwd-relative git inside `vcs import` (pre-existing, not caused by the chdir). Dropping empty and relative entries from PATH in the env `require_git` returns would cover vcs's git, the three bare call sites and `subprocess`'s own lookup in one place, possibly simpler than threading a resolved path through three modules. Implementer's choice; if the find_program route is kept, record the vcs remainder in the plan.
2. **[Consistency]** Minor text fixes in the plan: Prior Art still says `find_program` was "rejected: hoisting the lookup is simpler", but item 6(b) now uses it; the Files table lists design.md for items "1, 2, 3, 5" while item 8 says 1, 2, 3, 5, 6; the Consequences row for issue 1's overlap names only `add_distro.py`, not `fetch.py`.
3. **[Scope]** Minor: item 1 now walks `build/`, `install/`, `log/` for `.git`; keep that walk from descending into a found repo and from following symlinks, so a large install tree does not slow every move.

### Summary

The revision resolves all three findings of the first review. The rest are small and do not block: the vcs-internal git remainder, three stale lines in the plan, and walk cost. Ready for implementation.

### Recommended Actions

- [ ] Item 6: choose find_program threading or a PATH cleaned in the returned env; if the former, record that vcs's own git lookup stays as it is.
- [ ] Fix the stale Prior Art line, the Files-table item list and the issue-1 overlap row while implementing.
- [ ] Item 1: keep the output-dir walk cheap (no descent into found repos, no symlink following).

## Checkpoint
**Status**: complete
**When**: 2026-12-10 20:00 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (second plan review ready; its three findings are directions for the implement pass)
**After**: plan
**Decision**: proceed

Directions for the implement pass, from the Plan Review at c297d09:
- Item 6: also remove empty and relative entries from PATH in the environment the run uses, so `vcs import` (which calls git by bare name) is covered as well as the three call sites.
- Item 1: the search of build/, install/ and log/ does not descend into a repo it has found and does not follow symlinks.
- Fix the stale plan lines: Prior Art's "rejected" note on find_program, the design-doc row to include item 6, and the overlap row to name fetch.py.

## Implementation
**Status**: complete
**When**: 2026-12-10 20:22 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Branch**: feature/issue-36 at `d879f82`

- Item 1: `output_repo_problems` walks each removed build/, install/, log/ (no link followed, no descent into a found repo) and refuses a repo whose linked work tree is outside that directory.
- Item 2: `unrecorded_layers` returns unsearchable top-level dirs separately; refused with chmod / sudo chown / move-out-of-the-way advice (reverses PR 35's let-through; listed for owner veto).
- Item 3: other-owner advice is `sudo chown -R "$USER" <dir>`, then `chmod u+rwx <dir>` if still refused. Chown-line collapse dropped (not small).
- Item 4: `resume_move` sets `run.moving` inside `signals_held()`.
- Item 5: "not a layer" wording added to the recorded-nowhere message; design matches.
- Item 6: `require_git` uses `find_program`; its env's PATH drops empty and relative entries (`gitenv.absolute_path`, shared with `find_program`), covering the bare-`git` call sites in update.py, fetch.py, sync.py and `vcs import` with no change to those files. Tools checked before the manifest read are now found before `os.chdir(system)`; a resume finishes without tools.
- Tests: split/replaced the two PR 35 tests, added a test per item, including which git runs for a relative/empty PATH entry and a resume with no tools on PATH.
- docs/design.md, CHANGELOG.md updated; plan's stale Prior Art, Files and overlap lines fixed, item 6 "as built" recorded.

Suites (PYTHONPATH=src python3 -m pytest):
- tests/test_add_distro_flat.py tests/test_vcs_lookup.py: 106 passed
- tests (full): 2296 passed, 2 failed: test_cli.py version tests, which fail the same on HEAD without an installed package (environment, not this change)

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-10 20:28 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**Branch**: feature/issue-36 at `1f5405b`
**Base**: main
**Depth**: Standard (reason: ~430 changed lines in 5 code/doc files, move-safety refusals and PATH handling)
**Must-fix**: 2 | **Suggestions**: 6
**Round**: 1 | **Ship**: continue — round 1: 2 must-fix; first round always re-reviews after fixes

Cross-model: gemini complete, codex complete. Static: black and flake8 (project config) clean. tests/test_add_distro_flat.py: 92 passed (adversarial pass).

### Findings
- [x] (must-fix) output_repo_problems falsely refuses when the `.git` found in a removed output is a linked work tree of a repo stored elsewhere (its outside siblings reported as losing their repo; reproduced); check that the realpath of `--git-common-dir` is inside the removed dir, and treat trees in any removed output (not only `[removed]`) as inside — Gemini, Codex, Claude — `src/repos_manifest/add_distro.py:455-462`
- [x] (must-fix) CHANGELOG Unreleased contradicts itself: PR 35's bullet says a repo in a removed output "no longer refuses the move for its linked work trees", the new bullet says one with an outside work tree refuses; narrow the old bullet — `CHANGELOG.md:21`
- [x] (suggestion) A `.git` symlink in a removed output is followed by `Git(top)` despite "follows no link" (broken one gives a false "cannot list" refusal); skip or report a linked `.git` — `src/repos_manifest/add_distro.py:452`
- [x] (suggestion) A bare repo directly in a removed output (e.g. `build/cache.git`) hosting an outside work tree is not detected, since only `.git` entries are looked for — `src/repos_manifest/add_distro.py:452`
- [x] (suggestion) The output walk crosses mount points and other filesystems that output_device_problems already refuses (a slow mount stalls the refusal); reuse its boundaries — `src/repos_manifest/add_distro.py:451`
- [x] (suggestion) require_git's probes (`rev-parse --local-env-vars`, version check) run with the unfiltered PATH, so "every git ... is given a PATH without relative entries" is overstated; pass the filtered PATH to the probes too — `src/repos_manifest/gitenv.py:88-98`
- [x] (suggestion) The signals_held() around `run.moving = move.adding` in resume_move does not change behaviour (a single assignment); a signal during the marker re-read/checks still says "nothing was changed" without finish advice, and the test only counts held blocks; either set run.moving earlier or narrow the CHANGELOG line — `src/repos_manifest/add_distro.py:1221`, `CHANGELOG.md:38`
- [x] (suggestion) CHANGELOG says git and vcs are found before the chdir, which holds only for a flat system or a git-form manifest (design.md says so); scope the bullet — `CHANGELOG.md:39`

## Implementation
**Status**: partial
**When**: 2026-12-10 21:20 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-36 at `2629ea1`
**Addressed**: Local Review (Pre-Push) at `1f5405b` (2026-12-10 20:28 -05:00)
**Commits**: 2a4a7f9, 503c74e, c4e4d4f, a2eb7da, 562cd6d, 2629ea1

Partial because the full suite could not be judged: the disk holding /tmp filled during the run
(ENOSPC), and no command could run after it, so this entry was written by hand and is not
committed. Every fix below is committed with every hook.

### Actions
- [x] (must-fix) A repo in a removed output is judged by its `--git-common-dir`: one stored elsewhere (a linked work tree there) is not checked, and a work tree in any removed output counts as inside; a main work tree outside (separate git dir) is caught too — `src/repos_manifest/add_distro.py` `output_repo_problems` (2a4a7f9)
- [x] (must-fix) CHANGELOG: PR 35's bullet narrowed to remotes and work trees that go with the repo; the new bullet says "outside every one the move removes"; design.md states the common-dir rule — `CHANGELOG.md:20`, `docs/design.md` (503c74e)
- [x] (suggestion) A `.git` that is a link is skipped — `src/repos_manifest/add_distro.py` (c4e4d4f)
- [x] (suggestion) A bare repo (HEAD, objects/, refs/, confirmed by `rev-parse --is-bare-repository`) is found — `src/repos_manifest/add_distro.py` `_looks_bare` (c4e4d4f)
- [x] (suggestion) The walk stops at a mount point and at another filesystem than the system directory, as `output_device_problems` refuses — `src/repos_manifest/add_distro.py` (c4e4d4f)
- [x] (suggestion) require_git's two git runs get the filtered PATH (`gitenv.probe_env`) — `src/repos_manifest/gitenv.py` (a2eb7da)
- [x] (suggestion) `run.moving` is set in `_add_distro` as soon as the stopped marker is read (cleared if the resume finds it gone); the held block is dropped; the test stops during the lock wait and the marker re-read; CHANGELOG line reworded — `src/repos_manifest/add_distro.py`, `CHANGELOG.md` (562cd6d)
- [x] (suggestion) CHANGELOG tools bullet scoped: a stopped move's finish finds the tools after the chdir — `CHANGELOG.md` (2629ea1)

Suites (PYTHONPATH=src python3 -m pytest; pytest-xdist is not installed):
- tests/test_add_distro_flat.py: 100 passed
- tests/test_vcs_lookup.py: 14 passed
- tests (full, serial): 4 failed, 1462 passed, 840 errors in 548 s; the disk holding /tmp filled during the run (ENOSPC), so the errors and failures could not be read or told apart from this change; rerun once space is free

## Checkpoint
**Status**: complete
**When**: 2026-12-10 20:45 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (first host retry for address-findings; the phase's work is done and only its full-suite run failed, on a full /tmp)
**After**: phase-failed
**Decision**: retry
**Phase**: address-findings

All 8 findings were fixed in 2a4a7f9..2629ea1. The entry is partial because /tmp (a 31 GB tmpfs) filled during the serial full-suite run, which ran at the same time as issue 1's review, so the suite result (4 failed, 1462 passed, 840 errors) is not trustworthy. The space is free again (29 GB available). Retry: run the full suite again with pytest's temp directory on the disk, not /tmp, and write a complete entry.

## Implementation
**Status**: complete
**When**: 2026-12-10 21:02 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-36 at `e344530`
**Addressed**: Local Review (Pre-Push) at `1f5405b` (2026-12-10 20:28 -05:00)
**Commits**: 2a4a7f9, 503c74e, c4e4d4f, a2eb7da, 562cd6d, 2629ea1

Retry of the partial pass above: no new fixes. The fixes, their commits and the review's
ticked boxes were checked in place; this pass reran the suites, with pytest's temp
directory on the disk (`--basetemp="$HOME/.cache/repos-manifest-pytest-36"`, removed after).

### Actions
- [x] (must-fix) A repo in a removed output is judged by its `--git-common-dir`; a work tree in any removed output counts as inside — `src/repos_manifest/add_distro.py` `output_repo_problems` (2a4a7f9)
- [x] (must-fix) CHANGELOG: PR 35's bullet narrowed; design.md states the common-dir rule — `CHANGELOG.md`, `docs/design.md` (503c74e)
- [x] (suggestion) A `.git` that is a link is skipped — `src/repos_manifest/add_distro.py` (c4e4d4f)
- [x] (suggestion) A bare repo in a removed output is found — `src/repos_manifest/add_distro.py` `_looks_bare` (c4e4d4f)
- [x] (suggestion) The walk stops at a mount point and another filesystem — `src/repos_manifest/add_distro.py` (c4e4d4f)
- [x] (suggestion) require_git's own git runs get the filtered PATH — `src/repos_manifest/gitenv.py` (a2eb7da)
- [x] (suggestion) `run.moving` is set once the stopped marker is read; CHANGELOG line reworded — `src/repos_manifest/add_distro.py`, `CHANGELOG.md` (562cd6d)
- [x] (suggestion) CHANGELOG tools bullet scoped to a fresh move — `CHANGELOG.md` (2629ea1)

Suites (PYTHONPATH=src python3 -m pytest; serial, pytest-xdist not installed):
- tests/test_add_distro_flat.py tests/test_vcs_lookup.py: 114 passed in 102.59s
- tests (full, serial): 2 failed, 2304 passed in 854.87s; the 2 failures are only the test_cli.py version tests (`test_version_prints_the_installed_version_alone`, `test_an_uninstalled_source_tree_has_a_placeholder_version`), PackageNotFoundError because the package is not installed (environment, not this change)

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-10 21:08 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**Branch**: feature/issue-36 at `95f0257`
**Base**: main
**Depth**: Standard (reason: ~640 changed lines in 5 code/doc files; move-safety refusals and PATH handling; fix round classified on the whole diff)
**Must-fix**: 3 | **Suggestions**: 8
**Round**: 2 | **Ship**: continue — round 2: 3 must-fix is high (up from 2); all three are mechanical

Cross-model: gemini complete, codex complete. Static: black (line-length 100) and flake8 (project args) clean. tests/test_add_distro_flat.py: 100 passed (adversarial pass). Plan drift: the plan still says a work tree counts as inside only in the repo's own output; round 1 widened it to every removed output (decided), so update the plan text. Item 2 (refusing an unsearchable top-level directory) is on the owner's veto list and was not re-judged.

### Findings
- [x] (must-fix) A bare repo that git will not open (`safe.bareRepository=explicit`, dubious ownership) gets None from `--is-bare-repository` and is walked into as a plain directory; no refusal, so an outside work tree loses its repo (reproduced). Once `_looks_bare` matches, treat any answer but "false" as a repo, None as "cannot list" — Claude — `src/repos_manifest/add_distro.py:478`
- [x] (must-fix) `work_trees()` runs, and its failure refuses, before the common-dir filter; a `.git` file in an output whose repo is stored elsewhere and cannot be listed, or whose `gitdir:` points nowhere, refuses with "git cannot list its work trees" (reproduced), against design.md's "is not checked". Resolve the common dir (for a `.git` file, read `gitdir:` and skip a target outside every removed dir or missing) and filter by removed dirs and `seen` before listing — Codex, Gemini, Claude — `src/repos_manifest/add_distro.py:481-491`
- [x] (must-fix) design.md still says a finish of a stopped move notes it began "in a held block too"; round 1 dropped that block and sets `run.moving` unheld in `_add_distro`. Reword the design, or hold signals around the marker read and the `run.moving` set/clear — Codex, Gemini — `docs/design.md:420`, `src/repos_manifest/add_distro.py:1362`
- [x] (suggestion) A non-bare git dir in an output (`--separate-git-dir`, `core.worktree`) answers "false" and is walked into unchecked; git records no checkout for it, so its outside work tree is lost unseen. Refuse such a git dir, or state the limit in design.md and the CHANGELOG — Codex, Gemini — `src/repos_manifest/add_distro.py:476`
- [x] (suggestion) `dirs[:] = []` runs before the `.git` link check, so a `.git` link (a stray `build/.git` included) hides every repo below it; nested repos below a found repo are not checked either. Clear `dirs` only for a real `.git` — Codex, Gemini, Claude — `src/repos_manifest/add_distro.py:473-475`
- [x] (suggestion) The refusal names the first `top` visited (unsorted walk; with `seen` that may be a linked work tree, not the repo) and its output dir, and advises `git worktree remove` for a main work tree (index 0), which git refuses; name the common dir and give a fitting step — Gemini — `src/repos_manifest/add_distro.py:487-497`
- [x] (suggestion) A prunable linked work tree (directory gone) refuses as "would lose its repo"; skip it or name `git worktree prune` — Claude — `src/repos_manifest/add_distro.py:488`
- [x] (suggestion) CHANGELOG says every `git` and `vcs` run gets a PATH without relative entries, but `require_tools` runs `vcs --version` with the inherited PATH (a `#!/usr/bin/env python3` vcs looks there); pass `probe_env()` or narrow the line — Claude — `src/repos_manifest/sync.py:111`, `CHANGELOG.md:45`
- [x] (suggestion) `require_git` now uses `find_program`, which finds nothing with PATH unset where `shutil.which` fell back to `os.defpath`; `env -i python -m repos_manifest` now refuses; fall back to `os.defpath` or note it — Claude — `src/repos_manifest/gitenv.py:85`
- [x] (suggestion) The repo walk repeats `output_device_problems`' walk with a `realpath` per subdirectory and a `_looks_bare` stat set per directory; on a large colcon tree it roughly doubles the pre-move check; merge the walks or cache the mount check — Claude — `src/repos_manifest/add_distro.py:461-466` (deferred: merging the repo walk into output_device_problems' walk restructures both; the cost is one stat and realpath per directory of a removed output, not measured as a problem; left for a follow-up)
- [x] (suggestion) Untested: the "git cannot list its work trees" refusal, the walk stopping at a same-device mount point, a main work tree outside (`kind == "work tree"`), and an unopenable bare repo — Claude — `tests/test_add_distro_flat.py`

## Implementation
**Status**: complete
**When**: 2026-12-10 21:16 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-36 at `74f89a5`
**Addressed**: Local Review (Pre-Push) at `95f0257` (2026-12-10 21:08 -05:00)
**Commits**: 718c64f, 74f89a5

### Actions
- [x] (must-fix) Bare-looking directory: any `--is-bare-repository` answer but "false" is a repo, None refuses as "git cannot list its work trees"; test with `safe.bareRepository=explicit` — `src/repos_manifest/add_distro.py` (output_repo_problems)
- [x] (must-fix) Common-dir filter before listing work trees: a `.git` file whose `gitdir:` is missing or outside every removed output is not checked; tests for both — `src/repos_manifest/add_distro.py` (_git_file_within, _outside_work_trees)
- [x] (must-fix) Marker read and `run.moving` set held in `_add_distro`; the re-read and clear under the lock held in `resume_move`; design.md and CHANGELOG say so; test checks both reads are held; `_signal_at` block numbers shifted by the new block — `src/repos_manifest/add_distro.py`, `docs/design.md`
- [x] (suggestion) Non-bare git dir: one that names itself as git dir is treated as a repo; `core.worktree` is checked as the main work tree; `--separate-git-dir` with no `core.worktree` stated as a limit in design.md and CHANGELOG — `docs/design.md`
- [x] (suggestion) `.git` link no longer clears `dirs`; the walk goes into a repo found (not its git dir), so nested repos are checked; tests — `src/repos_manifest/add_distro.py`
- [x] (suggestion) Refusal names the repo by its common dir and the removed output holding it; main work tree (core.worktree) advice is "move the repo out" — `src/repos_manifest/add_distro.py`
- [x] (suggestion) Linked work tree whose directory is gone is skipped; test — `src/repos_manifest/add_distro.py`
- [x] (suggestion) `require_tools` runs `vcs --version` with `probe_env()`; test — `src/repos_manifest/sync.py`
- [x] (suggestion) `absolute_path` falls back to `os.defpath` with PATH unset; test — `src/repos_manifest/gitenv.py`
- [x] (suggestion) Walk cost — `src/repos_manifest/add_distro.py` (deferred: merging the walks restructures both; one stat and realpath per directory, not measured as a problem)
- [x] (suggestion) Tests added: cannot-list refusal, same-device mount point stop, core.worktree outside, unopenable bare repo — `tests/test_add_distro_flat.py`
- Plan text no longer says "only in the repo's own output".

### Checks
- tests/test_add_distro_flat.py: 110 passed
- tests/test_vcs_lookup.py: 16 passed
- Full suite not run (per host).

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-10 21:32 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**Branch**: feature/issue-36 at `9192254`
**Base**: main
**Depth**: Standard (reason: round 3 convergence check per handoff; whole diff ~1330 changed lines in 9 files, move-safety refusals and PATH handling)
**Must-fix**: 0 | **Suggestions**: 1
**Round**: 3 | **Ship**: recommended — no must-fix findings; remaining suggestions can be applied or tracked

Scope: the round-2 entry's findings and the fix diff 1d4b70f..9192254 (718c64f, 74f89a5). Cross-model: skipped (round-3 convergence check, per handoff). Round-2 findings: all 3 must-fix resolved (unopenable bare repo refuses; common dir resolved and `.git` file `gitdir:` filtered before work trees are listed; marker read and `run.moving` set/clear held, design.md reworded); 7 suggestions resolved; the walk-cost suggestion deferred with a reason (accepted). Claude adversarial pass on the fix diff: no defect; checked relative `core.worktree`, submodules, linked trees both ways, `--separate-git-dir` limit, the held blocks and their test, `os.defpath` fallback, `probe_env` for `vcs --version`. Verified `safe.bareRepository=explicit` makes git fail in the bare dir rather than walk up to an enclosing repo. Static: flake8 (project args, E/W/F) clean; black not installed here. Full suite at 9192254: 2316 passed, 2 failed (the two known `tests/test_cli.py` version tests, package not installed). Plan drift: plan text updated; none.

### Findings
- [ ] (suggestion) A repo in a removed output whose `core.worktree` names a missing directory makes git fail, so it refuses as "git cannot list its work trees", unlike a gone linked work tree, which passes; at least name `core.worktree` in the message, or read it with `git config -f <git dir>/config` and treat a missing target like a gone linked tree — `src/repos_manifest/add_distro.py:496-501`

## Checkpoint
**Status**: complete
**When**: 2026-12-10 21:32 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (round 3 convergence check approved, no must-fix; Ship recommended)
**After**: publish
**Decision**: publish

Round 3 (12cd418) approved with 1 suggestion left open for triage and the owner's merge question: add_distro.py:496-501, a repo in removed output whose core.worktree names a missing directory refuses as "git cannot list its work trees" without naming core.worktree, unlike a prunable linked work tree, which is skipped.

## Integrated Review
**Status**: complete
**When**: 2026-12-10 21:35 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #38 at `31d1cc8`
**Sources**: 2 (Local Review (Pre-Push) @ `9192254` (covers 31d1cc8 via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

No GitHub reviews or conversation comments on the PR; no Copilot review requested. CI at 31d1cc8: `package` and `pre-commit` pending, `tests` skipped (runs on push only, so CI on the PR runs no tests); project `ci_wait` is `never`. Rounds 1-2 closed by their own entries; round 3 approved with 1 suggestion, carried forward below.

### Findings
- [x] (suggestion, Local Review (Pre-Push) @ 9192254) A repo in a removed output whose `core.worktree` names a missing directory refuses, while a linked work tree whose directory is gone passes. Checked at 31d1cc8 with git 2.53: git does not fail (`rev-parse` and `worktree list` succeed), so the refusal is not "git cannot list its work trees" as the review said, but "has a work tree <missing> outside it (its core.worktree), which would lose its repo" from `_outside_work_trees`. Refusing is safe (nothing is lost), but the advice is wrong for a target that is gone. Skip a missing `core.worktree` target the way a gone linked tree is skipped (`os.path.lexists(main)`), or say in the message that the target is missing; add a test — `src/repos_manifest/add_distro.py:536-544`

### False positives

## Checkpoint
**Status**: complete
**When**: 2026-12-10 21:36 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (one small, clear suggestion; fixing it keeps the owner to one merge question)
**After**: findings
**Decision**: address

Address the open suggestion of the Integrated Review at 0effeca: add_distro.py:536-544, a core.worktree that names a missing directory is refused with a message that calls it an outside work tree; skip a missing target as a gone linked work tree is skipped, with a test. The PR-mode review of this fix is dispatched as the cold read (step 9a), which reads the final diff, instead of a separate re-review followed by a cold read.

## Implementation
**Status**: complete
**When**: 2026-12-10 21:38 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #38 at `6c961c8`
**Addressed**: Integrated Review at `31d1cc8` (2026-12-10 21:35 -05:00)
**Commits**: 6c961c8

### Actions
- [x] A `core.worktree` naming a missing directory no longer refuses the move: it is skipped with `os.path.lexists`, as a gone linked work tree is; new test `test_a_core_worktree_whose_directory_is_gone_does_not_refuse`; docs/design.md states the rule — `src/repos_manifest/add_distro.py:536-545`

### Checks
- `PYTHONPATH=src pytest tests/test_add_distro_flat.py`: 111 passed in 113.32s

## Local Review
**Status**: complete
**When**: 2026-12-10 21:40 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**PR**: #38 at `f9f0728`
**Depth**: Deep (reason: cold read, cross-model only: codex, per handoff)
**Must-fix**: 1 | **Suggestions**: 4

Codex ran (EXIT=0, review complete) on the PR's title, URL and final diff only. Findings judged by the lead.

### Findings
- [x] (must-fix) A work tree whose path cannot be checked (an unsearchable ancestor) is taken as gone, because `os.path.lexists` answers False on EACCES as well as ENOENT, so the move removes a repo that work tree still needs. Skip only a path that is confirmed missing (`os.lstat` raising FileNotFoundError/NotADirectoryError) and refuse otherwise. Applies to both checks — `src/repos_manifest/add_distro.py:553`, `src/repos_manifest/add_distro.py:541`
- [x] (suggestion) `git worktree list --porcelain` output is split on lines, so a work-tree path that contains a newline is cut short and taken as gone. Codex said git C-quotes such paths; it does not (checked on git 2.53), but the newline case is real. `-z` needs git 2.36, and GIT_MINIMUM is 2.23. One fix is to refuse when a listed path cannot be resolved — `src/repos_manifest/update.py:793` (deferred: no small fix within git 2.23: -z needs 2.36, and reading worktrees/*/gitdir instead would replace the work_trees parser update and status share, beyond #36; a newline in a work-tree path is rare, follow-up issue)
- [x] (suggestion) `printed.strip()` trims trailing whitespace that may belong to a `core.worktree` path, so the existence check looks at the wrong path; strip only the final newline — `src/repos_manifest/add_distro.py:538`
- [x] (suggestion) A `.git` FIFO in removed output blocks `read_text()` during preflight; check that it is a regular file before reading it — `src/repos_manifest/add_distro.py:516`
- [x] (suggestion) `_looks_bare` rejects a git dir whose `objects/` is a symlink (alternate object store), so such a repo in removed output is not checked for outside work trees — `src/repos_manifest/add_distro.py:562`

## Implementation
**Status**: complete
**When**: 2026-12-10 21:44 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #38 at `1b2bf29`
**Addressed**: Local Review at `f9f0728` (2026-12-10 21:40 -05:00)
**Commits**: 17e7f28, 6a59ba3, 822d616, 1b2bf29

### Actions
- [x] (must-fix) A work tree is skipped only when `os.lstat` raises FileNotFoundError/NotADirectoryError; any other error (EACCES) refuses with a message naming the work tree. Tests: a linked work tree behind an unsearchable directory is refused; for `core.worktree` there git itself refuses first; `_missing` unit test — `src/repos_manifest/add_distro.py` (`_missing`, `_unchecked`, `_outside_work_trees`)
- [x] (suggestion) Newline in a work-tree path from `git worktree list --porcelain` — `src/repos_manifest/update.py:793` (deferred: no small fix within git 2.23: `-z` needs 2.36, and reading `worktrees/*/gitdir` instead would replace the `work_trees` parser `update` and `status` share, beyond #36; rare, worth a follow-up issue)
- [x] (suggestion) `core.worktree` loses only git's closing newline, not blanks; test with a path ending in a blank — `src/repos_manifest/add_distro.py` (`_outside_work_trees`)
- [x] (suggestion) A `.git` in output is read only when `lstat` shows a regular file; test with a FIFO `.git` (old code hung) — `src/repos_manifest/add_distro.py` (`_git_file_within`)
- [x] (suggestion) `_looks_bare` accepts `objects/` as a link (HEAD and refs still not); test with a bare repo whose objects are a link and a work tree outside — `src/repos_manifest/add_distro.py` (`_looks_bare`)

### Checks
- `PYTHONPATH=src pytest tests/test_add_distro_flat.py`: 117 passed in 116.90s
- Each new test was confirmed to fail (or hang, for the FIFO) against the code before its fix.

## Local Review
**Status**: complete
**When**: 2026-12-10 22:01 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**PR**: #38 at `f3d5a8c`
**Depth**: Deep (reason: fix-round re-review, PR-mode round 2, classified on the whole diff: ~1560 changed lines in 9 files, move-safety refusals; focus on fix diff 6f5ccbd..f3d5a8c)
**Must-fix**: 1 | **Suggestions**: 5

All five findings of the cold read at `f9f0728` check out as resolved: `_missing` skips only on ENOENT/ENOTDIR and refuses on anything else, `core.worktree` loses only its final newline, a non-regular `.git` is not read, and `objects/` may be a link. The newline deferral is reasonable, but no follow-up issue has been opened yet. Static analysis (flake8 with the project's flags, black at line length 100) is clean. Full suite: 2323 passed, 2 failed (the two known `tests/test_cli.py` version tests, which fail because the package is not installed). Cross-model: gemini EXIT=0 (7 suggestions, 1 merged in, the rest dropped as exotic or covered in earlier rounds); codex EXIT=0 (3 must-fix, 1 suggestion; 2 rated down to suggestions, 1 dropped as exotic).

### Findings
- [x] (must-fix) A locked linked work tree whose path is missing (for example an unmounted device, which is why `git worktree lock` exists) is taken as gone, and the move removes its repo. `git worktree prune` keeps a locked work tree's record (checked on git 2.53, and porcelain shows `locked <reason>`), so the "prune drops its record" rule does not hold for it. Parse `locked` in `work_trees` and refuse a locked work tree that is missing — `src/repos_manifest/add_distro.py:562`, `src/repos_manifest/update.py:786`
- [x] (suggestion) `core.worktree` is read with `config --get` (every scope), not `--local` as at line 369, so a global or system value refuses every repo found there. With `extensions.worktreeConfig` it reads the config of whichever work tree the walk visits first — `src/repos_manifest/add_distro.py:541`
- [x] (suggestion) `work_trees` uses `str.splitlines()`, which also splits on U+2028, U+2029, \x0b, \x0c, \x1c-\x1e and \x85, so a path holding one is cut short and taken as gone. `printed.split("\n")` narrows the deferred newline gap at no cost — `src/repos_manifest/update.py:793`
- [x] (suggestion) `_looks_bare` passes over a bare repo whose `HEAD` is a symlink (a legacy symref) or whose `refs/` is a link, both of which git accepts, so such a repo's outside work trees are not checked — `src/repos_manifest/add_distro.py:601`
- [x] (suggestion) The CHANGELOG overstates two points. A `--separate-git-dir` repo's linked work trees are checked; only the checkout that its own `.git` file names is not. And the tools are found before the chdir only on a flat system or for a git-form manifest, as design.md says — `CHANGELOG.md:35`, `CHANGELOG.md:45`
- [x] (suggestion) A `.git` directory whose `HEAD` is a FIFO makes `git rev-parse --git-common-dir` block, and `Git.run` has no timeout. This is the same class as the `.git` FIFO fix — `src/repos_manifest/add_distro.py:497`

## Implementation
**Status**: complete
**When**: 2026-12-10 22:19 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #38 at `c5d1a8c`
**Addressed**: Local Review at `f3d5a8c` (2026-12-10 22:01 -05:00)
**Commits**: 7e07a00, 9d1b4b7, bda3c7f, f6489dd, c5d1a8c

### Actions
- [x] (must-fix) `work_trees` parses `locked`; a locked linked work tree outside the removed output whose path is missing refuses the move (one inside it goes with its repo); design.md and CHANGELOG say so — `src/repos_manifest/update.py:786`, `src/repos_manifest/add_distro.py:566`
- [x] (suggestion) `core.worktree` read with `--local` — `src/repos_manifest/add_distro.py:542`
- [x] (suggestion) porcelain split on `"\n"` only — `src/repos_manifest/update.py:796`
- [x] (suggestion) `_looks_bare` accepts a `HEAD` link (to `refs/...` or a regular file) and a `refs/` link — `src/repos_manifest/add_distro.py` (`_looks_bare`, `_head_readable`)
- [x] (suggestion) CHANGELOG: the separate-git-dir gap is the checkout its own `.git` names; early tool lookup only on a flat system or for a git-form manifest — `CHANGELOG.md:37`, `CHANGELOG.md:48` (doc only, no test)
- [x] (suggestion) a `.git` dir or bare-looking dir whose `HEAD` is not a regular file or safe link (by `lstat`) is passed over, never handed to git — `src/repos_manifest/add_distro.py` (walk, `_head_readable`)

### Checks
- `PYTHONPATH=src pytest tests/test_add_distro_flat.py`: 128 passed
- `PYTHONPATH=src pytest tests/test_update.py -k work_tree` (sanity, `work_trees` changed): 14 passed
- New tests confirmed failing (or hanging, for the FIFO) on the code before each fix.

## Local Review
**Status**: complete
**When**: 2026-12-10 22:34 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**PR**: #38 at `5206bff`
**Depth**: Deep (reason: round 3 convergence check per handoff; scope: the round-2 review at `74dc0bb` and the fix diff 74dc0bb..5206bff)
**Must-fix**: 1 | **Suggestions**: 3

Five of the six round-2 findings are resolved: `--local` for `core.worktree`, porcelain split on `"\n"` only, `_looks_bare` taking a `HEAD` link and a `refs/` link, the CHANGELOG wording, and a `.git` dir or bare-looking dir whose `HEAD` is a FIFO now passed over (`_head_readable`). The must-fix is resolved only on git 2.31 and later: `git worktree list --porcelain` prints `locked` from git 2.31 on (RelNotes 2.31.0; 2.30 added it to the plain listing only), and `GIT_MINIMUM` is 2.23, so on git 2.23 to 2.30 (Ubuntu 20.04 has 2.25) `tree.locked` is never set and a locked work tree that is not there is still taken as gone. The two points the fix pass raised: the docstring at line 454 is loose but describes no defect (suggestion); `_git_file_within` not checking the named git directory's `HEAD` is real (a FIFO there makes `git rev-parse` wait forever, checked on git 2.53), but it hangs and loses nothing (suggestion). Static analysis (flake8 with the project's flags, black at line length 100) is clean. Full suite: 2334 passed, 2 failed (the two known `tests/test_cli.py` version tests, package not installed). Cross-model: skipped (round-3 convergence check, per handoff).

### Findings
- [x] (must-fix) On git 2.23 to 2.30, the supported range below 2.31, `git worktree list --porcelain` prints no `locked` line, so `tree.locked` stays False and a locked linked work tree that is not there is taken as gone; the move removes its repo, as in the round-2 must-fix. Read the lock from the repo instead (a `locked` file in `<common_dir>/worktrees/<id>/`, the entry whose `gitdir` names `<path>/.git`), or refuse a missing linked work tree when git is older than 2.31 — `src/repos_manifest/update.py:803`, `src/repos_manifest/add_distro.py:570`
- [x] (suggestion) With `extensions.worktreeConfig`, `core.worktree` belongs in `config.worktree` (as git-worktree(1) advises), and `config --local` does not read that file, so such a repo's main checkout outside the output is not checked (checked on git 2.53: `--local` finds nothing, `--worktree` finds the value). Read `--worktree` too, from the common dir, when the extension is set — `src/repos_manifest/add_distro.py:546`
- [x] (suggestion) A `.git` file whose `gitdir:` names a git directory in output with a FIFO `HEAD` passes `_git_file_within`, and `git rev-parse --git-common-dir` then waits forever (checked on git 2.53). It loses nothing (the user stops it), but it is the same class as the round-2 FIFO fix: check the named directory's `HEAD` with `_head_readable` — `src/repos_manifest/add_distro.py:516`
- [x] (suggestion) The docstring says a `--separate-git-dir` git directory "is not checked"; it is found as a bare-looking directory and its linked work trees are checked; only the checkout its own `.git` file names is not. Match the CHANGELOG wording from round 2 — `src/repos_manifest/add_distro.py:454`

## Implementation
**Status**: complete
**When**: 2026-12-10 22:47 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #38 at `e3ab95d`
**Addressed**: Local Review at `5206bff` (2026-12-10 22:34 -05:00)
**Commits**: 82bdf59, b56ac1e, 84961ed, 632ec94, e3ab95d

### Actions
- [x] (must-fix) Locked work trees unseen before git 2.31: per the host's decision, a missing linked work tree outside the removed output now refuses the move whether or not it is locked, on any git version, and the message names `git worktree prune` (gone for good; prune keeps a locked one) or bringing it back (mount it). Removed the gone-is-skipped rule and the `locked` case from code, docs/design.md and CHANGELOG.md; dropped `locked` parsing from `update.work_trees` (nothing else used it). Tests: missing unlocked / locked / locked with reason refuse; missing inside the output goes with its repo, locked or not. A gone `core.worktree` stays skipped — `src/repos_manifest/add_distro.py:_outside_work_trees`, `src/repos_manifest/update.py:work_trees`
- [x] (suggestion) `extensions.worktreeConfig`: new `_core_worktree` reads `--local`, then `--worktree` only when the extension is true (without it git refuses `--worktree` in a repo with linked work trees), asked from the common dir so a walk that reaches the repo through a linked work tree still reads the main one's; `repo_problems` uses the same helper. Test for `config.worktree` and `config` with the extension set — `src/repos_manifest/add_distro.py:_core_worktree`
- [x] (suggestion) A `.git` file whose `gitdir:` names a directory with a FIFO `HEAD` is passed over before git runs (`_head_readable`); test confirmed to hang without the fix — `src/repos_manifest/add_distro.py:_git_file_within`
- [x] (suggestion) Docstring now says a `--separate-git-dir` git directory is found and its linked work trees checked; only the checkout its own `.git` file names is not — `src/repos_manifest/add_distro.py:output_repo_problems`

### Checks
- `PYTHONPATH=src pytest tests/test_add_distro_flat.py`: 132 passed
- `PYTHONPATH=src pytest tests/test_update.py -k work_tree`: 14 passed, 134 deselected

## Local Review
**Status**: complete
**When**: 2026-12-10 23:03 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #38 at `9712a5e`
**Depth**: Deep (reason: round 4 convergence check per handoff; scope: the round-3 review at `c61736b` and the fix diff c61736b..9712a5e)
**Must-fix**: 0 | **Suggestions**: 0

All four round-3 findings are resolved. Must-fix: a linked work tree outside the removed output whose directory is not there now refuses the move on any git version, locked or not (the `locked` parse is gone from `update.work_trees`, nothing else used it); one inside the output still goes with its repo; the message names `git worktree prune`; code, docs/design.md and CHANGELOG agree. `_core_worktree` is right: `--local` first, an error from it returned (callers refuse on a status other than 0/1, so it fails closed), `--worktree` asked only when `extensions.worktreeConfig` is true (git refuses it otherwise in a repo with linked work trees) and wins when set, as git's own precedence does; run with the common directory as cwd, so `--worktree` reads the main work tree's `config.worktree` even when the walk reached the repo through a linked one. The `repo_problems` switch to the helper is correct and should stay: there `top` is a main checkout (a linked one is refused on its own), so `--worktree` reads its `config.worktree`, which `--local` missed, closing the same gap for a moved repo. The `_git_file_within` FIFO-HEAD check and the separate-git-dir docstring are right. No new defect in the fix diff. Static analysis: flake8 with the project's pre-commit flags clean (black not installed here). Full suite at 9712a5e: 2338 passed, 2 failed (the two known `tests/test_cli.py` version tests, package not installed). Cross-model: skipped (round-4 convergence check, per handoff).

### Findings
- [ ] No issues found. LGTM.

## Implementation
**Status**: complete
**When**: 2026-12-10 23:26 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**PR**: #38 at `58aa8d2`

Merged origin/main (PR 37) into the branch. `base_problems`, `recorded_paths`, `plan_move` and `start_move` merged on their own and take main's `walk_bases` chain and `clones` argument. `unrecorded_layers` keeps this branch's check for directories that cannot be searched. The conflict was in `_add_distro`. It keeps this branch's steps: the marker is read under `signals_held`, and the config is read, the system checked and the tools found (`_tools_first`) before `os.chdir`, or again after a stopped move is resumed. The question and the move then run in main's `with Clones() as clones: _decide(...)`. `_decide` now takes that `config` and `tools` and does not read the config or look for the tools again. `Clones` is given the tools' env when there is one. PR 37's git runs (`fetch._git` through `Clones`/`open_repo`, which `base.walk_bases` uses) all take their env from `require_git()`, so they already get the filtered PATH (`absolute_path()`); nothing else needed changing. In the tests, the import conflict was resolved by importing both `fetch` and `gitenv`. All pre-commit hooks passed on the merge commit. Results: test_add_distro_flat.py, test_base_git.py and test_vcs_lookup.py: 226 passed. Full suite, run serially: 2418 passed and 2 failed. The 2 are the known version tests in test_cli.py, which fail when the package is not installed.

## Local Review
**Status**: complete
**When**: 2026-12-10 23:29 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #38 at `ecf39d5`
**Depth**: Deep (reason: round 5 convergence check per handoff; scope: the merge commit `58aa8d2` of origin/main (PR 37) into the branch, approved at `9712a5e`)
**Must-fix**: 0 | **Suggestions**: 0

The merge keeps both sides. Compared `git diff 4be92d1 58aa8d2` and `git diff 16215f9 58aa8d2` against main's own change since the merge base (`777c5f3..16215f9`) in `add_distro.py` and `tests/test_add_distro_flat.py`. Branch side kept in `_add_distro` (`src/repos_manifest/add_distro.py:1567`): the marker is read, and `run.moving` set, under `signals_held`; a marker for another name refuses; config read, system check and `_tools_first` happen before `os.chdir`, or again after a resumed move; `resume_move` re-reads the marker under `signals_held`. Main side kept: `with Clones(...)` (`:1605`) wraps `_decide` (`:1613`), so the run's clones are removed however it ends (`Clones.__exit__` closes its ExitStack, a `Stopped` included); `_decide` passes `clones` to `plan_move`, both `_manifest_for` reads and `start_move`, which hands them to `plan_move` again under the lock, so each url/version is cloned once per run; `base_problems`/`recorded_paths` take main's `walk_bases` chain unchanged. `Clones` gets `tools[1]`, the env from `require_tools` (`vcs, env`), so it is the filtered env; when the tools are not found first (a path manifest on a non-flat system), `Clones.open` calls `require_git()` at the first clone, which now finds git in absolute PATH entries only, so the chdir does not change which git runs. `_decide` no longer re-reads the config or re-finds the tools; its body is otherwise main's. Tests: both `fetch` (main's `_git_bases`/once-per-run/stop tests, all present) and `gitenv` (the branch's PATH tests) are imported. No behaviour from either side was lost. Full suite at `58aa8d2` per the merge pass: 2418 passed, plus the 2 known version-test failures (not rerun). Cross-model: skipped (round-5 convergence check, per handoff).

### Findings
- [ ] No issues found. LGTM.

## Integrated Review
**Status**: complete
**When**: 2026-12-10 23:28 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #38 at `ecf39d5`
**Sources**: 2 (Local Review @ `ecf39d5` (round 5, approved, no findings; the progress commit `ce385ce` is bookkeeping only), CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

The PR has no GitHub reviews, inline comments or conversation comments. The `sources` helper finds no open local findings at `ecf39d5` (or at the local `ce385ce`, which only adds the round-5 entry). Round 4 (`9712a5e`) approved the branch before the main merge, and round 5 approved the merge `58aa8d2` with no findings. The Codex cold read's findings (at `6f5ccbd`) were fixed in earlier rounds. One dropped entry, the round-3 Local Review (Pre-Push) @ `9192254`, is stale: code changed after it, and the Integrated Review that covered `31d1cc8` already ruled on its one finding, which was then fixed. CI on `ecf39d5`: `pre-commit` and `package` passed, and `tests` was skipped because that job runs only on push. `ci_wait` is `never`.

### Findings
- [x] (suggestion, deferred, Local Review) A newline in a work-tree path from `git worktree list --porcelain` is cut short and taken as gone. `-z` needs git 2.36 and GIT_MINIMUM is 2.23; the fix belongs in a follow-up issue. It was ticked as deferred in an earlier fix pass — `src/repos_manifest/update.py` (`work_trees`)

### False positives

## Checkpoint
**Status**: complete
**When**: 2026-12-11 06:10 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: merge
**Decision**: merge

Asked "Merge PR 38?", the owner answered: "Merge (Recommended)". No open findings; the Codex cold read ran on this PR. Asked "Open a follow-up issue in repos-manifest for F1?" (a work-tree path containing a newline is misread; `-z` needs git 2.36, minimum is 2.23), the owner answered: "Open the issue (Recommended)".
