# Plan: repos-manifest: the resolver reads the format in the spec (Part A delivered; Part B, the URL form)

## Issue

https://github.com/rolker/repos-manifest/issues/1

## Context

The format has three location forms: a path, an http(s) URL, a file in a git repo. Built: path
`base`, chain order, each manifest once, cycle error, 64-manifest cap (`base.py`); a git-read
manifest for `init`, `sync`, `add-distro`, `show`/`status` in a system (`fetch.py`,
`location.py`, `system.read_manifest`), but alone: `parse_git_manifest` refuses its `base`.
Not built: a git `base` (anywhere); `resolve`, `validate` and `show <manifest>` with the git
form; the URL form.

**Two parts.** Part A (**delivered, PR 37, merged**; kept below as the record): the git form for `base`, also inside a manifest
read from git, and `resolve`, `validate`, `show` taking the git form. Part B (**planned below**): the http(s) URL form, for `base` and for the manifest. The owner's
condition of 2026-11-30 (issue comment "Added from rolker/agent_workspace#499") was that each
behaviour beyond fetching and reading the file is kept or dropped by him; his four answers of
2026-12-10 are B1 to B4, and every other behaviour was put to him and is answered under "Owner decisions (2026-12-11)". Part B's PR says "Closes #1" (Part A's said "Part of #1").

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

## Part B: the http(s) URL form

Acceptance: (1) a `base` that is an http(s) URL, and a manifest given as one to `resolve`,
`validate`, `show`, `init` (and recorded for `sync`, `status`, `build`, `update`, `add-distro`),
are read, with chain order, each-once, cycle error and the 64 cap holding across all three forms;
(2) B1 to B4 hold and are tested; (3) docs and messages say what is true; the roadmap line
`gh-issue 1 closed` is true when the PR merges.

### The owner's decisions (2026-12-10)

- **B1** at most 1 MiB (1048576 bytes) of body; more is refused, by `Content-Length` early and by
  counting while reading (a body with no length, or chunked, is stopped at the limit +1 byte).
- **B2** 60 s for one fetch (the same `TIME_LIMIT` as a clone): **one deadline per fetch**, from the
  start of the request to the end of the body, shared by every redirect hop and every read (host
  decision on the plan review). How urllib allows it: its socket timeout is fixed per request at
  `open`, so (a) each hop's `open` gets a timeout of the time left (`open(req, timeout=left)`, and in
  `redirect_request` the new request's `timeout` is set to the time left, the hop refused with the
  "took more than 60 s" message when none is left); (b) the body is read in 64 KiB chunks, the deadline
  checked between chunks, and no read waits longer than the time left at its start (the socket's
  timeout from that hop is at most the time left when the hop opened, and the check between chunks
  ends the fetch once the deadline has passed). No private attribute (`resp.fp.raw._sock`) is touched.
  **Remaining overrun, stated in design.md:** one blocked read may run to the hop's timeout, which was the
  time left when the hop opened, so a stall that starts late in the fetch can end it up to that long
  after the deadline (bounded by 60 s, never repeated: the next check ends the fetch); `getaddrinfo`
  is not interruptible either. A server that sends part of the body and stalls ends the fetch, with
  the time-limit message, no later than the hop's timeout (test below).
