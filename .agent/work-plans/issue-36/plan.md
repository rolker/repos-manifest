# Plan: Follow-ups from PR 35 (add-distro move safeguards)

## Issue

https://github.com/rolker/repos-manifest/issues/36

## Context

Six small defects left by PR 35, all in `src/repos_manifest/add_distro.py` (the flat-system
move). Review (progress.md) fixed the choices: refuse, do not warn; the checkpoint added that
`docs/design.md` and `CHANGELOG.md` change in the same PR.

## Approach

1. **Outside linked work tree in removed output** (`git_problems`, ~l.410-419) — keep skipping
   `build/`, `install/`, `log/` for the walk, but walk them for `.git` too, only to list each
   repo's linked work trees (`work_trees(git)`); refuse when one lies outside the removed
   output (the dir that moves is not a safe place either: a tree under another moving entry is
   fine, so "outside" = not below any removed output dir). Message names the repo and the tree.
2. **Unsearchable top-level dir** (`unrecorded_layers`, ~l.745) — replace the `os.path.isdir(path/"src")`
   answer with a check that distinguishes "no src" from "cannot search": on `PermissionError`
   (via `os.stat`/`os.lstat` of `path/"src"`) treat it as a possible layer and refuse, naming
   `chmod u+rwx` and the move-out-of-the-way option. The same function serves the second check
   under the lock, so both are covered.
3. **Chown advice** (`_owned_by_another`, `_permission_problem`, ~l.623-647) — the other-owner
   step names both `sudo chown -R "$USER" <dir>` and `chmod u+rwx` (the rerun may still ask
   for it, e.g. mode 0555). Optional, kept only if small: collapse the per-package chown lines
   of one layer into one.
4. **Signal guard** (`resume_move`, ~l.1142) — move `run.moving = move.adding` inside a
   `signals_held()` block, as the fresh-move path does.
5. **"Not a layer" wording** (message ~l.758-762, `docs/design.md` ~l.347) — add "or, if it is
   not a layer of this system, move it out of the way" next to the `sync` advice; the design
   line already says it for the missing-record case, so make the message and design match.
6. **chdir before tool lookup** (`_add_distro`, ~l.1229-1252) — call `require_tools()` before
   `os.chdir(system)` for the branches that need it (flat layout, git manifest); the later
   `require_tools()` call stays for the rest, so move the chdir after the first lookup only when
   one is made, otherwise lookup stays after (a relative PATH entry is then resolved from the
   user's cwd). Simplest: hoist one `require_tools()` call before the chdir for all paths that
   already call it.
7. **Tests** (`tests/test_add_distro_flat.py`, one per fix, using its `flat` fixture):
   linked work tree outside / inside removed output (refuse / allowed); a `mytool/` with an
   unreadable `src` (chmod 000 skipped as root) refuses; message text for chown+chmod and
   "not a layer"; interrupted move finish with a signal before `run.moving` reports the marker
   (extend the pattern at l.1217); relative PATH entry with a cwd-relative `git` is not used
   (monkeypatch cwd/PATH, assert `require_tools` ran before `os.chdir`).
8. **Docs** — `docs/design.md` Adding a distro and Refusals (~l.340-350, ~l.423) for items 1,
   2, 3, 5; `CHANGELOG.md` Unreleased entry per fix.

## Files to Change

| File | Change |
|------|--------|
| `src/repos_manifest/add_distro.py` | Items 1-6 |
| `tests/test_add_distro_flat.py` | Regression test per item |
| `docs/design.md` | Adding a distro, Refusals: items 1, 2, 3, 5 |
| `CHANGELOG.md` | Unreleased entries |

## Prior Art

PR 35's own checks: `repo_problems`/`work_trees` for linked trees, `_permission_problem` for
the advice, the fresh-move path's `signals_held()` use, and `find_program` for relative PATH
handling (rejected: hoisting the lookup is simpler).

## Serves

None stated (this repo keeps no goals file); `docs/design.md#adding-a-distro` and
`docs/design.md#refusals`; the roadmap line on defects kept from deferred suggestions (#6).

## Design Picture

Changes `docs/design.md` Adding a distro and Refusals (the new refusals and the advice
wording), in this PR.

## Principles Self-Check

| Principle | Consideration |
|---|---|
| Keep one current design | design.md and CHANGELOG updated in the same PR |
| Tests with behaviour | A regression test per item |
| Only what's needed | Chown-line collapse is optional; dropped if not small |

## ADR Compliance

| ADR | Triggered | How addressed |
|---|---|---|
| ADR-0017 design is the current picture | Yes | design.md updated here |

## Consequences

| If we change... | Also update... | Included in plan? |
|---|---|---|
| Refusals in add-distro | design.md Refusals, CHANGELOG | Yes |
| `add_distro.py` (issue 1 in parallel) | Merge overlap only | Yes, resolved at merge |

## Open Questions

- None for the owner. Implementer's call: whether the chown-line collapse (item 3) is worth its size.

## Estimated Scope

Single PR.
