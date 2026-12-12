# Changelog

The format and the commands may change between versions before 1.0.

## Unreleased

- A repo's work trees are listed with `git worktree list -z` on git 2.36 and later, so a
  work-tree path holding a newline is read whole. An older git writes such a path across
  lines: its list is read only when no path it could give has a newline, checked before git
  lists them and again after, and refused otherwise, saying why and that git 2.36 reads it.
  One window stays on such a git: a work tree with a newline added and removed again (or moved
  and moved back) between the two checks is not seen. This is in `update.work_trees`, so `sync`,
  `switch` and the other commands that check which work tree holds a branch leave the repo
  alone, and `add-distro`'s move is refused, rather than misreading the list.
- A manifest, and a `base` in any manifest, is read from an `http` or `https` URL: by
  `resolve`, `validate`, `show` and `init`, and as `config.yaml` records it for `sync`,
  `status`, `show`, `build` and `add-distro`. At most 1 MiB is read; one fetch has 60 seconds,
  redirects included; at most 5 redirects are followed, none from https to http. A URL with a
  user name or a password is refused, and plain http to another machine is read with a
  warning. A relative `base` in a manifest read from a URL is taken from that URL as written;
  an absolute path, a `//host` form, a `?` or `#`, a `%2e` and a climb above the host's root
  are refused. A URL is known by its text as written, and fetched once per run. On a system
  whose `fetch_from` has `fallback: false` a URL is refused before any request (`fallback:
  true` is not built yet).
- `base` reads a file in a git repo (a mapping of `url`, `version` and `path`) in any manifest,
  and a manifest read from a git repo may have a `base`: a relative path there is a file in the
  same repo, at the same version and commit. Each repo is cloned once per run. A manifest in a
  git repo is known by its published `url`, `version` and `path`; in a system with
  `fetch_from`, a `base` in the git form is read at the prefix too.
  A manifest read from a repo that is not on the disk cannot name a `base` in the git form
  whose url is a path or a `file://` url. This is judged by how the url is written: an `ssh` or
  `host:path` url to the local machine, or to a loopback address, is not caught, since any such
  url can reach the local host through a forward.
- With no terminal, each run of git that reads a manifest has its own 60 second limit: the
  clone, and each later read from that clone, so the time other repos' clones take never counts
  against a read.
- `resolve`, `validate` and `show` take the manifest in the git form, with `--manifest-path`
  and `--manifest-ref` as `init` does.
- A manifest read from a git repo is shown with the commit it was read at
  (`url  version  path  @ <commit>`) in `show`, `validate`'s `base:` lines and the resolved
  files' head comments.
- A rewrite of `config.yaml` or `state.yaml` keeps the file's mode: one made private stays
  private.
- `sync` and `build` no longer refuse a distro because another distro was recorded meanwhile
  (such as by an `add-distro`); they refuse when anything else in `config.yaml` changed, the
  message naming what, or when their distro was taken out of it.
- Reading a manifest from git with no terminal also sets an empty `GIT_ASKPASS` and
  `SSH_ASKPASS_REQUIRE=never`, so neither git nor ssh runs an askpass program.
- A stop just as the warning that a previous output is kept aside is printed no longer loses
  the warning.
- The lock refusal says "an add-distro", not "a add-distro".
- `add-distro` on a flat system:
  - run from inside a `build/` the move removes, it works from the system directory, so the
    new distro's first sync no longer fails on a current directory that is gone;
  - a repo inside a `build/`, `install/` or `log/` the move removes (a layer's, not one inside
    a repo) no longer refuses the move for its remotes, or for linked work trees that go with
    it;
  - a layer directory on disk that neither `layers.txt` nor `state.yaml` records refuses the
    move, naming a plain `sync`, before the question and again under the distro's lock; before,
    the move left it behind, in neither layout;
  - a stop signal just before `moving.yaml` is written, or while it is removed, no longer says
    a move was stopped;
  - a directory the move cannot empty that another user owns is named with
    `sudo chown -R "$USER" <directory>`, which `chmod u+rwx` cannot replace, then
    `chmod u+rwx <directory>` should its mode still refuse;
  - a repo inside a `build/`, `install/` or `log/` the move removes that has a work tree
    outside every one the move removes (a linked one, or the one `core.worktree` names) refuses
    the move, naming the repo and the work tree, which would lose its repo; one in a directory
    the move removes goes with it, and a work tree there of a repo stored elsewhere does not
    refuse it. A linked work tree that is not there (on a device not mounted, say) refuses it,
    locked or not, with `git worktree prune` to run if it is gone for good. A bare repo there that git will not
    open refuses it too. The checkout of a git directory made with `--separate-git-dir` is not
    checked, since only that checkout's own `.git` file names it (the repo's linked work trees
    are);
  - a directory at the top of the system directory that the user cannot search refuses the
    move, since it may be a layer the move would leave behind (PR 35 let it through), with
    `chmod u+rwx`, or `sudo chown -R` for another user's, or moving it out of the way;
  - a layer directory recorded nowhere names moving it out of the way, if it is not a layer of
    this system, beside the `sync`;
  - a stopped move's finish reads `moving.yaml` with signals held, and notes the move as under
    way in the same held block, so a stop signal from then on, while it waits for the distro's
    lock or checks `moving.yaml` again, says the move was stopped, and how to finish it;
  - on a flat system, and for a manifest in the git form, `git` and `vcs` are found before the
    run moves to the system directory, from the directory it was started in (a stopped move's
    finish finds them after it, from the system directory), and a relative or empty `PATH`
    entry is not looked in, by the tool or by the `vcs import` it runs.
- `git` is looked for in the absolute entries of `PATH` only (with no `PATH`, in those of
  `os.defpath`, as before), and every `git` and `vcs` a command runs, `vcs --version` included,
  is given a `PATH` without its relative and empty entries.
- The design says what the code does on the config lock, the order of `add-distro`'s
  refusals, the lock files a refusal may leave, and a password asked for with no terminal.

## 0.2.1 - 2026-12-08

- The README is rewritten as a front page for GitHub and PyPI: a quick start, a command table
  and short install notes. Install details moved to `docs/install.md`, the survey of other
  tools to `docs/design.md`.
- This changelog.

## 0.2.0 - 2026-12-08

- First release on PyPI: `pipx install repos-manifest`.
- Package metadata for PyPI: SPDX license, project URLs, classifiers.
- A release workflow: a manual run from `main` uploads to TestPyPI, and a `v*` tag on `main`
  that names the built version uploads to PyPI.
- CI builds the package and checks it with `twine` on pull requests, and runs the tests after
  a push to `main`.
- `tools/nightly.sh` runs the tests unattended, for a scheduled job.
- An SPDX license line in every Python file.

## 0.1.0 - 2026-12-05

- First release as a repository of its own, installed from the git repository at a tag.
- The commands `init`, `add-distro`, `show`, `resolve`, `validate`, `sync`, `status` and
  `build`, reading the manifest format in `docs/spec.md`.
- First version under this name: the tool was called `ros-manifest` until the rename of
  2026-11-18, which renamed its directory, command and Python package.