- **B3** at most 5 redirects; one from https to http is refused (http to https, and same scheme, are
  followed); a loop is stopped by the count. Only 301, 302, 303, 307, 308 with an http(s) `Location`.
  The handler subclass does this itself, not through urllib's defaults: (a) **308**: Python 3.10, which
  CI tests (`requires-python >=3.10`, matrix 3.10 and 3.14), has no `http_error_308` and its
  `redirect_request` refuses 308 (both arrive in 3.11), so the subclass defines
  `http_error_308 = HTTPRedirectHandler.http_error_302` and accepts 308 in `redirect_request`
  (as 307, method and body kept; a GET has none); (b) **a non-http(s) `Location`** (`ftp://`,
  `file://`) is refused in `redirect_request` (urllib's default would accept `ftp://`), with the
  "not an http(s) URL" message; (c) **the count**: the subclass counts hops itself (limit 5, "more than
  5 redirects"), and sets `max_repeats` and `max_redirections` above it so urllib's own stop is
  never the one seen; if urllib's "infinite loop" `HTTPError` still arrives (the same URL four
  times, which a counter of 5 would also reach), `read_url` maps it to the same "more than 5
  redirects" text.
- **B4** a relative `base` in a URL-read manifest is resolved against the URL of the manifest that names it.

### Design choices the plan makes (the spec is silent; the owner may veto)

1. **Absolute path in a URL-read manifest: refused**, mirroring decision 2 (git). `base: /x.yaml`
   in a manifest read from a URL would otherwise mean the reader's disk in one place and the host
   root in another; the message says to give a full URL (host root is reachable by writing it).
   Also refused: a `//host/x` form, and a result that climbs above the host root through `..`
   (resolved as text by **RFC 3986 section 5.2.4 remove_dot_segments** on the path, not with
   `urljoin`, which clamps silently, and not with `posixpath.normpath` as Part A does for git
   paths: `normpath` folds `a//b` to `a/b` and treats a leading `//` specially, which would change
   the URL text that is the identity; remove_dot_segments leaves empty segments alone. A percent-encoded
   dot segment (`%2e`, `%2E`, in any segment of a relative `base`) is **refused** with a message
   saying to write the dots plainly, so no spelling hides a climb; it is not decoded or compared). A
   relative reference keeps no query or fragment of the naming URL; a `?` or `#` in a `base`
   string is refused (a manifest is a file, not a query). A path manifest or a git manifest may
   name a full URL; a URL manifest may not name a path on the disk (it has none), and may name a
   git mapping, but not one whose url is on the reader's disk (the existing `_on_disk` rule, with
   a URL home counting as "not on the disk").
2. **Identity is the URL as written**: no normalisation (no case folding),
   no trailing-slash or `:443` folding, fragment and query as written; the redirect's final URL is
   never the identity (so the chain is the same whichever way a server redirects). The three kinds
   (path, git, URL) never equal each other. A relative `base` is resolved against the **written**
   URL of its manifest, not the final one after redirects (same reason; cost: a server that
   redirects to another directory makes a relative `base` point where the written URL says, which
   is what the author sees). Goes into `docs/spec.md` "How manifests combine", identity paragraph.
   Cost: two spellings of one file are read twice (as for git, decision 1).
