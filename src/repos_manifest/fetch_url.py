# SPDX-License-Identifier: Apache-2.0
"""Reading the text of a manifest from an http or https URL (``docs/design.md``, "Where the
manifest comes from").

The limits a reader applies (``docs/spec.md``, "Locations"):

- at most `SIZE_LIMIT` bytes of body: more is refused, by `Content-Length` before the body is
  read, and by counting while it is read (a body with no length, or chunked, is stopped at the
  limit and one byte);
- `TIME_LIMIT` seconds for one fetch, from the start of the request to the end of the body:
  one deadline, shared by every redirect hop and every read, and enforced by a watchdog. The
  fetch runs in a daemon worker thread (`_fetch`); the run waits for it until the deadline,
  then shuts the fetch's sockets and stops with the time-limit message, whatever the server
  is doing (headers or a chunked body sent a byte at a time, addresses that do not answer).
  The worker still opens each hop with the time left and checks the deadline between reads
  of `CHUNK` bytes. A worker blocked where nothing can wake it (the lookup of a host's name)
  is not waited for: it is a daemon, and its result is never read;
- at most `MAX_REDIRECTS` redirects, each a 301, 302, 303, 307 or 308 to an http or https URL
  that passes the check a manifest's URL passes (`location.url_problem`), checked before it is
  followed; one from https to http is refused. The redirect handler here does all of it itself, 308
  included (urllib has no 308 before Python 3.11);
- a body read only when the last answer is 200: urllib hands back any 2xx, and a 206's part
  or a 204's empty body is not the manifest.

The body is asked for with `Accept-Encoding: identity`, so the bytes counted are the manifest's,
and read whatever its `Content-Type`: a page that is not a manifest fails as one. No user name,
password, cookie or `.netrc` is sent to a server; the proxies in the environment urllib honours
(`http_proxy`, `https_proxy`, `no_proxy`) apply, and a proxy sees the URL. A proxy given with a
user name and password (`http://user:pass@proxy:3128`) is sent them, as urllib sends them, in a
`Proxy-Authorization` header: they are the environment's, for that proxy alone. A certificate is
verified as Python verifies it by default, with no switch to turn that off.

`Urls` keeps one run's reads: each URL, as written, is fetched once in the run, and a failed
fetch is not tried again in it (a dead URL costs one wait, not one per read of the chain). A
plain http URL whose host is not the local machine gets one warning on stderr, the first time
it is read in the run, and so does one that a URL on the local machine redirects to. Nothing
is kept between runs and nothing is written to the disk; a stop signal (`signals.Stopped`)
raised during a read goes up as it is and is not kept.
"""

from __future__ import annotations

import http.client
import ipaddress
import socket
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
from http import HTTPStatus
from typing import Dict, List, Optional
from urllib.parse import urlsplit

from . import __version__
from .location import UrlLocation, join_reference, url_problem, url_text_problem
from .manifest import decode_text
from .masking import mask_url, mask_urls, quoted_url, remember_url
from .yamlload import ManifestError

# The most bytes of a manifest's body that are read.
SIZE_LIMIT = 1024 * 1024
# Seconds one fetch has, redirects and body included: the same as a clone (``fetch.py``).
TIME_LIMIT = 60
# The most redirects one fetch follows.
MAX_REDIRECTS = 5
# The bytes asked for in one read of the body.
CHUNK = 64 * 1024
# The longest the waiting thread sleeps at once, so a stop signal is handled promptly.
_WAIT_SLICE = 0.1
# The name of the worker thread a fetch runs in.
_WORKER_NAME = "repos-manifest fetch"


class _Refused(Exception):
    """A fetch that is stopped, with why (the text after the URL)."""


class _Deadline:
    def __init__(self) -> None:
        self.limit = TIME_LIMIT
        self.end = time.monotonic() + self.limit

    def left(self) -> float:
        """The seconds left; `_Refused` when there are none."""
        left = self.end - time.monotonic()
        if left <= 0:
            raise _Refused(_took_too_long(self.limit))
        return left


