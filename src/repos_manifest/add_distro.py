# SPDX-License-Identifier: Apache-2.0
"""`add-distro`: add a distro to a system, then sync that distro. A flat system that records one
distro is first moved into a directory for that distro, without cloning again.

Every refusal is checked before anything is changed, in the order of the design's table, and
the new distro is resolved and the text of its resolved files built then too, so a manifest
that lacks the system's role or a group for it is refused with nothing changed. The distro is
then recorded in `config.yaml`, replaced whole under the config lock, and its directory made; a
`config.yaml` that changed while this run waited is refused there, with nothing changed. From
there on, `sync --distro <name>` finishes what this began.

The move of a flat system ("On a flat system" in the design): every refusal of the move is
checked before the question too. After it, under the distro's lock, the checks are made again,
`moving.yaml` is written, and then, in this order, the build record and a `setup.bash` this
tool wrote are removed, the distro's entries are renamed into `<system>/<distro>/`, its
resolved files into `resolved/<distro>/`, the `build/`, `install/` and `log/` of each moved
layer are removed at their new place, `config.yaml` is replaced, `setup.bash` is created and
`moving.yaml` removed. A run stopped on the way is finished by `add-distro` of the same name,
from `moving.yaml` alone, before the manifest is read; every other command refuses meanwhile.
"""

from __future__ import annotations

import fcntl
import os
import re
import shlex
import stat
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import FrozenSet, List, Optional, Tuple, Union

import yaml

from .base import BaseEntry, Place, walk_bases
from .fetch import Clones
from .fetch_from import FetchFromError
from .gitenv import Env
from .init import ask, summary
from .location import GitLocation, Location, UrlLocation
from .location import label as location_label
from .manifest import NAME, NAME_RULE, RESERVED_LAYERS, UNNAMED_LAYER
from .masking import mask_url
from .output import LAYERS_FILE, signals_held
from .show import shown_path
from .signals import Stopped, signal_name, signals_end_the_run, stop_exit
from .sync import (
    closing,
    create_setup,
    fetch_from_named,
    plan_distros,
    recorded_manifest,
    require_tools,
    resolve_for,
    sync_distros,
)
from .system import (
    CONFIG_FILE,
    LAYOUT_DISTRO_DIRS,
    LAYOUT_FLAT,
    MOVING_FILE,
    RESOLVED_DIR,
    SETUP_FILE,
    SETUP_MARKER,
    SYSTEM_DIR,
    Config,
    Refusal,
    _check_keys,
    build_lock_file,
    built_file,
    config_text,
    current_directory,
    fetch_from_place,
    find_system,
    hold_build_lock,
    hold_config_lock,
    read_config,
    read_recorded_manifest,
    read_state,
    replace_file,
    reporting_oserror,
    resolved_parts,
    warn,
)
from .update import Git, work_trees_why
from .yamlload import ManifestError

# What the move removes of each moved layer, at its new place: colcon's output, which holds
# absolute paths of the old place (owner, 2026-12-01: "Remove them (Recommended)").
OUTPUT_DIRS = ("build", "install", "log")

REMOVES = (
    "Removes build/, install/ and log/ of every layer, the build record and setup.bash: the next"
    " build of {distro} is a full build of every layer."
)


def finish(name: str) -> str:
    """The next step once the distro is recorded: its own sync, not every distro's. `name` has
    passed the name rule, so it needs no quoting for a shell."""
    return f"run `repos-manifest sync --distro {name}` to finish"


def move_stopped(adding: str) -> str:
    """The words for a move begun and not finished: the command that finishes it."""
    return (
        "a move of this system into a directory per distro was stopped; run"
        f" `repos-manifest add-distro {adding}` to finish it"
    )


def check_system(system: Path, config: Config, name: str) -> None:
    """The design's first rows of `add-distro`, in its order, on `config` as read. On a flat
    system `<name>` is checked against the tree as it will be after the move (`plan_move`)."""
    recorded = config.distros or []
    if not NAME.fullmatch(name):
        raise Refusal(f"{name!r} is not a distro name; a name is {NAME_RULE}", "Use another name")
    for other in recorded:
        if other != name and other.casefold() == name.casefold():
            raise Refusal(
                f"{name!r} differs only in case from the recorded distro {other!r}, and each"
                " distro is a directory",
                "Use another name",
            )
    if config.layout == LAYOUT_FLAT and not recorded:
        raise Refusal(
            f"the system in {system} is flat and records no distro: its manifest had no"
            " `distros:` when it was set up",
            "To hold distros, set up a new directory with `init --distro-dirs`",
        )
    if name in recorded:
        raise Refusal(
            f"distro {name} is already recorded in this system",
            f"Run `repos-manifest sync --distro {name}` to bring it in line with its manifest",
        )
    if config.layout != LAYOUT_FLAT and os.path.lexists(system / name):
        raise Refusal(
            f"{system / name}: exists, and add-distro would create it",
            "Move it out of the way",
        )


# --- The move of a flat system: what moves, and the checks -----------------------------------


@dataclass
class Move:
    """What `moving.yaml` records: the distro moved, the distro being added, the entries of the
    system directory that move into `<system>/<distro>/`, in order, and the text `config.yaml`
    is replaced with. The other fields are only shown before the question."""

    distro: str
    adding: str
    move: List[str]
    config_text: str
    config: Optional[Config] = None
    manifest_change: Optional[Tuple[str, str]] = None
    foreign_setup: bool = False
    notes: List[str] = field(default_factory=list)

    def recorded(self) -> Tuple[str, str, List[str], str]:
        return (self.distro, self.adding, list(self.move), self.config_text)


def moving_file(system: Path) -> Path:
    return system / SYSTEM_DIR / MOVING_FILE


def marker_text(move: Move) -> str:
    data = {
        "distro": move.distro,
        "adding": move.adding,
        "move": list(move.move),
        "config": move.config_text,
    }
    return yaml.safe_dump(data, default_flow_style=False, sort_keys=False, width=4096)


def read_marker(system: Path) -> Optional[Move]:
    """`moving.yaml`, read and checked whole, or None when there is none. Every name in it
    passes the name rule, so each path built from it is one entry below a directory the move
    made, never a path of more parts."""
    path = moving_file(system)
    if not os.path.lexists(path):
        return None

    def bad(why: str) -> ManifestError:
        return ManifestError(
            f"{path}: {why}; it records a move of this system into a directory per distro that"
            " was stopped, and add-distro finishes the move from it; repair it"
        )

    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise bad(f"cannot be read ({exc.strerror or type(exc).__name__})") from None
    except (yaml.YAMLError, UnicodeDecodeError):
        raise bad("does not read as YAML") from None
    _check_keys(data, "", ("distro", "adding", "move", "config"), (), bad)
    for key in ("distro", "adding"):
        if not isinstance(data[key], str) or not NAME.fullmatch(data[key]):
            raise bad(f"`{key}` is not a distro name")
    entries = data["move"]
    if not isinstance(entries, list) or not all(
        isinstance(each, str) and NAME.fullmatch(each) for each in entries
    ):
        raise bad("`move` is not a list of names")
    if not isinstance(data["config"], str):
        raise bad("`config` is not the text of a config.yaml")
    return Move(data["distro"], data["adding"], list(entries), data["config"])


def recorded_layers(system: Path, distro: str, moved: bool = False) -> List[str]:
    """The named layers the flat system records for its distro: those of its resolved files'
    `layers.txt` and those of its repos' records in `state.yaml`, in that order. With `moved`,
    `layers.txt` is also read from `resolved/<distro>/`, where a stopped move may have put it."""
    found: List[str] = []
    layouts = (LAYOUT_FLAT, LAYOUT_DISTRO_DIRS) if moved else (LAYOUT_FLAT,)
    text = ""
    for layout in layouts:
        order = system.joinpath(*resolved_parts(layout, distro), LAYERS_FILE)
        try:
            text += order.read_text(encoding="utf-8") + "\n"
        except FileNotFoundError:
            pass
    for line in text.splitlines():
        if line.strip() and not line.startswith("#"):
            found.append(line.strip())
    for record in read_state(system, distro).repos.values():
        found.append(record.layer)
        if record.moving is not None:
            found.extend(record.moving)
    return [
        layer
        for layer in dict.fromkeys(found)
        if layer != UNNAMED_LAYER and NAME.fullmatch(layer) and layer not in RESERVED_LAYERS
    ]


