# Changelog

## 0.1.0 (unreleased)

First release, extracted from the chart scripts of pyrlyn/zgc and pyrlyn/zhttpd (byte-identical
output) and extended for pyrlyn/zjit.

- `Chart` with kicker, title, subtitle (wraps when too long), legend chips and a grid of cards.
- `Panel`: horizontal grouped bars, named bars, paired (range) bars, min-max rails, ratio badges;
  long group labels wrap onto up to three lines.
- `MatrixPanel`: two-axis result grid with a data bar in every cell.
- `ColumnPanel` + `Series`: grouped vertical bars over categories, an outlined variant for a second
  configuration of the project, per-category ratio badges.
- Axis handling: value ticks thin out until their labels fit (`fit_ticks`, `fit_ticks_vertical`);
  category labels stay on one line, wrap at natural break points, thin to every k-th label on
  ordered axes or angle as a last resort (`layout_categories`, `wrap_label`).
- `save_png` via Chrome/Chromium, rsvg-convert, resvg or cairosvg; `pyrlyn-charts` CLI
  (`png`, `tokens`, `demo`, `zbmk`).
- `load_report` / `charts_from_report` and `pyrlyn-charts zbmk REPORT.json`: read a
  [zbmk](https://github.com/pyrlyn/zbmk) JSON report (`format_version` 1-5) and draw invoke,
  HTTP load and n2n charts. A case that is not `ok`, or a value missing from the report, is drawn
  as `n/a`. Official zbmk sample fixture: `tests/fixtures/zbmk-mobile.json`.