def _took_too_long(limit: float) -> str:
    return f"took more than {limit:g} seconds to read and was stopped"


class _Redirects(urllib.request.HTTPRedirectHandler):
    """Follows a redirect by the rules above, counting the hops itself, refusing one to a URL
    the check of a manifest's URL refuses (`url_problem`: not http or https, a user name or
    password, no host, ...) and one from https to http, and opening the next hop with the time
    left of the one deadline. Nothing is sent to a refused target."""

    def __init__(
        self,
        deadline: _Deadline,
        headers: Dict[str, str],
        followed: List[str],
        sockets: Optional["_Sockets"] = None,
    ) -> None:
        super().__init__()
        self.deadline = deadline
        self.sockets = sockets
        self.headers = headers
        self.followed = followed  # each URL redirected to, in order
        self.count = 0

    def http_error_302(self, req, fp, code, msg, headers):  # noqa: D401 (urllib's name)
        fp.close()
        target = headers.get("Location")
        if target is None:
            raise _Refused(f"the server answered {code} with no `Location`")
        remember_url(target)  # before any message that quotes it
        # The `Location` as sent, before it is joined: such a target is refused, not followed
        # with a tab, a CR, a LF or white space at either end removed.
        problem = url_text_problem(target)
        if problem is not None:
            raise _Refused(f"redirected to {quoted_url(target)}, which {problem}")
        new_url = join_reference(req.full_url, target)
        if new_url is None:
            raise _Refused(
                f"redirected to {quoted_url(target)}, which climbs above the host's root"
            )
        remember_url(new_url)
        problem = url_problem(new_url)
        if problem is not None:
            raise _Refused(f"redirected to {quoted_url(new_url)}, which {problem}")
        if req.full_url.lower().startswith("https://") and new_url.lower().startswith("http://"):
            raise _Refused(f"redirect from https to http refused ({quoted_url(new_url)})")
        self.count += 1
        if self.count > MAX_REDIRECTS:
            raise _Refused(f"more than {MAX_REDIRECTS} redirects")
        left = self.deadline.left()
        if self.sockets is not None:
            self.sockets.check()  # an abandoned fetch opens no new hop
        self.followed.append(new_url)
        new = urllib.request.Request(_without_fragment(new_url), headers=self.headers, method="GET")
        # Opened here with the time left: urllib's own handler opens the next hop with the
        # first hop's timeout, which would give each hop the whole limit again.
        return self.parent.open(new, timeout=left)

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


class _Sockets:
    """The sockets one fetch opens, so the watchdog can shut them at the deadline or on a
    stop signal: a read blocked in another thread, or a TLS handshake, then returns at once.

    Each socket is kept as a duplicate of its descriptor, taken as soon as it connects: a
    shutdown through the duplicate reaches the connection itself, so it also reaches the
    handshake, during which the plain socket has handed its descriptor to the TLS socket that
    wraps it and is not yet held anywhere else. The duplicates are this object's, closed by
    `release` when the worker ends. Once the sockets are shut, the worker connects nothing more
    and follows no more redirects (`check`); a socket made after the shut is shut at once."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._open: List[socket.socket] = []
        self._shut = False

    def check(self) -> None:
        """`_Refused` once the sockets are shut: the fetch is abandoned, its result unread."""
        if self._shut:
            raise _Refused("abandoned")

    def add(self, sock: socket.socket) -> socket.socket:
        """`sock`, a duplicate of it kept here (and shut at once when the fetch is shut)."""
        kept = sock.dup()
        with self._lock:
            self._open.append(kept)
            if self._shut:
                _shut(kept)
        return sock

    def shut(self) -> None:
        with self._lock:  # held, so `release` closes no socket while it is being shut
            self._shut = True
            for sock in self._open:
                _shut(sock)

    def release(self) -> None:
        """Close the duplicates; the connections themselves are urllib's."""
        with self._lock:
            held, self._open = self._open, []
        for sock in held:
            sock.close()

    def connection(self, cls):
        """`cls` (http.client's HTTPConnection or HTTPSConnection), each socket it connects
        kept here before anything is sent on it, the TLS handshake included."""
        sockets = self

        class Kept(cls):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)

                def connect(address, timeout=socket._GLOBAL_DEFAULT_TIMEOUT, source=None):
                    sockets.check()
                    return sockets.add(_connect(address, timeout, source, sockets.check))

                self._create_connection = connect

        return Kept


