# SPDX-License-Identifier: Apache-2.0
"""A `base` that is a file in a git repo, and a manifest read from a git repo that has a `base`:
where each is read, what a manifest is known by (each read once, a manifest that builds on
itself, the cap), one clone per repo, the commit shown, `fetch_from` on a `base`, the clones
removed on a stop signal, and the refusals. `resolve`, `validate` and `show` with the git form.

Every repo is local (`file://`), or served on 127.0.0.1; the tests run as with no terminal."""

from __future__ import annotations

import os
import re
import signal
import textwrap
from pathlib import Path

import pytest

from githttp import GitServer
from helpers import git, run

from repos_manifest import base, fetch
from repos_manifest.base import MAX_MANIFESTS, load_git_manifest, load_manifest
from repos_manifest.fetch_from import FetchFromError
from repos_manifest.location import GitLocation, identity
from repos_manifest.manifest import with_commit
from repos_manifest.signals import Stopped
from repos_manifest.system import fetch_from_place, read_manifest
from repos_manifest.yamlload import ManifestError

REPO = "    type: git\n    url: https://example.org/{name}.git\n"


def _repos(*names):
    return "repositories:\n" + "".join(f"  {n}:\n" + REPO.format(name=n) for n in names)


@pytest.fixture(autouse=True)
def no_terminal(vcs, monkeypatch, tmp_path):
    """No terminal, and the temporary clones in a directory of the test's own."""
    monkeypatch.setattr(fetch, "has_terminal", lambda: False)
    temporary = tmp_path / "tmp"
    temporary.mkdir()
    monkeypatch.setattr("tempfile.tempdir", str(temporary))
    return temporary


@pytest.fixture
def clones(monkeypatch):
    """The (url, version) of each clone made, in order."""
    made = []
    real = fetch.open_repo

    def counting(location, env=None):
        made.append((location.url, location.version))
        return real(location, env)

    monkeypatch.setattr(fetch, "open_repo", counting)
    return made


def make_repo(root: Path, files, name="sys") -> Path:
    """A repo at `root/name` with `files` (name -> text) committed on `main`."""
    path = root / name
    path.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=path)
    commit(path, files)
    return path


def commit(path: Path, files) -> str:
    for name, text in files.items():
        target = path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(textwrap.dedent(text), encoding="utf-8")
    git("add", "-A", cwd=path)
    git("commit", "-q", "-m", "change", cwd=path)
    return git("rev-parse", "HEAD", cwd=path)[:12]


def at(repo: Path, path="m.yaml", version=None) -> GitLocation:
    return GitLocation(f"file://{repo}", version, path)


def mapping(repo: Path, path: str, version=None) -> str:
    """A `base` entry in the git form, in flow style."""
    shown = f"{{url: 'file://{repo}', path: '{path}'"
    if version is not None:
        shown += f", version: '{version}'"
    return shown + "}"


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text))
    return path


# --- Where a `base` in the git form is read ---------------------------------------------------


def test_a_path_manifest_builds_on_a_file_in_a_git_repo(tmp_path, clones):
    holder = make_repo(tmp_path, {"p.yaml": _repos("a")})
    leaf = write(tmp_path / "m.yaml", f"base: {mapping(holder, 'p.yaml')}\n" + _repos("b"))
    m = load_manifest(leaf)
    assert list(m.repositories) == ["a", "b"]
    label = at(holder, "p.yaml").label()
    assert m.bases == [label]
    assert m.commits == [git("rev-parse", "HEAD", cwd=holder)[:12], None]
    assert m.repositories["a"].source == label
    assert clones == [(f"file://{holder}", None)]


def test_git_is_checked_once_for_a_chain_through_several_repos(tmp_path, monkeypatch):
    other = make_repo(tmp_path, {"p.yaml": _repos("a")}, name="other")
    holder = make_repo(tmp_path, {"m.yaml": f"base: {mapping(other, 'p.yaml')}\n"})
    checked = []
    real = fetch.require_git
    monkeypatch.setattr(fetch, "require_git", lambda: checked.append(1) or real())
    assert list(load_git_manifest(at(holder)).repositories) == ["a"]
    assert checked == [1]


