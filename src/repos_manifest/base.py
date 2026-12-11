# SPDX-License-Identifier: Apache-2.0
"""Reading a manifest and the manifests it builds on through `base`.

The order of reading, from "How manifests combine" in ``docs/spec.md``: a manifest's parents in
the order it names them, each after its own parents, then the manifest itself. Each manifest is
read once, the first time it is reached; a manifest that builds on itself, directly or through
others, is an error that names the chain; at most `MAX_MANIFESTS` are read.

A `base` is a path or a file in a git repo (a mapping of `url`, `version` and `path`); a URL is
refused by ``manifest.py``. A manifest is read from the local disk or from a git repo
(``fetch.py``), and a relative path in its `base` is taken from the directory of the manifest
that names it: on the disk after following links, or in the same repo, at the same version and
commit, for a manifest read from a git repo. There an absolute path, or one that leaves the top
of the repo through '..', is refused: a file elsewhere is named in the git form. For the same
reason, a manifest read from a repo that is not on the disk cannot name a `base` in the git form
whose url is on the disk (a path, or a `file://` url): it would name the reader's disk.

A manifest is known by `location.identity`: a path by its real path (links followed), which is
also how it is named as a parent in messages and in the head comment of the output, so one file
reached by two paths is one manifest; a file in a git repo by its published url, version and
path. Each repo is cloned once for a run at each version (`fetch.Clones`), and every clone is
removed when the read ends, or, when the caller gives its own `Clones`, when the caller's run
ends: add-distro follows a chain with `walk_bases` before its question and again under the
distro's lock, and reads it before the question and after the move, all from one set of clones.
The commit each git-read manifest was read at is kept in `Manifest.commits`, by its place in the
chain (two locations that differ only in a masked password have one label), for the lines that
show where a manifest came from.

In a system with `fetch_from`, a `base` in the git form is read from the repo of the same name at
the prefix (`place`), as the system's manifest is; it keeps its published url for identity.
"""

from __future__ import annotations

import os
import posixpath
from contextlib import ExitStack
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple, Union

from .combine import merge_parts
from .fetch import Clones, OpenRepo
from .gitenv import Env
from .location import GitLocation, identity
from .manifest import Manifest, Part, _read_text, parse_part
from .masking import quoted_url
from .yamlload import ManifestError

# The most manifests one resolve reads, the one asked for included.
MAX_MANIFESTS = 64

# Where a git location is read from in a system with `fetch_from`: the location, and the words
# that name it in a message (``fetch_from.manifest_location``). None outside a system.
Place = Callable[[GitLocation, str], GitLocation]


def parse_manifest(text: str, source: str) -> Manifest:
    """Check the text of a manifest that stands on its own. A `base` is refused: there is no
    file for a relative path to be taken from."""
    part = parse_part(text, source)
    if part.base:
        raise ManifestError(
            f"{source}: base: this version of the tool cannot read `base` in a manifest given"
            " as text; it reads it in a manifest read from a file"
        )
    return merge_parts([part])


def load_manifest(
    path: Path,
    source: Optional[str] = None,
    env: Optional[Env] = None,
    place: Optional[Place] = None,
    clones: Optional[Clones] = None,
) -> Manifest:
    """Read the manifest at `path` and every manifest it builds on, and combine them. `source`
    names the manifest in messages and output (default: the path as given). `env` is the git
    environment for a `base` in a git repo, `place` where such a `base` is read in a system with
    `fetch_from`, `clones` the run's clones (default: the read's own)."""
    label = source if source is not None else str(path)
    real = os.path.realpath(path)
    with ExitStack() as stack:
        reader = _Reader(stack, env, place, clones)
        reader.visit(identity(real), label, _read_text(Path(path), label), _Home(real), None)
    return reader.manifest()


def load_git_manifest(
    location: GitLocation,
    env: Optional[Env] = None,
    place: Optional[Place] = None,
    clones: Optional[Clones] = None,
) -> Manifest:
    """Read the manifest in a git repo at `location` (already where it is read from, with
    `fetch_from`) and every manifest it builds on, and combine them. It is named by its label,
    its url masked. `clones` as for `load_manifest`."""
    with ExitStack() as stack:
        reader = _Reader(stack, env, place, clones)
        repo = reader.repo(location)
        text = repo.read(location)
        home = _Home(location.path, repo, location)
        reader.visit(identity(location), location.label(), text, home, repo.commit(location))
    return reader.manifest()


