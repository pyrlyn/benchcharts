---
title: Build and test
tags:
  - benchcharts
  - guide
---

# Build and test

## Toolchain

- Python 3.9 or newer (`requires-python` in [pyproject.toml](../pyproject.toml)). The package has
  no runtime dependencies.
- The build backend is `hatchling` (1.25 or newer). The version is read from `__version__` in
  [src/pyrlyn_charts/__init__.py](../src/pyrlyn_charts/__init__.py).
- The repository has no `mise.toml`, lint configuration or commit hooks.

## Tests

The tests use `unittest` from the standard library and run straight from the source tree:

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

`tests/golden/` holds the demo charts, and `test_golden` compares the generated SVG with them byte
for byte. A change that alters the output on purpose regenerates them:

```sh
PYTHONPATH=src python3 -m pyrlyn_charts demo tests/golden --no-png
```

The README asks to copy the regenerated files to `docs/` as well, where
[docs/demo-bars.svg](demo-bars.svg) and [docs/demo-columns.svg](demo-columns.svg) are the images
it shows.

The zbmk tests read `tests/fixtures/zbmk-mobile.json` (the zbmk sample report, `format_version` 1)
and `tests/fixtures/zbmk-v5-mixed.json` (a synthetic `format_version` 5 report with invoke, HTTP
load and n2n cases).

The SonarCloud workflow runs the tests under `coverage` 7.10.6 ([.coveragerc](../.coveragerc)) and
passes the report to the scan. To see the same numbers locally:

```sh
python3 -m pip install coverage==7.10.6
PYTHONPATH=src python3 -m coverage run -m unittest discover -s tests
python3 -m coverage report --show-missing
```

## Packaging

```sh
python -m pip install --upgrade build
python -m build
```

This writes the sdist and the wheel to `dist/`. The wheel contains `src/pyrlyn_charts`; the sdist
also includes `tests`, `scripts`, the README, the changelog, `LICENSE` and `NOTICE`.

## Continuous integration

[.github/workflows/ci.yml](../.github/workflows/ci.yml) runs on pushes to `main`, on pull requests
and on manual dispatch. It has two jobs:

| Job | What it runs |
| --- | --- |
| `test` | The unit tests on `ubuntu-24.04` with Python 3.9, 3.11 and 3.13, and on `macos-15` with the runner's own `python3`. |
| `package` | On `ubuntu-26.04` with Python 3.15: builds the sdist and wheel, installs the wheel into a clean virtual environment, then runs `pyrlyn-charts --version`, `pyrlyn-charts demo /tmp/demo --no-png` and an import of the package. |

Dependency updates come from Renovate ([renovate.json](../renovate.json)), which extends the
organization's shared configuration.

## Releasing

The steps are in the README; the workflow is
[.github/workflows/release.yml](../.github/workflows/release.yml).

1. Bump `__version__` and `CHANGELOG.md` in a pull request.
2. After the merge, push a tag `vX.Y.Z` on `main`.
3. The `release` job checks that the tag matches `__version__`, runs the unit tests, builds the
   sdist and wheel, writes `SHA256SUMS` and creates a GitHub Release with those files. It uses
   only the workflow's `GITHUB_TOKEN`.
4. The `index` job runs only when the repository variable `PUBLISH_PAGES_INDEX` is `true`. It runs
   [scripts/build_index.py](../scripts/build_index.py) to build a PEP 503 simple index from all
   releases and deploys it to GitHub Pages. It can also be started by hand for an existing tag.

The package is not uploaded to PyPI. See [[Modules#Scripts]] for the index builder and
[[Usage#Install]] for how a release is installed.