3. **A URL on a `fallback: false` system is refused (owner decision F6); otherwise read as written.**
   `fetch_from` rewrites a git repo to `prefix/<name>`; a URL has no repo name to build one from,
   and there is **no URL mirror rule**. What a URL does depends on the system's `fetch_from`:
   - **no `fetch_from`, or `fallback: true`**: the URL is read as written.
   - **`fallback: false`** (a field machine): a URL manifest or URL `base` is refused, because
     reading it would reach for a public host the machine was not told to. Message (one text,
     one place): "<naming manifest and `base` entry>: <url> is a URL, and this system's
     `fetch_from` has `fallback: false`, so it reads nothing from a host it was not told to; use
     the git form (a `url`, `version`, `path` mapping, fetched from the `fetch_from` place), a
     path, or copy the file onto the machine".
   **Where it happens**: in the `place` hook, the one place every location read under
   `fetch_from` already passes (`base.py` `_locate`, ~line 260, calls `place(location, what)`
   for a git `base`; `fetch_from.fetch_from_place(prefix, what)` builds the hook and raises
   `FetchFromError`). `fetch_from_place` is defined in `system.py` (~966); the hook gains the system's `fallback`
   (`fetch_from_place(prefix, what, fallback=False)`, set from `FetchFrom.fallback`), passed at
   **all three call sites**: `system.py` ~958, `init.py` ~360 and `add_distro.py` ~800. The `Place`
   alias (`base.py` 55) is widened to `Callable[[Location], Location]` over `GitLocation` and
   `UrlLocation` (the hook returns the kind it was given). Given a `UrlLocation`, the hook raises
   `FetchFromError` when `fallback` is false and returns it unchanged otherwise. So `_locate` must call `place` for a
   `UrlLocation` too (Part B step 4 changes "`place` not applied" to "`place` applied, as for a
   git location"), and `read_manifest` does the same for a URL manifest, before any request:
   a refused URL costs no fetch. `init` with `--fetch-from` and a URL manifest is refused the
   same way (its hook is the same one). No `fetch_from`: `place` is `None`, nothing is checked.
   **Today's config**: `fallback: true` is refused when `config.yaml` is read (`system.py`
   `_read_fetch_from`, "fallback is not built yet"), so every `fetch_from` system a user can
   make reads as `fallback: false` and refuses URLs; the read-as-written branch is reachable
   now only with no `fetch_from` and, when fallback is built, with `fallback: true`. The branch
   is written and tested through the hook directly (`FetchFrom(prefix, True)`), not through
   `config.yaml`. **The docs must not present the `fallback: true` case as reachable today**: they
   say `fallback: true` is not built yet, as the `fetch_from.py` module docstring (lines 11-12) does.
   **add-distro's move check and `walk_bases`** skip such a URL on a `fallback: false` system
   (they never fetch it, as for choice 5's "nothing on disk"; `walk_bases` already swallows a
   failed read for the real read to report, and the refusal is raised before any request, so no
   fetch and no 60 s wait). This holds for the **start manifest** too: `walk_bases` applies
   `place` to a URL start (not only to its `base` entries, which pass `_locate`), and
   `recorded_paths` applies `place` to a URL `config.manifest` as it does to a git one
   (`add_distro.py` ~812-815), skipping it on refusal, so the check never fetches a refused URL. The real read (`load_url_manifest`, under the lock and again after
   the move) reports the refusal with the message above. The check neither adds a problem for
   it nor follows it, so a chain whose URL is refused is judged only by what could be read.
   **Docs**: `docs/design.md` "Where repos are fetched from" gains a paragraph after the
   `fallback: false` paragraph: a URL manifest or URL `base` is refused with `fallback: false`
   (this is what "a field machine never reaches for the public host without being told to"
   means for a URL), read as written with `fallback: true` or no `fetch_from`, and there is no
   URL mirror; "Where the manifest comes from" says the same where it names the URL form. The
   spec says nothing about `fetch_from` beyond one pointer in "How manifests combine" (line
   ~379, "`fetch_from` in the design document", about identity); it gets one sentence there
   (a URL is known by its written form, and is refused where `fetch_from` says `fallback:
   false`) and "Locations" says a tool may refuse a URL under a setting the design names.
4. **One fetch per URL per run is kept**, as `Clones` keeps one clone per repo: a `Urls` cache keyed
   by the URL as written, living on the run's `Clones` object (`clones.urls`, so no signature in
   `base.py`, `system.py`, `add_distro.py` changes; the implementer may rename if it reads better). It
   caches the **error too**, because `walk_bases` swallows a failed read for the real read to
   report: without it a dead URL would cost two 60 s waits in add-distro. The error is stored
   **without** the first naming manifest's `label: where:` prefix (the URL-level text only), and
   `_read` adds the prefix of the manifest asking, as `Clones.open` relabels, so a second manifest
   naming the same dead URL is reported under its own name. **`Stopped` (the stop signal) is
   never cached**: it propagates and the next read of that URL fetches again. "One fetch (and one
   warning) per URL per run" is true **where the run shares one `Clones`**: add-distro passes one
   across its three reads; `_Reader` makes its own when none is passed (`base.py` ~199), so a
   plain `resolve`/`validate`/`show` makes one per read of the chain (which is its one run).
   Nothing is kept between runs (that is the caching question below). Reason: add-distro reads a chain several times in
   one run (before the question, under the lock, after the move); a changing file must not give
   it two different chains.
5. **add-distro's move check treats a URL base as nothing on disk** (and skips a URL that choice 3 refuses). In `base_problems`'s `check`,
   a `UrlLocation` entry is followed (`return True`, so the manifests it names are checked: its git
   mappings are judged by the url they are read from, as today) but adds no problem itself: no path
   under it can move. `recorded_paths`: a `config.manifest` that is a URL is neither mapped nor
   a problem (`location` stays as is) once `place` has accepted it (choice 3), and `base_problems` starts from it; `walk_bases` takes a
   `UrlLocation` start and entries carry `directory=None, read_from=None`. All three reuse the run's
   `Urls` cache, so the check fetches each URL once.
6. **Messages and labels**: label is the URL as written with `userinfo` masked (`masking.mask_url`);
   no commit is shown (a URL has none). Errors name the naming manifest and `base` entry, then the
   URL: HTTP status, "more than 1 MiB", "took more than 60 s", "more than 5 redirects", "redirect
   from https to http refused", "not valid UTF-8", "not an http(s) URL" (any other scheme, for
   example `file://` or `ftp://`, refused before any request).