def _device(path: Path) -> int:
    """The filesystem `path` itself is on (not what a link leads to)."""
    return os.lstat(path).st_dev


MOUNTINFO = "/proc/self/mountinfo"


def mount_points(text: Optional[bytes] = None) -> Optional[FrozenSet[str]]:
    """The mount points of this process: field 5 of each line of `/proc/self/mountinfo` (or of
    `text`), its octal escapes such as `\\040` decoded; None when that file cannot be read (not
    Linux). The kernel writes each as a path without links, so it is compared with a real path."""
    if text is None:
        try:
            with open(MOUNTINFO, "rb") as found:
                text = found.read()
        except OSError:
            return None
    points = set()
    for line in text.split(b"\n"):
        fields = line.split(b" ")
        if len(fields) > 4:
            point = re.sub(rb"\\([0-7]{3})", lambda m: bytes([int(m.group(1), 8)]), fields[4])
            points.add(os.path.normpath(os.fsdecode(point)))
    return frozenset(points)


def _is_mount(path: Path, mounts: Optional[FrozenSet[str]]) -> bool:
    """`path` is a mount point: by `mounts` (real paths), or by `os.path.ismount` when there are
    none, which does not see a bind mount of a directory of the same filesystem."""
    if mounts is None:
        return os.path.ismount(path)
    return os.path.realpath(path) in mounts


def _mounts_below(path: Path, mounts: Optional[FrozenSet[str]]) -> List[str]:
    """Every one of `mounts` strictly below the real path of `path`, sorted."""
    if mounts is None:
        return []
    top = os.path.realpath(path).rstrip(os.sep) + os.sep
    return sorted(point for point in mounts if point.startswith(top))


def _within(path: str, roots: List[Path]) -> bool:
    """`path`, as written (normalised) or with its links resolved, is one of `roots` or below
    one, each root taken as written and with its links resolved."""
    candidates = {os.path.normpath(path), os.path.realpath(path)}
    for root in roots:
        for top in {os.path.normpath(str(root)), os.path.realpath(root)}:
            for each in candidates:
                if each == top or each.startswith(top.rstrip(os.sep) + os.sep):
                    return True
    return False


def _lexically_within(path: str, roots: List[Path]) -> bool:
    lexical = os.path.normpath(path)
    for root in roots:
        top = os.path.normpath(str(root))
        if lexical == top or lexical.startswith(top + os.sep):
            return True
    return False


def _really_within(path: str, roots: List[Path]) -> bool:
    real = os.path.realpath(path)
    for root in roots:
        top = os.path.realpath(root)
        if real == top or real.startswith(top + os.sep):
            return True
    return False


def local_path(url: str) -> Optional[str]:
    """The path on the local disk a url names: an absolute path as it is, or the path of a
    `file://` url; None for any other url."""
    if url.startswith("/"):
        return url
    if url[:7].lower() == "file://":
        rest = url[7:]
        slash = rest.find("/")
        return rest[slash:] if slash >= 0 else None
    return None


def _path_problem(value: str, base: Path, moving: List[Path]) -> Optional[str]:
    """Why a path a repo records (`value`, relative to `base` when relative) would name another
    place after the move: an absolute path inside a directory that moves, or a relative one
    from inside the directories that move to a place outside them."""
    if os.path.isabs(value):
        if _within(value, moving):
            return "is an absolute path inside a directory that moves"
        return None
    if _within(str(base), moving) and not _within(os.path.join(str(base), value), moving):
        return "is a relative path that leads out of the directories that move"
    return None


def repo_problems(top: Path, moving: List[Path], env: Env) -> List[str]:
    """What stops the repo at `top` (it holds `.git`) from being moved by a rename: linked work
    trees, being a linked work tree itself, and paths in its git files or remotes that the move
    would make name another place. Its work tree, index, branches and commits move with it
    unchanged, so changed files and commits not on origin do not stop it."""
    git = Git(top, env, None)
    found: List[str] = []
    dotgit = top / ".git"
    try:
        info = os.lstat(dotgit)
    except OSError as exc:
        return [f"{top}: its .git cannot be read ({exc.strerror or type(exc).__name__})"]
    if stat.S_ISREG(info.st_mode):
        try:
            text = dotgit.read_text(encoding="utf-8", errors="surrogateescape")
        except OSError:
            text = ""
        if text.startswith("gitdir:"):
            value = text[len("gitdir:") :].strip()
            problem = _path_problem(value, top, moving)
            if problem is not None:
                found.append(f"its .git file names {value}, which {problem}")
    git_dir = git.out("rev-parse", "--git-dir")
    common = git.out("rev-parse", "--git-common-dir")
    if git_dir is None or common is None:
        return [f"{top}: git cannot read the repo here, so it cannot be checked"]
    real_git_dir = os.path.realpath(top / git_dir)
    if real_git_dir != os.path.realpath(top / common):
        found.append(
            f"is a linked work tree of the repo whose git directory is"
            f" {os.path.realpath(top / common)}"
        )
    status, printed = _core_worktree(git)
    if status == 0 and printed.strip():
        value = printed.strip()
        problem = _path_problem(value, Path(real_git_dir), moving)
        if problem is not None:
            found.append(f"its core.worktree {value} {problem}")
    trees, why = work_trees_why(git)
    if trees is None:
        found.append(f"git cannot list its work trees ({why})")
    elif len(trees) > 1:
        found.append(
            "has linked work trees, which would lose their repo: "
            + ", ".join(tree.path for tree in trees[1:])
        )
    status, printed, _ = git.run(
        "config", "--local", "--get-regexp", r"^remote\..*\.(url|pushurl)$"
    )
    if status not in (0, 1):
        found.append("git cannot read its remotes' urls")
    for line in printed.splitlines() if status == 0 else []:
        key, _, url = line.partition(" ")
        path = local_path(url)
        if path is None and url.startswith("."):
            path = url
        if path is None:
            continue
        problem = _path_problem(path, top, moving)
        if problem is not None:
            found.append(f"its {key} {mask_url(url)} {problem}")
    return [f"{top}: {each}" for each in found]


def git_problems(system: Path, entries: List[str], env: Env) -> List[str]:
    """`repo_problems` for every `.git` below each entry that moves, a directory or a file,
    the repos the manifest names and any other, nested ones included; no link is followed.
    The `build/`, `install/` and `log/` the move removes are not walked for this: the unnamed
    layer's at the top, and those directly in a named layer's directory. One deeper, inside a
    repo, moves and is walked. A repo in one the move removes is checked only for work trees
    outside it (`output_repo_problems`)."""
    moving = [system / entry for entry in entries]
    problems: List[str] = []
    for name, entry in zip(entries, moving):
        if name in OUTPUT_DIRS or os.path.islink(entry) or not entry.is_dir():
            continue
        errors: List[OSError] = []
        for top, dirs, files in os.walk(entry, onerror=errors.append):
            if ".git" in dirs or ".git" in files:
                problems.extend(repo_problems(Path(top), moving, env))
            if ".git" in dirs:
                dirs.remove(".git")
            if top == str(entry) and name not in RESERVED_LAYERS:
                dirs[:] = [each for each in dirs if each not in OUTPUT_DIRS]
        for exc in errors:
            problems.append(
                f"{exc.filename}: cannot be read ({exc.strerror or type(exc).__name__}), so a"
                " repo below it cannot be checked"
            )
    problems.extend(output_repo_problems(system, entries, env))
    return problems


def removed_outputs(system: Path, entries: List[str]) -> List[Path]:
    """The `build/`, `install/` and `log/` the move removes that are directories, not links:
    the unnamed layer's among `entries`, and those directly in each named layer's directory
    that is not a link. A link is refused by the move's other checks."""
    found: List[Path] = []
    for entry in entries:
        path = system / entry
        if entry in OUTPUT_DIRS:
            found.append(path)
        elif entry not in RESERVED_LAYERS and not os.path.islink(path):
            found.extend(path / output for output in OUTPUT_DIRS)
    return [each for each in found if os.path.isdir(each) and not os.path.islink(each)]


