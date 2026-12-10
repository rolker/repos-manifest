---
issue: 6
---

# Issue #6 — repos-manifest: defects and untrue statements kept from the triage of deferred suggestions

## Issue Review
**Status**: complete
**When**: 2026-12-10 12:00 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Issue**: #6

### Scope Assessment

**Well-scoped?** Watch: 6 defects, 6 untrue statements, one undecided item. One PR is feasible (small, mostly independent fixes) but the plan should order them in groups: file mode; add-distro move (cwd, build-output walk, marker signal window, flat-root half-move, chown advice); lock and compare (`unchanged_under_lock`); output warning order; docs and wording; fetch env.
**Right repo?** Yes: all paths are now `src/repos_manifest/` and `docs/design.md` in this repository.
**Serves**: none stated in this repository's goals beyond the roadmap line "The defects kept from the triage of deferred suggestions are fixed (#6)"; design sections touched are the `add-distro` section, the layout list, and the fetch section in `docs/design.md`.
**Design picture?** No change to how the parts fit. The design text is corrected (add-distro order, lock, "changes nothing", "does not wait") and the plan should confirm the Compare change (layout and manifest, not the distro list) matches the design's lock section.
**Dependencies**: none identified; issue 652's adapter change is already in.

Spot check against current code: the items read as still present. `replace_file` still chmods to the default mode (`system.py`:452). `unchanged_under_lock` still compares the whole config (`system.py`:285). The `add-distro` walk still prunes `.git` only (`add_distro.py`:408-412). `output.py` still clears `old` before printing (:370-375). `fetch.py` still sets only `GIT_TERMINAL_PROMPT` (:104). `chmod u+rwx` advice remains (`add_distro.py`:623, :915). `design.md` lines 25-33, 252, 405, 564 still say what the issue quotes. Line numbers shifted slightly; `design.md` "state.lock" is now at line 32. None looks fixed or obsolete. Nothing was run.

### Principle Alignment

| Principle | Status | Notes |
|---|---|---|
| Only what's needed | OK | The issue keeps real defects and false statements and drops wording and unlikely guards. |
| Keep one current design | Watch | The doc fixes belong in the same PR as the code they describe. |
| Tests | Watch | Acceptance asks for a test per defect fixed; the flat-root half-move and the signal window need careful tests. |

### ADR Applicability

| ADR | Triggered | Notes |
|---|---|---|
| ADR-0013 | Yes | Progress entries. |
| Others | No | Nothing else in the review guide is triggered by a tool-internal fix. |

### Consequences

- Fixing the lock-compare item changes the wording in `design.md`, around line 250-258.
- Fixing the mode item changes the docstring of `replace_file`.

### Recommendations

- Confirm each item against the code (by a test where possible) before fixing it, as the acceptance says; tick any that does not hold with the reason.
- Settle the "A plain sync racing add-distro" item's rule (compare layout and manifest) and reword the message in the same change.
- Leave the "Not decided" tag/branch item out of this PR unless the owner decides.
- Split the PR if it grows past the add-distro group and the doc fixes.

### Actions
- [ ] Confirm each item against the code (by a test where possible) before fixing it, as the acceptance says; tick any that does not hold with the reason.
- [ ] Settle the "A plain sync racing add-distro" item's rule (compare layout and manifest) and reword the message in the same change.
- [ ] Leave the "Not decided" tag/branch item out of this PR unless the owner decides.
- [ ] Split the PR if it grows past the add-distro group and the doc fixes.

