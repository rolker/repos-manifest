---
issue: 1
---

# Issue #1 — repos-manifest: the resolver reads the format in the spec

## Issue Review
**Status**: complete
**When**: 2026-12-10 19:14 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)

**Issue**: #1

### Scope Assessment

**Well-scoped?** Yes, now. Most of the issue's original list is built and gone (see "What is left"). What remains is three readers: the URL form and the git form for `base`, and the URL form for the manifest itself, plus `show` taking the git form. One pull request is feasible; two (git `base` and `show`, then URL) fits the owner's condition below.
**Right repo?** Yes. Paths are now `src/repos_manifest/` and `docs/` here; the body's `tools/repos-manifest/...` paths and the `agent_workspace` adapter items (#499-#503, the adapter route, `test_ros2_colcon.sh`) do not apply to this repo.
**Serves**: the roadmap line "`base` and the manifest itself can be given as a path, a URL, or a file in a git repo, for every command that reads a manifest (#1)"; design section `docs/design.md` "Where the manifest comes from" (the repo has no goals file beyond the roadmap).
**Design picture?** Changes `docs/design.md` "Where the manifest comes from" and the `base`/location statements, and `docs/spec.md` "Locations", whose last paragraph says the tools refuse a URL and the git form in `base`, and the git form for `resolve`, `validate` and `show`. Both paragraphs become false as this lands and are updated in the same pull request. No change to how the parts fit.
**Dependencies**: none open. The git reader (`fetch.py`, `location.py`, `GitLocation`) is built.

