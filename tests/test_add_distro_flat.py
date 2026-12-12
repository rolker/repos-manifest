# SPDX-License-Identifier: Apache-2.0
"""`add-distro` on a flat system: the system's one distro is moved into a directory of its own,
without cloning again, then the new distro is added. Each refusal of the move changes nothing;
a run stopped at any step is finished by `add-distro` of the same name, from `moving.yaml`
alone, to the same end as a run that was not stopped; meanwhile every other command refuses
and names that command."""

import contextlib
import io
import os
import shutil
import signal
import subprocess
from pathlib import Path

import pytest
import yaml

from helpers import commit_file, git, make_remote, repo, run, settled, snapshot, write_manifest
from repos_manifest import add_distro, build, fetch, gitenv, update
from repos_manifest.signals import Stopped
from repos_manifest.gitenv import require_git
from repos_manifest.system import SETUP_TEXT, hold_build_lock
from repos_manifest.yamlload import Refusal

STUB = Path(__file__).parent / "fixtures" / "stub_colcon"


@pytest.fixture
def stub(vcs, monkeypatch, tmp_path):
    """The stand-in colcon first on PATH (as in test_build.py), so `build` writes real output."""
    os.chmod(STUB / "colcon", 0o755)
    monkeypatch.setenv("PATH", f"{STUB}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("STUB_COLCON_LOG", str(tmp_path / "colcon.log"))
    for variable in build.PREFIX_VARIABLES + ("STUB_SOURCED", "COLCON_DEFAULTS_FILE"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("COLCON_HOME", str(tmp_path / "colcon-home"))


def _manifest(tmp_path, distros=("jazzy", "rolling", "humble")):
    """`u` in the unnamed layer, `c` in core, each with a branch per distro."""
    remotes = tmp_path / "remotes"
    for name in ("u", "c"):
        if not (remotes / name).exists():
            make_remote(remotes, name, branches=["jazzy", "rolling", "humble"])
    data = {
        "format": 1,
        "distros": list(distros),
        "layers": ["core"],
        "repositories": {
            "u": repo(remotes / "u", "jazzy"),
            "c": repo(remotes / "c", "jazzy", "core"),
        },
    }
    for name in ("u", "c"):
        data["repositories"][name]["distros"] = {
            "rolling": {"version": "rolling"},
            "humble": {"version": "humble"},
        }
    return write_manifest(tmp_path / "m.manifest.yaml", data)


def _flat(tmp_path, name="sys", built=True):
    """A flat system for jazzy, built once by the stand-in colcon: output in each layer, the
    build record and a `setup.bash` that sources the last layer."""
    system = tmp_path / name
    system.mkdir()
    assert run(system, "init", "../m.manifest.yaml", "--distro", "jazzy", "--yes") == 0
    if built:
        assert run(system, "build") == 0
        # The stand-in writes install/ only; colcon writes build/ and log/ beside it too.
        for layer in (system, system / "core"):
            for output in ("build/c", "log/latest_build"):
                (layer / output).mkdir(parents=True)
                (layer / output / "file.txt").write_text("output\n")
    return system


@pytest.fixture
def flat(stub, tmp_path, capsys):
    _manifest(tmp_path)
    system = _flat(tmp_path)
    capsys.readouterr()
    return system


def _config(system):
    return yaml.safe_load((system / ".repos-manifest/config.yaml").read_text())


def _tree(system):
    """The paths below the system directory, without the inside of the clones' .git and the
    lock files, and config.yaml and state.yaml without the commits."""
    paths = sorted(
        path
        for path in settled(snapshot(system))
        if ".git" not in path.split("/")[:-1] and not path.endswith(".lock")
    )
    state = yaml.safe_load((system / ".repos-manifest/state.yaml").read_text())
    for entry in state["distros"].values():
        for record in entry["repos"].values():
            record.pop("commit")
    return paths, (system / ".repos-manifest/config.yaml").read_text(), state


def _unlocked(found):
    return {path: entry for path, entry in found.items() if not path.endswith(".lock")}


def refused(system, capsys, *argv, expect):
    """`add-distro` is refused with exit status 1 and `expect` in its message, and nothing
    below the test's directory changes."""
    top = system.parent
    before = snapshot(top)
    assert run(system, "add-distro", *argv) == 1
    assert snapshot(top) == before
    err = capsys.readouterr().err
    assert expect in err, err
    return err


# --- The move ------------------------------------------------------------------------------


def test_the_move_then_the_add(flat, capsys, monkeypatch):
    system = flat
    assert (system / "core/build").is_dir() and (system / "build").is_dir()
    assert (system / ".repos-manifest/built-jazzy.yaml").is_file()
    clone = system / "core/src/c"
    (clone / "left-here.txt").write_text("untracked, moves with its clone\n")
    inode = os.stat(clone).st_ino
    commit = git("rev-parse", "HEAD", cwd=clone)
    imported = []
    real_run = subprocess.run

    def watching(argv, *args, **kwargs):
        if argv and os.path.basename(str(argv[0])) == "vcs":
            imported.append(f"{' '.join(map(str, argv))} in {kwargs.get('cwd') or os.getcwd()}")
        return real_run(argv, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", watching)
    assert run(system, "add-distro", "rolling", "--yes") == 0
    out = capsys.readouterr().out
    assert f"will move distro jazzy into {system}/jazzy/\n" in out
    assert "  core/ -> jazzy/core/\n  src/ -> jazzy/src/\n" in out
    assert "  config.yaml: layout flat -> distro-dirs\n" in out
    assert add_distro.REMOVES.format(distro="jazzy") in out
    assert f"Moved distro jazzy into {system}/jazzy/." in out
    assert out.endswith("Distro rolling is added.\n")
    assert sorted(os.listdir(system)) == [".repos-manifest", "jazzy", "rolling"]
    # The clones are the same directories, moved: nothing of jazzy was cloned again.
    moved = system / "jazzy/core/src/c"
    assert os.stat(moved).st_ino == inode
    assert (moved / "left-here.txt").is_file()
    assert git("rev-parse", "HEAD", cwd=moved) == commit
    assert (system / "jazzy/src/u/.git").is_dir()
    assert all("jazzy" not in str(where) for where in imported), imported
    # Output, the build record and the tool's setup.bash are gone; a new setup.bash is there.
    for gone in ("jazzy/core/build", "jazzy/core/install", "jazzy/core/log"):
        assert not os.path.lexists(system / gone)
    for gone in ("jazzy/build", "jazzy/install", "jazzy/log"):
        assert not os.path.lexists(system / gone)
    assert not os.path.lexists(system / ".repos-manifest/built-jazzy.yaml")
    assert (system / "jazzy/setup.bash").read_text() == SETUP_TEXT
    assert not os.path.lexists(system / ".repos-manifest/moving.yaml")
    resolved = system / ".repos-manifest/resolved"
    assert sorted(os.listdir(resolved)) == ["jazzy", "rolling"]
    assert (resolved / "jazzy/core.repos").is_file()
    assert (resolved / "jazzy/.repos-manifest-output").is_file()
    assert _config(system) == {
        "manifest": "../m.manifest.yaml",
        "layout": "distro-dirs",
        "distros": {"jazzy": {}, "rolling": {}},
    }
    assert (system / "rolling/core/src/c/BRANCH").read_text() == "rolling\n"
    # Both distros work: sync finds jazzy's clones where they are, and build builds it whole.
    assert run(system, "sync") == 0
    assert git("rev-parse", "HEAD", cwd=moved) == commit
    assert run(system, "build", "--distro", "jazzy") == 0
    assert (system / "jazzy/core/install").is_dir()
    assert run(system, "status") == 0


def test_a_setup_bash_the_tool_did_not_write_is_left(flat, capsys):
    system = flat
    (system / "setup.bash").write_text("# a person's own\n")
    assert run(system, "add-distro", "rolling", "--yes") == 0
    out = capsys.readouterr().out
    assert f"{system}/setup.bash: not written by this tool; it is left where it is" in out
    assert (system / "setup.bash").read_text() == "# a person's own\n"
    assert (system / "jazzy/setup.bash").read_text() == SETUP_TEXT


def test_the_new_distro_may_be_named_as_a_layer(stub, tmp_path, capsys):
    # `core` is a layer directory before the move and free after it.
    _manifest(tmp_path, distros=("jazzy", "core"))
    system = _flat(tmp_path, built=False)
    assert run(system, "add-distro", "core", "--yes") == 0
    assert (system / "jazzy/core/src/c/.git").is_dir()
    assert (system / "core/core/src/c/.git").is_dir()


def test_the_question_names_the_move_and_no_changes_nothing(flat, capsys, monkeypatch):
    system = flat

    class Terminal(io.StringIO):
        def isatty(self):
            return True

    monkeypatch.setattr("sys.stdin", Terminal("n\n"))
    before = snapshot(system.parent)
    assert run(system, "add-distro", "rolling") == 1
    assert snapshot(system.parent) == before
    out = capsys.readouterr().out
    assert f"Move distro jazzy into {system}/jazzy/ and add distro rolling" in out
    assert out.endswith("Nothing was changed.\n")


# --- The manifest's recorded path ------------------------------------------------------------


def _manifest_in_clone(system, absolute):
    """config.yaml names a copy of the manifest kept in core's clone (an untracked file)."""
    inside = system / "core/src/c/m.manifest.yaml"
    inside.write_text((system.parent / "m.manifest.yaml").read_text())
    config = _config(system)
    config["manifest"] = str(inside) if absolute else "core/src/c/m.manifest.yaml"
    (system / ".repos-manifest/config.yaml").write_text(yaml.safe_dump(config, sort_keys=False))
    return inside


@pytest.mark.parametrize("absolute", [False, True])
def test_a_manifest_inside_a_clone_is_recorded_at_its_new_place(flat, capsys, absolute):
    system = flat
    _manifest_in_clone(system, absolute)
    assert run(system, "add-distro", "rolling", "--yes") == 0
    out = capsys.readouterr().out
    new = (
        str(system / "jazzy/core/src/c/m.manifest.yaml")
        if absolute
        else ("jazzy/core/src/c/m.manifest.yaml")
    )
    assert _config(system)["manifest"] == new
    assert "  config.yaml: manifest " in out and f" -> {new}\n" in out
    assert run(system, "sync") == 0
    assert run(system, "show", "--distro", "rolling") == 0


def test_a_manifest_reached_through_a_link_from_outside_is_refused(flat, capsys):
    system = flat
    inside = _manifest_in_clone(system, False)
    (system / "m.link.yaml").symlink_to(inside)
    config = _config(system)
    config["manifest"] = "m.link.yaml"
    (system / ".repos-manifest/config.yaml").write_text(yaml.safe_dump(config, sort_keys=False))
    refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect="the manifest m.link.yaml is " + str(inside),
    )


def test_a_base_that_leaves_the_moved_directories_is_refused(flat, capsys):
    system = flat
    inside = _manifest_in_clone(system, False)
    data = yaml.safe_load(inside.read_text())
    (system.parent / "common.yaml").write_text("format: 1\nrepositories: {}\n")
    data["base"] = "../../../../common.yaml"
    inside.write_text(yaml.safe_dump(data, sort_keys=False))
    assert run(system, "show") == 0  # the base is read before the move
    capsys.readouterr()
    refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect="../../../../common.yaml is a relative path between a directory that moves and"
        " one that does not",
    )


@pytest.mark.parametrize("scheme", ["file://", ""])
def test_a_git_base_whose_repo_is_inside_a_moved_directory_is_refused(flat, capsys, scheme):
    system = flat
    clone = system / "core/src/c"
    commit_file(clone, "common.yaml", "format: 1\nrepositories: {}\n")
    manifest = system.parent / "m.manifest.yaml"
    data = yaml.safe_load(manifest.read_text())
    data["base"] = {"url": f"{scheme}{clone}", "path": "common.yaml"}
    manifest.write_text(yaml.safe_dump(data, sort_keys=False))
    assert run(system, "show") == 0  # the base is read before the move
    capsys.readouterr()
    refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect=f"base: the repo {scheme}{clone} is inside a directory that moves",
    )


