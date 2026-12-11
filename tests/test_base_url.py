# SPDX-License-Identifier: Apache-2.0
"""A `base` that is an http(s) URL, and a manifest read from a URL that has a `base`: where each
is read (a relative `base` taken from the URL as written), what a manifest is known by (the URL
as written; each read once, a manifest that builds on itself, the cap), one fetch per URL for a
run's clones, the refusals, and `fetch_from`: a URL refused with `fallback: false`, before any
request, and read as written otherwise; add-distro's checks with a URL.

Every server is on 127.0.0.1 (``httpfiles.py``); git repos are local."""

from __future__ import annotations

import re
import textwrap
from pathlib import Path

import pytest

from helpers import git, run
from httpfiles import FileServer

from repos_manifest.add_distro import base_problems, recorded_paths
from repos_manifest.base import MAX_MANIFESTS, load_git_manifest, load_manifest, walk_bases
from repos_manifest.fetch import Clones
from repos_manifest.fetch_from import FetchFrom, FetchFromError
from repos_manifest.location import GitLocation, UrlLocation, identity
from repos_manifest.system import (
    Config,
    fetch_from_place,
    read_manifest,
    read_recorded_manifest,
)
from repos_manifest.yamlload import ManifestError

PROXIES = ("http_proxy", "https_proxy", "all_proxy", "no_proxy")
REPO = "    type: git\n    url: https://example.org/{name}.git\n"
PREFIX = "file:///srv/mirror/"


def _repos(*names):
    return "repositories:\n" + "".join(f"  {n}:\n" + REPO.format(name=n) for n in names)


@pytest.fixture(autouse=True)
def no_proxy_from_the_environment(monkeypatch):
    for name in PROXIES:
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.upper(), raising=False)


@pytest.fixture
def server():
    served = FileServer()
    yield served
    served.close()


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text))
    return path


def make_repo(root: Path, files) -> Path:
    path = root / "holder"
    path.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=path)
    for name, text in files.items():
        (path / name).write_text(text)
    git("add", "-A", cwd=path)
    git("commit", "-q", "-m", "files", cwd=path)
    return path


# --- Where a URL `base` is read ---------------------------------------------------------------


def test_a_path_manifest_builds_on_a_url(server, tmp_path):
    url = server.put("/p.yaml", _repos("a"))
    leaf = write(tmp_path / "m.yaml", f"base: {url}\n" + _repos("b"))
    m = load_manifest(leaf)
    assert m.bases == [url]
    assert sorted(m.repositories) == ["a", "b"]
    assert m.commits == [None, None]


def test_a_git_manifest_builds_on_a_url(vcs, server, tmp_path):
    url = server.put("/p.yaml", _repos("a"))
    holder = make_repo(tmp_path, {"m.yaml": f"base: {url}\n" + _repos("b")})
    m = load_git_manifest(GitLocation(f"file://{holder}", None, "m.yaml"))
    assert m.bases == [url]
    assert sorted(m.repositories) == ["a", "b"]


def test_a_url_manifest_builds_on_another_url(server, tmp_path):
    other = server.put("/other/p.yaml", _repos("a"))
    leaf = server.put("/m.yaml", f"base: {other}\n" + _repos("b"))
    m = read_manifest(UrlLocation(leaf), tmp_path)
    assert m.source == leaf
    assert m.bases == [other]


@pytest.mark.parametrize(
    "written,requested",
    [
        ("p.yaml", "/sys/dir/p.yaml"),
        ("./p.yaml", "/sys/dir/p.yaml"),
        ("../p.yaml", "/sys/p.yaml"),
        ("sub/p.yaml", "/sys/dir/sub/p.yaml"),
        ("sub/../../p.yaml", "/sys/p.yaml"),
        ("a//p.yaml", "/sys/dir/a//p.yaml"),  # as written: no folding of '//'
    ],
)
def test_a_relative_base_is_taken_from_the_directory_of_the_url(
    server, tmp_path, written, requested
):
    server.put(requested, _repos("a"))
    leaf = server.put("/sys/dir/m.yaml?x=1", f"base: '{written}'\n")
    m = read_manifest(UrlLocation(leaf), tmp_path)
    assert m.bases == [server.url + requested]
    assert server.requests[-1] == requested


