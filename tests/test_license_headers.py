# SPDX-License-Identifier: Apache-2.0
"""Every tracked Python file starts with the project's SPDX license line, so a file copied out
of the repo keeps its terms."""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
HEADER = "# SPDX-License-Identifier: Apache-2.0"


def _tracked_python_files():
    if shutil.which("git") is None:
        pytest.skip("git is not installed")
    result = subprocess.run(
        ["git", "ls-files", "*.py"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        pytest.skip("not a git work tree: " + result.stderr.strip())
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