def test_a_repo_inside_a_moved_directory_named_from_a_git_base_elsewhere_is_refused(flat, capsys):
    # The manifest builds on a file in a repo outside the system, and that file builds on one in
    # a clone inside a directory that moves: the chain is followed into the outer repo, so the
    # move is refused before anything moves.
    system = flat
    clone = system / "core/src/c"
    commit_file(clone, "inner.yaml", "format: 1\nrepositories: {}\n")
    outer = system.parent / "outer"
    outer.mkdir()
    git("init", "-q", "-b", "main", cwd=outer)
    commit_file(
        outer,
        "common.yaml",
        yaml.safe_dump({"format": 1, "base": {"url": str(clone), "path": "inner.yaml"}}),
    )
    manifest = system.parent / "m.manifest.yaml"
    data = yaml.safe_load(manifest.read_text())
    data["base"] = {"url": str(outer), "path": "common.yaml"}
    manifest.write_text(yaml.safe_dump(data, sort_keys=False))
    assert run(system, "show") == 0  # the chain is read before the move
    capsys.readouterr()
    refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect=f"common.yaml: base: the repo {clone} is inside a directory that moves",
    )


def test_a_git_base_is_judged_by_the_repo_at_the_fetch_from_prefix(flat, capsys):
    # With `fetch_from`, a `base` in the git form is read from the repo of its name at the
    # prefix: its published url inside a directory that moves does not stop the move.
    system = flat
    tmp = system.parent
    commit_file(tmp / "remotes/c", "common.yaml", "format: 1\nrepositories: {}\n")
    place = tmp / "place"
    place.mkdir()
    for name in ("u", "c"):
        git("clone", "-q", "--bare", str(tmp / "remotes" / name), str(place / f"{name}.git"))
    config = _config(system)
    config["fetch_from"] = {"prefix": f"{place}/"}
    (system / ".repos-manifest/config.yaml").write_text(yaml.safe_dump(config, sort_keys=False))
    manifest = tmp / "m.manifest.yaml"
    data = yaml.safe_load(manifest.read_text())
    data["base"] = {"url": str(system / "core/src/c"), "path": "common.yaml"}
    manifest.write_text(yaml.safe_dump(data, sort_keys=False))
    assert run(system, "show") == 0
    capsys.readouterr()
    assert run(system, "add-distro", "rolling", "--yes") == 0, capsys.readouterr().err
    assert (system / "jazzy/core/src/c/.git").is_dir()


def _git_bases(system, monkeypatch):
    """The manifest builds on a file in a repo outside the system, which builds on one in a
    second repo; the temporary clones go to a directory of the test's own. The (url, version)
    of each clone made, and that directory."""
    tmp = system.parent
    repos = {}
    for name, text in (
        ("deeper", "format: 1\nrepositories: {}\n"),
        ("outer", None),
    ):
        path = tmp / name
        path.mkdir()
        git("init", "-q", "-b", "main", cwd=path)
        if text is None:
            text = yaml.safe_dump(
                {"format": 1, "base": {"url": str(repos["deeper"]), "path": "deeper.yaml"}}
            )
        commit_file(path, f"{name}.yaml", text)
        repos[name] = path
    manifest = tmp / "m.manifest.yaml"
    data = yaml.safe_load(manifest.read_text())
    data["base"] = {"url": str(repos["outer"]), "path": "outer.yaml"}
    manifest.write_text(yaml.safe_dump(data, sort_keys=False))
    temporary = tmp / "clones-tmp"
    temporary.mkdir()
    monkeypatch.setattr("tempfile.tempdir", str(temporary))
    made = []
    real = fetch.open_repo

    def counting(location, env=None):
        made.append((location.url, location.version))
        return real(location, env)

    monkeypatch.setattr(fetch, "open_repo", counting)
    return made, temporary, [(str(repos[name]), None) for name in ("outer", "deeper")]


def test_each_git_base_is_cloned_once_per_run(flat, capsys, monkeypatch):
    # The move's checks before the question, the same checks under the distro's lock, the
    # manifest read before the question and the one after the move all share the run's clones:
    # each repo is cloned once, so a password is asked for once.
    system = flat
    made, temporary, expected = _git_bases(system, monkeypatch)
    assert run(system, "add-distro", "rolling", "--yes") == 0, capsys.readouterr().err
    assert (system / "rolling").is_dir() and (system / "jazzy/core/src/c/.git").is_dir()
    assert sorted(made) == sorted(expected)
    assert os.listdir(temporary) == []


def test_a_stop_signal_removes_the_run_s_clones(flat, capsys, monkeypatch):
    system = flat
    made, temporary, expected = _git_bases(system, monkeypatch)
    open_then = []

    def stop(*args):
        open_then.append(len(os.listdir(temporary)))
        raise Stopped(signal.SIGINT)

    monkeypatch.setattr(add_distro, "_write_marker", stop)
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    assert "stopped by SIGINT; nothing was changed" in capsys.readouterr().err
    assert open_then == [2]  # both clones open under the lock
    assert sorted(made) == sorted(expected)
    assert os.listdir(temporary) == []


def test_a_local_fetch_from_inside_a_moved_directory_is_refused(flat, capsys):
    system = flat
    config = _config(system)
    config["fetch_from"] = {"prefix": f"{system}/core/src/"}
    (system / ".repos-manifest/config.yaml").write_text(yaml.safe_dump(config, sort_keys=False))
    refused(system, capsys, "rolling", "--yes", expect="`fetch_from.prefix`")


# --- Refusals ------------------------------------------------------------------------------


def test_local_work_moves_with_its_clone(flat, capsys):
    # A changed tracked file, a commit on a local branch and a checkout of a tag whose commit is
    # on no branch of origin: the move renames the clone, and all three are there after it.
    system = flat
    clone = system / "core/src/c"
    git("checkout", "-q", "-b", "local", cwd=clone)
    local = commit_file(clone, "local.txt", "not pushed\n")
    git("checkout", "-q", "--detach", "jazzy", cwd=clone)
    tagged = commit_file(clone, "tagged.txt", "on a tag only\n")
    git("tag", "v1", cwd=clone)
    git("push", "-q", "origin", "v1", cwd=clone)
    git("checkout", "-q", "v1", cwd=clone)
    (clone / "BRANCH").write_text("changed here\n")
    assert run(system, "add-distro", "rolling", "--yes") == 0
    moved = system / "jazzy/core/src/c"
    assert git("status", "--porcelain", cwd=moved) == "M BRANCH"
    assert git("rev-parse", "local", cwd=moved) == local
    assert git("rev-parse", "HEAD", cwd=moved) == tagged
    assert git("describe", "--tags", "--exact-match", cwd=moved) == "v1"
    assert (moved / "BRANCH").read_text() == "changed here\n"


def test_a_clone_with_a_linked_work_tree(flat, capsys, tmp_path):
    system = flat
    git("worktree", "add", "-q", str(tmp_path / "wt"), "-b", "wt", cwd=system / "core/src/c")
    err = refused(system, capsys, "rolling", "--yes", expect="has linked work trees")
    assert str(tmp_path / "wt") in err


def test_a_clone_that_is_a_linked_work_tree(flat, capsys, tmp_path):
    system = flat
    git("worktree", "add", "-q", str(system / "core/src/w"), "-b", "w", cwd=tmp_path / "remotes/u")
    refused(
        system, capsys, "rolling", "--yes", expect=f"{system}/core/src/w: is a linked work tree"
    )


def test_a_nested_repo_no_manifest_names_is_checked(flat, capsys):
    system = flat
    nested = system / "core/src/c/vendor/x"
    nested.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=nested)
    commit_file(nested, "f.txt", "one\n")
    git("worktree", "add", "-q", str(system.parent / "nested-wt"), "-b", "wt", cwd=nested)
    refused(system, capsys, "rolling", "--yes", expect=f"{nested}: has linked work trees")