def output_repo_problems(system: Path, entries: List[str], env: Env) -> List[str]:
    """Every repo stored in a `build/`, `install/` or `log/` the move removes (its common git
    directory there: a `.git` directory, a bare repo, or a git directory of another name) that
    has a work tree outside every one the move removes: the repo goes with the directory, and the
    work tree, wherever it is (below a layer that moves too), loses it. The work trees are the
    linked ones git lists and the one `core.worktree` names. A linked work tree outside them
    refuses the move whether its directory is there or not: one not there may be on a device not
    mounted now, and only `git worktree prune` (which keeps a locked one) says it is gone; one
    that cannot be told to be there (a directory on its way cannot be searched) refuses it too.
    The `core.worktree` one whose directory is gone loses nothing. A `.git` file there of a
    repo stored elsewhere (a linked work tree, a submodule), or whose `gitdir:` names nothing,
    leaves that repo where it is and is not checked; nor is a `.git` that is a link. A git
    directory made with `--separate-git-dir` is found as a bare-looking directory and its linked
    work trees are checked; only the checkout its own `.git` file names is not, since git
    records that checkout nowhere else. The walk follows no link, does
    not go into a git directory, and stops where `output_device_problems` refuses: at a mount
    point and at another filesystem; a directory it cannot read is reported there too."""
    removed_dirs = removed_outputs(system, entries)
    device = _device(system)
    mounts = mount_points()

    def walked(path: Path) -> bool:
        try:
            return _device(path) == device and not _is_mount(path, mounts)
        except OSError:
            return False

    problems: List[str] = []
    seen = set()
    for removed in removed_dirs:
        if not walked(removed):
            continue
        for top, dirs, files in os.walk(removed):
            here = Path(top)
            dot_git = here / ".git"
            has_dot_git = ".git" in dirs or ".git" in files
            dirs[:] = [name for name in dirs if name != ".git" and walked(here / name)]
            git = Git(here, env, None)
            if has_dot_git and not os.path.islink(dot_git):
                if not dot_git.is_dir() and not _git_file_within(dot_git, removed_dirs):
                    continue
                if dot_git.is_dir() and os.path.lexists(dot_git / "HEAD"):
                    # A `HEAD` git would wait on reading (a FIFO): not a repo git can open.
                    if not _head_readable(dot_git / "HEAD"):
                        continue
            elif _looks_bare(here):
                bare = git.out("rev-parse", "--is-bare-repository")
                if bare == "false":
                    named = git.out("rev-parse", "--absolute-git-dir")
                    if named is None or os.path.realpath(named) != os.path.realpath(here):
                        continue
                dirs[:] = []
                if bare is None:
                    problems.append(
                        f"{top}: git cannot open it to tell whether it is a bare repo"
                        " (`git rev-parse --is-bare-repository` fails), so its work trees"
                        f" cannot be checked, and the move removes it with {removed}"
                    )
                    continue
            else:
                continue
            common = git.out("rev-parse", "--git-common-dir")
            if common is None:
                problems.append(
                    f"{top}: git cannot find its common git directory"
                    " (`git rev-parse --git-common-dir` fails), so its work trees cannot be"
                    f" checked, and the move removes it with {removed}"
                )
                continue
            common_dir = os.path.realpath(here / common)
            if not _really_within(common_dir, removed_dirs) or common_dir in seen:
                continue
            seen.add(common_dir)
            problems.extend(_outside_work_trees(git, env, common_dir, removed_dirs))
    return problems


def _git_file_within(dot_git: Path, removed_dirs: List[Path]) -> bool:
    """The `.git` file `dot_git` names, by its `gitdir:` line, a git directory that is there
    and inside a directory the move removes. One that names nothing, or a place elsewhere,
    leaves its repo where it is, as does a `.git` that is not a regular file (a FIFO, which
    reading would wait on); one naming a directory whose `HEAD` git would wait on reading is not
    a repo git can open."""
    try:
        if not stat.S_ISREG(os.lstat(dot_git).st_mode):
            return False
        text = dot_git.read_text(encoding="utf-8", errors="surrogateescape")
    except OSError:
        return False
    first = text.splitlines()[0] if text else ""
    if not first.startswith("gitdir: "):
        return False
    target = os.path.join(dot_git.parent, first[len("gitdir: ") :])
    if not os.path.isdir(target) or not _really_within(target, removed_dirs):
        return False
    head = os.path.join(target, "HEAD")
    return not os.path.lexists(head) or _head_readable(Path(head))


def _outside_work_trees(git: Git, env: Env, common_dir: str, removed_dirs: List[Path]) -> List[str]:
    """The work trees of the repo stored at `common_dir`, inside `removed_dirs`, that are
    outside all of them: the one `core.worktree` names (in `config.worktree` too), when its
    directory is there, and every linked one, whether its directory is there or not (one not
    there may be on a device not mounted now). The repo is named by its work tree's directory
    for a `.git`, by itself otherwise."""
    repo = os.path.dirname(common_dir) if os.path.basename(common_dir) == ".git" else common_dir
    holder = next(each for each in removed_dirs if _really_within(common_dir, [each]))
    trees, why = work_trees_why(git)
    if trees is None:
        return [
            f"{repo}: git cannot list its work trees ({why}), and the move removes it with"
            f" {holder}"
        ]
    found: List[str] = []
    # Asked in the common directory, so `--worktree` reads the main work tree's settings even
    # when the walk came to the repo through a linked work tree.
    status, printed = _core_worktree(Git(Path(common_dir), env, None))
    # Only git's closing newline is taken off: blanks at either end may be the path's own.
    value = printed[:-1] if printed.endswith("\n") else printed
    if status == 0 and value:
        main = os.path.join(common_dir, value)
        # One whose directory is gone has nothing to lose: git records no other trace of it.
        missing = _missing(main)
        if missing is None:
            found.append(_unchecked(repo, os.path.normpath(main), holder))
        elif not missing and not _really_within(main, removed_dirs):
            found.append(
                f"{repo}: is below {holder}, which the move removes, and has a work tree"
                f" {os.path.normpath(main)} outside it (its core.worktree), which would lose its"
                f" repo; move the repo out of {holder}"
            )
    elif status != 1:
        found.append(
            f"{repo}: git cannot read its core.worktree, and the move removes it with {holder}"
        )
    # The first is the main work tree, which git lists at the common directory's place.
    for tree in trees[1:]:
        missing = _missing(tree.path)
        if missing is None:
            found.append(_unchecked(repo, tree.path, holder))
        elif _really_within(tree.path, removed_dirs):
            continue
        elif missing:
            # Whether it is gone for good or on a device not mounted now cannot be told: prune
            # drops the record of one that is gone, and keeps a locked one's.
            found.append(
                f"{repo}: is below {holder}, which the move removes, and has a linked work tree"
                f" {tree.path} that is not there now, which would lose its repo if it comes back;"
                f" run `git worktree prune` if it is gone for good (a locked one is kept until"
                f" `git worktree unlock`), bring it back (mount it) and remove it"
                f" (`git worktree remove`) if it is not, or move the repo out of {holder}"
            )
        else:
            found.append(
                f"{repo}: is below {holder}, which the move removes, and has a linked work tree"
                f" {tree.path} outside it, which would lose its repo; remove the work tree"
                f" (`git worktree remove`) or move the repo out of {holder}"
            )
    return found


def _core_worktree(git: Git) -> Tuple[int, str]:
    """The exit status and output of reading the repo's own `core.worktree`. With
    `extensions.worktreeConfig` the main work tree's own settings are in `config.worktree`,
    which `config --local` does not read and which wins over `config`; `--worktree` reads it,
    and is asked only then, since without the extension git refuses it in a repo with linked
    work trees."""
    status, printed, _ = git.run("config", "--local", "--get", "core.worktree")
    if status not in (0, 1):
        return status, printed
    extension = git.out("config", "--local", "--type=bool", "--get", "extensions.worktreeConfig")
    if extension == "true":
        own_status, own_printed, _ = git.run("config", "--worktree", "--get", "core.worktree")
        if own_status != 1:
            return own_status, own_printed
    return status, printed


def _missing(path: str) -> Optional[bool]:
    """True when nothing is at `path` (it, or a directory on the way, is not there), False when
    something is, None when that cannot be told (a directory on the way cannot be searched)."""
    try:
        os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return True
    except OSError:
        return None
    return False


def _unchecked(repo: str, tree: str, holder: Path) -> str:
    return (
        f"{repo}: cannot tell whether its work tree {tree} is there, and the move removes the"
        f" repo with {holder}; give yourself search permission on the directories on its way"
    )


