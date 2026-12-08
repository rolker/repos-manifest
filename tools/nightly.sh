#!/usr/bin/env bash
# Run the test suite unattended, for a scheduled job on a development machine.
#
# Usage, from the top of a checkout:
#   tools/nightly.sh --out <dir> --deadline <epoch seconds> [--jobs <n>]
#
# --out       a directory for this run's work, outside the checkout: the virtual environment,
#             pip's cache and the test results (junit.xml) go there. Made when missing.
# --deadline  the time, in seconds since the epoch, by which the run must have stopped.
# --jobs      accepted and ignored: the suite runs in one process.
#
# It makes a virtual environment in <dir>, installs the package with its test extra, and runs
# pytest with REPOS_MANIFEST_REQUIRE_COLCON=1, as CI does, so the tests that need colcon and
# cmake fail rather than skip when either is missing; colcon, cmake and git must be on PATH.
#
# Exit codes:
#   0    the tests passed
#   1    tests failed
#   2    the branch is at fault: pytest could not run its tests (a collection error, such as a
#        test module that does not import, an internal error, a usage or conftest error, no
#        tests collected)
#   4    the tests could not be run for a reason outside the code: a usage error, colcon, cmake
#        or git not on PATH, no venv, pip or the network, or a step killed (SIGKILL) from outside
#        or exiting 124 before the deadline. A failed install can also come from the branch's own
#        broken package metadata (pyproject.toml); pip's error does not tell the two apart, so
#        read the log before blaming the machine
#   124  the deadline came first
#   143  stopped by TERM (130 by INT, 129 by HUP)
#
# A runner that stops the script with TERM must allow it at least 6 seconds before a KILL:
# timeout forwards the TERM to the step and waits 5 seconds before it KILLs the step.
# A runner must also stop what the run leaves behind: some tests start the tool in a session of
# its own, which timeout's signal to its process group does not reach.
set -u

usage() {
    sed -n '4,5p' "$0" | sed 's/^# \{0,1\}//' >&2
    exit 4
}

out="" deadline="" jobs=""
while [ $# -gt 0 ]; do
    case "$1" in
        --out) out="${2:-}"; shift 2 || usage ;;
        --deadline) deadline="${2:-}"; shift 2 || usage ;;
        --jobs) jobs="${2:-}"; shift 2 || usage ;;
        -h | --help) usage ;;
        *) echo "nightly: unknown argument: $1" >&2; usage ;;
    esac
done
[ -n "$out" ] && [ -n "$deadline" ] || usage
case "$deadline" in '' | *[!0-9]*) echo "nightly: --deadline is not a number" >&2; exit 4 ;; esac
deadline=$((10#$deadline))
: "$jobs"

top="$(cd "$(dirname "$0")/.." && pwd)" || exit 4
mkdir -p "$out" || exit 4
out="$(cd "$out" && pwd)" || exit 4
venv="$out/venv"
# A reused --out must not show an earlier run's results as this run's.
rm -f "$out/junit.xml" || exit 4

child=""
stop() {
    if [ -n "$child" ]; then
        kill -TERM "$child" 2>/dev/null
        wait "$child" 2>/dev/null
    fi
    exit "$1"
}
trap 'stop 143' TERM
trap 'stop 130' INT
trap 'stop 129' HUP

# Run a command with what is left before the deadline, in the background so a signal is
# handled at once. Its exit status is in $status. timeout sends TERM 6 seconds before the deadline
# and KILL 5 seconds later, so the run has stopped by then even though date +%s rounds down; with
# under 10 seconds left a step is not started. A cut exits 124; a 124 or 137 before the cut is not
# the deadline (a SIGKILL from outside, the OOM killer, a command that itself exits 124), and
# exits 4.
#
# A background job of a non-interactive shell starts with SIGINT and SIGQUIT ignored, and
# everything it runs inherits that: the tests that stop the tool with either would then fail.
# env puts the defaults back before the command starts.
run() {
    local now left cut
    now=$(date +%s)
    left=$((deadline - now))
    if [ "$left" -lt 10 ]; then
        echo "nightly: the deadline came before: $*" >&2
        exit 124
    fi
    cut=$((now + left - 6))
    env --default-signal=INT,QUIT timeout -k 5 "$((left - 6))" "$@" &
    child=$!
    wait "$child"
    status=$?
    child=""
    if [ "$status" -eq 124 ] || [ "$status" -eq 137 ]; then
        if [ "$(date +%s)" -ge "$cut" ]; then
            echo "nightly: the deadline came during: $*" >&2
            exit 124
        fi
        echo "nightly: exit $status before the deadline (a kill from outside?): $*" >&2
        exit 4
    fi
}

for tool in colcon cmake git; do
    command -v "$tool" >/dev/null || { echo "nightly: $tool is not on PATH" >&2; exit 4; }
done

# Only for the log: bounded, and its failure does not stop the run.
echo "nightly: testing $(timeout -k 2 10 git -C "$top" rev-parse --short HEAD 2>/dev/null || echo '(commit unknown)')"

run python3 -m venv "$venv"
[ "$status" -eq 0 ] || { echo "nightly: could not make a virtual environment" >&2; exit 4; }

export PIP_CACHE_DIR="$out/pip-cache" PIP_DISABLE_PIP_VERSION_CHECK=1
run "$venv/bin/pip" install --quiet -e "${top}[test]"
[ "$status" -eq 0 ] || { echo "nightly: could not install the package and its test extra" >&2; exit 4; }

export PATH="$venv/bin:$PATH" REPOS_MANIFEST_REQUIRE_COLCON=1
cd "$top" || exit 4
run "$venv/bin/python" -m pytest -p no:cacheprovider --junitxml="$out/junit.xml" tests
case "$status" in
    0) echo "nightly: the tests passed"; exit 0 ;;
    2 | 3 | 4 | 5) echo "nightly: pytest could not run the tests (pytest exit $status)" >&2; exit 2 ;;
    *) echo "nightly: the tests failed (pytest exit $status)" >&2; exit 1 ;;
esac