@pytest.mark.parametrize("holder", ["sync", "build"])
def test_the_distros_lock_held(flat, capsys, holder):
    system = flat
    lock = hold_build_lock(system, "jazzy", holder=holder)
    try:
        refused(
            system,
            capsys,
            "rolling",
            "--yes",
            expect=f"a {holder} of distro jazzy is still running",
        )
    finally:
        os.close(lock)


def test_the_distros_directory_exists(flat, capsys):
    system = flat
    (system / "jazzy").mkdir()
    refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect=f"{system}/jazzy: exists, and the move would create it",
    )


def test_a_name_that_is_an_entry_that_does_not_move(flat, capsys, tmp_path):
    system = flat
    (system / "worktrees").mkdir()
    _manifest(tmp_path, distros=("jazzy", "worktrees"))
    refused(
        system,
        capsys,
        "worktrees",
        "--yes",
        expect=f"{system}/worktrees: exists, does not move, and add-distro would create it",
    )


def test_an_entry_on_another_filesystem(flat, capsys, monkeypatch):
    system = flat
    device = add_distro._device

    def other(path):
        return device(path) + 1 if Path(path).name == "core" else device(path)

    monkeypatch.setattr(add_distro, "_device", other)
    refused(system, capsys, "rolling", "--yes", expect=f"{system}/core: is on another filesystem")


@pytest.mark.parametrize("where", ["core/build", "build"])
def test_a_link_named_build_is_refused_and_not_followed(flat, capsys, tmp_path, where):
    # Refused before the question: the move never removes through a link.
    system = flat
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("not the system's\n")
    shutil.rmtree(system / where)
    (system / where).symlink_to(outside)
    refused(system, capsys, "rolling", "--yes", expect=f"{system}/{where}: is a link")
    assert (outside / "keep.txt").is_file()


def test_a_link_that_appears_at_build_during_a_stopped_move_is_not_followed(
    flat, capsys, tmp_path, monkeypatch
):
    system = flat
    stop = _stop_after(monkeypatch, "_move_resolved")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("not the system's\n")
    shutil.rmtree(system / "jazzy/core/build")
    (system / "jazzy/core/build").symlink_to(outside)
    capsys.readouterr()
    assert run(system, "add-distro", "rolling", "--yes") == 1
    err = capsys.readouterr().err
    assert f"{system}/jazzy/core/build: is a link" in err
    assert "run `repos-manifest add-distro rolling` to finish it" in err
    assert (outside / "keep.txt").is_file()


# --- Stops and their resume ----------------------------------------------------------------


def _stop_after(monkeypatch, step, calls=1):
    """Stop the run with SIGINT once `step` of add_distro has returned `calls` times; `undo()`
    on what is returned puts the step back, and nothing of the test's other patches."""
    original = getattr(add_distro, step)
    done = []

    def stopping(*args, **kwargs):
        result = original(*args, **kwargs)
        done.append(True)
        if len(done) == calls:
            raise Stopped(signal.SIGINT)
        return result

    monkeypatch.setattr(add_distro, step, stopping)
    return _Undo(monkeypatch, step, original)


class _Undo:
    """Puts one patched step back, through the test's monkeypatch, so a failing test leaves
    nothing patched for the next."""

    def __init__(self, monkeypatch, step, original):
        self.args = (monkeypatch, step, original)

    def undo(self):
        monkeypatch, step, original = self.args
        monkeypatch.setattr(add_distro, step, original)


def _uninterrupted(tmp_path, capsys):
    whole = _flat(tmp_path, name="whole")
    assert run(whole, "add-distro", "rolling", "--yes") == 0
    capsys.readouterr()
    return whole


COMMANDS = [
    ("sync",),
    ("build",),
    ("status",),
    ("show",),
    ("init", "../m.manifest.yaml", "--distro", "jazzy", "--yes"),
    ("add-distro", "humble", "--yes"),
]


def _every_command_refuses(system, capsys):
    for argv in COMMANDS:
        before = _unlocked(snapshot(system.parent))
        assert run(system, *argv) == 1, argv
        assert _unlocked(snapshot(system.parent)) == before, argv
        err = capsys.readouterr().err
        assert "a move of this system into a directory per distro was stopped" in err, (argv, err)
        assert "`repos-manifest add-distro rolling` to finish it" in err, (argv, err)


STEPS = [
    "_write_marker",  # 2
    "_remove_record_and_setup",  # 3
    "_move_entries",  # 4
    "_move_resolved",  # 5
    "_remove_output",  # 6
    "_write_config",  # 7
]


@pytest.mark.parametrize("step", STEPS)
def test_a_stop_after_a_step_is_finished_by_add_distro(flat, tmp_path, capsys, monkeypatch, step):
    system = flat
    stop = _stop_after(monkeypatch, step)
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    err = capsys.readouterr().err
    assert (
        "stopped by SIGINT; a move of this system into a directory per distro was stopped; run"
        " `repos-manifest add-distro rolling` to finish it"
    ) in err
    stop.undo()
    assert (system / ".repos-manifest/moving.yaml").is_file()
    _every_command_refuses(system, capsys)
    assert run(system, "add-distro", "rolling", "--yes") == 0
    whole = _uninterrupted(tmp_path, capsys)
    assert _tree(system) == _tree(whole)


def test_a_stop_after_the_last_step_leaves_a_system_add_distro_adds_to(
    flat, tmp_path, capsys, monkeypatch
):
    system = flat
    stop = _stop_after(monkeypatch, "_finish_move")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    assert not os.path.lexists(system / ".repos-manifest/moving.yaml")
    assert _config(system)["layout"] == "distro-dirs"
    assert run(system, "status") == 0
    assert run(system, "add-distro", "rolling", "--yes") == 0
    whole = _uninterrupted(tmp_path, capsys)
    assert _tree(system) == _tree(whole)


def test_a_stop_between_two_renames(flat, tmp_path, capsys, monkeypatch):
    system = flat
    stop = _stop_after(monkeypatch, "_rename", calls=1)
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    assert (system / "jazzy/core").is_dir() and (system / "src").is_dir()
    _every_command_refuses(system, capsys)
    assert run(system, "add-distro", "rolling", "--yes") == 0
    whole = _uninterrupted(tmp_path, capsys)
    assert _tree(system) == _tree(whole)


def test_a_stop_partway_through_the_removal(flat, tmp_path, capsys, monkeypatch):
    system = flat
    original = add_distro._remove_output_dir

    def partly(path, mounts):
        # One file of the first directory there is removed, then the run is stopped.
        files = sorted(p for p in Path(path).rglob("*") if p.is_file())
        if not files:
            return original(path, mounts)
        files[0].unlink()
        raise Stopped(signal.SIGINT)

    monkeypatch.setattr(add_distro, "_remove_output_dir", partly)
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    monkeypatch.setattr(add_distro, "_remove_output_dir", original)
    assert (system / "jazzy/core/build").is_dir()
    _every_command_refuses(system, capsys)
    assert run(system, "add-distro", "rolling", "--yes") == 0
    whole = _uninterrupted(tmp_path, capsys)
    assert _tree(system) == _tree(whole)


def test_both_a_source_and_its_target_stop_the_resume(flat, capsys, monkeypatch):
    system = flat
    stop = _stop_after(monkeypatch, "_rename", calls=1)
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    (system / "jazzy/src").mkdir()
    capsys.readouterr()
    before = _unlocked(snapshot(system.parent))
    assert run(system, "add-distro", "rolling", "--yes") == 1
    assert _unlocked(snapshot(system.parent)) == before
    err = capsys.readouterr().err
    assert f"{system}/src and {system}/jazzy/src are both there" in err
    assert "run `repos-manifest add-distro rolling` to finish it" in err


def test_a_resume_reads_no_manifest_before_the_move_is_finished(
    flat, tmp_path, capsys, monkeypatch
):
    system = flat
    stop = _stop_after(monkeypatch, "_move_entries")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    (tmp_path / "m.manifest.yaml").rename(tmp_path / "away.yaml")
    capsys.readouterr()
    assert run(system, "add-distro", "rolling", "--yes") == 1
    captured = capsys.readouterr()
    assert f"Moved distro jazzy into {system}/jazzy/." in captured.out
    assert "the manifest is what failed; distro jazzy is moved into" in captured.err
    assert not os.path.lexists(system / ".repos-manifest/moving.yaml")
    assert _config(system) == {
        "manifest": "../m.manifest.yaml",
        "layout": "distro-dirs",
        "distros": {"jazzy": {}},
    }
    assert (system / "jazzy/core/src/c/.git").is_dir()
    (tmp_path / "away.yaml").rename(tmp_path / "m.manifest.yaml")
    assert run(system, "add-distro", "rolling", "--yes") == 0


def test_a_resume_reads_the_marker_with_signals_held(flat, capsys, monkeypatch):
    # The marker is read, and the run marked as moving or not, in a held block, both before
    # the lock and again under it.
    system = flat
    stop = _stop_after(monkeypatch, "_move_entries")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    capsys.readouterr()
    original = add_distro.read_marker
    held = []

    def reading(*args):
        held.append(signal.SIGINT in signal.pthread_sigmask(signal.SIG_BLOCK, []))
        return original(*args)

    monkeypatch.setattr(add_distro, "read_marker", reading)
    assert run(system, "add-distro", "rolling", "--yes") == 0, capsys.readouterr().err
    assert held[:2] == [True, True]


def test_a_resume_of_another_name_is_refused(flat, capsys, monkeypatch):
    system = flat
    stop = _stop_after(monkeypatch, "_write_marker")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    capsys.readouterr()
    before = _unlocked(snapshot(system.parent))
    assert run(system, "add-distro", "humble", "--yes") == 1
    assert _unlocked(snapshot(system.parent)) == before
    assert "Run `repos-manifest add-distro rolling` to finish it" in capsys.readouterr().err


class _Terminal(io.StringIO):
    def isatty(self):
        return True