**What is left, checked against the code.**
- Built: a manifest read from a file in a git repo, for `init`, `sync`, `add-distro` and system config (`fetch.py`, `location.py`, `system.py:924` via `parse_git_manifest`); a path-form `base`, chain order, each manifest once, cycle error, 64-manifest cap (`base.py`); path-form `show`, `resolve`, `validate`.
- Not built: a `base` that is a URL or a git location (`base.py` reads paths only; `parse_git_manifest` refuses `base` in a git-read manifest; `manifest.py:39` text says so); the manifest itself as an http(s) URL anywhere (`location.is_path` classifies it but nothing reads it); `show` with `--manifest-ref`/`--manifest-path` (`cli.py` show parser takes `manifest` as a path only); `resolve` and `validate` with the git form (the spec's last paragraph says they refuse it).
- The relative-path rule needs a decision for a `base` path inside a manifest that was read from a URL or a git repo (the spec defines "from the directory of the manifest that names it" for local files only; a git `path` may not contain `..`).

### Principle Alignment

| Principle | Status | Notes |
|---|---|---|
| Keep one current design | Action needed | Update `docs/spec.md` "Locations" last paragraph, `docs/design.md` "Where the manifest comes from", the `base.py` module docstring and the `manifest.py`/`base.py` refusal messages in the same pull request that changes what they say. |
| Ask about what matters | Action needed | The owner's condition of 2026-11-30 applies to the http(s) part: before it is planned, list every behaviour beyond fetching the file at the URL and reading it, with where it came from, and build only what he keeps. The git part has no such condition. |
| Only what's needed | Watch | Reuse `fetch.py`'s git read (transport allow-list, no prompts, no hooks) for a git `base`; do not add a second clone path. A parent cache is not wanted (the spec drops it). |
| Verify before claiming | Watch | The issue body's "Acceptance" and "Remove" lists are done or belong to another repo; the plan should restate acceptance as the three items above so the roadmap check (`gh-issue 1 closed`) is not read against the old list. |

### ADR Applicability

| ADR | Triggered | Notes |
|---|---|---|
| Workspace ADRs | Not applicable in this repo | The repo has no ADR directory; the roadmap and `docs/design.md` are the governance documents. |

### Consequences

- `docs/spec.md` "Locations", `docs/design.md`, `docs/roadmap.md` (the line closes with the issue), `CHANGELOG.md`.
- Tests: `base` as a git location (local and `file://` repos), a git `base` in a git-read manifest, the cycle and each-once rules across locations (identity of a git manifest: url, version, path), a URL reader against a local test server, `show` with the git options, every refusal in "Reading a manifest before using it" for the new forms (credentials in a URL, redirect to another transport, size limit, invisible characters).
- The two readers should share the safety checks of `fetch.py` (timeouts, size, transport).

### Recommendations

- Split the work: pull request A, the git form for `base` (and in a git-read manifest) and `show` (and `resolve`/`validate`) taking the git form; pull request B, the http(s) URL form, planned only after the owner has kept or dropped each extra behaviour.
- Before planning the URL part, list for the owner each behaviour beyond fetching and reading, with its source: redirects (which transports, how many), size limit, timeout, credentials in the URL, `http` versus `https`, proxy and certificate handling, a cache (the spec says none), how a relative `base` in a URL-read manifest resolves, how a URL is named in provenance comments and errors (masked).
- Decide and record in the plan, without guessing: the identity of a manifest for "each read once" and "builds on itself" across forms (git: url, version, path; URL: the URL as written); where a relative `base` path in a git- or URL-read manifest points (refuse, or resolve against the same repo or URL); the commit read, shown in provenance as `init` already does for the git form.
- Say in the plan which of the three readers `resolve`, `validate`, `show`, `init`, `sync` and `add-distro` each take, so the roadmap's "every command that reads a manifest" is checkable.

### Actions
- [ ] Update `docs/spec.md` "Locations" last paragraph, `docs/design.md` "Where the manifest comes from", the `base.py` module docstring and the `manifest.py`/`base.py` refusal messages in the same pull request that changes what they say.
- [ ] The owner's condition of 2026-11-30 applies to the http(s) part: before it is planned, list every behaviour beyond fetching the file at the URL and reading it, with where it came from, and build only what he keeps. The git part has no such condition.
- [ ] Split the work: pull request A, the git form for `base` (and in a git-read manifest) and `show` (and `resolve`/`validate`) taking the git form; pull request B, the http(s) URL form, planned only after the owner has kept or dropped each extra behaviour.
- [ ] Before planning the URL part, list for the owner each behaviour beyond fetching and reading, with its source: redirects, size limit, timeout, credentials in the URL, `http` versus `https`, proxy and certificate handling, a cache, how a relative `base` in a URL-read manifest resolves, how a URL is named in provenance and errors.
- [ ] Decide and record in the plan, without guessing: the identity of a manifest for "each read once" and "builds on itself" across forms; where a relative `base` path in a git- or URL-read manifest points; the commit read, shown in provenance as `init` already does for the git form.
- [ ] Say in the plan which of the three readers `resolve`, `validate`, `show`, `init`, `sync` and `add-distro` each take, so the roadmap's "every command that reads a manifest" is checkable.

## Checkpoint
**Status**: complete
**When**: 2026-12-10 19:14 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (the Actions change no scope: a split into two parts, docs updated with the code, and the owner's own recorded condition for the URL part kept)
**After**: issue-actions
**Decision**: proceed

Proceed with Part A only: the git form for `base` (also inside a manifest read from git), and `show`, `resolve` and `validate` taking the git form; docs/spec.md "Locations", docs/design.md "Where the manifest comes from", the base.py docstring and the refusal messages updated in the same pull request. The plan names which forms each command takes, and decides (stating its reasons, for the owner's veto) the identity of a manifest for "each read once" and the cycle check across forms, where a relative `base` in a git-read manifest points, and the commit shown in provenance. Part B, the http(s) URL form, is not planned until the owner has kept or dropped each behaviour beyond fetching and reading the file (his condition of 2026-11-30, recorded in the issue's comment "Added from rolker/agent_workspace#499"). Part A says "Part of #1", not "Closes".

## Plan Authored
**Status**: complete
**When**: 2026-12-10 19:40 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-1/plan.md` at `ab140bb`

Plan for Part A only: a git `base` (also in a git-read manifest) and the git form for `resolve`, `validate` and `show`, reusing `fetch.py` through a one-clone-per-repo `open_repo`. Decides identity (url, version, path), relative `base` in-repo at the same commit, commit shown in provenance, and no `fetch_from` on `base`, for the owner's veto. Part B (http(s) URL) is named and left unplanned until the owner keeps or drops each extra behaviour. PR will say "Part of #1".

## Plan Review
**Status**: complete
**When**: 2026-12-10 20:02 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: needs-work

**Issue**: #1 — repos-manifest: the resolver reads the format in the spec
**Plan**: `.agent/work-plans/issue-1/plan.md` at `ab140bb`
**Branch**: `feature/issue-1`

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | Part A only (git `base`, git-read manifest's `base`, git form for `resolve`/`validate`/`show`); about 10 source/doc files plus tests; one PR. Part B left unplanned, PR says "Part of #1". |
| Issue alignment | Good | Restates acceptance for this repo; command-by-form table answers the issue review's "which reader each command takes"; identity, relative `base` and commit are decided with reasons. Serves: the roadmap line "`base` and the manifest itself can be given as a path, a URL, or a file in a git repo, for every command that reads a manifest (#1)"; `docs/design.md` "Where the manifest comes from" (no goals file beyond the roadmap). |
| File targeting | Good | Right modules; `add_distro.py` hunk sequenced after #36. `combine.py` flagged to check. |
| Consequences | Needs work | Missing doc consequences: spec "How manifests combine" identity paragraph ("A manifest is known by its location: for a path ...") gains the git rule; design "Where repos are fetched from" sentence "the last waits until a parent is read from git" must change whichever way decision 4 goes; design "What is built" (`base` read only when it names paths). |
| Principle alignment | Concern | Decision 4 departs from a rule `docs/design.md` already states (finding 1). Otherwise minimal: one clone path, no cache, no url normalisation. |
| ADR compliance | Good | No ADR directory in this repo; not applicable. |
| ROS conventions | N/A | Not a ROS package change. |

### Findings

1. **[Principle alignment / owner]** — Decision 4 (`fetch_from` does not apply to a git `base`) contradicts `docs/design.md` "Where repos are fetched from": "The rule applies ... to a parent manifest that is named as a file in a git repo; the last waits until a parent is read from git". The design already settled this, and Part A is the change it was waiting for. Without it a field machine with `fallback: false` and no public access cannot read a git `base` that names the public host, the design's main `fetch_from` case. The plan presents this as a silent-spec choice; it is not. Either implement it (each git `base` read through `fetch_from.manifest_location` in system commands; `resolve`/`validate` read no `config.yaml`), or get the owner's explicit deferral and change that design sentence in this PR. This is the one decision the plan should not settle itself.
2. **[Issue alignment]** — Decision 1 (identity `(url, version, path)`, `published` ignored) is a sound extension of the spec's "known by its location" and needs no network. Tie it to finding 1: with `fetch_from`, say whether identity is the published or the read location (the published one keeps cycle detection independent of the machine). Record the rule in the spec's identity paragraph, not only in design. Part B should use the URL as written, consistent with this.
3. **[Issue alignment]** — Decision 2 (relative `base` in a git-read manifest resolves in the same repo, same commit, from the naming manifest's directory) follows the spec's rule and matches the owner's B4 (relative `base` taken from where the manifest was read). Two points for consistency with Part B: the plan refuses an absolute path from a git-read manifest; Part B's plan should state its own answer for an absolute path in a URL-read manifest (host root, or refused) so the two rules read as one. The joined path must be normalised before the spec's "no `..`" check on a location `path`, as the plan implies; make that explicit in tests (already listed).
4. **[Consequences]** — Decision 3 (commit in provenance, including the resolved files' head comment) changes the documented label `url  version  path` and output files whenever a branch moves. The plan already gives the implementer the check and a veto path. Note: `output.strip_head_comment` exists but nothing in `src/` calls it, so the implementer should confirm how `sync`/`status` compare outputs rather than assume the head comment is ignored. Not a design conflict; a reasonable owner veto point, no blocker.
5. **[Consequences]** — `open_repo` holds clones across a run. State in design whether the 60 s no-terminal limit is per clone-and-read or per run (Part B's kept 60 s limit applies per fetch; the git form should read the same), and that cleanup on a stop signal covers every open clone. 1 MiB and 60 s already match Part B's kept limits; no conflict found.

### Summary

The plan is well structured and Part A's choices do not conflict with Part B's kept behaviours; decision 2 matches B4. One blocker: decision 4 reverses a rule the design already states (`fetch_from` applies to a git-read parent) and needs the owner's call or the implementation. Small doc consequences are missing.

### Recommended Actions

- [ ] Ask the owner on decision 4: implement `fetch_from` for a git `base` in Part A (as `docs/design.md` "Where repos are fetched from" says), or defer and change that design sentence in this PR.
- [ ] Decide whether a git manifest's identity uses the published or the read location when `fetch_from` applies, and record the identity rule in `docs/spec.md` "How manifests combine".
- [ ] Add to step 8: spec identity paragraph, design "Where repos are fetched from" sentence, design "What is built" `base` statement.
- [ ] Say in design whether the 60 s limit is per clone or per run under `open_repo`, and that stop-signal cleanup covers all open clones.
- [ ] Note for Part B's plan: state the absolute-path rule for a URL-read manifest alongside the relative rule, mirroring decision 2.

## Checkpoint
**Status**: complete
**When**: 2026-12-10 20:00 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (the review's findings are settled by docs/design.md; first host revise)
**After**: plan
**Decision**: revise

Revise for the Plan Review at c901e42.
- Decision 4 is not open: docs/design.md "Where repos are fetched from" (line 2116) says the rule applies "to a parent manifest that is named as a file in a git repo; the last waits until a parent is read from git". Part A is that change, so Part A implements it: a git `base` is read through fetch_from in the system commands, messages name the URL read and the published one, and the design sentence's "waits until" clause goes.
- Say whether identity uses the published or the read location when fetch_from applies (the published one, consistent with config.yaml keeping the published location, unless the plan finds a reason otherwise), and put the identity rule in docs/spec.md "How manifests combine".
- State whether the 60 s limit is per clone or per run, and that cleanup on a stop signal covers every open clone.
- Check how sync and status compare output files before relying on a changed head comment being harmless (output.strip_head_comment is not called in src/).
- Add to step 8 the spec identity paragraph, the fetch_from sentence and the `base` statement under "What is built" in docs/design.md.
- Part B note: its plan states what an absolute path means in a URL-read manifest.

## Plan Authored
**Status**: complete
**When**: 2026-12-10 20:20 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-1/plan.md` at `691ddba`

Revision for the Plan Review at c901e42. `fetch_from` now applies to a git `base` (as design line ~2116 says), through `manifest_location` and a `place` hook; identity is the published location, recorded in spec "How manifests combine". The 60 s limit is per clone and stop-signal cleanup covers every open clone. Checked: `sync` rewrites outputs without comparing and `status` reads none, so the head-comment commit is harmless. Added the spec identity and design `fetch_from`/"What is built" doc updates, a merge note for issue 36 (`fetch.py`:261), and Part B's four kept behaviours (owner, 2026-12-10: 1 MiB, 60 s, 5 redirects with no https-to-http downgrade, relative `base` against the URL).

## Plan Review
**Status**: complete
**When**: 2026-12-10 20:24 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: ready

**Issue**: #1 — repos-manifest: the resolver reads the format in the spec
**Plan**: `.agent/work-plans/issue-1/plan.md` at `691ddba`
**Branch**: `feature/issue-1`

Second review, of the revision for the Plan Review at c901e42 and the host Checkpoint after it.

### Prior items

| Item (c901e42 review / Checkpoint) | Resolved? |
|---|---|
| Decision 4: `fetch_from` applies to a git `base` (design "Where repos are fetched from") | Yes. Decision 4 is now settled by the design and implemented through `manifest_location` and a `place` hook; the "waits until" clause is deleted in step 8; tests are listed. |
| Identity under `fetch_from`: published or read location; rule in spec "How manifests combine" | Yes. Published location (decision 1), with the reason; the spec identity paragraph (~366) is in step 8. |
| 60 s per clone or per run; stop-signal cleanup covers every open clone | Yes. Per clone, bounded by the 64 cap; every registered clone is removed on a stop signal, with a test; recorded in design. |
| Check how `sync`/`status` compare outputs (`strip_head_comment` unused in src) | Yes. Checked: `sync` rewrites through `write_output` and compares nothing, `status` reads no output file. Confirmed here: `strip_head_comment` has no caller in `src/`. |
| Step 8 additions: spec identity paragraph, design `fetch_from` sentence, design "What is built" `base` statement | Yes, all three, plus the git-form paragraph (~604). |
| Part B note: absolute path in a URL-read manifest | Yes ("Part B starting point"). |

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | Part A only; one PR; "Part of #1". Part B stays unplanned until the owner answers the rest of his keep/drop list. |
| Issue alignment | Good | Acceptance restated; the command-by-form table answers the issue review. Serves: the roadmap line "`base` and the manifest itself can be given as a path, a URL, or a file in a git repo, for every command that reads a manifest (#1)"; `docs/design.md` "Where the manifest comes from" (no goals file beyond the roadmap). |
| File targeting | Good | Checked against the code: `read_recorded_manifest` (`system.py` ~944) holds the `manifest_location` call; `parse_git_manifest` (`base.py:43`, `system.py:924`); `_BASE_PATH_ONLY` (`manifest.py:37`); `add_distro.py` ~499 `part.base` loop; `combine.merge_parts` `bases`; `check_git_location` in `location.py` (also used by `system.py:324`). |
| Consequences | Good | The table covers the type change, the head comment, `read_git_file` internals, the docs and the issue 36 merge (`fetch.py` ~261 bare `"git"`; `open_repo` goes through `_git` and adds no new bare call). |
| Principle alignment | Good | Docs change with the code; one clone path; no cache or URL normalisation; the remaining choices (1, 3) are listed for the owner's veto. |
| ADR compliance | Good | No ADR directory in this repo; not applicable. |
| ROS conventions | N/A | Not a ROS package change. |

### Findings

All are small and for the implementer; none blocks.
1. **[Consequences]** `manifest_location`'s messages say "the manifest's repo". If it is reused for a `base` as is, a `base` error would say the wrong thing. Give it a wording parameter, or wrap it, so the `FetchFromError` names the `base` entry and the manifest that holds it, as decision 4 says.
2. **[Issue alignment]** Under `fetch_from`, state the identity of a *relative* `base` in a git-read manifest: the published url of the naming manifest, its version and the joined path. Decision 1 implies this but does not say it. The open-repo key `(url, version)` is the effective one.
3. **[Issue alignment]** Step 9 has the test "commit shown, and unchanged when a branch moves between two runs". When the branch moves, the commit changes. The test presumably means the label and identity stay the same while the commit shown changes. Word the test that way.
4. **[Principle alignment]** "Design Picture" names only two sections, but step 8 also changes spec "How manifests combine", design "Where repos are fetched from" and "What is built". List them so that section matches step 8.

### Summary

Every item from the first review and the Checkpoint is resolved, and the claims checked against the code hold. The plan is ready for implementation. Decisions 1 and 3 remain open to the owner's veto, as the plan lists them.

### Recommended Actions

- [ ] While implementing: give the `base` its own wording in the `fetch_from` error (finding 1).
- [ ] State the identity of a relative `base` under `fetch_from` in the design text (finding 2).
- [ ] Word the commit test as "label unchanged, commit changes" (finding 3).
- [ ] List all changed sections in "Design Picture" (finding 4).

## Checkpoint
**Status**: complete
**When**: 2026-12-10 20:02 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (second plan review ready; its four findings are directions for the implement pass)
**After**: plan
**Decision**: proceed

Directions for the implement pass, from the Plan Review at 67c8153:
- Give manifest_location a wording parameter (or a wrapper) so a base's errors do not say "the manifest's repo".
- A relative base in a git-read manifest under fetch_from is identified by the published url of the manifest that names it, its version and the joined path.
- The provenance test checks that the label and identity stay the same while the commit shown changes when a branch moves.
- Design Picture lists every doc section step 8 changes.
Decisions 1 (identity: two spellings of one file are read twice) and 3 (commit in the output head comments) stay listed for the owner's veto at the merge question.

## Implementation
**Status**: complete
**When**: 2026-12-10 20:21 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Branch**: feature/issue-1 at `be77d72`

Part A (the git form) as planned, with the four Checkpoint directions:
- `fetch.py`: `open_repo(location, env)` context + `OpenRepo.read(path)` / `.commit()` (12 hex); `read_git_file` is a one-read use of it (its tests unchanged). 60 s per clone; every open clone is removed on exit or stop signal (base.py holds them in one ExitStack). No new bare `"git"` call; the issue 36 call site was left as it was.
- `manifest.py`: `base` accepts a mapping of `url`, optional `version` and `path` (unknown or missing key refused, values through `check_git_location`); a URL is still refused ("a URL is not read yet"). `Manifest.commits` and `with_commit`.
- `location.py`: `identity()`: a real path, or `("git", published url, version, path)`.
- `base.py`: path, relative-in-repo and git-mapping bases; each manifest read once, the cycle error and the 64 cap hold across forms; one clone per (url, version); `load_git_manifest` replaces `parse_git_manifest`; a `place` hook for `fetch_from`. A relative `base` in a git manifest is known by the naming manifest's published url, its version and the joined path (direction 2); absolute paths and paths that escape the repo are refused.
- `fetch_from.manifest_location` gains a `what` wording parameter (direction 1), so a `base` error reads "`<named>`: `<manifest>`: base[i]: the repo '...' gives no name..."; `system.fetch_from_place` builds the hook for `read_recorded_manifest` and for `init --fetch-from`.
- `cli.py`: `--manifest-ref` and `--manifest-path` on `resolve`, `validate` and `show` (init's helper `init.manifest_location`, with a command name); `validate` prints `<label>: valid`; `show` in a system refuses the options when no manifest is given.
- Commit shown (decision 3) in `show`'s manifest and base lines, `validate`'s `base:` lines and the output head comments; status and messages unchanged. The test checks that the label and the identity stay the same while the commit shown changes when a branch moves (direction 3).
- `add_distro.py`: one hunk that skips a git `base` in `base_problems`.
- Docs: spec "Locations" and "How manifests combine" (identity); design "Where the manifest comes from", "show", "resolve" head comment, "Where repos are fetched from", "What is built"; CHANGELOG. The plan's Design Picture now lists every section (direction 4).
- Under `fetch_from`, labels stay `GitLocation.label()` (read url plus "(fetch_from, for <published>)"), as the system's manifest already was; identity uses the published url.

Tests:
- New `tests/test_base_git.py`, plus updated `test_base_reading.py`, `test_fetch_git.py` and `test_manifest_in_git.py` (the old refusals and the head and show lines with the commit): `PYTHONPATH=src:tests python3 -m pytest -q` on those files and on test_cli, test_show, test_fetch_from, test_url_messages, test_output, test_init_refusals and test_documents. Result: 553 collected; every one passed except the 2 environmental failures below.
- Whole suite `PYTHONPATH=src:tests python3 -m pytest -q`: **2 failed, 2296 passed in 836.81s**. The 2 failures are `test_cli.py::test_version_prints_the_installed_version_alone` and `test_an_uninstalled_source_tree_has_a_placeholder_version`. They need the package installed (no metadata under PYTHONPATH) and fail the same way at the previous HEAD, so this change did not cause them.
- Pre-commit hooks (black, flake8 and the others) passed on commit.

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-10 20:45 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**Branch**: feature/issue-1 at `cc2ea28`
**Base**: main
**Depth**: Deep (reason: 1490+/182- across 21 files; git transport and new trust boundary)
**Must-fix**: 1 | **Suggestions**: 10
**Round**: 1 | **Ship**: continue — round 1: 1 must-fix; first round always re-reviews after fixes

Verified: full suite with PYTHONPATH=src gives 2 failed, 2326 passed; the 2 failures (test_cli version tests, package not installed) fail the same way at be77d72^ (test_cli.py: 2 failed, 50 passed). flake8 (E/W/F, project args) clean on changed .py files; black not installed here. Cross-model: Codex complete, Gemini complete; Claude adversarial complete.

### Findings
- [x] (must-fix) A clone's 60 s deadline is set at clone start and reused for every later read from it; since `_Reader` keeps clones open across the chain, time spent cloning other repos counts against it, so a fast repo's later read (A: `base: [<git C>, q.yaml]`, C slow) times out spuriously, contrary to "each clone has its own time limit" (design.md:642). Reproduced with TIME_LIMIT=3 (Claude adversarial, Gemini) — `src/repos_manifest/fetch.py:165`, `src/repos_manifest/base.py:122`
- [x] (suggestion) Commits are keyed by the masked label; two git locations differing only in credentials collapse, and the later commit is shown for both (Codex, Gemini) — `src/repos_manifest/base.py:198`
- [x] (suggestion) `OpenRepo.read`/`commit` label errors with the first caller's location; under fetch_from two published repos sharing one mirror clone get the first's published url in messages (Gemini) — `src/repos_manifest/fetch.py:123`
- [x] (suggestion) A git-form `base` with a local path or file:// url in a manifest read from a remote repo reads the reader's disk, which design.md gives as the reason to refuse absolute/`..` paths; refuse it or reword the doc (Claude adversarial, Gemini) — `src/repos_manifest/base.py:163`
- [x] (suggestion) Relative bases in a git-read manifest: `normpath` lets `p.yaml/` read `p.yaml`, and `-x.yaml` is refused though it goes after `--` with literal pathspecs and the spec names only `..`/absolute; align with the doc (Codex, Gemini, Claude adversarial) — `src/repos_manifest/base.py:178`
- [x] (suggestion) In init, a FetchFromError from a git-form `base` escapes without the "; nothing was set up" suffix the root manifest's gets (Gemini) — `src/repos_manifest/init.py:370`
- [x] (suggestion) add-distro's move preflight skips every git base, including one whose url is a local path under a directory being moved (Codex) — `src/repos_manifest/add_distro.py:500`
- [x] (suggestion) A non-string key in a git-form `base` gives a garbled message ("has the key a int") (Claude adversarial) — `src/repos_manifest/manifest.py:720`
- [x] (suggestion) `version: null` in a git-form `base` is taken as the default branch rather than refused; check it matches how a repo entry's null version is treated (Gemini) — `src/repos_manifest/manifest.py:569`
- [x] (suggestion) `read_git_file` is now used only by tests, and `require_git()` runs again for every clone when env is None; compute it once in `_Reader` (Claude adversarial) — `src/repos_manifest/fetch.py:105`, `src/repos_manifest/fetch.py:153`
- [x] (suggestion) The new `show` refusal for --manifest-ref/--manifest-path without a manifest has no test; plan drift: the base mapping parser lives in manifest.py, not `parse_base_location` in location.py as planned (Gemini, Codex) — `src/repos_manifest/cli.py:134`, `src/repos_manifest/manifest.py:534`

## Implementation
**Status**: complete
**When**: 2026-12-10 21:23 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-1 at `18152e8`
**Addressed**: Local Review (Pre-Push) at `cc2ea28` (2026-12-10 20:45 -05:00)
**Commits**: bc6d4d6, 7be6f4e, c0735f8, 3dcb88e, 398c1f0, 7dd840b, 86888ac, 95f42f4, 86ea2fb, b150229, b086899, 18152e8

### Actions
- [x] (must-fix) Each run of git now has its own TIME_LIMIT: the clone and each later read from it (`_git` computes its own timeout; the shared deadline is gone). design.md and the fetch.py docstring say exactly this. New test: two slow ssh clones (2 s each, limit 3 s) do not time out a later read from the first repo's clone; it fails on the old code — `src/repos_manifest/fetch.py`, `docs/design.md`, `tests/test_base_git.py`
- [x] (suggestion) Commits are kept by place in the chain (`Manifest.commits` is a list aligned with bases then source; `with_commit(name, commit)`, `chain_commits`), so two locations whose labels match once masked keep their own commits — `src/repos_manifest/base.py`, `manifest.py`, `cli.py`, `show.py`, `output.py`, `selection.py`
- [x] (suggestion) `OpenRepo.read` and `commit` take the caller's location, so a read from a shared fetch_from clone is named by its own published url — `src/repos_manifest/fetch.py`
- [x] (suggestion) A git-form `base` with a path or `file://` url, in a manifest read from a repo that is not on the disk (judged by its published url), is refused; spec.md and design.md say so — `src/repos_manifest/base.py`
- [x] (suggestion) A relative base in a git-read manifest is refused only when absolute or when it leaves the repo. `-x.yaml` is read (git takes it after `--` with literal pathspecs). A path naming a directory (`p.yaml/`, `sub/.`, `sub/..`) is kept as a directory and not found, rather than read as the file; design.md says so — `src/repos_manifest/base.py`
- [x] (suggestion) init adds "; nothing was set up" to a FetchFromError from a git-form base, for both the path and the git form — `src/repos_manifest/init.py`
- [x] (suggestion) add-distro's move preflight refuses a git base whose local url (path or file://) is inside a directory that moves — `src/repos_manifest/add_distro.py`
- [x] (suggestion) A non-string key in a git-form base reads "has a key that is not a string" — `src/repos_manifest/manifest.py`
- [x] (suggestion) `version: null` in a git-form base is refused, as it is in a repo entry; leaving it out still reads the default branch — `src/repos_manifest/manifest.py`
- [x] (suggestion) `_Reader` runs `require_git()` once, at its first clone; `read_git_file` moved into tests/test_fetch_git.py — `src/repos_manifest/base.py`, `fetch.py`
- [x] (suggestion) Added a test for show's --manifest-ref/--manifest-path refusal without a manifest. Plan drift noted, not changed: the base mapping parser stays in `manifest.py` (`_Checker.base_locations`) because location.py imports from manifest.py, so a parser there would make an import cycle — `tests/test_show_system.py`
- CHANGELOG updated for the per-run time limit and the local-repo base refusal.

### Tests
- tests/test_base_git.py: passed; tests/test_fetch_git.py + test_manifest_in_git.py + test_update_safety.py: 205 passed; tests/test_add_distro_flat.py + test_add_distro.py: 114 passed; tests/test_show_system.py: 21 passed; tests/test_base_reading.py: passed; test_init.py + test_init_refusals.py (with test_base_git.py): 109 passed
- Full suite (`PYTHONPATH=src python3 -m pytest -q`, basetemp under ~/.cache): 2 failed, 2347 passed in 859 s. The 2 failures are the known version tests in tests/test_cli.py (package not installed).

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-10 21:28 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**Branch**: feature/issue-1 at `611430e`
**Base**: main
**Depth**: Deep (reason: 1792+/205- across 23 files; git transport and new trust boundary)
**Must-fix**: 0 | **Suggestions**: 4
**Round**: 2 | **Ship**: recommended — no must-fix findings; remaining suggestions can be applied or tracked

Verified: all 11 round-1 findings checked in the fix diff (cc2ea28..18152e8); flake8 with the project's pre-commit args clean on changed .py files; no tests run this round (fix pass ran the full suite at 611430e: 2347 passed, 2 known version failures). Cross-model: Gemini complete, Codex complete; Claude adversarial complete. Dropped after checking: Codex's `..` re-entry escape (normpath cannot return inside once above the top), Gemini's `FILE://` bypass (schemes are matched case-sensitively, so it is refused first), `read_git_file`/`parse_base_location` plan drift (settled in round 1), `--depth` ignored for plain-path clones (pre-existing).

### Findings
- [ ] (suggestion) add-distro's move preflight checks a git-form base's local url one level only: it does not follow that manifest's own bases, nor the bases of a recorded manifest in the git form, nor `build/`/`install/`/`log/` removal; the docstring ("directly or through others") overstates it. Follow the chain or narrow the docstring (Codex, Gemini, Claude adversarial) — `src/repos_manifest/add_distro.py:500`, `src/repos_manifest/add_distro.py:540`
- [ ] (suggestion) The remote-manifest guard judges only the url's spelling (path or `file://`); `ssh://localhost/...` or `localhost:/path` still reach the reader's machine. Say in spec/design that the guard covers those two spellings, or refuse loopback hosts too (Claude adversarial) — `src/repos_manifest/base.py:185`
- [ ] (suggestion) A relative base in a git-read manifest is resolved lexically (`normpath`), on the disk after links (`realpath`); `link/../x.yaml` names different files from a checkout and from git. Document it or refuse `..` after a link (Claude adversarial) — `src/repos_manifest/base.py:205`
- [ ] (suggestion) The per-run time-limit test leaves 1 s of slack per slow clone (TIME_LIMIT 3, stub sleeps 2); widen it (e.g. limit 5, sleep 3) so it does not flake under load (Gemini) — `tests/test_base_git.py:484`

## Checkpoint
**Status**: complete
**When**: 2026-12-10 21:29 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (round 2 approved, no must-fix; Ship recommended)
**After**: publish
**Decision**: publish

Round 2 (01e1a45) approved with 4 suggestions, left open for triage and the owner's merge question: add_distro.py:500/:540 one-level check of a git base's local url; base.py:185 ssh://localhost not caught by the remote-names-local guard; base.py:205 relative base resolved as text vs after links on disk; tests/test_base_git.py:484 time-limit test slack.

## Integrated Review
**Status**: complete
**When**: 2026-12-10 21:30 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #37 at `330874c`
**Sources**: 2 (Local Review (Pre-Push) round 2 @ `611430e` (covers `330874c` via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

CI at `330874c` (run 48698549276): package pass, pre-commit pass; the `tests` matrix job is skipped on pull requests by design (`.github/workflows/test.yml:14` runs it only on push), so CI ran no tests here. The fix pass's local full suite at `611430e` stands in (2347 passed, 2 known version failures from the package not being installed). No GitHub reviews or comments on the PR; no Copilot review requested.

All four round-2 suggestions re-checked against the code at `330874c`; each still applies as written. None is must-fix.

### Findings
- [x] (suggestion, Local Review @ `611430e`) add-distro's move preflight checks a git-form base's local url one level only (no follow into that manifest's own bases, nor a recorded git-form manifest's bases, nor `build/`/`install/`/`log/` removal); the `base_problems` docstring ("directly or through others") overstates it. Follow the chain or narrow the docstring — `src/repos_manifest/add_distro.py:500`, `src/repos_manifest/add_distro.py:540`
- [x] (suggestion, Local Review @ `611430e`) The remote-manifest guard (`_on_disk`) judges only the url's spelling (absolute path or `file://`); `ssh://localhost/...` or `localhost:/path` still reach the reader's machine. Say in spec/design that the guard covers those two spellings, or refuse loopback hosts too — `src/repos_manifest/base.py:185`
- [x] (suggestion, Local Review @ `611430e`) A relative base in a git-read manifest is resolved lexically (`posixpath.normpath`), while on the disk it is resolved after links (`realpath`); `link/../x.yaml` names different files from a checkout and from git. Document it or refuse `..` after a link — `src/repos_manifest/base.py:205`
- [x] (suggestion, Local Review @ `611430e`) The per-run time-limit test leaves 1 s of slack per slow clone (TIME_LIMIT 3, stub sleeps 2); widen it (e.g. limit 5, sleep 3) so it does not flake under load — `tests/test_base_git.py:483`

### False positives

## Checkpoint
**Status**: complete
**When**: 2026-12-10 21:30 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (four small, clear suggestions; fixing them now keeps the owner to one merge question)
**After**: findings
**Decision**: address

Address the 4 open suggestions of the Integrated Review at 4775d1b: add_distro.py:500/:540 (follow the chain or narrow the docstring), base.py:185 (refuse loopback hosts or document the limit), base.py:205 (refuse a .. after a link or document it), tests/test_base_git.py:483 (widen the time-limit slack).

## Implementation
**Status**: complete
**When**: 2026-12-10 21:34 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #37 at `58c28bc`
**Addressed**: Integrated Review at `330874c` (2026-12-10 21:30 -05:00)
**Commits**: c60d5ba, 6eda283, 578ec0a, 58c28bc

### Actions
- [x] add-distro's base preflight: following the chain into git repos would need clones in a preflight, so the `base_problems` and `recorded_paths` docstrings and the design.md move-refusal list now say the chain is followed through paths only (a git-form base checked by its url; a git repo's manifests and a git-form recorded manifest's bases not read). A local url under a removed `build/`/`install/`/`log/` is already caught by `_within`, since those are among the moving entries — `src/repos_manifest/add_distro.py:500`, `src/repos_manifest/add_distro.py:540`
- [x] `_on_disk` also counts an ssh url to a loopback host (`localhost`, `*.localhost`, `127.0.0.0/8`, `::1`) in `ssh://` or `[user@]host:path` form; http/https/git to loopback are not counted (the test server is http on 127.0.0.1). Tests added; spec.md, design.md and CHANGELOG state the guard and its limit — `src/repos_manifest/base.py:185`
- [x] design.md states that a relative base read from git is resolved as text with no links followed, so `link/../x.yaml` may differ between a checkout and git; a code comment points there. Refusing `..` after a link would need tree lookups per component, so not done — `src/repos_manifest/base.py:205`
- [x] The per-run time-limit test now uses a 5 s limit with a 3 s sleep (two slow clones still exceed one limit together) — `tests/test_base_git.py:483`

### Suites
- `PYTHONPATH=src python3 -m pytest tests/test_base_git.py tests/test_add_distro_flat.py`: 154 passed in 105.05s

## Local Review
**Status**: complete
**When**: 2026-12-10 21:42 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**PR**: #37 at `6d326e1`
**Depth**: Deep (reason: whole PR diff 23 files, +1955 -207, adds a remote-manifest disk guard; fix-round re-review classified on the whole diff, focused on the fix diff 4775d1b..6d326e1)
**Must-fix**: 3 | **Suggestions**: 1

Resolution of the Integrated Review at 4775d1b: add-distro docstrings (add_distro.py:500/:540) resolved by narrowing, matching the code; lexical relative base (base.py:205) resolved by docs and a comment; time-limit test (test_base_git.py:483) resolved, 5 s limit with 3 s sleeps still proves the per-run limit; the loopback guard (base.py:185) is only partly resolved, see the must-fix items. `tests/test_base_git.py` + `tests/test_add_distro_flat.py`: 154 passed. No linter installed locally (ruff, flake8, pre-commit missing); CI pre-commit passed at 330874c.

Cross-model: gemini completed (its FILE:// and `u]@[::1]` bypasses are false positives, `check_url` refuses both; the read_git_file and plan-divergence items were settled in earlier rounds); codex completed (its add-distro chain-through-git item is the scope the fix pass documented on purpose; the fetch_from false refusal and percent escapes in `file://` predate the fix diff and are not taken up here).

### Findings
- [x] (must-fix) `_on_disk` misses a bracketed host that carries a user or port, which `check_url` accepts and git dials: `[localhost:22]:/srv/r`, `ssh://[git@localhost:22]/srv/r` both return False (verified). Take the host the way `manifest._bracketed_host` / `_Checker.authority` do, and add both to the refusal test — `src/repos_manifest/base.py:118`
- [x] (must-fix, codex + gemini + Claude) `_loopback` misses accepted literal spellings of the reader's machine: `::ffff:127.0.0.1` on Python 3.10-3.12 (requires-python >=3.10; `is_loopback` covers mapped addresses only from 3.13), `0.0.0.0` and `::` (unspecified, reach the local host on Linux), and `127.1`. Check `ipv4_mapped`, `is_unspecified`, and the short IPv4 forms, or name what is not caught in spec/design — `src/repos_manifest/base.py:128`
- [x] (must-fix) The wider `_on_disk` also applies to `home.url`, so a manifest read over ssh from a loopback host (often a port-forward or a forge in a container, `ssh://git@127.0.0.1:2222/...`) now counts as on the disk and may name a path or `file://` base; that loosens the guard, undocumented and untested. Keep the home side on the path / `file://` rule, or document and test the change — `src/repos_manifest/base.py:218`
- [x] (suggestion) `*.localhost` is counted but not in spec/design/CHANGELOG, and the refusal says "is a repo on the disk" for an ssh url; say "on the reader's machine" — `src/repos_manifest/base.py:221`

## Implementation
**Status**: complete
**When**: 2026-12-10 21:43 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #37 at `56b9e61`
**Addressed**: Local Review at `6d326e1` (2026-12-10 21:42 -05:00)
**Commits**: 56b9e61

**Decision** (host): take the loopback-host part of 6eda283 back out. Matching every spelling of a loopback address grows without end (brackets, mapped forms, `0.0.0.0`, `127.1`, ports), and port forwards make loopback a weak signal. The remote-names-local guard stays on a path or a `file://` url, on both the base side and the home side; spec, design and CHANGELOG state the limit: the guard is judged by how the url is written, and an `ssh` or `host:path` url to the local machine or a loopback address is not caught. This one decision closes all four boxes.

### Actions
- [x] (must-fix) bracketed host with user or port missed by `_on_disk` — closed by removing the loopback matching; `src/repos_manifest/base.py:103`
- [x] (must-fix) `_loopback` misses mapped, unspecified and short IPv4 spellings — `_loopback` removed; the limit is named in `docs/spec.md`, `docs/design.md`, `CHANGELOG.md`
- [x] (must-fix) wider `_on_disk` loosened the home side — home side back on the path / `file://` rule (the same `_on_disk`); `src/repos_manifest/base.py:190`
- [x] (suggestion) `*.localhost` undocumented, refusal wording for ssh — no longer applies: no ssh url is refused, so "is a repo on the disk" is accurate again
- Tests: loopback refusal cases removed; `test_only_a_path_or_a_file_url_counts_as_on_the_disk` keeps the urls that must not count, now including `ssh://localhost/srv/r` and `git@127.0.0.1:srv/r`.
- Suite: `PYTHONPATH=src pytest tests/test_base_git.py` — 69 passed in 11.86s.

## Local Review
**Status**: complete
**When**: 2026-12-10 21:45 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #37 at `1040807`
**Depth**: Deep (reason: cold read, cross-model only: codex, per handoff)
**Must-fix**: 0 | **Suggestions**: 3

Codex ran (EXIT=0) on the PR's title, URL and final diff. It rated two must-fix; the lead judged both rare-path preflight gaps and rated them suggestions: the first fails after the move with a message that names the manifest, and the second refuses a move that would have worked, with nothing changed.

### Findings
- [ ] (suggestion) add-distro move preflight does not follow a git-form `base`'s own chain: a nested `base` naming a local repo inside a moving layer is found only by the read after the move (documented limitation; rare path) — `src/repos_manifest/add_distro.py:503`
- [ ] (suggestion) add-distro move preflight checks a git `base`'s published url, not the url `fetch_from` reads from, so a published local url inside a moving layer refuses a move that would work (it refuses; it never breaks a system) — `src/repos_manifest/add_distro.py:505`
- [ ] (suggestion) Plan drift: `read_git_file` was removed (re-created in the test module) and the `base` mapping is parsed inline in `_Checker.base_locations` instead of a `parse_base_location` in `location.py`; reconcile the plan or the code — `src/repos_manifest/fetch.py:138`, `src/repos_manifest/manifest.py:535`

## Integrated Review
**Status**: complete
**When**: 2026-12-10 21:46 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #37 at `1040807`
**Sources**: 2 (Local Review (Codex cold read) @ `1040807` (exact; 7757e1a is its own bookkeeping commit, not yet pushed), CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

CI at `1040807` (run 48700456265): package success, pre-commit success; `tests` skipped (`.github/workflows/test.yml` runs it only on push, `ci_wait` is `never`), so CI ran no tests here. No GitHub reviews or conversation comments; no Copilot review requested. The PR-mode Local Review at `6d326e1` (f792163) has all four boxes closed by the loopback removal (56b9e61, Implementation at 1040807); the Pre-Push review at `611430e` is stale and its four findings were ruled in the Integrated Review at `330874c`.

All three cold-read suggestions re-checked at `1040807`; each is valid as written. None is must-fix: the first two are rare-path add-distro preflight gaps (one caught by the read after the move, one a refusal of a move that would work, nothing changed), the third is plan-vs-code drift with no behaviour effect.

### Findings
- [x] (suggestion, Local Review @ `1040807`) Valid: `base_problems` checks a git-form `base` by its url only and does not read that repo's manifests, so a nested `base` naming a local repo inside a moving layer is found only by the read after the move; the docstring states this limit. Leave as documented, or follow the chain (would need clones in a preflight) — `src/repos_manifest/add_distro.py:503`
- [x] (suggestion, Local Review @ `1040807`) Valid: the preflight tests `local_path(written.url)`, the published url, while with `fetch_from` the base is read from the repo of the same name at the prefix (`base.py:26`), so a published local url inside a moving layer refuses a move that would work. Skip the check when the system has `fetch_from`, or say in the refusal/docstring that the published url is judged — `src/repos_manifest/add_distro.py:505`
- [x] (suggestion, Local Review @ `1040807`) Valid: plan.md still says `read_git_file` stays in `fetch.py` unchanged and a `parse_base_location` lives in `location.py`; the code moved `read_git_file` to `tests/test_fetch_git.py:42` and parses in `_Checker.base_locations` (kept in manifest.py to avoid an import cycle, noted at the 21:23 Implementation). Add a plan amendment note; no code change — `src/repos_manifest/fetch.py:138`, `src/repos_manifest/manifest.py:535`

### False positives

## Checkpoint
**Status**: complete
**When**: 2026-12-10 22:13 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: findings
**Decision**: address

Asked "Merge PR 37 now, with F1 to F3 in one follow-up issue?", the owner answered: "Fix F1-F3 first". F1 add_distro.py:503 (follow a git base's own manifests in the move check), F2 add_distro.py:505 (check the url actually read under fetch_from), F3 the plan vs code on parse_base_location and read_git_file. The owner did not veto D1, D3, D4, D5 or D6.

## Implementation
**Status**: complete
**When**: 2026-12-10 22:34 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #37 at `a260aa3`
**Addressed**: Integrated Review at `1040807` (2026-12-10 21:46 -05:00)
**Commits**: df63198, a260aa3

### Actions
- [x] F1: the move preflight follows the `base` chain into git repos. New `base.walk_bases` reuses the reader (`_Reader._read`/`_locate`, clones through `fetch.open_repo`, one per (url, version)); `base_problems` is built on it, and a manifest recorded in the git form has its chain checked too. A repo on the disk inside a moving directory, named from a repo elsewhere, now refuses before the move. Docstrings and docs/design.md updated; test `test_a_repo_inside_a_moved_directory_named_from_a_git_base_elsewhere_is_refused` — `src/repos_manifest/add_distro.py:480`, `src/repos_manifest/base.py`
- [x] F2: under `fetch_from` a git `base` is judged by the url it is read from (the repo at the prefix), not the published one; test `test_a_git_base_is_judged_by_the_repo_at_the_fetch_from_prefix` (both new tests fail on the old code) — `src/repos_manifest/add_distro.py`
- [x] F3: plan.md amended: `read_git_file` lives in `tests/test_fetch_git.py`; the base-mapping parser is `_Checker.base_locations` in `manifest.py` because of an import cycle; step 7 notes the chain-following preflight — `.agent/work-plans/issue-1/plan.md`

### Checks
- tests/test_add_distro_flat.py, tests/test_add_distro.py, tests/test_base_git.py: 185 passed
- Full suite (serial): 2 failed, 2357 passed; the 2 are the known version tests in tests/test_cli.py (package not installed)

## Local Review
**Status**: complete
**When**: 2026-12-10 22:35 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #37 at `8e146aa`
**Depth**: Deep (reason: round 3 convergence check per handoff)
**Must-fix**: 0 | **Suggestions**: 1

Scope: F1 to F3 of the Integrated Review at f221506 and the fix diff f221506..a260aa3 (df63198, a260aa3; entry 8e146aa). Cross-model: skipped (round-3 convergence check, per handoff). F1 resolved: `base.walk_bases` drives the reader's own `_read`/`_locate` (same identity, `_on_disk` guard, `place`, one clone per (url, version), clones removed by the ExitStack), passes over what the read refuses, and stops at `MAX_MANIFESTS`; `base_problems` checks every entry on it, does not read on into a repo inside a moving directory, and `recorded_paths` now runs it for a manifest recorded in the git form too. F2 resolved: a git entry is judged by `read_from` (the placed location), and the recorded git manifest is placed the same way the system read places it. F3 resolved: plan.md amendments match the code. pyflakes clean on both changed modules; the two new tests cover F1 and F2. No new defect found. Suite not rerun (host: 2357 passed at 8e146aa, 2 known version failures).

### Findings
- [ ] (suggestion) The move preflight now clones every git `base` in the chain, and `plan_move` runs twice per add-distro (again under the lock at `start_move`) besides the manifest read itself, so each repo is cloned about three times per run (and a password prompt at a terminal may come three times); a clone failure in the preflight is passed over, so this is cost, not correctness — `src/repos_manifest/add_distro.py:853`, `src/repos_manifest/base.py:114`

## Integrated Review
**Status**: complete
**When**: 2026-12-10 22:36 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #37 at `8e146aa`
**Sources**: 2 (Local Review @ `8e146aa` (round-3 convergence, approved), CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

### Findings
- [x] (suggestion, Local Review @ `8e146aa`) The move preflight clones every git `base` in the chain (`recorded_paths` walks the bases), and `plan_move` runs twice per add-distro (line 1279, and again under the lock at line 1129), so each repo is cloned about three times per run with the manifest read, and a terminal password prompt may come three times. A preflight clone failure is passed over, so this costs time but does not cause wrong results. Not must-fix. — `src/repos_manifest/add_distro.py:853`, `src/repos_manifest/base.py:114`

### False positives

## Checkpoint
**Status**: complete
**When**: 2026-12-10 22:37 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: findings
**Decision**: address

Asked "Merge PR 37 now, with F4 in a follow-up issue?", the owner answered: "Fix F4 first". F4: add_distro.py:853 and base.py:114, every git base is cloned about three times per add-distro run (the preflight, plan_move again under the lock, and the read), so a password prompt can appear three times.

## Implementation
**Status**: complete
**When**: 2026-12-10 22:57 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #37 at `c0a5bd6`
**Addressed**: Integrated Review at `8e146aa` (2026-12-10 22:36 -05:00)
**Commits**: c0a5bd6

### Actions
- [x] F4: each git `base` was cloned about three times per add-distro run. Now `fetch.Clones` holds one run's clones. The move's checks before the question, the rerun under the distro's lock and both manifest reads share it, so each url and version is cloned once, and a failed clone is not tried again. All clones are removed when the reads end (stop signal included), before the sync. The 60 s per-git-run limit is unchanged. New tests: `test_each_git_base_is_cloned_once_per_run` and `test_a_stop_signal_removes_the_run_s_clones` (add-distro), plus three `Clones` tests in test_base_git.py. docs/design.md is updated. — `src/repos_manifest/add_distro.py:853`, `src/repos_manifest/base.py:114`

### Checks
- Covering suites (test_add_distro_flat, test_add_distro, test_base_git, test_base_reading, test_manifest_in_git, test_fetch_git, test_documents): 337 passed
- Full suite, serial: 2 failed, 2362 passed in 870.37s. The 2 failures are the known version tests in tests/test_cli.py (package not installed).

## Local Review
**Status**: complete
**When**: 2026-12-10 22:59 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #37 at `e65ee81`
**Depth**: Deep (reason: round 4 convergence check per handoff; scope F4 and the fix diff c0a5bd6, entry e65ee81)
**Must-fix**: 0 | **Suggestions**: 0
**Cross-model**: skipped (round-4 convergence check, per handoff)

Checked: `fetch.Clones` keys clones by (url, version) and the one `Clones` in `_add_distro` is shared by `plan_move` (before the question and again under the lock in `start_move`) and both `_manifest_for` reads, so each url and version is cloned once (test_each_git_base_is_cloned_once_per_run). The `with Clones()` wraps `_decide`, including `start_move`; a `Stopped` raised under the lock passes the lock's `finally` and then `Clones.__exit__`, which closes the ExitStack and removes every clone (test_a_stop_signal_removes_the_run_s_clones, both clones open at the stop). A remembered failure re-raises the first message with its label swapped for the location asked for; every `open_repo` error starts with `location.label()`, so the message names the right file. Stops are not remembered. `walk_bases` is called only from add_distro. Every other caller (`init`, `sync`, `show`, `resolve`, `validate`) passes no `Clones`, so `_Reader` enters a fresh `Clones(env)` on its own stack: one clone per (url, version) per read, removed at the end of the read, and `require_git` at the first clone, as before. pyflakes is clean on the four changed modules. The full suite was not rerun (host: 2362 passed at c0a5bd6).

### Findings
- [ ] No issues found. LGTM.

## Integrated Review
**Status**: complete
**When**: 2026-12-10 22:59 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #37 at `e65ee81`
**Sources**: 2 (Local Review @ `e65ee81` (round-4 convergence, approved, no findings), CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

The PR has no GitHub reviews and no conversation comments. CI rollup at `e65ee81`: pre-commit success, package success, tests skipped (the tests job runs only on push). F4 from the Integrated Review at `8e146aa` was fixed in `c0a5bd6` and the round-4 Local Review confirmed it. The stale entries the sources helper lists (`611430e`, `1040807`, `8e146aa`) are earlier rounds already ruled on by Integrated Reviews.

### Findings
None open.

### False positives

## Checkpoint
**Status**: complete
**When**: 2026-12-10 23:07 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: merge
**Decision**: merge

Asked "Merge PR 37?", the owner answered: "Merge (Recommended)". No open findings; the Codex cold read ran on this PR (7757e1a). PR 37 is Part A ("Part of #1"); issue 1 stays open for Part B, the http(s) URL form, whose four owner decisions of 2026-12-10 are in the plan's "Part B starting point".

## Checkpoint
**Status**: complete
**When**: 2026-12-11 08:06 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (Part B is not planned yet: the plan has only a "Part B starting point" section, and plan.md changed after its last review, 691ddba to a260aa3)
**After**: plan
**Decision**: revise

PR 37 (Part A) merged; issue 1 stays open for Part B, the http(s) URL form. The owner said "yes" on 2026-12-11 to driving Part B next. Part B starts from his four decisions of 2026-12-10 (B1 size limit, B2 time limit, B3 redirects, B4 relative base).

## Plan Authored
**Status**: complete
**When**: 2026-12-11 08:30 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-1/plan.md` at `85ee91a`

Part A marked delivered (PR 37). Part B plan: a stdlib urllib reader (`fetch_url.py`) with B1 to B4, a `UrlLocation` identity as written, absolute path refused, `fetch_from` not applied, one fetch per URL per run (errors cached) on `Clones.urls`, add-distro treating a URL base as nothing on disk; seven open questions for the owner (auth, proxies, caching, TLS, plain http, fetch_from mirroring, content checks).

## Checkpoint
**Status**: complete
**When**: 2026-12-11 08:51 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: plan
**Decision**: revise

The plan's seven open questions were put to the owner. On F6 he asked for more context, then answered "Yes, as above (Recommended)" to:

- F1 authentication: dropped; a `user:pass@` URL is refused, and private manifests use the git or path form.
- F2 proxies: the environment proxies urllib honours are kept.
- F3 caching between runs: dropped; one fetch per URL per run is kept.
- F4 TLS: default verification only, with no insecure switch.
- F5 plain http: kept, with a one-line stderr warning for a host that is not loopback.
- F6 (revised from the plan's choice 3): on a system whose `fetch_from` has `fallback: false` (a field machine), a URL manifest or URL `base` is refused, with a message naming the git and path forms (or copying the file onto the machine). That keeps design.md's promise that "A field machine never reaches for the public host without being told to." With `fallback: true`, or no `fetch_from`, a URL is read as written. There is no URL mirror rule.
- F7 Content-Type checks: dropped.

## Plan Authored
**Status**: complete
**When**: 2026-12-11 12:00 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-1/plan.md` at `58bb103`

Part B revised for the owner's F1-F7 answers. F6: the `place` hook (`fetch_from_place` gains `fallback`) refuses a URL manifest or URL `base` when `fallback: false`, reads it as written otherwise; add-distro's check and `walk_bases` skip it and the real read reports it. Owner questions replaced by "Owner decisions (2026-12-11)"; tests added for F1, F5, F6 and the rest.

## Plan Review
**Status**: complete
**When**: 2026-12-11 08:54 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: needs-work

**Issue**: #1 — repos-manifest: the resolver reads the format in the spec
**Plan**: `.agent/work-plans/issue-1/plan.md` at `58bb103` (Part B only, lines 222-443)
**Branch**: `feature/issue-1`
**Repository**: rolker/repos-manifest

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | One PR: 1 new module, ~8 changed source files, spec/design/CHANGELOG/README, ~8 test files. At the upper bound, but one coherent feature that closes #1. |
| Issue alignment | Needs work | B1, B4, F1-F7 are each carried to a step and a test. B2 (per-read timeout) and B3 (308 on Python 3.10) are not achievable as written; see 1, 2. Serves: roadmap line "`base` and the manifest itself can be given as a path, a URL, or a file in a git repo ... (#1)"; `docs/design.md` "Where the manifest comes from" (checked). |
| File targeting | Needs work | `fetch_from_place` is in `system.py`:966, not `fetch_from.py` (plan 272); its third call site `add_distro.py`:800 and the `Place` alias (`base.py`:55) are not named; README is in step 8 but not the files table. |
| Consequences | Needs work | add-distro with a URL *manifest* on a `fallback: false` system would fetch (finding 4); `_Home` "on disk" tests (finding 5). |
| Principle alignment | Good | Test-per-decision list is thorough; prior art (urllib vs requests/httpx, urljoin) stated; design sections named. |
| ADR compliance | Good | No ADR directory in this repo. |
| ROS conventions | N/A | Not a ROS package. |

### Findings

1. **[Issue alignment, B3]** (plan 236, 331) CI tests Python 3.10 (`test.yml` matrix `['3.10','3.14']`, `requires-python >=3.10`). In 3.10, `HTTPRedirectHandler` has no `http_error_308` and its `redirect_request` refuses 308 (both added in 3.11). The subclass must define `http_error_308` and accept 308 itself; add an explicit 308-followed test so the 3.10 job catches it. Also: the default `redirect_request` accepts an `ftp://` Location, and a loop trips `max_repeats` (4) with urllib's "infinite loop" text; the override must refuse non-http(s) and map both to the plan's messages ("more than 5 redirects").
2. **[Issue alignment, B2]** (plan 234-235, 333-334) urllib fixes the socket timeout once, at `open(timeout=...)`, and a redirect hop reuses `req.timeout`; there is no public way to bound "each socket wait by what is left". As written, a read that stalls near the end can overrun the 60 s by up to 60 s, and 6 hops can each take a full timeout. Say how: set `new_req.timeout` to the time left in `redirect_request` (and refuse when none is left), and per read either reset the socket's timeout (private `resp.fp.raw._sock`) or state the bounded overrun in the design. Add a test with a server that sends part of the body and then stalls, checking the read ends near the deadline, not only the dribbling case.
3. **[Planner's flagged point: sound]** (plan 281-286) Building and testing the `fallback: true` branch through the hook (`FetchFrom(prefix, True)`) carries out F6 as decided; the branch is "return the location unchanged", so a hook-level test is adequate, and the end-to-end `config.yaml` test of the refusal covers every system a user can make today. Two conditions: the docs (step 8) must not present the read-as-written-with-`fallback: true` case as reachable today (say `fallback: true` is not built yet, as `fetch_from.py`'s docstring does), and the `fallback` argument must be passed at all three call sites (`system.py`:958, `init.py`:360, `add_distro.py`:800), with `Place` (`base.py`:55) widened to take a `UrlLocation`.
4. **[Consequences, add-distro]** (plan 287-292, 313-316) `recorded_paths` applies `place` to a git `config.manifest` before `base_problems` (`add_distro.py`:812-815), but the plan only says a URL `config.manifest` is "neither mapped nor a problem and `base_problems` starts from it". `walk_bases` applies `place` only to entries (in `_locate`), not to its start, so on a `fallback: false` system the check would fetch the refused URL (and wait up to 60 s on a dead one). Apply `place` to a URL start in `recorded_paths` as for git, skipping on refusal; extend the F6 test (plan 387-388) to a URL manifest, not only a URL `base`, with zero requests.
5. **[Consequences, base.py]** (plan 342-348) `base.py` uses `home.location is None` / `home.repo is None` to mean "on the disk" in `_locate` (the `realpath` join), in `_read`, in `walk_bases` (`directory = ... if home.location is None`), and in the `_on_disk` guard (`home.location is not None and not _on_disk(home.url)`). A URL `_Home` with `location=None` would be read as a disk path in each. Step 4 should list all four and give the URL home its own discriminator. In `add_distro`'s `check`, a `UrlLocation` written in a *path* manifest arrives with `directory` set, so the `UrlLocation` test has to come before `os.path.join(directory, written)`.
6. **[Approach, relative resolution]** (plan 245-248, 344) Rejecting `urljoin` is right (it clamps `..`, accepts `//host`). Name the algorithm: RFC 3986 remove_dot_segments on the path, not `posixpath.normpath` as Part A uses for git paths (`base.py`:277). `normpath` folds `a//b` to `a/b` and treats a leading `//` specially, which changes the URL text that is the identity. Say what happens to percent-encoded dot segments (`%2e%2e`): refuse them, or leave them as written.
7. **[Approach, `Urls` on `Clones`]** (plan 302-309, 335) The placement is sound: `Clones` needs git only at the first clone, and add-distro already shares one `Clones` across its three reads. Two details. (a) Store a cached error without the first naming manifest's prefix, and add `label: where:` in `_read`, so a second manifest naming the same dead URL is not reported under the first's name. `Clones.open` relabels for the same reason. (b) Never cache `Stopped`. Note that `_Reader` makes its own `Clones` when none is passed (`base.py`:199), so "once per run" (the F5 warning, one fetch) holds only where the run shares one; say so, or state it as "per read of the chain".
8. **[File targeting]** (plan 272, 396-407) Fix the `fetch_from.fetch_from_place` reference: it lives in `system.py`. Add README and `fetch_from.py`'s module docstring (line 11-12, "a field machine never reaches for the published host") to the files table.

### Summary

The Part B plan carries out B1, B4 and F1 to F7 faithfully and is one PR. The planner's `fallback: true` point is sound. Before implementation, the plan should fix four things: B3's 308 handling on Python 3.10 and the redirect handler's ftp/loop behaviour; how B2's per-wait bound is actually enforced in urllib; add-distro's move check on a URL `config.manifest` under `fallback: false`; and the `_Home` "on disk" discriminators. Findings 6 to 8 are small clarifications.

### Recommended Actions

- [ ] Step 2: define `http_error_308` and accept 308 in the redirect subclass; refuse non-http(s) Location; map the loop and the count to one "more than 5 redirects" message; test 308 on 3.10.
- [ ] Step 2: say how each hop and each read is bounded by the time left; add a stalled-read test.
- [ ] Steps 7 and 9: apply `place` to a URL `config.manifest` in `recorded_paths`; test zero requests for a URL manifest on `fallback: false`.
- [ ] Step 4: list every `home.location`/`home.repo` "on disk" test in `base.py` and the URL home's discriminator.
- [ ] Step 1/4: name remove_dot_segments (not `normpath`); decide `%2e%2e`.
- [ ] Step 2: cache errors without the naming prefix; never cache `Stopped`; word "per run" accurately.
- [ ] Correct `fetch_from_place`'s module; name its three call sites and `Place`; add README and the `fetch_from.py` docstring to the files table; docs say `fallback: true` is not built yet.

## Checkpoint
**Status**: complete
**When**: 2026-12-11 08:55 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (the Plan Review at edfc0c7 is needs-work, with four plan fixes and four clarifications, all mechanism within the owner's decisions)
**After**: plan
**Decision**: revise

Fix all eight findings of the Plan Review at edfc0c7 in the plan. On finding 2 (B2's 60 s limit can be overrun across redirect hops and stalled reads), the host decides: the limit is one deadline per fetch. Each hop's open and each chunk read gets a socket timeout no longer than the time left, set through the request's timeout per hop and a deadline check between chunk reads. Any overrun that remains (one blocked read) is bounded and stated in design.md. There is a stall test.

## Plan Authored
**Status**: complete
**When**: 2026-12-11 13:00 -05:00
**By**: Claude Code Agent (claude-sonnet-5-5)
**Plan**: `.agent/work-plans/issue-1/plan.md` at `f5e1bd6`

Part B revised for the eight Plan Review findings: B3 handler adds 308, refuses non-http(s), maps loops to "more than 5 redirects"; B2 is one deadline per fetch with per-hop timeouts and a stall test; `fallback` passed at three call sites with `Place` widened; `place` applied to a URL start; URL home gets its own marker at the four "on disk" places; remove_dot_segments with `%2e` refused; `Urls` caches errors unlabelled, never `Stopped`; files table corrected.

## Plan Review
**Status**: complete
**When**: 2026-12-11 08:57 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: needs-work

**Issue**: #1 — repos-manifest: the resolver reads the format in the spec
**Plan**: `.agent/work-plans/issue-1/plan.md` at `f5e1bd6` (Part B only, lines 222-494; second review)
**Branch**: `feature/issue-1`
**Repository**: rolker/repos-manifest

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | Unchanged: one PR, one coherent feature that closes #1. |
| Issue alignment | Needs work | Findings 1, 3-8 of edfc0c7 are fixed as asked. Finding 2 (B2) is fixed in shape (one deadline per fetch, host decision), but its per-hop mechanism does not work in urllib (finding 1 below). Serves: roadmap line "`base` and the manifest itself can be given as a path, a URL, or a file in a git repo ... (#1)"; `docs/design.md` "Where the manifest comes from" (unchanged, checked). |
| File targeting | Good | `fetch_from_place` now placed in `system.py`; all three call sites, `Place`, README and the `fetch_from.py` docstring named. |
| Consequences | Good | `place` on a URL start in `walk_bases` and `recorded_paths` (old 4); the four "on disk" tests in `base.py` listed with a URL marker (old 5); `UrlLocation` test before the `os.path.join` in `check`. |
| Principle alignment | Good | Stall test, 308 server test, F6 URL-manifest test with zero requests all added. |
| ADR compliance | Good | No ADR directory in this repo. |
| ROS conventions | N/A | Not a ROS package. |

### Findings

1. **[Issue alignment, B2]** (plan 237-238, 372-373) "in `redirect_request` the new request's `timeout` is set to the time left" has no effect: `HTTPRedirectHandler.http_error_302` ends with `return self.parent.open(new, timeout=req.timeout)`, and `OpenerDirector.open` sets `req.timeout = timeout`, overwriting whatever was set on `new` (checked in CPython 3.14's source; 3.10 is the same). Every hop would get the first hop's timeout (up to 60 s), so the "bounded by the time left when the hop opened" overrun stated for design.md would be false. Fix within the host's decision: in `redirect_request` set the time left on the **incoming** `req` (`req.timeout = left`), which is what `http_error_302` passes on, or override `http_error_302` to call `self.parent.open(new, timeout=left)`. The redirect-chain test (plan 413) should have a later hop stall, so it fails if the hop keeps the first hop's timeout.

Suggestions for the implementer (not blocking):
- Plan 304: `Place` today is `Callable[[GitLocation, str], GitLocation]` (it takes the naming words too); the widened alias keeps the `str` argument. Plan 302: `fetch_from_place`'s second parameter is `named`, not `what`.

### Summary

The revision fixes the eight findings of edfc0c7 and adds no other problem, except that B2's per-hop timeout is set where urllib discards it. One line of the plan (and the matching test) needs correcting before implementation.

### Recommended Actions

- [ ] Plan 237-238 and step 2: pass the time left to each hop through the incoming `req.timeout` in `redirect_request` (or an `http_error_302` override), not the new request's `timeout`; step 9: the redirect-chain test stalls on a later hop.

## Checkpoint
**Status**: complete
**When**: 2026-12-11 08:57 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (the Plan Review at 5726fbe found 7 of 8 earlier findings fixed and one precise mechanism fix left; another plan round would cost more than carrying the fix into the implement handoff)
**After**: plan
**Decision**: proceed

The one open finding (B2, plan 237-238 and 372-373) goes into the implement handoff as a binding correction to the plan. A timeout set on the new request in `redirect_request` is overwritten, because `http_error_302` calls `self.parent.open(new, timeout=req.timeout)`. So the implementation sets `req.timeout = left` on the incoming request in `redirect_request`, or overrides `http_error_302` to open with `timeout=left`. The redirect-chain test stalls on a later hop. The two small points (`Place` keeps its `str` argument; `fetch_from_place`'s parameter is `named`) go in too.

## Implementation
**Status**: complete
**When**: 2026-12-11 09:30 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Branch**: feature/issue-1 at `a49871d`

- New `fetch_url.py` (urllib only): B1 1 MiB limit (Content-Length early, counted while reading, a short body refused); B2 one 60 s deadline per fetch, each redirect hop opened with the time left through an `http_error_302` override (binding correction), 64 KiB `read1` chunks with the deadline checked between them; B3 own redirect count (5), 301/302/303/307/308 (308 on 3.10), https->http and non-http(s) Location refused; `Urls` on `Clones` caches text and unlabelled errors per run, never `Stopped`; F5 one stderr warning per plain-http non-loopback URL.
- `location.py`: `UrlLocation`, identity `("url", url)` as written, `check_url_location` (F1: `user[:pass]@` refused), `resolve_relative_url` (B4; RFC 3986 remove_dot_segments; absolute, `//host`, `?`/`#`, `%2e`, above-root refused).
- `base.py`: `_Home.at_url` marker with `on_disk`/`away` at the four "on disk" places; `load_url_manifest`; `walk_bases` takes a URL start and applies `place`; `Place` widened, keeps its `str` argument.
- F6: `fetch_from_place(prefix, named, fallback)` refuses a URL (`fetch_from.url_location`) before any request with `fallback: false`, passed at all three call sites; add-distro skips a refused URL in `recorded_paths`/`walk_bases`, and its check treats a URL as nothing on disk.
- `system`, `init`, `cli`, `sync`, `status`, `manifest`: URL accepted, recorded in `config.yaml` and read back; the old "not read yet" refusals are gone (a non-http(s) URL is still refused).
- Docs: spec (status line, Locations limits, relative base, identity), design (manifest source, URL limits and the remaining overrun, fetch_from paragraph, What is built), README, CHANGELOG; each says `fallback: true` is not built yet.
- Tests: new `tests/test_url_read.py`, `tests/test_base_url.py`, `tests/httpfiles.py`; tests that expected the URL refusal were updated. The redirect-chain test stalls on the later hop and fails if a hop keeps the first hop's timeout (checked by mutation).

Suites (serial, `PYTHONPATH=src python3 -m pytest -q`):
- covering files (test_url_read, test_base_url, test_base_reading, test_base_git, test_system, test_init_refusals, test_fetch_git, test_url_messages, test_masking, test_show, test_init, test_fetch_from, test_documents, test_manifest_in_git, test_add_distro): 831 passed
- full suite: 2 failed, 2511 passed (the two known `tests/test_cli.py` version tests; the package is not installed)
- pre-commit (black, flake8, file hooks): passed

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-11 09:36 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**Branch**: feature/issue-1 at `8416742`
**Base**: origin/main
**Depth**: Deep (reason: ~2180 lines across 26 files; network fetching of untrusted input is security-relevant)
**Must-fix**: 3 | **Suggestions**: 7
**Round**: 1 | **Ship**: continue — round 1: 3 must-fix; first round always re-reviews after fixes

Reviewers: static analysis (flake8 clean; black not installed here), governance, plan drift, Claude adversarial, Gemini (complete), Codex (complete). Code reviewed: a49871d. The implementer's deviation (an https URL with --manifest-path is the git form) is right: design.md:619 says so, and refusing it would break https git repos.

### Findings
- [x] (must-fix) The 60 s deadline does not bound a server that trickles the status line and headers (inside `opener.open`) or a chunked body's chunk-size line (inside `read1`): each byte resets the socket timeout, and the fetch ran past 12 s with TIME_LIMIT=2 (reproduced by the Claude adversarial reviewer; Codex also). Connecting to N unreachable addresses can also take N x the timeout (Gemini). The bound stated in design.md:693 and the spec is false. Needs a watchdog that closes the socket at the deadline, or a worker thread with a join timeout, plus tests for slow headers and a slow chunk-size line — `src/repos_manifest/fetch_url.py:145`, `src/repos_manifest/fetch_url.py:153`
- [x] (must-fix) The server's reason phrase reaches stderr unchanged, so escape sequences sent by a remote server reach the terminal (reproduced: `404 Not\x1b[2J...`). Use `HTTPStatus(code).phrase`, or escape the text; do the same for text `_why` passes through (Codex, Claude; Gemini rated it a suggestion) — `src/repos_manifest/fetch_url.py:166`
- [x] (must-fix) A redirect target is not checked with `check_url_location`. A `Location` that holds `user:pass@` is followed: the password goes to the DNS resolver as part of the host (reproduced), or to an environment proxy, and the user is told "host could not be found". Malformed hosts and control characters also get through. Check each target before opening it, and test that no second request is made (all three reviewers) — `src/repos_manifest/fetch_url.py:102`
- [x] (suggestion) The plain-http warning is checked only for the URL as written. A loopback URL that redirects to a non-loopback http host gets no warning (Gemini, Codex) — `src/repos_manifest/fetch_url.py:225`
- [x] (suggestion) `urlsplit` lowercases the scheme, so a relative base under `HTTPS://...` resolves to `https://...`: a different identity and a second fetch (Gemini, Codex) — `src/repos_manifest/location.py:140`
- [x] (suggestion) Content-Length checks: `.isdigit()` accepts digits such as superscripts, which `int()` then rejects with a misleading message, and the "body ended early" check applies to a chunked response, which http.client says ignores Content-Length (Gemini) — `src/repos_manifest/fetch_url.py:147`, `src/repos_manifest/fetch_url.py:160`
- [x] (suggestion) A URL with non-ASCII characters passes `check_url_location` and is recorded, but can never be fetched ("is not a URL that can be read"). Refuse it with a reason, or percent-encode it (Claude) — `src/repos_manifest/location.py:83`
- [x] (suggestion) The refusal message contradicts itself: "`manifest` is a URL that is not http or https, not a path, an http or https URL, ..." (Claude) — `src/repos_manifest/system.py:256`
- [x] (suggestion) `_REDIRECTS` is never used, and the fallback to the obsolete `URI` header is not in the spec or the design, which name `Location` only (Gemini) — `src/repos_manifest/fetch_url.py:62`, `src/repos_manifest/fetch_url.py:99`
- [x] (suggestion) Proxy clearing is an autouse fixture in each of the two new test files. A future test file that starts `FileServer` would not get it; consider moving it into `httpfiles.py` or `conftest.py` (Claude) — `tests/test_url_read.py:35`

## Implementation
**Status**: complete
**When**: 2026-12-11 10:04 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-1 at `c27d6e9`
**Addressed**: Local Review (Pre-Push) at `8416742` (2026-12-11 09:36 -05:00)
**Commits**: 1d03b0f, 6e57c22, 2e5c4f7, 2c8d6c5, 818700c, 9d58a64, c3af243, 838565e, 943817d, c27d6e9

### Actions
- [x] (must-fix) The 60 s deadline is now enforced by a watchdog. The fetch runs in a daemon worker thread, and the run joins it in 0.1 s slices. At the deadline, or on a stop signal, the fetch's sockets are shut and the time-limit error is raised without waiting for the worker. Each hop still opens with `timeout=left`. design.md and the spec now say the fetch is stopped at the deadline. New tests cover slow headers, a slow chunk-size line, a blocked DNS lookup and SIGINT during a fetch — `src/repos_manifest/fetch_url.py` (`_fetch`, `_Sockets`), `docs/design.md`, `docs/spec.md`, `tests/test_url_read.py`, `tests/httpfiles.py`
- [x] (must-fix) The server's reason phrase is never shown. A status is shown as `HTTPStatus(code).phrase`, or as `HTTP <code>` for an unknown code. Any other text a failure carries is escaped (`_plain`). Tests use an escape-laden phrase, an unknown code and a raw bad status line — `src/repos_manifest/fetch_url.py` (`_status`, `_why`)
- [x] (must-fix) Each redirect target now passes `location.url_problem`, the check `check_url_location` uses, before it is followed. Tests cover `user:pass@`, `user@`, a bad port, a non-ASCII character and an escape character: each is refused, the password is masked, and no second request is made — `src/repos_manifest/fetch_url.py` (`_Redirects`), `src/repos_manifest/location.py`
- [x] (suggestion) A URL on this machine that redirects to plain http on another host now gets one warning that names both URLs. It is given whether the read succeeds or fails — `src/repos_manifest/fetch_url.py` (`Urls.read`)
- [x] (suggestion) A relative base keeps the scheme as written (`HTTP://` stays `HTTP://`) — `src/repos_manifest/location.py` (`resolve_relative_url`)
- [x] (suggestion) Content-Length must be ASCII digits. A chunked body has no length, so it is not checked for ending early. Unit and end-to-end tests added — `src/repos_manifest/fetch_url.py` (`_length`)
- [x] (suggestion) A non-ASCII URL is refused with a reason that says to percent-encode it and to write the host in its `xn--` form — `src/repos_manifest/location.py` (`url_problem`)
- [x] (suggestion) Reworded the message to "is a URL that is not http or https; it must be a path, ..." — `src/repos_manifest/system.py:256`
- [x] (suggestion) Removed `_REDIRECTS` and the `URI` header fallback — `src/repos_manifest/fetch_url.py`
- [x] (suggestion) The proxy-clearing fixture is now autouse in `tests/conftest.py`, so every test gets it — `tests/conftest.py`

### Tests
- tests/test_url_read.py, tests/test_base_url.py, tests/test_url_messages.py, tests/test_system.py: all passed
- Full suite, run once serially: 2 failed, 2532 passed in 971.21s. The 2 failures are the known version tests in tests/test_cli.py, which fail when the package is not installed.

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-11 10:09 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**Branch**: feature/issue-1 at `837deb3`
**Base**: main
**Depth**: Deep (reason: whole-branch diff ~2600 lines across 27 files; network fetching of untrusted input)
**Must-fix**: 1 | **Suggestions**: 6
**Round**: 2 | **Ship**: recommended — round 2: 1 mechanical must-fix (prev 3), not rising; fix and ship rather than another full round

Reviewers: static analysis (flake8 with the project's args: clean), governance, plan drift (plan covers Part B; no drift), Claude adversarial, Gemini (complete), Codex (complete). Fix diff reviewed: a49871d..c27d6e9. All three round-1 must-fix are resolved: the watchdog bounds trickled headers and chunk lines, the reason phrase never reaches stderr (HTTPStatus phrase, other text escaped), and each redirect target passes `url_problem` before it is followed. The round-1 suggestions are all addressed. Watchdog tests run 5 times (10 tests each): no flakiness. Not taken: Codex's unsolicited `206` (a server can send any bytes with a 200 just as well) and its plan-scope note (plan.md covers Part B).

### Findings
- [x] (must-fix) The watchdog decides a timeout by `worker.is_alive()` after `sockets.shut()`: the shut makes a blocked `read1` return EOF, so a body with no Content-Length (close-delimited http, or https with a ragged EOF) returns its partial bytes, and if the worker ends before line 251 the truncated body is accepted as the manifest (with a length or chunked, the wrong message is shown instead). Reproduced with a 10-20 ms delay after the shut (20 of 20 accepted). Record that the wait expired, or that the sockets were shut, before shutting, and refuse with the time-limit message whatever the worker returns; add a test (all four reviewers) — `src/repos_manifest/fetch_url.py:248`
- [x] (suggestion) The shut cannot interrupt a TLS handshake (`wrap_socket` detaches the raw socket's fd before `do_handshake`; the SSL socket is added only after it). An abandoned worker also still completes a TCP connect, or opens a new redirect hop after a stop signal, before its socket is shut. What the user sees is unaffected; the worker lingers. Fix the tracking (for example a `dup()` of the raw socket) or correct the `_Sockets.connection` docstring (Claude adversarial reproduced; Gemini, Codex) — `src/repos_manifest/fetch_url.py:154`
- [x] (suggestion) `urljoin` strips tab, CR and LF before `url_problem` sees the redirect target, so a `Location` holding a tab is followed with it removed, not refused as a manifest's URL would be. Check the raw `Location` too (Gemini, Codex) — `src/repos_manifest/fetch_url.py:109`
- [x] (suggestion) A Content-Length of more than 4300 digits makes `int()` raise `ValueError`, reported as "is not a URL that can be read"; treat an over-long length as over the limit (Gemini) — `src/repos_manifest/fetch_url.py:303`
- [x] (suggestion) `if reason` tests an exception's truthiness, which is always true; test `str(reason)` so an empty message gives the class name (Gemini) — `src/repos_manifest/fetch_url.py:345`
- [x] (suggestion) The module docstring says no user name or password is sent, but urllib's proxy handler sends `Proxy-Authorization` from a `user:pass@` in `http_proxy`/`https_proxy`; say so (Claude adversarial) — `src/repos_manifest/fetch_url.py:25`
- [x] (suggestion) Timing bounds are tight for a loaded machine (`elapsed < 1.0` against a 0.5 s limit), and `test_a_stop_signal_is_not_kept` replaces `read_url`, so the watchdog is never run through `Urls` (Claude adversarial) — `tests/test_url_read.py:166`, `tests/test_url_read.py:425`

## Implementation
**Status**: complete
**When**: 2026-12-11 10:35 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-1 at `aa8be30`
**Addressed**: Local Review (Pre-Push) at `837deb3` (2026-12-11 10:09 -05:00)
**Commits**: 2616959, c2ce671, 1911d6b, da3a59a, d60837c, 332b1d6, 9a20cd6, aa8be30

### Actions
- [x] (must-fix) `_fetch` sets `abandoned` before `sockets.shut()` and refuses with the time-limit message once it is set, whatever the worker hands back; a stop signal goes up from the `finally`. Deterministic test: the worker ends only after the shut, and the patched shut joins it before the waiting thread looks (fails on the old code, passes now) — `src/repos_manifest/fetch_url.py:248`
- [x] (suggestion) `_Sockets` keeps a `dup()` of each socket as it connects, so a shut reaches the TLS handshake; the duplicates are closed by `release()` when the worker ends. `check()` refuses a connect and a new redirect hop once the sockets are shut. Tests: a stop signal during a handshake that never answers ends the worker at once (fails on the old tracking); a shut `_Sockets` connects nothing and follows no redirect — `src/repos_manifest/fetch_url.py:154`
- [x] (suggestion) The raw `Location` is checked by a new `location.url_text_problem` (control/invisible character, white space, not ASCII; `url_problem` now uses it) before `urljoin`. Tests for tab, CR/LF, LF and leading/trailing white space — `src/repos_manifest/fetch_url.py:109`
- [x] (suggestion) A Content-Length with more significant digits than the limit is read as the limit and one byte (refused as too large); leading zeros are stripped before `int` — `src/repos_manifest/fetch_url.py:303`
- [x] (suggestion) `_why_raw` tests `str(reason)`, so an empty message gives the class name (kept in the shape the url-message scan reads, aa8be30) — `src/repos_manifest/fetch_url.py:345`
- [x] (suggestion) The module docstring says a proxy's user name and password from the environment are sent to that proxy in `Proxy-Authorization` — `src/repos_manifest/fetch_url.py:25`
- [x] (suggestion) Timing bounds loosened (to 3 s or 5 s; the shared-deadline test now separates 3 s from 5.5 s), and two tests run the real watchdog through `Urls`: a time-limit failure kept for the run, and a stop signal not kept — `tests/test_url_read.py:166`, `tests/test_url_read.py:425`

### Checks
- tests/test_url_read.py: 94 passed
- tests/test_base_url.py: 33 passed
- tests/test_url_messages.py: 62 passed
- watchdog tests (15), 5 runs: 15 passed each time
- full suite, serial: 2 failed, 2547 passed in 974.03s (the 2 are the known version tests in tests/test_cli.py, which need the package installed)

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-11 10:37 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**Branch**: feature/issue-1 at `1d46fd0`
**Base**: main
**Depth**: Deep (reason: round 3 convergence check per handoff)
**Must-fix**: 0 | **Suggestions**: 0
**Round**: 3 | **Ship**: recommended — no must-fix findings; the round-2 must-fix and all 6 suggestions are resolved

Scope: the round-2 entry (at 3b585d9) and the fix diff c27d6e9..aa8be30. Cross-model: skipped (round-3 convergence check, per handoff). Static analysis: flake8 with the project's args on fetch_url.py, location.py, tests/test_url_read.py: clean. Tests: tests/test_url_read.py, tests/test_url_messages.py, tests/test_base_url.py: 189 passed (full suite not rerun, per handoff).

Checked: `abandoned` is set before `sockets.shut()` and only while the worker is alive, so a body cut short by the shut is never used; a stop signal still goes up from the `finally`. `_Sockets`: `shut()` and `release()` both hold the lock, so no duplicate is shut after it is closed and none is closed twice; `release()` runs in the worker's `finally` after the response is closed, and a shut after it finds an empty list; each `dup()` is taken from a freshly connected socket, never a closed one; a shutdown through the duplicate reaches the shared connection, the TLS handshake included. `check()` raises `_Refused`, which urllib does not wrap and the worker re-raises; it only fires once the fetch is abandoned. `url_problem` keeps its messages and order (control character, not http(s), white space, not ASCII). `_length` and `_why_raw` fixes are correct.

### Findings
- [ ] No issues found. LGTM.

## Checkpoint
**Status**: complete
**When**: 2026-12-11 10:37 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (the round-3 convergence check at 0809c2f approved, with 0 must-fix and 0 suggestions)
**After**: publish
**Decision**: publish

Part B is ready to publish. Rounds 1 and 2 used Gemini and Codex and found 3 must-fix and then 1, all fixed. The round-3 convergence check approved.

## Integrated Review
**Status**: complete
**When**: 2026-12-11 10:38 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #40 at `e0c0b7f`
**Sources**: 2 (Local Review (Pre-Push) @ `1d46fd0` (covers e0c0b7f via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

PR 40 has no GitHub reviews and no conversation comments. The round-3 convergence review at `1d46fd0` approved with 0 must-fix and 0 suggestions; the commits since (0809c2f, e0c0b7f) touch only this issue's progress.md. Rounds 1 and 2 had all their findings fixed. CI at e0c0b7f: pre-commit and package pending; tests skipped (it runs only on push). ci_wait is never.

### Findings
None open.

### False positives
None.

## Local Review
**Status**: complete
**When**: 2026-12-11 10:40 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #40 at `fd115e9`
**Depth**: Deep (reason: cold read, cross-model only: codex, per handoff)
**Must-fix**: 0 | **Suggestions**: 4

Codex completed. It rated its four findings must-fix. The lead rated each a suggestion: none gives a wrong result in a common case, and none is a security problem beyond the owner's fixed decisions. Findings 3 and 4 were reproduced on Python 3.14.

### Findings
- [ ] (suggestion) Unsolicited 206 Partial Content (or any non-200 2xx) is taken as the whole manifest; refuse a status other than 200 before reading the body — `src/repos_manifest/fetch_url.py:308`
- [ ] (suggestion) Redirect `Location` is joined with `urljoin`, which collapses `//` (`/dir//m.yaml` + `base.yaml` gives `/dir/base.yaml`), unlike the relative-base resolver that keeps empty segments — `src/repos_manifest/fetch_url.py:126`
- [ ] (suggestion) Through an http proxy, urllib sends the URL's `#fragment` in the request target (`Request.set_proxy` uses `full_url`); drop the fragment from the requested URL (first hop and redirects), keep it for identity — `src/repos_manifest/fetch_url.py:306`
- [ ] (suggestion) An abandoned worker that finishes name lookup after the deadline still starts a connection attempt (`check()` runs before `create_connection`, and the socket is shut only once it returns); the result is never used, so it costs a wasted connection, not a wrong result — `src/repos_manifest/fetch_url.py:201`

## Integrated Review
**Status**: complete
**When**: 2026-12-11 10:41 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #40 at `fd115e9`
**Sources**: 2 (Local Review @ `fd115e9` (Codex cold read, recorded at 8db6ceb), CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

CI rollup at `fd115e9`: pre-commit success, package success, `tests (Python ...)` skipped (by design: `.github/workflows/test.yml:14` runs the tests on push only). No GitHub reviews or conversation comments on the PR. Each of the four Local Review suggestions was checked against the code and confirmed; the severity downgrade from Codex's must-fix stands (none gives a wrong result on a conforming server, and none sends a secret).

### Findings
- [x] (suggestion, Local Review @ `fd115e9`) Any 2xx is taken as the whole manifest: urllib's `HTTPErrorProcessor` passes 200-299, and the `total < length` check cannot catch an unsolicited 206 (its `Content-Length` is the partial length), so a misbehaving server's fragment, or a 204's empty body, is parsed as the manifest; refuse a status other than 200 before reading — `src/repos_manifest/fetch_url.py:308`
- [x] (suggestion, Local Review @ `fd115e9`) A relative redirect `Location` is joined with `urljoin`, which collapses empty segments (`urljoin('http://h/dir//m.yaml', 'base.yaml')` gives `http://h/dir/base.yaml`, checked), unlike `resolve_relative_url`, which keeps `a//b` (`location.py:135`); join with the same RFC 3986 rule — `src/repos_manifest/fetch_url.py:126`
- [x] (suggestion, Local Review @ `fd115e9`) Through an http proxy the `#fragment` goes into the request target: `Request.set_proxy` sets `selector = full_url`, which keeps the fragment (checked: `http://h/m.yaml#frag`); `url_problem` does not refuse a fragment in the manifest's URL or a redirect target. Request the URL without its fragment (first hop and each redirect), keep it for naming — `src/repos_manifest/fetch_url.py:306`
- [x] (suggestion, Local Review @ `fd115e9`) `sockets.check()` runs before `create_connection`, which does the name lookup itself, so an abandoned worker whose lookup answers after the deadline still makes a TCP connection; `add` shuts it at once and the result is never read, so it costs one wasted connection, not a wrong result — `src/repos_manifest/fetch_url.py:201`

### False positives

## Checkpoint
**Status**: complete
**When**: 2026-12-11 10:41 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (four small, confirmed suggestions from the cold read; fixing them is cheaper than asking the owner to merge past them, and the owner chose fix-first on PR 37)
**After**: findings
**Decision**: address

Fix the four open suggestions in the Integrated Review at 990bc4c: refuse any status other than 200; keep empty path segments when joining a relative redirect; drop the fragment from the requested URL; check after name resolution before connecting.

## Implementation
**Status**: complete
**When**: 2026-12-11 11:01 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #40 at `4cc584f`
**Addressed**: Integrated Review at `fd115e9` (2026-12-11 10:41 -05:00)
**Commits**: cbffab8, 31db446, 7dccb48, 4cc584f

### Actions
- [x] A final status other than 200 is refused before the body is read, named with `HTTPStatus` (`the server answered 206 Partial Content, not 200 OK`); test for 204, 206 and 299 — `src/repos_manifest/fetch_url.py:308`
- [x] A relative redirect `Location` is joined by RFC 3986 with `location.join_reference`, which uses `resolve_relative_url`'s directory rule and `_remove_dot_segments` (empty segments kept; a climb above the root refused); an absolute one is taken as it is, then `url_problem`; `urljoin` is no longer used; tests with a server (`/dir//m.yaml` to `b.yaml`) and on the handler — `src/repos_manifest/fetch_url.py:126`
- [x] The first hop and each redirect are requested without the `#fragment` (`_without_fragment`); `followed` and messages keep the URL as written; test through a proxy — `src/repos_manifest/fetch_url.py:306`, `:140`
- [x] `_connect` looks the name up (`getaddrinfo`), runs `sockets.check()` before each address is tried, gives each attempt the whole timeout and raises the last error as `create_connection` does; tests for a late lookup after the shut (no connection accepted) and for two addresses — `src/repos_manifest/fetch_url.py:201`

### Suites
- `tests/test_url_read.py`: 107 passed
- `tests/test_base_url.py`: 33 passed
- `tests/test_url_messages.py`: 62 passed
- Full suite, serial: 2 failed, 2560 passed (the two `tests/test_cli.py` version tests that fail when the package is not installed)

## Local Review
**Status**: complete
**When**: 2026-12-11 11:03 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #40 at `275980b`
**Depth**: Deep (reason: round 3 convergence check per handoff; scope: the four suggestions in the Integrated Review at 990bc4c and the fix diff fd115e9..4cc584f)
**Must-fix**: 0 | **Suggestions**: 1

Cross-model: skipped (round-3 convergence check, per handoff). All four findings resolved. Status: only 200 read (204/206/299 tested). `join_reference`: every RFC 3986 5.4.1 normal example checked and correct, including `//g` (network-path, scheme kept from base), `?y` (base path, new query), `` (empty: base path and query, no fragment), `#s`; a climb above the root is refused (deliberate, as `resolve_relative_url`). Fragment: first hop and each redirect requested via `_without_fragment`; `req.full_url` (the join base) carries none. `_connect`: `getaddrinfo(host, port, 0, SOCK_STREAM)` as `create_connection`; `check()` outside the try before each address; `source_address` bound when set; IPv6 by family from getaddrinfo; whole timeout per address; a failed socket is closed; last error raised; positional call matches `http.client` (3.10-3.14); TCP_NODELAY is set by `http.client` after return. No new defect. `tests/test_url_read.py`: 107 passed at 275980b.

### Findings
- [ ] (suggestion) `_SCHEME` was inserted between the comment "What the tool says of a URL with a user name or a password." and `_NO_CREDENTIALS`, so that comment now sits over the regex; move `_SCHEME` (with its own comment) above it — `src/repos_manifest/location.py:72`

## Integrated Review
**Status**: complete
**When**: 2026-12-11 11:04 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #40 at `275980b`
**Sources**: 2 (Local Review @ `275980b`, CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

### Findings
- [x] (suggestion, Local Review @ `275980b`) `_SCHEME` and its comment sit between the comment "What the tool says of a URL with a user name or a password." and the `_NO_CREDENTIALS` message string it describes; move `_SCHEME` (with its own comment) above that comment — `src/repos_manifest/location.py:72` (deferred: owner merged PR 40 leaving it as it is (2026-12-11))

### False positives

## Checkpoint
**Status**: complete
**When**: 2026-12-11 21:02 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: findings
**Decision**: merge

Asked "Merge PR 40 now, leaving F1 as it is?" (F1: location.py:72, `_SCHEME` sits between a comment and the message it describes), the owner answered: "Merge (Recommended)". The Codex cold read already ran on this PR (8db6ceb).
