# Plan: add-distro: a work-tree path containing a newline is misread

## Issue

https://github.com/rolker/repos-manifest/issues/39

## Context

`work_trees` (`src/repos_manifest/update.py:786`) splits `git worktree list --porcelain` on
`\n`, so a path holding a newline is misread. It feeds add-distro's move check
(`add_distro.py:377`, `:551`), `worktree_holding` (sync, switch and the other branch-moving
commands, `update.py:1189,1292,1372,1409`) and the url-change walk (`update.py:1672`).
`GIT_MINIMUM` is 2.23; `-z` needs 2.36. Host directions take the review's option 1.

## Approach

1. **Version test (`gitenv.py`)** — add `GIT_WORKTREE_Z = (2, 36)` and
   `parse_git_version(text) -> Optional[Tuple[int,int]]` (reusing `_GIT_VERSION`; `require_git_version` calls it
   too). In `update.py`, `git_version(git)` runs `git --version` once per `Git` object (cached on it) and returns the parsed tuple,
   or None when unparsable. The choice is made from the parsed tuple, never by trying `-z`
   and falling back. None counts as old (fail closed). `work_trees` calls `git_version` through
   one module-level name so tests can patch that single seam to either side.
2. **New git (>= 2.36)** — run `worktree list --porcelain -z`, split on `\0`. Fields are
   `key value`; an empty field ends a record. Same keys as now (`worktree`, `HEAD`, `branch`).
   A newline in a path is then just data.