def test_a_resume_then_no_says_the_move_was_done(flat, capsys, monkeypatch):
    # The resume finished the move in this run, so declining the add does not say that
    # nothing was changed.
    system = flat
    stop = _stop_after(monkeypatch, "_move_entries")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    capsys.readouterr()
    monkeypatch.setattr("sys.stdin", _Terminal("n\n"))
    assert run(system, "add-distro", "rolling") == 1
    out = capsys.readouterr().out
    assert f"Moved distro jazzy into {system}/jazzy/." in out
    assert "Nothing was changed." not in out
    assert out.endswith(
        f"Distro jazzy is moved into {system}/jazzy/, and nothing more was changed.\n"
    )
    assert not os.path.lexists(system / ".repos-manifest/moving.yaml")
    assert _config(system)["distros"] == {"jazzy": {}}


def test_a_marker_read_before_another_run_finished_the_move_is_not_replayed(
    flat, capsys, monkeypatch
):
    # Two runs ordered by hand: the second reads moving.yaml, the first then finishes the move
    # and adds the distro, then the second takes the lock. It acts on the disk as it is then.
    system = flat
    stop = _stop_after(monkeypatch, "_write_marker")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    real_lock = add_distro.hold_build_lock
    finished = []

    def first_finishes_then_lock(*args, **kwargs):
        if not finished:
            finished.append(True)
            assert run(system, "add-distro", "rolling", "--yes") == 0
            finished.append(_unlocked(snapshot(system.parent)))
        return real_lock(*args, **kwargs)

    monkeypatch.setattr(add_distro, "hold_build_lock", first_finishes_then_lock)
    capsys.readouterr()
    assert run(system, "add-distro", "rolling", "--yes") == 1
    assert _unlocked(snapshot(system.parent)) == finished[1]
    err = capsys.readouterr().err
    assert "distro rolling is already recorded in this system" in err
    assert sorted(os.listdir(system / ".repos-manifest/resolved")) == ["jazzy", "rolling"]


def test_a_manifest_reached_through_a_link_inside_a_moved_directory_is_refused(flat, capsys):
    # An absolute link inside core's clone to a file beside it would name nothing after the move.
    system = flat
    inside = _manifest_in_clone(system, False)
    (system / "core/src/c/m.link.yaml").symlink_to(inside)
    config = _config(system)
    config["manifest"] = "core/src/c/m.link.yaml"
    (system / ".repos-manifest/config.yaml").write_text(yaml.safe_dump(config, sort_keys=False))
    refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect="the manifest core/src/c/m.link.yaml is reached through a link",
    )


@pytest.mark.parametrize("where", ["core/build", "build", "core/install/share"])
def test_a_manifest_below_output_the_move_removes_is_refused(flat, capsys, where):
    system = flat
    (system / where).mkdir(parents=True, exist_ok=True)
    (system / where / "m.yaml").write_text((system.parent / "m.manifest.yaml").read_text())
    config = _config(system)
    config["manifest"] = f"{where}/m.yaml"
    (system / ".repos-manifest/config.yaml").write_text(yaml.safe_dump(config, sort_keys=False))
    removed = "/".join(where.split("/")[: 1 if where == "build" else 2])
    refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect=f"the manifest {where}/m.yaml is below {system}/{removed}, which the move removes",
    )


def test_a_layer_that_is_not_a_directory_is_refused(flat, capsys, tmp_path):
    system = flat
    (system / "core").rename(tmp_path / "core-away")
    (system / "core").write_text("a file at a layer's place\n")
    refused(system, capsys, "rolling", "--yes", expect=f"{system}/core: is not a directory")


@pytest.mark.parametrize(
    "step, where, expect",
    [
        ("_move_resolved", "jazzy/core", "is not a directory, so the move cannot remove"),
        ("_write_marker", "jazzy", "is there and is not a directory"),
    ],
)
def test_a_file_at_a_place_the_resume_needs_is_named_and_then_finished(
    flat, capsys, monkeypatch, step, where, expect
):
    # A stop the rerun alone cannot finish says what to do first; done, the rerun finishes.
    system = flat
    stop = _stop_after(monkeypatch, step)
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    if os.path.isdir(system / where):
        shutil.rmtree(system / where)
    (system / where).write_text("in the way\n")
    capsys.readouterr()
    for _ in range(2):
        assert run(system, "add-distro", "rolling", "--yes") == 1
        err = capsys.readouterr().err
        assert f"{system}/{where}: {expect}" in err, err
        assert "Move it out of the way; a move of this system" in err, err
        assert "run `repos-manifest add-distro rolling` to finish it" in err, err
    (system / where).unlink()
    assert run(system, "add-distro", "rolling", "--yes") == 0


def _other_device_below_build(monkeypatch):
    """`_device` says each `build/c` is on another filesystem (a mount, say)."""
    device = add_distro._device

    def other(path):
        path = Path(path)
        moved = path.name == "c" and path.parent.name == "build"
        return device(path) + 1 if moved else device(path)

    monkeypatch.setattr(add_distro, "_device", other)


def test_a_mount_below_output_the_move_removes_is_refused(flat, capsys, monkeypatch):
    system = flat
    _other_device_below_build(monkeypatch)
    err = refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect=f"{system}/core/build/c: is on another filesystem than {system}, below"
        f" {system}/core/build, which the move removes",
    )
    assert f"{system}/build/c: is on another filesystem" in err


def test_the_removal_does_not_cross_into_another_filesystem(flat, capsys, monkeypatch):
    # A mount that appears below build/ while the move is stopped is not emptied.
    system = flat
    stop = _stop_after(monkeypatch, "_move_resolved")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    _other_device_below_build(monkeypatch)
    capsys.readouterr()
    assert run(system, "add-distro", "rolling", "--yes") == 1
    err = capsys.readouterr().err
    assert f"{system}/jazzy/core/build/c: is on another filesystem" in err, err
    assert "run `repos-manifest add-distro rolling` to finish it" in err, err
    assert (system / "jazzy/core/build/c/file.txt").is_file()
    monkeypatch.setattr(add_distro, "_device", lambda path: os.lstat(path).st_dev)
    assert run(system, "add-distro", "rolling", "--yes") == 0
    assert not os.path.lexists(system / "jazzy/core/build")


def test_a_link_inside_build_is_removed_not_followed(flat, capsys, tmp_path):
    system = flat
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("not the system's\n")
    (system / "core/build/c/out").symlink_to(outside)
    assert run(system, "add-distro", "rolling", "--yes") == 0
    assert (outside / "keep.txt").is_file()
    assert not os.path.lexists(system / "jazzy/core/build")


@pytest.mark.parametrize("step", ["_write_marker", "_move_resolved"])
def test_a_resume_moves_only_recorded_layers_and_reserved_entries(flat, capsys, monkeypatch, step):
    # A name added to moving.yaml by hand is refused: nothing of it is moved or removed.
    system = flat
    stop = _stop_after(monkeypatch, step)
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    (system / "extra/build").mkdir(parents=True)
    (system / "extra/build/keep.txt").write_text("a person's\n")
    marker = system / ".repos-manifest/moving.yaml"
    data = yaml.safe_load(marker.read_text())
    data["move"].append("extra")
    marker.write_text(yaml.safe_dump(data, sort_keys=False))
    capsys.readouterr()
    err = refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect="`move` names extra, which is neither a layer recorded for distro jazzy nor one"
        " of src, build, install, log",
    )
    assert "Take it out of `move`, then run `repos-manifest add-distro rolling` again" in err
    data["move"].remove("extra")
    marker.write_text(yaml.safe_dump(data, sort_keys=False))
    assert run(system, "add-distro", "rolling", "--yes") == 0
    assert (system / "extra/build/keep.txt").is_file()


def test_a_layers_build_on_another_filesystem_is_refused(flat, capsys, monkeypatch):
    system = flat
    device = add_distro._device

    def other(path):
        path = Path(path)
        mounted = path.name == "build" and path.parent.name == "core"
        return device(path) + 1 if mounted else device(path)

    monkeypatch.setattr(add_distro, "_device", other)
    refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect=f"{system}/core/build: is on another filesystem than {system}, and the move"
        " removes it",
    )


def test_mount_points_are_field_5_of_mountinfo_with_escapes_decoded():
    text = (
        b"22 1 8:1 / / rw,relatime shared:1 - ext4 /dev/sda1 rw\n"
        b"97 22 8:1 /home/me/data /home/me/sys/core/build/my\\040data rw,relatime shared:1"
        b" - ext4 /dev/sda1 rw\n"
        b"98 22 0:50 / /home/me/tab\\011and\\134back rw - tmpfs tmpfs rw\n"
    )
    assert add_distro.mount_points(text) == {
        "/",
        "/home/me/sys/core/build/my data",
        "/home/me/tab\tand\\back",
    }


def test_mount_points_keep_a_carriage_return_in_a_mount_point():
    text = b"22 1 8:1 / /s/build/x\ry rw - ext4 /dev/x rw\n"
    assert add_distro.mount_points(text) == {"/s/build/x\ry"}


def test_mount_points_of_this_process_include_the_root():
    found = add_distro.mount_points()
    if found is None:
        pytest.skip("/proc/self/mountinfo cannot be read here")
    assert "/" in found


def _bind_mounts_below_build(monkeypatch, system, *below):
    """`mount_points` names `<layer>/build/<below>` of each layer, at its place now and after
    the move: a bind mount of a directory of the system's own filesystem, which neither the
    device comparison nor `os.path.ismount` sees."""
    real = add_distro.mount_points()
    if real is None:
        pytest.skip("/proc/self/mountinfo cannot be read here")
    points = set(real)
    for top in (system, system / "jazzy"):
        for layer in (top, top / "core"):
            for each in below:
                points.add(os.path.realpath(layer / "build" / each))
    monkeypatch.setattr(add_distro, "mount_points", lambda: frozenset(points))


