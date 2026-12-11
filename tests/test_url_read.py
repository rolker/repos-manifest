# SPDX-License-Identifier: Apache-2.0
"""Reading a manifest from an http(s) URL (``fetch_url.py``): the size limit, the one deadline
per fetch, redirects, the refusals, one fetch per URL per run, the warning for plain http, and
`resolve`, `validate`, `show` and `init` given a URL.

Every server is on 127.0.0.1 (``httpfiles.py``); the time limits are patched down, so no test
waits long. No proxy from the environment applies unless a test sets one."""

from __future__ import annotations

import os
import signal
import socket
import ssl
import threading
import time
import urllib.error
from pathlib import Path

import pytest
import yaml

from helpers import make_remote, repo, run, write_manifest
from httpfiles import FileServer, elapsed

from repos_manifest import fetch_url
from repos_manifest.fetch_url import Urls, _plain_http_away, _Redirects, _Refused, read_url
from repos_manifest.location import UrlLocation, check_url_location
from repos_manifest.signals import Stopped, signals_end_the_run
from repos_manifest.yamlload import ManifestError

MANIFEST = "repositories:\n  a:\n    type: git\n    url: https://example.org/a.git\n"


@pytest.fixture
def server():
    served = FileServer()
    yield served
    served.close()


def _read(url: str) -> str:
    return read_url(UrlLocation(url))


def _refused(url: str) -> str:
    with pytest.raises(ManifestError) as raised:
        _read(url)
    return str(raised.value)


# --- B1: at most 1 MiB ------------------------------------------------------------------------


@pytest.mark.parametrize("how", ["length", "close", "chunked"])
def test_one_mib_is_read_and_one_byte_more_is_refused(server, how):
    limit = fetch_url.SIZE_LIMIT
    assert limit == 1024 * 1024
    assert len(_read(server.put("/full.yaml", b"a" * limit, how))) == limit
    said = _refused(server.put("/over.yaml", b"a" * (limit + 1), how))
    assert said == (
        f"{server.url}/over.yaml: is more than 1 MiB (1048576 bytes); it is not read"
    ), said


def test_a_length_over_the_limit_is_refused_before_the_body_is_read(server, monkeypatch):
    url = server.put("/big.yaml", b"a" * 10)
    server.claimed["/big.yaml"] = fetch_url.SIZE_LIMIT + 1
    read = []
    real = fetch_url.http.client.HTTPResponse.read1
    monkeypatch.setattr(
        fetch_url.http.client.HTTPResponse,
        "read1",
        lambda self, n=-1: read.append(n) or real(self, n),
    )
    assert "is more than 1 MiB" in _refused(url)
    assert read == []


def test_a_body_shorter_than_its_length_is_refused(server):
    url = server.put("/short.yaml", MANIFEST)
    server.claimed["/short.yaml"] = len(MANIFEST) + 50
    assert f"its body ended after {len(MANIFEST)} of the" in _refused(url)


def _length_of(headers, chunked=False):
    class Response:
        pass

    response = Response()
    response.headers, response.chunked = headers, chunked
    return fetch_url._length(response)


def test_only_a_length_in_ascii_digits_counts_and_a_chunked_body_has_none():
    assert _length_of({"Content-Length": " 42 "}) == 42
    assert _length_of({"Content-Length": "\u00b2"}) is None  # a superscript two: isdigit()
    assert _length_of({"Content-Length": "\u0664\u0662"}) is None  # Arabic-Indic digits
    assert _length_of({"Content-Length": "-1"}) is None
    assert _length_of({}) is None
    assert _length_of({"Content-Length": "999999"}, chunked=True) is None


def test_a_length_of_thousands_of_digits_is_over_the_limit():
    """`int` refuses a number of more than 4300 digits: such a length is over the limit."""
    limit = fetch_url.SIZE_LIMIT
    assert _length_of({"Content-Length": "9" * 5000}) == limit + 1
    assert _length_of({"Content-Length": "0" * 5000 + "42"}) == 42
    assert _length_of({"Content-Length": "1" + "0" * 7}) == limit + 1


def test_a_huge_length_sent_by_a_server_is_refused_as_too_large(server):
    url = server.put("/m.yaml", MANIFEST)
    server.raw["/m.yaml"] = (
        b"HTTP/1.1 200 OK\r\nContent-Length: " + b"9" * 5000 + b"\r\nConnection: close\r\n\r\n"
    )
    assert "is more than 1 MiB" in _refused(url)


def test_a_chunked_body_with_a_length_too_is_read_whole(server):
    """http.client ignores `Content-Length` on a chunked body, so the tool does too."""
    body = MANIFEST.encode()
    server.raw["/m.yaml"] = (
        b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nContent-Length: 99999\r\n"
        b"Connection: close\r\n\r\n%x\r\n%s\r\n0\r\n\r\n" % (len(body), body)
    )
    assert _read(server.url + "/m.yaml") == MANIFEST


