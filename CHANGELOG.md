# Changelog

The format and the commands may change between versions before 1.0.

## Unreleased

- `base` reads a file in a git repo (a mapping of `url`, `version` and `path`) in any manifest,
  and a manifest read from a git repo may have a `base`: a relative path there is a file in the
  same repo, at the same version and commit. Each repo is cloned once per run. A manifest in a
  git repo is known by its published `url`, `version` and `path`; in a system with
  `fetch_from`, a `base` in the git form is read at the prefix too. An `http` or `https` URL is
  still refused, with a message that says it is not read yet.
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
    a repo) no longer refuses the move for its linked work trees or remotes;
  - a layer directory on disk that neither `layers.txt` nor `state.yaml` records refuses the
    move, naming a plain `sync`, before the question and again under the distro's lock; before,
    the move left it behind, in neither layout;
  - a stop signal just before `moving.yaml` is written, or while it is removed, no longer says
    a move was stopped;
  - a directory the move cannot empty that another user owns is named with
    `sudo chown -R "$USER" <directory>`, which `chmod u+rwx` cannot replace.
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