@pytest.mark.parametrize("below", ["c", "c/file.txt"])
def test_a_bind_mount_below_output_is_refused(flat, capsys, monkeypatch, below):
    # c/file.txt: a mount of a file, which no walk of the directories below build/ meets.
    system = flat
    _bind_mounts_below_build(monkeypatch, system, below)
    real = os.path.realpath(system)
    err = refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect=f"{real}/core/build/{below}: is a mount point, below {system}/core/build, which"
        " the move removes",
    )
    assert f"{real}/build/{below}: is a mount point" in err


def test_the_pre_walk_reads_the_mount_points_it_is_given(flat):
    system = flat
    mounts = frozenset({os.path.realpath(system / "core/build/c/file.txt")})
    problems = add_distro.output_device_problems(
        system, ["core", "build"], os.lstat(system).st_dev, mounts
    )
    assert problems == [
        f"{os.path.realpath(system)}/core/build/c/file.txt: is a mount point, below"
        f" {system}/core/build, which the move removes; it does not remove a mount point or what"
        " is in it"
    ]
    mounts = frozenset({os.path.realpath(system / "build")})
    problems = add_distro.output_device_problems(
        system, ["core", "build"], os.lstat(system).st_dev, mounts
    )
    assert problems == [
        f"{system}/build: is a mount point, and the move removes it; it does not remove a mount"
        " point or what is in it"
    ]


@pytest.mark.parametrize("below", ["c", "c/file.txt"])
def test_the_removal_reads_the_mount_points_it_is_given(flat, below):
    system = flat
    top = system / "core/build"
    mounts = frozenset({os.path.realpath(top / below)})
    with pytest.raises(add_distro.ManifestError, match="is a mount point"):
        add_distro._remove_output_dir(top, mounts)
    assert (top / "c/file.txt").is_file()


def test_the_removal_does_not_descend_into_a_bind_mount(flat, capsys, monkeypatch):
    # A bind mount that appears below build/ while the move is stopped is not emptied.
    system = flat
    stop = _stop_after(monkeypatch, "_move_resolved")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    real = add_distro.mount_points
    _bind_mounts_below_build(monkeypatch, system, "c")
    capsys.readouterr()
    assert run(system, "add-distro", "rolling", "--yes") == 1
    err = capsys.readouterr().err
    assert f"{os.path.realpath(system)}/jazzy/core/build/c: is a mount point" in err, err
    assert "Unmount it; a move of this system" in err, err
    assert "run `repos-manifest add-distro rolling` to finish it" in err, err
    assert (system / "jazzy/core/build/c/file.txt").is_file()
    monkeypatch.setattr(add_distro, "mount_points", real)
    assert run(system, "add-distro", "rolling", "--yes") == 0
    assert not os.path.lexists(system / "jazzy/core/build")


def _mount_point_below_build(monkeypatch):
    """Where the mount points cannot be read, `os.path.ismount` says each `build/c` is a mount
    point."""
    monkeypatch.setattr(add_distro, "mount_points", lambda: None)
    real = os.path.ismount

    def ismount(path):
        path = Path(path)
        return (path.name == "c" and path.parent.name == "build") or real(path)

    monkeypatch.setattr(os.path, "ismount", ismount)


def test_without_mountinfo_a_mount_point_below_output_is_refused(flat, capsys, monkeypatch):
    system = flat
    _mount_point_below_build(monkeypatch)
    err = refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect=f"{system}/core/build/c: is a mount point, below {system}/core/build, which the"
        " move removes",
    )
    assert f"{system}/build/c: is a mount point" in err


def test_without_mountinfo_the_removal_does_not_descend_into_a_mount_point(
    flat, capsys, monkeypatch
):
    system = flat
    stop = _stop_after(monkeypatch, "_move_resolved")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    real = os.path.ismount
    _mount_point_below_build(monkeypatch)
    capsys.readouterr()
    assert run(system, "add-distro", "rolling", "--yes") == 1
    err = capsys.readouterr().err
    assert f"{system}/jazzy/core/build/c: is a mount point" in err, err
    assert (system / "jazzy/core/build/c/file.txt").is_file()
    monkeypatch.setattr(os.path, "ismount", real)
    assert run(system, "add-distro", "rolling", "--yes") == 0
    assert not os.path.lexists(system / "jazzy/core/build")


needs_permissions = pytest.mark.skipif(
    os.geteuid() == 0, reason="root reads, writes and searches every directory"
)


@needs_permissions
def test_a_directory_below_output_the_user_cannot_empty_is_refused(flat, capsys):
    system = flat
    below = system / "core/build/c"
    below.chmod(0o555)
    try:
        refused(
            system,
            capsys,
            "rolling",
            "--yes",
            expect=f"{below}: is not readable, writable and searchable by you, so the move cannot"
            " remove what is in it; give yourself that permission on it with `chmod u+rwx`",
        )
    finally:
        below.chmod(0o755)
    assert run(system, "add-distro", "rolling", "--yes") == 0


@needs_permissions
def test_a_permission_denied_during_the_removal_names_the_directory(flat, capsys, monkeypatch):
    # A directory made read-only while the move is stopped: the stop names it and the chmod,
    # and once that is done the same command finishes the move.
    system = flat
    stop = _stop_after(monkeypatch, "_move_resolved")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    below = system / "jazzy/core/build/c"
    below.chmod(0o555)
    try:
        capsys.readouterr()
        assert run(system, "add-distro", "rolling", "--yes") == 1
        err = capsys.readouterr().err
        assert (
            f"{below}: permission denied, so the move cannot remove what is in it. Give yourself"
            " read, write and search permission on it with `chmod u+rwx`; a move of this system"
        ) in err, err
        assert "run `repos-manifest add-distro rolling` to finish it" in err, err
    finally:
        below.chmod(0o755)
    assert run(system, "add-distro", "rolling", "--yes") == 0
    assert not os.path.lexists(system / "jazzy/core/build")


@pytest.mark.parametrize(
    "base, removed",
    [("../../build/base.yaml", "core/build"), ("../../../build/base.yaml", "build")],
)
def test_a_base_below_output_the_move_removes_is_refused(flat, capsys, base, removed):
    # Both places move together, so the relative path still leads there; but the move removes
    # the file, and the manifest would no longer read.
    system = flat
    inside = _manifest_in_clone(system, False)
    (system / removed / "base.yaml").write_text("format: 1\nrepositories: {}\n")
    data = yaml.safe_load(inside.read_text())
    data["base"] = base
    inside.write_text(yaml.safe_dump(data, sort_keys=False))
    assert run(system, "show") == 0  # the base is read before the move
    capsys.readouterr()
    refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect=f"{base} is below {system}/{removed}, which the move removes",
    )


# --- The move's safeguards (issue 6) -------------------------------------------------------


@pytest.mark.parametrize("where", ["core/build/c", "build/c", "core"])
def test_add_distro_run_from_inside_the_system_finishes(flat, capsys, where):
    # The move removes a layer's build/, the current directory with it when run from there;
    # add-distro works from the system directory, so the first sync still finishes.
    system = flat
    assert run(system / where, "add-distro", "rolling", "--yes") == 0, capsys.readouterr().err
    assert "Distro rolling is added." in capsys.readouterr().out
    assert (system / "rolling/src/u").is_dir()


def _repo_in_output(system, where):
    fetched = system / where / "fetched"
    fetched.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=fetched)
    commit_file(fetched, "f.txt", "one\n")
    return fetched


@pytest.mark.parametrize("where", ["core/build", "build"])
def test_a_repo_in_output_the_move_removes_may_name_the_system(flat, capsys, where):
    # A repo fetched into a build/ the move removes anyway: a remote naming a path inside the
    # system does not refuse the move.
    system = flat
    fetched = _repo_in_output(system, where)
    git("remote", "add", "origin", str(system / "core/src/c"), cwd=fetched)
    assert run(system, "add-distro", "rolling", "--yes") == 0, capsys.readouterr().err
    assert not os.path.lexists(system / "jazzy" / where)


@pytest.mark.parametrize("tree", ["outside", "core/wt"])
@pytest.mark.parametrize("where", ["core/build", "build"])
def test_a_linked_work_tree_of_a_repo_in_output_the_move_removes_is_refused(
    flat, capsys, tmp_path, where, tree
):
    # The repo goes with the build/ the move removes; a linked work tree of it anywhere else,
    # below a layer that moves too, would lose it.
    system = flat
    fetched = _repo_in_output(system, where)
    place = tmp_path / tree if tree == "outside" else system / tree
    git("worktree", "add", "-q", str(place), "-b", "wt", cwd=fetched)
    refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect=f"{fetched}: is below {system / where}, which the move removes, and has a linked"
        f" work tree {place} outside it, which would lose its repo",
    )


@pytest.mark.parametrize("odd", ["\u2028", "\x0c", "\x85"])
def test_a_linked_work_tree_whose_path_holds_a_line_separator_is_seen_whole(flat, tmp_path, odd):
    # Only a newline ends a line of `git worktree list --porcelain`.
    system = flat
    fetched = _repo_in_output(system, "core/build")
    place = tmp_path / f"a{odd}b"
    git("worktree", "add", "-q", str(place), "-b", "wt", cwd=fetched)
    problems = add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ))
    assert len(problems) == 1 and f"linked work tree {place} outside it" in problems[0]


@pytest.mark.parametrize("where", ["core/build", "build"])
def test_a_linked_work_tree_inside_the_same_output_is_removed_with_its_repo(flat, capsys, where):
    system = flat
    fetched = _repo_in_output(system, where)
    git("worktree", "add", "-q", str(system / where / "wt"), "-b", "wt", cwd=fetched)
    assert run(system, "add-distro", "rolling", "--yes") == 0, capsys.readouterr().err
    assert not os.path.lexists(system / "jazzy" / where)


