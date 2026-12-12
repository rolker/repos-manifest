# SPDX-License-Identifier: Apache-2.0
"""`update.work_trees`: git 2.36 and later list the work trees with `-z`, so a path holding a
newline is read whole; an older git's list is read only when no path it could give holds one,
and refused otherwise (issue #39). The version is forced either way, so both sides are tested
whatever git the host has."""

import os
import subprocess
from pathlib import Path

import pytest

from helpers import commit_file, git
from repos_manifest import update
from repos_manifest.gitenv import parse_git_version

OLD = (2, 35)
NEW = (2, 36)
ID = "1" * 40


def _host_version():
    printed = subprocess.run(["git", "--version"], capture_output=True, text=True).stdout
    return parse_git_version(printed)


HOST_HAS_Z = (_host_version() or (0, 0)) >= NEW


class FakeGit:
    """A `Git` whose commands print canned output; every call is recorded with what it unset."""

    def __init__(self, place, printed):
        self.place = Path(place)
        self.printed = printed  # args -> (status, stdout)
        self.calls = []

    def run(self, *args, unset=(), exact=False):
        self.calls.append((args, tuple(unset)))
        status, out = self.printed.get(args, (1, ""))
        return status, out, ""


@pytest.mark.parametrize(
    "text, found",
    [
        ("git version 2.34.1\n", (2, 34)),
        ("git version 2.43.0.windows.1", (2, 43)),
        ("git version 2.53.0", (2, 53)),
        ("not git at all", None),
        ("", None),
    ],
)
def test_parse_git_version(text, found):
    assert parse_git_version(text) == found


def test_git_version_is_kept_once_read(tmp_path):
    fake = FakeGit(tmp_path, {("--version",): (0, "git version 2.43.0\n")})
    fake.version = None
    assert update.git_version(fake) == (2, 43)
    assert update.git_version(fake) == (2, 43)
    assert [args for args, _ in fake.calls] == [("--version",)]


@pytest.mark.parametrize("failed", [(1, ""), (0, "something else\n")])
def test_a_git_version_not_read_is_asked_again(tmp_path, failed):
    # A failure (a `-C` place gone, say) is not kept: a later call reads the version.
    fake = FakeGit(tmp_path, {("--version",): failed})
    fake.version = None
    assert update.git_version(fake) is None
    fake.printed[("--version",)] = (0, "git version 2.43.0\n")
    assert update.git_version(fake) == (2, 43)
    assert [args for args, _ in fake.calls] == [("--version",), ("--version",)]


def test_an_unreadable_git_version_counts_as_old(tmp_path, monkeypatch):
    fake = FakeGit(tmp_path, {("--version",): (0, "something else\n")})
    fake.version = None
    # None takes the old-git way: no `-z`.
    monkeypatch.setattr(update, "_admin_paths", lambda git: [])
    fake.printed[("worktree", "list", "--porcelain")] = (0, f"worktree /a\nHEAD {ID}\n\n")
    assert update.work_trees(fake) == [update.WorkTree("/a", ID, None)]
    assert ("worktree", "list", "--porcelain", "-z") not in [args for args, _ in fake.calls]


@pytest.mark.parametrize("version", [NEW, (2, 53)])
def test_new_git_lists_with_z(tmp_path, monkeypatch, version):
    monkeypatch.setattr(update, "git_version", lambda git: version)
    printed = f"worktree /a\0HEAD {ID}\0branch refs/heads/main\0\0"
    fake = FakeGit(tmp_path, {("worktree", "list", "--porcelain", "-z"): (0, printed)})
    assert update.work_trees_why(fake) == ([update.WorkTree("/a", ID, "main")], "")
    assert [args for args, _ in fake.calls] == [("worktree", "list", "--porcelain", "-z")]


