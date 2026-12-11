# SPDX-License-Identifier: Apache-2.0
"""Where a manifest is: a path on the local disk (a string), an http or https URL
(`UrlLocation`), or a file in a git repo (`GitLocation`), the three forms of "Locations" in
``docs/spec.md``: for the manifest a command names or a system records, and for a `base`.

A git location's `url`, `version` and `path` pass the rules a repo's `url` and `version` pass
("These apply to a repo and to a location ... alike"), through the one checker of
``manifest.py``; `path` is relative and has no `..` part. None of the three holds a control or
invisible character. `check_git_location` is the one function that checks them, for the
command line's options, for `config.yaml` and for a `base` alike. `identity` is what a manifest
is known by when a chain is read.

A URL is http or https, with a host, written in ASCII, and no user name or password: this
tool sends no credentials over http(s), so a private manifest is read as a file in a git repo
or from a path (`check_url_location`). A relative `base` in a manifest read from a URL is
taken from that URL (`resolve_relative_url`): by RFC 3986's remove_dot_segments on the path,
as text, with no other change to the text (its scheme's case included), so the URL as written
is what the manifest is known by.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Optional, Tuple, Union
from urllib.parse import urlsplit

from .manifest import _colon_before_slash, check_url, check_version
from .masking import mask_url, quoted_url, remember_url
from .yamlload import ManifestError, has_unsafe_char

# How a git location with no `version` is shown: the repo's default branch is read.
DEFAULT_BRANCH = "(its default branch)"


@dataclass(frozen=True)
class GitLocation:
    """A file in a git repo: the repo's `url`, a branch or tag (`version`, None for the
    default branch), and the file's `path` in the repo. `published` is the url the manifest's
    repo is published at, when `url` is the one `fetch_from` built from it."""

    url: str
    version: Optional[str]
    path: str
    published: Optional[str] = None

    def label(self) -> str:
        """The location in messages and output, its url masked: `url  version  path`, with
        the published url after a url `fetch_from` built."""
        shown = mask_url(self.url)
        if self.published is not None:
            shown += f" (fetch_from, for {mask_url(self.published)})"
        version = self.version if self.version is not None else DEFAULT_BRANCH
        return f"{shown}  {version}  {self.path}"


@dataclass(frozen=True)
class UrlLocation:
    """A manifest at an http or https URL, as written (``check_url_location``)."""

    url: str

    def label(self) -> str:
        """The URL in messages and output, its user information masked (there is none in a
        URL that passed the check; masked all the same)."""
        return mask_url(self.url)


Location = Union[str, GitLocation, UrlLocation]

# What the tool says of a URL with a user name or a password.
# A scheme and its ':' at the start of a reference (RFC 3986 section 3.1).
_SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:")

_NO_CREDENTIALS = (
    "holds a user name or a password; this tool sends no credentials over http or https, so a"
    " private manifest is read as a file in a git repo (`url`, `version` and `path`, with git's"
    " own credentials) or from a path"
)


def is_http_url(text: str) -> bool:
    """Whether `text` is written as an http or https URL (its scheme in any case)."""
    return text[:8].lower().startswith(("http://", "https://"))


def check_url_location(text: str, source: str) -> UrlLocation:
    """The http or https URL `text`, checked (`url_problem`). An error names `source` and the
    URL, masked."""
    remember_url(text)  # before any message that quotes it
    problem = url_problem(text)
    if problem is not None:
        raise ManifestError(f"{source}: {quoted_url(text)} {problem}")
    return UrlLocation(text)


def url_text_problem(text: str) -> Optional[str]:
    """The checks of `url_problem` on the characters of `text` alone, which a relative URL can
    be given too: a control or invisible character, white space, a character that is not
    ASCII. None when it has none of them."""
    if has_unsafe_char(text):
        return "holds a control or invisible character"
    if any(ch.isspace() for ch in text):
        return "holds white space; write a space in a URL as %20"
    if not text.isascii():
        return (
            "holds a character that is not ASCII; write it percent-encoded (`%C3%A9`), and a"
            " host name in its ASCII form (`xn--...`)"
        )
    return None


def url_problem(text: str) -> Optional[str]:
    """Why `text` is not an http or https URL this tool reads, in words that follow the URL
    (`holds ...`, `has no host`), or None: it needs a host, and has no user name or password,
    no white space, no control or invisible character, and no character that is not ASCII (a
    URL is written percent-encoded, so the URL as written is the one requested). The one
    check of a URL a manifest names and of each URL a server redirects to."""
    if has_unsafe_char(text):
        return "holds a control or invisible character"
    if not is_http_url(text):
        return "is not an http or https URL"
    problem = url_text_problem(text)
    if problem is not None:
        return problem
    try:
        parts = urlsplit(text)
        parts.port  # a port that is not a number is refused here
    except ValueError:
        return "is not a URL that can be read"
    if "@" in parts.netloc:
        return _NO_CREDENTIALS
    if not parts.hostname:
        return "has no host"
    return None


def resolve_relative_url(home: UrlLocation, written: str, source: str) -> UrlLocation:
    """The URL a relative `base` `written` names in the manifest read from `home`: taken from
    the directory of `home`'s path as written (not the URL a redirect led to), by RFC 3986's
    remove_dot_segments, with no other change to the text (`a//b` stays so); the query and the
    fragment of `home` are not kept. Refused: an absolute path (`/x`: the reader's disk or the
    host's root, which a full URL names plainly), the `//host/x` form, a '?' or a '#' (a
    manifest is a file, not a query), a dot written with a percent escape (`%2e`: the dots are
    written plainly, so no spelling hides a climb) and a path that climbs above the host's
    root."""
    quoted = quoted_url(written)
    if written.startswith("//"):
        raise ManifestError(f"{source}: {quoted} names a host without a scheme; give the full URL")
    if written.startswith("/"):
        raise ManifestError(
            f"{source}: {quoted} is an absolute path; in a manifest read from a URL, a path in"
            " `base` is taken from the directory of that URL, and a file elsewhere is given by"
            " its full URL"
        )
    if "?" in written or "#" in written:
        raise ManifestError(
            f"{source}: {quoted} holds a '?' or a '#'; a manifest is a file, named by its path"
        )
    if "%2e" in written.lower():
        raise ManifestError(
            f"{source}: {quoted} writes a dot as %2e; write the dots of a path plainly"
        )
    parts = urlsplit(home.url)
    directory = parts.path[: parts.path.rfind("/") + 1] if "/" in parts.path else "/"
    path = _remove_dot_segments(directory + written)
    if path is None:
        raise ManifestError(
            f"{source}: {quoted} climbs above the root of the host of {home.label()}"
        )
    scheme = home.url[: len(parts.scheme)]  # as written: urlsplit gives it in lower case
    text = f"{scheme}://{parts.netloc}{path}"
    return check_url_location(text, source)


def join_reference(base: str, reference: str) -> Optional[str]:
    """The URL `reference` (a redirect's `Location`) names when read against `base`, by RFC
    3986 section 5.2.2, as text: the directory of `base`'s path is taken as `resolve_relative_url`
    takes it, and the same remove_dot_segments keeps every other segment, an empty one
    included (`urljoin` drops them: `dir//m.yaml` and `b.yaml` give `dir/b.yaml`). A reference
    with a scheme is given back as it is. None when its path climbs above the host's root."""
    if _SCHEME.match(reference):
        return reference
    parts = urlsplit(base)
    scheme = base[: len(parts.scheme)]  # as written: urlsplit gives it in lower case
    if reference.startswith("//"):
        return f"{scheme}:{reference}"
    rest, hash_mark, fragment = reference.partition("#")
    path, question_mark, query = rest.partition("?")
    if not path:
        path = parts.path
        if not question_mark and parts.query:
            question_mark, query = "?", parts.query
    else:
        if not path.startswith("/"):
            if parts.netloc and not parts.path:
                path = "/" + path
            else:
                path = parts.path[: parts.path.rfind("/") + 1] + path
        path = _remove_dot_segments(path)
        if path is None:
            return None
    return f"{scheme}://{parts.netloc}{path}{question_mark}{query}{hash_mark}{fragment}"


def _remove_dot_segments(path: str) -> Optional[str]:
    """RFC 3986 section 5.2.4 on an absolute path, as text: a '.' segment is dropped, a '..'
    segment drops the one before it, and every other segment, an empty one included, is kept.
    None when a '..' has nothing before it to drop (the RFC keeps it at the root; this refuses
    it)."""
    segments = path.split("/")[1:]
    kept: list = []
    for segment in segments:
        if segment == ".":
            continue
        if segment == "..":
            if not kept:
                return None
            kept.pop()
            continue
        kept.append(segment)
    if segments and segments[-1] in (".", ".."):
        kept.append("")  # `a/.` and `a/b/..` name a directory: the '/' stays
    return "/" + "/".join(kept)


def is_path(text: str) -> bool:
    """A location written as a string is a path when it has no ':' before its first '/' (the
    spec's rule: `./a:b` is a path, `host:x` and `https://h/x` are URLs)."""
    return not _colon_before_slash(text)


def label(location: Location) -> str:
    """A location as messages name it: a path as given, a git location by `GitLocation.label`,
    a URL by `UrlLocation.label`."""
    return location.label() if isinstance(location, (GitLocation, UrlLocation)) else location


def check_git_location(
    url: object,
    version: object,
    path: object,
    source: str,
    named: Tuple[str, str, str] = ("url", "version", "path"),
) -> GitLocation:
    """The git location of `url`, `version` (None for the default branch) and `path`, each
    checked: the url and the version by the rules a repo's url and version pass, the path as
    relative, not starting with '-' and with no '..' part, and none of the three holding a
    control or invisible character. A path git names otherwise (`./x`, `x/`, `a//b`) passes
    here and is not found in the repo: the reader takes only the entry of exactly that name.
    An error names `source` and the value's name in `named` (`url`, `version` and `path` in
    `config.yaml`; the argument and the options on `init`'s command line)."""
    remember_url(url)  # before any message that quotes it
    for value, name in zip((url, version, path), named):
        if isinstance(value, str) and has_unsafe_char(value):
            raise ManifestError(
                f"{source}: {name}: {quoted_url(value)} holds a control or invisible character"
            )
    check_url(url, named[0], source)
    if version is not None:
        check_version(version, named[1], source)
    _check_path(path, named[2], source)
    return GitLocation(url, version, path)  # type: ignore[arg-type]


def _check_path(path: object, name: str, source: str) -> None:
    if not isinstance(path, str) or path == "":
        raise ManifestError(f"{source}: {name}: is not a path in the repo")
    if path.startswith("-"):
        raise ManifestError(
            f"{source}: {name}: {quoted_url(path)} starts with '-', which git would read as an"
            " option"
        )
    if path.startswith("/"):
        raise ManifestError(
            f"{source}: {name}: {quoted_url(path)} is absolute; the path of a file in a repo is"
            " relative to the top of the repo"
        )
    if ".." in path.split("/"):
        raise ManifestError(f"{source}: {name}: {quoted_url(path)} has a '..' part")


def identity(location: Location) -> Tuple[Optional[str], ...]:
    """What a manifest is known by when a chain is read (each manifest read once, a manifest
    that builds on itself): a path is its real path, links followed; a file in a git repo is its
    published url, its version (None for the default branch) and its path, as written. A url
    `fetch_from` built is not part of it, so a chain is the same chain on every machine. A URL
    is the URL as written, with no change to its text: not the URL a redirect led to, so the
    chain is the same however a server redirects. The three kinds are never equal, and two
    spellings of one url are two manifests."""
    if isinstance(location, UrlLocation):
        return ("url", location.url)
    if isinstance(location, GitLocation):
        url = location.published if location.published is not None else location.url
        return ("git", url, location.version, location.path)
    return ("path", os.path.realpath(location))