# --- B2: one deadline per fetch ---------------------------------------------------------------


def test_a_dribbling_server_is_stopped_at_the_deadline(server, monkeypatch):
    monkeypatch.setattr(fetch_url, "TIME_LIMIT", 0.5)
    url = server.put("/slow.yaml", b"a" * 200, "dribble")  # 10 s at a byte each 0.05 s
    start = time.monotonic()
    said = _refused(url)
    assert said == f"{url}: took more than 0.5 seconds to read and was stopped", said
    assert elapsed(start) < 3.0


def test_a_server_that_stalls_part_way_is_stopped_at_the_deadline(server, monkeypatch):
    monkeypatch.setattr(fetch_url, "TIME_LIMIT", 1.0)
    url = server.put("/stall.yaml", b"a" * 100, "stall")
    start = time.monotonic()
    assert "took more than 1 seconds to read and was stopped" in _refused(url)
    assert elapsed(start) < 3.0


@pytest.mark.parametrize("how", ["slowheaders", "slowchunk"])
def test_a_server_that_trickles_headers_or_a_chunk_line_is_stopped_at_the_deadline(
    server, monkeypatch, how
):
    """Each byte resets a socket's timeout, and both are read inside one call of urllib's
    (the open, a chunked `read1`): the watchdog stops the fetch at the deadline all the
    same, and shuts its socket, so the server sees the client go."""
    monkeypatch.setattr(fetch_url, "TIME_LIMIT", 1.0)
    url = server.put("/slow.yaml", MANIFEST, how)
    start = time.monotonic()
    said = _refused(url)
    assert said == f"{url}: took more than 1 seconds to read and was stopped", said
    assert elapsed(start) < 3.0


def test_a_fetch_blocked_where_nothing_wakes_it_is_not_waited_for(monkeypatch):
    """The lookup of a host's name cannot be interrupted: the run stops at the deadline and
    leaves the daemon worker to end by itself."""
    monkeypatch.setattr(fetch_url, "TIME_LIMIT", 0.5)
    release = threading.Event()

    def lookup(*args, **kwargs):
        release.wait(30)
        raise socket.gaierror(socket.EAI_NONAME, "Name or service not known")

    monkeypatch.setattr(socket, "getaddrinfo", lookup)
    start = time.monotonic()
    try:
        said = _refused("http://slow-lookup.invalid/m.yaml")
    finally:
        release.set()
    assert said.endswith(": took more than 0.5 seconds to read and was stopped"), said
    assert elapsed(start) < 3.0


def test_a_body_handed_back_after_the_sockets_are_shut_is_not_used(monkeypatch):
    """A shut makes a blocked read return early, so a worker that ends after the shut may
    hand back a body cut short: it is refused with the time limit, not read as the manifest.
    The order is forced: the worker ends only once the sockets are shut, and the shut waits
    for it to end before the waiting thread looks."""
    monkeypatch.setattr(fetch_url, "TIME_LIMIT", 0.2)
    shut_done = threading.Event()

    def worker(url, deadline, sockets, followed):
        assert shut_done.wait(30)
        return MANIFEST.encode()[:20]  # what a read cut short by the shut would give

    real_shut = fetch_url._Sockets.shut

    def shut_then_let_the_worker_end(self):
        real_shut(self)
        shut_done.set()
        for thread in threading.enumerate():
            if thread.name == fetch_url._WORKER_NAME:
                thread.join(30)
                assert not thread.is_alive()

    monkeypatch.setattr(fetch_url, "_fetch_in_worker", worker)
    monkeypatch.setattr(fetch_url._Sockets, "shut", shut_then_let_the_worker_end)
    said = _refused("http://127.0.0.1:9/m.yaml")
    assert shut_done.is_set()
    assert said == "http://127.0.0.1:9/m.yaml: took more than 0.2 seconds to read and was stopped"


def test_a_stop_signal_during_a_fetch_stops_it_promptly(server, monkeypatch):
    """The run waits for the worker in short slices, so SIGINT is handled within one slice;
    the fetch's socket is shut on the way out."""
    monkeypatch.setattr(fetch_url, "TIME_LIMIT", 30)
    url = server.put("/slow.yaml", MANIFEST, "slowheaders")
    timer = threading.Timer(0.3, os.kill, (os.getpid(), signal.SIGINT))
    start = time.monotonic()
    with signals_end_the_run():
        timer.start()
        try:
            with pytest.raises(Stopped):
                _read(url)
        finally:
            timer.cancel()
    assert elapsed(start) < 5.0