def _looks_bare(path: Path) -> bool:
    """`path` has what a bare repo has: a `HEAD` git can read without waiting and `objects/`
    and `refs/` directories. `HEAD` may be a link (a legacy symref), and `objects/` and `refs/`
    links to directories (kept elsewhere): the repo is still here and goes with the directory.
    Git is asked before it is taken as one."""
    return (
        _head_readable(path / "HEAD")
        and os.path.isdir(path / "objects")
        and os.path.isdir(path / "refs")
    )


def _head_readable(head: Path) -> bool:
    """`head` is a `HEAD` git reads without waiting: a regular file, a link naming a ref
    (`refs/...`, which git reads as a symref without opening it), or a link to a regular file.
    A FIFO, or a link to one, would hold git until a writer came."""
    try:
        mode = os.lstat(head).st_mode
        if stat.S_ISREG(mode):
            return True
        if not stat.S_ISLNK(mode):
            return False
        if os.readlink(head).startswith("refs/"):
            return True
        return stat.S_ISREG(os.stat(head).st_mode)
    except OSError:
        return False


def _map_path(path: str, system: Path, distro: str, moving: List[Path]):
    """Where the local path `path` (absolute) is after the move: (the new path, None) when it
    is inside a directory that moves, (None, None) when it is not, or (None, why) when it
    cannot be mapped: it reaches a moved place through a link from outside, leaves one through
    a link inside, goes through a link below the system directory on its way, or is below a
    `build/`, `install/` or `log/` the move removes."""
    lexical = _lexically_within(path, moving)
    real = _really_within(path, moving)
    if lexical and real:
        relative = os.path.relpath(os.path.normpath(path), os.path.normpath(str(system)))
        if os.path.realpath(path) != os.path.join(os.path.realpath(system), relative):
            return (
                None,
                "is reached through a link, and the move does not map a path through a link",
            )
        parts = relative.split(os.sep)
        if parts[0] in OUTPUT_DIRS or (
            parts[0] not in RESERVED_LAYERS and len(parts) > 1 and parts[1] in OUTPUT_DIRS
        ):
            removed = os.sep.join(parts[: 1 if parts[0] in OUTPUT_DIRS else 2])
            return None, f"is below {system / removed}, which the move removes"
        return os.path.join(os.path.normpath(str(system)), distro, relative), None
    if real:
        return None, (
            f"is {os.path.realpath(path)} inside a directory that moves, reached through a link"
            " from outside it"
        )
    if lexical:
        return None, "is inside a directory that moves and leads out of it through a link"
    return None, None


def _removed_output(path: str, system: Path, moving: List[Path]) -> Optional[Path]:
    """The `build/`, `install/` or `log/` the move removes that `path` is or is below, as
    written or with its links resolved; None when there is none."""
    entries = {each.name for each in moving}
    for candidate, top in (
        (os.path.normpath(path), os.path.normpath(str(system))),
        (os.path.realpath(path), os.path.realpath(system)),
    ):
        if not candidate.startswith(top + os.sep):
            continue
        parts = os.path.relpath(candidate, top).split(os.sep)
        if parts[0] not in entries:
            continue
        if parts[0] in OUTPUT_DIRS:
            return system / parts[0]
        if parts[0] not in RESERVED_LAYERS and len(parts) > 1 and parts[1] in OUTPUT_DIRS:
            return system / parts[0] / parts[1]
    return None


def base_problems(
    start: Union[str, GitLocation, UrlLocation],
    system: Path,
    moving: List[Path],
    env: Optional[Env] = None,
    place: Optional[Place] = None,
    clones: Optional[Clones] = None,
) -> List[str]:
    """Every `base` the manifest at `start` (a real path, a git location already where it is
    read from, or a URL) builds on, directly or through other manifests, that would name another
    file after the move: an absolute path, or a git repo's local url, inside a directory that
    moves (a `build/`, `install/` or `log/` the move removes among them), a relative path
    between a directory that moves and one that does not, or a relative or absolute path below
    such a `build/`, `install/` or `log/`. A relative `base` is taken from the directory of the
    manifest naming it, after links. The chain is followed as the read follows it
    (`base.walk_bases`): through paths on the disk and through the manifests in each git repo,
    each repo cloned, so a repo on the disk named in a repo elsewhere is checked too. A repo in
    the git form is judged by the url it is read from: with `fetch_from` (`place`), the repo of
    the same name at the prefix, not the published url. A repo inside a directory that moves is
    not read further. A URL names nothing on the disk, so it is followed and adds no problem
    itself (one `fetch_from` refuses is not fetched). `clones` are the run's, shared with its
    manifest read, so each repo is cloned once and each URL fetched once for the run."""
    problems: List[str] = []

    def check(entry: BaseEntry) -> bool:
        real, where, written = entry.label, entry.where, entry.written
        if isinstance(written, UrlLocation):
            return True  # nothing under it can move; the manifests it names are checked
        if entry.read_from is not None:
            # A file in a git repo: only a repo on the disk can move under it.
            url = entry.read_from.url
            path = local_path(url)
            if path is not None and _within(path, moving):
                problems.append(
                    f"{real}: {where}: the repo {mask_url(url)} is inside a directory that"
                    " moves, so it would name nothing after the move"
                )
                return False
            return True
        directory = entry.directory
        if directory is None:
            return True  # a file in the same git repo: nothing on the disk
        removed = _removed_output(os.path.join(directory, written), system, moving)
        if removed is not None:
            problems.append(
                f"{real}: {where}: {written} is below {removed}, which the move removes"
            )
        elif os.path.isabs(written):
            if _within(written, moving):
                problems.append(
                    f"{real}: {where}: {written} is an absolute path inside a directory"
                    " that moves, so it would name nothing after the move"
                )
        elif _within(directory, moving) != _within(os.path.join(directory, written), moving):
            problems.append(
                f"{real}: {where}: {written} is a relative path between a directory that"
                " moves and one that does not, so it would name another file after the move"
            )
        return True

    walk_bases(start, check, env, place, clones)
    return problems


def recorded_paths(
    system: Path,
    config: Config,
    distro: str,
    moving: List[Path],
    env: Optional[Env] = None,
    clones: Optional[Clones] = None,
) -> Tuple[Location, List[str]]:
    """The manifest's location after the move, and the paths recorded for the system that the
    move cannot map: a local manifest (a path, or a git location's local url) inside a
    directory that moves is mapped to its new place, absolute staying absolute; a `base` the
    manifest builds on, a local `fetch_from.prefix` or a repo's local url in the resolved files
    inside a directory that moves, or a manifest reached through a link, is a problem. The
    `base` checks (`base_problems`) follow the chain from the manifest, read as the system reads
    it (with `fetch_from`, from the prefix), whether it is recorded as a path or in the git form;
    `env` is the run's git environment for the clones, `clones` the run's clones."""
    problems: List[str] = []
    named = system / SYSTEM_DIR / CONFIG_FILE
    location: Location = config.manifest
    place: Optional[Place] = None
    if config.fetch_from is not None:
        place = fetch_from_place(
            config.fetch_from.prefix, f"`fetch_from` in {named}", config.fetch_from.fallback
        )
    if isinstance(location, GitLocation):
        problem = None
        path = local_path(location.url)
        if path is not None:
            mapped, problem = _map_path(path, system, distro, moving)
            if problem is not None:
                problems.append(f"{named}: the manifest's repo {mask_url(location.url)} {problem}")
            elif mapped is not None:
                location = replace(location, url=location.url[: -len(path)] + mapped)
        if problem is None:
            try:
                read_from = config.manifest
                if place is not None:
                    read_from = place(read_from, "the manifest's repo")
            except ManifestError:
                pass  # the manifest read reports it
            else:
                problems.extend(base_problems(read_from, system, moving, env, place, clones))
    elif isinstance(location, UrlLocation):
        # Nothing on the disk to map; its chain is checked, unless `fetch_from` refuses the URL
        # (then it is not fetched, and the manifest read reports it).
        try:
            read_from = location if place is None else place(location, "the manifest")
        except ManifestError:
            pass
        else:
            problems.extend(base_problems(read_from, system, moving, env, place, clones))
    else:
        given = location
        absolute = given if os.path.isabs(given) else os.path.join(str(system), given)
        mapped, problem = _map_path(absolute, system, distro, moving)
        if problem is not None:
            problems.append(f"{named}: the manifest {given} {problem}")
        elif mapped is not None:
            location = mapped if os.path.isabs(given) else os.path.relpath(mapped, str(system))
        if problem is None:
            real = os.path.realpath(absolute)
            problems.extend(base_problems(real, system, moving, env, place, clones))
    if config.fetch_from is not None:
        path = local_path(config.fetch_from.prefix)
        if path is not None and _within(path, moving):
            problems.append(
                f"{named}: `fetch_from.prefix` {mask_url(config.fetch_from.prefix)} is inside a"
                " directory that moves, and the clones' remotes name it"
            )
    resolved = system.joinpath(*resolved_parts(LAYOUT_FLAT, distro))
    try:
        files = sorted(each for each in os.listdir(resolved) if each.endswith(".repos"))
    except OSError:
        files = []
    for each in files:
        try:
            data = yaml.safe_load((resolved / each).read_text(encoding="utf-8"))
            entries = data["repositories"].items()
        except (OSError, yaml.YAMLError, UnicodeDecodeError, KeyError, TypeError, AttributeError):
            continue
        for key, entry in entries:
            url = entry.get("url") if isinstance(entry, dict) else None
            path = local_path(url) if isinstance(url, str) else None
            if path is not None and _within(path, moving):
                problems.append(
                    f"{resolved / each}: repo {key}: its url {mask_url(url)} is inside a"
                    " directory that moves"
                )
    return location, problems