def test_a_base_at_a_branch_or_tag_reads_that_version(tmp_path):
    holder = make_repo(tmp_path, {"p.yaml": _repos("a")})
    git("tag", "v1", cwd=holder)
    git("checkout", "-q", "-b", "jazzy", cwd=holder)
    commit(holder, {"p.yaml": _repos("j")})
    git("checkout", "-q", "main", cwd=holder)
    commit(holder, {"p.yaml": _repos("later")})
    for version, key in (("jazzy", "j"), ("v1", "a"), (None, "later")):
        leaf = write(tmp_path / "m.yaml", f"base: {mapping(holder, 'p.yaml', version)}\n")
        assert list(load_manifest(leaf).repositories) == [key]


def test_a_base_over_http(tmp_path):
    root = tmp_path / "served"
    make_repo(root, {"p.yaml": _repos("a")}, name="sys.git")
    server = GitServer(root)
    try:
        url = f"{server.url}/sys.git"
        leaf = write(tmp_path / "m.yaml", f"base: {{url: '{url}', path: p.yaml}}\n")
        m = load_manifest(leaf)
    finally:
        server.close()
    assert list(m.repositories) == ["a"]
    assert m.bases == [GitLocation(url, None, "p.yaml").label()]


def test_a_manifest_read_from_git_builds_on_a_file_in_another_repo(tmp_path):
    other = make_repo(tmp_path, {"p.yaml": _repos("a")}, name="other")
    holder = make_repo(tmp_path, {"m.yaml": f"base: {mapping(other, 'p.yaml')}\n" + _repos("b")})
    m = read_manifest(at(holder), tmp_path)
    assert list(m.repositories) == ["a", "b"]
    assert m.source == at(holder).label()
    assert m.bases == [at(other, "p.yaml").label()]
    assert m.commits == [git("rev-parse", "HEAD", cwd=r)[:12] for r in (other, holder)]


def test_a_relative_base_in_a_git_manifest_is_a_file_in_the_same_repo(tmp_path, clones):
    holder = make_repo(
        tmp_path,
        {
            "top.yaml": _repos("t"),
            "common/p.yaml": "base: ../top.yaml\n" + _repos("p"),
            "sys/m.yaml": "base: ../common/p.yaml\n" + _repos("m"),
        },
    )
    m = load_git_manifest(at(holder, "sys/m.yaml"))
    assert list(m.repositories) == ["t", "p", "m"]
    assert m.bases == [at(holder, "top.yaml").label(), at(holder, "common/p.yaml").label()]
    assert clones == [(f"file://{holder}", None)]  # one clone for the three files
    assert len(set(m.commits)) == 1  # all at one commit


def test_a_relative_base_in_a_git_manifest_reads_the_same_version(tmp_path):
    holder = make_repo(tmp_path, {"m.yaml": "base: p.yaml\n", "p.yaml": _repos("main")})
    git("checkout", "-q", "-b", "jazzy", cwd=holder)
    commit(holder, {"p.yaml": _repos("jazzy")})
    git("checkout", "-q", "main", cwd=holder)
    assert list(load_git_manifest(at(holder, version="jazzy")).repositories) == ["jazzy"]


@pytest.mark.parametrize(
    "written,said",
    [
        ("../p.yaml", "'../p.yaml' leaves the top of the repo the manifest is read from"),
        ("sub/../../p.yaml", "leaves the top of the repo"),
        ("/etc/p.yaml", "'/etc/p.yaml' is an absolute path; in a manifest read from a git repo"),
    ],
)
def test_a_relative_base_that_leaves_the_repo_or_an_absolute_one_is_refused(
    tmp_path, written, said
):
    holder = make_repo(tmp_path, {"m.yaml": f"base: '{written}'\n"})
    (tmp_path / "p.yaml").write_text(_repos("a"))  # beside the repo: never read
    with pytest.raises(ManifestError) as raised:
        load_git_manifest(at(holder))
    assert str(raised.value).startswith(f"{at(holder).label()}: base: "), raised.value
    assert said in str(raised.value)