def test_old_git_lists_without_z_and_without_pwd(tmp_path, monkeypatch):
    monkeypatch.setattr(update, "git_version", lambda git: OLD)
    common = tmp_path / ".git"
    common.mkdir()
    fake = FakeGit(
        tmp_path,
        {
            ("worktree", "list", "--porcelain"): (0, f"worktree {tmp_path}\nHEAD {ID}\n\n"),
            ("rev-parse", "--git-common-dir"): (0, ".git\n"),
            ("rev-parse", "--show-toplevel"): (0, f"{tmp_path}\n"),
        },
    )
    assert update.work_trees_why(fake) == ([update.WorkTree(str(tmp_path), ID, None)], "")
    assert ("worktree", "list", "--porcelain", "-z") not in [args for args, _ in fake.calls]
    assert all(unset == ("PWD",) for _, unset in fake.calls), fake.calls


@pytest.mark.parametrize(
    "path",
    ["/a\nb", "/a\nHEAD x", "/a\nworktree /b", "/a\nbranch refs/heads/x", " /a ", "/a\x0cb"],
)
def test_new_git_reads_any_path_whole(tmp_path, monkeypatch, path):
    monkeypatch.setattr(update, "git_version", lambda git: NEW)
    printed = (
        f"worktree /main\0HEAD {ID}\0branch refs/heads/main\0\0"
        f"worktree {path}\0HEAD {ID}\0detached\0locked a\nreason\0\0"
    )
    fake = FakeGit(tmp_path, {("worktree", "list", "--porcelain", "-z"): (0, printed)})
    assert update.work_trees(fake) == [
        update.WorkTree("/main", ID, "main"),
        update.WorkTree(path, ID, None),
    ]


def test_new_git_reads_bare_locked_and_prunable_records(tmp_path, monkeypatch):
    monkeypatch.setattr(update, "git_version", lambda git: NEW)
    printed = (
        "worktree /bare\0bare\0\0"
        f"worktree /l\0HEAD {ID}\0branch refs/heads/l\0locked\0\0"
        f"worktree /p\0HEAD {ID}\0detached\0prunable gitdir file points to non-existent"
        " location\0\0"
    )
    fake = FakeGit(tmp_path, {("worktree", "list", "--porcelain", "-z"): (0, printed)})
    assert update.work_trees(fake) == [
        update.WorkTree("/bare", None, None),
        update.WorkTree("/l", ID, "l"),
        update.WorkTree("/p", ID, None),
    ]


def test_a_failed_list_says_so(tmp_path, monkeypatch):
    monkeypatch.setattr(update, "_admin_paths", lambda git: [])
    for version in (OLD, NEW):
        monkeypatch.setattr(update, "git_version", lambda git: version)
        assert update.work_trees_why(FakeGit(tmp_path, {})) == (
            None,
            "`git worktree list` fails",
        )


def _old(tmp_path, monkeypatch, common=None, top=None, place=None):
    """A fake old git at `place` (a work tree under `tmp_path`) whose common directory is
    `common` (made, with a `worktrees/`) and whose list is plain and clean."""
    monkeypatch.setattr(update, "git_version", lambda git: OLD)
    place = place if place is not None else tmp_path / "main"
    place.mkdir(parents=True, exist_ok=True)
    common = common if common is not None else place / ".git"
    common.mkdir(parents=True, exist_ok=True)
    printed = {
        ("worktree", "list", "--porcelain"): (0, f"worktree {place}\nHEAD {ID}\n\n"),
        ("rev-parse", "--git-common-dir"): (0, f"{common}\n"),
        ("rev-parse", "--show-toplevel"): (0, f"{top if top is not None else place}\n"),
    }
    return FakeGit(place, printed), common


def _linked(common, name, content):
    admin = common / "worktrees" / name
    admin.mkdir(parents=True)
    if content is not None:
        (admin / "gitdir").write_bytes(content)
    return admin


UNREADABLE = (
    "the paths git 2.35 could list cannot be read, so its list cannot be checked for a"
    " work-tree path with a newline, which it lists ambiguously (git 2.36 or later reads it"
    " safely)"
)


def _refused(fake):
    trees, why = update.work_trees_why(fake)
    return trees is None and "lists a work-tree path with a newline ambiguously" in why