def lock_problem(system: Path, distro: str) -> Optional[str]:
    """The refusal of `hold_build_lock` when the distro's lock is held now, or None. A free lock
    is taken and let go at once, through a descriptor opened only to read, and nothing is
    written. A held one is refused by `hold_build_lock` itself, which opens the lock file to
    write: if the lock is let go just before, it takes it and writes its holder (`add-distro`
    and this process) into the file, then lets it go."""
    path = build_lock_file(system, distro)
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except FileNotFoundError:
        return None
    except OSError as exc:
        return f"{path}: cannot be opened: {exc.strerror or type(exc).__name__}"
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return None
    except BlockingIOError:
        pass
    finally:
        os.close(fd)
    try:
        os.close(hold_build_lock(system, distro, holder="add-distro"))
    except ManifestError as exc:
        return str(exc)
    return None


def _tool_setup(path: Path) -> bool:
    """`path` is a file (not a link) this tool wrote: its first line starts with the marker."""
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode):
            return False
        with open(path, encoding="utf-8", errors="replace") as file:
            return file.readline().startswith(SETUP_MARKER)
    except OSError:
        return False


class ListedRefusal(Refusal):
    """A refusal whose next step comes before the list of every reason found."""

    def __init__(self, text: str):
        ManifestError.__init__(self, text)


def _owned_by_another(directory: Path) -> Optional[str]:
    """The next step for a directory the user cannot empty or search that another user owns,
    where `chmod` by the user does nothing: `sudo chown -R`, then `chmod u+rwx` should its mode
    still refuse the user (such as 0555); None for one of the user's own."""
    try:
        owner = os.lstat(directory).st_uid
    except OSError:
        return None
    if owner == os.geteuid():
        return None
    quoted = shlex.quote(str(directory))
    return (
        f"it is owned by another user (uid {owner}), whose permissions `chmod` by you cannot"
        f' change; make it yours with `sudo chown -R "$USER" {quoted}`, then, if it is still'
        f" refused, `chmod u+rwx {quoted}`"
    )


def _permission_problem(directory: Path) -> Optional[str]:
    """Why the move cannot empty `directory`, one it removes: the user cannot read, write and
    search it; or None."""
    if os.access(directory, os.R_OK | os.W_OK | os.X_OK):
        return None
    step = _owned_by_another(directory)
    if step is None:
        step = "give yourself that permission on it with `chmod u+rwx`"
    return (
        f"{directory}: is not readable, writable and searchable by you, so the move cannot remove"
        f" what is in it; {step}"
    )


def output_device_problems(
    system: Path, entries: List[str], root_device: int, mounts: Optional[FrozenSet[str]]
) -> List[str]:
    """Every `build/`, `install/` or `log/` the move removes that is a mount point or has one
    below it, by `mounts` (the mount points, or None where they cannot be read: then each
    directory is checked with `os.path.ismount`, which does not see a bind mount of a directory
    of the same filesystem); every directory there on another filesystem than the system
    directory; and every directory there to be removed that the user cannot read, write and
    search, so cannot empty. No link is followed."""
    tops: List[Path] = []
    problems: List[str] = []
    for entry in entries:
        path = system / entry
        if entry in OUTPUT_DIRS:
            tops.append(path)  # its own filesystem is checked with the entries that move
        elif entry not in RESERVED_LAYERS and os.path.isdir(path) and not os.path.islink(path):
            for output in OUTPUT_DIRS:
                top = path / output
                if os.path.isdir(top) and not os.path.islink(top):
                    if _device(top) != root_device:
                        problems.append(
                            f"{top}: is on another filesystem than {system}, and the move"
                            " removes it; it does not remove across filesystems"
                        )
                    else:
                        tops.append(top)
    for top in tops:
        if os.path.islink(top) or not top.is_dir():
            continue  # a link is refused by the checks above; a file is not walked
        if _is_mount(top, mounts):
            problems.append(
                f"{top}: is a mount point, and the move removes it; it does not remove a mount"
                " point or what is in it"
            )
            continue
        below_top = _mounts_below(top, mounts)
        for point in below_top:
            problems.append(
                f"{point}: is a mount point, below {top}, which the move removes; it does not"
                " remove a mount point or what is in it"
            )
        if below_top:
            continue
        problem = _permission_problem(top)
        if problem is not None:
            problems.append(problem)
            continue
        errors: List[OSError] = []
        for where, dirs, _ in os.walk(top, onerror=errors.append):
            for name in list(dirs):
                below = Path(where) / name
                if os.path.islink(below):
                    continue
                problem = _permission_problem(below)
                if problem is not None:
                    problems.append(problem)
                    dirs.remove(name)
                    continue
                if _device(below) != root_device:
                    problems.append(
                        f"{below}: is on another filesystem than {system}, below {top}, which"
                        " the move removes; it does not remove across filesystems"
                    )
                    dirs.remove(name)
                elif _is_mount(below, mounts):
                    problems.append(
                        f"{below}: is a mount point, below {top}, which the move removes; it"
                        " does not remove a mount point or what is in it"
                    )
                    dirs.remove(name)
        for exc in errors:
            problems.append(
                f"{exc.filename}: cannot be read ({exc.strerror or type(exc).__name__}), so what"
                " is below it cannot be checked before the move removes it"
            )
    return problems


def unrecorded_layers(
    system: Path, config: Config, name: str, entries: List[str]
) -> Tuple[List[str], List[str]]:
    """The layer directories on disk that the move does not know of, and those that may be
    one: each entry at the top of the system directory that is a directory (not a link), whose
    name passes the name rule and is not reserved, a recorded distro, `name` (refused on its
    own) or one of `entries`, what moves. One holding a `src/` directory (not a link) is a
    layer; one the user cannot search, so cannot tell, is the second list. A directory without
    `src/`, such as a person's `docs/`, is not a layer."""
    skip = set(entries) | set(RESERVED_LAYERS) | set(config.distros or []) | {name}
    found: List[str] = []
    unsearchable: List[str] = []
    for each in sorted(os.listdir(system)):
        path = system / each
        # os.path, not Path.is_dir: on Python 3.10 to 3.13 Path.is_dir raises for a directory
        # that cannot be searched.
        if each in skip or not NAME.fullmatch(each) or os.path.islink(path):
            continue
        if not os.path.isdir(path):
            continue
        try:
            info = os.lstat(path / "src")
        except PermissionError:
            unsearchable.append(each)
            continue
        except OSError:
            continue
        if stat.S_ISDIR(info.st_mode):
            found.append(each)
    return found, unsearchable


NOT_A_LAYER = "or, if it is not a layer of this system, move it out of the way"


