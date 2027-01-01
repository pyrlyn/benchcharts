---
title: Review notes (Dec 27)
tags:
  - benchcharts
  - research
---

# Review notes (Dec 27)

Findings of the Dec 27 review. The last three were fixed after it (issue #21).

## The package index reads one page of releases

`scripts/build_index.py` asks for `releases?per_page=100` once and does not follow the `Link`
header. After 100 releases the older wheels and sdists drop out of the PEP 503 index without a
message. Suggestion: follow `rel="next"` until the last page.

No longer applies: the index job and the script were removed (issue #20), because a deployment of
the index would have replaced the website.

## Values of failed cases are drawn

`_find_case` and `_column_values` in `src/pyrlyn_charts/zbmk.py` do not look at a case's status.
A failed case that still recorded a measurement (for example `cold_start`) is drawn as a normal
column, while the footnote lists the same case as failed. Suggestion: draw `n/a` for every case
whose status is not `ok`.

Fixed: the values of a chart come from `ok` cases only.

## Throughput reads its field directly

The server-profile throughput panel uses `float(c["metrics"]["throughput_per_s"])`, which raises
`KeyError` on metrics without that field; every other panel goes through `_metric_stat`, which
returns `None`. The schema requires the field, so this is about consistency and a clearer error
on hand-made reports.

Fixed: a missing `throughput_per_s` is drawn as `n/a`, like every other missing metric.

## The zhttpd converter assumes both servers ran every scenario

`convert()` in `scripts/zhttpd_results_to_zbmk.py` takes `sel[0]` for each scenario and server, so
a results directory where one server lacks a scenario stops with `IndexError`. Suggestion: name
the missing scenario and server in the error.

Fixed: the script stops with an error that names both.
