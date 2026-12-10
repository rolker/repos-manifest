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