def _worker_threads():
    return [t for t in threading.enumerate() if t.name == fetch_url._WORKER_NAME]


def test_a_stop_signal_reaches_a_tls_handshake(monkeypatch):
    """A server that accepts and never answers the handshake: on a stop signal the shut
    reaches the handshake through the socket kept when it connected, so the worker ends at
    once, not when its 30 s socket timeout runs out."""
    monkeypatch.setattr(fetch_url, "TIME_LIMIT", 30)
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    url = f"https://127.0.0.1:{listener.getsockname()[1]}/m.yaml"
    before = set(_worker_threads())
    timer = threading.Timer(0.3, os.kill, (os.getpid(), signal.SIGINT))
    try:
        with signals_end_the_run():
            timer.start()
            try:
                with pytest.raises(Stopped):
                    _read(url)
            finally:
                timer.cancel()
        workers = [t for t in _worker_threads() if t not in before]
        for worker in workers:
            worker.join(10)
        assert workers and not any(worker.is_alive() for worker in workers)
    finally:
        listener.close()


def test_an_abandoned_fetch_connects_nothing_and_follows_no_redirect(monkeypatch):
    made = []
    monkeypatch.setattr(socket, "create_connection", lambda *a, **k: made.append(a))
    sockets = fetch_url._Sockets()
    sockets.shut()
    connection = sockets.connection(fetch_url.http.client.HTTPConnection)("127.0.0.1", 9)
    with pytest.raises(_Refused):
        connection.connect()
    assert made == []
    with pytest.raises(_Refused):
        _redirect("http://example.org/a.yaml", "/b.yaml", sockets=sockets)


def test_a_lookup_that_answers_after_the_fetch_is_abandoned_connects_nothing(monkeypatch):
    """The name is looked up first and the check runs again after it: a worker abandoned while
    its lookup was blocked makes no connection when the answer comes late."""
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    listener.settimeout(0.5)
    port = listener.getsockname()[1]
    sockets = fetch_url._Sockets()
    real_lookup = socket.getaddrinfo

    def late_lookup(*args, **kwargs):
        sockets.shut()  # the watchdog gives up while the lookup is blocked
        return real_lookup(*args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", late_lookup)
    try:
        connection = sockets.connection(fetch_url.http.client.HTTPConnection)("127.0.0.1", port)
        with pytest.raises(_Refused):
            connection.connect()
        with pytest.raises(socket.timeout):
            listener.accept()
    finally:
        listener.close()


def test_each_address_of_a_host_is_tried_with_the_whole_timeout(monkeypatch):
    """As `create_connection` does: the first address refuses, the second connects; each
    socket is given the timeout."""
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    dead = socket.socket()
    dead.bind(("127.0.0.1", 0))  # bound and not listening: a connection to it is refused
    addresses = [dead.getsockname(), listener.getsockname()]
    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", a) for a in addresses],
    )
    timeouts = []
    real_settimeout = socket.socket.settimeout
    monkeypatch.setattr(
        socket.socket, "settimeout", lambda self, t: (timeouts.append(t), real_settimeout(self, t))
    )
    try:
        sock = fetch_url._connect(("example.invalid", 80), 7.0, None, lambda: None)
        assert sock.getpeername() == listener.getsockname()
        sock.close()
        assert timeouts == [7.0, 7.0]
        addresses.pop()
        with pytest.raises(ConnectionRefusedError):
            fetch_url._connect(("example.invalid", 80), 7.0, None, lambda: None)
    finally:
        listener.close()
        dead.close()


def test_every_redirect_hop_shares_the_one_deadline(server, monkeypatch):
    """The first hop takes most of the limit; the second stalls. It ends at the deadline (3 s),
    not a whole limit after the second hop opened (5.5 s)."""
    monkeypatch.setattr(fetch_url, "TIME_LIMIT", 3.0)
    server.put("/end.yaml", MANIFEST)
    server.redirects["/start.yaml"] = (302, "/end.yaml")
    server.delays["/start.yaml"] = 2.5
    server.delays["/end.yaml"] = 30
    start = time.monotonic()
    assert "took more than 3 seconds" in _refused(server.url + "/start.yaml")
    assert server.requests == ["/start.yaml", "/end.yaml"]
    assert elapsed(start) < 5.0


def test_no_hop_opens_when_no_time_is_left(server, monkeypatch):
    monkeypatch.setattr(fetch_url, "TIME_LIMIT", 0.3)
    server.put("/end.yaml", MANIFEST)
    server.redirects["/start.yaml"] = (302, "/end.yaml")
    server.delays["/start.yaml"] = 0.5
    assert "took more than 0.3 seconds" in _refused(server.url + "/start.yaml")
    assert server.requests == ["/start.yaml"]