def _connect(address, timeout, source_address, check) -> socket.socket:
    """`socket.create_connection` split in two: the host's name is looked up, then `check` runs
    again before any address is tried, so a worker abandoned while its lookup was blocked opens
    no connection when the answer comes late. Each address is tried in turn, each with the
    whole `timeout`, as `create_connection` tries them; the last error is raised when none
    connects."""
    host, port = address
    found = socket.getaddrinfo(host, port, 0, socket.SOCK_STREAM)
    errors: List[OSError] = []
    for family, kind, proto, _, where in found:
        check()
        sock = None
        try:
            sock = socket.socket(family, kind, proto)
            if timeout is not socket._GLOBAL_DEFAULT_TIMEOUT:
                sock.settimeout(timeout)
            if source_address:
                sock.bind(source_address)
            sock.connect(where)
            return sock
        except OSError as exc:
            errors.append(exc)
            if sock is not None:
                sock.close()
    if errors:
        raise errors[-1]
    raise OSError("getaddrinfo returns an empty list")


def _shut(sock: socket.socket) -> None:
    try:
        # A plain socket's shutdown: it wakes a blocked read without a TLS exchange.
        socket.socket.shutdown(sock, socket.SHUT_RDWR)
    except (OSError, ValueError):
        pass  # closed already, or not connected yet


class _Http(urllib.request.HTTPHandler):
    def __init__(self, sockets: _Sockets) -> None:
        super().__init__()
        self.sockets = sockets

    def do_open(self, http_class, req, **kwargs):
        return super().do_open(self.sockets.connection(http_class), req, **kwargs)


class _Https(urllib.request.HTTPSHandler):
    def __init__(self, sockets: _Sockets) -> None:
        super().__init__()
        self.sockets = sockets

    def do_open(self, http_class, req, **kwargs):
        return super().do_open(self.sockets.connection(http_class), req, **kwargs)


def _opener(
    deadline: _Deadline, headers: Dict[str, str], sockets: _Sockets, followed: List[str]
) -> urllib.request.OpenerDirector:
    """urllib's default handlers (proxies from the environment, http, https with the default
    certificate checks) with the redirect handler above, and none that sends a password. The
    http and https handlers are urllib's own, keeping each socket they open in `sockets`."""
    return urllib.request.build_opener(
        _Redirects(deadline, headers, followed, sockets), _Http(sockets), _Https(sockets)
    )


def read_url(location: UrlLocation, followed: Optional[List[str]] = None) -> str:
    """The text at `location`, fetched by the rules above, or a `ManifestError` that names the
    URL (masked) and why, with no word of who asked for it. Each URL a redirect led to is
    added to `followed`, when given, whether the fetch ends well or not."""
    url = location.url
    shown = location.label()
    try:
        data = _fetch(url, [] if followed is None else followed)
    except _Refused as exc:
        raise ManifestError(f"{shown}: {exc}") from None
    return decode_text(data, shown)