### Approach

1. **`location.py`**: `UrlLocation(url)` frozen dataclass with `label()`; `identity` returns
   `("url", url)`; `Location` union gains it; `check_url_location(text, source)` (http/https only,
   non-empty host, **no `user:pass@` (F1: refused, message says a private manifest is read as a git file or a path)**, no control or invisible characters, via `has_unsafe_char`, and `remember_url`
   for masking). `is_path` already separates `https://h/x` from a path.
2. **New `src/repos_manifest/fetch_url.py`** (not `http.py`, which shadows nothing but confuses):
   `Urls` and `read_url(url, deadline)` over `urllib.request` only (`build_opener` with a
   `HTTPRedirectHandler` subclass (B3: `http_error_308`, non-http(s) refused, own count) overriding `redirect_request` to count to 5, refuse
   https->http, and pass each hop the time left (B2), a User-Agent `repos-manifest/<version>`, `Accept-Encoding: identity` so the 1 MiB
   limit is of the bytes counted, no `HTTPPasswordMgr`/cookie handlers). `read_url` writes a one-line stderr warning, once per URL per run (in `Urls.read`, so the cache keeps it to one), for an `http://` URL whose host is not loopback (`localhost`, `127.0.0.0/8`, `::1`) (F5). Read in 64 KiB chunks
   against B1 and B2 (deadline checked between chunks, hop timeout = time left), decode strict UTF-8, wrap `URLError`/`HTTPError`/`TimeoutError`/`OSError`/
   `ValueError` into `ManifestError`. `Urls.read(url)` caches text or error (error without a naming prefix, never `Stopped`: choice 4). `Clones` gets a `urls`
   attribute (`fetch.py`). No temp files, so nothing for the stop-signal handler to clean; a
   `Stopped` raised in a read just propagates. Residual: `getaddrinfo` is not interruptible by
   the deadline in urllib; the deadline is checked as soon as it returns (stated in design).
3. **`manifest.py`**: `base_locations` returns `UrlLocation` for a string with ':' before its first '/'
   (scheme check through `check_url_location`; `host:x` forms and other schemes keep a clear
   refusal); reword `_BASE_PATH_ONLY`; `Part.base` element type gains `UrlLocation`.
4. **`base.py`**: `_Home` gains a URL variant (`url` set, `path` unused) **with its own marker**
   (`is_url`, or a `kind`): today "no git location" means "on the disk" in four places, and a URL
   home with `location=None` would be read as a disk path in each. All four are changed: `_locate`
   (the `home.repo is None` branch that joins with `realpath`, ~263), `_read` (`home.location is
   None` / `home.repo is None`, ~291-294), `walk_bases` (`directory = os.path.dirname(home.path) if
   home.location is None else None`, ~152: a URL start has `directory=None`) and the `_on_disk` guard
   (~253: `home.location is not None and not _on_disk(home.url)` must count a URL home as not on
   the disk). `Place` widened (choice 3). `_locate` handles a
   `UrlLocation` written (identity/label as above, `place` applied as for a git location: choice 3) and a relative string when
   the home is a URL (rules of choice 1, via a `resolve_relative_url` helper in `location.py`: remove_dot_segments, `%2e` refused);
   `_read` reads a URL home through `clones.urls`; `visit` gets `commit=None` for it;
   `load_url_manifest(location, env, place, clones)` beside `load_git_manifest`; `walk_bases` accepts
   a `UrlLocation` start and applies `place` to it (choice 3); `BaseEntry.written` type updated; docstring updated; `_on_disk` check
   treats a URL home as not on disk.
5. **`system.py`**: `read_manifest` dispatches `UrlLocation` to `load_url_manifest`; drop the
   "is a URL ... not read yet" refusal (line ~936) and `ONLY_A_PATH` refusal (~245, config
   parsing: a string with `://` becomes a `UrlLocation`); `read_recorded_manifest` and
   `config.yaml` write/read the URL string back as given. `init.py` (~156) likewise accepts it.