## Checkpoint
**Status**: complete
**When**: 2026-12-10 15:50 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (the Actions change no scope: they are the issue's own rules, and the PR split is mechanism)
**After**: issue-actions
**Decision**: proceed

The four Actions go to plan-task as directions:
- Confirm each item against the code or a test before fixing it, as the issue says.
- The lock-compare item: compare the layout and the manifest, not the distro list, and reword the message in the same change.
- The tag-versus-branch item (a manifest version `tags/x` refused when the repo also has a branch `x`) stays out of this change. The issue says the owner has not decided it. It is listed for his veto in the hand-back.
- Split into parts (one PR each, Part of #6) if the change grows past the add-distro group and the doc fixes.

## Plan Authored
**Status**: complete
**When**: 2026-12-10 15:51 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Plan**: `.agent/work-plans/issue-6/plan.md` at `078ac1e`

Two parts, one PR each. Part 1 (Part of #6): file mode, lock compare of layout and manifest with reworded message, output warning order, fetch askpass env, message wording, and the design text fixes. Part 2 (Closes #6): the add-distro move group (cwd, build-output walk, marker signal window, unrecorded-layer refusal, chown advice). Tag-versus-branch left out. Each defect gets a failing-first test; items found not to hold are ticked on the issue with the reason.

## Plan Review
**Status**: complete
**When**: 2026-12-10 15:52 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: ready

**Issue**: #6 — repos-manifest: defects and untrue statements kept from the triage of deferred suggestions
**Plan**: `.agent/work-plans/issue-6/plan.md` at `078ac1e`
**Branch**: `feature/issue-6`

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | Two parts, one PR each, as the host's checkpoint directs; Part 1 "Part of #6", Part 2 "Closes #6". Tag-versus-branch left out. |
| Issue alignment | Needs work | All 12 items covered. Item 6 has the mkdir fact inverted (finding 1). Serves: roadmap line "The defects kept from the triage of deferred suggestions are fixed (#6)" (`docs/roadmap.md`:30, present); design sections add-distro ("Adding a distro", "Refusals"), "The system directory", "Where the manifest comes from" in `docs/design.md`. |
| File targeting | Good | Add `fetch.py`'s module docstring (:24) to the fetch item; `default_mode` stays used by `init.py`:260. |
| Consequences | Good | Callers of `unchanged_under_lock` (`sync.py`:451, `build.py`:1453) listed; add the lock-compare refusal row(s) in the design if they quote the message. |
| Principle alignment | Good | Failing-first test per defect; docs in the same part as their code; nothing new built. |
| ADR compliance | Good | Only ADR-0013 triggered; entries kept. |
| ROS conventions | N/A | Tool-internal Python change, no ROS interfaces. |

### Findings

1. **[Issue alignment] must-fix** — Item 6 says "the `mkdir` is not under the config lock". The code has it under the lock: `os.mkdir(system / name)` at `add_distro.py`:1245 is inside `with hold_config_lock(system):` opened at :1228. The issue's point is that the text "The lock is held only for the read and the rename" (`docs/design.md`:256, `hold_config_lock` docstring `system.py`:690) is untrue because the mkdir also runs under it. Fix the text to say the lock is held for the read, the rename and the `mkdir` (the plan's own "fix the text to what the code does" already points there).
2. **[Issue alignment] suggestion** — Lock compare (item 2): `Config` has `manifest`, `role`, `groups`, `layout`, `distros`, `fetch_from`. The plan says both "the layout and the manifest" and "the fields other than the distro list"; take the second: compare everything except `distros` (e.g. `dataclasses.replace(now, distros=config.distros) != config`), since a changed role, groups or `fetch_from` changes what a sync resolves. Also refuse when the distro being synced or built is no longer in the reread list (a hand edit). Message names what changed, as planned.
3. **[Issue alignment] suggestion** — Build-output prune (item 8): prune `build`/`install`/`log` only where the move removes them, by the same rule as `add_distro.py`:438-441 (a root-level output dir, or one directly under a non-reserved layer), not any directory named `build` deeper inside a repo, where a nested `.git` must still be checked. Add a test that a `.git` in `<layer>/src/<repo>/build/...` is still seen.
4. **[Issue alignment] suggestion** — Unrecorded layer (item 10): define "a layer directory on disk" concretely before the test, e.g. a root-level directory, not reserved (`src`, output dirs, `.repos-manifest`), not a distro name, that has a `src/` subdirectory. An unrelated user directory (`docs/`, `notes/`) must not refuse the move; add that case to the test.
5. **[Issue alignment] suggestion** — Fetch env (item 4): a test on the env passed to `_git` does fail before the fix, so take the fix, not only a reword. `GIT_ASKPASS=""` works because git stops at a set-but-empty `GIT_ASKPASS` before `core.askPass`/`SSH_ASKPASS`; `SSH_ASKPASS_REQUIRE=never` needs OpenSSH 8.4+. The design text at :564 should say what is set, and not promise more: a credential helper with its own GUI can still ask.
6. **[Issue alignment] suggestion** — Article (item 5): `held_by` is one of the known holders (`system.py`:599); choose "an" for a name starting with a vowel sound, and test both "an add-distro" and "a sync"/"a build".
7. **[Issue alignment] suggestion** — Signal window (item 9): `_finish_move` and `_write_marker` do not get `run`; pass it (or set/clear `run.moving` at the call sites inside a `signals_held()` that also wraps the write/unlink), keeping one `signals_held()` block per step.

### Summary

The plan covers every item, follows the host's split and leaves the tag-versus-branch item out. One statement is inverted (the mkdir is under the config lock); the implementer fixes the text to the code. The rest are directions for the implement pass; no re-plan is needed.

### Recommended Actions

- [ ] Item 6: write that the config lock is held for the read, the rename and the `mkdir` (design :256 and `hold_config_lock` docstring).
- [ ] Item 2: compare every `Config` field but `distros`, and refuse if the run's distro left the list.
- [ ] Item 8: prune output dirs only at the depth the move removes them; test a nested `build/` inside a repo is still walked.
- [ ] Item 10: define a layer directory on disk; test an unrelated root directory does not refuse.
- [ ] Item 4: fix the env (testable), update `fetch.py`:24 docstring and design :564 to what it does.
- [ ] Item 5: article from the name; test "an add-distro" and "a sync".
- [ ] Item 9: give `run` to the marker steps, set/clear inside the same `signals_held()` blocks.

## Checkpoint
**Status**: complete
**When**: 2026-12-10 15:52 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (manifest-work rule: one plan review; it leaves directions only)
**After**: plan
**Decision**: proceed

The Plan Review at 9bdf641 needs no re-plan. Its must-fix (the design text on the config lock) and its six suggestions go to the implement pass as directions. The host accepts the broader lock compare (every Config field except `distros`) as within the issue-actions direction "not the distro list".

## Implementation
**Status**: complete
**When**: 2026-12-10 16:12 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Branch**: feature/issue-6 at `8f6cea1`

Part 1 only (Part of #6). Each defect was confirmed by a new test that failed before its fix (12 failed before, all pass after).
- File mode: `replace_file` keeps an existing file's mode; a new file gets the umask default. Tests: `test_system.py` (unit), `test_add_distro.py` (private config.yaml after add-distro), `test_sync.py` (private state.yaml after sync).
- Lock compare: `unchanged_under_lock` takes the distro, compares every `Config` field except `distros`, names what changed ("`groups` changed while this command started"), and refuses when the distro was taken out of the list. Callers in `sync.py` and `build.py` updated. Tests: plain `sync` passes when a distro is recorded meanwhile; refusals for groups, manifest, and a dropped distro (sync), and for groups and a replaced distro (build).
- Warning lost: `output.py` prints the warning before it clears `old`. Test: a stop raised at the first print, and the second pass still names where the output is kept.
- Fetch env: with no terminal, also `GIT_ASKPASS=""` and `SSH_ASKPASS_REQUIRE=never`. Test on the env passed to `_git`, with and without a terminal. The `fetch.py` docstring and `docs/design.md` say what is set, that ssh needs OpenSSH 8.4 for this, and that a credential helper with its own window can still ask.
- Article: "an"/"a" from the holder's name. Test checks "an add-distro" and "a sync". `lock_problem` docstring now says the lock file can be written.
- Design text: the config lock covers the read, the rename and the `mkdir` (design and `hold_config_lock` docstring); parsed values are compared (new test: a reformatted config with the same values is accepted); add-distro's refusal order; `config.lock` in the layout list; the lock files a refusal may leave behind (an existing test already checks config.lock after a refusal); the sync and build lock text; what is set when there is no terminal. CHANGELOG has an Unreleased entry.
- Every item checked turned out to be a real defect or untrue statement. The tag-versus-branch item is out of scope.

Tests: `.venv/bin/pytest tests` (serial, no xdist): `2268 passed in 816.89s`. pre-commit (black, flake8): passed.

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-10 16:21 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**Branch**: feature/issue-6 at `6c52183`
**Base**: main
**Depth**: Standard (reason: 17 files, ~570 lines, design doc and lock behaviour changed)
**Must-fix**: 1 | **Suggestions**: 4
**Round**: 1 | **Ship**: continue — round 1: 1 must-fix (mechanical); first round always re-reviews after fixes

Part 1 of the plan only; Part 2 (add-distro move safeguards) is out of scope here. Reviewers: static analysis (flake8 E/W/F clean; black not installed), governance, plan drift, Claude adversarial subagent, cross-model gemini and codex (both completed).

### Findings
- [x] (must-fix) `unchanged_under_lock` lets a distro-less flat system (`distro` None) pass when `config.yaml` gains a distro meanwhile with the layout still flat: "distros" is skipped and the membership check is skipped for None, so a stale run proceeds under the distro-less lock while new runs use `build-<d>.lock`. Use `distro not in now.distro_keys` (covers None) and add a test (found by gemini and codex) — `src/repos_manifest/system.py:305`
- [x] (suggestion) "A distro recorded meanwhile does not change what this one resolved to" is not quite true with `fetch_from`: `resolve_for` checks name clashes across all `distro_keys`; with a git-form manifest that moved between the two reads, a clash the old compare refused now passes. Qualify the docstring and design text, or keep refusing a changed distro list when `fetch_from` is set (codex, gemini, Claude adversarial) — `src/repos_manifest/system.py:289`, `docs/design.md:494` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion) Refusal order text: the sentence before says `init`, `sync` and `add-distro` check the rows in the listed order (git-form aside), which the new add-distro sentence then contradicts; scope it to `init` and `sync`. "The terminal row last" holds only before the question; the config-read-again row and `check_system` under the config lock come after it — `docs/design.md:417-424` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion) "A refusal changes nothing, but for a lock file" misses a refusal after `add-distro` has finished a stopped move (`resume_move`), which has moved directories and rewritten `config.yaml`; and "records nothing but who holds it" should be "who holds or last held it" (pids stay in a free `build-<distro>.lock`) — `docs/design.md:408-411` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion) Test gaps: no case for a completed `layout` change before the lock (the plan names it; only the `moving.yaml` case is covered) and no `build` counterpart of the "distro recorded meanwhile proceeds" sync test — `tests/test_sync.py:524`, `tests/test_build.py:2311` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)