def _unreadable(fake):
    return update.work_trees_why(fake) == (None, UNREADABLE)


def test_old_git_clean_list_is_read(tmp_path, monkeypatch):
    fake, common = _old(tmp_path, monkeypatch)
    _linked(common, "one", f"{tmp_path / 'one'}/.git\n".encode())
    assert not _refused(fake)
    assert update.work_trees(fake) == [update.WorkTree(str(fake.place), ID, None)]


def test_old_git_with_no_worktrees_dir_is_read(tmp_path, monkeypatch):
    fake, common = _old(tmp_path, monkeypatch)
    assert not (common / "worktrees").exists()
    assert update.work_trees(fake) is not None


def test_old_git_refuses_a_gitdir_with_a_newline(tmp_path, monkeypatch):
    fake, common = _old(tmp_path, monkeypatch)
    _linked(common, "one", b"/a\nHEAD x/.git\n")
    assert _refused(fake)
    assert update.work_trees_why(fake)[1] == (
        "git 2.35 lists a work-tree path with a newline ambiguously (git 2.36 or later reads"
        " it safely), and this list cannot be shown to be free of one"
    )


def test_old_git_refusal_is_not_replaced_by_a_failing_list(tmp_path, monkeypatch):
    # The first read refuses before git lists them: a failing list does not hide why.
    fake, common = _old(tmp_path, monkeypatch)
    _linked(common, "one", b"/a\nb/.git\n")
    del fake.printed[("worktree", "list", "--porcelain")]
    assert _refused(fake)
    assert ("worktree", "list", "--porcelain") not in [args for args, _ in fake.calls]


def test_old_git_unreadable_paths_are_not_replaced_by_a_failing_list(tmp_path, monkeypatch):
    fake, _ = _old(tmp_path, monkeypatch)
    del fake.printed[("rev-parse", "--git-common-dir")]
    del fake.printed[("worktree", "list", "--porcelain")]
    assert _unreadable(fake)
    assert ("worktree", "list", "--porcelain") not in [args for args, _ in fake.calls]


def test_old_git_refuses_a_relative_gitdir_through_a_link_with_a_newline(tmp_path, monkeypatch):
    # A relative `gitdir` (git 2.48 and later, `worktree.useRelativePaths`) resolves through a
    # link whose target has a newline: the path git lists has one the content does not.
    fake, common = _old(tmp_path, monkeypatch)
    (tmp_path / "a\nb").mkdir()
    (tmp_path / "lnk").symlink_to(tmp_path / "a\nb")
    _linked(common, "one", b"../../../../lnk/wt/.git\n")
    assert _refused(fake)


def test_old_git_refuses_a_relative_gitdir_whose_work_tree_link_has_a_newline(
    tmp_path, monkeypatch
):
    # Git 2.48 and later take `/.git` off before resolving: the work tree is reached through a
    # link to a path with a newline, while its `.git` is a link to a path with none.
    fake, common = _old(tmp_path, monkeypatch)
    (tmp_path / "plain").mkdir()
    (tmp_path / "a\nb").mkdir()
    (tmp_path / "a\nb" / ".git").symlink_to(tmp_path / "plain")
    (tmp_path / "lnk").symlink_to(tmp_path / "a\nb")
    _linked(common, "one", b"../../../../lnk/.git\n")
    assert _refused(fake)


@pytest.mark.parametrize("content", [b"../../../../lnk \t\n", b"../../../../lnk/.git \r\n"])
def test_old_git_trims_a_relative_gitdir_as_git_does(tmp_path, monkeypatch, content):
    # Git trims trailing whitespace from `gitdir` (`strbuf_rtrim`) before it takes `/.git`
    # off and resolves it: the link reached is `lnk`, whose target has a newline, not `lnk `.
    fake, common = _old(tmp_path, monkeypatch)
    (tmp_path / "a\nb").mkdir()
    (tmp_path / "lnk").symlink_to(tmp_path / "a\nb")
    _linked(common, "one", content)
    assert _refused(fake)