@pytest.mark.parametrize("where", ["core/build", "build"])
def test_a_work_tree_in_output_of_a_repo_stored_elsewhere_is_not_refused(
    flat, capsys, tmp_path, where
):
    # A linked work tree in build/ of a repo outside it: the repo stays, and so does its other
    # work tree outside; only this one is removed with build/.
    system = flat
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    git("init", "-q", "-b", "main", cwd=elsewhere)
    commit_file(elsewhere, "f.txt", "one\n")
    (system / where).mkdir(parents=True, exist_ok=True)
    git("worktree", "add", "-q", str(system / where / "wt"), "-b", "in", cwd=elsewhere)
    git("worktree", "add", "-q", str(tmp_path / "other-wt"), "-b", "out", cwd=elsewhere)
    assert run(system, "add-distro", "rolling", "--yes") == 0, capsys.readouterr().err
    assert not os.path.lexists(system / "jazzy" / where)


def test_a_work_tree_in_another_output_the_move_removes_is_removed_with_its_repo(flat):
    # The repo in build/ and its work tree in install/ both go; neither loses the other.
    system = flat
    fetched = _repo_in_output(system, "build")
    (system / "install").mkdir(exist_ok=True)
    git("worktree", "add", "-q", str(system / "install/wt"), "-b", "wt", cwd=fetched)
    entries = ["core", "build", "install"]
    assert add_distro.output_repo_problems(system, entries, dict(os.environ)) == []


def test_the_output_walk_does_not_follow_a_link(flat, capsys, tmp_path):
    # A link in build/ to a repo outside the system: the walk does not go through it.
    system = flat
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    git("init", "-q", "-b", "main", cwd=elsewhere)
    commit_file(elsewhere, "f.txt", "one\n")
    git("worktree", "add", "-q", str(tmp_path / "elsewhere-wt"), "-b", "wt", cwd=elsewhere)
    (system / "core/build/link").symlink_to(elsewhere)
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == []


def test_a_git_link_in_output_is_not_followed(flat, tmp_path):
    # A `.git` that is a link, here a broken one, is not a repo the walk asks git about.
    system = flat
    place = system / "core/build/x"
    place.mkdir(parents=True)
    (place / ".git").symlink_to(tmp_path / "nowhere")
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == []


def test_a_bare_repo_in_output_with_a_work_tree_outside_is_refused(flat, tmp_path):
    system = flat
    source = _repo_in_output(system, "core/build")
    bare = system / "core/build/cache.git"
    git("clone", "-q", "--bare", str(source), str(bare), cwd=tmp_path)
    place = tmp_path / "bare-wt"
    git("worktree", "add", "-q", str(place), "-b", "wt", cwd=bare)
    problems = add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ))
    assert problems == [
        f"{bare}: is below {system / 'core/build'}, which the move removes, and has a linked"
        f" work tree {place} outside it, which would lose its repo; remove the work tree"
        f" (`git worktree remove`) or move the repo out of {system / 'core/build'}"
    ]


def _bare_with_outside_tree(system, tmp_path):
    source = _repo_in_output(system, "core/build")
    bare = system / "core/build/cache.git"
    git("clone", "-q", "--bare", str(source), str(bare), cwd=tmp_path)
    git("worktree", "add", "-q", str(tmp_path / "bare-wt"), "-b", "wt", cwd=bare)
    return bare


def test_a_bare_repo_in_output_whose_objects_are_a_link_is_checked(flat, tmp_path):
    system = flat
    bare = _bare_with_outside_tree(system, tmp_path)
    store = tmp_path / "objects-store"
    shutil.move(str(bare / "objects"), str(store))
    (bare / "objects").symlink_to(store)
    problems = add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ))
    assert [each.split(":")[0] for each in problems] == [str(bare)]


@pytest.mark.parametrize("linked", ["HEAD", "refs"])
def test_a_bare_repo_in_output_with_a_link_git_accepts_is_checked(flat, tmp_path, linked):
    # A `HEAD` that is a link to its branch (a legacy symref), or `refs/` kept elsewhere.
    system = flat
    bare = _bare_with_outside_tree(system, tmp_path)
    if linked == "HEAD":
        branch = (bare / "HEAD").read_text().split("refs/", 1)[1].strip()
        (bare / "HEAD").unlink()
        (bare / "HEAD").symlink_to(f"refs/{branch}")
    else:
        store = tmp_path / "refs-store"
        shutil.move(str(bare / "refs"), str(store))
        (bare / "refs").symlink_to(store)
    problems = add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ))
    assert [each.split(":")[0] for each in problems] == [str(bare)]


@pytest.mark.parametrize("kind", ["dot-git", "bare"])
def test_a_repo_in_output_whose_head_is_a_fifo_is_not_opened(flat, kind):
    # Git would wait on reading the FIFO for a writer that never comes.
    system = flat
    fetched = _repo_in_output(system, "core/build")
    gitdir = fetched / ".git" if kind == "dot-git" else fetched
    if kind == "bare":
        shutil.rmtree(fetched / ".git")
        for each in ("objects", "refs"):
            (fetched / each).mkdir()
    else:
        (gitdir / "HEAD").unlink()
    os.mkfifo(gitdir / "HEAD")
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == []


def test_a_git_file_in_output_naming_a_git_dir_whose_head_is_a_fifo_is_not_opened(flat):
    # The `.git` file names a git directory in build/ too; git would wait on its FIFO `HEAD`.
    system = flat
    fetched = _repo_in_output(system, "core/build")
    store = system / "core/build/store.git"
    shutil.move(str(fetched / ".git"), str(store))
    (fetched / ".git").write_text("gitdir: ../store.git\n")
    (store / "HEAD").unlink()
    os.mkfifo(store / "HEAD")
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == []


def test_a_bare_repo_in_output_git_will_not_open_is_refused(flat, tmp_path):
    # With safe.bareRepository=explicit git will not open the bare repo by its directory; the
    # walk does not take it for a plain directory and go into it, it refuses.
    system = flat
    bare = _bare_with_outside_tree(system, tmp_path)
    env = dict(os.environ)
    env.update(
        GIT_CONFIG_COUNT="1",
        GIT_CONFIG_KEY_0="safe.bareRepository",
        GIT_CONFIG_VALUE_0="explicit",
    )
    assert add_distro.output_repo_problems(system, ["core", "build"], env) == [
        f"{bare}: git cannot open it to tell whether it is a bare repo"
        " (`git rev-parse --is-bare-repository` fails), so its work trees cannot be checked,"
        f" and the move removes it with {system / 'core/build'}"
    ]


def test_a_repo_in_output_whose_work_trees_git_cannot_list_is_refused(flat, tmp_path, monkeypatch):
    system = flat
    fetched = _repo_in_output(system, "core/build")
    monkeypatch.setattr(add_distro, "work_trees_why", lambda git: (None, "why"))
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == [
        f"{fetched}: git cannot list its work trees (why), and the move removes it with"
        f" {system / 'core/build'}"
    ]


def _host_git_has_worktree_z():
    printed = subprocess.run(["git", "--version"], capture_output=True, text=True).stdout
    return (gitenv.parse_git_version(printed) or (0, 0)) >= gitenv.GIT_WORKTREE_Z


@pytest.mark.parametrize("version", [(2, 35), (2, 36)])
def test_a_repo_in_output_with_a_work_tree_path_holding_a_newline(
    flat, tmp_path, monkeypatch, version
):
    # Issue #39: a linked work tree outside the removed directory whose path has a newline.
    # Git 2.36 and later list it whole, so the move is refused naming it; an older git's list
    # cannot be read whole, so the move is refused saying why.
    if version >= gitenv.GIT_WORKTREE_Z and not _host_git_has_worktree_z():
        pytest.skip("the host's git has no `worktree list -z`")
    system = flat
    fetched = _repo_in_output(system, "core/build")
    outside = tmp_path / "x\nworktree /y"
    git("worktree", "add", "-q", "--detach", str(outside), cwd=fetched)
    monkeypatch.setattr(update, "git_version", lambda git: version)
    removed = system / "core/build"
    problems = add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ))
    if version >= gitenv.GIT_WORKTREE_Z:
        # Git lists the work tree at its real path, which differs from `outside` when the
        # base temp is under a link.
        assert len(problems) == 1 and f" {os.path.realpath(outside)} " in problems[0], problems
    else:
        assert problems == [
            f"{fetched}: git cannot list its work trees (git 2.35 lists a work-tree path with a"
            " newline ambiguously (git 2.36 or later reads it safely), and this list cannot be"
            f" shown to be free of one), and the move removes it with {removed}"
        ]


@pytest.mark.parametrize("target", ["elsewhere", "nowhere"])
def test_a_git_file_in_output_of_a_repo_not_there_is_not_checked(
    flat, tmp_path, monkeypatch, target
):
    # A `.git` file naming a repo stored elsewhere, or a place that is not there: git is not
    # asked for its work trees, so one it cannot list does not refuse the move.
    system = flat
    place = system / "core/build/x"
    if target == "elsewhere":
        elsewhere = tmp_path / "elsewhere"
        elsewhere.mkdir()
        git("init", "-q", "-b", "main", cwd=elsewhere)
        commit_file(elsewhere, "f.txt", "one\n")
        git("worktree", "add", "-q", str(place), "-b", "wt", cwd=elsewhere)
    else:
        place.mkdir(parents=True)
        (place / ".git").write_text(f"gitdir: {tmp_path / 'nowhere'}\n")
    monkeypatch.setattr(add_distro, "work_trees_why", lambda git: (None, "why"))
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == []


def test_a_repo_in_output_whose_core_worktree_is_outside_is_refused(flat, tmp_path):
    # The main work tree git lists is the common directory's place; the one `core.worktree`
    # names is checked as such.
    system = flat
    fetched = _repo_in_output(system, "core/build")
    outside = tmp_path / "main-wt"
    outside.mkdir()
    git("config", "core.worktree", str(outside), cwd=fetched)
    removed = system / "core/build"
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == [
        f"{fetched}: is below {removed}, which the move removes, and has a work tree {outside}"
        f" outside it (its core.worktree), which would lose its repo; move the repo out of"
        f" {removed}"
    ]


