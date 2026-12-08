# Installing

The [README](https://github.com/rolker/repos-manifest/blob/main/README.md#installing) gives
the common installs: from PyPI with pipx or into a virtual environment, with or without the
`vcs` extra. This page gives the others. What each command needs is under
[What the tools rely on](design.md#what-the-tools-rely-on).

## From a clone

From a clone of the repository, install it from its directory:

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
```

With the `vcs` extra:

```bash
.venv/bin/pip install -e '.[vcs]'
```

With pipx the extra is named when the tool is installed, and with uv tool, vcs2l is named with
`--with`, here from the clone's directory:

```bash
pipx install -e '.[vcs]'
uv tool install -e . --with vcs2l
```

## An install with no vcs

An install that has no `vcs` gets one by installing vcs2l into the tool's own environment:
`pip install vcs2l` with the pip of the environment the tool is installed in (for the `.venv`
install above, `.venv/bin/pip`), `pipx inject repos-manifest vcs2l` for a pipx install, or, for a uv
tool install, whose environment has no pip, `uv tool install --with vcs2l` followed by what
the tool was installed from, which installs the tool's environment again with vcs2l in it.
It builds that environment from only the options given, so repeat the ones the tool was
first installed with, such as `-e`, `--python` or other `--with` packages.

## The installed version

`repos-manifest --version` prints the installed version alone. It is the version recorded
when the tool was installed: after the version in `pyproject.toml` changes, an editable install
(`pip install -e`) prints the old one until it is installed again with the same command.

## Work not yet released

Work not yet released installs from the git repository's `main` branch. Over an install
already there, pipx changes nothing without `--force`:

```bash
pipx install --force 'repos-manifest[vcs] @ git+https://github.com/rolker/repos-manifest@main'
```

## Upgrading

A pipx install upgrades with `pipx upgrade repos-manifest`, and one in a virtual environment
with that environment's pip:

```bash
pipx upgrade repos-manifest
.venv/bin/pip install -U 'repos-manifest[vcs]'
```

The reader of the earlier format, with its cache of parent manifests and its
`REPOS_MANIFEST_GIT_TIMEOUT` setting (`ROS_MANIFEST_GIT_TIMEOUT` before the rename), is gone:
a `.repos-manifest-cache` or `.ros-manifest-cache` directory it left can be deleted.

A manifest in the tool's earlier format (repos under `repos:` by layer) is refused with a
message that names that format
([what is built](design.md#what-is-built)).

## Running the tests

From a clone, with the test extra:

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[test]'
.venv/bin/pytest tests
```

The tests need `git`, and a `vcs`: one in an absolute entry of `PATH` is used before the one
the test extra installs. The ones marked `colcon` build small CMake packages with the real
`colcon` and `cmake`, and are skipped when either is missing, unless
`REPOS_MANIFEST_REQUIRE_COLCON=1` is set, which makes that a failure.
[tools/nightly.sh](https://github.com/rolker/repos-manifest/blob/main/tools/nightly.sh) runs
the suite unattended; its header gives its options and exit codes.
