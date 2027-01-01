import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
import xml.etree.ElementTree as ET

from pyrlyn_charts import BASE, OURS, ColumnPanel, charts_from_report, load_report
from pyrlyn_charts.__main__ import main
from pyrlyn_charts.zbmk import (
    REPORT_FORMAT_CURRENT, REPORT_FORMAT_MIN, STATUS_FAILED, STATUS_OK, STATUS_PENDING,
    STATUS_UNAVAILABLE, ZbmkError, normalize_status, resolve_ours,
)

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")
MOBILE = os.path.join(FIXTURES, "zbmk-mobile.json")
MIXED = os.path.join(FIXTURES, "zbmk-v5-mixed.json")


class StatusTest(unittest.TestCase):
    def test_aliases(self):
        self.assertEqual(normalize_status("ok"), STATUS_OK)
        self.assertEqual(normalize_status("available"), STATUS_OK)
        self.assertEqual(normalize_status("skipped"), STATUS_UNAVAILABLE)
        self.assertEqual(normalize_status("unavailable"), STATUS_UNAVAILABLE)
        self.assertEqual(normalize_status("pending"), "pending")
        self.assertEqual(normalize_status("failed"), "failed")

    def test_unknown_status(self):
        with self.assertRaises(ZbmkError):
            normalize_status("maybe")


class LoadMobileSampleTest(unittest.TestCase):
    """The official zbmk docs/sample/mobile.json report (format_version 1)."""

    def setUp(self):
        self.report = load_report(MOBILE)

    def test_normalizes_v1_sample(self):
        self.assertEqual(self.report["format_version"], REPORT_FORMAT_MIN)
        self.assertEqual(self.report["suite"]["name"], "mobile")
        self.assertEqual(self.report["suite"]["profile"], "mobile")
        statuses = {runtime["name"]: runtime["status"] for runtime in self.report["runtimes"]}
        self.assertEqual(statuses["wasmtime"], STATUS_OK)
        self.assertEqual(statuses["kwa"], STATUS_OK)
        self.assertEqual(statuses["wasmer"], STATUS_UNAVAILABLE)
        self.assertEqual(statuses["wasm3"], STATUS_UNAVAILABLE)
        self.assertEqual(statuses["wasmedge"], STATUS_UNAVAILABLE)
        self.assertTrue(all(case["kind"] == "invoke" for case in self.report["cases"]))
        ok = [case for case in self.report["cases"] if case["status"] == STATUS_OK]
        skipped = [case for case in self.report["cases"] if case["status"] == STATUS_UNAVAILABLE]
        self.assertEqual(len(ok), 6)
        self.assertEqual(len(skipped), 9)

    def test_does_not_mutate_source_dict(self):
        with open(MOBILE, encoding="utf-8") as fh:
            raw = json.loads(fh.read())
        original_status = raw["runtimes"][1]["status"]
        self.assertEqual(original_status, "skipped")
        load_report(raw)
        self.assertEqual(raw["runtimes"][1]["status"], "skipped")
        self.assertNotIn("kind", raw["cases"][0])

    def test_loads_json_string(self):
        """A whole report passed as text is longer than any file name; it must not be stat()ed."""
        with open(MOBILE, encoding="utf-8") as fh:
            text = fh.read()
        self.assertEqual(load_report(text), self.report)

    def test_default_ours_is_first_successful_runtime(self):
        self.assertEqual(resolve_ours(self.report), "wasmtime")

    def test_unknown_ours(self):
        with self.assertRaises(ZbmkError) as cm:
            resolve_ours(self.report, ours="no-such-runtime")
        self.assertIn("no-such-runtime", str(cm.exception))

    def test_charts_mark_kwa_as_ours(self):
        charts = charts_from_report(self.report, ours="kwa")
        self.assertEqual(list(charts), ["mobile"])
        chart = charts["mobile"]
        names = [item[0] for item in chart.legend]
        self.assertEqual(names[0], "kwa")
        self.assertEqual(chart.legend[0][1], OURS)
        self.assertIn(("wasmtime", BASE), chart.legend)
        self.assertNotIn("wasmer", names)
        titles = [panel.title for panel in chart.panels]
        self.assertEqual(titles, ["Cold start", "Peak RSS", "Time to run", "Binary size"])
        # Shared byte unit: wasmtime is ~54 MiB, kwa ~1.7 MiB; both must be MiB.
        size = chart.panels[-1]
        self.assertEqual(size.unit, "MiB")
        svg = chart.svg()
        self.assertEqual(svg, charts_from_report(self.report, ours="kwa")["mobile"].svg())
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertIn("kwa", svg)
        self.assertIn("wasmtime", svg)
        self.assertIn("fib-20", svg)
        self.assertIn("format_version 1", svg)
        self.assertIn(f"the current zbmk schema is {REPORT_FORMAT_CURRENT}", svg)
        self.assertIn("Not plotted: wasmer", svg)

    def test_badges_use_wasmtime_as_baseline(self):
        chart = charts_from_report(self.report, ours="kwa")["mobile"]
        # kwa is smaller and faster than wasmtime on this sample; a ratio badge must appear.
        self.assertIn("×", chart.svg())