def _fetch(url: str, followed: List[str]) -> bytes:
    """The body at `url`, fetched in a worker thread the deadline is enforced on from here.
    The worker opens, follows the redirects and reads the body; this thread waits for it in
    short slices, so a stop signal is handled at once. At the deadline, or on a stop signal,
    the fetch's sockets are shut and this returns without waiting for the worker: it is a
    daemon thread, and one blocked where nothing can wake it (the lookup of a host's name)
    is left to end by itself, its result unread."""
    deadline = _Deadline()
    sockets = _Sockets()
    outcome: Dict[str, object] = {}

    def work() -> None:
        try:
            outcome["body"] = _fetch_in_worker(url, deadline, sockets, followed)
        except BaseException as exc:  # handed to the waiting thread, which raises it
            outcome["error"] = exc

    worker = threading.Thread(target=work, name=_WORKER_NAME, daemon=True)
    worker.start()
    # Set before the sockets are shut, and never after the worker has ended: once it is set,
    # what the worker hands back is not used. A shut can make a read return early, so a
    # worker that ends after the shut may hand back a body cut short.
    abandoned = False
    try:
        while worker.is_alive():
            left = deadline.end - time.monotonic()
            if left <= 0:
                break
            worker.join(min(_WAIT_SLICE, left))
    finally:
        if worker.is_alive():  # the deadline, or a stop signal raised in the join
            abandoned = True
            sockets.shut()
    # A stop signal raised in the join has gone up from the `finally` above.
    if abandoned:
        raise _Refused(_took_too_long(deadline.limit))
    if "error" in outcome:
        raise outcome["error"]  # type: ignore[misc]
    return outcome["body"]  # type: ignore[return-value]


