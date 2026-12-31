> [!WARNING]
> **In development.** This project has no stable release yet.

<h1><picture><source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg"><img src="assets/logo.svg" width="32" height="32" align="absmiddle" alt=""></picture> pyrlyn-charts</h1>

Benchmark charts in the Pyrlyn style, with the Python standard library only.

Our project is drawn in the brand accent and the baseline it is compared with in neutral gray. Each
chart is one transparent SVG that reads on both the light and the dark GitHub theme. The output is
deterministic: the same data gives byte-identical SVG, so charts can be regenerated in CI and
checked with `git diff`. PNG export uses whatever renderer is installed (Chrome/Chromium,
`rsvg-convert`, `resvg` or `cairosvg`).

Used by the benchmark reports of [zgc](https://github.com/pyrlyn/zgc),
[zhttpd](https://github.com/pyrlyn/zhttpd) and [zjit](https://github.com/pyrlyn/zjit), and to draw
charts from a [zbmk](https://github.com/pyrlyn/zbmk) JSON report.

## Install

Install the current development package directly from [GitHub](https://github.com/pyrlyn/benchcharts)
in a Python environment:

```sh
python3 -m pip install "pyrlyn-charts @ git+https://github.com/pyrlyn/benchcharts@main"
```

Requires Python 3.9 or newer. This follows the moving `main` branch; replace `main`
with a reviewed commit SHA to pin a particular revision. No tag, GitHub Release or
PyPI distribution is published yet. For development from
a clone, see [Development](#development).

![Horizontal bar panels](docs/demo-bars.svg)
![Column panels](docs/demo-columns.svg)

## Usage

```python
from pyrlyn_charts import BASE, OURS, Bar, Chart, ColumnPanel, Group, Panel, Series, save_png

chart = Chart("zhttpd vs nginx: 1 KiB static file", "HTTP/1.1, 64 connections. Median of 5 runs.",
              kicker="zhttpd \u00b7 benchmarks", legend=[("zhttpd", OURS), ("nginx", BASE)])
chart.add(Panel("Throughput", "Keep-alive \u00b7 higher is better",
                [Group(None, [Bar(91234, OURS, name="zhttpd", lo=88000, hi=93500),
                              Bar(74120, BASE, name="nginx", lo=70100, hi=76000)])],
                unit="requests per second", bar_h=22))
chart.add(Panel("Latency", "Keep-alive \u00b7 lower is better",
                [Group(p, [Bar(z, OURS), Bar(n, BASE)]) for p, z, n in
                 (("p50", 0.41, 0.52), ("p95", 0.88, 1.31), ("p99", 1.6, 2.9))],
                unit="milliseconds", bar_h=13))
chart.save("chart.svg")
save_png("chart.svg", "chart.png")   # returns None (and warns) when no renderer is installed
```

Command line:

```sh
pyrlyn-charts png chart.svg chart.png --scale 2   # SVG -> transparent PNG
pyrlyn-charts tokens                              # palette, fonts and spacing as JSON
pyrlyn-charts demo out/                           # one sample chart per panel type
pyrlyn-charts zbmk report.json out/ --ours kwa    # charts from a zbmk JSON report
```

## Building blocks

| API | What it draws |
| --- | --- |
| `Chart(title, subtitle, legend, footnote, width=960, columns=2, kicker)` | The page: kicker, title, subtitle, legend chips, a grid of cards, footnotes. |
| `Panel(title, note, items, unit, fmt, bar_h, badges)` | Horizontal bars on a shared axis. `items` are `Group(label, [Bar, ...])` and `Header(text)`. |
| `Bar(value, role, style, name, lo, hi, paired, inner)` | One bar: `OURS`/`BASE`, solid or outline, optional min-max rail, or a paired range (e.g. peak / mean RSS). |
| `MatrixPanel(title, note, rows, cols, cells, unit)` | Results along two axes (e.g. algorithm x build mode), a data bar in every cell, best value in accent. |
| `ColumnPanel(title, note, categories, series, unit, ordered)` | Grouped vertical bars over categories (scenarios, sizes); `Series(name, values, role, style)`. |
| Legend items `(name, role[, style])` | Chips: a dot for a series, an outlined swatch for `style="outline"`, a short bar for `KEY` (an encoding, not a series); `None` adds a gap. |
| Ratio badges | `badges=True` (default) puts the ratio to the baseline next to every bar or column of ours. |
| `tokens()`, `COLORS`, `MONO`, `SANS`, ... | Theme tokens. |
| `fmt_value`, `fmt_ratio`, `fmt_tick`, `time_unit`, `nice_ticks` | Number formatting. |
| `load_report`, `charts_from_report` | Read a [zbmk](https://github.com/pyrlyn/zbmk) JSON report and build charts. |

### Axis handling

Labels never overlap:

- Value axes drop to fewer, rounder ticks until every tick label has room (`fit_ticks`,
  `fit_ticks_vertical`).
- Category labels under columns stay on one line when they fit their slot, wrap onto two lines at
  natural break points (space, `_`, `-`, `/`, `.`), and only as a last resort are drawn at an angle.
  On an ordered axis (`ColumnPanel(..., ordered=True)`) labels that do not fit are thinned to every
  k-th one instead (`layout_categories`).
- Long group labels of horizontal bar panels wrap onto up to three lines and the card grows to fit
  (`wrap_label`).

## zbmk reports

[zbmk](https://github.com/pyrlyn/zbmk) is a benchmark framework that writes an HTML report for
people and a JSON report for agents (`zbmk run SUITE -o DIR --format json`, or `--quiet` when
only the paths are needed). This package reads that JSON and draws the charts. zbmk does not
write CSV.

```sh
zbmk run suites/mobile.toml --format json --quiet
pyrlyn-charts zbmk zbmk-out/mobile-<unix-ms>.json charts/ --ours kwa
```

```python
from pyrlyn_charts.zbmk import load_report, charts_from_report

report = load_report("zbmk-out/mobile.json")
charts = charts_from_report(report, ours="kwa")   # kwa in accent, other runtimes in gray
charts["mobile"].save("mobile.svg")
```

`--ours` is the runtime drawn in the brand accent. When it is omitted, the first runtime that has
an `ok` case is used. Every other runtime that has a successful case of the same kind is a
baseline (gray; a third and further baseline is outlined, because the palette has two colours).
Runtimes with no successful case are left off the chart and listed in the footnote.

The command writes one SVG per benchmark kind that has at least one `ok` case:

| Kind | File name | Panels |
| --- | --- | --- |
| `invoke` (the default) | `{suite}.svg`, or `{suite}-invoke.svg` when the report mixes kinds | Mobile profile: cold start, peak RSS, median wall, binary size (and TTFB when present). Server profile: throughput, median and p95 wall, peak RSS, cold start, CPU use (and TTFB when present). |
| `http_load` | `{suite}-http-load.svg` | Requests/s, request duration, TTFB and peak RSS by concurrency level, plus cold TTFB. |
| `n2n` | `{suite}-n2n.svg` | Exchange time (p50, p95, p99) and correctness. |

The current zbmk schema is `format_version` 5 (`schema/zbmk-report.schema.json`). The loader also
accepts versions 1-4 of the same document. The samples in `docs/sample/` of zbmk are still
version 1 (`available`/`skipped` instead of `ok`/`unavailable`, no `kind` or TTFB / HTTP / n2n
blocks); they load and chart as invoke cases. A footnote records the version when it is not 5.

Limitations: only the JSON report is read (not the HTML view). Raw per-run arrays are not
plotted, only the summaries, cold start, load levels and n2n block. There is no switch to
disable a single panel; omit `--ours` or pick a different runtime to change which series is
accented, and pass a report that already contains the cases you want.

## Design

- Palette: accent `#3B7DF0` (between the brand accent `#2F6BDB` on light and `#4C8DFF` on dark),
  baseline gray `#8B949E`, text gray `#727B87`. All mid-tones, readable on `#ffffff` and `#0d1117`.
- Type: IBM Plex Mono (then JetBrains Mono, the system monospace) for numbers and identifiers; a
  system sans (Inter, then the OS UI font) for titles and captions.
- Plain SVG presentation attributes only: no `<style>`, web fonts, scripts or
  `prefers-color-scheme` (inside an `<img>` it follows the OS, not the GitHub theme).

## Development

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

The zbmk tests use `tests/fixtures/zbmk-mobile.json` (the official sample from
[zbmk](https://github.com/pyrlyn/zbmk) `docs/sample/mobile.json`, `format_version` 1) and
`tests/fixtures/zbmk-v5-mixed.json` (a synthetic `format_version` 5 report with invoke, HTTP load
and n2n cases).

`tests/golden/` holds the demo charts; a change that alters the output on purpose regenerates them
with `PYTHONPATH=src python3 -m pyrlyn_charts demo tests/golden --no-png` (copy them to `docs/` as
well). Consumers check their own charts for byte-identical output in their CI.

## Releasing

1. Bump `__version__` in `src/pyrlyn_charts/__init__.py` and `CHANGELOG.md` in a pull request.
2. After it is merged, tag the merge commit on `main`: `git tag v0.1.0 && git push origin v0.1.0`.
3. The [Release workflow](.github/workflows/release.yml) builds the sdist and wheel and attaches
   them to a GitHub Release, using only `GITHUB_TOKEN`. GitHub Packages has no Python registry,
   so there is no PyPI-style upload.

There is no package index. GitHub Pages of this repository holds the website, and a second deployment
would replace it, so a release is installed from its wheel; `SHA256SUMS` on the release has the hash:

```sh
python3 -m pip install "https://github.com/pyrlyn/benchcharts/releases/download/v0.1.0/pyrlyn_charts-0.1.0-py3-none-any.whl#sha256=<hash>"
```

## License

[Apache License 2.0](LICENSE).