# --- B3: redirects ----------------------------------------------------------------------------


@pytest.mark.parametrize("code", [301, 302, 303, 307, 308])
def test_each_redirect_status_is_followed(server, code):
    """308 too, which urllib on Python 3.10 does not follow by itself."""
    server.put("/end.yaml", MANIFEST)
    server.redirects["/start.yaml"] = (code, "/end.yaml")
    assert _read(server.url + "/start.yaml") == MANIFEST


def _chain(server, hops: int) -> str:
    server.put(f"/hop{hops}.yaml", MANIFEST)
    for index in range(hops):
        server.redirects[f"/hop{index}.yaml"] = (302, f"/hop{index + 1}.yaml")
    return server.url + "/hop0.yaml"


def test_five_redirects_are_followed(server):
    assert _read(_chain(server, 5)) == MANIFEST


def test_a_sixth_redirect_is_refused(server):
    url = _chain(server, 6)
    assert _refused(url) == f"{url}: more than 5 redirects"
    assert len(server.requests) == 6


def test_a_redirect_loop_is_stopped_by_the_count(server):
    server.redirects["/loop.yaml"] = (301, "/loop.yaml")
    assert _refused(server.url + "/loop.yaml").endswith(": more than 5 redirects")


@pytest.mark.parametrize("target", ["ftp://127.0.0.1/m.yaml", "file:///etc/passwd"])
def test_a_redirect_to_a_url_that_is_not_http_is_refused(server, target):
    server.redirects["/start.yaml"] = (302, target)
    said = _refused(server.url + "/start.yaml")
    assert said.endswith(f"redirected to {target!r}, which is not an http or https URL"), said


@pytest.mark.parametrize(
    "target,said,hidden",
    [
        ("http://user:s3cret@{host}/end.yaml", "holds a user name or a password", "s3cret"),
        ("http://user@{host}/end.yaml", "holds a user name or a password", "user@"),
        ("http://{host}x/end.yaml", "is not a URL that can be read", None),
        ("/caf\u00e9.yaml", "holds a character that is not ASCII", None),
        ("/a\x1b[2J.yaml", "holds a control or invisible character", "\x1b"),
        ("/a\t.yaml", "holds a control or invisible character", "\t"),
        ("/end.yaml ", "holds white space", None),
    ],
)
def test_a_redirect_target_is_checked_as_a_manifests_url_before_it_is_followed(
    server, target, said, hidden
):
    """The check a manifest's URL passes: a password in a `Location` goes to no resolver,
    proxy or server, and no second request is made."""
    server.put("/end.yaml", MANIFEST)
    host = server.url[len("http://") :]
    server.redirects["/start.yaml"] = (302, target.format(host=host))
    message = _refused(server.url + "/start.yaml")
    assert f", which {said}" in message, message
    assert "redirected to " in message
    if hidden is not None:
        assert hidden not in message
    assert server.requests == ["/start.yaml"]


class _Parent:
    def __init__(self):
        self.opened = []

    def open(self, request, timeout):
        self.opened.append((request.full_url, timeout))
        return "opened"


class _Request:
    def __init__(self, url):
        self.full_url = url


class _Body:
    def close(self):
        pass


def _redirect(source, target, limit=60.0, sockets=None):
    deadline = fetch_url._Deadline()
    deadline.limit, deadline.end = limit, time.monotonic() + limit
    handler = _Redirects(deadline, {}, [], sockets)
    handler.parent = _Parent()
    result = handler.http_error_302(_Request(source), _Body(), 302, "Found", {"Location": target})
    return result, handler.parent.opened


def test_https_to_http_is_refused_and_http_to_https_followed():
    with pytest.raises(_Refused, match="redirect from https to http refused"):
        _redirect("https://example.org/m.yaml", "http://example.org/m.yaml")
    result, opened = _redirect("http://example.org/m.yaml", "https://example.org/m.yaml")
    assert result == "opened"
    assert opened[0][0] == "https://example.org/m.yaml"


@pytest.mark.parametrize(
    "target,said",
    [
        ("/b\r\n.yaml", "holds a control or invisible character"),
        ("/b\n.yaml", "holds a control or invisible character"),
        ("https://example.org/b\t.yaml", "holds a control or invisible character"),
        (" /b.yaml", "holds white space"),
        ("/b.yaml\t", "holds a control or invisible character"),
    ],
)
def test_a_location_is_checked_as_sent_before_urljoin_drops_characters(target, said):
    """`urljoin` drops a tab, a CR and a LF, and white space at either end: the target is
    refused as sent, not followed with them removed."""
    with pytest.raises(_Refused, match=said):
        _redirect("https://example.org/a.yaml", target)


