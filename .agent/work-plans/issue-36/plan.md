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
   repo's linked work trees (`work_trees(git)`); the walk follows no link and does not go into a
   repo it found. Rule: refuse any linked work tree that is not
   below one of the removed output dirs (the repo is deleted with its dir, so a tree anywhere
   else, including under a layer that moves, loses its repo; one in another removed output goes
   too). Message names the repo and the tree.
2. **Unsearchable top-level dir** (`unrecorded_layers`, ~l.745) — replace the `os.path.isdir(path/"src")`
   answer with a check that distinguishes "no src" from "cannot search": on `PermissionError`
   (`os.stat` of `path/"src"`) the dir is a possible layer. It gets its own return path (a
   second list, e.g. `unsearchable`), separate from the "recorded nowhere / run sync" names, and
   its own refusal message: owned by another user -> `_owned_by_another` advice (`sudo chown -R
   "$USER" <dir>`, then `chmod u+rwx` if still needed); own dir -> `chmod u+rwx`; either way
   "or, if it is not a layer of this system, move it out of the way" (may need sudo if another
   user's). Both calls (before and under the lock) use it. This reverses PR 35's deliberate choice
   to let a directory of someone else's at the root through; refuse-not-warn stays (issue review
   and issue-actions checkpoint), listed for the owner's veto. design.md and CHANGELOG state the
   reversal.
3. **Chown advice** (`_owned_by_another`, `_permission_problem`, ~l.623-647) — the other-owner
   step names both `sudo chown -R "$USER" <dir>` and `chmod u+rwx` (the rerun may still ask
   for it, e.g. mode 0555). Optional, kept only if small: collapse the per-package chown lines
   of one layer into one.
4. **Signal guard** (`resume_move`, ~l.1142) — move `run.moving = move.adding` inside a
   `signals_held()` block, as the fresh-move path does.
5. **"Not a layer" wording** (message ~l.758-762, `docs/design.md` ~l.347) — add "or, if it is
   not a layer of this system, move it out of the way" next to the `sync` advice; the design
   line already says it for the missing-record case, so make the message and design match.
6. **chdir before tool lookup** (`_add_distro`, ~l.1229-1252) — two parts. (a) Hoist one
   `require_tools()` call before `os.chdir(system)` for the paths that already call it, so
   `beside_python()` and vcs (absolute via `find_program`) resolve from the user's cwd.
   `resume_move` stays ahead of the tool check (it needs no tools). (b) Git is not fixed by (a):
   `require_git` only checks `shutil.which("git")`, and later runs invoke bare `"git"`
   (`update.py`:148, `fetch.py`:261, `sync.py`:193), which `subprocess` resolves against PATH
   after the chdir. Make `require_git` resolve through `find_program("git")` (skips relative
   PATH entries) and have those call sites use the resolved absolute path (one shared helper,
   not three copies); if a call site cannot reasonably be changed, the implementer records why
   in the plan. **As built** (checkpoint after the second plan review): `require_git` finds git
   with `find_program`, and the env it returns, which every git and vcs of the run is given
   (the three call sites pass it), has PATH without its empty and relative entries. Their bare
   `"git"` is then resolved by `subprocess` against that PATH, the same git `find_program`
   found, and so is the git `vcs import` runs; the three call sites are left unchanged. The
   tools that are checked before the manifest read (flat system, git-form manifest) are now
   found before `os.chdir(system)`; the check after the read (a path manifest on a system with
   a directory per distro) stays after it, where only a relative `sys.executable` (for
   `beside_python`) could still differ.
7. **Tests** (`tests/test_add_distro_flat.py`, one per fix, using its `flat` fixture):
   - Item 1: split `test_a_repo_in_output_the_move_removes_is_not_checked` (l.1082): the
     remote-URL half stays allowed; the outside-work-tree half becomes a refusal test. Add:
     tree under a moving layer refused; tree inside the same removed output allowed.
   - Item 2: replace `test_an_unsearchable_directory_at_the_root_does_not_stop_the_move`
     (l.1144) with a refusal test (chmod 000 skipped as root), plus message text for
     own-dir (chmod) and other-owner (sudo chown) cases.
   - Item 3: message text for chown + chmod.
   - Item 4: interrupted move finish with a signal before `run.moving` reports the marker
     (extend the pattern at l.1217).
   - Item 5: "not a layer" wording.
   - Item 6: behaviour, not call order: a relative PATH entry holding an executable `git`
     under the system dir (cwd-relative) is not the git that runs (the real one, or a refusal
     when none), and `resume_move` runs with no tools on PATH.
8. **Docs** — `docs/design.md` Adding a distro and Refusals (~l.340-350, ~l.423) for items 1,
   2 (state the reversal of PR 35's let-through), 3, 5, 6; `CHANGELOG.md` Unreleased entry per fix.

## Files to Change

| File | Change |
|------|--------|
| `src/repos_manifest/add_distro.py` | Items 1-6 |
| `src/repos_manifest/gitenv.py` | Item 6: `require_git` finds git with `find_program`, and the env it returns has a PATH without empty and relative entries (`absolute_path`, shared with `find_program`) |
| `tests/test_add_distro_flat.py` | Regression test per item |
| `docs/design.md` | Adding a distro, Refusals, sync: items 1, 2, 3, 4, 5, 6 |
| `CHANGELOG.md` | Unreleased entries |

## Prior Art

PR 35's own checks: `repo_problems`/`work_trees` for linked trees, `_permission_problem` for
the advice, the fresh-move path's `signals_held()` use, and `find_program` for relative PATH
handling (used for git too in item 6(b), with the PATH it keeps given to every git and vcs).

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
| `add_distro.py`, `fetch.py` (issue 1 in parallel adds `open_repo` to `fetch.py`) | Merge overlap only; this branch leaves `fetch.py` unchanged (item 6 is in `gitenv.py`) | Yes, resolved at merge |

## Open Questions

- Owner veto list: item 2 refuses (reverses PR 35's let-through of an unsearchable dir). Implementer's call: whether the chown-line collapse (item 3) is worth its size.

## Estimated Scope

Single PR.
