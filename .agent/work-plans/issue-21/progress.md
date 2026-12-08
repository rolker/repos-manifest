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
