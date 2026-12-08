# Changelog

The format and the commands may change between versions before 1.0.

## 0.2.0 - 2026-12-08

- First release on PyPI: `pipx install repos-manifest`.
- Package metadata for PyPI: SPDX license, project URLs, classifiers.
- A release workflow: a manual run from `main` uploads to TestPyPI, and a `v*` tag on `main`
  that names the built version uploads to PyPI.
- CI builds the package and checks it with `twine` on pull requests, and runs the tests after
  a push to `main`.
- `tools/nightly.sh` runs the tests unattended, for a scheduled job.
- An SPDX license line in every Python file.

## 0.1.0 - 2026-12-05

- First release as a repository of its own, installed from the git repository at a tag.
- The commands `init`, `add-distro`, `show`, `resolve`, `validate`, `sync`, `status` and
  `build`, reading the manifest format in `docs/spec.md`.
- First version under this name: the tool was called `ros-manifest` until the rename of
  2026-11-18, which renamed its directory, command and Python package.
