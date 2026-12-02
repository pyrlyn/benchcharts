"""pyrlyn-charts: benchmark charts in the Pyrlyn style (Python standard library only).

Our project is drawn in the brand accent, the baseline it is compared with in neutral gray, on one
transparent SVG that reads on both GitHub themes. Output is deterministic: the same data gives
byte-identical SVG.

    from pyrlyn_charts import Chart, Panel, Group, Bar, OURS, BASE
    chart = Chart("zhttpd vs nginx", "subtitle", legend=[("zhttpd", OURS), ("nginx", BASE)])
    chart.add(Panel("Throughput", "higher is better", [Group(None, [Bar(9.1e4, OURS), Bar(7.4e4, BASE)])],
                    unit="requests per second"))
    chart.save("out.svg")
    save_png("out.svg", "out.png")    # needs Chrome/Chromium, rsvg-convert, resvg or cairosvg
"""
from .axis import (CategoryLayout, fit_ticks, fit_ticks_vertical, layout_categories, thin_step,
                   wrap_label)
from .bars import Bar, Group, Header, Panel
from .chart import Chart, legend_chip
from .columns import ColumnPanel, Series
from .fmt import fmt_ratio, fmt_tick, fmt_value, nice_ticks, time_unit
from .matrix import MatrixPanel
from .png import png_converter, save_png
from .svg import card, esc, mono_w, sans_w, txt
from .theme import (BASE, CARD_GAP, COLORS, KEY, MARGIN, MONO, OURS, PAD, RULE, RX, SANS, TEXT,
                    tokens)
from .zbmk import REPORT_FORMAT_CURRENT, REPORT_FORMAT_MIN, ZbmkError, charts_from_report, load_report

__version__ = "0.1.0"

__all__ = [
    # chart and panels
    "Chart", "Panel", "Group", "Bar", "Header", "MatrixPanel", "ColumnPanel", "Series",
    # roles and theme tokens
    "OURS", "BASE", "KEY", "COLORS", "TEXT", "RULE", "MONO", "SANS", "MARGIN", "PAD", "CARD_GAP", "RX",
    "tokens",
    # formatting
    "fmt_value", "fmt_ratio", "fmt_tick", "time_unit", "nice_ticks",
    # axis handling
    "fit_ticks", "fit_ticks_vertical", "layout_categories", "CategoryLayout", "wrap_label", "thin_step",
    # low-level drawing
    "txt", "esc", "mono_w", "sans_w", "card", "legend_chip",
    # export
    "save_png", "png_converter",
    # zbmk reports
    "load_report", "charts_from_report", "ZbmkError", "REPORT_FORMAT_CURRENT", "REPORT_FORMAT_MIN",
    "__version__",
]
