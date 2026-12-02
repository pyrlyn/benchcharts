import unittest

from pyrlyn_charts import fmt_ratio, fmt_tick, fmt_value, nice_ticks, time_unit, tokens


class FormatTest(unittest.TestCase):
    def test_fmt_value(self):
        self.assertEqual(fmt_value(None), "n/a")
        self.assertEqual(fmt_value(204791), "204,791")
        self.assertEqual(fmt_value(126.4), "126")
        self.assertEqual(fmt_value(87.14), "87.1")
        self.assertEqual(fmt_value(5.654), "5.65")
        self.assertEqual(fmt_value(0.0131), "0.0131")
        self.assertEqual(fmt_value(0), "0")
        self.assertEqual(fmt_value(1234.5, 1), "1,234.5")

    def test_fmt_ratio(self):
        self.assertEqual(fmt_ratio(0.314), "0.31\u00d7")
        self.assertEqual(fmt_ratio(12.4), "12\u00d7")
        self.assertEqual(fmt_ratio(0.001), "<0.01\u00d7")

    def test_fmt_tick(self):
        self.assertEqual(fmt_tick(0, 100), "0")
        self.assertEqual(fmt_tick(50000, 200000), "50k")
        self.assertEqual(fmt_tick(1500000, 2000000), "1.5M")
        self.assertEqual(fmt_tick(2.5, 10), "2.5")
        self.assertEqual(fmt_tick(2000, 5000), "2,000")

    def test_nice_ticks(self):
        self.assertEqual(nice_ticks(0), [0, 1])
        self.assertEqual(nice_ticks(9.3), [0, 2.5, 5, 7.5, 10])
        self.assertEqual(nice_ticks(9.3, 2), [0, 5, 10])
        ticks = nice_ticks(571.4, 5)
        self.assertGreaterEqual(ticks[-1], 571.4)

    def test_time_unit(self):
        self.assertEqual(time_unit([0.2, 0.5, None]), ("\u00b5s", 1000.0))
        self.assertEqual(time_unit([0.2, 3.0]), ("ms", 1.0))

    def test_tokens(self):
        t = tokens()
        self.assertEqual(t["colors"]["ours"], "#3B7DF0")
        self.assertEqual(t["colors"]["base"], "#8B949E")
        self.assertIn("IBM Plex Mono", t["fonts"]["mono"])


if __name__ == "__main__":
    unittest.main()
