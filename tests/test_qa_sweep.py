"""Regression tests for the QA sweep of 2026-12-18."""
import io
import json
import math
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from pyrlyn_charts import (BASE, OURS, Bar, Chart, ColumnPanel, Group, MatrixPanel, Panel, Series,
                           nice_ticks)
from pyrlyn_charts.__main__ import main
from pyrlyn_charts.zbmk import ZbmkError, load_report

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")
MOBILE = os.path.join(FIXTURES, "zbmk-mobile.json")
NAN = float("nan")
INF = float("inf")


def parse(svg):
    root = ET.fromstring(svg)
    for el in root.iter():
        for key, val in el.attrib.items():
            low = val.lower()
            if "nan" in low or "inf" in low:
                raise AssertionError(f"non-finite attribute {key}={val!r}")
    return root


class TinyScaleTest(unittest.TestCase):
    def test_nice_ticks_keep_tiny_values_apart(self):
        for vmax in (1e-12, 5e-11, 1e-300, 5e-324):
            ticks = nice_ticks(vmax)
            self.assertGreater(ticks[-1], 0, vmax)
            self.assertGreaterEqual(ticks[-1], vmax)
            self.assertEqual(len(set(ticks)), len(ticks), ticks)
            self.assertTrue(all(math.isfinite(t) for t in ticks))

    def test_nice_ticks_unchanged_for_normal_values(self):
        self.assertEqual(nice_ticks(0), [0, 1])
        self.assertEqual(nice_ticks(9.3), [0, 2.5, 5, 7.5, 10])
        self.assertEqual(nice_ticks(9.3, 2), [0, 5, 10])

    def test_tiny_values_render(self):
        bars = Chart("t", "s").add(Panel("p", "n", [Group(None, [Bar(1e-12), Bar(2e-12, BASE)])]))
        cols = Chart("t", "s", columns=1).add(
            ColumnPanel("p", "n", ["a", "b"], [Series("s", [1e-12, 2e-12])]))
        for chart in (bars, cols):
            parse(chart.svg())


class NonFiniteValueTest(unittest.TestCase):
    def test_nice_ticks_non_finite_max(self):
        self.assertEqual(nice_ticks(NAN), [0, 1])
        self.assertEqual(nice_ticks(INF), [0, 1])

    def test_bars_with_nan_or_inf(self):
        for bad in (NAN, INF, -INF):
            chart = Chart("t", "s").add(Panel("p", "n", [
                Group(None, [Bar(1.0, BASE), Bar(bad, OURS), Bar(2.0, OURS, lo=bad, hi=3.0),
                             Bar(4.0, OURS, paired=True, inner=bad)])]))
            svg = chart.svg()
            parse(svg)
            self.assertIn("n/a", svg)

    def test_all_nan_bars(self):
        parse(Chart("t", "s").add(Panel("p", "n", [Group(None, [Bar(NAN)])])).svg())

    def test_columns_with_nan_or_inf(self):
        for bad in (NAN, INF):
            chart = Chart("t", "s", columns=1).add(ColumnPanel(
                "p", "n", ["a", "b"],
                        [Series("ours", [bad, 2.0]),
                         Series("base", [1.0, bad], role=BASE)]))
            svg = chart.svg()
            parse(svg)
            self.assertIn("n/a", svg)
        parse(Chart("t", "s", columns=1).add(
            ColumnPanel("p", "n", ["a"], [Series("s", [NAN])])).svg())

    def test_matrix_with_nan(self):
        panel = MatrixPanel("p", "n", ["r", "q"], ["c"], [[(NAN,)], [(2.0,)]])
        svg = Chart("t", "s").add(panel).svg()
        parse(svg)


class EmptyPanelTest(unittest.TestCase):
    def test_column_panel_without_categories_or_series(self):
        parse(Chart("t", "s", columns=1).add(ColumnPanel("p", "n", [], [Series("s", [])])).svg())
        parse(Chart("t", "s", columns=1).add(ColumnPanel("p", "n", ["a"], [])).svg())

    def test_matrix_panel_without_rows_or_columns(self):
        parse(Chart("t", "s").add(MatrixPanel("p", "n", [], ["a"], [])).svg())
        parse(Chart("t", "s").add(MatrixPanel("p", "n", ["a"], [], [[]])).svg())


class XmlCharacterTest(unittest.TestCase):
    def test_control_characters_and_surrogates_are_dropped(self):
        chart = Chart("a\x01b\x0cc\udcffd", "s\x02", footnote=["f\x0b"])
        chart.add(Panel("p\x03", "n", [Group("g\x04", [Bar(1.0, name="x\x05")])]))
        svg = chart.svg()
        root = ET.fromstring(svg.encode("utf-8"))
        self.assertEqual(root.find("{http://www.w3.org/2000/svg}title").text, "abcd")
        self.assertIn("tab\tok", Chart("tab\tok", "s").svg())