@pytest.mark.parametrize("local", ["file://{other}", "{other}"])
def test_a_manifest_from_a_remote_repo_cannot_name_a_repo_on_the_disk(tmp_path, local):
    other = make_repo(tmp_path, {"p.yaml": _repos("a")}, name="other")
    url = local.format(other=other)
    root = tmp_path / "served"
    make_repo(root, {"m.yaml": f"base: {{url: '{url}', path: p.yaml}}\n"}, name="sys.git")
    server = GitServer(root)
    try:
        remote = GitLocation(f"{server.url}/sys.git", None, "m.yaml")
        with pytest.raises(ManifestError) as raised:
            load_git_manifest(remote)
    finally:
        server.close()
    said = str(raised.value)
    assert said.startswith(f"{remote.label()}: base: url: {url!r} is a repo on the disk"), said


@pytest.mark.parametrize(
    "url",
    [
        "ssh://example.org/srv/r",
        "git@example.org:srv/r",
        "http://127.0.0.1/r",
        "https://localhost/r",
        "git://localhost/r",
        "./localhost:r",
        # Judged by how the url is written: an ssh url to the reader's machine is not counted
        # ("Where the manifest comes from" in the design document).
        "ssh://localhost/srv/r",
        "git@127.0.0.1:srv/r",
    ],
)
def test_only_a_path_or_a_file_url_counts_as_on_the_disk(url):
    assert not base._on_disk(url)


def test_a_manifest_from_a_repo_on_the_disk_can_name_another_there(tmp_path):
    other = make_repo(tmp_path, {"p.yaml": _repos("a")}, name="other")
    holder = make_repo(tmp_path, {"m.yaml": f"base: {{url: '{other}', path: p.yaml}}\n"})
    assert list(load_git_manifest(at(holder)).repositories) == ["a"]


@pytest.mark.parametrize("written", ["-x.yaml", "./-x.yaml", "sub/../-x.yaml"])
def test_a_relative_base_is_refused_only_for_what_the_spec_names(tmp_path, written):
    # A name starting with '-' is read: git takes it after `--`, as a literal path.
    holder = make_repo(tmp_path, {"m.yaml": f"base: '{written}'\n", "-x.yaml": _repos("a")})
    m = load_git_manifest(at(holder))
    assert list(m.repositories) == ["a"]
    assert m.bases == [at(holder, "-x.yaml").label()]


@pytest.mark.parametrize("written", ["p.yaml/", "sub/.", "sub/.."])
def test_a_relative_base_that_names_a_directory_is_not_found(tmp_path, written):
    # Never quietly read as the file: `p.yaml/` names a directory, as on the disk.
    files = {"m.yaml": f"base: '{written}'\n", "p.yaml": _repos("a"), "sub/x": "x\n"}
    holder = make_repo(tmp_path, files)
    with pytest.raises(ManifestError, match="there is no file .*/ in the repo"):
        load_git_manifest(at(holder))


def test_a_missing_file_names_the_manifest_and_the_base_entry(tmp_path):
    holder = make_repo(tmp_path, {"m.yaml": "base: [p.yaml]\n" + _repos("a")})
    with pytest.raises(ManifestError) as raised:
        load_git_manifest(at(holder))
    said = str(raised.value)
    assert said.startswith(
        f"{at(holder).label()}: base[0]: {at(holder, 'p.yaml').label()}: there is no file p.yaml"
    ), said


# --- What a manifest is known by --------------------------------------------------------------


def test_a_manifest_is_read_once_across_forms(tmp_path, clones):
    holder = make_repo(
        tmp_path,
        {
            "c.yaml": _repos("c"),
            "a.yaml": "base: c.yaml\n" + _repos("a"),
            "b.yaml": f"base: {mapping(tmp_path / 'sys', 'c.yaml')}\n" + _repos("b"),
        },
    )
    leaf = write(
        tmp_path / "m.yaml",
        f"base: [{mapping(holder, 'a.yaml')}, {mapping(holder, 'b.yaml')}]\n" + _repos("m"),
    )
    m = load_manifest(leaf)
    assert list(m.repositories) == ["c", "a", "b", "m"]
    assert m.bases == [at(holder, name).label() for name in ("c.yaml", "a.yaml", "b.yaml")]
    assert clones == [(f"file://{holder}", None)]