def test_a_relative_location_keeps_empty_segments_as_a_relative_base_does(server):
    """`urljoin` would give `/dir/b.yaml`; RFC 3986, as `resolve_relative_url` reads it, keeps
    the empty segment."""
    server.put("/dir//b.yaml", MANIFEST)
    server.redirects["/dir//m.yaml"] = (302, "b.yaml")
    assert _read(server.url + "/dir//m.yaml") == MANIFEST
    assert server.requests == ["/dir//m.yaml", "/dir//b.yaml"]


@pytest.mark.parametrize(
    "target,joined",
    [
        ("../b.yaml", "https://example.org/dir/b.yaml"),
        ("/x//b.yaml", "https://example.org/x//b.yaml"),
        ("?v=2", "https://example.org/dir//m.yaml?v=2"),
        ("//other.example/b.yaml", "https://other.example/b.yaml"),
        ("https://other.example/a/../b.yaml", "https://other.example/a/../b.yaml"),
    ],
)
def test_a_location_is_joined_by_rfc_3986_and_an_absolute_one_taken_as_it_is(target, joined):
    _, opened = _redirect("https://example.org/dir//m.yaml", target)
    assert opened[0][0] == joined


def test_a_relative_location_that_climbs_above_the_root_is_refused():
    with pytest.raises(_Refused, match="climbs above the host's root"):
        _redirect("https://example.org/a/m.yaml", "../../b.yaml")


def test_a_hop_opens_with_the_time_left_not_the_first_hops_timeout():
    _, opened = _redirect("https://example.org/a.yaml", "/b.yaml", limit=5.0)
    assert opened[0][0] == "https://example.org/b.yaml"
    assert 4.0 < opened[0][1] <= 5.0


# --- What is refused and what is read ---------------------------------------------------------


def test_a_status_that_is_not_success_is_an_error_naming_it(server):
    assert _refused(server.url + "/missing.yaml") == (
        f"{server.url}/missing.yaml: the server answered 404 Not Found"
    )


@pytest.mark.parametrize(
    "code,said", [(404, "404 Not Found"), (503, "503 Service Unavailable"), (599, "HTTP 599")]
)
def test_the_servers_reason_phrase_is_never_shown(server, code, said):
    """Its own words could hold escape sequences for the terminal: the standard phrase is
    shown, or the code alone."""
    server.statuses["/m.yaml"] = (code, "Gone\x1b[2J\x1b]0;owned\x07 away")
    message = _refused(server.url + "/m.yaml")
    assert message == f"{server.url}/m.yaml: the server answered {said}", message


@pytest.mark.parametrize(
    "code,said", [(204, "204 No Content"), (206, "206 Partial Content"), (299, "HTTP 299")]
)
def test_a_success_other_than_200_is_refused_before_its_body_is_read(server, code, said):
    """urllib hands back any 2xx; a 206's part (its length is the part's) or a 204's empty
    body is not the manifest."""
    body = MANIFEST[:20].encode()
    server.raw["/m.yaml"] = (
        f"HTTP/1.1 {code} Whatever\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n"
    ).encode() + body
    message = _refused(server.url + "/m.yaml")
    assert message == f"{server.url}/m.yaml: the server answered {said}, not 200 OK", message


def test_text_a_server_sent_in_a_failure_is_escaped(server):
    server.raw["/m.yaml"] = b"\x1b[2Jnot a status line\r\n\r\n"
    message = _refused(server.url + "/m.yaml")
    assert "\x1b" not in message and "\\x1b[2Jnot a status line" in message, message


def test_a_body_that_is_not_utf8_is_refused(server):
    url = server.put("/latin.yaml", b"# caf\xe9\n" + MANIFEST.encode())
    assert _refused(url) == f"{url}: cannot be read as UTF-8 text"


def test_a_page_of_any_content_type_is_read(server, tmp_path, capsys):
    """F7: the body is read whatever its type; a page that is a manifest is one."""
    url = server.put("/page.html", MANIFEST)
    server.types["/page.html"] = "text/html"
    assert run(tmp_path, "validate", "--manifest", url) == 0
    assert capsys.readouterr().out.endswith(f"{url}: valid\n")


def test_a_page_that_is_not_a_manifest_fails_naming_the_url(server, tmp_path, capsys):
    url = server.put("/page.html", "<html><body>Sign in</body></html>\n")
    server.types["/page.html"] = "text/html"
    assert run(tmp_path, "validate", "--manifest", url) == 1
    assert url in capsys.readouterr().err


def test_the_request_asks_for_the_bytes_as_they_are(server):
    _read(server.put("/m.yaml", MANIFEST))
    sent = {name.lower(): value for name, value in server.headers[0].items()}
    assert sent["accept-encoding"] == "identity"
    assert sent["user-agent"].startswith("repos-manifest/")
    assert "authorization" not in sent and "cookie" not in sent


