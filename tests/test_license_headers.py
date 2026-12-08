# SPDX-License-Identifier: Apache-2.0
"""Every tracked Python file starts with the project's SPDX license line, so a file copied out
of the repo keeps its terms."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
HEADER = "# SPDX-License-Identifier: Apache-2.0"


def _tracked_python_files():
    if shutil.which("git") is None:
        pytest.skip("git is not installed")
    top = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "LC_ALL": "C"},
    )
    if top.returncode != 0:
        if "not a git repository" in top.stderr:
            pytest.skip("not a git work tree")
        pytest.fail("git rev-parse failed: " + top.stderr.strip())
    toplevel = Path(top.stdout.strip()).resolve()
    if toplevel != ROOT.resolve():
        pytest.skip(f"inside another git work tree ({toplevel}), not the project's own")
    result = subprocess.run(
        ["git", "ls-files", "*.py"], cwd=ROOT, capture_output=True, text=True, check=True
    )
    return [ROOT / line for line in result.stdout.splitlines() if line]


def test_every_tracked_python_file_starts_with_the_spdx_line():
    files = _tracked_python_files()
    assert files, "git ls-files found no Python files"
    missing = []
    for path in files:
        with path.open(encoding="utf-8") as f:
            first = f.readline().rstrip("\n")
        if first != HEADER:
            missing.append(str(path.relative_to(ROOT)))
    assert not missing, "files without the SPDX line:\n" + "\n".join(missing)