@pytest.mark.parametrize(
    "written,said",
    [
        ("/p.yaml", "is an absolute path; in a manifest read from a URL"),
        ("//elsewhere.org/p.yaml", "names a host without a scheme; give the full URL"),
        ("p.yaml?v=2", "holds a '?' or a '#'"),
        ("p.yaml#x", "holds a '?' or a '#'"),
        ("../../p.yaml", "climbs above the root of the host of"),
        ("%2e%2e/p.yaml", "writes a dot as %2e; write the dots of a path plainly"),
        ("sub/%2E./p.yaml", "writes a dot as %2e"),
    ],
)
def test_a_relative_base_that_cannot_be_taken_from_a_url_is_refused(
    server, tmp_path, written, said
):
    leaf = server.put("/sys/m.yaml", f"base: '{written}'\n")
    with pytest.raises(ManifestError) as raised:
        read_manifest(UrlLocation(leaf), tmp_path)
    assert str(raised.value).startswith(f"{leaf}: base: {written!r} {said}"), raised.value
    assert server.requests == ["/sys/m.yaml"]


def test_a_relative_base_keeps_the_scheme_as_written(server, tmp_path):
    """`HTTP://` stays `HTTP://`: the URL as written is what a manifest is known by, so a base
    under it is not a second spelling of the same file (fetched twice)."""
    server.put("/sys/p.yaml", _repos("a"))
    leaf = server.put("/sys/m.yaml", "base: p.yaml\n").replace("http://", "HTTP://")
    m = read_manifest(UrlLocation(leaf), tmp_path)
    assert m.bases == [server.url.replace("http://", "HTTP://") + "/sys/p.yaml"]


def test_a_url_manifest_cannot_name_a_repo_on_the_disk(vcs, server, tmp_path):
    holder = make_repo(tmp_path, {"p.yaml": _repos("a")})
    leaf = server.put("/m.yaml", f"base: {{url: 'file://{holder}', path: p.yaml}}\n")
    with pytest.raises(ManifestError, match="is a repo on the disk; a manifest read from a URL"):
        read_manifest(UrlLocation(leaf), tmp_path)


# --- What a URL manifest is known by ----------------------------------------------------------


def test_a_redirect_does_not_change_what_a_manifest_is_known_by(server, tmp_path):
    """Named and resolved by the URL as written, not the one the server redirected to."""
    server.put("/new/p.yaml", _repos("a"))
    server.put("/old/q.yaml", _repos("b"))
    server.redirects["/old/p.yaml"] = (301, "/new/p.yaml")
    server.put("/old/m.yaml", "base: [p.yaml, q.yaml]\n")
    m = read_manifest(UrlLocation(server.url + "/old/m.yaml"), tmp_path)
    assert m.bases == [server.url + "/old/p.yaml", server.url + "/old/q.yaml"]


def test_two_spellings_of_one_url_are_two_manifests(server, tmp_path):
    server.put("/p.yaml", _repos("a"))
    port = server.server_address[1]
    leaf = write(
        tmp_path / "m.yaml",
        f"base: [http://127.0.0.1:{port}/p.yaml, http://localhost:{port}/p.yaml]\n",
    )
    assert len(load_manifest(leaf).bases) == 2
    assert server.requests == ["/p.yaml", "/p.yaml"]
    assert identity(UrlLocation("https://h/p.yaml")) != identity(UrlLocation("https://h/./p.yaml"))
    assert identity(UrlLocation("https://h/p.yaml")) != identity("https://h/p.yaml")


