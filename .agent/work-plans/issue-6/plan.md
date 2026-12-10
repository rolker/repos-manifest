# Plan: repos-manifest: defects and untrue statements kept from the triage of deferred suggestions

## Issue

https://github.com/rolker/repos-manifest/issues/6

## Context

Six defects and six untrue statements, kept from a triage. Paths are now `src/repos_manifest/` (`S/`) and `docs/design.md` (`D`). A read of main shows the items present (confirmed by reading, e.g. `replace_file` chmods to `default_mode(0o666)` at system.py:452; `unchanged_under_lock` compares `read_config(system) != config` at :288; `git_problems` prunes `.git` only at add_distro.py:408-412; fetch.py:103 sets only `GIT_TERMINAL_PROMPT`; "a add-distro" comes from `f"a {held_by} ..."` at system.py:651). Each item is still confirmed by a failing test before its fix; an item whose test passes is ticked on the issue with the reason and dropped. The tag-versus-branch item stays out (owner undecided).

## Approach

Two parts, one PR each, in this order. Every defect: write the test first, see it fail, then fix.

**Part 1 - independent fixes and the doc fixes (PR says "Part of #6")**
1. **File mode** (`S/system.py` `replace_file`): when `path` exists, `os.chmod(temporary, stat.S_IMODE(os.stat(path).st_mode))`, else the default. Tests in `tests/test_system.py`: config.yaml at 0o600 stays 0o600 after `add-distro` write and `state.yaml` after a sync write; a new file gets the umask default. Update the docstring.
2. **Lock compare** (`S/system.py` `unchanged_under_lock`): compare the layout and the manifest (the fields of `Config` other than the distro list), not the distro list. Reword the message so it says what changed ("the layout or the manifest changed while this command started"). Tests in `tests/test_sync_distros.py`: a plain `sync` of distro B whose config gained distro A meanwhile proceeds; a changed layout or manifest still refuses with the new message. Check `build.py:1453` and `sync.py:451` callers and the `D` "sync"/"build" lock text.
3. **Warning lost** (`S/output.py` :370-375): print the warning, then clear `old`. Test in `tests/test_output.py`/`test_interrupted.py`: rename-back fails, a stop lands before the print, the second pass still names where the output is kept.
4. **Fetch env** (`S/fetch.py` :102-103): without a terminal also set `GIT_ASKPASS=""` and `SSH_ASKPASS_REQUIRE=never`. Test in `tests/test_fetch_git.py` on the env passed to git (a run with a fake askpass is out; the issue says this rests on a reading of git, so the doc says what the env does, not a run). If the test cannot be made to fail meaningfully, reword `D`:564 instead and say so.
5. **Messages**: "a add-distro" becomes "an add-distro" (system.py:651, an article chosen from the name); the `lock_problem` docstring (add_distro.py:572-574) says the lock file may be created. Tests on the message text.
6. **Design text** (`D`): add-distro section (:252-258, :405-412): own rows checked before the tools/terminal rows, the table lists them after; parsed values are compared, so an equal reformatted config is accepted; the `mkdir` is not under the config lock (check `add_distro.py:1245` vs :1228 first, and fix the text to what the code does); the `hold_config_lock` docstring (system.py:690) likewise. "A refusal changes nothing" (`D`:405) names the empty `config.lock`; the layout list (`D`:25-33) adds `config.lock`. "Does not wait" (`D`:564) says what item 4 makes true. The lock-compare wording in `D` "sync"/"build" follows item 2. Where a statement is a doc, a test is the check that the code agrees (e.g. the config.lock file exists after a refusal).

**Part 2 - the add-distro move group (PR says "Closes #6")**
7. **cwd in `build/`** (`S/add_distro.py` after `find_system`, or `plan_move`): `os.chdir(system)` after `find_system`; test: run `add-distro` with cwd = `<layer>/build`, expect exit 0 and the first sync not failing on `os.getcwd()`.
8. **Walk over build output** (`git_problems`, :408-412): prune `OUTPUT_DIRS` (`build`, `install`, `log`) of a moving layer in the walk; test: a repo with a local remote or linked work tree inside `build/` no longer refuses the move.
9. **Marker window** (`start_move`, :1039-1040, `_finish_move`, :993/:1009): set `run.moving` inside the `signals_held()` block of the marker write and clear it inside the one of the removal. Test in `tests/test_interrupted.py`: a signal delivered at those points reports neither a stopped move before it began nor after it ended.
10. **Flat root that lost its records** (`plan_move`, :708-711): refuse when a layer directory on disk is recorded nowhere (not in `layers.txt` or `state.yaml`), name a plain `sync`, which rewrites `resolved/layers.txt`. Test in `tests/test_add_distro_flat.py` with a named layer, records gone: exit non-zero, nothing moved. The adapter gap (two calls) is closed only by this check under the tool's lock; the refusal is made again under the lock in `start_move` (it already re-plans there).
11. **chmod advice** (:618-623, :912-915): add the `sudo chown` case for a directory the user does not own (test on message text, with an `os.stat` owner check).
12. `D` add-distro move text follows items 7-10.

## Files to Change

| File | Change |
|------|--------|
| `src/repos_manifest/system.py` | `replace_file` mode, `unchanged_under_lock`, article, `hold_config_lock` docstring |
| `src/repos_manifest/output.py` | print before clearing `old` |
| `src/repos_manifest/fetch.py` | askpass env without a terminal |
| `src/repos_manifest/add_distro.py` | cwd, walk prune, signal window, unrecorded layer refusal, chown advice, docstring |
| `docs/design.md` | add-distro section, layout list, refusals, "does not wait", sync/build lock text |
| `tests/test_system.py`, `test_sync_distros.py`, `test_output.py`, `test_fetch_git.py`, `test_add_distro.py`, `test_add_distro_flat.py`, `test_interrupted.py` | one failing-first test per defect |
| `CHANGELOG.md` | entry per part |

## Prior Art

Nothing new is built. `default_mode` and `signals_held` already exist and are reused; `D` already states the intended behaviour for most items.

## Serves

Roadmap line "The defects kept from the triage of deferred suggestions are fixed (#6)" (`docs/roadmap.md`); design sections: `docs/design.md` add-distro, the system directory layout, Refusals, and the fetch section.

## Design Picture

No change to how the parts fit. `docs/design.md` text is corrected to match the code (add-distro order, config.lock, "changes nothing", "does not wait", the lock compare).

## Principles Self-Check

| Principle | Consideration |
|---|---|
| Only what's needed | Real defects and untrue statements only; tag-versus-branch left out |
| Keep one current design | Each part carries the doc text for its code |
| Tests | Each defect gets a test that fails before the fix |

## ADR Compliance

| ADR | Triggered | How addressed |
|---|---|---|
| ADR-0013 | Yes | `## Plan Authored` entry in progress.md |

## Consequences

| If we change... | Also update... | Included in plan? |
|---|---|---|
| `unchanged_under_lock` | callers in `sync.py`, `build.py`, `D` lock text | Yes |
| `replace_file` | its docstring, tests that expect the umask mode | Yes |
| add-distro refusals | `D` refusals table | Yes |

## Open Questions

- Fetch env: if no test can fail before the fix without a real askpass, is rewording `D`:564 acceptable instead? (Plan: yes.)
- Tag versus branch (`tags/x`): not decided by the owner; out of both parts.

## Estimated Scope

Two PRs. Part 1 "Part of #6"; Part 2 "Closes #6". No closing keyword before "#6" in Part 1's commits or body.