@pytest.mark.parametrize(
    "url,said",
    [
        ("ftp://example.org/m.yaml", "is not an http or https URL"),
        ("file:///etc/m.yaml", "is not an http or https URL"),
        ("https:///m.yaml", "has no host"),
        ("https://example.org/a b.yaml", "holds white space"),
        ("https://example.org:x/m.yaml", "is not a URL that can be read"),
        ("https://example.org/m\u200b.yaml", "holds a control or invisible character"),
        ("https://example.org/caf\u00e9.yaml", "holds a character that is not ASCII"),
        ("https://b\u00fccher.example/m.yaml", "holds a character that is not ASCII"),
    ],
)
def test_a_url_that_cannot_be_read_is_refused_before_any_request(url, said):
    with pytest.raises(ManifestError, match=said):
        check_url_location(url, "here")


# --- F1: no credentials -----------------------------------------------------------------------


@pytest.mark.parametrize("userinfo", ["user:s3cret@", "user@"])
@pytest.mark.parametrize("command", ["validate", "base"])
def test_a_url_with_a_user_or_password_is_refused_before_any_request(
    server, tmp_path, capsys, userinfo, command
):
    url = server.put("/m.yaml", MANIFEST).replace("http://", f"http://{userinfo}")
    if command == "base":
        (tmp_path / "m.yaml").write_text(f"base: {url}\n")
        argv = ["validate", "--manifest", "m.yaml"]
    else:
        argv = ["validate", "--manifest", url]
    assert run(tmp_path, *argv) == 1
    err = capsys.readouterr().err
    assert "holds a user name or a password" in err
    assert "a file in a git repo" in err and "or from a path" in err
    assert "s3cret" not in err and "user@" not in err
    assert server.requests == []


# --- One fetch per URL per run ----------------------------------------------------------------


def test_a_url_is_fetched_once_per_run_and_a_failure_once_too(server):
    urls = Urls()
    url = server.put("/m.yaml", MANIFEST)
    assert urls.read(UrlLocation(url)) == urls.read(UrlLocation(url)) == MANIFEST
    dead = UrlLocation(server.url + "/dead.yaml")
    for _ in range(2):
        with pytest.raises(ManifestError, match="answered 404"):
            urls.read(dead)
    assert server.requests == ["/m.yaml", "/dead.yaml"]


def test_a_stop_signal_is_not_kept(server, monkeypatch):
    urls = Urls()
    url = server.put("/m.yaml", MANIFEST)
    real = fetch_url.read_url
    calls = []

    def stopped_once(location, followed=None):
        calls.append(location.url)
        if len(calls) == 1:
            raise Stopped(2)
        return real(location, followed)

    monkeypatch.setattr(fetch_url, "read_url", stopped_once)
    with pytest.raises(Stopped):
        urls.read(UrlLocation(url))
    assert urls.read(UrlLocation(url)) == MANIFEST
    assert server.requests == ["/m.yaml"]


def test_a_read_through_urls_stopped_by_the_watchdog_is_kept_as_a_failure(server, monkeypatch):
    """The watchdog runs under `Urls`: the time limit is a failure, kept for the run."""
    monkeypatch.setattr(fetch_url, "TIME_LIMIT", 0.5)
    url = server.put("/slow.yaml", MANIFEST, "slowheaders")
    urls = Urls()
    for _ in range(2):
        with pytest.raises(ManifestError) as raised:
            urls.read(UrlLocation(url))
        assert str(raised.value) == f"{url}: took more than 0.5 seconds to read and was stopped"
    assert server.requests == ["/slow.yaml"]


def test_a_stop_signal_through_urls_and_the_watchdog_is_not_kept(server, monkeypatch):
    """A stop signal handled by the watchdog goes up through `Urls` and is not kept: the next
    read fetches again."""
    monkeypatch.setattr(fetch_url, "TIME_LIMIT", 30)
    url = server.put("/m.yaml", MANIFEST, "slowheaders")
    urls = Urls()
    timer = threading.Timer(0.3, os.kill, (os.getpid(), signal.SIGINT))
    with signals_end_the_run():
        timer.start()
        try:
            with pytest.raises(Stopped):
                urls.read(UrlLocation(url))
        finally:
            timer.cancel()
    server.how["/m.yaml"] = "length"
    assert urls.read(UrlLocation(url)) == MANIFEST
    assert server.requests == ["/m.yaml", "/m.yaml"]


def test_each_run_fetches_again_and_keeps_nothing(server, tmp_path):
    """F3: nothing is kept between runs."""
    url = server.put("/m.yaml", MANIFEST)
    for _ in range(2):
        assert run(tmp_path, "validate", "--manifest", url) == 0
    assert server.requests == ["/m.yaml", "/m.yaml"]
    assert os.listdir(tmp_path) == []


