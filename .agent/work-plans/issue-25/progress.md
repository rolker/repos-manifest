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
- [ ] (must-fix) The #7 line can read true while `add-distro` still drops arguments after `--`: `docs/design.md:2497` lists `--` for `init`, `sync` and `add-distro` as not built, but #7's body asks for `init` and `sync` only. Add `add-distro` to #7's scope (an issue comment) or name the gap in the roadmap — `docs/roadmap.md:32`
- [ ] (suggestion) "for every command" also covers `build`, which reads the resolved files and no manifest; "every command that reads a manifest" would match #1's scope (Codex) — `docs/roadmap.md:31`
- [ ] (suggestion) The design's unbuilt check for two names that a case-insensitive disk treats as one (`docs/design.md:2455`) has no line, deferral or issue; perhaps belongs in #6 or an ordinary issue rather than the roadmap — `docs/roadmap.md:30`