## Implementation
**Status**: complete
**When**: 2026-12-10 16:28 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-6 at `4efd4d1`
**Addressed**: Local Review (Pre-Push) at `6c52183` (2026-12-10 16:21 -05:00)
**Commits**: 4efd4d1

### Actions
- [x] (must-fix) `unchanged_under_lock` now tests `distro not in now.distro_keys`, so a distro-less flat system whose `config.yaml` gains a distro while the command waits for the lock is refused ("a distro was recorded in it while this command started"); docstring and design text say so; new test `test_a_distro_recorded_meanwhile_on_a_flat_system_without_distros_is_refused_under_the_lock` failed before the fix — `src/repos_manifest/system.py:305`, `tests/test_sync.py`, `docs/design.md:493`
- [x] (suggestion) `fetch_from` qualification of "a distro recorded meanwhile does not change what this one resolved to" — `src/repos_manifest/system.py:289`, `docs/design.md:494` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion) refusal-order text scope — `docs/design.md:417-424` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion) "a refusal changes nothing, but for a lock file" after `resume_move`; "who holds or last held it" — `docs/design.md:408-411` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion) test gaps: completed `layout` change before the lock; `build` counterpart of the meanwhile-distro test — `tests/test_sync.py:524`, `tests/test_build.py:2311` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)

