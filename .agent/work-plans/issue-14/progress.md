---
issue: 14
---

# Issue #14 — Add a script that runs the tests unattended

## Local Review
**Status**: complete
**When**: 2026-12-08 12:10 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**PR**: #16 at `21fcc09`
**Depth**: Standard (reason: CI workflow changed, new unattended runner script; 3 files, +109)
**Must-fix**: 1 | **Suggestions**: 9

### Findings
- [x] (must-fix) Exit 137 is always read as the deadline: a SIGKILL from anything else (the OOM killer) exits 124; map 124/137 to 124 only when the deadline has passed (all three reviewers; reproduced on uutils timeout) — `tools/nightly.sh:78`
- [x] (suggestion) Every pip failure exits 4, but the project-command interface puts "a dependency the branch declares does not resolve, the build fails" under 2, so a broken pyproject on main never makes a finding; the issue asked for 4, so this is the owner's call — `tools/nightly.sh:90-91` (deferred: a pip failure is more often the network than the branch, and the issue asked for 4; listed for the owner's veto)
- [x] (suggestion) pytest exits 2-5 (interrupted, internal error, usage or conftest error, no tests collected) all become 1; 3-5 fit 2 (branch at fault) better — `tools/nightly.sh:96-98`
- [x] (suggestion) A usage error exits 2, which the interface reads as "branch at fault" and turns into a setup-or-build finding; a caller fault fits 4 better (header and README change with it) — `tools/nightly.sh:27,41`
- [x] (suggestion) uutils timeout's -k KILL reaches only the direct child, and timeout is in its own process group, so a grandchild that survives TERM (or colcon in its own session, build.py:454) outlives the script; the check's mark reaper covers most of it; consider a group KILL in stop() — `tools/nightly.sh:73` (deferred: the check's mark reaper stops what the script leaves; a process-group KILL is a later change)
- [x] (suggestion) -k 5 is fixed and starts at the deadline, so the run can end up to ~6 s past --deadline, and with a grace under 5 s the check's TERM lands first and the exit is 143, not 124; start TERM a few seconds early or shorten -k — `tools/nightly.sh:68,73`
- [x] (suggestion) The run writes into the copy: the editable install leaves src/repos_manifest.egg-info and pytest writes __pycache__ (PYTHONDONTWRITEBYTECODE=1 fixes the latter); the interface wants the copy to be the clone alone — `tools/nightly.sh:90,95` (deferred: the copy is removed after every run)
- [x] (suggestion) No preflight for colcon, cmake and git: with REPOS_MANIFEST_REQUIRE_COLCON=1, a missing one becomes "tests failed" (1) rather than an outside reason (4); a `command -v` check would fix it, and the README could name them as prerequisites — `tools/nightly.sh:93`
- [x] (suggestion) The pip cache lives in --out, which is new every run, so every night downloads everything again (more network exit 4s); the interface expects the script's own cache outside the work home — `tools/nightly.sh:89` (deferred: the work home is removed every run, so there is no lasting cache place without an absolute path)
- [x] (suggestion) A deadline with leading zeros is read as octal in $((...)); use $((10#$deadline - ...)), and clear a stale junit.xml at the start if --out is reused — `tools/nightly.sh:41,68,95` (deferred: only the first half fixed here (base 10); the interface always gives a new, empty --out, so no stale junit.xml)

## Implementation
**Status**: complete
**When**: 2026-12-08 12:13 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #16 at `9156aeb`
**Addressed**: Local Review at `21fcc09` (2026-12-08 12:10 -05:00)
**Commits**: 5b750ba, f8df9f2, b1cb59a, 35a8a31, cfce2de, 9156aeb

### Actions
- [x] (must-fix) 124/137 read as the deadline only once the cut has passed; a SIGKILL from outside before it exits 4 — `tools/nightly.sh:78`
- [x] pip failure stays 4 — `tools/nightly.sh:90-91` (deferred: more often the network than the branch, and the issue asked for 4; listed for the owner's veto)
- [x] pytest exits 3-5 become 2, an interrupted pytest (2) becomes 130 — `tools/nightly.sh:96-98`
- [x] a usage error exits 4; header and README exit-code sentence updated — `tools/nightly.sh:27,41`
- [x] process-group KILL — `tools/nightly.sh:73` (deferred: the check's mark reaper stops what the script leaves; a later change)
- [x] timeout gets left - 5 with -k 5, so KILL lands by the deadline; under 10 s left exits 124 before a step — `tools/nightly.sh:68,73`
- [x] writes into the copy — `tools/nightly.sh:90,95` (deferred: the copy is removed after every run)
- [x] colcon, cmake and git checked on PATH first; a missing one exits 4 naming it (README too) — `tools/nightly.sh:93`
- [x] pip cache outside the work home — `tools/nightly.sh:89` (deferred: the work home is removed every run, so there is no lasting cache place without an absolute path)
- [x] --deadline read as base 10 — `tools/nightly.sh:41,68` (stale junit.xml half deferred: the interface always gives a new, empty --out)

### Checks
- Hand tests (scratchpad clone): usage error exit 4 (missing --deadline, and non-numeric); deadline passed exit 124 before the first step; --deadline 09 exit 124 (no octal error); deadline reached mid-run (pytest) exit 124, 5 s before the deadline; TERM during pytest exit 143, no leftover processes; external SIGKILL of the timeout's child (pytest) exit 4; PATH without colcon exit 4 ("colcon is not on PATH").
- tests/test_documents.py: 11 passed. Full suite not run (the host runs it).

## Local Review
**Status**: complete
**When**: 2026-12-08 12:16 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**PR**: #16 at `fbdc49d`
**Depth**: Standard (reason: fix-round re-review, whole-diff tier Standard; scoped to the fix diff cef091e..fbdc49d per handoff)
**Must-fix**: 1 | **Suggestions**: 4

Round-1 findings: the must-fix (124/137 read as the deadline only after the cut; 137 before it exits 4) is resolved; pytest 3-5 to 2, usage error to 4, TERM 5 s early, PATH preflight and base-10 deadline are resolved. The four deferrals' reasons hold (pip failure as 4 stays the owner's call against the interface's exit 2; process-group KILL left to the check's mark reaper, but see the grace finding below; the copy and the work home are removed every run; --out is always new and empty).

### Findings
- [x] (must-fix) pytest exits 2 on a collection error (a test module that does not import, a syntax error), not only on an interrupt; mapping 2 to 130 turns a broken branch into "the test command exited 130" with no finding (it was 1 before this round). Map 2 to 2 (the script's INT trap already gives 130 for a real interrupt), and name collection errors among the exit-2 causes in the header and README (reproduced with pytest 9.0.2; all four reviewers) — `tools/nightly.sh:118`, `tools/nightly.sh:19-25`, `README.md:326-327`
- [x] (suggestion) The comment says a 124 or 137 before the cut exits 4, but only 137 does; a 124 before it falls through (pytest's step then exits 1). Reword the comment or make the code match — `tools/nightly.sh:68-69,88-97`
- [x] (suggestion) `now` is `date +%s`, rounded down, so timeout's KILL can land up to ~1 s after --deadline, not "at it"; use `$((left - 6))` or say "within a second" — `tools/nightly.sh:66-67,82-83`
- [x] (suggestion) On a forwarded TERM, timeout waits its -k 5 before KILL; with test_suite_grace under 5 the runner KILLs the script first and timeout and pytest outlive it (timeout is in its own process group). The process-group deferral covers this only if the mark reaper reaches them; a shorter -k on the stop path or a stated grace floor of 6 would close it — `tools/nightly.sh:54-60,83` (deferred: the nightly check's default grace is 10 s and this project sets none; the header now states the script needs at least 6 s after TERM)
- [x] (suggestion) shellcheck SC1087 (error) on `"$top[test]"`; write `"${top}[test]"` — `tools/nightly.sh:110`

## Implementation
**Status**: complete
**When**: 2026-12-08 12:19 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #16 at `c2e6e76`
**Addressed**: Local Review at `fbdc49d` (2026-12-08 12:16 -05:00)
**Commits**: c72c91b, 899f009, 31a72e5, c2e6e76

### Actions
- [x] pytest exit 2 (a collection error too) now exits 2, not 130; collection errors named among the exit-2 causes in the header and README; the 143 line no longer says an interrupted pytest gives 130 — `tools/nightly.sh:19-26,119`, `README.md:326-330`
- [x] A 124 or 137 before the cut now exits 4, as the comment says (a command that itself exits 124 can give a 124 before the cut); the exit-4 header line names it — `tools/nightly.sh:66-97`
- [x] timeout now runs for `left - 6`, so its KILL lands by the deadline although `date +%s` rounds down — `tools/nightly.sh:84-85`
- [x] `"${top}[test]"` (shellcheck SC1087) — `tools/nightly.sh:113`
- [x] timeout's 5 s KILL on a forwarded TERM against a grace under 5 — `tools/nightly.sh:28-29` (deferred: the nightly check's default grace is 10 s and this project sets none; the header now states the script needs at least 6 s after TERM)

### Checks
- Hand tests in the scratchpad, on a copy of the checkout: a test module with a broken import exits 2; TERM while pytest runs a 60 s test exits 143 and INT exits 130, no pytest left behind in either; no arguments exits 4; a deadline already passed exits 124.
- `tests/test_documents.py`: 11 passed. Full suite not run.
- shellcheck: SC1087 gone; only SC2329 (info) remains, on `stop`, which the traps call.

## Local Review
**Status**: complete
**When**: 2026-12-08 12:19 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #16 at `33761a6`
**Depth**: Standard (reason: round 3 convergence check per handoff; scoped to the round-2 review at 5a21193 and the fix diff 5a21193..33761a6 -- tools/ README.md; cross-model skipped (round-3 convergence check, per handoff))
**Must-fix**: 0 | **Suggestions**: 0

Round-2 findings: the must-fix is resolved (pytest 2, 3, 4 and 5 all exit 2; collection errors are named in the header and README; the 143 line no longer claims an interrupted pytest gives 130, and the INT trap still gives 130). The 124-before-cut comment now matches the code (any 124 or 137 before the cut exits 4). timeout runs for left - 6 with the cut at deadline - 6, so the KILL lands before the deadline despite date +%s rounding down. `${top}[test]` clears SC1087. The grace deferral carries the header line stating the 6 s minimum after TERM. The fix diff adds nothing beyond these.

Checks: shellcheck --severity=warning clean; on a scratchpad copy with a test module that imports a missing module, tools/nightly.sh exited 2 ("pytest could not run the tests (pytest exit 2)"). Full suite not run (the host runs it).

### Findings
- [ ] No issues found. LGTM.

## Integrated Review
**Status**: complete
**When**: 2026-12-08 12:20 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #16 at `b14f186`
**Sources**: 2 (Local Review @ `33761a6` (covers b14f186 via bookkeeping), CI rollup; no GitHub reviews or comments, no Copilot review requested)
**Cross-source confirmations**: 0
**CI**: pending

### Findings
No open findings. Three PR-mode Local Reviews: round 1 (`cef091e`/`21fcc09`) and round 2 (`fbdc49d`) findings are all fixed or deferred with reasons; round 3 (`33761a6`) approved with none. Deferred, recorded on the earlier entries, not open:
- pip failure exits 4, not 2 (the interface's "dependency does not resolve") — the owner's to confirm — `tools/nightly.sh`
- process-group KILL left to the nightly check's mark reaper — `tools/nightly.sh`
- the run writes egg-info and __pycache__ into the copy (the copy is removed after every run) — `tools/nightly.sh`
- pip cache inside the work home (no lasting place without an absolute path) — `tools/nightly.sh`
- stale junit.xml on a reused --out (the interface always gives a new, empty --out) — `tools/nightly.sh`
- a TERM grace under 6 s (the check's default is 10 s; the header states the 6 s minimum) — `tools/nightly.sh`

CI at triage: pre-commit in progress (run 48117040209); "tests" skipped on the pull_request event by design (`if: github.event_name == 'push'` in `.github/workflows/test.yml`). ci_wait is `never` for this project, so recorded as read.

### False positives

## Local Review
**Status**: complete
**When**: 2026-12-08 12:22 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**PR**: #16 at `4473100`
**Depth**: Deep (reason: cold read, cross-model only: codex, per handoff)
**Must-fix**: 2 | **Suggestions**: 2

### Findings
- [x] (must-fix) At the deadline or on TERM, timeout signals only its own process group; tool processes the tests start with start_new_session=True (tests/test_fetch_git.py:349,392) and the colcon sessions they spawn can outlive the run, so "stopped by the deadline" does not hold for the whole tree — `tools/nightly.sh:88` (deferred: the runner stops it: the nightly check marks every process the command starts through an environment variable a new session keeps, and TERMs then KILLs every marked process left after the command exits; the header now says a runner must stop what the run leaves behind)
- [x] (must-fix) A reused --out keeps an earlier run's junit.xml, which then reads as this run's result when venv, pip or a cut pytest fails before writing it; remove it at the start of each run — `tools/nightly.sh:118`
- [x] (suggestion) The git rev-parse for the log line runs before any deadline check and outside timeout; bound it or check the deadline first — `tools/nightly.sh:107`
- [x] (suggestion) Exit 4 ("outside the code") also covers branch-caused install failures such as broken pyproject.toml metadata; document that or tell them apart — `tools/nightly.sh:114`

## Implementation
**Status**: complete
**When**: 2026-12-08 12:25 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #16 at `4fb4b50`
**Addressed**: Local Review at `4473100` (2026-12-08 12:22 -05:00)
**Commits**: 6da8f74, fa050e1, b2d0980, 4fb4b50

### Actions
- [x] Remove `$out/junit.xml` at the start of each run, so a reused --out never shows an earlier result (6da8f74) — `tools/nightly.sh:118`
- [x] Bound the log line's `git rev-parse` with `timeout -k 2 10`; its failure prints "(commit unknown)" and the run goes on (fa050e1) — `tools/nightly.sh:107`
- [x] Header and README: exit 4 for a failed install can also come from the branch's own broken package metadata, which pip's error does not tell apart (b2d0980) — `tools/nightly.sh:114`
- [x] Processes in a session of their own can outlive a stop — `tools/nightly.sh:88` (deferred: the runner stops them: the nightly check marks every process the command starts through an environment variable a new session keeps, and TERMs then KILLs every marked process left after the command exits; 4fb4b50 adds a header line saying a runner must stop what the run leaves behind)

### Checks
- Hand tests in the scratchpad: a stale junit.xml in a reused --out, removed by a run cut before the venv (exit 124) and by a run with colcon not on PATH (exit 4); usage exit 4; deadline passed exit 124; `bash -n` clean.
- tests/test_documents.py: 11 passed. Full suite not run (the host's run).
- No script suite: the changed script has no workspace suite.

## Local Review
**Status**: complete
**When**: 2026-12-08 12:26 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #16 at `42d078e`
**Depth**: Deep (reason: round 2 convergence check per handoff; scope: the cold read at 3e4a2b3 and the fix diff 3e4a2b3..42d078e)
**Cross-model**: skipped (convergence check, per handoff: the cold read was the cross-model read)
**Must-fix**: 0 | **Suggestions**: 1

### Findings
- [ ] (suggestion) The bounded rev-parse can still hold off a TERM for up to 12 s (bash runs the trap only after the command substitution returns, and timeout's own process group is not reached by a group signal), more than the 6 s the header asks a runner to allow, and it is not checked against the deadline; `timeout -k 1 4` would keep it inside the 6 s — `tools/nightly.sh:114`

Checked: junit.xml removal (must-fix 2) resolved, runs before any exit path past argument parsing; README and header exit-4 wording (suggestion 2) resolved; header line for leftovers (must-fix 1) added and the deferral holds: background_checks.md's test-suite paragraph says every process the command starts carries TEST_SUITE_RUN_MARK and any left after it exits, one in a session of its own included, gets TERM then KILL; both start_new_session=True tests (tests/test_fetch_git.py:349,392) pass {**os.environ, ...}, so they keep the mark. bash -n and shellcheck --severity=warning clean. Full suite not run (host's run).

## Integrated Review
**Status**: complete
**When**: 2026-12-08 12:27 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #16 at `2b97fec`
**Sources**: 2 (Local Review @ `42d078e` (covers 2b97fec via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

### Findings
- [x] (suggestion, Local Review @ `42d078e`) The log-line `git rev-parse` runs under `timeout -k 2 10` inside a command substitution, so bash holds a TERM trap until it returns: up to 12 s, more than the 6 s the header asks a runner to allow before KILL, and it is not checked against the deadline. Use `timeout -k 1 4` so it fits inside 6 s — `tools/nightly.sh:114`

### False positives
None. No GitHub reviews or conversation comments on the PR (no Copilot review requested). CI at head: pre-commit pending, tests job skipped; recorded as read (ci_wait is never).

## Checkpoint
**Status**: complete
**When**: 2026-12-08 12:27 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (a one-line fix that makes the script keep its own stated 6 s promise; the owner chose to fix a suggestion of this size on PR #15)
**After**: findings
**Decision**: address

Fix the one open suggestion of the Integrated Review (70f5781): the log-line `git rev-parse` at tools/nightly.sh:114 runs under `timeout -k 2 10`, so a TERM can wait up to 12 s against the 6 s the header asks; use `timeout -k 1 4`.

## Implementation
**Status**: complete
**When**: 2026-12-08 12:28 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #16 at `ce222a9`
**Addressed**: Integrated Review at `2b97fec` (2026-12-08 12:27 -05:00)
**Commits**: ce222a9

### Actions
- [x] Log-line `git rev-parse` now runs under `timeout -k 1 4` (was `-k 2 10`), so a TERM waits at most 5 s, inside the 6 s the header asks a runner to allow — `tools/nightly.sh:114`

### Checks
- `bash -n tools/nightly.sh`: ok
- usage error (`--bogus`): exit 4
- deadline already passed: exit 124
- Full suite not run, per the host's direction; tools/nightly.sh has no suite of its own.

## Local Review
**Status**: complete
**When**: 2026-12-08 12:28 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #16 at `32d92af`
**Depth**: Deep (reason: round 3 convergence check per handoff; scope: the Integrated Review finding at 70f5781 and the fix diff 42d078e..32d92af -- tools/)
**Cross-model**: skipped (round-3 convergence check, per handoff)
**Must-fix**: 0 | **Suggestions**: 0

### Findings
- [ ] No issues found. LGTM.

Checked: tools/nightly.sh:114 now runs `timeout -k 1 4`, so the command substitution holds a TERM trap for at most 5 s (TERM at 4 s, KILL 1 s later), inside the 6 s the header asks a runner to allow; the traps are set (lines 71-73) before line 114. A stall there cannot overrun the deadline: the first run() rechecks the time left and exits 124 with under 10 s. The fix diff touches only that line (plus progress.md). bash -n and shellcheck --severity=warning clean. Full suite not run (host's run).

## Integrated Review
**Status**: complete
**When**: 2026-12-08 12:29 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #16 at `770e914`
**Sources**: 2 (Local Review @ `32d92af` (covers 770e914 via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

### Findings
None open. The one open finding of the Integrated Review at `2b97fec` (log-line `git rev-parse` could hold off a TERM for up to 12 s) is fixed in ce222a9: `tools/nightly.sh:114` now runs `timeout -k 1 4`, at most 5 s, inside the 6 s allowance; confirmed against the code here and by the Local Review at `32d92af` (approved, no findings). The Local Review at `42d078e` that first raised it is stale (code changed since) and its one finding is that same suggestion, now closed.

### False positives
None. No GitHub reviews or conversation comments on the PR (no Copilot review requested). CI at head: pre-commit pending, tests job skipped; recorded as read (ci_wait is never).

## Checkpoint
**Status**: complete
**When**: 2026-12-08 12:32 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: merge
**Decision**: merge

The owner answered "Merge after the run passes": merge once the full suite run through tools/nightly.sh at 42d078e (the final code but the one-line log bound in ce222a9) passes; then switch the nightly check on for the project.
