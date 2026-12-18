---
title: Overview
tags:
  - benchcharts
  - overview
---

# Overview

The repository `benchcharts` holds the Python package `pyrlyn-charts` (import name
`pyrlyn_charts`). It draws benchmark charts in one fixed visual style: the project being measured
in the brand accent, the baseline it is compared with in neutral gray, on a transparent SVG that
reads on both the light and the dark GitHub theme.

## What it does

- Builds a chart from Python objects: a `Chart` holding panels of horizontal bars (`Panel`),
  vertical columns (`ColumnPanel`) or a two-axis grid (`MatrixPanel`).
- Writes deterministic SVG: the same data gives byte-identical output, so a chart can be
  regenerated and compared with `git diff`. The golden test in
  [tests/test_charts.py](../tests/test_charts.py) checks this for the demo charts.
- Reads a [zbmk](https://github.com/pyrlyn/zbmk) JSON report and builds one chart per benchmark
  kind (`invoke`, `http_load`, `n2n`).
- Exports PNG through an external renderer when one is installed (Chrome or Chromium,
  `rsvg-convert`, `resvg`, or the `cairosvg` Python package). Without one the SVG is still
  written and a warning is printed.

It needs Python 3.9 or newer and has no runtime dependencies (`dependencies = []` in
[pyproject.toml](../pyproject.toml)).

## Who it is for

Pyrlyn projects that publish benchmark charts. The README names the benchmark reports of
[zgc](https://github.com/pyrlyn/zgc), [zhttpd](https://github.com/pyrlyn/zhttpd) and
[zjit](https://github.com/pyrlyn/zjit) as users, and the changelog says the package was extracted
from the chart scripts of zgc and zhttpd.

## Relation to other Pyrlyn projects

- **zbmk**: the package reads the JSON report that zbmk writes. It does not import or run zbmk;
  the report layout is the only contract. See [[Usage#zbmk reports]].
- **zhttpd**: [scripts/zhttpd_results_to_zbmk.py](../scripts/zhttpd_results_to_zbmk.py) converts
  the result directory of the zhttpd benchmark script into a zbmk report. The charts under
  [[docs/zhttpd-vs-nginx/README|zhttpd vs nginx]] were made this way.
- **brand**: the palette and type follow the Pyrlyn brand; the values are copied into
  [src/pyrlyn_charts/theme.py](../src/pyrlyn_charts/theme.py), not imported.

## Current state

- The package version is `0.1.0` (`__version__` in
  [src/pyrlyn_charts/__init__.py](../src/pyrlyn_charts/__init__.py)). The changelog marks 0.1.0
  as unreleased, and the classifier in `pyproject.toml` is "Development Status :: 3 - Alpha".
- Everything described in this vault is implemented. The unit tests cover chart output, axis
  handling, number formatting, the zbmk loader, the zhttpd converter script and the command line;
  PNG export has no test.
- The package is not on PyPI. It is distributed through GitHub Releases, with an optional package
  index on GitHub Pages; see [[Build#Releasing]].

> [!note]
> Known limits of the zbmk charts, from the README: only the JSON report is read, raw per-run
> arrays are not plotted, and there is no switch to turn off a single panel.