def test_old_git_reads_a_relative_gitdir_with_no_newline(tmp_path, monkeypatch):
    fake, common = _old(tmp_path, monkeypatch)
    (tmp_path / "plain").mkdir()
    (tmp_path / "lnk").symlink_to(tmp_path / "plain")
    _linked(common, "one", b"../../../../lnk/wt/.git\n")
    assert not _refused(fake)


def test_old_git_refuses_a_relative_gitdir_with_a_nul(tmp_path, monkeypatch):
    # `realpath` raises on a NUL: the list is refused, not the caller crashed.
    fake, common = _old(tmp_path, monkeypatch)
    _linked(common, "one", b"../a\0b/.git\n")
    assert _unreadable(fake)


def test_old_git_takes_one_closing_newline_of_a_gitdir_as_gits(tmp_path, monkeypatch):
    fake, common = _old(tmp_path, monkeypatch)
    _linked(common, "one", b"/a/.git\n")
    _linked(common, "two", b"/b/.git")
    assert not _refused(fake)


@pytest.mark.parametrize("content", [None, b""])
def test_old_git_skips_an_entry_git_skips(tmp_path, monkeypatch, content):
    # No `gitdir` file, or an empty one: git lists nothing for the entry.
    fake, common = _old(tmp_path, monkeypatch)
    _linked(common, "one", content)
    assert not _refused(fake)


def test_old_git_skips_a_worktrees_entry_that_is_no_directory(tmp_path, monkeypatch):
    fake, common = _old(tmp_path, monkeypatch)
    (common / "worktrees").mkdir()
    (common / "worktrees" / "stray\nfile").write_text("x\ny\n")
    assert not _refused(fake)


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any file")
def test_old_git_refuses_a_gitdir_it_cannot_read(tmp_path, monkeypatch):
    fake, common = _old(tmp_path, monkeypatch)
    admin = _linked(common, "one", b"/a/.git\n")
    (admin / "gitdir").chmod(0)
    try:
        assert _unreadable(fake)
    finally:
        (admin / "gitdir").chmod(0o644)


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any directory")
def test_old_git_refuses_a_worktrees_dir_it_cannot_read(tmp_path, monkeypatch):
    fake, common = _old(tmp_path, monkeypatch)
    _linked(common, "one", b"/a/.git\n")
    (common / "worktrees").chmod(0)
    try:
        assert _unreadable(fake)
    finally:
        (common / "worktrees").chmod(0o755)


def test_old_git_refuses_when_the_common_dir_cannot_be_asked(tmp_path, monkeypatch):
    fake, _ = _old(tmp_path, monkeypatch)
    del fake.printed[("rev-parse", "--git-common-dir")]
    assert _unreadable(fake)


def test_old_git_refuses_a_common_dir_with_a_newline(tmp_path, monkeypatch):
    fake, _ = _old(tmp_path, monkeypatch, common=tmp_path / "a\nb" / ".git")
    assert _refused(fake)


def test_old_git_refuses_a_common_dir_whose_name_ends_in_a_newline(tmp_path, monkeypatch):
    # A bare repo whose directory ends in a newline: only git's own closing one comes off.
    fake, _ = _old(tmp_path, monkeypatch, common=tmp_path / "bare.git\n")
    assert _refused(fake)


def test_old_git_refuses_a_common_dir_reached_through_a_link_with_a_newline(tmp_path, monkeypatch):
    # Git 2.23 to 2.28 list the main work tree at the absolute, unresolved path; 2.29 and
    # later at the real one.
    real = tmp_path / "real"
    (real / ".git").mkdir(parents=True)
    (tmp_path / "x\ny").symlink_to(real)
    fake, _ = _old(tmp_path, monkeypatch, place=tmp_path / "work")
    fake.printed[("rev-parse", "--git-common-dir")] = (0, "../x\ny/.git\n")
    assert _refused(fake)