def test_a_chain_across_forms_path_git_path(tmp_path):
    # A path manifest builds on a git one, which builds on another repo's file, which builds on
    # a file of its own repo.
    second = make_repo(
        tmp_path, {"c.yaml": _repos("c"), "b.yaml": "base: c.yaml\n" + _repos("b")}, name="second"
    )
    first = make_repo(
        tmp_path, {"a.yaml": f"base: {mapping(second, 'b.yaml')}\n" + _repos("a")}, name="first"
    )
    leaf = write(tmp_path / "m.yaml", f"base: {mapping(first, 'a.yaml')}\n")
    assert list(load_manifest(leaf).repositories) == ["c", "b", "a"]


def test_a_git_manifest_that_builds_on_itself_is_refused_with_the_chain(tmp_path):
    holder = tmp_path / "sys"
    make_repo(
        tmp_path,
        {
            "m.yaml": "base: p.yaml\n" + _repos("m"),
            "p.yaml": f"base: {mapping(holder, 'm.yaml')}\n" + _repos("p"),
        },
    )
    with pytest.raises(ManifestError) as raised:
        load_git_manifest(at(holder))
    m, p = at(holder).label(), at(holder, "p.yaml").label()
    assert str(raised.value) == f"{p}: base: a manifest builds on itself: {m} -> {p} -> {m}"


def test_a_path_and_a_git_location_of_one_file_are_two_manifests(tmp_path):
    holder = make_repo(tmp_path, {"p.yaml": _repos("a")})
    assert identity(str(holder / "p.yaml")) != identity(at(holder, "p.yaml"))
    leaf = write(tmp_path / "m.yaml", f"base: [{holder / 'p.yaml'}, {mapping(holder, 'p.yaml')}]\n")
    m = load_manifest(leaf)
    assert len(m.bases) == 2


def test_identity_is_the_published_location(tmp_path):
    published = GitLocation("https://example.org/sys.git", "jazzy", "m.yaml")
    read = GitLocation("file:///mirror/sys.git", "jazzy", "m.yaml", published.url)
    assert identity(published) == identity(read) == ("git", published.url, "jazzy", "m.yaml")
    assert identity(GitLocation(published.url, None, "m.yaml")) != identity(published)


def test_at_most_the_cap_is_read_across_git_files(tmp_path):
    files = {f"m{i}.yaml": f"base: m{i + 1}.yaml\n" for i in range(MAX_MANIFESTS)}
    files[f"m{MAX_MANIFESTS}.yaml"] = _repos("a")
    holder = make_repo(tmp_path, files)
    with pytest.raises(ManifestError, match=f"more than {MAX_MANIFESTS} manifests would be read"):
        load_git_manifest(at(holder, "m0.yaml"))
    files.pop("m0.yaml")
    shorter = make_repo(tmp_path, files, name="shorter")
    assert list(load_git_manifest(at(shorter, "m1.yaml")).repositories) == ["a"]


# --- The commit shown -------------------------------------------------------------------------


def test_the_commit_is_shown_and_follows_the_branch_the_label_does_not(tmp_path, capsys):
    holder = make_repo(tmp_path, {"p.yaml": _repos("a")})
    leaf = write(tmp_path / "m.yaml", f"base: {mapping(holder, 'p.yaml')}\n")
    label = at(holder, "p.yaml").label()

    def validated():
        assert run(tmp_path, "validate", "--manifest", "m.yaml") == 0
        line = capsys.readouterr().out.splitlines()[0]
        m = load_manifest(leaf)
        return line, m.bases, identity(at(holder, "p.yaml")), m.commits[0]

    first = validated()
    moved = commit(holder, {"p.yaml": _repos("b")})
    second = validated()
    assert first[0] == f"base: {label}  @ {first[3]}"
    assert second[0] == f"base: {label}  @ {moved}"
    assert first[1:3] == second[1:3]  # the label and the identity are the same
    assert first[3] != second[3] == moved  # the commit shown moved with the branch


def test_resolve_writes_the_commit_in_the_head_comment(tmp_path):
    holder = make_repo(tmp_path, {"m.yaml": "base: p.yaml\n", "p.yaml": _repos("a")})
    url = f"file://{holder}"
    argv = ["resolve", "--manifest", url, "--manifest-path", "m.yaml", "--out", "out"]
    assert run(tmp_path, *argv) == 0
    head = (tmp_path / "out" / "_unnamed.repos").read_text().splitlines()
    commit_read = git("rev-parse", "HEAD", cwd=holder)[:12]
    assert head[1] == f"# manifest: {at(holder).label()}  @ {commit_read}"
    assert head[2] == f"# base: {at(holder, 'p.yaml').label()}  @ {commit_read}"


