---
issue: 25
---

# Issue #25 — Rewrite the roadmap for a standalone released tool

## Checkpoint
**Status**: complete
**When**: 2026-12-08 15:40 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: publish
**Decision**: publish

The draft (PR #31) was written by hand during the design discussion on this issue, with no review-loop timeline. Asked how PR #31 should reach the merge question, the owner chose: "One review, then merge Q (Recommended)": one code review of the roadmap diff, findings fixed, then the merge question; issue review and plan review are skipped for this pull request only.

## Local Review
**Status**: complete
**When**: 2026-12-08 15:43 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**PR**: #31 at `5c83f0f`
**Depth**: Standard (reason: 56 changed lines in docs/roadmap.md, a governance file; one round and no cold read, per the repository manifest's lighter review level)
**Must-fix**: 1 | **Suggestions**: 2

Verified: `sitrep_checks.sh --root <worktree> --roadmap docs/roadmap.md` reads 11 of 23 lines true, 6 deferrals unchecked (0 due), and no line without a check, as the PR body says. Every cited issue exists and matches its line (#1-#7, #17, #26-#30, rolker/agent_workspace#569 closed). The line order, the acceptance case, the trials sentence and the deferrals match the owner's decisions on issue 25. CI: package and pre-commit pass. Static analysis: no profile for `.md`. Reviewers: Claude adversarial (fresh subagent), Gemini and Codex (both completed); their wording, order and acceptance-case findings were dropped as the owner's decided text.

### Findings
- [x] (must-fix) The #7 line can read true while `add-distro` still drops arguments after `--`: `docs/design.md:2497` lists `--` for `init`, `sync` and `add-distro` as not built, but #7's body asks for `init` and `sync` only. Add `add-distro` to #7's scope (an issue comment) or name the gap in the roadmap — `docs/roadmap.md:32`
- [x] (suggestion) "for every command" also covers `build`, which reads the resolved files and no manifest; "every command that reads a manifest" would match #1's scope (Codex) — `docs/roadmap.md:31`
- [x] (suggestion) The design's unbuilt check for two names that a case-insensitive disk treats as one (`docs/design.md:2455`) has no line, deferral or issue; perhaps belongs in #6 or an ordinary issue rather than the roadmap — `docs/roadmap.md:30` (deferred: owner, 2026-12-08: deferred to one follow-up issue, opened on merge)

## Checkpoint
**Status**: complete
**When**: 2026-12-08 16:10 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: publish
**Decision**: address

Answers to the review's findings (owner, 2026-12-08):
- F1 (must-fix, docs/roadmap.md:32, #7 line and add-distro's arguments after `--`): "Yes, add it to issue 7". The host posts a signed comment on #7 that adds add-distro to its scope, matching docs/design.md. The #7 roadmap line names add-distro too.
- F2 (suggestion, docs/roadmap.md:31): "F2 now": "for every command" becomes "for every command that reads a manifest".
- F3 (suggestion, the case-insensitive name check on the real destination): deferred to one follow-up issue, opened on the owner's merge.
After the one fix pass there is no second review round (the lighter review level for manifest work); the next step is the merge question.

## Implementation
**Status**: complete
**When**: 2026-12-08 16:11 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #31 at `6e9a47a`
**Addressed**: Local Review at `5c83f0f` (2026-12-08 15:43 -05:00)
**Commits**: 369b8fa, 526cc2a, 6e9a47a

### Actions
- [x] (must-fix, F1) The #7 line now names `init`, `sync` and `add-distro` for arguments after `--`, per the owner's decision to add `add-distro` to #7 (host's comment on #7) — `docs/roadmap.md:32`
- [x] (suggestion, F2) The #1 line reads "for every command that reads a manifest" — `docs/roadmap.md:31`
- [x] (suggestion, F3) The case-insensitive name check — `docs/roadmap.md:30` (deferred: owner, 2026-12-08: deferred to one follow-up issue, opened on merge)

### Checks
- `sitrep_checks.sh --root <worktree> --roadmap <worktree>/docs/roadmap.md`: `lines 11/23 deferrals 0/6`; every one of the 23 lines has a check (none without one).
- No script changed, so no suite ran; pre-commit hooks passed on each commit.

## Checkpoint
**Status**: complete
**When**: 2026-12-08 16:11 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (manifest-work rule: fix pass, no second round)
**After**: publish
**Decision**: publish

The one fix pass (Implementation at 79bbc7f) fixed F1 and F2 as the owner directed. It is not sent to a second review round. The suggestion deferred to the follow-up issue on merge:
- F3: the design's unbuilt check for two names that a case-insensitive disk treats as one (docs/design.md:2455) has no line, deferral or issue; it may belong in #6 or an ordinary issue rather than the roadmap (docs/roadmap.md:30).

## Integrated Review
**Status**: complete
**When**: 2026-12-08 16:12 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #31 at `752a062`
**Sources**: 2 (Local Review @ `5c83f0f` with its fix pass at `79bbc7f`, CI rollup at `79bbc7f`)
**Cross-source confirmations**: 0
**CI**: pending

The PR has no reviews and no conversation comments. The fix pass matches the owner's directions in the Checkpoint of 16:10: F1, the #7 line names `init`, `sync` and `add-distro` (`docs/roadmap.md:32`), and the signed comment on #7 (2026-12-08 21:10 UTC) adds `add-distro` to its scope; F2, the #1 line reads "for every command that reads a manifest" (`docs/roadmap.md:31`). F3 stays deferred to one follow-up issue, opened on merge. The diff since the review touches only those two lines and this timeline. No second review round, and no cold read, under the lighter review level for manifest work. CI at `79bbc7f`: package and pre-commit pending, tests skipped; this root's ci_wait is `never`, so the value is recorded as read.

### Findings

### False positives

## Checkpoint
**Status**: complete
**When**: 2026-12-08 16:34 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: merge
**Decision**: merge

Owner, asked "Merge pull request 31 (the roadmap rewrite)?": "Merge (Recommended)". The deferred suggestion F3 (the case-insensitive name check) is in follow-up issue #32. No cold read: the pull request changes no code (manifest-work rule).