def _unsearchable_problem(directory: Path) -> str:
    """Why the move refuses a directory at the top of the system directory that the user
    cannot search: it cannot tell whether it is a layer, which the move would leave behind."""
    step = _owned_by_another(directory)
    if step is None:
        step = f"give yourself that permission on it with `chmod u+rwx`, {NOT_A_LAYER}"
    else:
        step = f"{step}; {NOT_A_LAYER} (as another user's, that may need sudo)"
    return (
        f"{directory}: cannot be searched by you, so the move cannot tell whether it is a layer"
        f" directory (one that holds src/), which it would leave behind; {step}"
    )


def plan_move(
    system: Path,
    config: Config,
    name: str,
    env: Env,
    check_lock: bool = True,
    clones: Optional[Clones] = None,
) -> Move:
    """What the move of the flat system's one distro into `<system>/<distro>/` does, or a
    `Refusal` that lists every reason it cannot be done, with nothing changed. `clones` are the
    run's clones, for the `base` chain."""
    distro = (config.distros or [])[0]
    entries = [
        layer for layer in recorded_layers(system, distro) if os.path.lexists(system / layer)
    ]
    entries += [part for part in RESERVED_LAYERS if os.path.lexists(system / part)]
    moving = [system / entry for entry in entries]
    problems: List[str] = []
    unrecorded, unsearchable = unrecorded_layers(system, config, name, entries)
    for layer in unrecorded:
        problems.append(
            f"{system / layer}: is a layer directory (it holds src/) that neither"
            f" {SYSTEM_DIR}/{RESOLVED_DIR}/{LAYERS_FILE} nor state.yaml records for distro"
            f" {distro}, so the move would leave it behind; run `repos-manifest sync`, which"
            f" records the manifest's layers again, {NOT_A_LAYER}"
        )
    for each in unsearchable:
        problems.append(_unsearchable_problem(system / each))
    target = system / distro
    if os.path.lexists(target):
        problems.append(f"{target}: exists, and the move would create it")
    resolved_target = system / SYSTEM_DIR / RESOLVED_DIR / distro
    if os.path.lexists(resolved_target):
        problems.append(f"{resolved_target}: exists, and the move would create it")
    if name not in entries and os.path.lexists(system / name):
        problems.append(f"{system / name}: exists, does not move, and add-distro would create it")
    if not os.access(system, os.W_OK | os.X_OK):
        problems.append(f"{system}: is not writable, so nothing in it can be renamed")
    root_device = _device(system)
    for entry, path in zip(entries, moving):
        info = os.lstat(path)
        if stat.S_ISLNK(info.st_mode):
            if entry in OUTPUT_DIRS:
                problems.append(
                    f"{path}: is a link; the move removes build/, install/ and log/ and does not"
                    " remove through a link"
                )
            else:
                problems.append(
                    f"{path}: is a link; the move renames what is in the system directory and"
                    " does not move what a link leads to"
                )
            continue
        if _device(path) != root_device:
            problems.append(
                f"{path}: is on another filesystem than {system}, so it cannot be moved by a"
                " rename"
            )
            continue
        if entry not in RESERVED_LAYERS and not stat.S_ISDIR(info.st_mode):
            problems.append(
                f"{path}: is not a directory; the move takes a layer's path as a directory and"
                " removes build/, install/ and log/ in it"
            )
            continue
        if stat.S_ISDIR(info.st_mode) and not os.access(path, os.W_OK):
            problems.append(
                f"{path}: is not writable, so it cannot be renamed into another directory"
            )
        if entry not in RESERVED_LAYERS:
            for output in OUTPUT_DIRS:
                if os.path.islink(path / output):
                    problems.append(
                        f"{path / output}: is a link; the move removes build/, install/ and log/"
                        " and does not remove through a link"
                    )
    problems.extend(output_device_problems(system, entries, root_device, mount_points()))
    problems.extend(git_problems(system, entries, env))
    location, path_problems = recorded_paths(system, config, distro, moving, env, clones)
    problems.extend(path_problems)
    if check_lock:
        held = lock_problem(system, distro)
        if held is not None:
            problems.append(held)
    if problems:
        listed = "\n".join(f"  {problem}" for problem in problems)
        raise ListedRefusal(
            f"distro {distro} cannot be moved into {target}/, which adding a distro to this flat"
            " system does first; nothing was changed. Deal with each of these, then run"
            f" `repos-manifest add-distro {name}` again:\n{listed}"
        )
    moved = replace(config, manifest=location, layout=LAYOUT_DISTRO_DIRS, distros=[distro])
    change = None
    if location != config.manifest:
        change = (location_label(config.manifest), location_label(location))
    return Move(
        distro,
        name,
        entries,
        config_text(moved),
        config=moved,
        manifest_change=change,
        foreign_setup=os.path.lexists(system / SETUP_FILE) and not _tool_setup(system / SETUP_FILE),
    )


def move_summary(system: Path, move: Move) -> str:
    """What the move does, printed after the new distro's summary and before the question."""
    lines = [f"will move distro {move.distro} into {shown_path(str(system / move.distro))}/"]
    for entry in move.move:
        lines.append(f"  {entry}/ -> {move.distro}/{entry}/")
    resolved = f"{SYSTEM_DIR}/{RESOLVED_DIR}"
    lines.append(f"  {resolved}/ -> {resolved}/{move.distro}/")
    lines.append(f"  config.yaml: layout {LAYOUT_FLAT} -> {LAYOUT_DISTRO_DIRS}")
    if move.manifest_change is not None:
        old, new = move.manifest_change
        lines.append(f"  config.yaml: manifest {shown_path(old)} -> {shown_path(new)}")
    lines.append(REMOVES.format(distro=move.distro))
    if move.foreign_setup:
        lines.append(
            f"{shown_path(str(system / SETUP_FILE))}: not written by this tool; it is left where"
            " it is"
        )
    return "\n".join(lines)


# --- The move of a flat system: the steps ----------------------------------------------------


class _Run:
    """How far a run got, for the line a stop signal ends it with."""

    def __init__(self) -> None:
        self.moving: Optional[str] = None  # the distro being added, while moving.yaml is there
        self.moved: Optional[str] = None  # the distro moved, once the move is finished
        self.recorded = False


def _make_dir(path: Path) -> None:
    """A directory the move puts entries in: made, or one there already, never a link."""
    if os.path.islink(path):
        raise ManifestError(
            f"{path}: is a link; the move puts nothing through a link. Move it out of the way"
        )
    try:
        os.mkdir(path)
    except FileExistsError:
        if not path.is_dir():
            raise ManifestError(
                f"{path}: is there and is not a directory. Move it out of the way"
            ) from None


def _rename(source: Path, destination: Path) -> None:
    """One entry of the move, by the disk: renamed when only `source` is there, done when only
    `destination` is (or neither, such as output already removed), and a stop naming both when
    both are."""
    there = os.path.lexists(source)
    if there and os.path.lexists(destination):
        raise ManifestError(
            f"{source} and {destination} are both there, and the move does not know which to"
            " keep; nothing more was changed. Move one of them out of the way"
        )
    if there:
        os.rename(source, destination)


