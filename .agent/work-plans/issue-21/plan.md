# Plan: Rewrite the README as a public front page

## Issue

https://github.com/rolker/repos-manifest/issues/21

## Context

`README.md` is 338 lines. It opens with a draft status and a rename note and shows no manifest,
and "What works today" holds about 150 lines of edge-case rules. The owner decided (Checkpoint of
2026-12-08 13:42): `## Goals` keeps its four goal paragraphs and the "built for ROS 2" paragraph
(lines 11-28), and the concepts table, the "This repo holds" paragraph, the eight bullets and the
"not meant to replace vcs or colcon" line (lines 30-67) move into a new `## What it does` section.
Both move **word for word**. All other text is new or moved, as listed below.

## Approach

1. **New README outline** (about 150 lines; the two moved blocks alone take 56 lines):

   | # | Section | Lines | Source |
   |---|---|---|---|
   | 1 | `# repos-manifest`, badges (PyPI version, CI `test.yml`, license), one-sentence pitch, 2-3 lines on who it is for, one status line ("Pre-1.0: the format and commands may change between versions"), one line linking spec/design/roadmap | ~10 | new |
   | 2 | `## Quick start`: a manifest cut down from `docs/spec.md#example` (2 layers, 3 repos, one group, two roles, one distro override), then `pipx install 'repos-manifest[vcs]'`, `show`, `init <manifest> --role developer --distro jazzy` (flat, so `source setup.bash`), `build`, `source setup.bash`, and `sync` + `build` to update | ~28 | new |
   | 3 | `## What it does` | 38 | moved, README 30-67 |
   | 4 | `## Goals` (heading text unchanged, anchor `#goals`) | 18 | moved, README 11-28 |
   | 5 | `## Commands`: table of `init`, `add-distro`, `show`, `resolve`, `validate`, `sync`, `status`, `build`; one sentence and one `docs/design.md#...` link each; then two short notes: `fetch_from` (-> `#where-repos-are-fetched-from`) and https fetch / ssh push (-> `#fetching-over-https-and-pushing-over-ssh`); one line that a manifest in the earlier format is refused (-> `#what-is-built`) | ~20 | new |
   | 6 | `## Installing`: pipx, venv, the `[vcs]` extra, `@main`, requirements (Python 3.10+, PyYAML, `git`, `colcon` for `build`, `vcs` lookup); one link to `docs/install.md` | ~18 | kept from README 248-273, 282-286, tightened |
   | 7 | `## Why another tool`: 4-5 bullets (writes `.repos` for `vcs`; roles, distros, layers, optional repos in one file; `base` composition; tools surveyed fell short) linking `docs/design.md#why-another-tool` | ~8 | new |
   | 8 | `## Development`: install `.[test]`, `pytest tests`, one sentence on the `colcon`-marked tests and `REPOS_MANIFEST_REQUIRE_COLCON=1`, one line pointing to `tools/nightly.sh`'s header | ~8 | new (direction (e)) |
   | 9 | `## License`: Apache-2.0, absolute link to `LICENSE`; link to `CHANGELOG.md` | ~3 | new |

2. **Moved blocks and their destinations** (word for word unless noted):

   | Block (current README) | Destination |
   |---|---|
   | Lines 11-28 (Goals paragraphs) | README `## Goals` |
   | Lines 30-67 (table, "This repo holds", bullets, vcs/colcon line) | README `## What it does` |
   | Lines 5-7, rename note (a) | new `CHANGELOG.md` (see Open Questions on which version) |
   | Lines 71-99, "Why another tool" in full (d) | new `## Why another tool` in `docs/design.md`, before `## What the tools rely on` |
   | Lines 275-280, 288-306: editable install, `.[vcs]`, pipx `-e`, uv `--with`, `pipx inject`, the no-`vcs` paragraph | new `docs/install.md` |
   | Lines 308-310, `--version` in an editable install (c) | `docs/install.md` |
   | Lines 312-314, leftover earlier-format cache (b) | `docs/install.md` ("Upgrading" heading) |
   | Lines 101-244 ("What works today") | dropped from README after each sentence is checked against `docs/design.md`; any sentence found in no design section moves to the matching section (the Issue Review found none beyond (a)-(e)) |
   | Lines 330-338, nightly exit codes | dropped; `tools/nightly.sh` header already lists 0/1/2/4/124 |

   Only cross-reference words change in moved non-Goals text ("described below", "see above",
   "here from this directory"), and only where the move breaks them.

