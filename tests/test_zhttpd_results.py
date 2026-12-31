import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

from pyrlyn_charts import charts_from_report, load_report

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "zhttpd_results_to_zbmk.py"
spec = importlib.util.spec_from_file_location("zhttpd_results_to_zbmk", SCRIPT)
converter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(converter)

RPS = {"zhttpd": (100000.0, 98000.0, 99000.0), "nginx": (60000.0, 61000.0, 62000.0)}
LATENCY_S = {"zhttpd": 0.0006, "nginx": 0.001}
RSS_KIB = {"zhttpd": 5000, "nginx": 18000}


def oha_doc(server, rep):
    latency = LATENCY_S[server]
    return {
        "summary": {"total": 15.0, "slowest": latency * 10, "fastest": latency / 10, "average": latency,
                    "requestsPerSec": RPS[server][rep]},
        "latencyPercentiles": {"p50": latency, "p95": latency * 1.2, "p99": latency * 1.5},
        "firstBytePercentiles": {"p50": latency / 2, "p95": latency, "p99": latency * 1.2},
        "statusCodeDistribution": {"200": 1000}, "errorDistribution": {},
    }


def make_results(root):
    raw = root / "raw"
    raw.mkdir(parents=True)
    summary, runs = [], []
    for server in ("zhttpd", "nginx"):
        summary.append({"scenario": "http-1k-ka-c64", "server": server, "size": "1k", "keepalive": True})
        summary.append({"scenario": "http-1k-noka-c64", "server": server, "size": "1k", "keepalive": False})
        for scenario, keepalive in (("http-1k-ka-c64", True), ("http-1k-noka-c64", False)):
            for rep in range(3):
                name = f"{scenario}.{server}.r{rep + 1}.json"
                (raw / name).write_text(json.dumps(oha_doc(server, rep)))
                (raw / (name + ".err")).write_text(
                    "noise\n" + json.dumps({"server_memory": {"peak_rss_kib": RSS_KIB[server]}}) + "\n")
                runs.append({"scenario": scenario, "server": server, "size": "1k", "keepalive": keepalive,
                             "file": name})
    (root / "results.json").write_text(json.dumps({"summary": summary, "runs": runs}))
    (root / "env.txt").write_text(
        "host: Linux box 6.8.0 #1 SMP aarch64\ncpus: 8\nmemory_total_kib: 1024\noha: oha 1.16.0\n"
        "zhttpd: zhttpd version: zhttpd/0.1.0 built with Zig\nnginx: nginx version: nginx/1.30.8 built by gcc\n"
        "zhttpd_sha256: aa\nnginx_sha256: bb\n")


class ConvertTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        make_results(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_keep_alive_report_loads_and_charts(self):
        report = converter.convert(self.root, "ka")
        path = self.root / "ka.json"
        path.write_text(json.dumps(report))
        loaded = load_report(str(path))
        self.assertEqual(loaded["suite"]["name"], "zhttpd-vs-nginx-ka")
        self.assertEqual([c["runtime"] for c in loaded["cases"]], ["zhttpd", "nginx"])
        level = loaded["cases"][0]["load"]["levels"][0]
        self.assertEqual(level["rps"], 99000.0)  # median of the three repetitions
        self.assertEqual(level["latency_ns"]["p50"], 600000)
        self.assertEqual(level["ttfb_ns"]["p50"], 300000)
        self.assertEqual(level["peak_rss_bytes"], 5000 * 1024)
        self.assertEqual(loaded["runtimes"][0]["version"], "zhttpd/0.1.0")
        charts = charts_from_report(loaded, ours="zhttpd")
        self.assertEqual(list(charts), ["zhttpd-vs-nginx-ka"])

    def test_kernel_is_a_string_or_null(self):
        self.assertEqual(converter.convert(self.root, "ka")["host"]["kernel"], "6.8.0")
        env = self.root / "env.txt"
        env.write_text("".join(ln for ln in env.read_text().splitlines(True) if not ln.startswith("host: ")))
        self.assertIsNone(converter.convert(self.root, "ka")["host"]["kernel"])

    def test_modes_split_scenarios(self):
        ka = converter.convert(self.root, "ka")
        new = converter.convert(self.root, "new-conn")
        self.assertEqual(ka["cases"][0]["load"]["url"], new["cases"][0]["load"]["url"])
        self.assertIn("keep-alive", ka["cases"][0]["note"])
        self.assertIn("new connection", new["cases"][0]["note"])
        self.assertEqual(new["suite"]["name"], "zhttpd-vs-nginx-new-conn")

    def drop_runs(self, scenario, server):
        path = self.root / "results.json"
        data = json.loads(path.read_text())
        data["runs"] = [r for r in data["runs"] if (r["scenario"], r["server"]) != (scenario, server)]
        path.write_text(json.dumps(data))

    def test_missing_runs_name_the_server_and_the_scenario(self):
        self.drop_runs("http-1k-ka-c64", "nginx")
        with self.assertRaises(converter.MissingRunsError) as cm:
            converter.convert(self.root, "ka")
        self.assertIn("'nginx'", str(cm.exception))
        self.assertIn("'http-1k-ka-c64'", str(cm.exception))
        # The other mode does not need that scenario.
        self.assertEqual(len(converter.convert(self.root, "new-conn")["cases"]), 2)

    def test_command_line_reports_missing_runs_without_a_traceback(self):
        self.drop_runs("http-1k-ka-c64", "zhttpd")
        out = self.root / "out.json"
        with self.assertRaises(SystemExit) as cm:
            converter.main(["convert", str(self.root), str(out), "ka"])
        self.assertIn("'zhttpd'", str(cm.exception.code))
        self.assertIn("'http-1k-ka-c64'", str(cm.exception.code))
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