def _remove_output_dir(path: Path, mounts: Optional[FrozenSet[str]]) -> None:
    """Remove one `build/`, `install/` or `log/` the move named by its layer: a directory whole,
    without following a link inside it; a link at its place is not followed and stops the move,
    and so does a mount point at or below it, by `mounts` (see `_remove_tree`), before anything
    is removed."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return
    if stat.S_ISLNK(info.st_mode):
        raise ManifestError(
            f"{path}: is a link; the move removes build/, install/ and log/ and does not remove"
            " through a link. Remove the link"
        )
    if stat.S_ISDIR(info.st_mode):
        below = _mounts_below(path, mounts)
        if below:
            raise ManifestError(
                f"{below[0]}: is a mount point, below {path}, and the move does not remove a"
                " mount point or what is in it. Unmount it"
            )
        _remove_tree(path, _device(path.parent), mounts)
    else:
        os.unlink(path)


def _remove_tree(path: Path, device: int, mounts: Optional[FrozenSet[str]]) -> None:
    """The directory `path` and all below it, removed without following a link and without
    crossing into another filesystem or a mount point: a directory on another, or a mount point
    by `mounts` (by `os.path.ismount` when they are None), stops the move before anything in it
    is removed."""
    if _device(path) != device:
        raise ManifestError(
            f"{path}: is on another filesystem than {path.parent}, and the move does not remove"
            " across filesystems. Unmount it or move it out of the way"
        )
    if _is_mount(path, mounts):
        raise ManifestError(
            f"{path}: is a mount point, and the move does not remove a mount point or what is in"
            " it. Unmount it"
        )
    try:
        with os.scandir(path) as found:
            entries = list(found)
        for entry in entries:
            if entry.is_dir(follow_symlinks=False):
                _remove_tree(Path(entry.path), device, mounts)
            else:
                os.unlink(entry.path)
    except PermissionError:
        raise _permission_denied(path) from None
    try:
        os.rmdir(path)
    except PermissionError:
        raise _permission_denied(path.parent) from None


def _permission_denied(directory: Path) -> ManifestError:
    """The stop when the disk refuses to remove what is in `directory` for its permissions."""
    step = _owned_by_another(directory)
    if step is None:
        step = "give yourself read, write and search permission on it with `chmod u+rwx`"
    return ManifestError(
        f"{directory}: permission denied, so the move cannot remove what is in it."
        f" {step[0].upper()}{step[1:]}"
    )


def _write_marker(system: Path, move: Move, run: _Run) -> None:
    """Step 2: `moving.yaml` written, and the run marked as moving in the same held block, so a
    stop signal names a stopped move only once the marker is there."""
    with signals_held():
        replace_file(system, moving_file(system), marker_text(move))
        run.moving = move.adding


def _remove_record_and_setup(system: Path, move: Move) -> None:
    """Step 3: the build record of the distro, and `setup.bash` when this tool wrote it."""
    record = built_file(system, move.distro)
    if os.path.lexists(record):
        os.unlink(record)
    setup = system / SETUP_FILE
    if _tool_setup(setup):
        os.unlink(setup)


def _move_entries(system: Path, move: Move) -> None:
    """Step 4: each entry into `<system>/<distro>/`, in the order recorded."""
    target = system / move.distro
    _make_dir(target)
    for entry in move.move:
        _rename(system / entry, target / entry)


def _move_resolved(system: Path, move: Move) -> None:
    """Step 5: every entry of `resolved/` into `resolved/<distro>/`."""
    resolved = system / SYSTEM_DIR / RESOLVED_DIR
    _make_dir(resolved)
    target = resolved / move.distro
    _make_dir(target)
    for entry in sorted(os.listdir(resolved)):
        if entry != move.distro:
            _rename(resolved / entry, target / entry)


def _remove_output(system: Path, move: Move) -> None:
    """Step 6: `build/`, `install/` and `log/` of each moved layer at its new place, the named
    layers' first, then the unnamed layer's; each path is built from the names recorded."""
    target = system / move.distro
    if os.path.islink(target):
        raise ManifestError(
            f"{target}: is a link; the move removes nothing through a link. Move it out of the way"
        )
    places = []
    for entry in move.move:
        if entry not in RESERVED_LAYERS:
            if os.path.islink(target / entry):
                raise ManifestError(
                    f"{target / entry}: is a link; the move removes nothing through a link."
                    " Move it out of the way"
                )
            if os.path.lexists(target / entry) and not (target / entry).is_dir():
                raise ManifestError(
                    f"{target / entry}: is not a directory, so the move cannot remove build/,"
                    " install/ and log/ in it. Move it out of the way"
                )
            places.extend(target / entry / output for output in OUTPUT_DIRS)
    places.extend(target / entry for entry in move.move if entry in OUTPUT_DIRS)
    mounts = mount_points()
    for place in places:
        _remove_output_dir(place, mounts)


def _write_config(system: Path, move: Move) -> None:
    """Step 7: `config.yaml` replaced with the text recorded, under the config lock."""
    with hold_config_lock(system):
        with signals_held():
            replace_file(system, system / SYSTEM_DIR / CONFIG_FILE, move.config_text)


def _finish_move(system: Path, move: Move, run: _Run) -> None:
    """Step 8: the distro's `setup.bash` where none is, then `moving.yaml` removed, and the run
    marked as moved in the same held block, so a stop signal names a stopped move only while
    the marker is there."""
    problem = create_setup(system, (move.distro, SETUP_FILE))
    if problem is not None:
        warn(f"{problem}; `repos-manifest sync --distro {move.distro}` creates it")
    with signals_held():
        os.unlink(moving_file(system))
        run.moving = None
        run.moved = move.distro


def _steps(system: Path, move: Move, run: _Run) -> None:
    """Steps 3 to 8, each by what is on the disk, so a run stopped at any point is finished by
    doing them again. A failure says how to finish."""
    try:
        with reporting_oserror():
            _remove_record_and_setup(system, move)
            _move_entries(system, move)
            _move_resolved(system, move)
            _remove_output(system, move)
            _write_config(system, move)
            _finish_move(system, move, run)
    except ManifestError as exc:
        raise ManifestError(f"{exc}; {move_stopped(move.adding)}") from None
    print(
        f"Moved distro {move.distro} into {shown_path(str(system / move.distro))}/. A shell or"
        f" session started in {shown_path(str(system))} or a layer directory: start it again (in"
        f" {shown_path(str(system))} or {shown_path(str(system / move.distro))}/).",
        flush=True,
    )


def start_move(
    system: Path,
    config: Config,
    name: str,
    env: Env,
    move: Move,
    run: _Run,
    clones: Optional[Clones] = None,
) -> None:
    """The move after the question: the distro's lock taken (a `Refusal` when held), the checks
    made again under it on `config.yaml` read again, which must be the one the question was
    asked on, then `moving.yaml` written and the steps done. The checks read the `base` chain
    from the run's `clones`, as before the question: nothing is cloned again."""
    lock = hold_build_lock(system, move.distro, holder="add-distro")
    try:
        now = read_config(system)
        if now != config:
            raise Refusal(
                f"{system / SYSTEM_DIR / CONFIG_FILE}: the system's configuration changed while"
                " this command was waiting; nothing was changed",
                f"Run `repos-manifest add-distro {name}` again",
            )
        again = plan_move(system, now, name, env, check_lock=False, clones=clones)
        if again.recorded() != move.recorded():
            raise Refusal(
                f"what moves changed while this command was waiting (distro {move.distro});"
                " nothing was changed",
                f"Run `repos-manifest add-distro {name}` again",
            )
        _write_marker(system, move, run)
        _steps(system, move, run)
    finally:
        os.close(lock)


def _another_move(system: Path, adding: str) -> Refusal:
    return Refusal(
        f"{moving_file(system)}: a move of this system into a directory per distro was stopped,"
        f" begun to add distro {adding}",
        f"Run `repos-manifest add-distro {adding}` to finish it",
    )


def resume_move(system: Path, stopped: Move, name: str, run: _Run) -> None:
    """A stopped move finished from `moving.yaml` alone: no manifest read, no check of the
    tools, no question. `stopped` is the marker as read before the distro's lock; under the
    lock (a `Refusal` when held) it is read again and only that is acted on: none there (a run
    that held the lock finished the move) is nothing to do. The caller has marked the run as
    moving (`run.moving`) in the held block it read `stopped` in, so a stop while waiting for
    the lock or checking the marker names the stopped move; the marker is read again, and a
    run that finds it gone unmarked, in a held block too."""
    lock = hold_build_lock(system, stopped.distro, holder="add-distro")
    try:
        with signals_held():
            move = read_marker(system)
            if move is None:
                run.moving = None
        if move is None:
            return
        if move.adding != name:
            raise _another_move(system, move.adding)
        if move.distro != stopped.distro:
            raise Refusal(
                f"{moving_file(system)}: changed while this command was waiting; nothing was"
                " changed",
                f"Run `repos-manifest add-distro {name}` again",
            )
        known = set(RESERVED_LAYERS) | set(recorded_layers(system, move.distro, moved=True))
        unknown = [entry for entry in move.move if entry not in known]
        if unknown:
            raise Refusal(
                f"{moving_file(system)}: `move` names {', '.join(unknown)}, which is neither a"
                f" layer recorded for distro {move.distro} nor one of"
                f" {', '.join(RESERVED_LAYERS)}; nothing was changed",
                f"Take it out of `move`, then run `repos-manifest add-distro {name}` again",
            )
        _steps(system, move, run)
    finally:
        os.close(lock)


# --- add-distro -----------------------------------------------------------------------------