3. **Old git (< 2.36 or unknown)** — read the plain output, but only after a newline check in a
   helper `_admin_paths_have_newline`. Old git lists the main path from the common dir and each linked
   path from `<common>/worktrees/<id>/gitdir`. The check refuses when any candidate path git could list
   contains `\n`; otherwise the existing line parser is exact. Candidates:
   - Main work tree: read `git rev-parse --git-common-dir` through `git.run` (not `Git.out`, which strips
     all surrounding whitespace) and remove only its one trailing newline; from the main work tree it
     prints `.git`, so the raw text never shows the repo's own directory. Test both
     `os.path.realpath(git.place / common)` (2.35 form) and the unresolved
     `os.path.abspath(os.path.join(os.path.realpath(git.place), common))` (2.23 form).
   - Current work tree: `os.path.realpath(git.place)` (git's physical top), because 2.23 lists it for a
     `gitdir` whose content does not end in `/.git`.
   - Linked: for each entry of `<common>/worktrees/`, skip a non-directory entry and an entry with no
     `gitdir` file (git skips both and never lists them); on any other read error refuse; otherwise
     remove one trailing newline from the `gitdir` content and test it for `\n`.
   A missing `worktrees/` is no refusal; a failed `git.run` or an unreadable common dir refuses.
   The files are read only to test for a newline, not to parse the list, so this is not the second
   parser #36 ruled out. A list-then-scan race can only refuse falsely; accepted. So on old git a
   newline path is always refused; none is ever misread.
4. **Refusal reason** — `work_trees` still returns None for "refused", but a sibling
   `work_trees_why(git) -> Tuple[Optional[List[WorkTree]], str]` carries the reason, and
   `work_trees` is its list half. Reasons: `git worktree list` fails; or "git X.Y lists a
   work-tree path with a newline ambiguously (git 2.36 or later reads it safely), and this
   list cannot be shown to be free of one". The callers use the reason in their texts:
   - `worktree_holding` (`update.py:880`): returns `"a work tree git cannot list (<reason>)"`;
     sync, switch and the other callers (1189, 1292, 1372, 1409) already leave the repo alone and
     print that string, so each says why and to upgrade git to 2.36 or later (or move the
     work tree).
   - add-distro move: `add_distro.py:379`, `:500`, `:509`, `:553` refuse the move for that repo
     with `git cannot list its work trees (<reason>), and the move removes it with <holder>`,
     so the move refuses (no change made) and names the fix. The `:509` case (no common dir) keeps its
     own wording.
   - url-change (`update.py:1672`): `LEFT`, message gains the reason.
5. **Docs** — CHANGELOG: work trees are listed with `-z` on git 2.36+ and a path with a
   newline is read whole; on older git such a list is refused (and any list that cannot be
   shown whole); the fix is in `update.work_trees`, so `sync`, `switch` and the other
   commands that read it through `worktree_holding`, and `add-distro`'s move, get it. Update the
   comment at `gitenv.py:132` (`-z` is optional from 2.36); `GIT_MINIMUM` stays 2.23, so README and
   `docs/design.md` are unchanged.

## Files to Change

| File | Change |
|------|--------|
| `src/repos_manifest/gitenv.py` | `GIT_WORKTREE_Z`, `parse_git_version`, comment |
| `src/repos_manifest/update.py` | `git_version`, `work_trees` (-z / old-git checks), `work_trees_why`, `worktree_holding` and url-change message |
| `src/repos_manifest/add_distro.py` | the four refusal messages use the reason |
| `tests/test_update.py` (or a new `tests/test_work_trees.py`) | unit tests below |
| `tests/test_add_distro_flat.py` | move tests, newline path, both versions |
| `CHANGELOG.md` | entry above |

## Prior Art

Existing `_git_dirs` already reads `worktrees/*/gitdir`; reused for the newline scan, not as a parser of the list
(option 3 rejected, as in #36). Raising `GIT_MINIMUM` (option 2) rejected: it drops Ubuntu 20.04/22.04
for a rare case. Git's own `-z` is the intended fix and is taken.

## Serves

Project has no goals document; falls under `docs/design.md#adding-a-distro` (move safeguards) and the work-tree checks of sync/switch.

## Design Picture

No change to the design picture (`GIT_MINIMUM` unchanged, so README:175 and the three `docs/design.md` spots stay).

## Principles Self-Check

| Principle | Consideration |
|---|---|
| Fail closed | Old git, unknown version, unreadable admin dir or common dir, a newline in any admin path: refuse |
| Only what's needed | One newline scan plus a version seam; no grammar, no count, no new parser |
| Stated minimum consistent | `GIT_MINIMUM` unchanged, `-z` noted as optional from 2.36 |

## ADR Compliance

| ADR | Triggered | How addressed |
|---|---|---|
| none in this repo | No | |

## Consequences

| If we change... | Also update... | Included? |
|---|---|---|
| `work_trees` | `worktree_holding`, add-distro, url-change texts | Yes |
| refusal wording | `test_add_distro_flat.py:1441` expectation | Yes |

## Tests (independent of the host's git version)

- Version choice both ways: patch `update.git_version` to (2,35) and (2,36)/(2,53); a fake `Git`
  returns canned stdout and records the argv, so `-z` is asserted present/absent with no real git
  of that version. `parse_git_version` table test (`git version 2.34.1`, `2.43.0.windows.1`,
  garbage -> None, which is treated as old).
- New-git parse, canned `-z` output: ordinary list; path with `\n`; path with `\nHEAD x`;
  path with `\nworktree /b`; detached, bare, locked, prunable records.
- Old-git newline check, temp common dir with canned plain output: clean list accepted; no
  `worktrees/` dir accepted; `gitdir` with an embedded newline (`/a\nHEAD x/.git\n`) refused;
  one trailing newline alone is not a refusal; a non-directory `worktrees/<id>` and an entry with no
  `gitdir` are skipped (accepted); an unreadable `gitdir` (permission error) refused; a common dir
  or work-tree top (`realpath(git.place)`) whose path has a newline refused, in both the resolved and
  the unresolved (2.23) forms; a common dir whose name ends in a newline (bare) refused (not stripped).
- Main-work-tree newline (most common case): a real repo whose own directory name has a newline,
  `work_trees` run from it with the version forced old -> None; `--git-common-dir` there prints `.git`.
- Real git (any host version): forced-old on a repo with a real `worktree add --detach` into a
  directory whose name has a newline (plain `add` fails: the basename is not a valid branch name) -> `work_trees` None, add-distro move refused with the
  reason text, `worktree_holding` returns the reason string (so `switch`/`sync` leave the repo).
  Forced-new on real git: the same path read whole; skipped (`pytest.mark.skipif`) only when the host
  git is below 2.36, the canned-output tests above cover that side everywhere.
- Existing test at `test_add_distro_flat.py:1441` updated for the new message.
- Run: `pytest --basetemp=$HOME/.cache/repos-manifest-pytest-39` serially; two
  `test_cli.py` version tests are expected to fail when the package is not installed.

## Open Questions

- None blocking.

## Estimated Scope

Single PR.
