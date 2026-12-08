# Roadmap

Where repos-manifest is going, in the order we expect to do it. The format is in
[spec.md](spec.md) and the tools' design in [design.md](design.md).

## Direction

What must be true for the acceptance case, each line with a check that says whether it is true
today, where one exists yet. This section holds no status and no dates. Paths in the checks
are relative to the tool's own directory.

**Acceptance case.** All the planned features are implemented.

Along the way, the tool is tried on a large, well-known project such as Nav2, as feedback
on the design.

| Line | Check |
|---|---|
| The format is written down | `file-exists docs/spec.md` |
| The tool and its code carry the name repos-manifest | `file-exists src/repos_manifest/cli.py` |
| The prototype's reader and `docs/prototype.md` are removed | `gh-issue rolker/agent_workspace#569 closed` |
| The resolver reads the format in the spec: a superset of a `.repos` file, keys merged under `base`, layers appended, groups named on the repo | |
| The resolver no longer has the package dependency section, roles defined by starting packages, or the cache of parents kept between runs | |
| `base` and the manifest itself can be given as a path, a URL, or a file in a git repo | |
| `show` prints what a manifest comes to for a machine, with what is left out and why | `file-exists src/repos_manifest/show.py` |
| `init` and `sync` set up and update a system directory, and `sync` leaves local work alone | `file-exists src/repos_manifest/update.py` |
| `build` builds the layers in order and writes one setup file | `file-exists src/repos_manifest/build.py` |
| `status` shows what differs from the manifest | `file-exists src/repos_manifest/status.py` |
| A field machine fetches every repo from one prefix on a private server (`fetch_from` with fallback off) | `file-exists src/repos_manifest/fetch_from.py` |
| A developer's machine fetches each repo from their fork where it exists, and from the published repo otherwise (`fetch_from` with fallback on) | |
| A manifest can be read from a private git server | `file-exists src/repos_manifest/fetch.py` |
| `sync` adds the extra remotes a machine names to every clone | |
| A system set up with a directory per distro holds more than one distro, and gains another later without moving the first | `file-exists src/repos_manifest/add_distro.py` |
| Project11 is described by a manifest in one of its repos and set up from it | |
| A short set of instructions gets someone project11 running in the simulator, including installing the tool | |
| Project11's CI fetches and builds with the tools | |
| The tool is tried on a large, well-known project (Nav2 or similar), and what that turns up is filed as issues (#26) | `gh-issue 26 closed` |
| `freeze` records exact commits as a manifest that `init` and `sync` accept | |
| The tool lives in its own repo and can be installed as a package | `file-contains pyproject.toml name = "repos-manifest" ; gh-issue 17 closed` |

| Deferral | Revisit check |
|---|---|
| A `ros2 manifest` command as a thin wrapper around the same code | |
| A per-user settings file, so where to fetch from is set once for all systems | |
| A preferred branch for field work, used where it exists | |
| Running a distro the host OS does not support, in a container or otherwise | |
| Roles that name single repos or pick layers | |
