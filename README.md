# repos-manifest

[![PyPI](https://img.shields.io/pypi/v/repos-manifest)](https://pypi.org/project/repos-manifest/)
[![test](https://github.com/rolker/repos-manifest/actions/workflows/test.yml/badge.svg)](https://github.com/rolker/repos-manifest/actions/workflows/test.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](https://github.com/rolker/repos-manifest/blob/main/LICENSE)

repos-manifest describes a system made of many git repos in one manifest file, and sets up,
updates and builds that system on each machine for the machine's role and distro.

It is for projects, ROS 2 ones in particular, whose code is spread over many repos and runs on
different kinds of machines: robots, operator stations, development machines. It writes
`.repos` files for `vcs` and builds with `colcon`.

Pre-1.0: the format and the commands may change between versions.

The [format specification](https://github.com/rolker/repos-manifest/blob/main/docs/spec.md), the [design](https://github.com/rolker/repos-manifest/blob/main/docs/design.md) and the
[roadmap](https://github.com/rolker/repos-manifest/blob/main/docs/roadmap.md) are in `docs/`.

## Quick start

A manifest for a small ROS 2 system, saved as `demo.manifest.yaml`: two layers, a `gui` group
that only the `developer` role switches on, and a branch per distro for `examples` and
`ros_tutorials`.

```yaml
format: 1
distros: [jazzy, rolling]
layers:
  - underlay
  - core
repositories:
  geographic_info:
    type: git
    url: https://github.com/ros-geographic-info/geographic_info.git
    version: ros2
    layer: underlay
  examples:
    type: git
    url: https://github.com/ros2/examples.git
    version: jazzy
    layer: core
    distros:
      rolling:
        version: rolling
  ros_tutorials:
    type: git
    url: https://github.com/ros/ros_tutorials.git
    version: jazzy
    layer: core
    groups: [gui]
    distros:
      rolling:
        version: rolling
groups: [gui]
roles:
  robot: []
  developer: [gui]
```

It needs ROS 2 Jazzy installed in `/opt/ros/jazzy`, and:

- `colcon`, from `ros-dev-tools` (the `[vcs]` extra does not bring it);
- `rosdep`, with `sudo rosdep init` and `rosdep update` done once;
- pipx.

Install the tool with `vcs`, and set up a developer machine on jazzy in an empty directory
beside the manifest. `init` shows what the manifest gives that machine, and asks before it
clones; answer `y`:

```bash
pipx install 'repos-manifest[vcs]'
mkdir demo && cd demo
repos-manifest init ../demo.manifest.yaml --role developer --distro jazzy
```

Then install the repos' dependencies, build, and source the result:

```bash
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths underlay/src core/src --ignore-src -y
repos-manifest build
source setup.bash
```

Later, to update, from a new shell in `demo` with only `/opt/ros/jazzy/setup.bash` sourced:

```bash
repos-manifest sync
repos-manifest build
```

## What it does

| Concept | What it is | What it is for |
|---|---|---|
| Layer | An ordered set of repos that is built as one unit, on top of the layers before it | Keeping build times down: a layer that rarely changes is built once |
| Group | A set of repos that is switched on or off together | Parts of the project that only some machines need, such as a simulator or the drivers for one hardware platform |
| Role | A named choice of groups | The different uses of the project: a robot, an operator station, a development machine |
| Distro | A major version of the project, built in its own environment | Picking the branch or tag of each repo that goes with a version of the underlying framework |

This repo holds the specification of the manifest format and a set of tools that work with
it. The tools are one way to use a manifest. Anyone can pick the ones they want, or write
their own against the specification.

- A manifest lists the repos of a system once. A role (robot, operator, developer) and a
  distro select which of them a machine gets, and at which branch or tag.
- A manifest groups its repos into ordered layers. The suggested layout, and the one the tools
  here use, makes each layer its own colcon workspace built on top of the ones before it. A
  layer that rarely changes is built once, and a problem in one layer does not force a rebuild
  of the ones under it. The format does not require that layout.
- A manifest can build on another one. A group with its own robot can start from a published
  manifest and add its own packages, without forking that manifest and without cloning the
  system first.
- The published manifest can point at the released repos while a machine fetches them from
  somewhere else: a developer's forks, or a private server for machines in the field. The
  published manifest is not edited for either.
- A development machine can hold more than one distro of the same system side by side. A
  system set up with a directory per distro can gain a distro later, without moving the
  first. A system set up without one holds one distro, or none; one that holds a distro can
  gain another later, by moving that distro into a directory of its own first, without
  cloning again.
- Some repos can be optional. For example, marking a private repo optional allows the same
  manifest to be used to set up a public version of a project.
- A manifest is a file, and it can live anywhere: in one of the system's repos, in a repo of
  its own, or on a local disk. A project does not have to adopt it to be described by one.
- The tools cover the whole path at a command line: resolve a manifest for a machine, fetch
  and update the repos, and build the layers in order. They can be run by hand, from an
  install script, in CI, or by a coding agent.

The tools are not meant to replace `vcs` or `colcon`; they are designed to call them. For ROS
2 projects, package dependencies stay with `rosdep`.

## Goals

The main goal is to manage a large project made up of multiple git repositories, which can be
grouped as layers to help manage build times.

Roles let different subsets of the repos be used on different target systems. For example,
roles can distinguish between deployments of the project on headless machines and on machines
with a GUI.

Groups are sets of repos that can be switched on and off together. A role is a choice of
groups, and a machine can switch on more of them on top of its role. Cross-platform projects
can use this, for example to include the drivers for a target hardware platform, a common
case in robotics.

Distros describe major versions of the project, typically targeting different versions of an
underlying framework it depends on.

It was built for ROS 2 systems, but nothing in it requires ROS. `vcs` and `colcon` both work
on other kinds of projects. `colcon` is needed only by the `build` command; the format and
the other tools do not depend on how a project is built.

## Commands

| Command | What it does |
|---|---|
| [`init`](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#setting-up-with-init) | Sets up a system directory from a manifest, a role and a distro, and clones the repos. |
| [`add-distro`](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#adding-a-distro) | Adds a distro the manifest lists to a system, and clones its repos. |
| [`show`](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#show) | Prints what a manifest gives a role and distro, writing nothing. |
| [`resolve`](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#resolve) | Writes the `.repos` files for a role and distro. |
| [`validate`](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#what-is-built) | Checks a manifest and resolves it for every role and distro it lists, writing nothing. |
| [`sync`](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#sync) | Clones the repos that are missing and updates the others; a clone a person has changed is left as it is and reported. |
| [`status`](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#status) | Shows what the system directory holds against what the manifest says, changing nothing. |
| [`build`](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#build) | Builds a distro's layers in order with `colcon`, each on top of the ones below it. |

A field machine can fetch every repo from one place, such as a private server, by setting
`fetch_from` in the system's `config.yaml`; the published manifest is not edited
([rules](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#where-repos-are-fetched-from)). A machine that fetches over https and pushes over
ssh needs only git's own `pushInsteadOf` setting
([how](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#fetching-over-https-and-pushing-over-ssh)).

A manifest in the tool's earlier format (repos under `repos:` by layer) is refused with a
message that names that format ([what is built](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#what-is-built)).

## Installing

Install the package from PyPI with pipx, or into a virtual environment:

```bash
pipx install repos-manifest
# or
python3 -m venv .venv
.venv/bin/pip install repos-manifest
```

The same lines with the `vcs` extra, which installs vcs2l beside the tool:

```bash
pipx install 'repos-manifest[vcs]'
.venv/bin/pip install 'repos-manifest[vcs]'
```

Work not yet released installs from the git repository's `main` branch:

```bash
pipx install 'repos-manifest[vcs] @ git+https://github.com/rolker/repos-manifest@main'
```

It needs Python 3.10 or later and PyYAML, its one required dependency. The commands that
clone or read repos need `git` 2.23 or later on `PATH`, and `build` needs `colcon`. `init`,
`sync` and `add-distro` also run `vcs`, from vcs2l or vcstool: one on `PATH` is used first,
otherwise the one the `vcs` extra installs. [docs/install.md](https://github.com/rolker/repos-manifest/blob/main/docs/install.md) covers
installs from a clone, adding `vcs` to an install that has none, and upgrading.

## Why another tool

- It writes `.repos` files, so `vcs import` can fetch what a manifest resolves to.
- One manifest holds the roles, distros, layers and optional repos that would otherwise take
  a `.repos` file per role and distro, kept in step by hand.
- A manifest can build on another with `base` and change or add entries, without forking it.
- None of the tools we looked at (west, Android's repo, kas, rosinstall_generator, vcspull)
  has per-distro versions, ordered layers and `.repos` output together.

The survey is in [docs/design.md](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#why-another-tool).

## Development

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[test]'
.venv/bin/pytest tests
```

The tests need `git`, and the `vcs` the test extra installs. The ones marked `colcon` build small CMake packages with the real
`colcon` and `cmake`, and are skipped when either is missing, unless
`REPOS_MANIFEST_REQUIRE_COLCON=1` is set, which makes that a failure. [tools/nightly.sh](https://github.com/rolker/repos-manifest/blob/main/tools/nightly.sh)
runs the suite unattended; its header gives its options and exit codes.

## License

Apache-2.0: see [LICENSE](https://github.com/rolker/repos-manifest/blob/main/LICENSE). Changes by version are in
[CHANGELOG.md](https://github.com/rolker/repos-manifest/blob/main/CHANGELOG.md).