@dataclass(frozen=True)
class BaseEntry:
    """A `base` entry met by `walk_bases`: the manifest `label` names `written` at `where`.
    `directory` is the real directory of that manifest on the disk, None for one read from a git
    repo; `read_from` is, for an entry in the git form, where the manifest it names is read (with
    `fetch_from`, the repo of the same name at the prefix), None for a path."""

    label: str
    where: str
    written: Union[str, GitLocation]
    directory: Optional[str]
    read_from: Optional[GitLocation]


def walk_bases(
    start: Union[str, GitLocation],
    follow: Callable[[BaseEntry], bool],
    env: Optional[Env] = None,
    place: Optional[Place] = None,
    clones: Optional[Clones] = None,
) -> None:
    """Meet every `base` entry of the chain from `start` (a real path, or a git location already
    where it is read from) as `load_manifest` and `load_git_manifest` read it, cloning each repo
    once at each version, and read the manifest an entry names when `follow(entry)` says so.
    Nothing is combined and nothing is raised: a manifest that cannot be read, or an entry the
    reader refuses, is passed over, for the read itself to report. At most `MAX_MANIFESTS` are
    read. Given the run's `clones`, the read that follows uses the same clones."""
    if isinstance(start, str):
        first = (identity(start), start, _Home(start))
    else:
        first = (identity(start), start.label(), _Home(start.path, None, start))
    with ExitStack() as stack:
        reader = _Reader(stack, env, place, clones)
        seen: set = set()
        todo = [first]
        while todo and len(seen) < MAX_MANIFESTS:
            known, label, home = todo.pop()
            if known in seen:
                continue
            seen.add(known)
            try:
                text, home, _ = reader._read(label, "base", home)
                part = parse_part(text, label)
            except ManifestError:
                continue
            directory = os.path.dirname(home.path) if home.location is None else None
            for where, written in part.base:
                try:
                    parent, parent_label, home_of = reader._locate(label, where, written, home)
                except ManifestError:
                    continue
                read_from = home_of.location if isinstance(written, GitLocation) else None
                if follow(BaseEntry(label, where, written, directory, read_from)):
                    todo.append((parent, parent_label, home_of))


def _on_disk(url: str) -> bool:
    """Whether a git url names a repo on the reader's disk: an absolute path or a `file://` url
    (the url rules take no other spelling of either). It is judged by how the url is written: an
    `ssh` or `host:path` url to the reader's machine, or to a loopback address, is not counted,
    since any such url can reach the local host through a forward."""
    return url.startswith(("/", "file://"))


@dataclass(frozen=True)
class _Home:
    """Where a manifest was read: its real path on the disk, or its location in the repo `repo`
    is a clone of. A relative `base` in it is taken from the directory of `path`."""

    path: str
    repo: Optional[OpenRepo] = None
    location: Optional[GitLocation] = None

    @property
    def url(self) -> str:
        """The url the repo of a manifest read from git is published at: with `fetch_from`, the
        published url, not the one at the place."""
        assert self.location is not None
        return self.location.published or self.location.url


