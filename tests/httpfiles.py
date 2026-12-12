# SPDX-License-Identifier: Apache-2.0
"""A server on 127.0.0.1 for the tests that read a manifest from an http URL: it serves files
from a mapping, each in one of several ways (with a length, with none, chunked, a byte at a
time, stalling part way, the headers or a chunk-size line a byte at a time), answers a
redirect or a status where asked, and counts every request. Imported by the tests, not
collected. No test reaches the network."""

from __future__ import annotations

import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Dict, List, Tuple


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):  # quiet
        pass

    def do_GET(self):  # noqa: N802 (the name http.server calls)
        server: FileServer = self.server  # type: ignore[assignment]
        self.close_connection = True
        path = self.path
        server.requests.append(path)
        server.headers.append(dict(self.headers))
        if path in server.delays:
            server.release.wait(server.delays[path])
        if path in server.statuses:
            code, reason = server.statuses[path]
            self.wfile.write(f"HTTP/1.1 {code} {reason}\r\n".encode("latin-1"))
            self.wfile.write(b"Content-Length: 0\r\nConnection: close\r\n\r\n")
            return
        if path in server.raw:
            self.wfile.write(server.raw[path])
            return
        if path in server.redirects:
            code, target = server.redirects[path]
            self.send_response(code)
            self.send_header("Location", target)
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()
            return
        body = server.files.get(path)
        if body is None:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()
            return
        how = server.how.get(path, "length")
        if how == "slowheaders":  # the status line and the headers a byte at a time, forever
            head = b"HTTP/1.1 200 OK\r\nX-Pad: " + b"a" * 100_000
            self._trickle(head, server)
            return
        if how == "slowchunk":  # a chunk-size line a byte at a time (its extension), forever
            self.wfile.write(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n")
            self._trickle(b"5;x=" + b"a" * 60_000, server)
            return
        self.send_response(200)
        self.send_header("Content-Type", server.types.get(path, "application/yaml"))
        self.send_header("Connection", "close")
        if how == "chunked":
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for start in range(0, len(body), 4096):
                piece = body[start : start + 4096]
                self.wfile.write(b"%x\r\n%s\r\n" % (len(piece), piece))
            self.wfile.write(b"0\r\n\r\n")
            return
        if how == "close":  # no length: the body ends when the connection does
            self.end_headers()
            self.wfile.write(body)
            return
        claimed = server.claimed.get(path, len(body))
        self.send_header("Content-Length", str(claimed))
        self.end_headers()
        if how == "dribble":
            for index in range(len(body)):
                self.wfile.write(body[index : index + 1])
                self.wfile.flush()
                if server.release.wait(0.05):
                    return
            return
        if how == "stall":
            self.wfile.write(body[:10])
            self.wfile.flush()
            server.release.wait(30)
            return
        self.wfile.write(body)

    def _trickle(self, data: bytes, server: "FileServer") -> None:
        """`data` a byte each 0.05 s, until it is all sent, the client goes or `close`."""
        try:
            for index in range(len(data)):
                self.wfile.write(data[index : index + 1])
                self.wfile.flush()
                if server.release.wait(0.05):
                    return
        except OSError:
            return


class FileServer(ThreadingHTTPServer):
    """Serves `files` (a request path -> its bytes) at `http://127.0.0.1:<port><path>`."""

    daemon_threads = True

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), _Handler)
        self.files: Dict[str, bytes] = {}
        self.how: Dict[str, str] = {}  # length (the default), close, chunked, dribble, stall,
        # slowheaders, slowchunk
        self.types: Dict[str, str] = {}  # a Content-Type other than application/yaml
        self.claimed: Dict[str, int] = {}  # a Content-Length other than the body's
        self.redirects: Dict[str, Tuple[int, str]] = {}  # a path -> (status, Location)
        self.delays: Dict[str, float] = {}  # seconds before a path is answered
        self.statuses: Dict[str, Tuple[int, str]] = {}  # a path -> (status, reason phrase)
        self.raw: Dict[str, bytes] = {}  # a path -> the bytes sent, status line and all
        self.requests: List[str] = []
        self.headers: List[Dict[str, str]] = []
        self.release = threading.Event()  # set on close: every wait ends
        self._thread = threading.Thread(target=self.serve_forever, daemon=True)
        self._thread.start()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}"

    def put(self, path: str, text, how: str = "length") -> str:
        """Serve `text` (str or bytes) at `path`; its URL."""
        self.files[path] = text.encode("utf-8") if isinstance(text, str) else text
        self.how[path] = how
        return self.url + path

    def close(self) -> None:
        self.release.set()
        self.shutdown()
        self.server_close()


def elapsed(since: float) -> float:
    return time.monotonic() - since
