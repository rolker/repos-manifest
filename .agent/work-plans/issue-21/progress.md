---
issue: 21
---

# Issue #21 — Rewrite the README as a public front page

## Issue Review
**Status**: complete
**When**: 2026-12-08 13:40 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Issue**: #21

### Scope Assessment

**Well-scoped?** Yes — one document rewrite plus moving detail into `docs/design.md` and a new `docs/install.md`; one PR. The owner checkpoint (see the finished README before a PR) is part of the scope.
**Right repo?** Yes — the project's own front page and docs.
**Serves**: the project's main goal (README.md#Goals, "manage a large project made up of multiple git repositories") by letting a newcomer judge fit and try it — no design section (documentation only; moved detail lands under `docs/design.md#commands` subsections and `docs/design.md#where-repos-are-fetched-from`).
**Design picture?** No change — the design is not altered; only where text lives.
**Dependencies**: none identified.

### Principle Alignment

| Principle | Status | Notes |
|---|---|---|
| A change includes its consequences | Action needed | README detail found in no `docs/` file today, which item 5/6/8 would otherwise drop: (a) the `ros-manifest` rename note of 2026-11-18 (item 3 says it "leaves the README" but not where to); (b) the leftover earlier-format cache paragraph (`.repos-manifest-cache` / `.ros-manifest-cache`, `REPOS_MANIFEST_GIT_TIMEOUT`); (c) `--version` printing the old version in an editable install until reinstalled; (d) the "Why another tool" survey (west, Android repo, kas, rosinstall_generator, vcspull, vcs2l's `extends`) — item 7 shortens it, no file holds the long form; (e) Development: the `colcon`-marked tests and `REPOS_MANIFEST_REQUIRE_COLCON=1` (only README says it). Everything else checked (masking, partial-clone rename detection, clean filters, `fetch_from` rules, `--packages-skip`, PATH search, `pipx inject`/uv) is already in `docs/design.md`. The plan should name a destination for each of (a)-(e). |
| Keep one current design | OK | Moved detail goes into the design sections that already own each command; no second copy should stay in the README (one sentence + link per command, as item 5 says). |
| Verify before claiming | Watch | The constraint "every link to a `docs/design.md` anchor resolves" is not checked by `tests/test_documents.py` (it only bans naming the workspace's caller). The plan should say how anchors are checked (a one-off script, or a small test). |
| Test what breaks | OK | Docs-only; `tests/test_documents.py` globs `README.md` + `docs/*.md`, so a new `docs/install.md` is covered automatically. |
| Only what's needed | OK | `docs/install.md` solves a named problem (install variants that crowd the front page). |

### ADR Applicability

| ADR | Triggered | Notes |
|---|---|---|
| 0017 — Design document is the current picture | Partly | No design change, but moved detail must land in the matching `docs/design.md` sections, not a new parallel doc. |
| 0013 — progress.md vocabulary | Yes | This entry. |

### Consequences

- `goals=README.md#Goals`: keep the `## Goals` heading text exactly (GitHub anchor `#goals`); moving the section below the quick start is fine.
- PyPI renders `README.md` as `long_description` (`readme = "README.md"`, setuptools): every link must stay an absolute `https://github.com/rolker/repos-manifest/blob/main/...` URL (incl. `docs/install.md` and `LICENSE`), badges must be absolute image URLs (CI badge from `.github/workflows/test.yml`, workflow name `test`), and no relative images. A `twine check` on a built sdist/wheel would confirm rendering.
- `.agents/README.md` line 104 describes the `test_documents.py` rule for `README.md`/`docs/`; still true, no edit needed.
- `tools/nightly.sh` header already lists exit codes 0/1/2/4/124, so item 8 drops nothing there.

### Recommendations

- Settle with the owner how "the Goals section keeps its words" relates to item 4: today `## Goals` (lines 9-67) contains the concepts table, the "This repo holds..." paragraph, the eight-bullet list and the vcs/colcon/rosdep line. If the table moves out as its own section after the quick start, Goals loses words; if Goals keeps everything, it is ~58 of the 120-150 target lines. The plan should state which.
- Name a home for each README-only item (a)-(e) above: e.g. the survey to a `docs/` file of its own or a "Why" section of `docs/design.md`, the rename and cache notes to `docs/install.md` (upgrading), the `--version` caveat to `docs/install.md`, the colcon-test note to a short Development line or the `tools/nightly.sh`/`tests/conftest.py` header.
- The quick start with `--distro-dirs` sources `<distro>/setup.bash` (README line 238); the quick start should match the layout it uses.
- Check anchors and PyPI rendering explicitly before showing the owner (a link/anchor check against `docs/design.md` headings, and `twine check`), and say in the hand-back which ran.

### Actions
- [ ] README detail found in no `docs/` file today, which item 5/6/8 would otherwise drop: (a) the `ros-manifest` rename note of 2026-11-18 (item 3 says it "leaves the README" but not where to); (b) the leftover earlier-format cache paragraph (`.repos-manifest-cache` / `.ros-manifest-cache`, `REPOS_MANIFEST_GIT_TIMEOUT`); (c) `--version` printing the old version in an editable install until reinstalled; (d) the "Why another tool" survey (west, Android repo, kas, rosinstall_generator, vcspull, vcs2l's `extends`) — item 7 shortens it, no file holds the long form; (e) Development: the `colcon`-marked tests and `REPOS_MANIFEST_REQUIRE_COLCON=1` (only README says it). Everything else checked (masking, partial-clone rename detection, clean filters, `fetch_from` rules, `--packages-skip`, PATH search, `pipx inject`/uv) is already in `docs/design.md`. The plan should name a destination for each of (a)-(e).
- [ ] Settle with the owner how "the Goals section keeps its words" relates to item 4: today `## Goals` (lines 9-67) contains the concepts table, the "This repo holds..." paragraph, the eight-bullet list and the vcs/colcon/rosdep line. If the table moves out as its own section after the quick start, Goals loses words; if Goals keeps everything, it is ~58 of the 120-150 target lines. The plan should state which.
- [ ] Name a home for each README-only item (a)-(e) above: e.g. the survey to a `docs/` file of its own or a "Why" section of `docs/design.md`, the rename and cache notes to `docs/install.md` (upgrading), the `--version` caveat to `docs/install.md`, the colcon-test note to a short Development line or the `tools/nightly.sh`/`tests/conftest.py` header.
- [ ] The quick start with `--distro-dirs` sources `<distro>/setup.bash` (README line 238); the quick start should match the layout it uses.
- [ ] Check anchors and PyPI rendering explicitly before showing the owner (a link/anchor check against `docs/design.md` headings, and `twine check`), and say in the hand-back which ran.

## Checkpoint
**Status**: complete
**When**: 2026-12-08 13:42 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: issue-actions
**Decision**: proceed

The owner answered "Split, words kept" to finding 1: `## Goals` keeps the four goal paragraphs and the "built for ROS 2" paragraph, words unchanged; the concepts table, the "This repo holds" paragraph, the eight bullets and the "not meant to replace vcs or colcon" line move, words unchanged, into a new "What it does" section near the top.

Host directions for the plan (mechanism, listed for veto): (a) the rename note goes to a new `CHANGELOG.md` (entries for 0.1.0 and 0.2.0, the rename under 0.2.0's notes); (b) the old format's leftover cache and (c) the editable-install `--version` note go to `docs/install.md`; (d) the full "Why another tool" survey goes to `docs/design.md`, the README keeping a short list that links there; (e) the `colcon`-marked tests and `REPOS_MANIFEST_REQUIRE_COLCON=1` keep one sentence in the README's Development section. Before the owner sees it: a script check that every `docs/design.md#anchor` link in README.md and docs/install.md resolves to a heading, `twine check --strict` on a built sdist, and the documents test. The quick start sources `<distro>/setup.bash` when it uses `--distro-dirs`. No push of the rewrite and no PR until the owner has seen the finished README.

## Plan Authored
**Status**: complete
**When**: 2026-12-08 13:47 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Plan**: `.agent/work-plans/issue-21/plan.md` at `807aea3`

README rewritten to ~150 lines: header (badges, pitch, status line), quick start, `## What it does` (README 30-67) and `## Goals` (README 11-28) moved word for word, command table with design links, tightened Installing, short Why/Development/License. Detail moves to new `docs/install.md`, a new `## Why another tool` in `docs/design.md`, and a new `CHANGELOG.md` (added to `tests/test_documents.py`). Checks before the owner sees it: anchor script, word-for-word diff of moved blocks, `twine check --strict` plus a `readme_renderer` Markdown render, `tests/test_documents.py`. Owner veto: rename note placed under 0.1.0 (the rename predates the v0.1.0 tag), not 0.2.0 as direction (a) said.

## Plan Review
**Status**: complete
**When**: 2026-12-08 13:45 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: needs-work

**Issue**: #21 — Rewrite the README as a public front page
**Plan**: `.agent/work-plans/issue-21/plan.md` at `807aea3`
**Branch**: `feature/issue-21`

Repository: rolker/repos-manifest

### Evaluation

| Dimension | Verdict | Notes |
|---|---|---|
| Scope | Good | Five files (README, new `docs/install.md`, new `CHANGELOG.md`, one section of `docs/design.md`, one line of `tests/test_documents.py`); one PR, opened only after the owner has seen the result. |
| Issue alignment | Needs work | Covers the issue and all Issue Review actions; the Checkpoint's split (Goals 11-28, What it does 30-67, both word for word) is applied exactly. Serves: "`README.md#goals` (manage a large multi-repo project) by letting a newcomer judge fit and try it; no design section (documentation only)" - checked, `## Goals` heading kept. Gap: the quick start's manifest would not work as written (finding 1). |
| File targeting | Good | Every README line has a home: 1-7 header/CHANGELOG, 11-67 moved, 69-99 design.md, 101-244 dropped after a sentence check, 248-273 and 282-286 kept, 275-280/288-314 install.md, 316-328 Development, 330-338 dropped (nightly.sh header). Spot-checked the "What works today" detail against design.md: git 2.23 (2347, 2367), `bash`/colcon search (1577), insteadOf/ls-remote (559-562), `heads/`/`tags/` (1021), sparse checkout (982), `fallback: true` (2449), add-distro `--manifest-ref` (408) - all present. |
| Consequences | Good | PyPI long_description (absolute links, render check), `#goals` anchor, `DOCUMENTS` for CHANGELOG, `.agents/README.md` unchanged. |
| Principle alignment | Good | Verification steps (anchor script, word-for-word diff against `main`, build + `twine check --strict` + `readme_renderer`, documents test) are concrete; docs-only, no new test beyond the DOCUMENTS line. |
| ADR compliance | Good | 0017 (survey into design.md, no design change), 0013 (entries). |
| ROS conventions | N/A | Documentation only. |

CLI check (`src/repos_manifest/cli.py`): `show` takes the manifest as an optional positional, `init` as a required positional, `resolve`/`validate` use `--manifest`; `init` syncs (clones) itself, so `show` -> `init <manifest> --role developer --distro jazzy` -> `build` -> `source setup.bash`, then `sync` + `build`, matches `docs/design.md#commands` for a flat system. `pipx install 'repos-manifest[vcs]'` matches the `vcs` extra. Rename placement: `bfcc329` (rename) is 2026-11-18 and `v0.1.0` is tagged 2026-12-05, so putting the note under 0.1.0 is factually right; it departs from host direction (a) and is correctly flagged for the owner's veto.

### Findings

1. **[Issue alignment] Medium** — The quick start's manifest is "cut down from `docs/spec.md#example`" and run with `--role developer`, which switches on the `simulation` group. In that example `https://github.com/CCOMJHC/vrx.git` does not exist (`git ls-remote`: "Repository not found"), `git@github.com:example/site_config.git` is a placeholder, and `unh_marine_autonomy` has no `rolling` branch. A reader copying the quick start would see `init` fail. Resolution: say in the plan that every repo and version in the quick-start manifest is public and exists (checked with `git ls-remote` in step 5), or pick repos that do; the distro override may name a version that exists on another distro only if the text says the quick start uses jazzy.
2. **[Issue alignment] Low** — `build` on the example's repos needs a ROS 2 environment sourced and their dependencies installed (`rosdep`, per `docs/design.md#not-covered`). The quick start should say so in one line, or use repos that build with plain CMake.
3. **[File targeting] Low** — The Commands table's per-command links: design.md has no `### init`, `### add-distro` or `### validate` heading; the targets are `#setting-up-with-init`, `#adding-a-distro` and `#what-is-built` (or `#commands`). The anchor script will catch a wrong one; noting so the table is written right the first time.
4. **[Issue alignment] Low (owner)** — The rename-under-0.1.0 change to direction (a) must be put to the owner with the finished README (plan step 6), not only left in the plan's Open Questions.

### Summary

The plan is sound: every README block has a home, the owner's two blocks move word for word with a diff check against `main`, and the commands match the current CLI. One fix before implementation: the quick start's manifest must use repos and versions that exist, since the spec example it is cut from names a missing repo.

### Recommended Actions

- [ ] Amend the plan so the quick-start manifest uses public repos and versions that exist, and add a `git ls-remote` check of each to step 5.
- [ ] Add one line to the quick start on the ROS 2 environment and `rosdep` that `build` needs (or choose repos that need neither).
- [ ] Use `#setting-up-with-init`, `#adding-a-distro` and `#what-is-built`/`#commands` as the link targets for `init`, `add-distro` and `validate`.
- [ ] Put the rename-version choice (0.1.0 vs direction (a)'s 0.2.0) to the owner with the finished README.

## Checkpoint
**Status**: complete
**When**: 2026-12-08 13:46 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (the review's findings are concrete and local to the quick start and the link targets; they are folded into the implementation rather than a second plan round)
**After**: plan
**Decision**: proceed

Fold the Plan Review's findings (e4da26c) into the implementation:
1. The quick-start manifest uses public repos and versions that exist, for every distro and group the quick start's role turns on; step 5 checks each with `git ls-remote <url> <version>` and the README is not shown to the owner until all pass. Keep it small (three to five repos, two layers, one group, one optional repo only if it is real and public).
2. One line in the quick start: `build` on ROS 2 repos needs the ROS 2 environment sourced and `rosdep install` run first.
3. The Commands table links existing `docs/design.md` headings (`#setting-up-with-init`, `#adding-a-distro`, `#what-is-built` or `#commands`); the anchor script checks them all.
4. The changelog's 0.1.0 placement of the rename is shown to the owner with the finished README.

## Implementation
**Status**: complete
**When**: 2026-12-08 13:50 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Plan**: `.agent/work-plans/issue-21/plan.md` at `807aea3`, with the Checkpoint of 13:46 folded in

### Commits

- `2052904` design: move the "Why another tool" survey here from the README
- `e489545` docs: add install.md for the installs the README no longer shows
- `93ac278` Add CHANGELOG.md for 0.1.0 and 0.2.0, with the rename note
- `f52fa17` README: rewrite as a public front page

### What changed

- `README.md` (338 -> 222 lines): header (PyPI, CI `test`, license badges; pitch; who it is for; "Pre-1.0" status line; links to spec, design, roadmap), `## Quick start`, `## What it does` (main 30-67, word for word), `## Goals` (main 11-28, word for word), `## Commands` (table of the eight built commands, each linking its design heading, plus the `fetch_from`, https/ssh and earlier-format notes), `## Installing`, `## Why another tool` (four bullets), `## Development`, `## License`. Every link absolute.
- Quick start manifest: `geographic_info` (`ros2`, layer underlay), `ros2/examples` (`jazzy`, rolling override `rolling`, layer core), `ros/ros_tutorials` (`jazzy`, rolling `rolling`, group `gui`); roles `robot: []`, `developer: [gui]`; distros jazzy and rolling. One sentence before the commands says `build` needs ROS 2 sourced and `rosdep` first, and the block runs `source /opt/ros/jazzy/setup.bash` and `rosdep install --from-paths underlay/src core/src --ignore-src -y` before `build`.
- `docs/design.md`: new `## Why another tool` before `## What the tools rely on` (main 71-99, word for word).
- `docs/install.md` (new): from a clone (pip `-e`, `.[vcs]`, pipx `-e`, uv `--with`), an install with no vcs, the installed version, upgrading (earlier-format cache). Only change in moved words: "here from this directory" -> "here from the clone's directory".
- `CHANGELOG.md` (new): 0.2.0 and 0.1.0; the rename note under 0.1.0. `tests/test_documents.py` `DOCUMENTS` now includes it.

### Checks

| Check | Result |
|---|---|
| Anchor script (README.md, docs/install.md, CHANGELOG.md vs design.md headings; `#goals` in README) | 14 links, 0 bad; `#goals` present |
| Word-for-word diffs vs `git show main:README.md` | What it does (30-67), Goals (11-28), survey (71-99), install blocks (275-280, 289, 300-306, 308-310, 312-314): empty; 292-298 differs only in the cross-reference above; rename note: same words |
| `git ls-remote` of each quick-start repo and version | 5/5 found (geographic_info ros2; examples jazzy, rolling; ros_tutorials jazzy, rolling) |
| Quick-start manifest (extracted from README) | `validate` valid for all 4 role/distro pairs; `init --role developer --distro jazzy --yes` in the scratchpad cloned all 3 repos (no jazzy on this host, so `build` not run) |
| `python -m build` + `twine check --strict` | PASSED (wheel and sdist) |
| readme_renderer Markdown (GFM) render of the built sdist's description | renders; no non-absolute link (only the renderer's own `#user-content-` heading anchors) |
| `pytest tests/test_documents.py` | 13 passed |
| `wc -l README.md` | 222 |

### For the owner

- README is 222 lines, not the plan's ~150: the two moved blocks take 58 lines with headings and the quick start's real manifest takes 33.
- Rename note placed under 0.1.0 (rename 2026-11-18 predates the v0.1.0 tag), not 0.2.0 as direction (a) said: a one-line move if vetoed.
- Nothing pushed; no PR.

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-08 13:54 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: changes-requested

**Branch**: feature/issue-21 at `c7332c4`
**Base**: main
**Depth**: Deep (reason: 200+ changed lines; documentation only)
**Must-fix**: 2 | **Suggestions**: 9
**Round**: 1 | **Ship**: continue — round 1: 2 must-fix; first round always re-reviews after fixes

Checked: Goals and What it does diff empty against main:11-28 and main:30-67 (word for word); every design.md anchor resolves; quick-start manifest validates (worktree cli), its branches exist (ls-remote); CHANGELOG matches tags v0.1.0/v0.2.0 and workflows; old "What works today" sampled, each claim found in docs/design.md. Cross-model: gemini complete, codex complete.

### Findings
- [x] (must-fix) Quick-start block breaks on copy-paste: `init` asks before cloning, so the pasted lines after it (`source /opt/ros/jazzy/setup.bash` ...) become the answer and setup aborts; split the block after `init` (or note the question), and `show` then `init` print the same preview twice (gemini) — `README.md:64-72`
- [x] (must-fix) Quick start's prerequisites are incomplete for a fresh machine: ROS 2 Jazzy installed, `colcon` (ros-dev-tools; the `[vcs]` extra does not bring it), `rosdep init`/`rosdep update` done, pipx; one line before the block (codex, Claude adversarial) — `README.md:59-61`
- [x] (suggestion) "Later, to update" runs `build` in the shell that sourced the system's `setup.bash`; `build` warns (`build.py` own_prefix_warnings); say to update from a new shell with only `/opt/ros/jazzy` sourced (all three reviewers) — `README.md:74-79`
- [x] (suggestion) Pitch says "a branch per distro for the repos that have one", but `geographic_info` has a `jazzy` branch and is pinned to `ros2` for both distros; pin jazzy→`jazzy`, rolling→`ros2`, or reword — `README.md:22,34`
- [x] (suggestion) The `[vcs]` block lists the pipx and venv lines together with no `# or` and no venv creation, unlike the block above; merge the two blocks into one — `README.md:169-181`
- [x] (suggestion) README says install.md covers "upgrading", but its Upgrading section only covers the old cache; add `pipx upgrade repos-manifest` / `pip install -U`, or rename — `README.md:193`, `docs/install.md:47-51`
- [x] (suggestion) "One on `PATH` is used first" drops "absolute entries only" (empty and relative entries are not searched, `sync.py:90`); Development line likewise drops that a `vcs` on PATH wins over the test extra's — `README.md:191,214`
- [x] (suggestion) CHANGELOG overstates the release triggers: TestPyPI only from `main`; PyPI only for a `v*` tag on main that names the built version (`release.yml:5-7`) — `CHANGELOG.md:9`
- [x] (suggestion) Length 222 vs 120-150 target; owner blocks fill 58 lines, so ~185 is reachable without touching them: cut the Commands trailing notes (fetch_from repeats What it does; earlier-format refusal → CHANGELOG/install.md) — `README.md:156-163`
- [x] (suggestion) Length: "Why another tool" bullets 1-3 repeat the pitch, the concept table and the `base` bullet; keep the survey bullet and the link (~10 → 3 lines) — `README.md:195-204`
- [x] (suggestion) Length: Installing to ~15 lines (one pipx/venv block, `@main` install → install.md, requirements to two lines, design.md "What the tools rely on" has them); Development colcon/nightly detail to one line; also reflow the unwrapped paragraph — `README.md:165-193,212-217`

## Implementation
**Status**: complete
**When**: 2026-12-08 13:57 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-21 at `446cdfb`
**Addressed**: Local Review (Pre-Push) at `c7332c4` (2026-12-08 13:54 -05:00)
**Commits**: a2282fb, 98efbc0, 3dc0ccf, 446cdfb

### Actions
- [x] Quick start split after `init` (answer `y` by hand); `show` dropped, `init` previews the same — `README.md` Quick start
- [x] Prerequisites line: ROS 2 Jazzy, `colcon` from ros-dev-tools, `rosdep init`/`update`, pipx — `README.md` Quick start
- [x] Update from a new shell with only `/opt/ros/jazzy` sourced — `README.md` Quick start
- [x] `geographic_info`: no rolling branch (`git ls-remote`), so the intro is reworded to name `examples` and `ros_tutorials` — `README.md` Quick start
- [x] One pipx/venv install block with `# or` and the venv creation — `README.md` Installing
- [x] install.md Upgrading gains `pipx upgrade repos-manifest` / `pip install -U`; `@main` install moved there — `docs/install.md`
- [x] vcs lookup: "absolute entry of `PATH`"; test extra's vcs vs PATH now in install.md Running the tests — `README.md`, `docs/install.md`
- [x] CHANGELOG release triggers per release.yml — `CHANGELOG.md`
- [x] Commands trailing notes cut (fetch_from in What it does and design.md; pushInsteadOf in design.md; earlier-format refusal moved to install.md Upgrading) — `README.md`
- [x] Why another tool cut to the survey sentence and link — `README.md`
- [x] Installing to 14 lines, Development to one link; test detail moved to install.md "Running the tests"; README 222 -> 187 lines — `README.md`, `docs/install.md`

### Checks
- Goals and What it does diff empty against `git show main:README.md` 11-28 and 30-67.
- Anchor script: 0 bad links in README.md and docs/install.md.
- `git ls-remote`: geographic_info ros2, examples jazzy/rolling, ros_tutorials jazzy/rolling all exist.
- `validate` on the README manifest: valid (4 role/distro resolutions).
- `twine check --strict`: wheel and sdist PASSED; readme_renderer GFM render ok (2 tables, 5 code blocks).
- `pytest tests/test_documents.py`: 13 passed.
- `wc -l README.md`: 187.

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-08 14:01 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**Branch**: feature/issue-21 at `79fc792`
**Base**: main
**Depth**: Deep (reason: 200+ changed lines on the whole branch diff; documentation only)
**Must-fix**: 0 | **Suggestions**: 5
**Round**: 2 | **Ship**: recommended — no must-fix findings; remaining suggestions can be applied or tracked

Checked: all 11 round-1 findings resolved (quick start split after `init`, whose `[y/N]` question and `isatty` refusal match init.py:397-403; prerequisites line; new-shell update; one install block; install.md Upgrading and `@main`; vcs lookup matches gitenv.find_program; CHANGELOG triggers match release.yml; README 187 lines). Goals body and What it does diff empty against main:11-28 and main:30-67. `rosdep --from-paths underlay/src core/src` matches the flat layout (system.layer_src_parts). design.md and install.md anchors resolve; `pytest tests/test_documents.py` 13 passed. Plan drift (no `show` step, Commands notes, Why another tool and Development cut) is the round-1 fixes, recorded in the Implementation entry; not re-raised. Cross-model: gemini complete, codex complete.

### Findings
- [x] (suggestion) Update block: add `source /opt/ros/jazzy/setup.bash` to the block (the prose says it, the copy-paste lacks it), and rerun `rosdep install ...` after `sync`, since tracked branches can add dependencies (codex, gemini) — `README.md:76-81`
- [x] (suggestion) Prerequisites: pipx on a fresh Ubuntu needs `pipx ensurepath` and a new shell, or `repos-manifest init` is "command not found" (Claude adversarial) — `README.md:53-55`
- [x] (suggestion) Venv upgrade `-U repos-manifest` leaves vcs2l as it was; use `-U 'repos-manifest[vcs]'` (gemini, Claude adversarial) — `docs/install.md:62`
- [x] (suggestion) `pipx install '...@main'` refuses when the PyPI install is there; add `--force` or say to uninstall first (Claude adversarial) — `docs/install.md:52`
- [x] (suggestion) The venv install's command is `.venv/bin/repos-manifest` (or activate the venv); the README does not say so (Claude adversarial) — `README.md:162-164`

## Checkpoint
**Status**: complete
**When**: 2026-12-08 14:12 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: publish
**Decision**: address

The owner saw the finished README and answered "apply then open": apply the five suggestions of the round-2 Local Review (Pre-Push) at e6f6fe7, then push and open the pull request.

## Implementation
**Status**: complete
**When**: 2026-12-08 14:13 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**Branch**: feature/issue-21 at `cb2e3c5`
**Addressed**: Local Review (Pre-Push) at `79fc792` (2026-12-08 14:01 -05:00)
**Commits**: 62ad34e, a405122, e7eafa4, cba2ea5, cb2e3c5

Owner's answer at the newest Checkpoint: "apply then open", all five suggestions applied.

### Actions
- [x] Update block sources `/opt/ros/jazzy/setup.bash` and reruns `rosdep install` after `sync`, before `build` — `README.md:76-84`
- [x] Prerequisites: "pipx, then `pipx ensurepath` and a new shell" — `README.md:53-55`
- [x] Venv upgrade is `.venv/bin/pip install -U 'repos-manifest[vcs]'` — `docs/install.md:62`
- [x] `@main` install uses `pipx install --force`, with a sentence saying why; checked in pipx's install command (`--force`: "Modify existing virtual environment"; without it: "is already installed. Not modifying existing installation ... Pass '--force'") — `docs/install.md:50-55`
- [x] Installing names the venv install's command, `.venv/bin/repos-manifest` (comment in the install block) — `README.md:164`

### Checks
- Anchor script (README.md, docs/install.md, CHANGELOG.md vs design.md headings): 11 links, 0 bad; `#goals` present.
- Word for word vs `git show main:README.md`: `## Goals` body = main:11-28, `## What it does` body = main:30-67 (diffs differ only by the heading lines outside those ranges).
- `pytest tests/test_documents.py` (scratchpad venv): 13 passed.
- `python -m build` + `twine check --strict`: wheel and sdist PASSED.
- `wc -l README.md`: 189 (was 187).

## Local Review (Pre-Push)
**Status**: complete
**When**: 2026-12-08 14:13 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**Branch**: feature/issue-21 at `ca36e29`
**Base**: main
**Depth**: Deep (reason: round 3 convergence check per handoff)
**Must-fix**: 0 | **Suggestions**: 0
**Round**: 3 | **Ship**: recommended — no must-fix findings; remaining suggestions can be applied or tracked

Scope: the five suggestions of the round-2 Local Review (Pre-Push) at `79fc792` and `git diff 79fc792..HEAD -- README.md docs/install.md` (9 changed lines). Each resolved as asked: update block sources `/opt/ros/jazzy/setup.bash` and reruns the same `rosdep install --from-paths underlay/src core/src --ignore-src -y` as the first build (README.md:76-83); prerequisites name `pipx ensurepath` and a new shell (README.md:55); venv upgrade is `.venv/bin/pip install -U 'repos-manifest[vcs]'` (docs/install.md:63); `@main` install is `pipx install --force` with one sentence saying why (docs/install.md:49-54); venv command `.venv/bin/repos-manifest` named in the install block comment (README.md:164). Commands correct; nothing outside the five added. Cross-model: skipped (round-3 convergence check, per handoff). Full test suite not run, per handoff.

### Findings
- [ ] No issues found. LGTM.

## Checkpoint
**Status**: complete
**When**: 2026-12-08 14:14 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: publish
**Decision**: publish

The owner's "apply then open": the five suggestions are applied and the round-3 check approved them (b661acd), so the branch is pushed and the pull request opened.

## Integrated Review
**Status**: complete
**When**: 2026-12-08 14:15 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #22 at `c70e63e`
**Sources**: 2 (Local Review (Pre-Push) @ `ca36e29` (covers `c70e63e` via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

No pull-request reviews or conversation comments on #22 (no Copilot review requested; not a gap). The round-3 pre-push review approved with no findings; the commits since (`b661acd`, `c70e63e`) touch only this issue's progress.md. CI at triage: `package` and `pre-commit` in progress, `tests` skipped (runs on push to main only); recorded as read under `ci_wait: never`.

### Findings
None.

### False positives
None.

## Local Review
**Status**: complete
**When**: 2026-12-08 14:16 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #22 at `2fc9cb2`
**Depth**: Deep (reason: cold read, cross-model only: codex, per handoff)
**Must-fix**: 0 | **Suggestions**: 2

### Findings
- [ ] (suggestion) The "A manifest can build on another one ... a published manifest" bullet lost the old README's limit nearby: `base` is read only as local paths today (URL / git `base` not yet); add a short "what works today" note or link to design.md#what-is-built — `README.md:104`
- [ ] (suggestion) Commands table says `status` changes nothing, but it runs a clone's clean filters (Git LFS), which may write or fetch (design.md:1794); say "updates nothing" or leave the absolute out — `README.md:157`

Codex ran (EXIT=0). Its five further findings (show before init in the quick start; fetch_from/https-ssh/earlier-format links; PyYAML and @main install; fuller "Why another tool" and Development sections) were dropped as outline preferences: the detail moved, linked, to docs/install.md and docs/design.md by the owner's choice.

## Integrated Review
**Status**: complete
**When**: 2026-12-08 14:17 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #22 at `e0723ed`
**Sources**: 2 (Local Review @ `2fc9cb2` (covers `e0723ed` via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: all-pass

No pull-request reviews or conversation comments on #22 (no Copilot review requested; not a gap). Both suggestions of the Codex cold read are valid against the code. The `## What it does` and `## Goals` blocks are the owner's text, word for word, so neither fix touches them. CI at triage: `package` and `pre-commit` pass, `tests` skipped (runs on push to main only).

### Findings
- [x] (suggestion, Local Review @ `2fc9cb2`) The "A manifest can build on another one ... start from a published manifest ... without cloning the system first" bullet (owner text, README.md:104) promises more than this version reads: `base` is read only as paths on the local disk; a `base` at a URL or in a git repo is refused (design.md "What is built"; main's README said so at main:103-104). Fix outside the owner block: one sentence under the `## Commands` table, e.g. "In this version a manifest's `base` is read as paths on the local disk; a `base` at a URL or in a git repo is not read yet ([What is built](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#what-is-built))." Never edit the bullet — `README.md`
- [x] (suggestion, Local Review @ `2fc9cb2`) The `status` row says "changing nothing", but `status` runs a clone's clean filters (Git LFS is one), and design.md (status section) says a filter that writes or fetches is outside what `status` can promise. Reword to the design's own claim, e.g. "..., writing nothing in the system directory." — `README.md:157`

### False positives
None.

## Checkpoint
**Status**: complete
**When**: 2026-12-08 14:17 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: host (two one-line edits outside the owner's blocks; the first restores a limit the old README gave readers)
**After**: findings
**Decision**: address

Address both findings of the Integrated Review (6a69fa1): one sentence under the `## Commands` table stating that `base` is read only as a local path for now, linking `docs/design.md#what-is-built`; the `status` row reworded to "writing nothing in the system directory" or the design's own claim. The owner's `## Goals` and `## What it does` blocks stay word for word.

## Implementation
**Status**: complete
**When**: 2026-12-08 14:18 -05:00
**By**: Claude Code Agent (claude-opus-5-5)

**PR**: #22 at `6ea7e9f`
**Addressed**: Integrated Review at `e0723ed` (2026-12-08 14:17 -05:00)
**Commits**: 46e666d, 6ea7e9f

### Actions
- [x] One sentence under the `## Commands` table: for now a manifest's `base` is read only as a path on the local disk, a `base` at a URL or in a git repo is not read yet, linking design.md#what-is-built. Claim confirmed against docs/design.md:2426-2429 and src/repos_manifest/manifest.py:533-538 (URL and git-repo `base` refused). Owner bullet untouched — `README.md:160`
- [x] `status` row now says "writing nothing in the system directory" (design.md:1793's own claim) instead of "changing nothing" — `README.md:157`

### Checks
- `## Goals` and `## What it does` blocks: text identical to main's `## Goals` section (main holds both under one heading), no change from this pass.
- Anchor check: 10 `docs/design.md#` links in README.md and docs/install.md, 0 bad.
- `pytest tests/test_documents.py` (scratchpad venv): 13 passed.

## Local Review
**Status**: complete
**When**: 2026-12-08 14:18 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Verdict**: approved

**PR**: #22 at `cae807d`
**Depth**: Deep (reason: round 2 convergence check per handoff; scope: Integrated Review @ `e0723ed` findings and `git diff e0723ed..HEAD -- README.md`)
**Must-fix**: 0 | **Suggestions**: 0

Cross-model: skipped (convergence check, per handoff: no cross-model reviewers). Finding 1 resolved: the new sentence under the Commands table (README.md:160-161) matches docs/design.md "What is built" (2426-2428) and manifest.py's refusal of a mapping (git-repo) or URL `base`; the `#what-is-built` anchor exists; owner bullet untouched. Finding 2 resolved: the `status` row now uses design.md:1793's own claim ("writes nothing in the system directory"). Nothing new introduced.

### Findings
- [ ] No issues found. LGTM.

## Integrated Review
**Status**: complete
**When**: 2026-12-08 14:19 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Reviews-read**: none

**PR**: #22 at `3ab2c9e`
**Sources**: 2 (Local Review @ `cae807d` (covers `3ab2c9e` via bookkeeping), CI rollup)
**Cross-source confirmations**: 0
**CI**: pending

No pull-request reviews or conversation comments on #22 (no Copilot review requested; not a gap). Round 2: both findings of the Integrated Review at `e0723ed` are fixed and verified against README.md at head — the `base` limit sentence under the Commands table (README.md:160-161, linking design.md#what-is-built) and the `status` row's "writing nothing in the system directory" (README.md:157). The convergence Local Review (`cae807d`, approved) found nothing new; the only stale entry (Local Review @ `2fc9cb2`) had its two findings closed by that Integrated Review. CI at triage (ci_wait `never`, recorded as it stands): `package` and `pre-commit` still running, `tests` skipped (runs on push to main only). PR body already holds a `## Decision summary`.

### Findings
None.

### False positives
None.

## Checkpoint
**Status**: complete
**When**: 2026-12-08 14:28 -05:00
**By**: Claude Code Agent (claude-opus-5-5)
**Decided-by**: owner
**After**: merge
**Decision**: merge

The owner approved the README in review_viewer.py (no notes) and answered "Merge and release 0.2.1": merge, then bump the version to 0.2.1 in a small pull request and tag it so PyPI shows the new README.