def test_with_commit_leaves_a_path_as_it_is():
    assert with_commit("/x/m.yaml", None) == "/x/m.yaml"
    assert with_commit("u  v  p", "abc") == "u  v  p  @ abc"


def test_two_locations_with_one_label_keep_their_own_commits(tmp_path, monkeypatch):
    # Two urls that differ only in the password have one label once masked; each keeps the
    # commit it was read at.
    root = tmp_path / "served"
    make_repo(root, {"p.yaml": _repos("a")}, name="sys.git")
    monkeypatch.setattr(
        fetch.OpenRepo, "commit", lambda self, location: self.location.url.split("@")[0][-2:]
    )
    server = GitServer(root)
    try:
        urls = [server.url.replace("http://", f"http://u:{word}@") for word in ("p1", "p2")]
        entries = ", ".join(f"{{url: '{url}/sys.git', path: p.yaml}}" for url in urls)
        leaf = write(tmp_path / "m.yaml", f"base: [{entries}]\n")
        m = load_manifest(leaf)
    finally:
        server.close()
    assert m.bases[0] == m.bases[1]
    assert m.commits == ["p1", "p2", None]


# --- fetch_from -------------------------------------------------------------------------------


def test_fetch_from_reads_a_git_base_at_the_prefix(tmp_path):
    published = "https://example.org/team/common.git"
    mirror = tmp_path / "mirror"
    make_repo(mirror, {"p.yaml": _repos("a"), "q.yaml": "base: p.yaml\n"}, name="common.git")
    write(tmp_path / "m.yaml", f"base: {{url: '{published}', path: q.yaml}}\n")
    place = fetch_from_place(f"file://{mirror}/", "`fetch_from` in config.yaml")
    m = read_manifest("m.yaml", tmp_path, place=place)
    assert list(m.repositories) == ["a"]
    q = GitLocation(f"file://{mirror}/common.git", None, "q.yaml", published)
    # The relative base follows the repo read, and keeps the published url for identity.
    assert m.bases == [q.label().replace("q.yaml", "p.yaml"), q.label()]
    assert published in q.label()
    assert identity(q) == identity(GitLocation(published, None, "q.yaml"))


def test_fetch_from_names_each_published_repo_read_from_one_clone_by_its_own_url(tmp_path):
    # Two published repos of one name are one repo at the place, cloned once; a failure in the
    # second names its own published url, not the first's.
    first, second = "https://example.org/team/common.git", "https://example.com/other/common.git"
    mirror = tmp_path / "mirror"
    make_repo(mirror, {"p.yaml": _repos("a")}, name="common.git")
    entries = f"{{url: '{first}', path: p.yaml}}, {{url: '{second}', path: missing.yaml}}"
    write(tmp_path / "m.yaml", f"base: [{entries}]\n")
    place = fetch_from_place(f"file://{mirror}/", "`fetch_from` in config.yaml")
    with pytest.raises(ManifestError) as raised:
        read_manifest("m.yaml", tmp_path, place=place)
    said = str(raised.value)
    missing = GitLocation(f"file://{mirror}/common.git", None, "missing.yaml", second)
    assert f"base[1]: {missing.label()}: there is no file missing.yaml" in said, said
    assert first not in said


def test_fetch_from_that_gives_a_bases_repo_no_name_names_the_base(tmp_path):
    leaf = write(tmp_path / "m.yaml", "base: [{url: 'file:///srv/.git', path: p.yaml}]\n")
    place = fetch_from_place("file:///x/", "`fetch_from` in config.yaml")
    with pytest.raises(FetchFromError) as raised:
        read_manifest(str(leaf), tmp_path, place=place)
    said = str(raised.value)
    assert said.startswith(
        f"`fetch_from` in config.yaml: {leaf}: base[0]: the repo 'file:///srv/.git' gives no"
        " name to put after the prefix"
    ), said
    assert "the manifest's repo" not in said


