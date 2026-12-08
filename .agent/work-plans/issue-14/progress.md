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
- [ ] (suggestion) Every pip failure exits 4, but the project-command interface puts "a dependency the branch declares does not resolve, the build fails" under 2, so a broken pyproject on main never makes a finding; the issue asked for 4, so this is the owner's call — `tools/nightly.sh:90-91`
- [x] (suggestion) pytest exits 2-5 (interrupted, internal error, usage or conftest error, no tests collected) all become 1; 3-5 fit 2 (branch at fault) better — `tools/nightly.sh:96-98`
- [x] (suggestion) A usage error exits 2, which the interface reads as "branch at fault" and turns into a setup-or-build finding; a caller fault fits 4 better (header and README change with it) — `tools/nightly.sh:27,41`
- [ ] (suggestion) uutils timeout's -k KILL reaches only the direct child, and timeout is in its own process group, so a grandchild that survives TERM (or colcon in its own session, build.py:454) outlives the script; the check's mark reaper covers most of it; consider a group KILL in stop() — `tools/nightly.sh:73`
- [x] (suggestion) -k 5 is fixed and starts at the deadline, so the run can end up to ~6 s past --deadline, and with a grace under 5 s the check's TERM lands first and the exit is 143, not 124; start TERM a few seconds early or shorten -k — `tools/nightly.sh:68,73`
- [ ] (suggestion) The run writes into the copy: the editable install leaves src/repos_manifest.egg-info and pytest writes __pycache__ (PYTHONDONTWRITEBYTECODE=1 fixes the latter); the interface wants the copy to be the clone alone — `tools/nightly.sh:90,95`
- [x] (suggestion) No preflight for colcon, cmake and git: with REPOS_MANIFEST_REQUIRE_COLCON=1, a missing one becomes "tests failed" (1) rather than an outside reason (4); a `command -v` check would fix it, and the README could name them as prerequisites — `tools/nightly.sh:93`
- [ ] (suggestion) The pip cache lives in --out, which is new every run, so every night downloads everything again (more network exit 4s); the interface expects the script's own cache outside the work home — `tools/nightly.sh:89`
- [x] (suggestion) A deadline with leading zeros is read as octal in $((...)); use $((10#$deadline - ...)), and clear a stale junit.xml at the start if --out is reused — `tools/nightly.sh:41,68,95` (deferred: only the first half fixed here (base 10); the interface always gives a new, empty --out, so no stale junit.xml)
