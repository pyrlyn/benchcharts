---
title: Modules
tags:
  - benchcharts
  - module
---

# Modules

The package lives in [src/pyrlyn_charts/](../src/pyrlyn_charts). The public names are
re-exported from `pyrlyn_charts` and listed in `__all__` in
[__init__.py](../src/pyrlyn_charts/__init__.py), which also holds `__version__`. How the modules
fit together is described in [[Architecture]].

## theme.py

[src/pyrlyn_charts/theme.py](../src/pyrlyn_charts/theme.py). Constants shared by every chart.

- Roles: `OURS` (the measured project), `BASE` (the baseline), `KEY` (a legend key that explains
  an encoding, not a series).
- `COLORS` maps the roles to `#3B7DF0`, `#8B949E` and `#727B87`. `TEXT` and `RULE` are the text
  and hairline colours.
- `MONO` and `SANS` are the font stacks; `CHAR` and `SANS_CHAR` are the advances used for text
  measurement.
- Spacing: `MARGIN`, `PAD`, `CARD_GAP`, `RX`.
- `tokens()` returns all of it as a plain dict.

Depends on nothing.

## svg.py

[src/pyrlyn_charts/svg.py](../src/pyrlyn_charts/svg.py). Low-level drawing helpers.

- `esc(s)`: XML escaping.
- `mono_w(s, size)` and `sans_w(s, size, bold=False)`: estimated text width in pixels.
- `txt(...)`: one `<text>` element (monospace by default, `sans=True` for titles and captions,
  `caps=True` for small uppercase notes, `rotate` for angled labels).
- `card(out, x, y, w, h)` and `card_head(...)`: the card outline and its title and note.

Depends on `theme`.

## fmt.py

[src/pyrlyn_charts/fmt.py](../src/pyrlyn_charts/fmt.py). Number formatting and tick generation.

- `fmt_value(v, decimals=None)`: compact value labels; `None` gives `n/a`.
- `fmt_ratio(r)`: the ratio shown in a badge, such as `1.27×`.
- `fmt_tick(v, tick_max)`: axis ticks with `k` and `M` suffixes on large axes.
- `time_unit(values_ms)`: picks microseconds when every value is below 1 ms, otherwise
  milliseconds.
- `nice_ticks(vmax, target=4)`: round ticks from 0 with a step of 1, 2, 2.5 or 5 times a power of
  ten.

Depends on nothing but `math`.

## axis.py

[src/pyrlyn_charts/axis.py](../src/pyrlyn_charts/axis.py). Keeps tick and category labels from
overlapping.

- `fit_ticks(vmax, length, ...)`: ticks for a horizontal value axis; tries 4, 3 and 2 intervals
  and keeps the first whose labels fit.
- `fit_ticks_vertical(vmax, length, min_gap=24, ...)`: ticks for a vertical axis at least
  `min_gap` pixels apart.
- `wrap_label(label, max_w, size, max_lines=2, hard=False)`: greedy wrap after a space, `_`, `-`,
  `/` or `.`. Returns `None` when the label cannot be wrapped, unless `hard=True`, which splits
  anywhere and ends the last line with an ellipsis.
- `layout_categories(labels, slot_w, ...)`: returns a `CategoryLayout` whose `mode` is `flat`,
  `wrap`, `thin` (ordered axes: every k-th label, see `thin_step`) or `rotate` (default angle
  -35 degrees).

Depends on `fmt` and `svg`.

## chart.py

[src/pyrlyn_charts/chart.py](../src/pyrlyn_charts/chart.py). The page.

- `Chart(title, subtitle, legend=(), footnote=None, width=960, columns=2, aria=None, kicker=None)`
  with `add(panel)`, `svg()` and `save(path)`. The subtitle wraps at spaces when it is wider than
  the chart. `footnote` is a string or a list of lines.
- `legend_chip(...)`: draws one legend chip. Legend items are `(name, role)` or
  `(name, role, style)`; `None` leaves a gap between chip groups.

Depends on `svg` and `theme`.

## bars.py

[src/pyrlyn_charts/bars.py](../src/pyrlyn_charts/bars.py). Horizontal bar panels.

- `Bar(value, role=OURS, style="solid", name=None, lo=None, hi=None, paired=False, inner=None)`:
  `lo` and `hi` draw a min-max rail; `paired=True` draws `value` as a pale outlined bar with
  `inner` as a solid bar inside it.
- `Group(label, bars, bold=False)`: bars that belong together under one label.
- `Header(text)`: a sub-heading between groups.
- `Panel(title, note, items, unit="", fmt=fmt_value, bar_h=14, bar_gap=3, group_gap=8,
  badges=True, title_mono=False, label_max=0.4)`: a card with a shared linear axis. With
  `badges`, every `OURS` bar gets its ratio to the baseline. Group labels longer than `label_max`
  of the card width wrap onto up to three lines and the card grows.