def test_init_and_show_read_a_git_base_at_the_fetch_from_prefix(tmp_path, capsys):
    published = "https://example.org/team/common.git"
    mirror = tmp_path / "mirror"
    make_repo(mirror, {"p.yaml": _repos("a")}, name="common.git")
    # The repo `a` is fetched from the prefix too: it is there, and only there.
    make_repo(mirror, {"README": "a\n"}, name="a.git")
    write(tmp_path / "m.yaml", f"base: {{url: '{published}', path: p.yaml}}\n")
    system = tmp_path / "system"
    system.mkdir()
    argv = ["init", "../m.yaml", "--fetch-from", f"file://{mirror}/", "--yes"]
    assert run(system, *argv) == 0, capsys.readouterr().err
    out = capsys.readouterr().out
    assert f"base        file://{mirror}/common.git (fetch_from, for {published})" in out
    assert run(system, "show") == 0
    shown = capsys.readouterr().out
    assert f"(fetch_from, for {published})  (its default branch)  p.yaml  @ " in shown


@pytest.mark.parametrize("git_form", [False, True])
def test_init_says_nothing_was_set_up_when_a_bases_repo_has_no_name(tmp_path, capsys, git_form):
    text = "base: {url: 'https://example.org/.git', path: p.yaml}\n"
    write(tmp_path / "m.yaml", text)
    system = tmp_path / "system"
    system.mkdir()
    given = ["../m.yaml"]
    if git_form:  # read from the mirror, as the published repo's own manifest
        make_repo(tmp_path / "mirror", {"m.yaml": text}, name="sys.git")
        given = ["https://example.org/sys.git", "--manifest-path", "m.yaml"]
    argv = ["init", *given, "--fetch-from", f"file://{tmp_path / 'mirror'}/", "--yes"]
    assert run(system, *argv) == 1
    err = capsys.readouterr().err
    assert "gives no name to put after the prefix" in err, err
    assert err.endswith("; nothing was set up\n"), err
    assert list(system.iterdir()) == []


# --- The time limit ----------------------------------------------------------------------------


def test_a_slow_clone_of_one_repo_does_not_time_out_a_later_read_from_another(
    tmp_path, monkeypatch
):
    """Each run of git has its own limit: the repo of `m.yaml` is cloned first, two slow repos
    over ssh take most of the limit each, together more than it, and `q.yaml` is then read
    from the first clone within its own limit."""
    monkeypatch.setattr(fetch, "TIME_LIMIT", 5)
    stub = tmp_path / "slow-ssh"
    stub.write_text('#!/bin/sh\nsleep 3\nfor last; do :; done\nexec sh -c "$last"\n')
    stub.chmod(0o755)
    monkeypatch.setenv("GIT_SSH_COMMAND", str(stub))
    monkeypatch.setenv("GIT_SSH_VARIANT", "simple")
    slow = [make_repo(tmp_path, {"p.yaml": _repos(n)}, name=n) for n in ("c", "d")]
    entries = ", ".join(f"{{url: 'git@slow.example.invalid:{r}', path: p.yaml}}" for r in slow)
    holder = make_repo(tmp_path, {"m.yaml": f"base: [{entries}, q.yaml]\n", "q.yaml": _repos("q")})
    m = load_git_manifest(at(holder))
    assert list(m.repositories) == ["c", "d", "q"]


# --- Clones removed ---------------------------------------------------------------------------


def test_a_stop_signal_removes_every_open_clone(tmp_path, no_terminal, monkeypatch):
    other = make_repo(tmp_path, {"p.yaml": _repos("a")}, name="other")
    holder = make_repo(tmp_path, {"m.yaml": f"base: {mapping(other, 'p.yaml')}\n"})
    real = fetch.OpenRepo.read
    seen = []

    def read(self, location):
        seen.append(sorted(os.listdir(no_terminal)))
        if len(seen) == 2:
            raise Stopped(signal.SIGINT)
        return real(self, location)

    monkeypatch.setattr(fetch.OpenRepo, "read", read)
    with pytest.raises(Stopped):
        load_git_manifest(at(holder))
    assert len(seen[1]) == 2  # two clones were open when the run was stopped
    assert os.listdir(no_terminal) == []


def test_clones_are_removed_after_a_read(tmp_path, no_terminal):
    holder = make_repo(tmp_path, {"m.yaml": "base: p.yaml\n", "p.yaml": _repos("a")})
    load_git_manifest(at(holder))
    assert os.listdir(no_terminal) == []