def run_add_distro(name: str, yes: bool) -> int:
    """A stop signal at any point ends the run with one line, which says whether the distro was
    recorded, or how to finish a move that was stopped."""
    run = _Run()
    try:
        with signals_end_the_run():
            return _add_distro(name, yes, run)
    except Stopped as exc:
        if run.moving is not None:
            then = move_stopped(run.moving)
        elif run.recorded:
            then = finish(name)
        elif run.moved is not None:
            then = (
                f"distro {run.moved} is moved into a directory of its own and distro {name} is"
                f" not added; run `repos-manifest add-distro {name}` to add it"
            )
        else:
            then = "nothing was changed"
        return stop_exit(exc, f"stopped by {signal_name(exc)}; {then}")


def _unchanged(system: Path, run: _Run) -> str:
    """What this run changed when it ends before recording the distro: nothing, or the move it
    finished (a resume's too)."""
    if run.moved is not None:
        return (
            f"distro {run.moved} is moved into {system / run.moved}/, and nothing more was"
            " changed"
        )
    return "nothing was changed"


def _manifest_for(system: Path, config: Config, env: Optional[Env], run: _Run, clones: Clones):
    unchanged = _unchanged(system, run)
    try:
        return read_recorded_manifest(system, config, env, clones)
    except ManifestError as exc:
        said = recorded_manifest(system, config)
        raise ManifestError(f"the manifest is what failed; {unchanged}: {exc} {said}") from None


def _planned(system: Path, config: Config, layout_config: Config, manifest, name: str, run: _Run):
    """The new distro resolved from `manifest`: the config to record (`layout_config` plus the
    distro) and its plan, or a refusal with nothing more changed."""
    label = location_label(config.manifest)
    if manifest.distros is None:
        raise Refusal(
            f"{label}: the manifest has no `distros:` {recorded_manifest(system, config)}",
            "There is no distro to add",
        )
    if name not in manifest.distros:
        raise Refusal(
            f"{label}: does not list distro {name!r}; its distros are"
            f" {', '.join(manifest.distros)} {recorded_manifest(system, config)}",
            "Add the distro to its `distros:`, then run this again",
        )
    wanted = replace(layout_config, distros=[*(layout_config.distros or []), name])
    try:
        resolved = resolve_for(manifest, wanted, name, fetch_from_named(system))
        plan = plan_distros([resolved])
    except (FetchFromError, ManifestError) as exc:
        raise ManifestError(
            f"distro {name}: {exc}; {_unchanged(system, run)}"
            f" {recorded_manifest(system, config)}"
        ) from None
    return wanted, plan


def _tools_first(config: Config):
    """`require_tools()` for a system whose checks need them before the manifest is read: a
    flat one, where git checks every clone that moves, and one whose manifest is in the git
    form, which git reads; None for any other, whose tools are checked after the read."""
    if config.layout == LAYOUT_FLAT or isinstance(config.manifest, GitLocation):
        return require_tools()
    return None


def _add_distro(name: str, yes: bool, run: _Run) -> int:
    cwd = current_directory()
    with reporting_oserror():
        system = find_system(cwd)
        if system is None:
            raise ManifestError(
                f"no system directory in {cwd} or above it (no {SYSTEM_DIR}/ found); set one up"
                " with `repos-manifest init`"
            )
        # The marker is read and the run marked as moving in one held block, so a stop signal
        # from here names the stopped move and how to finish it, until the resume finds the
        # marker gone or removes it.
        with signals_held():
            stopped = read_marker(system)
            if stopped is not None and name == stopped.adding:
                run.moving = stopped.adding
        if stopped is not None and name != stopped.adding:
            raise _another_move(system, stopped.adding)
        config = tools = None
        if stopped is None:
            # The tools are found before the run leaves the directory it was started in, where
            # the Python beside which `vcs` may be is found from.
            config = read_config(system)
            check_system(system, config, name)
            tools = _tools_first(config)
        # The move removes build output, which may hold the current directory; the paths below
        # are all built from `system`, so the run goes on from there.
        os.chdir(system)
        if stopped is not None:
            # A stopped move is finished without the tools; they are found after it.
            resume_move(system, stopped, name, run)
            config = read_config(system)
            check_system(system, config, name)
            tools = _tools_first(config)
        # Every read of the manifest's chain in this run (the move's checks before the question
        # and again under the distro's lock, and the manifest read) shares these clones, so each
        # repo is cloned, and a password asked for, once; they are removed before the sync.
        # They run git in the tools' environment, when the tools were found already.
        with Clones(tools[1] if tools is not None else None) as clones:
            added = _decide(system, config, tools, name, yes, run, clones)
        if added is None:
            return 1
        config, wanted, plan, env, vcs = added
        return _record_and_sync(system, config, wanted, plan, name, env, vcs, run)


def _decide(system: Path, config: Config, tools, name: str, yes: bool, run: _Run, clones: Clones):
    """The checks, the manifest read and the question, and the move when there is one, on
    `config` read and checked, with `tools` (`_tools_first`) found, before the run left the
    directory it was started in: what `_record_and_sync` takes (`config`, `wanted`, `plan`,
    `env`, `vcs`), or None when the answer is no."""
    vcs, env = tools if tools is not None else (None, None)
    # git checks every clone that moves, so on a flat system the tools were checked first.
    move = (
        plan_move(system, config, name, env, clones=clones)
        if config.layout == LAYOUT_FLAT
        else None
    )
    manifest = _manifest_for(system, config, env, run, clones)
    layout_config = move.config if move is not None else config
    wanted, plan = _planned(system, config, layout_config, manifest, name, run)
    if env is None or vcs is None:
        vcs, env = require_tools()
    if not yes and not sys.stdin.isatty():
        raise Refusal(
            "the input is not a terminal, so add-distro cannot ask before it adds the distro",
            "Give --yes to add it without asking",
        )
    print(summary(wanted, plan), flush=True)
    question = f"Add distro {name} to the system in {shown_path(str(system))}? [y/N] "
    if move is not None:
        print(move_summary(system, move), flush=True)
        question = (
            f"Move distro {move.distro} into {shown_path(str(system / move.distro))}/ and add"
            f" distro {name} to the system in {shown_path(str(system))}? [y/N] "
        )
    if not yes and not ask(question):
        unchanged = _unchanged(system, run)
        print(unchanged[0].upper() + unchanged[1:] + ".")
        return None
    if move is not None:
        start_move(system, config, name, env, move, run, clones)
        # The distro is added as on a system set up with a directory per distro, from the
        # manifest read again where config.yaml now records it; the question was asked.
        config = read_config(system)
        manifest = _manifest_for(system, config, env, run, clones)
        wanted, plan = _planned(system, config, config, manifest, name, run)
    return config, wanted, plan, env, vcs


def _record_and_sync(
    system: Path,
    config: Config,
    wanted: Config,
    plan,
    name: str,
    env: Env,
    vcs: str,
    run: _Run,
) -> int:
    with reporting_oserror():
        with hold_config_lock(system):
            # The distro was resolved and planned from `config`; a config changed meanwhile,
            # such as a distro another run recorded, could make that resolve wrong, so it is
            # refused rather than resolved again.
            now = read_config(system)
            check_system(system, now, name)
            if now != config:
                raise Refusal(
                    f"{system / SYSTEM_DIR / CONFIG_FILE}: the system's configuration changed"
                    f" while this command was waiting; {_unchanged(system, run)}",
                    f"Run `repos-manifest add-distro {name}` again",
                )
            config = wanted
            with signals_held():
                replace_file(system, system / SYSTEM_DIR / CONFIG_FILE, config_text(config))
                run.recorded = True
            try:
                os.mkdir(system / name)
            except OSError as exc:
                raise ManifestError(
                    f"{system / name}: cannot be created ({exc.strerror or type(exc).__name__});"
                    f" distro {name} is recorded: {finish(name)}"
                ) from None
        try:
            with reporting_oserror():
                results = sync_distros(system, config, plan, env, vcs)
        except ManifestError as exc:
            raise ManifestError(f"{exc}; distro {name} is recorded: {finish(name)}") from None
    code = closing(results, finish(name))
    if code == 0:
        print(f"Distro {name} is added.")
    else:
        print(
            f"Distro {name} is recorded, and its first sync did not finish; once the ERROR lines"
            f" above are dealt with, {finish(name)}."
        )
    return code
