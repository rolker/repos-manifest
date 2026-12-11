# repos-manifest

[![PyPI](https://img.shields.io/pypi/v/repos-manifest)](https://pypi.org/project/repos-manifest/)
[![test](https://github.com/rolker/repos-manifest/actions/workflows/test.yml/badge.svg)](https://github.com/rolker/repos-manifest/actions/workflows/test.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](https://github.com/rolker/repos-manifest/blob/main/LICENSE)

repos-manifest describes a system made of many git repos in one manifest file, and sets up,
updates and builds that system on each machine for the machine's role and distro.

It is for projects, ROS 2 ones in particular, whose code is spread over many repos and runs on
different kinds of machines: robots, operator stations, development machines. It writes
`.repos` files for `vcs` and builds with `colcon`. Pre-1.0: the format and the commands may
change between versions. The
[format specification](https://github.com/rolker/repos-manifest/blob/main/docs/spec.md), the
[design](https://github.com/rolker/repos-manifest/blob/main/docs/design.md) and the
[roadmap](https://github.com/rolker/repos-manifest/blob/main/docs/roadmap.md) are in `docs/`.

## Quick start

A manifest for a small ROS 2 system, saved as `demo.manifest.yaml`: two layers, a `gui` group
that only the `developer` role switches on, and a branch per distro for `examples` and
`ros_tutorials`.

```yaml
format: 1
distros: [jazzy, rolling]
layers: [underlay, core]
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
    distros: {rolling: {version: rolling}}
  ros_tutorials:
    type: git
    url: https://github.com/ros/ros_tutorials.git
    version: jazzy
    layer: core
    groups: [gui]
    distros: {rolling: {version: rolling}}
groups: [gui]
roles:
  robot: []
  developer: [gui]
```

Prerequisites: ROS 2 Jazzy in `/opt/ros/jazzy`; `colcon`, from `ros-dev-tools` (the `[vcs]`
extra does not bring it); `rosdep`, with `sudo rosdep init` and `rosdep update` done once;
pipx, then `pipx ensurepath` and a new shell.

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

Later, to update, from a new shell in `demo` (`sync` can bring new dependencies):

```bash
source /opt/ros/jazzy/setup.bash
repos-manifest sync
rosdep install --from-paths underlay/src core/src --ignore-src -y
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
| [`status`](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#status) | Shows what the system directory holds against what the manifest says, writing nothing in the system directory. |
| [`build`](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#build) | Builds a distro's layers in order with `colcon`, each on top of the ones below it. |

A manifest, and each `base` it names, is read from a path on the local disk, an `http` or
`https` URL (at most 1 MiB, 60 seconds and 5 redirects, no user name or password in it), or a
file in a git repo. On a system whose `fetch_from` has `fallback: false` a URL is refused;
`fallback: true` is not built yet ([What is built](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#what-is-built)).

## Installing

```bash
pipx install 'repos-manifest[vcs]'
# or, into a virtual environment, where the command is .venv/bin/repos-manifest
python3 -m venv .venv
.venv/bin/pip install 'repos-manifest[vcs]'
```

The `vcs` extra installs vcs2l beside the tool; leave it out (`pipx install repos-manifest`) to
use a `vcs` already installed. It needs Python 3.10 or later, `git` 2.23 or later on `PATH` for
the commands that clone or read repos, and `colcon` for `build`. `init`, `sync` and `add-distro`
run `vcs` (vcs2l or vcstool): one in an absolute entry of `PATH` is used first, otherwise the
extra's. [docs/install.md](https://github.com/rolker/repos-manifest/blob/main/docs/install.md)
covers upgrading, installs from a clone or from `main`, and adding `vcs` to one that has none.

## Why another tool

None of the tools we looked at (west, Android's repo, kas, rosinstall_generator, vcspull) has
per-distro versions, ordered layers and `.repos` output together. The survey is in
[docs/design.md](https://github.com/rolker/repos-manifest/blob/main/docs/design.md#why-another-tool).

## Development

[docs/install.md](https://github.com/rolker/repos-manifest/blob/main/docs/install.md#running-the-tests) covers running the tests.

## License

Apache-2.0: see [LICENSE](https://github.com/rolker/repos-manifest/blob/main/LICENSE).
Changes by version are in [CHANGELOG.md](https://github.com/rolker/repos-manifest/blob/main/CHANGELOG.md).