6. **`cli.py`**: `resolve`, `validate`, `show`, `init` take a URL as the manifest argument with no
   new option; `--manifest-ref/--manifest-path` with a URL is refused (they belong to the git form);
   `validate` prints `<label>: valid`.
7. **`add_distro.py`**: `check` and `recorded_paths` as choice 5 (in `check`, the `UrlLocation` test comes **before** `os.path.join(directory, written)`: a URL written in a *path* manifest arrives with `directory` set), `place` applied to a URL `config.manifest` in `recorded_paths`, the third `fetch_from_place` call (~800) passing `fallback`, plus choice 3's skip of a refused URL (one hunk each; check that #36
   has merged, it did: main has it).
8. **Docs**: `docs/spec.md` "Locations" (URL read everywhere; B1 to B4 as the limits a reader
   applies) and "How manifests combine" (identity as written; absolute path refused);
   `docs/design.md` "Where the manifest comes from", "Where repos are fetched from" (choice 3: refused with `fallback: false`, read as written otherwise, no URL mirror), "What is built" (`base` is read in all three forms; replace "a URL is refused"), the
   time-limit text (~600: one 60 s deadline per fetch, per URL, covering every redirect hop and read; the remaining overrun of one blocked read, bounded by the hop's timeout, stated; `fallback: true` stated as not built yet); `README`/`CHANGELOG`; `docs/roadmap.md`
   unchanged (its check `gh-issue 1 closed` becomes true at merge). Plan says "Closes #1".
9. **Tests**: new `tests/test_url_read.py` with a threaded `http.server` fixture (like
   `tests/githttp.py`): 1 MiB exactly passes, +1 refused with and without `Content-Length` and
   chunked; time limit with a dribbling server and `TIME_LIMIT` patched small (and no 60 s sleep); **a server that sends part of the body and then stalls**: the fetch ends with the time-limit message no later than the hop timeout after the deadline (small `TIME_LIMIT`); a redirect chain whose hops each take part of the limit ends at the one deadline;
   5 redirects pass, 6 refused, a loop refused (same "more than 5 redirects" text), **308 followed (a server test, so the Python 3.10 job catches the missing urllib support)**, a redirect to `ftp://` or `file://` refused, http->https allowed and https->http refused
   (unit-test `redirect_request` with a stub request, since no TLS server is needed); non-2xx,
   non-UTF-8, `file://`/`ftp://` refused; one fetch per URL (server hit counter) across a chain
   with the URL twice, and across add-distro's three reads, including a failing URL fetched once.
   `tests/test_base_url.py`: URL `base` from a path, git and URL manifest; relative `base`
   (`./a`, `../a`, `sub/a`), absolute, `//host`, `?`, above-root refused; identity as written
   (redirect does not change it; two spellings read twice); `a//b` kept as written and `%2e%2e` refused; cycle a -> URL b -> path c -> a; 64
   cap; a dead URL named by two manifests reported under each one's own name, fetched once; `Stopped` not cached; git mapping with a disk url refused from a URL manifest; `fetch_from` leaves URLs alone.
   CLI cases in `test_cli.py`, `test_show.py`, `test_init.py`, `test_system.py`; credentials
   masked in labels and errors (`test_masking.py`); `test_documents.py` checks docs against messages.
   **Tests for the owner's decisions** (in `tests/test_url_read.py` and `tests/test_base_url.py`):
   F1: `https://user:pw@host/x` and `https://user@host/x` refused as `base` and as manifest, before
   any request (server hit counter 0), message names the git and path forms, the password never
   in the message. F5: an `http://` URL on a non-loopback host (a name resolving to the test
   server, or the check unit-tested on `check_url_location`/`Urls` with a stubbed opener) gives
   exactly one stderr line per URL per run, also when it is named twice in a chain; `http://127.0.0.1`,
   `localhost`, `[::1]` and any https URL give none. F6: with `FetchFrom(prefix, fallback=False)`
   a URL manifest and a URL `base` (from a path, a git and a URL manifest) are refused with the
   message naming git, path and copying, and the server sees no request; with `FetchFrom(prefix,
   fallback=True)` and with no `fetch_from` the same chain is read as written (no prefix applied:
   the request path is the written one); a `config.yaml` with `fetch_from` and no `fallback` refuses
   a URL (end to end through `resolve`/`show`); add-distro on a `fallback: false` system with a URL
   `base`, **and with a URL `config.manifest`**, makes no request (counter 0) in its check and `walk_bases`, and its real read reports the refusal.
   F2: one test sets `http_proxy` to a counting stub server and sees the request arrive there
   (and `no_proxy` bypass it). F3: a second run fetches again (no cache file under the system).
   F4: a test that no `--insecure`-like option exists (`resolve --help`) and that a certificate
   failure (a stubbed `ssl.SSLCertVerificationError`) is an error naming the URL. F7: a
   `text/html` body that is valid manifest YAML is read.
   Any parallel test command names its job count (`-n 4`).

### Files to change (Part B)

| File | Change |
|---|---|
| `src/repos_manifest/fetch_url.py` (new) | `Urls`, `read_url`, limits, redirect handler |
| `src/repos_manifest/location.py` | `UrlLocation`, identity, `check_url_location`, relative resolution |
| `src/repos_manifest/fetch.py` | `Clones.urls` |
| `src/repos_manifest/manifest.py`, `base.py` | URL `base`; URL home; `load_url_manifest`; `walk_bases` |
| `src/repos_manifest/system.py` | URL accepted; refusals removed; `fetch_from_place` (~966) gains `fallback`, call at ~958 |
| `src/repos_manifest/init.py`, `cli.py` | URL accepted; refusals removed; `fetch_from_place` call at ~360 passes `fallback` |
| `src/repos_manifest/fetch_from.py` | module docstring (lines 11-12, "a field machine never reaches for the published host"): a URL is refused with `fallback: false`; `fallback: true` not built yet |
| `src/repos_manifest/base.py` | also `Place` (55) widened; the four "on disk" places (step 4) |
| `src/repos_manifest/add_distro.py` | `check`, `recorded_paths` (nothing on disk; `place` on a URL manifest); `fetch_from_place` call at ~800 |
| `docs/spec.md`, `docs/design.md`, `README.md`, `CHANGELOG.md` | as step 8 (README: the URL form, and `fallback: true` not built yet) |
| `tests/` | step 9 |

### Prior art

`fetch.py`'s `Clones` (one per run, error handling, deadline) is mirrored; `masking.py`, `has_unsafe_char`
and `base.py`'s reader are reused. Standard library `urllib` is enough (limits, redirects and
timeouts are all expressible with a handler subclass and a read loop); `requests`/`httpx` rejected:
a new dependency for nothing this needs. Rejected: resolving with `urljoin` (silently clamps
`..`, accepts `//host`), identity by final URL (depends on the server).