def test_a_chain_naming_one_url_twice_fetches_it_once(server, tmp_path):
    shared = server.put("/p.yaml", MANIFEST)
    server.put("/q.yaml", f"base: {shared}\n")
    (tmp_path / "m.yaml").write_text(f"base: [{server.url}/q.yaml, {shared}]\n")
    assert run(tmp_path, "validate", "--manifest", "m.yaml") == 0
    assert server.requests == ["/q.yaml", "/p.yaml"]


# --- F5: plain http ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "url,away",
    [
        ("http://example.org/m.yaml", True),
        ("http://10.0.0.1/m.yaml", True),
        ("HTTP://Example.org/m.yaml", True),
        ("http://127.0.0.1:8000/m.yaml", False),
        ("http://127.1.2.3/m.yaml", False),
        ("http://localhost/m.yaml", False),
        ("http://[::1]/m.yaml", False),
        ("https://example.org/m.yaml", False),
    ],
)
def test_plain_http_away_from_the_machine_is_told_apart(url, away):
    assert _plain_http_away(url) is away


def test_plain_http_away_from_the_machine_warns_once_per_url(monkeypatch, capsys):
    monkeypatch.setattr(fetch_url, "read_url", lambda location, followed=None: MANIFEST)
    urls = Urls()
    for url in ["http://example.org/m.yaml"] * 2 + ["https://example.org/m.yaml"]:
        urls.read(UrlLocation(url))
    lines = capsys.readouterr().err.splitlines()
    assert lines == [
        "WARNING: http://example.org/m.yaml: read over plain http, which anyone on the way can"
        " read or change; https is safer"
    ]


def test_plain_http_on_the_machine_does_not_warn(server, capsys):
    Urls().read(UrlLocation(server.put("/m.yaml", MANIFEST)))
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("fails", [False, True])
def test_a_redirect_from_this_machine_to_plain_http_elsewhere_warns_once(
    monkeypatch, capsys, fails
):
    """The URL as written is on the machine, so it gets no warning of its own; the hop it led
    to does, whether the read then ends well or not."""

    def redirected(location, followed=None):
        followed.extend(["http://127.0.0.1/b.yaml", "http://example.org/m.yaml"])
        if fails:
            raise ManifestError(f"{location.url}: the server answered 404 Not Found")
        return MANIFEST

    monkeypatch.setattr(fetch_url, "read_url", redirected)
    urls = Urls()
    for _ in range(2):
        try:
            urls.read(UrlLocation("http://127.0.0.1:8000/m.yaml"))
        except ManifestError:
            assert fails
    assert capsys.readouterr().err.splitlines() == [
        "WARNING: http://127.0.0.1:8000/m.yaml redirected to http://example.org/m.yaml: read"
        " over plain http, which anyone on the way can read or change; https is safer"
    ]


def test_a_redirect_is_recorded_for_the_warning(server):
    server.put("/end.yaml", MANIFEST)
    server.redirects["/start.yaml"] = (302, "/end.yaml")
    followed = []
    assert read_url(UrlLocation(server.url + "/start.yaml"), followed) == MANIFEST
    assert followed == [server.url + "/end.yaml"]


# --- F2: proxies; F4: certificates ------------------------------------------------------------


def test_the_proxy_in_the_environment_is_used_and_no_proxy_bypasses_it(server, monkeypatch):
    proxy = FileServer()
    try:
        proxy.put("http://example.invalid/m.yaml", MANIFEST)
        monkeypatch.setenv("http_proxy", proxy.url)
        assert _read("http://example.invalid/m.yaml") == MANIFEST
        assert proxy.requests == ["http://example.invalid/m.yaml"]
        monkeypatch.setenv("no_proxy", "127.0.0.1")
        assert _read(server.put("/m.yaml", MANIFEST)) == MANIFEST
        assert server.requests == ["/m.yaml"]
        assert len(proxy.requests) == 1
    finally:
        proxy.close()


def test_a_fragment_is_not_requested_even_through_a_proxy(monkeypatch):
    """urllib sends a proxy the whole URL, fragment included: it is left out of the first hop
    and of each redirect, and kept in the URL as written."""
    proxy = FileServer()
    try:
        proxy.redirects["http://example.invalid/a.yaml"] = (302, "/b.yaml#part")
        proxy.put("http://example.invalid/b.yaml", MANIFEST)
        monkeypatch.setenv("http_proxy", proxy.url)
        monkeypatch.delenv("no_proxy", raising=False)
        followed = []
        location = UrlLocation("http://example.invalid/a.yaml#top")
        assert read_url(location, followed) == MANIFEST
        assert proxy.requests == ["http://example.invalid/a.yaml", "http://example.invalid/b.yaml"]
        assert followed == ["http://example.invalid/b.yaml#part"]
        proxy.statuses["http://example.invalid/c.yaml"] = (404, "Not Found")
        said = _refused("http://example.invalid/c.yaml#top")
        assert said == "http://example.invalid/c.yaml#top: the server answered 404 Not Found"
    finally:
        proxy.close()