def test_a_chain_through_urls_that_builds_on_itself_is_an_error(server, tmp_path):
    a = server.url + "/a.yaml"
    b = server.put("/b.yaml", f"base: {a}\n")
    server.put("/a.yaml", f"base: {b}\n")
    leaf = write(tmp_path / "m.yaml", f"base: {a}\n" + _repos("x"))
    with pytest.raises(ManifestError) as raised:
        load_manifest(leaf)
    assert str(raised.value) == (
        f"{b}: base: a manifest builds on itself: {a} -> {b} -> {a}"
    ), raised.value


def test_at_most_the_cap_is_read_through_urls(server, tmp_path):
    for index in range(MAX_MANIFESTS):
        server.put(f"/p{index}.yaml", f"base: p{index + 1}.yaml\n")
    server.put(f"/p{MAX_MANIFESTS}.yaml", _repos("a"))
    leaf = write(tmp_path / "m.yaml", f"base: {server.url}/p0.yaml\n")
    with pytest.raises(ManifestError, match=f"more than {MAX_MANIFESTS} manifests would be read"):
        load_manifest(leaf)


def test_a_dead_url_is_named_under_each_manifest_naming_it_and_fetched_once(server, tmp_path):
    dead = server.url + "/dead.yaml"
    first = write(tmp_path / "one.yaml", f"base: {dead}\n")
    second = write(tmp_path / "two.yaml", f"base: [{dead}]\n")
    with Clones() as clones:
        with pytest.raises(ManifestError) as one:
            load_manifest(first, clones=clones)
        with pytest.raises(ManifestError) as two:
            load_manifest(second, clones=clones)
    assert str(one.value) == f"{first}: base: {dead}: the server answered 404 Not Found"
    assert str(two.value) == f"{second}: base[0]: {dead}: the server answered 404 Not Found"
    assert server.requests == ["/dead.yaml"]


# --- fetch_from (F6) --------------------------------------------------------------------------


def _hook(fallback: bool):
    return fetch_from_place(PREFIX, "`fetch_from` in config.yaml", fallback)


def test_the_hook_refuses_a_url_with_fallback_false_and_gives_it_back_with_true():
    url = UrlLocation("https://example.org/m.yaml")
    assert _hook(True)(url, "the manifest") is url
    with pytest.raises(FetchFromError) as raised:
        _hook(False)(url, "the manifest")
    assert str(raised.value) == (
        "the manifest: 'https://example.org/m.yaml' is a URL, and `fetch_from` in config.yaml has"
        " `fallback: false`, so nothing is read from a host the system was not told to; use the"
        " git form (a `url`, `version` and `path` mapping, fetched from the `fetch_from` place), a"
        " path, or copy the file onto the machine"
    )


def test_fallback_false_refuses_a_url_base_from_each_kind_before_any_request(vcs, server, tmp_path):
    url = server.put("/p.yaml", _repos("a"))
    leaf = write(tmp_path / "m.yaml", f"base: {url}\n")
    with pytest.raises(FetchFromError, match=f"^{re.escape(str(leaf))}: base: '{url}' is a URL"):
        load_manifest(leaf, place=_hook(False))
    with pytest.raises(FetchFromError, match="^the manifest: .* is a URL, and"):
        read_manifest(
            UrlLocation(server.put("/m.yaml", f"base: {url}\n")), tmp_path, place=_hook(False)
        )
    assert server.requests == []


def test_fallback_false_refuses_a_url_base_in_a_git_manifest(vcs, server, tmp_path):
    url = server.put("/p.yaml", _repos("a"))
    holder = make_repo(tmp_path, {"m.yaml": f"base: {url}\n"})
    with pytest.raises(FetchFromError, match="base: .* is a URL, and"):
        load_git_manifest(GitLocation(f"file://{holder}", None, "m.yaml"), place=_hook(False))
    assert server.requests == []