def test_old_git_refuses_a_common_dir_whose_newline_a_dot_dot_would_drop(tmp_path, monkeypatch):
    # Git 2.23 to 2.28 keep `..` in the path they list; collapsing it would lose the newline.
    fake, _ = _old(tmp_path, monkeypatch)
    fake.printed[("rev-parse", "--git-common-dir")] = (0, "a\nb/../.git\n")
    assert _refused(fake)


def test_old_git_refuses_a_work_tree_top_with_a_newline(tmp_path, monkeypatch):
    common = tmp_path / "store.git"
    fake, _ = _old(tmp_path, monkeypatch, common=common, place=tmp_path / "w\nt")
    assert _refused(fake)


def test_old_git_refuses_a_show_toplevel_with_a_newline(tmp_path, monkeypatch):
    fake, _ = _old(tmp_path, monkeypatch, top="/else\nwhere")
    assert _refused(fake)


def test_old_git_reads_a_list_with_no_show_toplevel(tmp_path, monkeypatch):
    # A bare repo has no work tree top: that candidate is not there.
    fake, _ = _old(tmp_path, monkeypatch)
    del fake.printed[("rev-parse", "--show-toplevel")]
    assert not _refused(fake)


# Real git, the version forced.


def _real_repo(where):
    where.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=where)
    commit_file(where, "f.txt", "one\n")
    return where


def _real_git(place):
    return update.Git(place, dict(os.environ), None)


def test_old_git_refuses_a_main_work_tree_whose_directory_has_a_newline(tmp_path, monkeypatch):
    main = _real_repo(tmp_path / "a\nb")
    real = _real_git(main)
    assert real.run("rev-parse", "--git-common-dir")[1] == ".git\n"
    monkeypatch.setattr(update, "git_version", lambda git: OLD)
    assert update.work_trees(real) is None
    assert update.worktree_holding(real, "main").startswith(
        "a work tree git cannot list (git 2.35 lists a work-tree path with a newline"
    )


def _with_linked(tmp_path):
    main = _real_repo(tmp_path / "main")
    linked = tmp_path / "x\nworktree /y"
    git("branch", "b", cwd=main)
    # `git worktree add` names a branch after the directory, which a newline makes invalid.
    git("worktree", "add", "-q", "--detach", str(linked), cwd=main)
    git("switch", "-q", "b", cwd=linked)
    return main, linked


def test_old_git_refuses_a_real_linked_work_tree_with_a_newline(tmp_path, monkeypatch):
    main, _ = _with_linked(tmp_path)
    monkeypatch.setattr(update, "git_version", lambda git: OLD)
    real = _real_git(main)
    assert update.work_trees(real) is None
    held = update.worktree_holding(real, "b")
    assert held == (
        "a work tree git cannot list (git 2.35 lists a work-tree path with a newline"
        " ambiguously (git 2.36 or later reads it safely), and this list cannot be shown to be"
        " free of one)"
    )


def test_old_git_reads_a_real_repo_with_no_newline(tmp_path, monkeypatch):
    main = _real_repo(tmp_path / "main")
    git("worktree", "add", "-q", "--detach", str(tmp_path / "plain"), cwd=main)
    monkeypatch.setattr(update, "git_version", lambda git: OLD)
    trees = update.work_trees(_real_git(main))
    assert [os.path.realpath(t.path) for t in trees] == [
        os.path.realpath(main),
        os.path.realpath(tmp_path / "plain"),
    ]


@pytest.mark.skipif(not HOST_HAS_Z, reason="the host's git has no `worktree list -z`")
def test_new_git_reads_a_real_linked_work_tree_with_a_newline_whole(tmp_path, monkeypatch):
    main, linked = _with_linked(tmp_path)
    monkeypatch.setattr(update, "git_version", lambda git: NEW)
    real = _real_git(main)
    trees = update.work_trees(real)
    assert [os.path.realpath(t.path) for t in trees] == [
        os.path.realpath(main),
        os.path.realpath(linked),
    ]
    assert trees[1].branch == "b"
    assert update.worktree_holding(real, "b") == (
        f"the work tree {trees[1].path} (it is checked out there)"
    )


# A `\r` in a path: text-mode decoding would turn it into a newline (issue #39 review).


