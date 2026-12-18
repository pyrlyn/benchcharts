---
title: Architecture
tags:
  - benchcharts
  - architecture
---

# Architecture

The package is a small stack of pure-Python modules. Each layer only imports the ones below it,
and nothing outside the standard library is imported at module load.

```mermaid
flowchart TD
    cli["__main__.py<br/>command line"] --> zbmk["zbmk.py<br/>report loader"]
    cli --> chart
    cli --> png["png.py<br/>SVG to PNG"]
    zbmk --> chart["chart.py<br/>Chart"]
    zbmk --> panels
    chart -. "fit, height, draw" .-> panels["bars.py, columns.py, matrix.py<br/>panels"]
    panels --> axis["axis.py<br/>ticks and label layout"]
    panels --> svg["svg.py<br/>text, cards, measurement"]
    chart --> svg
    axis --> fmt["fmt.py<br/>numbers and ticks"]
    axis --> svg
    panels --> fmt
    svg --> theme["theme.py<br/>palette, fonts, spacing"]
    chart --> theme
    panels --> theme
    png -. "external renderer" .-> ext["Chrome, rsvg-convert,<br/>resvg or cairosvg"]
```

## From data to SVG

1. The caller creates a `Chart` (title, subtitle, legend, optional kicker and footnote) and adds
   panels with `Chart.add`.
2. `Chart.svg()` computes the card width from the chart width, the margin and the number of
   columns, then calls `fit(card_width)` on every panel that has that method. Panels use it to
   decide label wrapping before their height is known.
3. Panels are placed in rows of `columns` cards. Each row is as tall as its tallest panel
   (`height()`), and every panel draws itself with `draw(out, x, y, w, h)`, appending SVG
   fragments to one list.
4. The chart joins the fragments under a single `<svg>` root with a `role="img"` label and a
   `<title>`. `Chart.save(path)` writes it as UTF-8 with LF line endings.

A panel is any object with `height()` and `draw(out, x, y, w, h)`, plus an optional `fit(w)`.
`Chart` does not know the panel classes, so the three panel modules do not depend on each other.

## From a zbmk report to charts

`load_report` validates the document and returns a normalized copy: statuses are mapped to the
`format_version` 5 spellings and a missing `kind` becomes `invoke`. `charts_from_report` then
picks the accent runtime, finds which benchmark kinds have at least one `ok` case, and calls one
builder per kind. Each builder assembles an ordinary `Chart` out of `ColumnPanel` (and one `Panel`
for binary size), so a zbmk chart goes through the same drawing path as a hand-built one. Details
are in [[Usage#zbmk reports]] and [[Modules#zbmk.py]].

## PNG export

PNG is a second step that starts from the saved SVG file. `save_png` asks `png_converter` for the
first renderer present, in this order: Chrome or Chromium (also Edge on macOS, or the path in the
`CHROME` environment variable), `rsvg-convert`, `resvg`, then the `cairosvg` package. Chrome is
driven headless with a transparent background and a window sized from the SVG `width` and
`height` attributes. With no renderer, `save_png` prints a warning and returns `None`.

## Design decisions

These are stated in the module docstrings and the README.

- **Deterministic output.** The same data gives the same bytes, so consumers can regenerate
  charts in CI and check them with `git diff`. Nothing time- or environment-dependent goes into
  the SVG, and the file is always written with LF line endings.
- **Standard library only.** No plotting or font library is used. Text width is estimated from
  the character count and a fixed advance per font (`CHAR` and `SANS_CHAR` in
  [theme.py](../src/pyrlyn_charts/theme.py)); the sans advance is a conservative average and is
  only used to size legend chips and to wrap the subtitle.
- **Plain SVG presentation attributes.** No `<style>`, web fonts, scripts or
  `prefers-color-scheme`, so browsers, GitHub, rsvg and resvg draw the same picture. Inside an
  `<img>`, `prefers-color-scheme` would follow the operating system and not the GitHub theme.
- **One graphic for both themes.** The background is transparent and every colour is a mid-tone
  that is readable on `#ffffff` and on `#0d1117`; card outlines are low-opacity hairlines.
- **Two colours.** Accent for the measured project and gray for the baseline. A second
  configuration of the same role is drawn outlined instead of getting a third colour.
- **Labels never overlap.** Value axes drop to fewer, rounder ticks until the labels fit.
  Category labels stay on one line, wrap at natural break points, are thinned on ordered axes, or
  are drawn at an angle as a last resort. See [[Modules#axis.py]].