### Owner decisions (2026-12-11)

The seven open questions are answered; each is carried out by the step named.

- **F1 authentication: dropped.** A URL with `user:pass@` (or `user@`) is refused with a message
  saying a private manifest is read in the git or path form; no `Authorization`, `.netrc` or token
  code, no `HTTPPasswordMgr`. Step 1 (`check_url_location`), step 2 (no password handler), step 9
  tests (F1).
- **F2 proxies: kept.** The environment proxies urllib honours (`http_proxy`, `https_proxy`,
  `no_proxy`) apply; nothing to write; the design says a proxy sees the URL. Step 2 (default
  opener's `ProxyHandler`), step 8 (design note), step 9 test (F2).
- **F3 caching between runs: dropped.** One fetch per URL per run stays (choice 4); nothing is
  written under the system. Step 2 (`Urls`), step 9 tests.
- **F4 TLS: default verification only.** No CA-bundle, client-certificate or insecure option.
  Step 2 (default `HTTPSHandler`), step 9 test (F4).
- **F5 plain http: kept**, with a one-line stderr warning for a host that is not loopback. Step 2
  (`Urls.read` warns once per URL per run), step 9 tests (F5).
- **F6 `fetch_from`: a URL is refused with `fallback: false`**; read as written with `fallback:
  true` or no `fetch_from`; no URL mirror rule. Choice 3; steps 4 (`_locate` applies `place`), 5
  (`read_manifest`), 7 (add-distro skips), 8 (docs), 9 tests (F6).
- **F7 Content-Type checks: dropped.** The body is read whatever its type; a wrong page fails as
  invalid YAML with the URL named. No step; step 9 test (F7).

## Estimated Scope

Part A: delivered (PR 37). Part B: one PR, which closes issue 1.
