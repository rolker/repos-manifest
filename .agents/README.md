# Agent Guide: repos-manifest

> Reads a manifest of the repos of a project made of many git repos, works out what it comes
> to for a machine (role, distro, extra groups), and sets up, syncs and builds a system
> directory from it.

## Package Inventory

| Package | Language | Description |
|---------|----------|-------------|
| `repos_manifest` | Python (>= 3.10) | The `repos-manifest` command (`repos_manifest.cli:run`). Its modules are not an interface for other code. |

## Repository Layout

```
repos-manifest/
├── src/repos_manifest/   # The package, one module per concern (below)
├── tests/                # pytest; fixtures/ holds manifests and expected .repos output
│   └── fixtures/
│       ├── p11/, project11/   # A real-world manifest and what it resolves to
│       └── stub_colcon/       # A stand-in colcon for most build tests
├── docs/
│   ├── spec.md          # The manifest format
│   ├── design.md        # The tools' design; "What is built" says what exists today
│   └── roadmap.md       # Direction: the acceptance case and its lines
├── pyproject.toml       # Package, the `vcs` and `test` extras, the console script
└── .pre-commit-config.yaml
```

## Architecture Overview

Two halves, as `docs/design.md` "The parts" describes them:

- **The resolver** reads a manifest and the manifests it builds on, combines them, and picks
  the repos for a role, distro and extra groups. It clones nothing and builds nothing.
  - `yamlload.py`: safe YAML loading and the character rules for manifest text.
  - `manifest.py`: reads and checks one manifest as a `Part`.
  - `base.py` + `combine.py`: follow `base` and merge the parts in reading order.
  - `location.py` + `fetch.py`: a manifest given as a file in a git repo, read from a bare,
    shallow clone in a temporary directory.
  - `selection.py`: from a combined manifest to the repos of each layer, keeping what was
    left out and why (`LeftOut`).
  - `fetch_from.py`: rewrites each repo's url to a prefix named in the system's
    `config.yaml`.
  - `output.py` (`resolve`) and `show.py` (`show`): write `.repos` files or print the result.
- **The system commands** act on a system directory, calling `vcs`, `git` and `colcon` as
  commands, never as libraries.
  - `system.py`: finding the system directory, `config.yaml`, `state.yaml`, its layout (flat,
    or a directory per distro with `--distro-dirs`).
  - `init.py`, `sync.py`, `update.py`: set up a system, clone what is missing, and bring
    existing clones in line. `update.py` holds the rules that never lose a person's work.
  - `add_distro.py`: add a distro to a system, moving a flat one into a distro directory
    first.
  - `status.py`: read-only comparison of the system against the manifest.
  - `build.py`: builds the layers in order with colcon, trusting its own record
    (`.repos-manifest/built-<distro>.yaml`) rather than colcon's files.
  - Shared: `gitenv.py` (the environment every `git`/`vcs` gets), `masking.py` (hides url
    credentials in output), `signals.py` (SIGINT/SIGTERM/SIGHUP become an exception so
    cleanup runs).

`cli.py` wires the subcommands: `resolve`, `validate`, `show`, `init`, `add-distro`, `sync`,
`status`, `build`.

## Key Files to Read First

1. `docs/spec.md`: the manifest format, which every command reads.
2. `docs/design.md`: the tools' design; read "The parts", the section for the command in
   hand, and "What is built".
3. `src/repos_manifest/cli.py`: the subcommands and their options.
4. `src/repos_manifest/selection.py`: the selection rules (groups, roles, distros, layers).
5. `src/repos_manifest/update.py`: the rules `sync` follows for a repo that is already there.
6. `docs/roadmap.md`: the Direction section, what must be true for the acceptance case.

## Build & Test

Nothing to build. Install in a virtual environment with the test extra and run pytest:

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[test]'
.venv/bin/pytest tests
```

- The test extra installs vcs2l (the `vcs` command). The tests clone from local git
  repositories and need `git`; they fail when no `vcs` is found.
- Tests marked `colcon` build small CMake packages with the real colcon and need `colcon`
  and `cmake` on `PATH`. They are skipped when either is missing, unless
  `REPOS_MANIFEST_REQUIRE_COLCON=1` is set (CI sets it), which makes that a failure.
- CI (`.github/workflows/test.yml`) runs the tests on Python 3.10 and 3.14, and pre-commit
  over every file.

## Dependencies

| Component | Depends On | What It Uses |
|-----------|-----------|-----------------|
| `repos_manifest` | PyYAML | Safe loading of manifests (the one required dependency) |
| `init`, `sync`, `add-distro` | `vcs` (vcs2l or vcstool) | Cloning missing repos |
| `status`, `sync`, git manifests | `git` 2.23 or later | Reading and updating clones, reading a manifest from a repo |
| `build` | `colcon` | Building each layer |

## Common Pitfalls

- **The documents are written for any user of the tool.** `tests/test_documents.py` fails
  when `README.md` or a file in `docs/` names a particular caller's integration (see the
  patterns in that test). Keep caller-specific text out of them.
- **Code comments and docstrings cite the design by section name** (for example
  ``docs/design.md``, "sync"). A change to behaviour updates the matching section of
  `docs/design.md` or `docs/spec.md` in the same change.
- **Refusals come before changes.** `init` and `add-distro` check every refusal, in the order
  of the design's table, before writing anything. Keep that order when adding a check.
- **Temporaries** in a system live in `.repos-manifest/` and are named
  `.repos-manifest-tmp-<pid>-<8 characters>`; `sync` removes only its own pattern.
- **Every url printed goes through `masking`**, so credentials in a url are not shown.
- **Style**: black and flake8 with a line length of 100 (`.pre-commit-config.yaml`); the
  hooks also refuse commits to `main`.