def test_fallback_true_and_no_fetch_from_read_a_url_as_written(server, tmp_path):
    url = server.put("/p.yaml", _repos("a"))
    leaf = server.put("/m.yaml", "base: p.yaml\n")
    for place in (_hook(True), None):
        assert read_manifest(UrlLocation(leaf), tmp_path, place=place).bases == [url]
    assert server.requests == ["/m.yaml", "/p.yaml"] * 2


def test_a_system_with_fetch_from_refuses_a_url_manifest_end_to_end(server, tmp_path, capsys):
    url = server.put("/m.yaml", _repos("a"))
    system = tmp_path / "sys"
    write(
        system / ".repos-manifest" / "config.yaml",
        f"manifest: {url}\nlayout: flat\nfetch_from:\n  prefix: {PREFIX}\n",
    )
    assert run(system, "show") == 1
    assert "is a URL, and `fetch_from` in" in capsys.readouterr().err
    write(tmp_path / "m.yaml", f"base: {url}\n")
    write(
        system / ".repos-manifest" / "config.yaml",
        f"manifest: ../m.yaml\nlayout: flat\nfetch_from:\n  prefix: {PREFIX}\n",
    )
    assert run(system, "show") == 1
    assert "../m.yaml: base: " in capsys.readouterr().err
    assert server.requests == []


def test_init_with_fetch_from_refuses_a_url_manifest(server, tmp_path, capsys):
    url = server.put("/m.yaml", _repos("a"))
    system = tmp_path / "sys"
    system.mkdir()
    assert run(system, "init", url, "--fetch-from", PREFIX, "--yes") == 1
    err = capsys.readouterr().err
    assert "is a URL, and --fetch-from has `fallback: false`" in err
    assert "nothing was set up" in err
    assert server.requests == []


# --- add-distro's checks ----------------------------------------------------------------------


def _config(manifest, fallback=None) -> Config:
    fetch_from = None if fallback is None else FetchFrom(PREFIX, fallback)
    return Config(manifest, None, [], "flat", ["jazzy"], fetch_from)


def test_the_move_check_follows_a_url_and_finds_nothing_to_move(server, tmp_path):
    url = server.put("/p.yaml", _repos("a"))
    leaf = write(tmp_path / "m.yaml", f"base: {url}\n")
    assert base_problems(str(leaf), tmp_path, [tmp_path / "src"]) == []
    assert server.requests == ["/p.yaml"]


def test_add_distros_reads_share_one_fetch_per_url_a_failure_too(server, tmp_path):
    url = server.put("/m.yaml", "base: p.yaml\n" + _repos("b"))
    server.put("/p.yaml", "base: dead.yaml\n")
    config = _config(UrlLocation(url))
    with Clones() as clones:
        recorded_paths(tmp_path, config, "jazzy", [tmp_path / "src"], clones=clones)
        recorded_paths(tmp_path, config, "jazzy", [tmp_path / "src"], clones=clones)
        for _ in range(2):
            with pytest.raises(ManifestError, match="dead.yaml: the server answered 404"):
                read_recorded_manifest(tmp_path, config, clones=clones)
    assert server.requests == ["/m.yaml", "/p.yaml", "/dead.yaml"]


@pytest.mark.parametrize("as_base", [False, True])
def test_add_distro_on_fallback_false_fetches_no_url_and_the_read_reports_it(
    server, tmp_path, as_base
):
    url = server.put("/m.yaml", _repos("a"))
    if as_base:
        write(tmp_path / "m.yaml", f"base: {url}\n")
        config = _config("m.yaml", fallback=False)
    else:
        config = _config(UrlLocation(url), fallback=False)
    with Clones() as clones:
        location, problems = recorded_paths(
            tmp_path, config, "jazzy", [tmp_path / "src"], clones=clones
        )
        assert location == config.manifest and problems == []
        with pytest.raises(FetchFromError, match="is a URL, and `fetch_from` in"):
            read_recorded_manifest(tmp_path, config, clones=clones)
    seen = []
    walk_bases(UrlLocation(url), lambda entry: seen.append(entry) or True, place=_hook(False))
    assert seen == []
    assert server.requests == []