# --- A run's clones, shared by its reads ---------------------------------------------------------


def test_reads_given_the_run_s_clones_clone_each_repo_once(tmp_path, no_terminal, clones):
    other = make_repo(tmp_path, {"p.yaml": _repos("a")}, name="other")
    holder = make_repo(tmp_path, {"m.yaml": f"base: {mapping(other, 'p.yaml')}\n"})
    met = []
    with fetch.Clones() as run_clones:
        base.walk_bases(at(holder), lambda entry: met.append(entry) or True, clones=run_clones)
        base.walk_bases(at(holder), lambda entry: True, clones=run_clones)
        first = load_git_manifest(at(holder), clones=run_clones)
        again = load_git_manifest(at(holder), clones=run_clones)
        assert len(os.listdir(no_terminal)) == 2  # kept open between the reads
    assert len(met) == 1
    assert first.commits == again.commits
    assert sorted(clones) == sorted([(f"file://{holder}", None), (f"file://{other}", None)])
    assert os.listdir(no_terminal) == []


def test_a_clone_that_failed_is_not_tried_again_in_the_run(tmp_path, clones):
    missing = tmp_path / "missing"
    with fetch.Clones() as run_clones:
        with pytest.raises(ManifestError) as first:
            run_clones.open(at(missing, "a.yaml"))
        with pytest.raises(ManifestError) as again:
            run_clones.open(at(missing, "b.yaml"))
    assert clones == [(f"file://{missing}", None)]
    assert str(first.value).startswith(at(missing, "a.yaml").label() + ": git could not fetch")
    assert (
        str(again.value)
        == at(missing, "b.yaml").label() + str(first.value)[len(at(missing, "a.yaml").label()) :]
    )


def test_a_stop_signal_removes_the_run_s_clones(tmp_path, no_terminal):
    holder = make_repo(tmp_path, {"m.yaml": _repos("a")})
    with pytest.raises(Stopped):
        with fetch.Clones() as run_clones:
            load_git_manifest(at(holder), clones=run_clones)
            assert len(os.listdir(no_terminal)) == 1
            raise Stopped(signal.SIGINT)
    assert os.listdir(no_terminal) == []


# --- Refusals ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "value,said",
    [
        ("https://example.org/p.yaml", "'https://example.org/p.yaml' is a URL, not a path"),
        ("{url: 'file:///x.git', path: p.yaml, branch: main}", "has a key 'branch'; a file"),
        ("{url: 'file:///x.git', path: p.yaml, 3: x}", "has a key that is not a string; a file"),
        ("{url: 'file:///x.git'}", "has no `path`"),
        ("{path: p.yaml}", "has no `url`"),
        ("{url: 'file:///x.git', path: ../p.yaml}", "base: path: '../p.yaml' has a '..' part"),
        ("{url: 'file:///x.git', path: /p.yaml}", "base: path: '/p.yaml' is absolute"),
        ("{url: 'ext::sh -c x', path: p.yaml}", "the <transport>::<address> form"),
        ("{url: 'file:///x.git', version: -x, path: p.yaml}", "base: version: '-x' starts with"),
        ("{url: 'file:///x.git', version: null, path: p.yaml}", "base: version: must be a string"),
        (
            "{url: 'file:///x.git', path: \"p\\u200b.yaml\"}",
            "base.path contains a control or invisible character",
        ),
    ],
)
def test_a_base_that_is_not_read_is_refused(tmp_path, value, said):
    leaf = write(tmp_path / "m.yaml", f"base: {value}\n" + _repos("a"))
    with pytest.raises(ManifestError) as raised:
        load_manifest(leaf)
    assert said in str(raised.value), raised.value
    assert str(raised.value).startswith(f"{leaf}: base"), raised.value


def test_a_url_in_base_says_the_url_form_is_not_read_yet(tmp_path):
    leaf = write(tmp_path / "m.yaml", "base: https://example.org/p.yaml\n" + _repos("a"))
    with pytest.raises(ManifestError, match="a URL is not read yet"):
        load_manifest(leaf)


