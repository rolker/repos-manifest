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
3. **Old git (< 2.36 or unknown)** — read the plain output and accept it only if it is
   provably unambiguous, else refuse. Checks, all in a helper `_plain_list_is_whole`:
   a. Stray lines: every non-blank line starts with a known porcelain key (`worktree `, `HEAD `,
      `branch `, `detached`, `bare`, `locked`, `prunable`).
   b. Record grammar, which closes the case where the newline's tail itself starts with a key
      (`/a\nHEAD x`, `/a\nworktree /b`, `/a\n\nHEAD x`). A record is `worktree` once, first;
      then exactly one `HEAD` (none, and `bare`, for a bare repo) before `branch`/`detached`;
      each key at most once; keys in git's order (`worktree`, `HEAD`, `branch|detached|bare`,
      `locked`, `prunable`); records separated by exactly one blank line. Text injected
      after a `worktree ` line always lands before the real `HEAD` (or `bare`) line, so an
      injected `HEAD` makes a duplicate, an injected `branch`/`detached`/`locked`/`prunable`
      puts a key before `HEAD`, and an injected blank line leaves a record with no `HEAD`.
      All refuse.
   c. The one injection b cannot see is a whole fake record (`/a\nHEAD x\ndetached\n\nworktree
      /b`), which is grammatical. Closed by a count: the number of records must equal 1 plus
      the entries under `<common dir>/worktrees/` that hold a `gitdir` file (`_git_dirs`
      already reads these). An injected `worktree ` line adds a record, so the counts differ.
      When the common dir or the entries cannot be read, refuse. A mismatch is also refused;
      that can falsely refuse only a repo with a broken admin entry, which is already a state
      to leave alone.
   So on old git a newline path is always refused; none is ever misread. Nothing is parsed
   from the path of a refused list.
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

Existing `_git_dirs` already reads `worktrees/*/gitdir`; reused for the count, not as a second parser
(option 3 rejected, as in #36). Raising `GIT_MINIMUM` (option 2) rejected: it drops Ubuntu 20.04/22.04
for a rare case. Git's own `-z` is the intended fix and is taken.

## Serves

Project has no goals document; falls under `docs/design.md#adding-a-distro` (move safeguards) and the work-tree checks of sync/switch.

## Design Picture

No change to the design picture (`GIT_MINIMUM` unchanged, so README:175 and the three `docs/design.md` spots stay).

## Principles Self-Check

| Principle | Consideration |
|---|---|
| Fail closed | Old git, unknown version, unreadable admin dir, any grammar or count mismatch: refuse |
| Only what's needed | One function plus a version seam; no new parser of admin files |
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
- Old-git, canned plain output: clean list accepted; each of `/a\nstray`, `/a\nHEAD x`,
  `/a\nbranch refs/heads/b`, `/a\nworktree /b`, `/a\n\nHEAD x`, and the grammatical
  fake record `/a\nHEAD x\ndetached\n\nworktree /b` is refused (the last by the count, with a
  temp common dir holding N admin entries); count mismatch with unreadable common dir refuses.
- Real git (any host version): forced-old on a repo with a real `worktree add` into a
  directory whose name has a newline -> `work_trees` None, add-distro move refused with the
  reason text, `worktree_holding` returns the reason string (so `switch`/`sync` leave the repo).
  Forced-new on real git: the same path read whole; skipped (`pytest.mark.skipif`) only when the host
  git is below 2.36, the canned-output tests above cover that side everywhere.
- Existing test at `test_add_distro_flat.py:1441` updated for the new message.
- Run: `pytest --basetemp=$HOME/.cache/repos-manifest-pytest-39` serially; two
  `test_cli.py` version tests are expected to fail when the package is not installed.

## Open Questions

- None blocking. Judgment call: refusing on a count mismatch (step 3c) could refuse a repo with a broken admin entry on old git; accepted as fail closed.

## Estimated Scope

Single PR.