@pytest.mark.parametrize("where", ["config.worktree", "config"])
def test_a_core_worktree_with_worktree_config_is_checked(flat, tmp_path, where):
    # With extensions.worktreeConfig, `core.worktree` belongs in `config.worktree`, which
    # `config --local` does not read; one left in `config` still counts.
    system = flat
    fetched = _repo_in_output(system, "core/build")
    outside = tmp_path / "main-wt"
    outside.mkdir()
    git("config", "extensions.worktreeConfig", "true", cwd=fetched)
    # A linked work tree inside the output too: without the extension git refuses `--worktree`.
    git("worktree", "add", "-q", str(system / "core/build/wt"), "-b", "wt", cwd=fetched)
    scope = "--worktree" if where == "config.worktree" else "--local"
    git("config", scope, "core.worktree", str(outside), cwd=fetched)
    assert (fetched / ".git/config.worktree").exists() == (where == "config.worktree")
    removed = system / "core/build"
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == [
        f"{fetched}: is below {removed}, which the move removes, and has a work tree {outside}"
        f" outside it (its core.worktree), which would lose its repo; move the repo out of"
        f" {removed}"
    ]


def test_a_core_worktree_in_global_config_is_not_the_repos_own(flat, tmp_path):
    # Only the repo's own config says where its work tree is.
    system = flat
    _repo_in_output(system, "core/build")
    outside = tmp_path / "global-wt"
    outside.mkdir()
    config = tmp_path / "global-config"
    config.write_text(f"[core]\n\tworktree = {outside}\n")
    env = dict(os.environ, GIT_CONFIG_GLOBAL=str(config))
    assert add_distro.output_repo_problems(system, ["core", "build"], env) == []


def test_a_core_worktree_ending_in_a_blank_is_checked_at_its_own_path(flat, tmp_path):
    # `main-wt ` is there and `main-wt` is not: the blank is part of the path.
    system = flat
    fetched = _repo_in_output(system, "core/build")
    outside = tmp_path / "main-wt "
    outside.mkdir()
    git("config", "core.worktree", str(outside), cwd=fetched)
    removed = system / "core/build"
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == [
        f"{fetched}: is below {removed}, which the move removes, and has a work tree {outside}"
        f" outside it (its core.worktree), which would lose its repo; move the repo out of"
        f" {removed}"
    ]


@pytest.mark.parametrize("lock", [None, "", "on a drive"])
def test_a_linked_work_tree_whose_directory_is_not_there_is_refused(flat, tmp_path, lock):
    # Gone for good or on a device not mounted now cannot be told, locked or not (git before
    # 2.31 does not list the lock): the move fails closed, and prune clears a gone one.
    system = flat
    fetched = _repo_in_output(system, "core/build")
    place = tmp_path / "unmounted-wt"
    git("worktree", "add", "-q", str(place), "-b", "wt", cwd=fetched)
    if lock is not None:
        git("worktree", "lock", *(["--reason", lock] if lock else []), str(place), cwd=fetched)
    shutil.rmtree(place)
    removed = system / "core/build"
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == [
        f"{fetched}: is below {removed}, which the move removes, and has a linked work tree"
        f" {place} that is not there now, which would lose its repo if it comes back; run"
        f" `git worktree prune` if it is gone for good (a locked one is kept until `git worktree"
        f" unlock`), bring it back (mount it) and remove it (`git worktree remove`) if it is"
        f" not, or move the repo out of {removed}"
    ]


@pytest.mark.parametrize("lock", [False, True])
def test_a_linked_work_tree_not_there_inside_the_output_goes_with_its_repo(flat, lock):
    system = flat
    fetched = _repo_in_output(system, "core/build")
    place = system / "core/build/wt"
    git("worktree", "add", "-q", str(place), "-b", "wt", cwd=fetched)
    if lock:
        git("worktree", "lock", str(place), cwd=fetched)
    shutil.rmtree(place)
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == []


def test_a_core_worktree_whose_directory_is_gone_does_not_refuse(flat, tmp_path):
    # A single repo's own checkout, recorded nowhere else: gone, it has nothing to lose.
    system = flat
    fetched = _repo_in_output(system, "core/build")
    git("config", "core.worktree", str(tmp_path / "gone-main-wt"), cwd=fetched)
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == []


@pytest.mark.skipif(os.geteuid() == 0, reason="root searches any directory")
@pytest.mark.parametrize("kind", ["linked", "core.worktree"])
def test_a_work_tree_behind_a_directory_that_cannot_be_searched_is_refused(flat, tmp_path, kind):
    # Whether it is there cannot be told, so it is not taken as gone.
    system = flat
    fetched = _repo_in_output(system, "core/build")
    locked = tmp_path / "locked"
    place = locked / "wt"
    if kind == "linked":
        git("worktree", "add", "-q", str(place), "-b", "wt", cwd=fetched)
    else:
        place.mkdir(parents=True)
        git("config", "core.worktree", str(place), cwd=fetched)
    removed = system / "core/build"
    locked.chmod(0o600)
    try:
        problems = add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ))
    finally:
        locked.chmod(0o755)
    if kind == "linked":
        assert problems == [
            f"{fetched}: cannot tell whether its work tree {place} is there, and the move removes"
            f" the repo with {removed}; give yourself search permission on the directories on"
            " its way"
        ]
    else:
        # Git itself cannot enter that work tree, so it refuses before the check is reached.
        assert problems == [
            f"{fetched}: git cannot find its common git directory"
            " (`git rev-parse --git-common-dir` fails), so its work trees cannot be checked,"
            f" and the move removes it with {removed}"
        ]


@pytest.mark.skipif(os.geteuid() == 0, reason="root searches any directory")
def test_a_path_is_missing_only_when_confirmed(tmp_path):
    assert add_distro._missing(str(tmp_path / "none")) is True
    (tmp_path / "file").write_text("")
    assert add_distro._missing(str(tmp_path / "file" / "below")) is True
    assert add_distro._missing(str(tmp_path)) is False
    locked = tmp_path / "locked"
    (locked / "wt").mkdir(parents=True)
    locked.chmod(0o600)
    try:
        assert add_distro._missing(str(locked / "wt")) is None
    finally:
        locked.chmod(0o755)


def test_a_git_fifo_in_output_is_not_read(flat):
    # Reading a FIFO would wait for a writer; one is not a repo pointer.
    system = flat
    place = system / "core/build/x"
    place.mkdir(parents=True)
    os.mkfifo(place / ".git")
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == []


def test_a_git_link_does_not_hide_a_repo_below_it(flat, tmp_path):
    # A `.git` link is not followed, and the directory it is in is still walked.
    system = flat
    place = system / "core/build"
    (place / ".git").symlink_to(tmp_path / "nowhere")
    fetched = _repo_in_output(system, "core/build")
    git("worktree", "add", "-q", str(tmp_path / "wt"), "-b", "wt", cwd=fetched)
    problems = add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ))
    assert [each.split(":")[0] for each in problems] == [str(fetched)]


def test_a_repo_nested_in_a_repo_in_output_is_checked(flat, tmp_path):
    system = flat
    outer = _repo_in_output(system, "core/build")
    nested = outer / "nested"
    nested.mkdir()
    git("init", "-q", "-b", "main", cwd=nested)
    commit_file(nested, "f.txt", "one\n")
    git("worktree", "add", "-q", str(tmp_path / "nested-wt"), "-b", "wt", cwd=nested)
    problems = add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ))
    assert [each.split(":")[0] for each in problems] == [str(nested)]


def test_the_output_walk_stops_at_a_mount_point_of_the_same_filesystem(flat, tmp_path, monkeypatch):
    # A bind mount of the same filesystem: output_device_problems refuses it, and the repo walk
    # does not go into it.
    system = flat
    fetched = _repo_in_output(system, "core/build")
    git("worktree", "add", "-q", str(tmp_path / "wt"), "-b", "wt", cwd=fetched)
    real = add_distro.mount_points()
    monkeypatch.setattr(
        add_distro,
        "mount_points",
        lambda: (real or frozenset()) | {os.path.realpath(fetched)},
    )
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == []


def test_the_output_walk_stops_at_another_filesystem(flat, tmp_path, monkeypatch):
    # output_device_problems refuses a directory on another filesystem; the repo walk does not
    # go into it, so a slow mount does not hold up the refusal.
    system = flat
    fetched = _repo_in_output(system, "core/build")
    git("worktree", "add", "-q", str(tmp_path / "wt"), "-b", "wt", cwd=fetched)
    original = add_distro._device
    monkeypatch.setattr(
        add_distro, "_device", lambda path: -1 if Path(path) == fetched else original(path)
    )
    assert add_distro.output_repo_problems(system, ["core", "build"], dict(os.environ)) == []


def test_a_repo_in_a_build_directory_inside_a_clone_is_still_checked(flat, capsys):
    # Only the build/ the move removes is left out of the walk; a build/ inside a repo moves.
    system = flat
    nested = system / "core/src/c/build/x"
    nested.mkdir(parents=True)
    git("init", "-q", "-b", "main", cwd=nested)
    commit_file(nested, "f.txt", "one\n")
    git("worktree", "add", "-q", str(system.parent / "nested-wt"), "-b", "wt", cwd=nested)
    refused(system, capsys, "rolling", "--yes", expect=f"{nested}: has linked work trees")


def _records_gone(system):
    shutil.rmtree(system / ".repos-manifest/resolved")
    os.unlink(system / ".repos-manifest/state.yaml")


def test_a_layer_directory_recorded_nowhere_refuses_the_move(flat, capsys):
    # The flat system lost its resolved files and state.yaml: the move would not know of core
    # and would leave it behind, so it is refused, naming a plain sync, which records it again.
    system = flat
    _records_gone(system)
    refused(
        system,
        capsys,
        "rolling",
        "--yes",
        expect=f"{system}/core: is a layer directory (it holds src/) that neither"
        " .repos-manifest/resolved/layers.txt nor state.yaml records for distro jazzy, so the"
        " move would leave it behind; run `repos-manifest sync`, which records the manifest's"
        " layers again, or, if it is not a layer of this system, move it out of the way",
    )
    assert run(system, "sync") == 0
    capsys.readouterr()
    assert run(system, "add-distro", "rolling", "--yes") == 0, capsys.readouterr().err
    assert (system / "jazzy/core/src/c").is_dir()
    assert not os.path.lexists(system / "core")


