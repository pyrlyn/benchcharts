"""Command line: `pyrlyn-charts` or `python -m pyrlyn_charts`.

    pyrlyn-charts png CHART.svg [OUT.png] [--scale 2]   render an SVG to a transparent PNG
    pyrlyn-charts tokens                                print the theme tokens as JSON
    pyrlyn-charts demo DIR                              write one sample chart per panel type
    pyrlyn-charts zbmk REPORT.json [DIR] [--ours NAME]  charts from a zbmk JSON report
    pyrlyn-charts --version
"""
import argparse
import json
import os
import subprocess
import sys

from . import (BASE, KEY, OURS, Bar, Chart, ColumnPanel, Group, Header, MatrixPanel, Panel, Series,
               __version__, png_converter, save_png, tokens)
from .zbmk import ZbmkError, charts_from_report, load_report


def demo_charts():
    """Sample charts for every panel type (used by `demo` and the tests)."""
    bars = Chart("Horizontal bars", "Grouped, named and paired bars with ratio badges and min-max rails.",
                 legend=[("ours", OURS), ("baseline", BASE), None, ("peak", KEY, "outline"), ("mean", KEY)],
                 kicker="pyrlyn-charts \u00b7 demo")
    bars.add(Panel("Throughput", "Higher is better",
                   [Group(None, [Bar(91234, OURS, name="ours", lo=88000, hi=93500),
                                 Bar(74120, BASE, name="baseline", lo=70100, hi=76000)])],
                   unit="requests per second", bar_h=22))
    bars.add(Panel("Latency", "Lower is better",
                   [Group(p, [Bar(v, OURS), Bar(b, BASE)]) for p, v, b in
                    (("p50", 0.41, 0.52), ("p95", 0.88, 1.31), ("p99", 1.6, 2.9))],
                   unit="milliseconds", bar_h=13))
    bars.add(Panel("Memory", "Peak / mean RSS \u00b7 lower is better",
                   [Header("keep-alive"), Group("server", [Bar(48.0, OURS, paired=True, inner=31.5),
                                                           Bar(61.2, BASE, paired=True, inner=44.0)]),
                    Group("a_very_long_configuration_name-with-release-flags",
                          [Bar(52.0, OURS, paired=True, inner=33.0), Bar(66.0, BASE, paired=True, inner=47.5)])],
                   unit="MiB"))
    bars.add(MatrixPanel("Collectors", "Time to run \u00b7 lower is better", ["rc", "perceus", "epoch"],
                         ["C reference", "Zig port", "-Dpool"],
                         [[(12.1,), (10.4,), (9.8,)], [(11.0,), None, (9.1,)], [(14.2,), (13.0,), (None,)]],
                         unit="milliseconds"))
    cols = Chart("Columns", "Grouped vertical bars; long category labels wrap or angle instead of overlapping.",
                 legend=[("ours", OURS), ("ours, checked build", OURS, "outline"), ("baseline", BASE)],
                 columns=1, kicker="pyrlyn-charts \u00b7 demo")
    cats = ["straight", "calls", "loops", "mem", "avx", "avx512"]
    cols.add(ColumnPanel("Throughput", "Higher is better", cats,
                         [Series("ours", [571, 599, 410, 520, 530, 480]),
                          Series("ours, checked build", [300, 320, 250, 280, 270, 260], style="outline"),
                          Series("baseline", [137, 118, 95, 119, 121, 113], role=BASE)],
                         unit="million instructions per second"))
    cols.add(ColumnPanel("Long labels", "Wrapped at natural break points",
                         ["alloc_throughput", "short_lived", "cyclic_garbage", "live_heap_churn",
                          "big_live_churn", "huge_live_churn", "wide_graph_churn"],
                         [Series("ours", [12, 9, 30, 41, 55, 80, 33]),
                          Series("baseline", [20, 14, 25, 60, 70, 95, 40], role=BASE)],
                         unit="milliseconds", plot_h=140))
    return {"demo-bars": bars, "demo-columns": cols}


def _positive_int(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError(f"scale must be a positive integer, got {text}")
    return value


def _png_beside(svg, cmd):
    """Write the PNG next to `svg`; on a converter error print it and return None."""
    png = os.path.splitext(svg)[0] + ".png"
    try:
        return save_png(svg, png)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"pyrlyn-charts {cmd}: cannot render {png}: {exc}", file=sys.stderr)
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(prog="pyrlyn-charts", description="Pyrlyn benchmark chart tools.")
    ap.add_argument("--version", action="version", version=f"pyrlyn-charts {__version__}")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("png", help="render an SVG chart to a transparent PNG")
    p.add_argument("svg")
    p.add_argument("png", nargs="?")
    p.add_argument("--scale", type=_positive_int, default=2)
    sub.add_parser("tokens", help="print the theme tokens as JSON")
    d = sub.add_parser("demo", help="write one sample chart per panel type (SVG, and PNG if possible)")
    d.add_argument("dir")
    d.add_argument("--no-png", action="store_true")
    z = sub.add_parser("zbmk", help="draw charts from a zbmk JSON report")
    z.add_argument("report", help="path to a zbmk JSON report (format_version 1-5)")
    z.add_argument("dir", nargs="?", default=".",
                   help="output directory (default: the current directory)")
    z.add_argument("--ours", metavar="NAME",
                   help="runtime drawn in the brand accent (default: the first with an ok case)")
    z.add_argument("--no-png", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "png":
        out = a.png or os.path.splitext(a.svg)[0] + ".png"
        try:
            conv = save_png(a.svg, out, a.scale)
        except (OSError, AttributeError, ValueError, subprocess.CalledProcessError) as exc:
            # Missing or unreadable input, a file that is not an SVG with a pixel size, or a
            # converter that exited with an error.
            reason = exc
            if isinstance(exc, AttributeError):
                reason = "no width/height found; not an SVG chart?"
            print(f"pyrlyn-charts png: cannot render {a.svg}: {reason}", file=sys.stderr)
            return 1
        if conv:
            print(f"wrote {out} ({conv})")
        return 0 if conv else 1
    if a.cmd == "tokens":
        json.dump(tokens(), sys.stdout, indent=2)
        print()
        return 0
    if a.cmd == "demo":
        try:
            os.makedirs(a.dir, exist_ok=True)
        except OSError as exc:
            print(f"pyrlyn-charts demo: cannot create {a.dir}: {exc}", file=sys.stderr)
            return 1
        failed = False
        for name, chart in demo_charts().items():
            svg = chart.save(os.path.join(a.dir, name + ".svg"))
            print("wrote", svg)
            if not a.no_png and png_converter() and not _png_beside(svg, a.cmd):
                failed = True
        return 1 if failed else 0
    if a.cmd == "zbmk":
        try:
            report = load_report(a.report)
            charts = charts_from_report(report, ours=a.ours)
        except ZbmkError as exc:
            print(f"pyrlyn-charts zbmk: {exc}", file=sys.stderr)
            return 1
        try:
            os.makedirs(a.dir, exist_ok=True)
        except OSError as exc:
            print(f"pyrlyn-charts zbmk: cannot create {a.dir}: {exc}", file=sys.stderr)
            return 1
        failed = False
        for name, chart in charts.items():
            svg = chart.save(os.path.join(a.dir, name + ".svg"))
            print("wrote", svg)
            if not a.no_png and png_converter() and not _png_beside(svg, a.cmd):
                failed = True
        return 1 if failed else 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