class LoadErrorsTest(unittest.TestCase):
    def test_invalid_json(self):
        with self.assertRaises(ZbmkError):
            load_report("{")

    def test_missing_keys(self):
        with self.assertRaises(ZbmkError) as cm:
            load_report({"format_version": 5})
        self.assertIn("missing required keys", str(cm.exception))

    def test_not_an_object(self):
        with self.assertRaises(ZbmkError):
            load_report("[]")

    def test_no_successful_cases(self):
        report = load_report(MOBILE)
        for case in report["cases"]:
            case["status"] = STATUS_UNAVAILABLE
        with self.assertRaises(ZbmkError) as cm:
            charts_from_report(report, ours="kwa")
        self.assertIn("no successful cases", str(cm.exception))


class LoadV5MixedTest(unittest.TestCase):
    def setUp(self):
        self.report = load_report(MIXED)

    def test_splits_charts_by_kind(self):
        self.assertEqual(self.report["format_version"], REPORT_FORMAT_CURRENT)
        charts = charts_from_report(self.report, ours="kwa")
        self.assertEqual(list(charts), ["mixed-invoke", "mixed-http-load", "mixed-n2n"])
        invoke = charts["mixed-invoke"]
        self.assertIn("Throughput", [p.title for p in invoke.panels])
        self.assertIn("TTFB", [p.title for p in invoke.panels])
        http = charts["mixed-http-load"]
        titles = [p.title for p in http.panels]
        self.assertEqual(titles[:4], ["Throughput", "Request duration", "TTFB", "Peak RSS"])
        self.assertIn("Cold TTFB", titles)
        self.assertIn("c=8", http.svg())
        self.assertIn("c=32", http.svg())
        n2n = charts["mixed-n2n"]
        self.assertIn("Exchange p50", [p.title for p in n2n.panels])
        self.assertIn("Correctness", [p.title for p in n2n.panels])
        for chart in charts.values():
            svg = chart.svg()
            ET.fromstring(svg)
            self.assertIn("kwa", svg)
            self.assertIn("wasmtime", svg)
            self.assertNotIn("format_version 1", svg)

    def test_http_throughput_values(self):
        chart = charts_from_report(self.report, ours="kwa")["mixed-http-load"]
        rps = chart.panels[0]
        kwa = next(s for s in rps.series if s.name == "kwa")
        wasmtime = next(s for s in rps.series if s.name == "wasmtime")
        self.assertEqual(kwa.values, [800.0, 2000.0])
        self.assertEqual(wasmtime.values, [400.0, 900.0])
        self.assertEqual(rps.series[0].role, OURS)
        self.assertEqual(rps.series[1].role, BASE)


