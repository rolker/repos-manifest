# Roadmap

Where repos-manifest is going, in the order we expect to do it. The format is in
[spec.md](spec.md) and the tools' design in [design.md](design.md).

## Direction

What must be true for the acceptance case, each line with a check that says whether it is true
today, where one exists yet. This section holds no status and no dates. Paths in the checks
are relative to the repository root.

**Acceptance case.** All the planned features are implemented.

Along the way, the tool is tried by hand on large, well-known projects (Nav2, ROS 2 itself and
Gazebo) as feedback on the design. These trials are not tests run in CI.

| Line | Check |
|---|---|
| The format is written down | `file-exists docs/spec.md` |
| The tool and its code carry the name repos-manifest | `file-exists src/repos_manifest/cli.py` |
| The resolver reads the format in the spec, and the prototype's reader and the features the design drops are removed | `gh-issue rolker/agent_workspace#569 closed` |
| `show` prints what a manifest comes to for a machine, with what is left out and why | `file-exists src/repos_manifest/show.py` |
| `init` and `sync` set up and update a system directory, and `sync` leaves local work alone | `file-exists src/repos_manifest/update.py` |
| `build` builds the layers in order and writes one setup file | `file-exists src/repos_manifest/build.py` |
| `status` shows what differs from the manifest | `file-exists src/repos_manifest/status.py` |
| A field machine fetches every repo from one prefix on a private server (`fetch_from` with fallback off) | `file-exists src/repos_manifest/fetch_from.py` |
| A manifest can be read from a private git server | `file-exists src/repos_manifest/fetch.py` |
| A system set up with a directory per distro holds more than one distro, and gains another later without moving the first | `file-exists src/repos_manifest/add_distro.py` |
| The tool lives in its own repo and can be installed as a package | `file-contains pyproject.toml name = "repos-manifest" ; gh-issue 17 closed` |
| The defects kept from the triage of deferred suggestions are fixed (#6) | `gh-issue 6 closed` |
| `base` and the manifest itself can be given as a path, a URL, or a file in a git repo, for every command that reads a manifest (#1) | `gh-issue 1 closed` |
| The manifest's own clone is read through `local_manifest`, `sync` rebases commits not on `origin`, and arguments after `--` to `init`, `sync` and `add-distro` reach `vcs import` (#7) | `gh-issue 7 closed` |
| `add-distro` takes `--manifest-ref`, and a distro reads the manifest at its own `manifest_version` (#29) | `gh-issue 29 closed` |
| A developer's machine fetches each repo from their fork where it exists, and from the published repo otherwise (`fetch_from` with fallback on), with the `upstream` remote (#3) | `gh-issue 3 closed` |
| `sync` adds the extra remotes a machine names to every clone (#27) | `gh-issue 27 closed` |
| `freeze` records exact commits as a manifest that `init` and `sync` accept (#28) | `gh-issue 28 closed` |
| A distro can be removed from a system with a directory per distro (#30) | `gh-issue 30 closed` |
| A lock against two runs, time limits on fetches, and a manifest named by a commit are designed and built (#2) | `gh-issue 2 closed` |
| A distro can leave packages out of the build, designed and built (#4) | `gh-issue 4 closed` |
| A manifest lint finds layer bleed and heavyweight dependencies, designed and built (#5) | `gh-issue 5 closed` |
| The tool is tried on Nav2, ROS 2 itself and Gazebo, and what that turns up is filed as issues (#26) | `gh-issue 26 closed` |

| Deferral | Revisit check |
|---|---|
| A `ros2 manifest` command as a thin wrapper around the same code | |
| A per-user settings file, so where to fetch from is set once for all systems | |
| A preferred branch for field work, used where it exists | |
| Running a distro the host OS does not support, in a container or otherwise | |
| Roles that name single repos or pick layers | |
| A distro's own settings beyond `manifest_version` (a different role or groups, or its own `local_manifest` path), revisited when a system needs one distro set up differently | |