3. **`CHANGELOG.md`** (new, root): `## 0.2.0` (first release on PyPI, package metadata,
   release workflow) and `## 0.1.0`, short entries from `git log`; the rename note per Open
   Questions. Add `CHANGELOG.md` to `DOCUMENTS` in `tests/test_documents.py` so the rule covers it.
4. **Links**: every README link absolute (`https://github.com/rolker/repos-manifest/blob/main/...`),
   badges as absolute image URLs, no relative images (PyPI renders `README.md`).
5. **Checks, before the owner sees it** (none pushed, no PR):
   - one-off script in the scratchpad: every `design.md#anchor` link in `README.md`,
     `docs/install.md` and `CHANGELOG.md` matches a GitHub-slugged heading of `docs/design.md`;
     also `#goals` exists in README; script removed after
   - word-for-word check: the moved Goals and "What it does" blocks diff empty against
     `git show main:README.md` lines 11-28 and 30-67; same for the survey and install blocks
   - `python -m build` + `twine check --strict dist/*` (metadata only, per the comment in
     `.github/workflows/test.yml`), and the README rendered with `readme_renderer`'s Markdown
     renderer (what PyPI uses) to confirm it renders and has no relative link
   - `pytest tests/test_documents.py` only (not the full suite)
   - `wc -l README.md`
6. **Show the owner** the finished README (rendered or full text) and the new files; stop there.

## Files to Change

| File | Change |
|------|--------|
| `README.md` | Rewrite per the outline |
| `docs/install.md` | New: install variants, no-`vcs` fix, `--version` caveat, upgrading |
| `docs/design.md` | New `## Why another tool` section (moved survey) |
| `CHANGELOG.md` | New: 0.1.0, 0.2.0, rename note |
| `tests/test_documents.py` | Add `CHANGELOG.md` to `DOCUMENTS` |

## Prior Art

Common Python front pages (pitch, badges, quick start, links to docs; Keep a Changelog for
`CHANGELOG.md`). `docs/spec.md#example` and `docs/design.md#commands` give the quick start's
manifest and commands. Nothing new is being built.

## Serves

`README.md#goals` (manage a large multi-repo project) by letting a newcomer judge fit and try
it; no design section (documentation only).

## Design Picture

No change to the design picture. `docs/design.md` gains a rationale section (the survey);
no part or interface changes.

## Principles Self-Check

| Principle | Consideration |
|---|---|
| A change includes its consequences | Each README-only item (a)-(e) has a named home; "What works today" is checked sentence by sentence before removal |
| Keep one current design | Moved detail goes to the design section that owns it; README keeps one sentence + link |
| Verify before claiming | Anchor, word-for-word, render and documents checks, reported in the hand-back |
| Only what's needed | `docs/install.md` and `CHANGELOG.md` each hold text that has to go somewhere |

## ADR Compliance

| ADR | Triggered | How addressed |
|---|---|---|
| 0017 Design document is the current picture | Partly | Survey lands in `docs/design.md`; no design change |
| 0013 progress.md vocabulary | Yes | Plan Authored entry |

## Consequences

| If we change... | Also update... | Included in plan? |
|---|---|---|
| README (PyPI `long_description`) | absolute links, render check | Yes |
| `## Goals` position | anchor `#goals` unchanged | Yes |
| New root `CHANGELOG.md` | `tests/test_documents.py` `DOCUMENTS` | Yes |
| `.agents/README.md` line 104 | still true | No edit needed |

## Open Questions

- **Rename note's version (owner veto)**: direction (a) says the rename goes under 0.2.0. The
  rename was on 2026-11-18 and `v0.1.0` (2026-12-05) already ships as `repos-manifest`, so the
  plan puts the note under 0.1.0 ("first version under this name; the tool was called
  `ros-manifest` until 2026-11-18"). Reverting to 0.2.0 is a one-line move.
- `twine check` does not render a Markdown README (CI comment); the plan adds a
  `readme_renderer` check for that.

## Estimated Scope

Single PR, opened only after the owner has seen the finished README.