class CasesWithoutResultTest(unittest.TestCase):
    """A case that is not `ok` keeps what it measured, but it is not a result."""

    def setUp(self):
        self.report = load_report(MIXED)

    def case(self, runtime, kind):
        return next(c for c in self.report["cases"] if c["runtime"] == runtime and c["kind"] == kind)

    def values(self, chart, runtime):
        """Values of one runtime in every column panel, keyed by panel title."""
        return {panel.title: series.values for panel in chart.panels if isinstance(panel, ColumnPanel)
                for series in panel.series if series.name == runtime}

    def test_every_kind_draws_na_for_a_case_that_is_not_ok(self):
        stems = {"invoke": "mixed-invoke", "http_load": "mixed-http-load", "n2n": "mixed-n2n"}
        for status in (STATUS_FAILED, STATUS_PENDING, STATUS_UNAVAILABLE):
            for kind, stem in stems.items():
                with self.subTest(status=status, kind=kind):
                    self.report = load_report(MIXED)
                    before = charts_from_report(self.report, ours="kwa")[stem]
                    self.case("kwa", kind)["status"] = status
                    chart = charts_from_report(self.report, ours="kwa")[stem]
                    kwa = self.values(chart, "kwa")
                    self.assertTrue(kwa)
                    for title, values in kwa.items():
                        self.assertEqual(values, [None] * len(values), title)
                    # The categories and the other runtime stay as they were.
                    self.assertEqual([len(v) for v in kwa.values()],
                                     [len(v) for v in self.values(before, "kwa").values()])
                    self.assertEqual(self.values(chart, "wasmtime"), self.values(before, "wasmtime"))
                    svg = chart.svg()
                    ET.fromstring(svg)
                    self.assertIn("n/a", svg)

    def test_load_levels_of_a_failed_case_stay_as_na_columns(self):
        self.case("wasmtime", "http_load")["load"]["levels"].pop()
        self.case("kwa", "http_load")["status"] = STATUS_FAILED
        chart = charts_from_report(self.report, ours="kwa")["mixed-http-load"]
        throughput = chart.panels[0]
        self.assertEqual(throughput.categories, ["c=8", "c=32"])
        self.assertEqual(self.values(chart, "wasmtime")["Throughput"], [400.0, None])

    def test_an_ok_case_is_used_when_the_same_case_also_failed(self):
        failed = dict(self.case("kwa", "invoke"), status=STATUS_FAILED, metrics=None, cold_start=None)
        expected = self.values(charts_from_report(self.report, ours="kwa")["mixed-invoke"], "kwa")
        self.report["cases"].insert(0, failed)
        chart = charts_from_report(self.report, ours="kwa")["mixed-invoke"]
        self.assertEqual(self.values(chart, "kwa"), expected)

    def test_missing_throughput_is_na(self):
        del self.case("kwa", "invoke")["metrics"]["throughput_per_s"]
        chart = charts_from_report(self.report, ours="kwa")["mixed-invoke"]
        kwa = self.values(chart, "kwa")
        self.assertEqual(kwa["Throughput"], [None])
        self.assertIsNotNone(kwa["Median wall"][0])
        self.assertIsNotNone(self.values(chart, "wasmtime")["Throughput"][0])
        ET.fromstring(chart.svg())


class CliTest(unittest.TestCase):
    def test_zbmk_cli_writes_svg(self):
        with tempfile.TemporaryDirectory() as tmp:
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(["zbmk", MOBILE, tmp, "--ours", "kwa", "--no-png"])
            self.assertEqual(code, 0)
            out = os.path.join(tmp, "mobile.svg")
            self.assertTrue(os.path.isfile(out))
            self.assertIn(out, buf.getvalue())
            with open(out, encoding="utf-8") as fh:
                svg = fh.read()
            ET.fromstring(svg)
            self.assertIn("kwa", svg)

    def test_zbmk_cli_mixed_writes_three_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(["zbmk", MIXED, tmp, "--ours", "kwa", "--no-png"])
            self.assertEqual(code, 0)
            for name in ("mixed-invoke.svg", "mixed-http-load.svg", "mixed-n2n.svg"):
                self.assertTrue(os.path.isfile(os.path.join(tmp, name)), name)

    def test_zbmk_cli_bad_file(self):
        buf = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(buf), redirect_stderr(err):
            code = main(["zbmk", os.path.join(FIXTURES, "no-such.json"), "--no-png"])
        self.assertEqual(code, 1)
        self.assertTrue(err.getvalue() or buf.getvalue())


if __name__ == "__main__":
    unittest.main()