class PngTest(unittest.TestCase):
    def test_missing_output_is_reported(self):
        from pyrlyn_charts import png as png_mod
        with tempfile.TemporaryDirectory() as tmp:
            svg = os.path.join(tmp, "c.svg")
            chart = Chart("t", "s").add(Panel("p", "n", [Group(None, [Bar(1.0)])]))
            chart.save(svg)
            out = os.path.join(tmp, "missing-dir", "c.png")
            with mock.patch.object(png_mod, "png_converter", return_value="fake"), \
                    mock.patch.object(png_mod.subprocess, "run"), redirect_stderr(io.StringIO()):
                # The fake converter exits successfully without writing the file.
                with mock.patch.object(png_mod, "_find_chrome", return_value="fake"):
                    result = png_mod.save_png(svg, out)
            self.assertIsNone(result)


class CliTest(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = main(argv)
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def test_png_missing_input(self):
        code, _, err = self.run_cli(["png", os.path.join(FIXTURES, "no-such.svg")])
        self.assertEqual(code, 1)
        self.assertIn("pyrlyn-charts png:", err)

    def test_png_not_an_svg(self):
        code, _, err = self.run_cli(["png", os.path.join(FIXTURES, "zbmk-mobile.json"),
                                     os.path.join(tempfile.gettempdir(), "unused.png")])
        self.assertEqual(code, 1)
        self.assertIn("pyrlyn-charts png:", err)

    def test_png_scale_must_be_positive(self):
        for bad in ("0", "-1"):
            code, _, err = self.run_cli(["png", "x.svg", "--scale", bad])
            self.assertEqual(code, 2)
            self.assertIn("positive", err)

    def test_demo_bad_output_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            blocker = os.path.join(tmp, "file")
            open(blocker, "w").close()
            code, _, err = self.run_cli(["demo", os.path.join(blocker, "sub"), "--no-png"])
            self.assertEqual(code, 1)
            self.assertIn("pyrlyn-charts demo:", err)

    def test_zbmk_bad_output_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            blocker = os.path.join(tmp, "file")
            open(blocker, "w").close()
            code, _, err = self.run_cli(["zbmk", MOBILE, os.path.join(blocker, "sub"), "--no-png"])
            self.assertEqual(code, 1)
            self.assertIn("pyrlyn-charts zbmk:", err)


class ZbmkInputTest(unittest.TestCase):
    def mutated(self, tmp, change):
        with open(MOBILE, encoding="utf-8") as f:
            data = json.load(f)
        change(data)
        path = os.path.join(tmp, "r.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return path

    def test_non_string_suite_name_is_a_zbmk_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            for bad in (5, None, ["a"]):
                path = self.mutated(tmp, lambda d, bad=bad: d["suite"].__setitem__("name", bad))
                with self.assertRaises(ZbmkError):
                    load_report(path)

    def test_non_utf8_report_is_a_zbmk_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "latin.json")
            with open(MOBILE, "rb") as f:
                raw = f.read()
            with open(path, "wb") as f:
                f.write(raw.replace(b'"profile"', b'"pro\xe9file"', 1) if b'"profile"' in raw
                        else b"\xff\xfe" + raw)
            with self.assertRaises(ZbmkError):
                load_report(path)


class FollowupReviewTest(unittest.TestCase):
    """Regression tests for the follow-up review of 2026-12-24."""

    def test_tiny_axis_tick_labels_stay_distinct(self):
        from pyrlyn_charts import fmt_tick
        for vmax in (1e-12, 5e-10, 3e-9):
            ticks = nice_ticks(vmax)
            labels = [fmt_tick(t, ticks[-1]) for t in ticks]
            self.assertEqual(len(set(labels)), len(labels), (vmax, labels))
        self.assertEqual(fmt_tick(3.0000000001, 5), "3")

    def test_suite_missing_keys_are_all_listed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = ZbmkInputTest().mutated(tmp, lambda d: d.__setitem__("suite", {}))
            with self.assertRaises(ZbmkError) as cm:
                load_report(path)
            self.assertIn("missing required keys: name, profile, path, sha256", str(cm.exception))

    def converter_fails(self):
        from pyrlyn_charts import png as png_mod
        err = __import__("subprocess").CalledProcessError(1, ["rsvg-convert"])
        return (mock.patch.object(png_mod, "png_converter", return_value="rsvg-convert"),
                mock.patch.object(png_mod.subprocess, "run", side_effect=err))

    def test_png_converter_error_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            svg = Chart("t", "s").add(Panel("p", "n", [Group(None, [Bar(1.0)])])).save(
                os.path.join(tmp, "c.svg"))
            conv, run = self.converter_fails()
            with conv, run:
                code, _, err = CliTest().run_cli(["png", svg])
            self.assertEqual(code, 1)
            self.assertIn("pyrlyn-charts png: cannot render", err)

    def test_zbmk_and_demo_converter_error_is_reported(self):
        from pyrlyn_charts import __main__ as cli
        for argv in (["zbmk", MOBILE], ["demo"]):
            with tempfile.TemporaryDirectory() as tmp:
                conv, run = self.converter_fails()
                with conv, run, mock.patch.object(cli, "png_converter", return_value="rsvg-convert"):
                    code, out, err = CliTest().run_cli(argv[:1] + ([argv[1], tmp] if len(argv) > 1 else [tmp]))
                self.assertEqual(code, 1, argv)
                self.assertIn(f"pyrlyn-charts {argv[0]}: cannot render", err)
                self.assertIn("wrote", out)
                self.assertTrue(any(f.endswith(".svg") for f in os.listdir(tmp)))


if __name__ == "__main__":
    unittest.main()