def test_a_password_in_a_base_url_is_masked(tmp_path, capsys):
    root = tmp_path / "served"
    make_repo(root, {"p.yaml": _repos("a")}, name="sys.git")
    server = GitServer(root)
    try:
        url = server.url.replace("http://", "http://user:secret@") + "/sys.git"
        write(tmp_path / "m.yaml", f"base: {{url: '{url}', path: p.yaml}}\n")
        assert run(tmp_path, "validate", "--manifest", "m.yaml") == 0
        assert run(tmp_path, "resolve", "--manifest", "m.yaml", "--out", "out") == 0
        write(tmp_path / "m.yaml", f"base: {{url: '{url}', path: missing.yaml}}\n")
        assert run(tmp_path, "validate", "--manifest", "m.yaml") == 1
    finally:
        server.close()
    captured = capsys.readouterr()
    assert "secret" not in captured.out + captured.err
    assert "secret" not in (tmp_path / "out" / "_unnamed.repos").read_text()
    assert "base: http://***@127.0.0.1" in captured.out


# --- resolve, validate and show with the git form ---------------------------------------------


def test_validate_takes_the_git_form(tmp_path, capsys):
    holder = make_repo(tmp_path, {"sys/m.yaml": "base: p.yaml\n", "sys/p.yaml": _repos("a")})
    url = f"file://{holder}"
    argv = ["validate", "--manifest", url, "--manifest-path", "sys/m.yaml"]
    assert run(tmp_path, *argv, "--manifest-ref", "main") == 0
    out = capsys.readouterr().out.splitlines()
    commit_read = git("rev-parse", "HEAD", cwd=holder)[:12]
    assert out[0] == f"base: {url}  main  sys/p.yaml  @ {commit_read}"
    assert out[-1] == f"{url}  main  sys/m.yaml: valid"


def test_show_takes_the_git_form(tmp_path, capsys):
    holder = make_repo(tmp_path, {"m.yaml": "base: p.yaml\n" + _repos("b"), "p.yaml": _repos("a")})
    url = f"file://{holder}"
    assert run(tmp_path, "show", url, "--manifest-path", "m.yaml") == 0
    out = capsys.readouterr().out.splitlines()
    commit_read = git("rev-parse", "HEAD", cwd=holder)[:12]
    assert out[0] == f"manifest    {url}  (its default branch)  m.yaml  @ {commit_read}"
    assert out[1] == f"base        {url}  (its default branch)  p.yaml  @ {commit_read}"


def test_resolve_takes_the_git_form(tmp_path):
    holder = make_repo(tmp_path, {"m.yaml": _repos("a")})
    argv = ["resolve", "--manifest", f"file://{holder}", "--manifest-path", "m.yaml"]
    assert run(tmp_path, *argv, "--out", "out") == 0
    assert "  a:\n" in (tmp_path / "out" / "_unnamed.repos").read_text()


@pytest.mark.parametrize("command", ["resolve", "validate", "show"])
def test_the_git_options_are_refused_as_init_refuses_them(tmp_path, capsys, command):
    write(tmp_path / "m.yaml", _repos("a"))
    given = ["--manifest"] if command != "show" else []
    out = ["--out", "out"] if command == "resolve" else []
    assert run(tmp_path, command, *given, "m.yaml", "--manifest-path", "m.yaml", *out) == 1
    assert "--manifest-path is given, and the manifest m.yaml is a path on the local disk" in (
        capsys.readouterr().err
    )
    argv = [command, *given, "https://example.org/m.yaml", "--manifest-ref", "main", *out]
    assert run(tmp_path, *argv) == 1
    assert "--manifest-ref is given without --manifest-path" in capsys.readouterr().err
    argv = [command, *given, "file:///x.git", "--manifest-path", "../m.yaml", *out]
    assert run(tmp_path, *argv) == 1
    assert f"{command}: --manifest-path: '../m.yaml' has a '..' part" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("command", ["resolve", "validate", "show"])
def test_a_url_manifest_says_the_url_form_is_not_read(tmp_path, capsys, command):
    given = ["--manifest"] if command != "show" else []
    out = ["--out", "out"] if command == "resolve" else []
    assert run(tmp_path, command, *given, "https://example.org/m.yaml", *out) == 1
    err = capsys.readouterr().err
    assert re.search(r"is a URL, and this version reads a manifest given as a path", err), err