### Checks
- `.venv/bin/python -m pytest tests/test_system.py tests/test_sync.py tests/test_build.py -q` (serial; pytest-xdist is not installed in the `.venv`, so `-n 4` was refused): `437 passed in 324.11s (0:05:24)`
- Pre-commit hooks (black, flake8 and the rest) passed on the fix commit.

## Checkpoint
**Status**: complete
**When**: 2026-12-10 16:28 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (manifest-work rule: fix pass, no second round)
**After**: publish
**Decision**: publish

The one fix pass (Implementation at c451a50) fixed the must-fix: `unchanged_under_lock` now refuses a flat system with no distro that gains one while it waits. It is not sent to a second review round. The suggestions deferred to the follow-up issue on merge:
- (suggestion) "A distro recorded meanwhile does not change what this one resolved to" is not quite true with `fetch_from`: `resolve_for` checks name clashes across all `distro_keys`; with a git-form manifest that moved between the two reads, a clash the old compare refused now passes. Qualify the docstring and design text, or keep refusing a changed distro list when `fetch_from` is set (codex, gemini, Claude adversarial) — `src/repos_manifest/system.py:289`, `docs/design.md:494` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- (suggestion) Refusal order text: the sentence before says `init`, `sync` and `add-distro` check the rows in the listed order (git-form aside), which the new add-distro sentence then contradicts; scope it to `init` and `sync`. "The terminal row last" holds only before the question; the config-read-again row and `check_system` under the config lock come after it — `docs/design.md:417-424` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- (suggestion) "A refusal changes nothing, but for a lock file" misses a refusal after `add-distro` has finished a stopped move (`resume_move`), which has moved directories and rewritten `config.yaml`; and "records nothing but who holds it" should be "who holds or last held it" (pids stay in a free `build-<distro>.lock`) — `docs/design.md:408-411` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- (suggestion) Test gaps: no case for a completed `layout` change before the lock (the plan names it; only the `moving.yaml` case is covered) and no `build` counterpart of the "distro recorded meanwhile proceeds" sync test — `tests/test_sync.py:524`, `tests/test_build.py:2311` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)

