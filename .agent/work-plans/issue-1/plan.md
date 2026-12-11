# Plan: repos-manifest: the resolver reads the format in the spec (Part A, the git form)

## Issue

https://github.com/rolker/repos-manifest/issues/1

## Context

The format has three location forms: a path, an http(s) URL, a file in a git repo. Built: path
`base`, chain order, each manifest once, cycle error, 64-manifest cap (`base.py`); a git-read
manifest for `init`, `sync`, `add-distro`, `show`/`status` in a system (`fetch.py`,
`location.py`, `system.read_manifest`), but alone: `parse_git_manifest` refuses its `base`.
Not built: a git `base` (anywhere); `resolve`, `validate` and `show <manifest>` with the git
form; the URL form.

**Two parts.** Part A (this plan, detailed): the git form for `base`, also inside a manifest
read from git, and `resolve`, `validate`, `show` taking the git form. Part B (later, not
designed here): the http(s) URL form, for `base` and for the manifest. Part B is planned only
after the owner has kept or dropped each behaviour beyond fetching and reading the file (his
condition of 2026-11-30, issue comment "Added from rolker/agent_workspace#499"). Part A's PR
says "Part of #1", so #1 and the roadmap line `gh-issue 1 closed` stay open until Part B.

**Acceptance for this repository** (the body's old list belongs to rolker/agent_workspace and
is done or does not apply). Part A is done when:
1. A `base` that is a git mapping (`url`, `version`, `path`) is read, from a path-read, a
   git-read or a system's manifest, with chain order, each-once and the cycle error holding
   across forms.
2. `resolve`, `validate` and `show` take the git form of the manifest.
3. A URL anywhere is still refused, with a message saying the URL form is not read yet.
4. Spec, design, docstring and messages say what is true; tests cover 1-3.

## Which forms each command takes after Part A

| Command | Path | Git form | http(s) URL |
|---|---|---|---|
| `resolve`, `validate` | yes | new: `--manifest <repo url> --manifest-path P [--manifest-ref R]` | refused (Part B) |
| `show` | yes | new: positional repo url with the same two options; in a system, as recorded | refused |
| `init` | yes | yes (built) | refused |
| `sync`, `add-distro` (and `status`, `build`, `update`, which read the recorded manifest) | recorded path | recorded mapping (built) | refused |
| `base` in any manifest | yes | new | refused |

The options reuse `init`'s (`--manifest-ref`, `--manifest-path`) and its checker
(`init.py` ~126, `check_git_location`), moved so `resolve`, `validate` and `show` share it.

## Decisions (the owner may veto; each is a choice where the spec is silent)

1. **Identity of a manifest** (each read once, cycle check): a path manifest is its real path
   (unchanged); a git manifest is the tuple `(url, version, path)` as checked, `published`
   ignored; the two kinds never equal each other, even when a path names a clone of the same
   file. Reason: the smallest rule that needs no network to decide; no url normalisation
   (`x` vs `x.git`) and `version` unset is not equal to the default branch's name. Cost: two
   spellings of one file are read twice, and a cycle through them is caught by the 64 cap, not
   the cycle check. Labels stay the location's `label()`.