def _fetch_in_worker(
    url: str, deadline: _Deadline, sockets: _Sockets, followed: List[str]
) -> bytes:
    headers = {"User-Agent": f"repos-manifest/{__version__}", "Accept-Encoding": "identity"}
    opener = _opener(deadline, headers, sockets, followed)
    request = urllib.request.Request(_without_fragment(url), headers=headers, method="GET")
    try:
        with opener.open(request, timeout=deadline.left()) as response:
            # urllib hands back any 2xx: a 206's part or a 204's empty body is not the manifest.
            if response.status != HTTPStatus.OK:
                raise _Refused(f"the server answered {_status(response.status)}, not 200 OK")
            length = _length(response)
            if length is not None and length > SIZE_LIMIT:
                raise _Refused(_too_large())
            chunks: List[bytes] = []
            total = 0
            while True:
                deadline.left()
                chunk = response.read1(min(CHUNK, SIZE_LIMIT + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
                if total > SIZE_LIMIT:
                    raise _Refused(_too_large())
            if length is not None and total < length:
                raise _Refused(f"its body ended after {total} of the {length} bytes sent")
    except _Refused:
        raise
    except urllib.error.HTTPError as exc:
        exc.close()
        raise _Refused(f"the server answered {_status(exc.code)}") from None
    except urllib.error.URLError as exc:
        raise _Refused(_why(exc.reason, deadline)) from None
    except (OSError, http.client.HTTPException, ValueError) as exc:
        raise _Refused(_why(exc, deadline)) from None
    finally:
        sockets.release()
    return b"".join(chunks)


def _without_fragment(url: str) -> str:
    """`url` with no `#fragment`, as it is requested: urllib leaves it out of the request
    target, except through a proxy, which is sent the whole URL. The URL as written, fragment
    and all, is the one kept and named."""
    return url.partition("#")[0]


def _length(response) -> Optional[int]:
    """The body's `Content-Length`, written in the ASCII digits 0 to 9 alone, or None: for a
    chunked body, which ignores it (as http.client does), and for one with no length or a
    length that is not a number. A length of more digits than the limit has, leading zeros
    aside, is over the limit, and is given as the limit and one byte (`int` refuses a number
    of thousands of digits)."""
    if getattr(response, "chunked", False):
        return None
    length = (response.headers.get("Content-Length") or "").strip()
    if not length or not length.isascii() or not length.isdigit():
        return None
    digits = length.lstrip("0") or "0"
    if len(digits) > len(str(SIZE_LIMIT)):
        return SIZE_LIMIT + 1
    return int(digits)


def _too_large() -> str:
    return f"is more than {SIZE_LIMIT // (1024 * 1024)} MiB ({SIZE_LIMIT} bytes); it is not read"


def _status(code: int) -> str:
    """A status as the tool names it: the code and its standard phrase (`404 Not Found`), or
    `HTTP <code>` for a code with none. The server's own reason phrase is never shown: it is
    the server's text, and could hold escape sequences for the terminal."""
    try:
        return f"{code} {HTTPStatus(code).phrase}"
    except ValueError:
        return f"HTTP {code}"


def _plain(text: str) -> str:
    """`text` with each character that is not printable ASCII escaped as `repr` would (`\\x1b`):
    text from a server or a library reaches the terminal as text, never as a control."""
    return "".join(ch if ch.isascii() and ch.isprintable() else ascii(ch)[1:-1] for ch in text)


def _why(reason: object, deadline: _Deadline) -> str:
    """Why a fetch failed, in words, from what urllib or the socket raised. Text it carries
    from elsewhere (a status line the server sent, the TLS library's words) is escaped."""
    return _plain(_why_raw(reason, deadline))


def _why_raw(reason: object, deadline: _Deadline) -> str:
    if isinstance(reason, (socket.timeout, TimeoutError)):
        return _took_too_long(deadline.limit)
    if isinstance(reason, ssl.SSLCertVerificationError):
        return f"its certificate could not be verified ({reason.verify_message or reason})"
    if isinstance(reason, ssl.SSLError):
        return f"the TLS connection failed ({reason})"
    if isinstance(reason, socket.gaierror):
        return f"its host could not be found ({reason.strerror or reason})"
    if isinstance(reason, ValueError):
        return "is not a URL that can be read"
    if isinstance(reason, OSError) and reason.strerror:
        return f"cannot be read ({reason.strerror})"
    said = mask_urls(str(reason)) if str(reason) else type(reason).__name__
    return f"cannot be read ({said})"


def _plain_http_away(url: str) -> bool:
    """An http (not https) URL whose host is not the local machine (`localhost`, 127.0.0.0/8 or
    ::1)."""
    if not url.lower().startswith("http://"):
        return False
    host = urlsplit(url).hostname or ""
    if host == "localhost":
        return False
    try:
        return not ipaddress.ip_address(host).is_loopback
    except ValueError:
        return True


class Urls:
    """The URL reads of one run: each URL, as written, fetched once, and a failure given again
    without a second fetch. The text of a failure names the URL alone; the reader puts the
    manifest that names it in front. A stop signal is not kept: the next read fetches again."""

    def __init__(self) -> None:
        self._texts: Dict[str, str] = {}
        self._failed: Dict[str, str] = {}

    def read(self, location: UrlLocation) -> str:
        url = location.url
        failure = self._failed.get(url)
        if failure is not None:
            raise ManifestError(failure)
        if url not in self._texts:
            away = _plain_http_away(url)
            if away:
                _warn_plain_http(mask_url(url))
            followed: List[str] = []
            try:
                self._texts[url] = read_url(location, followed)
            except ManifestError as exc:
                self._failed[url] = str(exc)
                raise
            finally:
                # A URL on this machine, or https, that redirected to plain http elsewhere
                # (https to http is refused, so it is one on this machine): warned once, for
                # the first such hop. A URL warned for above is not warned for again.
                hop = next((h for h in followed if _plain_http_away(h)), None)
                if hop is not None and not away:
                    _warn_plain_http(f"{mask_url(url)} redirected to {mask_url(hop)}")
        return self._texts[url]


def _warn_plain_http(shown: str) -> None:
    print(
        f"WARNING: {shown}: read over plain http, which anyone on the way can read or change;"
        " https is safer",
        file=sys.stderr,
    )