## Integrated Review
**Status**: complete
**When**: 2026-12-10 16:29 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #33 at `2949853`
**Sources**: 2 (Local Review (Pre-Push) @ `6c52183` with its fix pass at `4efd4d1`, CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

No pull-request reviews or conversation comments. The pre-push review's must-fix is fixed and checked here: `unchanged_under_lock` now tests `distro not in now.distro_keys`; `distro_keys` is `[None]` only while no distro is recorded (`read_config` refuses an empty `distros`), so a distro-less flat run is refused when a distro is recorded meanwhile, a distro run still passes when another distro is added, and a dropped distro is still refused. The new sync test exercises the exact case and passes (run again here: 2 passed); `build` calls the same function. The four suggestions are already decided (deferred to one follow-up issue on merge) in the Implementation at `c451a50` and the Checkpoint, and are not re-listed. CI: `package` and `pre-commit` pass; `tests` was skipped by the workflow, so CI did not run the test suite on this head (the local run did: 2268 passed before the fix, 437 in the touched files after).

### Findings

### False positives

## Local Review
**Status**: complete
**When**: 2026-12-10 16:31 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #33 at `2949853`
**Depth**: Standard (reason: cold read, cross-model only: codex, per handoff)
**Must-fix**: 0 | **Suggestions**: 3

### Findings
- [ ] (suggestion) With `fetch_from`, a distro recorded meanwhile now passes the lock check, so the cross-distro name-collision check in `resolve_for` is not run again against the new list; reachable only when add-distro read a different manifest version than the sync did (add-distro's own check covers the same manifest). Codex rated it must-fix; downgraded by the lead. Refuse when the list changed and `fetch_from` is set, or say why the gap is acceptable — `src/repos_manifest/system.py:298`
- [ ] (suggestion) `replace_file` keeps the mode bits but not the group: a `0640` file whose group was restricted gets the temp file's group (the process's or a setgid directory's). Keep the group where possible, or say in the docstring that only the mode bits are kept — `src/repos_manifest/system.py:481`
- [ ] (suggestion) No lock test covers the motivating case: a flat system whose move into a directory per distro finished before the lock (the `layout` diagnostic). `_stopped_move` stops inside `read_config`, before the comparison — `tests/test_sync.py:524`

## Integrated Review
**Status**: complete
**When**: 2026-12-10 16:32 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #33 at `2949853`
**Sources**: 2 (Local Review @ `2949853` (codex cold read, approved), CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

No pull-request reviews or conversation comments. The cold read approved with no must-fix and 3 suggestions, each checked against the code at `2949853` and valid. Under the lighter review level for manifest work they are not fixed in this pull request: they go to the one follow-up issue opened on merge. Two repeat suggestions already deferred in the Checkpoint (2026-12-10 16:28): the `fetch_from` name-clash gap (Checkpoint's first bullet) and the missing test for a `layout` change finished before the lock (part of its test-gaps bullet). The `replace_file` group is new. CI: `package` and `pre-commit` pass; `tests` is skipped by design on pull requests (`test.yml` runs it on push to main only), so CI did not run the test suite on this head.

### Findings
- [x] (suggestion, Local Review @ `2949853`) With `fetch_from`, a distro recorded meanwhile passes the lock check, so `resolve_for`'s cross-distro name-clash check is not run again against the new distro list; refuse a changed list when `fetch_from` is set, or say why the gap is acceptable (already deferred in the Checkpoint: manifest-work rule, follow-up issue on merge) — `src/repos_manifest/system.py:298` (deferred: owner merged, 2026-12-10: in follow-up issue #34)
- [x] (suggestion, Local Review @ `2949853`) `replace_file` keeps the mode bits but not the group: a replaced `0640` file gets the temporary file's group (the process's, or a setgid directory's). Keep the group where possible (`os.chown(temporary, -1, st.st_gid)`, ignoring `PermissionError`), or say in the docstring that only the mode bits are kept (new; deferred: manifest-work rule, follow-up issue on merge) — `src/repos_manifest/system.py:481` (deferred: owner merged, 2026-12-10: in follow-up issue #34)
- [x] (suggestion, Local Review @ `2949853`) No lock test covers a flat system whose move into a directory per distro finished before the lock (the `layout` diagnostic); `_stopped_move` stops inside `read_config`, before the comparison (already deferred in the Checkpoint's test-gaps bullet: manifest-work rule, follow-up issue on merge) — `tests/test_sync.py:524` (deferred: owner merged, 2026-12-10: in follow-up issue #34)

### False positives

## Checkpoint
**Status**: complete
**When**: 2026-12-10 16:41 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: findings
**Decision**: merge

Owner, asked "Merge pull request 33 (Part 1 of the triage defects) and open one follow-up issue for F1 to F5?": "Merge (Recommended)". The open suggestions (F1 to F5) are in follow-up issue #34. Issue 6 stays open for Part 2. The Codex cold read ran at 7530f8f and approved.

## Checkpoint
**Status**: complete
**When**: 2026-12-10 16:43 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (run-issue step 13: plan.md unchanged since its review at 078ac1e, and it names Part 2, not yet delivered)
**After**: plan
**Decision**: proceed

PR 33 (Part 1) merged. The owner said "Yes" to starting Part 2, the add-distro move safeguards (chdir after find_system, pruning build/install/log in the walk, the signal window, refusing an unrecorded layer directory, the sudo chown advice, the design text for the move). Part 2's PR closes #6. The Plan Review's directions for items 8, 9 and 10 apply.

## Implementation
**Status**: complete
**When**: 2026-12-10 17:03 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Branch**: feature/issue-6 at `50976ef`

Part 2 (the add-distro move safeguards). Each defect was confirmed by a test that failed before its fix (9 failed before, all pass after); new tests are in `tests/test_add_distro_flat.py` (with the flat fixtures, not `test_interrupted.py`).

- Item 7 (cwd in `build/`): `_add_distro` does `os.chdir(system)` after `find_system`. Test: add-distro from `core/build/c` and `build/c` exits 0 and adds the distro (failed before: exit 1).
- Item 8 (walk over build output): `git_problems` skips a root `build/`/`install/`/`log/` entry and prunes those directly under a non-reserved layer, by the same rule as `_map_path`. Tests: a repo in `core/build/` or `build/` with a linked work tree and a remote inside the system no longer refuses (failed before); a `.git` in `core/src/c/build/x` is still found (guard, passes both ways).
- Item 9 (signal window): `_write_marker` and `_finish_move` take `run`; `run.moving` is set inside the marker write's `signals_held()` block, and cleared (with `run.moved` set) inside the removal's. Tests: a signal just before the write says "nothing was changed" (failed before), one during the removal says jazzy is moved and rolling not added (failed before), one during the write still names the stopped move.
- Item 10 (unrecorded layer): `unrecorded_layers`: a directory at the root, not a link, name passing the name rule, not reserved, not a recorded distro, not `<name>`, holding `src/`. `plan_move` lists each as a problem naming a plain `repos-manifest sync`; `start_move` re-plans under the lock, so it is refused there too. Tests: records gone refuses with nothing changed, and after a plain `sync` the move succeeds (failed before: exit 0); records removed between the question and the lock are refused under the lock (failed before); a `docs/` and an empty directory at the root do not refuse.
- Item 11 (chown advice): `_owned_by_another` (lstat owner vs `os.geteuid()`) gives `sudo chown -R "$USER" <dir>` in `_permission_problem` and `_permission_denied`. Test with `os.geteuid` patched (failed before for another user's directory).
- Item 12: `docs/design.md` "Adding a distro" (works from the system directory), "On a flat system" (unrecorded layer row, walk prune, chown advice, the signal window). `CHANGELOG.md` Unreleased entry.
- No item was found not to be a defect.

Tests: `.venv/bin/python -m pytest tests -q` (no xdist installed, run serially): `2283 passed in 807.27s (0:13:27)`. black reformatted one test signature at commit; the hooks then passed.

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-10 17:08 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**Branch**: feature/issue-6 at `1f62e7a`
**Base**: origin/main
**Depth**: Deep (reason: 342 changed lines; Part 2 of #6, the add-distro move safeguards)
**Must-fix**: 1 | **Suggestions**: 4
**Round**: 1 | **Ship**: continue — round 1: 1 must-fix; first round always re-reviews after fixes

Specialists: static analysis (flake8, black: clean), governance, plan drift, Claude adversarial, cross-model (gemini and codex both completed). The Claude adversarial pass checked that each new test fails with its fix reverted. Plan drift: none that matters. The signal tests are in `test_add_distro_flat.py`, not `test_interrupted.py`, and the Implementation entry says why.

### Findings
- [x] (must-fix) `unrecorded_layers` uses `(path / "src").is_dir()`. On Python 3.10 to 3.13, which CI runs as 3.10, pathlib re-raises EACCES, so any unsearchable directory at the system root that has nothing to do with the move stops add-distro with an OSError. Use `os.path.isdir` (or `lstat` inside try/except OSError) for `path` and `path / "src"` — `src/repos_manifest/add_distro.py:743` (gemini, Claude adversarial)
- [x] (suggestion) The walk prune lets the move delete a repo in a removed `build/` whose linked work tree lives outside the system, and that work tree is left with a dangling `.git`. The issue asked for this; the test at `tests/test_add_distro_flat.py:1091` makes it the intended behaviour. The owner decides whether a live outside work tree should still refuse — `src/repos_manifest/add_distro.py:410,419` (codex) (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion) The unrecorded-layer refusal fires on a person's own project kept at the root with a `src/` (for example `mytool/src`). The message says "is a layer directory" and names `sync`, which won't help. Add wording like "or, if it is not a layer of this system, move it out of the way" — `src/repos_manifest/add_distro.py:758`, `docs/design.md:347` (Claude adversarial, lead) (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion) The chown advice alone does not finish the job when the owner bits lack rwx (for example 0555, as in the test), because the rerun then asks for `chmod u+rwx`. Name both steps when owner rwx is missing. Also, a `build/` once built with sudo gives one chown line per package; consider collapsing them — `src/repos_manifest/add_distro.py:633` (codex, gemini, Claude adversarial) (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion) `os.chdir(system)` runs before `require_tools()`. `shutil.which("git")` searches relative PATH entries, unlike `find_program`, and `beside_python()` resolves a relative `sys.executable` against the cwd, so both now resolve against the system directory. Resolve the tools before the chdir, or skip relative PATH entries — `src/repos_manifest/add_distro.py:1229` (codex, Claude adversarial) (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)

## Implementation
**Status**: complete
**When**: 2026-12-10 17:11 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-6 at `67d0dcb`
**Addressed**: Local Review (Pre-Push) at `1f62e7a` (2026-12-10 17:08 -05:00)
**Commits**: 67d0dcb

### Actions
- [x] (must-fix) `unrecorded_layers` now uses `os.path.isdir` for the entry and its `src/` (the `islink` checks were already `os.path`, which does not raise); new test `test_an_unsearchable_directory_at_the_root_does_not_stop_the_move` makes `Path.is_dir` and `os.stat` raise PermissionError for an unrelated root directory, and fails without the fix — `src/repos_manifest/add_distro.py:743`
- [x] (suggestion) linked work tree outside the system after the build/ removal — `src/repos_manifest/add_distro.py:410,419` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion) refusal wording for a person's own project with src/ at the root — `src/repos_manifest/add_distro.py:758` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion) chown advice when owner rwx is missing; collapse per-package lines — `src/repos_manifest/add_distro.py:633` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion) resolve tools before `os.chdir(system)` — `src/repos_manifest/add_distro.py:1229` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)

### Checks
- `.venv/bin/python -m pytest -q tests/test_add_distro_flat.py` (run serially; pytest-xdist is not installed in .venv): `78 passed in 82.12s`
- The new test, run with the fix stashed: `1 failed, 77 deselected`

## Checkpoint
**Status**: complete
**When**: 2026-12-10 17:11 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (manifest-work rule: fix pass, no second round)
**After**: publish
**Decision**: publish

The one fix pass (Implementation at 1db1c77) fixed the must-fix: `unrecorded_layers` uses `os.path.isdir`, so an unreadable directory at the root no longer raises on Python 3.10 to 3.13. It is not sent to a second review round. The suggestions to defer to the follow-up issue on merge (the first one is a question for the owner):
- (suggestion) The walk prune lets the move delete a repo in a removed `build/` whose linked work tree lives outside the system, and that work tree is left with a dangling `.git`. The issue asked for this; the test at `tests/test_add_distro_flat.py:1091` makes it the intended behaviour. The owner decides whether a live outside work tree should still refuse — `src/repos_manifest/add_distro.py:410,419` (codex) (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- (suggestion) The unrecorded-layer refusal fires on a person's own project kept at the root with a `src/` (for example `mytool/src`). The message says "is a layer directory" and names `sync`, which won't help. Add wording like "or, if it is not a layer of this system, move it out of the way" — `src/repos_manifest/add_distro.py:758`, `docs/design.md:347` (Claude adversarial, lead) (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- (suggestion) The chown advice alone does not finish the job when the owner bits lack rwx (for example 0555, as in the test), because the rerun then asks for `chmod u+rwx`. Name both steps when owner rwx is missing. Also, a `build/` once built with sudo gives one chown line per package; consider collapsing them — `src/repos_manifest/add_distro.py:633` (codex, gemini, Claude adversarial) (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- (suggestion) `os.chdir(system)` runs before `require_tools()`. `shutil.which("git")` searches relative PATH entries, unlike `find_program`, and `beside_python()` resolves a relative `sys.executable` against the cwd, so both now resolve against the system directory. Resolve the tools before the chdir, or skip relative PATH entries — `src/repos_manifest/add_distro.py:1229` (codex, Claude adversarial) (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)

## Integrated Review
**Status**: complete
**When**: 2026-12-10 17:12 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #35 at `1b8a452`
**Sources**: 2 (Local Review (Pre-Push) @ `40f6f34` (`1f62e7a` reviewed; fixed at `67d0dcb`), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

No pull-request reviews or conversation comments on PR 35. The `sources` helper returns no open local findings at this head: the pre-push round's must-fix was fixed and its 4 suggestions were deferred (ticked) by the fix pass, to one follow-up issue opened on merge.

Must-fix check: `unrecorded_layers` (`src/repos_manifest/add_distro.py:745`) now uses `os.path.isdir` for the entry and its `src/`; `os.path.isdir` catches OSError and answers False, so an unsearchable directory at the root no longer raises on Python 3.10 to 3.13. The test `test_an_unsearchable_directory_at_the_root_does_not_stop_the_move` (`tests/test_add_distro_flat.py:1144`) makes `Path.is_dir` raise for that directory and `os.stat` raise for its `src/`, which is what `os.path.isdir` calls at call time, so it exercises the real failure and would fail with the old `Path.is_dir` code. It passes locally (with its neighbours: 4 passed). The fix is correct.

CI at `1b8a452`: package pass, pre-commit pending, tests (matrix) skipped. This root's ci_wait is `never`.

### Findings
(none open)

### False positives
(none)

## Local Review
**Status**: complete
**When**: 2026-12-10 17:13 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #35 at `1b8a452`
**Depth**: Standard (reason: cold read, cross-model only: codex, per handoff)
**Must-fix**: 0 | **Suggestions**: 4

Codex reviewed the PR's title, URL and diff only (EXIT=0, complete). Codex rated findings 1 and 2 must-fix. The lead rates both as suggestions: each one questions a choice the PR made on purpose and tests (`test_a_repo_in_output_the_move_removes_is_not_checked`, `test_an_unsearchable_directory_at_the_root_does_not_stop_the_move`), not a defect in what the PR says it does.

### Findings
- [ ] (suggestion) The walk now skips the `build/`, `install/` and `log/` the move removes, so a repo there whose linked work tree is outside the system is deleted without a refusal. Commits made only in that work tree are lost with the repo's object store. Before this PR the move refused. One option: keep the skip, but still refuse for a linked work tree outside the removed output. — `src/repos_manifest/add_distro.py:410,419`
- [ ] (suggestion) `os.path.isdir(path / "src")` answers False when a directory at the root cannot be searched, so an unrecorded layer the user cannot search is left behind silently. The locked recheck works the same way. Either refuse such a directory or name it in a warning. — `src/repos_manifest/add_distro.py:745`
- [ ] (suggestion) The `sudo chown -R "$USER"` advice leaves the mode as it was, so a `0555` directory still blocks the move after the chown. The next run then names `chmod u+rwx`, which means two rounds. The advice could name both steps. — `src/repos_manifest/add_distro.py:635`
- [ ] (suggestion) In the resume path, `run.moving` is set after the marker is reread under the lock, outside any held block. A signal before that line reports "nothing was changed" while `moving.yaml` is still there. This predates the PR, which fixed only the fresh-move path. A test for the resume path would cover it. — `src/repos_manifest/add_distro.py:1142`

## Integrated Review
**Status**: complete
**When**: 2026-12-10 17:14 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #35 at `1b8a452`
**Sources**: 2 (Local Review @ `1b8a452` (codex cold read, approved; covers `2a1fcd2` via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

No pull-request reviews or conversation comments on PR 35. The cold read approved with 4 suggestions and no must-fix. Each was checked against the code at this head and holds. Under the manifest-work review level they are not fixed here: they go to the one follow-up issue opened on merge. Two repeat suggestions the `## Checkpoint` (17:11) already deferred; two are new.

CI at `1b8a452`: package success, pre-commit success, tests (matrix) skipped; none failed. This root's ci_wait is `never`.

### Findings
- [x] (suggestion, Local Review @ `1b8a452`) The walk skips the `build/`, `install/` and `log/` the move removes, so a repo there with a linked work tree outside the system is deleted without a refusal. Checked: `git_problems` skips an entry in `OUTPUT_DIRS` and prunes them below an unnamed layer's top. Already deferred in the Checkpoint (owner question) — `src/repos_manifest/add_distro.py:410,419` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion, Local Review @ `1b8a452`) `os.path.isdir(path / "src")` answers False for a directory at the root that cannot be searched, so an unrecorded layer there is left behind with no refusal or warning. Checked: `unrecorded_layers` drops it silently. New — `src/repos_manifest/add_distro.py:745` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion, Local Review @ `1b8a452`) The `sudo chown -R "$USER"` advice leaves the mode bits, so a `0555` directory still blocks the move and the rerun asks for `chmod u+rwx`. Checked: the advice names only chown. Already deferred in the Checkpoint — `src/repos_manifest/add_distro.py:635` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)
- [x] (suggestion, Local Review @ `1b8a452`) In the resume path `run.moving = move.adding` is set outside any `signals_held()` block, so a signal between the locked reread of `moving.yaml` and that line makes the stop handler report "nothing was changed" while the marker is there. Checked: line 1142 is unguarded; the same line is on `main` (1084), so it predates the PR, which guarded only the fresh-move path (978). New — `src/repos_manifest/add_distro.py:1142` (deferred: manifest-work rule: suggestions go to one follow-up issue, opened on merge)

### False positives
(none)

## Checkpoint
**Status**: complete
**When**: 2026-12-10 17:16 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: merge
**Decision**: merge

Owner, asked "Merge pull request 35 (Part 2, which closes issue 6), with F1 to F4 and the rest in one follow-up issue?": "Merge, F1 to follow-up (Recommended)". The deferred suggestions (F1 to F4 and the two from the pre-push round) are in follow-up issue #36. The Codex cold read ran at 2a1fcd2 and approved.
