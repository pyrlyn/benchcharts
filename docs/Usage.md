---
title: Usage
tags:
  - benchcharts
  - guide
---

# Usage

## Install

The development package is available directly from [GitHub](https://github.com/pyrlyn/benchcharts):

```sh
python3 -m pip install "pyrlyn-charts @ git+https://github.com/pyrlyn/benchcharts@main"
```

This follows the moving `main` branch; pin a reviewed commit SHA for reproducibility. It requires
Python 3.9 or newer. There is no release tag, published release, PyPI distribution or GitHub Pages package index yet.
See [[Status]] and [[Build#Releasing]]. From a checkout, use `PYTHONPATH=src`.

## Python API

A chart is a `Chart` with panels added to it. This example is the one in the README:

```python
from pyrlyn_charts import BASE, OURS, Bar, Chart, Group, Panel, save_png

chart = Chart("zhttpd vs nginx: 1 KiB static file", "HTTP/1.1, 64 connections. Median of 5 runs.",
              kicker="zhttpd · benchmarks", legend=[("zhttpd", OURS), ("nginx", BASE)])
chart.add(Panel("Throughput", "Keep-alive · higher is better",
                [Group(None, [Bar(91234, OURS, name="zhttpd", lo=88000, hi=93500),
                              Bar(74120, BASE, name="nginx", lo=70100, hi=76000)])],
                unit="requests per second", bar_h=22))
chart.add(Panel("Latency", "Keep-alive · lower is better",
                [Group(p, [Bar(z, OURS), Bar(n, BASE)]) for p, z, n in
                 (("p50", 0.41, 0.52), ("p95", 0.88, 1.31), ("p99", 1.6, 2.9))],
                unit="milliseconds", bar_h=13))
chart.save("chart.svg")
save_png("chart.svg", "chart.png")   # returns None (and warns) when no renderer is installed
```

The panel types are:

| Panel | Use |
| --- | --- |
| `Panel` with `Group`, `Bar`, `Header` | Horizontal bars on a shared axis, with optional min-max rails, paired (range) bars and ratio badges. |
| `ColumnPanel` with `Series` | Grouped vertical bars over categories such as scenarios or sizes. |
| `MatrixPanel` | Results along two axes, with a data bar in every cell. |

`demo_charts()` in [src/pyrlyn_charts/__main__.py](../src/pyrlyn_charts/__main__.py) builds one
example of each. Constructor parameters are listed in [[Modules]]; the README has a table of the
building blocks.

The two demo charts:

![[docs/demo-bars.svg]]

![[docs/demo-columns.svg]]

## Command line

The entry point is `pyrlyn-charts` (or `python -m pyrlyn_charts`).

| Command | What it does |
| --- | --- |
| `pyrlyn-charts png SVG [PNG] [--scale N]` | Renders an SVG to a transparent PNG. The output defaults to the SVG path with a `.png` extension and the scale to 2. Exits with 1 when no renderer is installed. |
| `pyrlyn-charts tokens` | Prints the theme tokens (colours, fonts, metrics, spacing) as JSON. |
| `pyrlyn-charts demo DIR [--no-png]` | Writes the demo charts to `DIR` as SVG, and as PNG when a renderer is installed. |
| `pyrlyn-charts zbmk REPORT [DIR] [--ours NAME] [--no-png]` | Draws charts from a zbmk JSON report into `DIR` (default: the current directory). Exits with 1 and a message when the report cannot be read. |
| `pyrlyn-charts --version` | Prints the version. |

Without a subcommand it prints the help and exits with 2.

## zbmk reports

[zbmk](https://github.com/pyrlyn/zbmk) writes a JSON report; this package reads it and draws the
charts. From Python:

```python
from pyrlyn_charts.zbmk import load_report, charts_from_report

report = load_report("zbmk-out/mobile.json")
charts = charts_from_report(report, ours="kwa")   # kwa in accent, other runtimes in gray
charts["mobile"].save("mobile.svg")
```

### Which runtime is accented

`--ours` (or the `ours` argument) names the runtime drawn in the accent colour. It must be a
runtime in the report. When it is omitted, the first runtime that has an `ok` case is used, or the
first runtime listed when none has one.

Every other runtime with a successful case of the same kind is a baseline. The first baseline is
solid gray; further baselines are outlined gray, because the palette has two colours. Other
runtimes with no successful case of that kind are left off the chart and named in the footnote;
the accent runtime is always kept, with `n/a` where it has no value.

### What is written

One chart per benchmark kind that has at least one `ok` case. A report with a single kind gives
`{suite}.svg`; a report that mixes kinds gives one file per kind. The suite name is lower-cased
and characters other than letters, digits, `-`, `_` and `.` become `-`.

| Kind | File when kinds are mixed | Panels |
| --- | --- | --- |
| `invoke` | `{suite}-invoke.svg` | `mobile` profile: cold start, peak RSS, time to run, TTFB when present, binary size when the report has it. Any other profile: throughput, median wall, p95 wall, peak RSS, cold start, CPU use, TTFB when present. |
| `http_load` | `{suite}-http-load.svg` | Throughput, request duration, TTFB and peak RSS per concurrency level, and cold TTFB when present. |
| `n2n` | `{suite}-n2n.svg` | Exchange time p50, p95 and p99, and correctness. |

Only the values of `ok` cases are drawn. A case with any other status gives `n/a`, even when it
recorded a measurement before it failed, and so does a field that is missing from the report.

The footnote carries the host line, the zbmk version, the `format_version`, the accent runtime,
the runtimes that were not plotted and the failed cases.

### Report versions

The current zbmk layout is `format_version` 5. The loader also reads the older layouts: version 1
statuses (`available`, `skipped`) are mapped to the current spellings, and a case without `kind`
is treated as `invoke`. When the version is not 5, the footnote says so.

> [!note]
> zbmk does not write CSV and this package reads only the JSON report. Raw per-run arrays are not
> plotted, only the summaries, cold start, load levels and the n2n block.

### Reports from other tools

A report does not have to come from `zbmk run`.
[scripts/zhttpd_results_to_zbmk.py](../scripts/zhttpd_results_to_zbmk.py) converts zhttpd
benchmark results into a zbmk report, and [[docs/zhttpd-vs-nginx/README|zhttpd vs nginx]] shows
the resulting charts and the commands used. When one of the two servers has no run of a scenario,
the script stops and names the server and the scenario.
