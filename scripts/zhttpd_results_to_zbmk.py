#!/usr/bin/env python3
"""Convert a `bench/zhttpd_vs_nginx.py` result directory (oha JSON) into a zbmk report.

    python3 scripts/zhttpd_results_to_zbmk.py RESULTS_DIR OUT.json {ka|new-conn}

RESULTS_DIR is `docs/benchmarks/` of pyrlyn/zhttpd: `results.json`, `env.txt`, `raw/`. The output is a
`format_version` 5 report with one `http_load` case per runtime and scenario (one load level each), so
`pyrlyn-charts zbmk OUT.json out/ --ours zhttpd` draws it. Latency values are medians over the
repetitions. `ka` keeps the keep-alive scenarios (requests/s), `new-conn` the scenarios with one connection
per request (connections/s). The file is converted, not written by `zbmk run`; the report says so.
"""
import hashlib
import json
import re
import statistics
import sys
from pathlib import Path

FORMAT_VERSION = 5
NS_PER_S = 1_000_000_000
BYTES_PER_KIB = 1024
OURS = "zhttpd"
BASELINE = "nginx"
CONCURRENCY = 64
SIZE_LABELS = {"1k": "1 KiB", "100k": "100 KiB", "1m": "1 MiB", "10m": "10 MiB"}
STATS = ("p50", "p95", "p99")
MODES = ("ka", "new-conn")


class MissingRunsError(ValueError):
    """The results have no run of one server for a scenario that is part of the report."""


def ns(seconds):
    return int(round(seconds * NS_PER_S))


def median(values):
    return statistics.median(values)


def read_env(path):
    return dict(line.split(": ", 1) for line in Path(path).read_text().splitlines() if ": " in line)


def version(text):
    """`name/x.y.z` out of the `--version` line stored in env.txt."""
    found = re.search(r"(?:zhttpd|nginx)/[0-9][0-9.]*", text)
    return found.group(0) if found else None


def level(runs, raw):
    """One load level: medians over the repetitions of one server and scenario."""
    docs = [json.loads((raw / r["file"]).read_text()) for r in runs]
    errs = []
    for r in runs:
        side = raw / (r["file"] + ".err")
        lines = [ln for ln in side.read_text().splitlines() if ln.startswith("{")] if side.exists() else []
        errs.append(json.loads(lines[-1]) if lines else {})
    codes = [d.get("statusCodeDistribution") or {} for d in docs]
    ok = [sum(v for k, v in c.items() if k.startswith("2")) for c in codes]
    total = [o + sum((d.get("errorDistribution") or {}).values()) + sum(
        v for k, v in c.items() if not k.startswith("2")) for o, c, d in zip(ok, codes, docs)]

    def stat(block, name):
        return ns(median([d[block][name] for d in docs]))

    def summary(block, extra):
        out = {"n": int(median(ok)), "min": ns(median([d["summary"]["fastest"] for d in docs])),
               "max": ns(median([d["summary"]["slowest"] for d in docs])),
               "mean": ns(median([d["summary"]["average"] for d in docs])), "stddev": 0.0}
        out.update({s: stat(block, s) for s in STATS})
        out.update(extra)
        return out

    peak_kib = max((e.get("server_memory") or {}).get("peak_rss_kib", 0) for e in errs)
    return {
        "concurrency": CONCURRENCY,
        "duration_ms": int(round(median([d["summary"]["total"] for d in docs]) * 1000)),
        "requests": int(median(total)), "ok": int(median(ok)), "failed": int(median(total)) - int(median(ok)),
        "rps": median([d["summary"]["requestsPerSec"] for d in docs]),
        "latency_ns": summary("latencyPercentiles", {}),
        "request_duration_ns": summary("latencyPercentiles", {}),
        "ttfb_ns": summary("firstBytePercentiles", {}),
        "peak_rss_bytes": peak_kib * BYTES_PER_KIB,
    }


def convert(results_dir, mode):
    results_dir = Path(results_dir)
    data = json.loads((results_dir / "results.json").read_text())
    env = read_env(results_dir / "env.txt")
    raw = results_dir / "raw"
    runs = data["runs"]
    cases, benches = [], []
    for s in data["summary"]:
        if s["keepalive"] == (mode == "ka") and s["scenario"] not in benches:
            benches.append(s["scenario"])
    for scenario in benches:
        for server in (OURS, BASELINE):
            sel = [r for r in runs if r["scenario"] == scenario and r["server"] == server]
            if not sel:
                raise MissingRunsError(f"results.json has no run of server {server!r} for scenario {scenario!r}")
            size = sel[0]["size"]
            how = "keep-alive" if sel[0]["keepalive"] else "new connection per request"
            cases.append({
                "benchmark": SIZE_LABELS[size],
                "runtime": server, "kind": "http_load", "status": "ok",
                "note": f"{SIZE_LABELS[size]} static file, {how}; median of {len(sel)} runs",
                "command": [server], "module": None, "module_sha256": None,
                "settings": {"warmups": 1, "runs": len(sel), "timeout_ms": 30000, "sample_interval_ms": 50},
                "cold_start": None, "metrics": None, "runs": [],
                "load": {"url": f"http://127.0.0.1:48080/static/{size}.bin", "cold_ttfb_ns": None,
                         "levels": [level(sel, raw)]},
            })
    runtimes = [{"name": n, "kind": n, "program": n, "path": None, "status": "ok", "note": None,
                 "version": version(env.get(n, "")),
                 "binary_sha256": env.get(f"{n}_sha256"), "binary_size_bytes": None} for n in (OURS, BASELINE)]
    scenarios = sorted(benches)
    return {
        "format_version": FORMAT_VERSION,
        "suite": {"name": f"zhttpd-vs-nginx-{mode}",
                  "description": "zhttpd vs nginx, HTTP/1.1 static files, 64 connections, 1 worker pinned to CPU 0; "
                                 "converted from bench/zhttpd_vs_nginx.py results (oha), not written by zbmk run",
                  "profile": "server", "path": "bench/zhttpd-vs-nginx.scenarios",
                  "sha256": hashlib.sha256("\n".join(scenarios).encode()).hexdigest()},
        "started_unix_ms": 0, "finished_unix_ms": 0,
        "zbmk": {"version": "converted", "rustc": "", "target": "aarch64-unknown-linux-gnu",
                 "profile": "release", "rustflags": ""},
        "host": {"os": "Linux", "os_version": "Ubuntu 24.04.5 LTS", "kernel": (env.get("host", "").split()[2:3] or
                 [None])[0], "arch": "aarch64", "cpu_brand": "Apple (Lima vz guest)",
                 "physical_cores": int(env.get("cpus", 0)), "logical_cores": int(env.get("cpus", 0)),
                 "total_memory_bytes": int(env.get("memory_total_kib", 0)) * BYTES_PER_KIB},
        "env": {k: env[k] for k in ("oha", "date") if k in env},
        "tools": [{"name": "oha", "command": ["oha", "--version"], "version": env.get("oha")}],
        "runtimes": runtimes, "cases": cases,
        "totals": {"ok": len(cases), "failed": 0, "pending": 0, "unavailable": 0},
    }


def main(argv):
    if len(argv) != 4 or argv[3] not in MODES:
        sys.exit(__doc__)
    try:
        report = convert(argv[1], argv[3])
    except MissingRunsError as exc:
        sys.exit(f"error: {exc}")
    Path(argv[2]).write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    main(sys.argv)