def _with_carriage_return(tmp_path):
    main = _real_repo(tmp_path / "main")
    linked = tmp_path / "x\rworktree /evil"
    git("worktree", "add", "-q", "--detach", str(linked), cwd=main)
    return main, linked


@pytest.mark.skipif(not HOST_HAS_Z, reason="the host's git has no `worktree list -z`")
def test_new_git_reads_a_real_path_with_a_carriage_return_as_it_is(tmp_path, monkeypatch):
    main, linked = _with_carriage_return(tmp_path)
    monkeypatch.setattr(update, "git_version", lambda git: NEW)
    trees = update.work_trees(_real_git(main))
    assert [os.path.realpath(t.path) for t in trees] == [
        os.path.realpath(main),
        os.path.realpath(linked),
    ]
    assert "\r" in trees[1].path


def test_old_git_refuses_a_real_linked_work_tree_with_a_carriage_return(tmp_path, monkeypatch):
    main, _ = _with_carriage_return(tmp_path)
    monkeypatch.setattr(update, "git_version", lambda git: OLD)
    assert update.work_trees(_real_git(main)) is None


def test_old_git_refuses_a_real_main_work_tree_with_a_carriage_return(tmp_path, monkeypatch):
    main = _real_repo(tmp_path / "a\rb")
    monkeypatch.setattr(update, "git_version", lambda git: OLD)
    assert update.work_trees(_real_git(main)) is None


def test_old_git_refuses_a_gitdir_with_a_carriage_return(tmp_path, monkeypatch):
    fake, common = _old(tmp_path, monkeypatch)
    _linked(common, "one", b"/a\rworktree /evil/.git\n")
    assert _refused(fake)


def test_exact_run_keeps_a_carriage_return(tmp_path):
    main = _real_repo(tmp_path / "a\rb")
    status, printed, _ = _real_git(main).run("rev-parse", "--show-toplevel", exact=True)
    assert status == 0 and printed == f"{os.path.realpath(main)}\n"


# The paths are read before the list and after it (issue #39 review: a work tree moved while
# git lists them).


@pytest.mark.parametrize("change", ["add", "remove", "move"])
def test_old_git_refuses_when_the_paths_change_while_it_lists(tmp_path, monkeypatch, change):
    fake, common = _old(tmp_path, monkeypatch)
    admin = _linked(common, "one", f"{tmp_path / 'one'}/.git\n".encode())
    listed = fake.run

    def run(*args, unset=(), exact=False):
        if args[:2] == ("worktree", "list"):
            if change == "add":
                _linked(common, "two", f"{tmp_path / 'two'}/.git\n".encode())
            elif change == "remove":
                (admin / "gitdir").unlink()
                admin.rmdir()
            else:
                (admin / "gitdir").write_bytes(f"{tmp_path / 'moved'}/.git\n".encode())
        return listed(*args, unset=unset, exact=exact)

    fake.run = run
    assert _refused(fake)


def test_old_git_refuses_a_newline_gone_by_the_second_read(tmp_path, monkeypatch):
    # A newline work tree removed while git lists them: the list may hold it, so it is refused.
    fake, common = _old(tmp_path, monkeypatch)
    admin = _linked(common, "one", b"/a\nworktree /evil/.git\n")
    listed = fake.run

    def run(*args, unset=(), exact=False):
        if args[:2] == ("worktree", "list"):
            (admin / "gitdir").unlink()
            admin.rmdir()
        return listed(*args, unset=unset, exact=exact)

    fake.run = run
    assert _refused(fake)


def test_old_git_reads_the_paths_before_and_after_the_list(tmp_path, monkeypatch):
    fake, _ = _old(tmp_path, monkeypatch)
    assert update.work_trees(fake) is not None
    asked = [args for args, _ in fake.calls]
    listed = asked.index(("worktree", "list", "--porcelain"))
    assert ("rev-parse", "--git-common-dir") in asked[:listed]
    assert ("rev-parse", "--git-common-dir") in asked[listed + 1 :]