def test_a_certificate_that_fails_is_an_error_naming_the_url(monkeypatch):
    class Failing:
        def open(self, request, timeout):
            failure = ssl.SSLCertVerificationError(1, "certificate verify failed")
            failure.verify_message = "self-signed certificate"
            raise urllib.error.URLError(failure)

    monkeypatch.setattr(fetch_url, "_opener", lambda *args: Failing())
    assert _refused("https://example.org/m.yaml") == (
        "https://example.org/m.yaml: its certificate could not be verified (self-signed"
        " certificate)"
    )


def test_no_option_turns_the_certificate_check_off(tmp_path, capsys):
    for command in ("resolve", "validate", "show", "init"):
        with pytest.raises(SystemExit):
            run(tmp_path, command, "--help")
        said = capsys.readouterr().out.lower()
        for word in ("insecure", "no-verify", "cacert", "ca-bundle", "certificate"):
            assert word not in said


def test_a_failure_with_no_words_is_named_by_its_kind():
    """An exception is true whatever its text: an empty one is named by its class."""
    deadline = fetch_url._Deadline()
    silent = fetch_url.http.client.RemoteDisconnected()
    assert fetch_url._why(silent, deadline) == "cannot be read (RemoteDisconnected)"
    assert fetch_url._why("no route", deadline) == "cannot be read (no route)"


def test_a_host_that_is_not_found_is_an_error_naming_the_url(monkeypatch):
    def unknown(*args, **kwargs):
        raise socket.gaierror(socket.EAI_NONAME, "Name or service not known")

    monkeypatch.setattr(socket, "getaddrinfo", unknown)
    said = _refused("http://nowhere.invalid/m.yaml")
    assert said.startswith("http://nowhere.invalid/m.yaml: its host could not be found"), said


# --- The commands -----------------------------------------------------------------------------


def test_validate_resolve_and_show_take_a_url(server, tmp_path, capsys):
    server.put("/sys/p.yaml", MANIFEST)
    url = server.put("/sys/m.yaml", "base: p.yaml\nrepositories:\n  b: {type: git, url: /b}\n")
    assert run(tmp_path, "validate", "--manifest", url) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == f"base: {server.url}/sys/p.yaml"
    assert out[-1] == f"{url}: valid"
    assert run(tmp_path, "resolve", "--manifest", url, "--out", "out") == 0
    written = (tmp_path / "out" / "_unnamed.repos").read_text()
    assert "  a:\n" in written and "  b:\n" in written
    assert url in written
    capsys.readouterr()
    assert run(tmp_path, "show", url) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == f"manifest    {url}"
    assert out[1] == f"base        {server.url}/sys/p.yaml"


@pytest.mark.parametrize("command", ["resolve", "validate", "show"])
def test_a_url_with_manifest_ref_alone_is_not_the_git_form(tmp_path, capsys, command):
    given = ["--manifest"] if command != "show" else []
    out = ["--out", "out"] if command == "resolve" else []
    argv = [command, *given, "https://example.org/m.yaml", "--manifest-ref", "main", *out]
    assert run(tmp_path, *argv) == 1
    assert "--manifest-ref is given without --manifest-path" in capsys.readouterr().err


def test_init_records_a_url_and_sync_status_and_show_read_it(vcs, server, tmp_path, capsys):
    remote = make_remote(tmp_path / "remotes", "a")
    data = {"format": 1, "repositories": {"a": repo(remote)}}
    text = yaml.safe_dump(write_and_read(tmp_path, data))
    url = server.put("/m.yaml", text)
    system = tmp_path / "sys"
    system.mkdir()
    assert run(system, "init", url, "--yes") == 0
    config = yaml.safe_load((system / ".repos-manifest" / "config.yaml").read_text())
    assert config["manifest"] == url
    assert (system / "src" / "a").is_dir()
    assert run(system, "sync") == 0
    capsys.readouterr()
    assert run(system, "status", "--json") == 0
    assert '"manifest": "' + url + '"' in capsys.readouterr().out
    assert run(system, "show") == 0
    assert capsys.readouterr().out.startswith(f"manifest    {url}\n")
    assert server.requests == ["/m.yaml"] * 4


def write_and_read(tmp_path: Path, data: dict) -> dict:
    return yaml.safe_load(write_manifest(tmp_path / "written.yaml", data).read_text())