2. **A relative `base` string in a manifest read from git** is a path in the same repo, at the
   same version and the same commit, taken from the directory of the naming manifest's `path`
   (the spec's rule, applied inside the repo). Refused: an absolute path (it would mean the
   reader's disk), and a result that leaves the top of the repo through `..`. Reason: the spec
   says "from the directory of the manifest that names it", and a repo is the only place such a
   manifest has. A `base` that names a *local disk* path from a git manifest is therefore not
   possible; writing a git mapping is how it reaches elsewhere. To make this one clone, `fetch.py`
   gains a small `open_repo(url, version, env)` context (clone once, `read(path)` returns text
   and commit, same allow-list, prompts, deadline, signals, cleanup), and `read_git_file` becomes
   a one-read use of it. `base.py` keeps one open repo per `(url, version)` for the run and closes
   all at the end. No second clone path.
3. **Commit shown in provenance.** The earlier note that `init` shows the commit is not so:
   `read_git_file` returns text only. Choice: the commit read (`git rev-parse HEAD` in the clone,
   12 hex) is shown after the label, `url  version  path  @ <commit>`, in `show`'s `manifest` and
   `base` lines, `validate`'s `base:` lines and the output files' `# manifest:` and base head
   comments, for every git-read manifest. It is not part of identity or of messages about
   failures. Reason: a branch moves, so the label alone does not say what was read. Risk: a
   resolved file's head comment changes when the branch moves; the implementer checks that
   `sync`/`status` do not treat that as a change, and drops the head-comment part if they do.
   Veto path: omit the commit, one line in three places.
4. **`fetch_from` does not apply to a `base`** in Part A (it acts on the manifest's own
   location, `manifest_location`). Raised as an open question below.

## Approach

1. **`location.py`**: `Location` identity helper `identity(loc)`; `parse_base_location(value,
   where, source)` turning a `base` string or mapping into a path string or a `GitLocation` via
   `check_git_location` (unknown keys refused; `url`, `path` required).
2. **`manifest.py`**: `base_locations` returns `(where, str | GitLocation)`; drop the mapping
   refusal; keep the URL refusal with `_BASE_PATH_ONLY` reworded ("an http or https URL is not
   read yet; a path or a file in a git repo is"). `Part.base` type updated.
3. **`fetch.py`**: `open_repo` as in decision 2, returning the commit; `read_git_file` unchanged
   in behaviour (its tests in `test_fetch_git.py` must pass untouched).
4. **`base.py`**: `_Reader.visit` takes an identity, a label, a text and a "home" (real path
   dir, or open repo + directory). Resolve each `base` entry by kind (path, relative-in-repo
   per decision 2, git mapping); same each-once, cycle (chain printed with labels) and 64 cap.
   `load_manifest` keeps its signature; add `load_git_manifest(location, env)` replacing
   `parse_git_manifest`'s use in `read_manifest`. Update the module docstring and the two
   parse refusal messages (`parse_manifest` still refuses `base` in text: it has no home).
5. **`system.py`** `read_manifest`: a `GitLocation` goes to `load_git_manifest`; the "only a
   manifest given as a file path" refusal for `://` is reworded to name Part B.
6. **`cli.py`**: `--manifest-ref/--manifest-path` on `resolve`, `validate`, `show`; shared
   helper builds the `GitLocation` (init's rules: a url with `--manifest-path` is git; ref
   without path is refused as init does); `validate` prints `<label>: valid`.
7. **`add_distro.py:499`** loop over `part.base`: skip a `GitLocation` entry (nothing on disk
   moves). One hunk; **issue 36 touches this file in its own worktree**, so this hunk goes last
   and is rebased on #36 if it merges first. That worktree is not touched here.
8. **Docs**: `docs/spec.md` "Locations" last paragraph (path and git form read everywhere; URL
   refused until its part lands); `docs/design.md` "Where the manifest comes from" (drop "a
   manifest read from a git repo that has a `base` is refused", "What is built reads..." list,
   add the relative-in-repo rule, identity, commit in provenance, one clone per repo per run) and
   the `manifest` row near line 84 if its text changes; `CHANGELOG.md`. Roadmap unchanged.
9. **Tests** (new `tests/test_base_git.py`, plus cases in `test_cli.py`, `test_show.py`): git
   `base` from a local `file://` repo and from `tests/githttp.py`; git `base` in a git manifest;
   relative `base` in a git manifest, including `..` inside and escaping the repo, and an absolute
   path; each-once and cycle across forms (a -> git b -> path c; self-cycle via git); 64 cap; one
   clone for several files of one repo (count clones); commit shown, and unchanged when a branch
   moves between two runs; refusals: URL in `base`, mapping with unknown or missing key, control
   characters, credentials masked in labels; `resolve`/`validate`/`show` with the git options,
   and their option-misuse refusals; `test_documents.py`-style checks that docs match messages.

## Files to Change

| File | Change |
|---|---|
| `src/repos_manifest/fetch.py` | `open_repo`, commit returned |
| `src/repos_manifest/location.py` | identity, base parsing |
| `src/repos_manifest/manifest.py` | `base` accepts a git mapping; messages |
| `src/repos_manifest/base.py` | read git and in-repo bases; docstring |
| `src/repos_manifest/system.py` | `read_manifest` uses the loader |
| `src/repos_manifest/cli.py`, `init.py` | git options on `resolve`/`validate`/`show`; shared helper |
| `src/repos_manifest/add_distro.py` | one-hunk skip (coordinate with #36) |
| `docs/spec.md`, `docs/design.md`, `CHANGELOG.md` | as step 8 |
| `tests/` | step 9 |

## Prior Art

`fetch.py` (bare shallow clone, transport allow-list, no prompts, no hooks, deadline, cleanup)
is reused whole, not copied; `init`'s git options and `check_git_location` are reused for the
new commands. The path reader's chain logic in `base.py` is extended, not replaced. Rejected:
a clone per file (cost, and two commits in one chain), a parent cache (the spec drops it).

## Serves

The roadmap line "`base` and the manifest itself can be given as a path, a URL, or a file in a
git repo, for every command that reads a manifest (#1)"; `docs/design.md` "Where the manifest
comes from". The repo has no goals file beyond the roadmap.

## Design Picture

Changes `docs/design.md` "Where the manifest comes from" and `docs/spec.md` "Locations", in this
PR. No change to how the parts fit.

## Principles Self-Check

| Principle | Consideration |
|---|---|
| Keep one current design | Docs, docstring and messages change with the code, same PR |
| Ask about what matters | Part B waits for the owner's keep/drop list; Part A's choices are listed for veto |
| Only what's needed | One clone path; no cache; no url normalisation; no `fetch_from` on `base` |
| Verify before claiming | PR says "Part of #1"; acceptance restated above |

## ADR Compliance

No ADR directory in this repository; not applicable.

## Consequences

| If we change... | Also update... | Included? |
|---|---|---|
| `Part.base` element type | `add_distro.py` loop, `combine.py` bases list | Yes (step 7; check `combine`) |
| Provenance label with commit | `output.py` head comment, `test_output.py`, `show` tests | Yes (decision 3) |
| `read_git_file` internals | `test_fetch_git.py`, `test_interrupted.py` | Yes, must pass unchanged |
| Spec "Locations" | `test_documents.py` | Yes |

## Open Questions

- Decision 3: show the commit, and in output head comments too, or only on the console?
- Decision 4: should `fetch_from` apply to a git `base` (a field machine whose `base` is on
  the public server)? Not in Part A unless the owner says so.
- Decision 1: is reading a file twice under two spellings acceptable?
- Part B: the owner's keep/drop list of behaviours beyond fetching and reading is still to be
  produced and answered before any Part B plan.

## Estimated Scope

Part A: single PR (the add_distro hunk coordinated with #36). Part B: a later PR, unplanned.
