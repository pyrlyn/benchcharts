import unittest

from pyrlyn_charts import fit_ticks, fit_ticks_vertical, layout_categories, mono_w, thin_step, wrap_label


class TicksTest(unittest.TestCase):
    def test_fit_ticks_thins_on_a_short_axis(self):
        wide = fit_ticks(204791, 600)
        narrow = fit_ticks(204791, 90)
        self.assertGreater(len(wide), len(narrow))
        self.assertGreaterEqual(narrow[-1], 204791)

    def test_fit_ticks_vertical_min_gap(self):
        ticks = fit_ticks_vertical(571.4, 60, min_gap=24)
        self.assertGreaterEqual(60 / (len(ticks) - 1), 24)


class LabelTest(unittest.TestCase):
    def test_wrap_at_breaks(self):
        self.assertEqual(wrap_label("huge_live_churn", 80, 12), ["huge_live_", "churn"])
        self.assertEqual(wrap_label("short", 200, 12), ["short"])
        self.assertIsNone(wrap_label("averyveryverylongidentifier", 60, 12))

    def test_hard_wrap_never_fails_and_fits(self):
        lines = wrap_label("averyveryverylongidentifier_with_more_words_than_fit", 60, 12, max_lines=3, hard=True)
        self.assertLessEqual(len(lines), 3)
        for line in lines:
            self.assertLessEqual(mono_w(line, 12), 60)
        self.assertTrue(lines[-1].endswith("\u2026"))

    def test_layout_flat(self):
        lay = layout_categories(["a", "bb", "ccc"], 100)
        self.assertEqual(lay.mode, "flat")

    def test_layout_wrap_fits_slots(self):
        labels = ["alloc_throughput", "cyclic_garbage", "wide_graph_churn"]
        lay = layout_categories(labels, 100, 12)
        self.assertEqual(lay.mode, "wrap")
        for lines in lay.lines:
            for line in lines:
                self.assertLessEqual(mono_w(line, 12), 100 - 8)

    def test_layout_thin_on_ordered_axis(self):
        labels = [f"{2 ** i} KiB" for i in range(12)]
        lay = layout_categories(labels, 30, 12, ordered=True)
        self.assertEqual(lay.mode, "thin")
        self.assertEqual(lay.step, thin_step(labels, 30, 12))
        shown = [i for i, lines in enumerate(lay.lines) if lines]
        self.assertEqual(shown, list(range(0, 12, lay.step)))

    def test_layout_rotate_as_last_resort(self):
        lay = layout_categories(["averyveryverylongidentifier"] * 4, 40, 12)
        self.assertEqual(lay.mode, "rotate")
        self.assertGreater(lay.height, 12)


if __name__ == "__main__":
    unittest.main()