Depends on `axis`, `fmt`, `svg` and `theme`.

## columns.py

[src/pyrlyn_charts/columns.py](../src/pyrlyn_charts/columns.py). Grouped vertical bars over
categories.

- `Series(name, values, role=OURS, style="solid")`: one value per category; `None` draws `n/a`.
  `style="outline"` is for a second configuration of the same project.
- `ColumnPanel(title, note, categories, series, unit="", fmt=fmt_value, badges=True,
  title_mono=False, ordered=False, plot_h=200, max_bar_w=40)`: raises `ValueError` when a series
  has a different number of values than there are categories. `ordered=True` marks the categories
  as an ordered scale, so labels that do not fit are thinned instead of wrapped. Badges are
  relative to the first baseline series in the category.

Depends on `axis`, `fmt`, `svg` and `theme`.

## matrix.py

[src/pyrlyn_charts/matrix.py](../src/pyrlyn_charts/matrix.py). Results along two axes.

- `MatrixPanel(title, note, rows, cols, cells, unit="", fmt=fmt_value, best="min",
  title_mono=True, row_h=30)`: `cells[row][col]` is `None` (no such configuration), `(value,)` or
  `(value, inner)` for a pair. Every cell shows its value and a small data bar; all bars share one
  scale. With `best="min"` the single lowest value is drawn in accent bold.

Depends on `fmt`, `svg` and `theme`.

## png.py

[src/pyrlyn_charts/png.py](../src/pyrlyn_charts/png.py). PNG export through an external renderer.

- `png_converter()`: the name of the first available converter (`chrome`, `rsvg-convert`, `resvg`
  or `cairosvg`), or `None`.
- `save_png(svg_path, png_path, scale=2)`: renders at `scale` times the SVG size and returns the
  converter used, or `None` after printing a warning.

Uses `subprocess`, `shutil` and `tempfile`; `cairosvg` is imported only when it is the chosen
converter.

## zbmk.py

[src/pyrlyn_charts/zbmk.py](../src/pyrlyn_charts/zbmk.py). Reads a zbmk JSON report and builds
charts.

- `load_report(source)`: `source` is a path, a text file object, a JSON string or a parsed dict.
  Checks the required top-level and suite keys, normalizes statuses (`available` becomes `ok`,
  `skipped` becomes `unavailable`), defaults `kind` to `invoke` and rejects unknown kinds. Returns
  a new dict; the input is not changed.
- `resolve_ours(report, ours=None)`: the accent runtime. A given name must exist in the report;
  otherwise the first runtime with an `ok` case, or the first runtime listed.
- `charts_from_report(report, ours=None)`: an ordered dict from file stem to `Chart`, one per kind
  that has an `ok` case. Values come from `ok` cases only; everything else is drawn as `n/a`.
- `ZbmkError` (a `ValueError`) for anything the loader cannot read.
- `REPORT_FORMAT_MIN` is 1 and `REPORT_FORMAT_CURRENT` is 5. A version below 1 is rejected; a
  version other than 5 is recorded in the chart footnote.

Depends on `bars`, `chart`, `columns`, `fmt` and `theme`.

## __main__.py

[src/pyrlyn_charts/__main__.py](../src/pyrlyn_charts/__main__.py). The command line, installed as
`pyrlyn-charts` and also runnable as `python -m pyrlyn_charts`.

- `main(argv=None)`: the `png`, `tokens`, `demo` and `zbmk` subcommands; see
  [[Usage#Command line]].
- `demo_charts()`: the two sample charts (`demo-bars`, `demo-columns`) used by `demo` and by the
  golden test.

## Scripts

Standalone, standard library only, not part of the installed package.

- [scripts/build_index.py](../scripts/build_index.py): builds a PEP 503 simple index from the
  GitHub Releases of a repository (`--repo`, `--out`, default `site`). Every link points at the
  release asset and carries its `#sha256=` fragment. Used by the release workflow; see
  [[Build#Releasing]].
- [scripts/zhttpd_results_to_zbmk.py](../scripts/zhttpd_results_to_zbmk.py): converts a result
  directory of the zhttpd benchmark script (`results.json`, `env.txt`, `raw/`) into a
  `format_version` 5 zbmk report with one `http_load` case per runtime and scenario. The third
  argument is `ka` (keep-alive scenarios) or `new-conn` (one connection per request). A server
  without a run of a scenario raises `MissingRunsError`, which names both. See
  [[docs/zhttpd-vs-nginx/README|zhttpd vs nginx]].

## Tests

[tests/](../tests) holds `unittest` suites: `test_axis.py`, `test_charts.py` (including the golden
comparison and the command line), `test_format.py`, `test_zbmk.py` and `test_zhttpd_results.py`.
`tests/fixtures/` has two zbmk reports and `tests/golden/` the two demo SVGs. See [[Build#Tests]].
