# Plan: Publish repos-manifest on PyPI

## Issue

https://github.com/rolker/repos-manifest/issues/17

## Context

The package builds with setuptools (`pyproject.toml`, version `0.1.0`, `license = { text = ... }`,
`setuptools>=68`) and is installed only from git (`README.md` "Installing", pinned to `@v0.1.0`).
CI (`.github/workflows/test.yml`) runs pre-commit on pull requests and the tests after a push to
`main`; nothing builds the distribution. The owner wants the PyPI name reserved now
(2026-12-08), through trusted publishing (OIDC, no stored token). The Checkpoint of 13:02 fixes
the mechanism: TestPyPI by a manual run, PyPI only by a `v*` tag, a tag/version guard, a build
check on pull requests, absolute README links.

## What the owner types into PyPI (one place, exact)

Both forms are "Add a new pending publisher", GitHub tab:

| Field | pypi.org | test.pypi.org |
|---|---|---|
| PyPI Project Name | `repos-manifest` | `repos-manifest` |
| Owner | `rolker` | `rolker` |
| Repository name | `repos-manifest` | `repos-manifest` |
| Workflow name | `release.yml` | `release.yml` |
| Environment name | `pypi` | `testpypi` |

GitHub creates the `pypi` and `testpypi` environments on the first job that names them;
creating them first (Settings > Environments) is optional, and is where a required reviewer
on `pypi` would go.

## Approach

1. **`.github/workflows/release.yml`** (new). Triggers: `push` of tags `v*`, and
   `workflow_dispatch`. Top-level `permissions: contents: read`.
   - Job `build`: checkout, `actions/setup-python@v5` (3.12), `pip install build twine`,
     `python -m build`, `twine check --strict dist/*`. On a tag, fail unless
     `dist/repos_manifest-${GITHUB_REF_NAME#v}.tar.gz` exists (the built version equals the tag),
     before any upload. Upload `dist/` with `actions/upload-artifact@v4`.
   - Job `publish-testpypi`: `if: github.event_name == 'workflow_dispatch'`, `needs: build`,
     `environment: testpypi`, `permissions: id-token: write`; download the artifact, then
     `pypa/gh-action-pypi-publish@release/v1` with
     `repository-url: https://test.pypi.org/legacy/` and `skip-existing: true` (a second trial
     of the same version is not an error).
   - Job `publish-pypi`: `if: github.event_name == 'push' && startsWith(github.ref, 'refs/tags/v')`,
     `needs: build`, `environment: pypi`, `permissions: id-token: write`; download, then
     `pypa/gh-action-pypi-publish@release/v1` with no repository URL.
   A TestPyPI failure never blocks the tag's run: the two uploads are separate runs.
2. **`.github/workflows/test.yml`**: add job `package` (pull requests and pushes): build and
   `twine check --strict dist/*`, so a packaging error shows on the PR.
3. **`pyproject.toml`**: `version = "0.2.0"`; `requires = ["setuptools>=77"]`;
   `license = "Apache-2.0"`, `license-files = ["LICENSE"]`, no `License ::` classifier;
   `[project.urls]` Homepage/Repository `https://github.com/rolker/repos-manifest`, Issues
   `.../issues`; classifiers: `Development Status :: 3 - Alpha`, `Environment :: Console`,
   `Intended Audience :: Developers`, `Operating System :: POSIX :: Linux`,
   `Programming Language :: Python :: 3` and `:: 3.10` to `:: 3.14`,
   `Topic :: Software Development :: Build Tools`.
4. **`README.md`**: the 13 lines of relative links become
   `https://github.com/rolker/repos-manifest/blob/main/...` (anchors kept). "Installing" leads with
   `pipx install repos-manifest`, `pipx install 'repos-manifest[vcs]'` and the venv `pip` lines;
   the git route stays for unreleased work, naming `@main`; "not published on PyPI yet" and the
   line at 299 go; one sentence that the manifest format may still change before 1.0.
5. **`src/repos_manifest/sync.py`**: the comment above `VCS_HINT` ("not published there yet")
   is rewritten; the hint's text is unchanged (it adds `vcs` to an install of any origin, and
   `tests/test_init_refusals.py` pins it).
6. **Verify locally** (ADR-0009: a venv in the session scratchpad): `python -m build`,
   `twine check --strict dist/*`, install the wheel in a fresh venv, `repos-manifest --version`
   prints `0.2.0`, `--help` runs; `pre-commit run --all-files`; `pytest tests/test_cli.py` only
   (no full suite). `actionlint` on both workflows if available. The PR description says the
   upload steps are unrun until the owner's dispatch and tag.

## Files to Change

| File | Change |
|------|--------|
| `.github/workflows/release.yml` | New: build, guard, TestPyPI on dispatch, PyPI on `v*` tag |
| `.github/workflows/test.yml` | New `package` job: build + `twine check` |
| `pyproject.toml` | Version, setuptools floor, SPDX license, URLs, classifiers |
| `README.md` | Absolute links; PyPI install lines; git route at `main`; pre-1.0 note |
| `src/repos_manifest/sync.py` | Stale comment above `VCS_HINT` |

## Prior Art

PyPA's "Publishing package distribution releases using GitHub Actions" guide: build job +
artifact + per-index publish jobs with `id-token: write` and `pypa/gh-action-pypi-publish`.
Taken whole, except TestPyPI runs on dispatch rather than on every push (Checkpoint).
`hatch-vcs`/`setuptools-scm` versioning from tags was rejected: the version stays in
`pyproject.toml` and the guard catches a mismatch.

## Serves

README.md#Goals (the tool installed on a machine to set up a project); roadmap acceptance case 2
and the Direction line "The tool lives in its own repo and can be installed as a package";
design section: none covers releasing, nearest `docs/design.md#what-the-tools-rely-on`.

## Design Picture

No change to the design picture: publishing changes how the tool reaches a machine, not how its
parts fit.

## Principles Self-Check

| Principle | Consideration |
|---|---|
| A change includes its consequences | setuptools floor with the SPDX license; README install lines; `sync.py` comment |
| Only what's needed | One release workflow, one CI job; no versioning plugin |
| Test what breaks | `package` job on PRs; tag/version guard before upload |
| Verify before claiming | Local build/check/install recorded; uploads stated as unrun |

## ADR Compliance

| ADR | Triggered | How addressed |
|---|---|---|
| 0002 Worktree isolation | Yes | Work on `feature/issue-17` in its worktree |
| 0009 Python packages | Yes | Local build tools in a scratchpad venv |
| 0013 progress.md | Yes | Entries via `review_progress.sh persist` |

## Consequences

| If we change... | Also update... | Included in plan? |
|---|---|---|
| License to SPDX form | setuptools floor 77 | Yes |
| Published on PyPI | README Installing; `sync.py` comment | Yes |
| Version 0.2.0 | Nothing pins 0.1.0 (`test_cli.py` uses a sample string) | n/a |
| Package installable | `docs/roadmap.md` Direction check cell | No: left until the upload, follow-up |

## Done when

- **This PR**: merged with the package ready to publish (build and `twine check` pass on CI).
- **The owner, after merge**: the two pending publishers above; run `release.yml` by hand
  (Actions > release > Run workflow, on `main`) and check TestPyPI; then
  `git tag v0.2.0 <merge commit> && git push origin v0.2.0`, which uploads to PyPI. Issue
  closes when `pipx install 'repos-manifest[vcs]'` gives a working `repos-manifest --help`.

## Open Questions

- None blocking. Optional for the owner: a required reviewer on the `pypi` environment.

## Estimated Scope

Single PR.