class _Reader:
    """Reads a chain depth first and keeps the parts in reading order."""

    def __init__(
        self,
        stack: ExitStack,
        env: Optional[Env],
        place: Optional[Place],
        clones: Optional[Clones] = None,
    ) -> None:
        if clones is None:
            clones = stack.enter_context(Clones(env))
        elif clones.env is None:
            clones.env = env
        self.clones = clones
        self.place = place
        self.parts: List[Part] = []
        self.done: Dict[tuple, Part] = {}
        self.active: List[tuple] = []  # the manifests being read, the leaf first
        self.labels: Dict[tuple, str] = {}
        # The commit each part was read at, None for one read from the disk; as `parts`.
        self.commits: List[Optional[str]] = []

    def repo(self, location: GitLocation) -> OpenRepo:
        """The clone of `location`'s repo at its version, made the first time the run asks
        for it (`Clones`)."""
        return self.clones.open(location)

    def manifest(self) -> Manifest:
        merged = merge_parts(self.parts, [part.source for part in self.parts[:-1]])
        merged.commits = list(self.commits)
        return merged

    def visit(
        self, known: tuple, label: str, text: str, home: _Home, commit: Optional[str]
    ) -> None:
        self.active.append(known)
        self.labels[known] = label
        part = parse_part(text, label)
        for where, written in part.base:
            parent, parent_label, home_of = self._locate(label, where, written, home)
            if parent in self.active:
                chain = self.active[self.active.index(parent) :] + [parent]
                raise ManifestError(
                    f"{label}: {where}: a manifest builds on itself: "
                    + " -> ".join(self.labels[step] for step in chain)
                )
            if parent in self.done:
                continue
            if len(self.done) + len(self.active) >= MAX_MANIFESTS:
                raise ManifestError(
                    f"{label}: {where}: {parent_label}: more than {MAX_MANIFESTS} manifests would"
                    f" be read through `base`; at most {MAX_MANIFESTS} are"
                )
            text_of, home_of, commit_of = self._read(label, where, home_of)
            self.visit(parent, parent_label, text_of, home_of, commit_of)
        self.active.pop()
        self.done[known] = part
        self.parts.append(part)
        self.commits.append(commit)

    def _locate(self, label: str, where: str, written, home: _Home) -> Tuple[tuple, str, _Home]:
        """The identity, the label and the home of the `base` entry `written` at `where` in the
        manifest `label`, read at `home`."""
        if isinstance(written, GitLocation):
            if _on_disk(written.url) and home.location is not None and not _on_disk(home.url):
                raise ManifestError(
                    f"{label}: {where}: url: {quoted_url(written.url)} is a repo on the disk; a"
                    " manifest read from a repo that is not on the disk cannot name one, since it"
                    " would name the reader's disk; give the url the repo is published at"
                )
            location = written
            if self.place is not None:
                location = self.place(location, f"{label}: {where}: the repo")
            return identity(location), location.label(), _Home(location.path, None, location)
        if home.repo is None:
            parent = os.path.realpath(os.path.join(os.path.dirname(home.path), written))
            return identity(parent), parent, _Home(parent)
        if written.startswith("/"):
            raise ManifestError(
                f"{label}: {where}: {quoted_url(written)} is an absolute path; in a manifest read"
                " from a git repo, a path in `base` is a file in the same repo, taken from the"
                " directory of the manifest; a file elsewhere is given by `url`, `version` and"
                " `path`"
            )
        # Resolved as text, with no links followed ("Where the manifest comes from" in the
        # design document): `link/../x.yaml` is `x.yaml` here, whatever `link` points to.
        joined = posixpath.normpath(posixpath.join(posixpath.dirname(home.path), written))
        if joined == ".." or joined.startswith("../"):
            raise ManifestError(
                f"{label}: {where}: {quoted_url(written)} leaves the top of the repo the manifest"
                " is read from; a file elsewhere is given by `url`, `version` and `path`"
            )
        if written.endswith("/") or posixpath.basename(written) in (".", ".."):
            # A directory: kept so, so it is not found as a file, as on the disk.
            joined += "/"
        location = replace(home.location, path=joined)
        return identity(location), location.label(), _Home(joined, home.repo, location)

    def _read(self, label: str, where: str, home: _Home) -> Tuple[str, _Home, Optional[str]]:
        """The text of the manifest at `home`, its home with the clone it is read from when it
        is in a git repo, and the commit it was read at there (None on the disk). A failure
        names the manifest that names it and the `base` entry."""
        if home.location is None:
            return _read_text(Path(home.path), f"{label}: {where}: {home.path}"), home, None
        try:
            if home.repo is None:
                home = replace(home, repo=self.repo(home.location))
            text = home.repo.read(home.location)
            commit = home.repo.commit(home.location)
        except ManifestError as exc:
            raise ManifestError(f"{label}: {where}: {exc}") from None
        return text, home, commit
