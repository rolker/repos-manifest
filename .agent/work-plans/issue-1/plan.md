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

## Decisions (the owner may veto 1 to 3; each is a choice where the spec is silent. 4 is settled by the design)

1. **Identity of a manifest** (each read once, cycle check): a path manifest is its real path
   (unchanged); a git manifest is the tuple `(published url, version, path)` as checked. Under
   `fetch_from` it is the **published** location, never the one read: the same chain then
   reads, cycles and counts the same on every machine, and `config.yaml` keeps the published
   location too. The two kinds never equal each other, even when a path names a clone of the same
   file. The rule goes into `docs/spec.md` "How manifests combine" (the paragraph "A manifest is
   known by its location"), not only into design. (Part B will use the URL as written.) Reason: the smallest rule that needs no network to decide; no url normalisation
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
   all at the end. No second clone path. **Time limit: per clone**, each `open_repo` has its own
   60 s from the start of its clone to the end of its last read (as each read has today and as
   Part B's kept 60 s is per fetch); a chain of N repos may take N times that, and the 64-manifest
   cap bounds it. **Stop signal: cleanup covers every open clone**: `open_repo` registers its
   directory with the same handler `read_git_file` uses, and the handler removes all registered
   directories (a test opens two and stops the run). Both statements go into `docs/design.md`
   next to the existing time-limit text (~line 600).
3. **Commit shown in provenance.** The earlier note that `init` shows the commit is not so:
   `read_git_file` returns text only. Choice: the commit read (`git rev-parse HEAD` in the clone,
   12 hex) is shown after the label, `url  version  path  @ <commit>`, in `show`'s `manifest` and
   `base` lines, `validate`'s `base:` lines and the output files' `# manifest:` and base head
   comments, for every git-read manifest. It is not part of identity or of messages about
   failures. Reason: a branch moves, so the label alone does not say what was read. Risk: a
   resolved file's head comment changes when the branch moves; the implementer checks that
   `sync`/`status` do not treat that as a change, and drops the head-comment part if they do.
   Veto path: omit the commit, one line in three places. **Checked** (plan revision): `sync`
   rewrites every output file each run through `write_output` and compares nothing; `status`
   reads no output file (it reads `state.yaml` and the clones); `output.strip_head_comment` is
   used only by tests (`test_project11.py`, `test_output.py`). A moving commit in the head
   comment is therefore harmless. The commit is a **read** fact, so it is the commit of the
   location actually read under `fetch_from`.
4. **`fetch_from` applies to a git `base`** (settled, not a choice: `docs/design.md` "Where
   repos are fetched from", ~line 2116, says the rule applies "to a parent manifest that is named
   as a file in a git repo", and waits for this change). In the system commands (`sync`,
   `status`, `show`, `add-distro`, `build`/`update` through the recorded manifest), every git
   `base` mapping goes through `fetch_from.manifest_location(location, prefix, named)` before it
   is opened, like the manifest itself (`system.py:947`); a relative `base` in a git manifest is
   read in the repo the naming manifest was read from (already the effective one). `resolve`,
   `validate` and `show <manifest>` read no `config.yaml`, so no prefix applies there. The loader
   takes an optional `place` callable (`GitLocation -> GitLocation`), `None` outside a system.
   A `FetchFromError` for a `base` names the `base` entry and the manifest that holds it. Messages
   name the URL read and the published one (as `manifest_location` does); labels, head comments
   and identity use the published one. Tests: `fetch_from` with a git `base` from a local
   `file://` repo at the prefix, a `base` whose repo name cannot be built (error naming it),
   a relative `base` following the effective repo, identity equal for two readers with and
   without the prefix.

## Approach

1. **`location.py`**: `Location` identity helper `identity(loc)`. (Amended at implementation:
   the parser that turns a `base` string or mapping into a path string or a `GitLocation` is
   `_Checker.base_locations` in `manifest.py`, not a `parse_base_location` in `location.py`:
   `location.py` imports from `manifest.py`, so a parser there called from `manifest.py` would
   make an import cycle. It still goes through `location.check_git_location`, imported inside the
   method; unknown keys are refused and `url`, `path` are required.)
2. **`manifest.py`**: `base_locations` returns `(where, str | GitLocation)`; drop the mapping
   refusal; keep the URL refusal with `_BASE_PATH_ONLY` reworded ("an http or https URL is not
   read yet; a path or a file in a git repo is"). `Part.base` type updated.
3. **`fetch.py`**: `open_repo` as in decision 2, returning the commit. (Amended at
   implementation: `read_git_file` no longer lives in `fetch.py`. Once `base.py` read through
   `open_repo`, nothing in the package called it, so it moved into `tests/test_fetch_git.py` as a
   one-read helper over `open_repo`, and its tests pass there with their behaviour unchanged.)
4. **`base.py`**: `_Reader.visit` takes an identity, a label, a text and a "home" (real path
   dir, or open repo + directory); a `place` hook maps a git `base` to where it is read
   (decision 4). Resolve each `base` entry by kind (path, relative-in-repo
   per decision 2, git mapping); same each-once, cycle (chain printed with labels) and 64 cap.
   `load_manifest` keeps its signature; add `load_git_manifest(location, env)` replacing
   `parse_git_manifest`'s use in `read_manifest`. Update the module docstring and the two
   parse refusal messages (`parse_manifest` still refuses `base` in text: it has no home).
5. **`system.py`** `read_manifest`: a `GitLocation` goes to `load_git_manifest`, with `place`
   built from `config.fetch_from` (the manifest's own `manifest_location` call at line 947 moves
   into the same hook); the "only a manifest given as a file path" refusal for `://` is
   reworded to name Part B.
6. **`cli.py`**: `--manifest-ref/--manifest-path` on `resolve`, `validate`, `show`; shared
   helper builds the `GitLocation` (init's rules: a url with `--manifest-path` is git; ref
   without path is refused as init does); `validate` prints `<label>: valid`.
7. **`add_distro.py:499`** loop over `part.base`: skip a `GitLocation` entry (nothing on disk
   moves). (Amended after review: the move's preflight checks a git `base` by the url it is read
   from, the repo at the `fetch_from` prefix when set, and follows the chain into each repo
   through `base.walk_bases`, which reuses the reader and `open_repo`.) One hunk; **issue 36 touches this file in its own worktree**, so this hunk goes last
   and is rebased on #36 if it merges first. That worktree is not touched here.
8. **Docs**: `docs/spec.md` "Locations" last paragraph (path and git form read everywhere; URL
   refused until its part lands); `docs/spec.md` "How manifests combine", identity paragraph
   (line ~366: add the git rule, published location); `docs/design.md` "Where the manifest comes
   from" (drop "a manifest read from a git repo that has a `base` is refused", add the
   relative-in-repo rule, identity, commit in provenance, one clone per repo per run, 60 s per
   clone, cleanup of every open clone); `docs/design.md` "Where repos are fetched from" (~2116:
   delete "the last waits until a parent is read from git", say a git `base` is read at the
   prefix, `resolve`/`validate` read none); `docs/design.md` "What is built" (~2463: `base` is
   read as a path or a file in a git repo, a URL is refused; also the git-form paragraph ~604:
   `resolve`, `validate`, `show <manifest>` take it) and the `manifest` row near line 84 if its
   text changes; `CHANGELOG.md`. Roadmap unchanged.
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
| `src/repos_manifest/location.py` | identity (base parsing is in `manifest.py`: import cycle) |
| `src/repos_manifest/manifest.py` | `base` accepts a git mapping; messages |
| `src/repos_manifest/base.py` | read git and in-repo bases; docstring |
| `src/repos_manifest/system.py`, `fetch_from.py` | `read_manifest` uses the loader and the `place` hook; `fetch_from` applied to each git `base` |
| `src/repos_manifest/cli.py`, `init.py` | git options on `resolve`/`validate`/`show`; shared helper |
| `src/repos_manifest/add_distro.py` | one-hunk skip (coordinate with #36) |
| `docs/spec.md` (Locations, How manifests combine), `docs/design.md` (four places), `CHANGELOG.md` | as step 8 |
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

Changes, in this PR, every section step 8 names: `docs/spec.md` "Locations" and "How manifests
combine" (the identity paragraph); `docs/design.md` "Where the manifest comes from", "Where
repos are fetched from" and "What is built" (and, for the commit shown, "show" and "resolve").
No change to how the parts fit.

## Principles Self-Check

| Principle | Consideration |
|---|---|
| Keep one current design | Docs, docstring and messages change with the code, same PR |
| Ask about what matters | Part B waits for the owner's keep/drop list; Part A's choices are listed for veto |
| Only what's needed | One clone path; no cache; no url normalisation; `fetch_from` reuses `manifest_location` |
| Verify before claiming | PR says "Part of #1"; acceptance restated above |

## ADR Compliance

No ADR directory in this repository; not applicable.

## Consequences

| If we change... | Also update... | Included? |
|---|---|---|
| `Part.base` element type | `add_distro.py` loop, `combine.py` bases list | Yes (step 7; check `combine`) |
| Provenance label with commit | `output.py` head comment, `test_output.py`, `show` tests | Yes (decision 3) |
| `read_git_file` internals | `test_fetch_git.py`, `test_interrupted.py` | Yes, must pass unchanged (`read_git_file` itself moved into `tests/test_fetch_git.py`) |
| Spec "Locations", "How manifests combine" | `test_documents.py` | Yes |
| `fetch_from` on a git `base` | design ~2116 sentence, `status`'s "fetched from" text, `config.yaml` keeps published | Yes (decision 4) |
| `bare "git"` call at `fetch.py`:261 | issue 36 (parallel) moves it to a resolved git path via a shared helper | Small merge: this plan leaves that line alone and adds no new bare `"git"` call, so `open_repo` goes through `_git`; whichever lands second rebases |

## Open Questions

- Decision 3: show the commit, and in output head comments too, or only on the console?
  (Head-comment change checked harmless; see decision 3.)
- Decision 1: is reading a file twice under two spellings acceptable?
- Decision 4 is no longer open (design line ~2116).

## Part B starting point

The owner kept four behaviours for the URL form on 2026-12-10; Part B's plan starts from them
and is not designed here: a 1 MiB size limit; a 60 s time limit; up to 5 redirects, with no
downgrade from https to http; a relative `base` resolved against the URL. Part B's plan must also
say what an absolute path means in a URL-read manifest (host root, or refused), mirroring decision
2, and use the URL as written for identity. The owner's keep/drop list for any other behaviour
is still to be answered before Part B is planned.

## Estimated Scope

Part A: single PR (the add_distro hunk coordinated with #36). Part B: a later PR, unplanned.
