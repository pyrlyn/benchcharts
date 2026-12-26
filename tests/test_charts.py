import io
import os
import unittest
from contextlib import redirect_stdout
import xml.etree.ElementTree as ET

from pyrlyn_charts import BASE, OURS, Bar, Chart, ColumnPanel, Group, Panel, Series
from pyrlyn_charts.__main__ import demo_charts, main

GOLDEN = os.path.join(os.path.dirname(__file__), "golden")


class ChartTest(unittest.TestCase):
    def test_svg_is_valid_xml_and_deterministic(self):
        for name, chart in demo_charts().items():
            svg = chart.svg()
            self.assertEqual(svg, demo_charts()[name].svg())
            root = ET.fromstring(svg)
            self.assertTrue(root.tag.endswith("svg"))
            self.assertIsNone(root.find("{http://www.w3.org/2000/svg}style"))

    def test_golden(self):
        """The demo charts are byte-identical to tests/golden (update them on purpose with
        `python -m pyrlyn_charts demo tests/golden --no-png`)."""
        for name, chart in demo_charts().items():
            with open(os.path.join(GOLDEN, name + ".svg"), encoding="utf-8") as f:
                self.assertEqual(chart.svg(), f.read(), name)

    def test_long_group_labels_wrap_and_grow_the_card(self):
        def panel(label):
            return Panel("t", "n", [Group(label, [Bar(1.0, OURS)]), Group("b", [Bar(2.0, BASE)])])
        short, long_ = panel("a"), panel("a_very_long_configuration_name_with_release_flags")
        short.fit(440)
        long_.fit(440)
        self.assertGreater(long_.height(), short.height())
        self.assertGreater(len(long_._label_lines(long_.items[0])), 1)

    def test_column_panel_checks_lengths(self):
        with self.assertRaises(ValueError):
            ColumnPanel("t", "n", ["a", "b"], [Series("s", [1])])

    def test_column_badges(self):
        p = ColumnPanel("t", "n", ["a"], [Series("ours", [4.0]), Series("base", [2.0], role=BASE)])
        self.assertEqual(p._badges_for(0), [("2.00\u00d7", "solid")])
        chart = Chart("t", "s", columns=1).add(p)
        self.assertIn("2.00\u00d7", chart.svg())

    def test_column_label_modes_render(self):
        sizes = [f"{2 ** i} KiB" for i in range(16)]
        ordered = ColumnPanel("t", "n", sizes, [Series("ours", list(range(1, 17)))], ordered=True)
        long_ = ColumnPanel("t", "n", ["averyveryverylongidentifier"] * 6, [Series("ours", [1] * 6)])
        for panel, mode in ((ordered, "thin"), (long_, "rotate")):
            svg = Chart("t", "s", columns=1).add(panel).svg()
            self.assertEqual(panel._layout.mode, mode)
            ET.fromstring(svg)
        self.assertIn('transform="rotate(-35', Chart("t", "s", columns=1).add(long_).svg())

    def test_crowded_columns_keep_a_positive_width(self):
        cats = [f"c{i}" for i in range(60)]
        panel = ColumnPanel("t", "n", cats, [Series("ours", list(range(1, 61))),
                                             Series("checked", list(range(1, 61)), style="outline"),
                                             Series("base", list(range(1, 61)), role=BASE)], ordered=True)
        root = ET.fromstring(Chart("t", "s").add(panel).svg())
        rects = root.findall("{http://www.w3.org/2000/svg}rect")
        self.assertGreater(len(rects), 180)
        for rect in rects:
            self.assertGreater(float(rect.get("width")), 0)
            self.assertGreater(float(rect.get("height")), 0)

    def test_cli(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(main(["tokens"]), 0)
        self.assertIn('"ours": "#3B7DF0"', buf.getvalue())
        with self.assertRaises(SystemExit) as cm, redirect_stdout(io.StringIO()):
            main(["--version"])
        self.assertEqual(cm.exception.code, 0)


if __name__ == "__main__":
    unittest.main()