def test_an_unrelated_directory_at_the_root_does_not_refuse_the_move(flat, capsys):
    system = flat
    (system / "docs").mkdir()
    (system / "docs/notes.txt").write_text("a person's own\n")
    (system / "empty").mkdir()
    assert run(system, "add-distro", "rolling", "--yes") == 0, capsys.readouterr().err
    assert (system / "docs/notes.txt").is_file()
    assert (system / "empty").is_dir()


@needs_permissions
def test_an_unsearchable_directory_at_the_root_refuses_the_move(flat, capsys):
    # The move cannot tell whether a directory it cannot search is a layer it would leave
    # behind, so it refuses (this reverses PR 35, which let one through).
    system = flat
    secret = system / "secret"
    secret.mkdir(mode=0o000)
    try:
        refused(
            system,
            capsys,
            "rolling",
            "--yes",
            expect=f"{secret}: cannot be searched by you, so the move cannot tell whether it is"
            " a layer directory (one that holds src/), which it would leave behind; give"
            " yourself that permission on it with `chmod u+rwx`, or, if it is not a layer of"
            " this system, move it out of the way",
        )
    finally:
        secret.chmod(0o755)
    assert run(system, "add-distro", "rolling", "--yes") == 0, capsys.readouterr().err
    assert secret.is_dir()


def test_the_unsearchable_advice_names_chown_for_a_directory_of_another_user(tmp_path, monkeypatch):
    directory = tmp_path / "it has space"
    directory.mkdir()
    uid = os.geteuid()
    monkeypatch.setattr(add_distro.os, "geteuid", lambda: uid + 1)
    text = add_distro._unsearchable_problem(directory)
    assert f"is owned by another user (uid {uid})" in text, text
    assert f"`sudo chown -R \"$USER\" '{directory}'`, then, if it is still refused," in text, text
    assert f"`chmod u+rwx '{directory}'`" in text, text
    assert "or, if it is not a layer of this system, move it out of the way" in text, text


def test_a_layer_directory_recorded_nowhere_is_refused_again_under_the_lock(
    flat, capsys, monkeypatch
):
    # The records go between the question and the distro's lock: the checks made again under
    # the lock refuse the move, with nothing moved.
    system = flat
    original = add_distro.hold_build_lock

    def records_gone_first(*args, **kwargs):
        _records_gone(system)
        return original(*args, **kwargs)

    monkeypatch.setattr(add_distro, "hold_build_lock", records_gone_first)
    assert run(system, "add-distro", "rolling", "--yes") == 1
    err = capsys.readouterr().err
    assert f"{system}/core: is a layer directory (it holds src/)" in err, err
    assert "run `repos-manifest sync`" in err
    assert (system / "core/src/c").is_dir()
    assert not os.path.lexists(system / "jazzy")
    assert not os.path.lexists(system / ".repos-manifest/moving.yaml")
    assert _config(system)["layout"] == "flat"


def _signal_at(monkeypatch, block, when):
    """SIGINT sent at the `block`-th `signals_held()` of add_distro: just before it is entered
    (`before`), or inside it, held until it ends (`inside`)."""
    original = add_distro.signals_held
    calls = []

    @contextlib.contextmanager
    def held(*args, **kwargs):
        calls.append(True)
        if len(calls) == block and when == "before":
            os.kill(os.getpid(), signal.SIGINT)
        with original(*args, **kwargs):
            yield
            if len(calls) == block and when == "inside":
                os.kill(os.getpid(), signal.SIGINT)

    monkeypatch.setattr(add_distro, "signals_held", held)


# The blocks of a run: 1 the marker's read, then the move's: 2 the marker's write, 3 config.yaml's
# (step 7), 4 the marker's removal.
def test_a_signal_just_before_the_marker_is_written_says_nothing_was_changed(
    flat, capsys, monkeypatch
):
    system = flat
    _signal_at(monkeypatch, 2, "before")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    err = capsys.readouterr().err
    assert "stopped by SIGINT; nothing was changed" in err, err
    assert not os.path.lexists(system / ".repos-manifest/moving.yaml")


def test_a_signal_while_the_marker_is_written_says_the_move_was_stopped(flat, capsys, monkeypatch):
    system = flat
    _signal_at(monkeypatch, 2, "inside")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    err = capsys.readouterr().err
    assert "stopped by SIGINT; a move of this system into a directory per distro was stopped" in err
    assert (system / ".repos-manifest/moving.yaml").is_file()


def test_a_signal_while_the_marker_is_removed_says_the_move_is_done(flat, capsys, monkeypatch):
    system = flat
    _signal_at(monkeypatch, 4, "inside")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    err = capsys.readouterr().err
    assert (
        "stopped by SIGINT; distro jazzy is moved into a directory of its own and distro rolling"
        " is not added; run `repos-manifest add-distro rolling` to add it"
    ) in err, err
    assert not os.path.lexists(system / ".repos-manifest/moving.yaml")
    assert _config(system)["layout"] == "distro-dirs"


@needs_permissions
@pytest.mark.parametrize("owner", ["you", "another"])
def test_the_permission_advice_names_chown_for_a_directory_of_another_user(
    tmp_path, monkeypatch, owner
):
    directory = tmp_path / "it has space"
    directory.mkdir(mode=0o555)
    if owner == "another":
        uid = os.geteuid()
        monkeypatch.setattr(add_distro.os, "geteuid", lambda: uid + 1)
    try:
        found = add_distro._permission_problem(directory)
        denied = str(add_distro._permission_denied(directory))
    finally:
        directory.chmod(0o755)
    chown = f"`sudo chown -R \"$USER\" '{directory}'`, then, if it is still refused,"
    for text in (found, denied):
        if owner == "another":
            assert f"is owned by another user (uid {os.stat(directory).st_uid})" in text, text
            assert chown in text, text
            # The mode (here 0555) may still refuse the user once the directory is theirs.
            assert f"`chmod u+rwx '{directory}'`" in text, text
        else:
            assert "chmod u+rwx" in text and "chown" not in text, text


@pytest.mark.parametrize("step, calls", [("hold_build_lock", 1), ("read_marker", 2)])
def test_a_signal_as_a_resume_begins_says_the_move_was_stopped(
    flat, capsys, monkeypatch, step, calls
):
    # The run is marked as moving once the marker is read, so a stop while the resume waits
    # for the lock or reads the marker again names the stopped move and how to finish it.
    system = flat
    stop = _stop_after(monkeypatch, "_write_marker")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    capsys.readouterr()
    _stop_after(monkeypatch, step, calls)
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    err = capsys.readouterr().err
    assert (
        "stopped by SIGINT; a move of this system into a directory per distro was stopped; run"
        " `repos-manifest add-distro rolling` to finish it"
    ) in err, err
    assert (system / ".repos-manifest/moving.yaml").is_file()
    assert _config(system)["layout"] == "flat"


# --- The tools, found from where the run was started (issue 36) ----------------------------


@pytest.mark.parametrize("entry", ["fakebin", ""])
def test_a_git_in_a_relative_path_entry_is_not_run(flat, capsys, monkeypatch, tmp_path, entry):
    # add-distro runs from the system directory; a relative or empty PATH entry would find a
    # git there, for this tool and for the git `vcs import` runs. Neither is the git run.
    system = flat
    ran = tmp_path / "fake-git-ran"
    fake = system / entry / "git" if entry else system / "git"
    fake.parent.mkdir(exist_ok=True)
    fake.write_text(f"#!/bin/sh\necho \"$@\" >> '{ran}'\nexit 1\n")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{entry}{os.pathsep}{os.environ['PATH']}")
    assert run(system, "add-distro", "rolling", "--yes") == 0, capsys.readouterr().err
    assert not ran.exists(), ran.read_text()
    assert (system / "rolling/src/u").is_dir()


def test_a_git_only_in_a_relative_path_entry_is_refused(tmp_path, monkeypatch):
    fake = tmp_path / "fakebin/git"
    fake.parent.mkdir()
    fake.write_text("#!/bin/sh\nexit 0\n")
    fake.chmod(0o755)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", "fakebin")
    with pytest.raises(Refusal, match="`git` is not found on PATH"):
        require_git()


def test_the_run_is_given_a_path_without_relative_entries(monkeypatch):
    monkeypatch.setenv("PATH", f"{os.pathsep}fakebin{os.pathsep}{os.environ['PATH']}")
    path = require_git()["PATH"].split(os.pathsep)
    assert path and all(each and os.path.isabs(each) for each in path), path


def test_the_git_checks_are_given_a_path_without_relative_entries(monkeypatch):
    # require_git's own runs of git (--local-env-vars, --version) look in no relative entry.
    seen = []
    original = gitenv.subprocess.run

    def recording(*args, **kwargs):
        seen.append(kwargs.get("env"))
        return original(*args, **kwargs)

    monkeypatch.setattr(gitenv.subprocess, "run", recording)
    monkeypatch.setenv("PATH", f"{os.pathsep}fakebin{os.pathsep}{os.environ['PATH']}")
    require_git()
    assert len(seen) == 2
    for env in seen:
        path = env["PATH"].split(os.pathsep)
        assert path and all(each and os.path.isabs(each) for each in path), path


def test_a_resume_needs_no_tools(flat, capsys, monkeypatch, tmp_path):
    # The stopped move is finished with no git on PATH; the add after it is then refused.
    system = flat
    stop = _stop_after(monkeypatch, "_move_entries")
    assert run(system, "add-distro", "rolling", "--yes") == 128 + signal.SIGINT
    stop.undo()
    capsys.readouterr()
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    assert run(system, "add-distro", "rolling", "--yes") == 1
    captured = capsys.readouterr()
    assert f"Moved distro jazzy into {system}/jazzy/." in captured.out
    assert "is not found" in captured.err, captured.err
    assert not os.path.lexists(system / ".repos-manifest/moving.yaml")
    assert _config(system)["layout"] == "distro-dirs"
