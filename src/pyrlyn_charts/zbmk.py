"""Load a zbmk JSON report and turn it into Pyrlyn charts.

zbmk (https://github.com/pyrlyn/zbmk) writes a JSON report for agents and an HTML
report for people. The JSON layout is defined by `schema/zbmk-report.schema.json`.
The current layout is `format_version` 5; this loader also accepts versions 1-4 of
the same document. The committed samples in `docs/sample/` of zbmk are still
version 1: runtime status is `available`/`skipped`, totals use `skipped`, and
cases have no `kind`, TTFB, HTTP load or n2n blocks.

zbmk does not write CSV. Only the JSON report is read.

    from pyrlyn_charts.zbmk import load_report, charts_from_report
    report = load_report("zbmk-out/mobile.json")
    for name, chart in charts_from_report(report, ours="kwa").items():
        chart.save(f"{name}.svg")

Command line: `pyrlyn-charts zbmk REPORT.json [OUT_DIR] [--ours NAME] [--no-png]`.
"""
from __future__ import annotations

import json
from collections import OrderedDict
from copy import deepcopy
from pathlib import Path

from .bars import Bar, Group, Panel
from .chart import Chart
from .columns import ColumnPanel, Series
from .fmt import time_unit
from .theme import BASE, OURS


class ZbmkError(ValueError):
    """The file is not a zbmk JSON report that this loader can read."""


# Layout versions this loader understands. 5 is current in zbmk's schema;
# 1 is the layout of the committed docs/sample/*.json reports.
REPORT_FORMAT_MIN = 1
REPORT_FORMAT_CURRENT = 5

REQUIRED_REPORT_KEYS = (
    "format_version", "suite", "started_unix_ms", "finished_unix_ms",
    "zbmk", "host", "env", "tools", "runtimes", "cases", "totals",
)
REQUIRED_SUITE_KEYS = ("name", "profile", "path", "sha256")

NS_PER_MS = 1_000_000.0
BYTES_PER_KIB = 1024.0
BYTES_PER_MIB = BYTES_PER_KIB * BYTES_PER_KIB
BYTES_PER_GIB = BYTES_PER_MIB * BYTES_PER_KIB

KIND_INVOKE = "invoke"
KIND_HTTP_LOAD = "http_load"
KIND_N2N = "n2n"
KNOWN_KINDS = (KIND_INVOKE, KIND_HTTP_LOAD, KIND_N2N)

PROFILE_SERVER = "server"
PROFILE_MOBILE = "mobile"

STATUS_OK = "ok"
STATUS_FAILED = "failed"
STATUS_PENDING = "pending"
STATUS_UNAVAILABLE = "unavailable"

# format_version 1 used "available" on runtimes and "skipped" on runtimes and cases.
STATUS_ALIASES = {
    "ok": STATUS_OK,
    "available": STATUS_OK,
    "failed": STATUS_FAILED,
    "pending": STATUS_PENDING,
    "unavailable": STATUS_UNAVAILABLE,
    "skipped": STATUS_UNAVAILABLE,
}

STAT_P50 = "p50"
STAT_P95 = "p95"
STAT_P99 = "p99"
STAT_MEAN = "mean"

CHART_INVOKE = "invoke"
CHART_HTTP_LOAD = "http-load"
CHART_N2N = "n2n"

DEFAULT_CHART_WIDTH = 960
DEFAULT_CHART_COLUMNS = 2


def load_report(source):
    """Read and validate a zbmk JSON report.

    `source` is a path, a text file object, a JSON string, or an already-parsed dict.
    Returns a new dict: statuses are normalized to the format_version 5 spellings
    (`ok` / `failed` / `pending` / `unavailable`) and a missing `kind` defaults to
    `invoke`. The input is not mutated.
    """
    data = _read_source(source)
    if not isinstance(data, dict):
        raise ZbmkError("zbmk report must be a JSON object")
    missing = [key for key in REQUIRED_REPORT_KEYS if key not in data]
    if missing:
        raise ZbmkError("zbmk report is missing required keys: " + ", ".join(missing))
    report = deepcopy(data)
    report["format_version"] = _format_version(report["format_version"])
    suite = report["suite"]
    if not isinstance(suite, dict):
        raise ZbmkError("zbmk report field 'suite' must be an object")
    missing_suite = [key for key in REQUIRED_SUITE_KEYS if key not in suite]
    if missing_suite:
        raise ZbmkError("zbmk report suite is missing required keys: " + ", ".join(missing_suite))
    if not isinstance(suite["name"], str):
        raise ZbmkError(
            f"zbmk report field 'suite.name' must be a string, got {suite['name']!r}")
    if not isinstance(report["runtimes"], list):
        raise ZbmkError("zbmk report field 'runtimes' must be an array")
    if not isinstance(report["cases"], list):
        raise ZbmkError("zbmk report field 'cases' must be an array")
    for runtime in report["runtimes"]:
        if not isinstance(runtime, dict) or "name" not in runtime:
            raise ZbmkError("each runtime must be an object with a name")
        runtime["status"] = normalize_status(runtime.get("status"))
    for case in report["cases"]:
        if not isinstance(case, dict) or "benchmark" not in case or "runtime" not in case:
            raise ZbmkError("each case must be an object with benchmark and runtime")
        case["status"] = normalize_status(case.get("status"))
        kind = case.get("kind") or KIND_INVOKE
        if kind not in KNOWN_KINDS:
            raise ZbmkError(f"unsupported benchmark kind {kind!r}")
        case["kind"] = kind
    return report


def normalize_status(status):
    """Map a v1 or v5 status spelling to `ok` / `failed` / `pending` / `unavailable`."""
    if status is None:
        raise ZbmkError("missing status")
    key = str(status)
    if key not in STATUS_ALIASES:
        raise ZbmkError(f"unknown status {status!r}")
    return STATUS_ALIASES[key]


def resolve_ours(report, ours=None):
    """The runtime drawn in the brand accent.

    If `ours` is set, it must be a runtime name in the report. Otherwise the first
    runtime that has at least one `ok` case is used, or the first runtime listed.
    """
    names = [runtime["name"] for runtime in report["runtimes"]]
    if ours is not None:
        if ours not in names:
            have = ", ".join(names) if names else "none"
            raise ZbmkError(f"runtime {ours!r} is not in this report (have: {have})")
        return ours
    for runtime in report["runtimes"]:
        if any(case["runtime"] == runtime["name"] and case["status"] == STATUS_OK
               for case in report["cases"]):
            return runtime["name"]
    if names:
        return names[0]
    raise ZbmkError("report has no runtimes")


def charts_from_report(report, ours=None):
    """Build one `Chart` per benchmark kind that has at least one `ok` case.

    Keys are file stems (`mobile`, or `mixed-invoke` / `mixed-http-load` / `mixed-n2n`
    when the report mixes kinds). The accent series is `ours` (see `resolve_ours`).
    Other runtimes that have an `ok` case are drawn in gray; a third and further
    baseline uses the outlined style, because the palette has only two colours.
    Runtimes with no successful case of that kind are omitted (and listed in the
    footnote) rather than drawn as a column of n/a.
    """
    ours_name = resolve_ours(report, ours)
    kinds_present = []
    for kind in KNOWN_KINDS:
        if any(case["kind"] == kind and case["status"] == STATUS_OK for case in report["cases"]):
            kinds_present.append(kind)
    if not kinds_present:
        raise ZbmkError("report has no successful cases to chart")
    builders = {
        KIND_INVOKE: _invoke_chart,
        KIND_HTTP_LOAD: _http_load_chart,
        KIND_N2N: _n2n_chart,
    }
    charts = OrderedDict()
    multi = len(kinds_present) > 1
    suite_slug = _slug(report["suite"]["name"])
    kind_stems = {
        KIND_INVOKE: CHART_INVOKE,
        KIND_HTTP_LOAD: CHART_HTTP_LOAD,
        KIND_N2N: CHART_N2N,
    }
    for kind in kinds_present:
        stem = suite_slug if not multi else f"{suite_slug}-{kind_stems[kind]}"
        charts[stem] = builders[kind](report, ours_name)
    return charts


def _read_source(source):
    if isinstance(source, dict):
        return source
    if hasattr(source, "read"):
        text = source.read()
        if isinstance(text, bytes):
            text = text.decode("utf-8")
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise ZbmkError(f"invalid JSON: {exc}") from exc
    path = Path(source)
    try:
        is_path = path.is_file() or str(source).endswith(".json") or path.exists()
    except OSError:
        # A JSON document is not a usable file name ("File name too long" before Python 3.13).
        is_path = False
    if is_path:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise ZbmkError(f"cannot read {path}: {exc}") from exc
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise ZbmkError(f"invalid JSON in {path}: {exc}") from exc
    if isinstance(source, str):
        try:
            return json.loads(source)
        except json.JSONDecodeError as exc:
            raise ZbmkError(f"invalid JSON: {exc}") from exc
    raise ZbmkError(f"cannot load zbmk report from {type(source).__name__}")


def _format_version(value):
    try:
        version = int(value)
    except (TypeError, ValueError) as exc:
        raise ZbmkError(f"format_version must be an integer, got {value!r}") from exc
    if version < REPORT_FORMAT_MIN:
        raise ZbmkError(f"format_version {version} is older than this loader supports "
                        f"({REPORT_FORMAT_MIN})")
    return version


def _slug(name):
    chars = []
    for ch in name.strip().replace(" ", "-"):
        if ch.isalnum() or ch in "-_.":
            chars.append(ch)
        else:
            chars.append("-")
    slug = "".join(chars).strip("-._") or "zbmk-report"
    return slug.lower()


def _benchmarks(cases):
    names = []
    for case in cases:
        if case["benchmark"] not in names:
            names.append(case["benchmark"])
    return names


def _ok_runtimes(report, kind, ours):
    """Runtimes to draw: ours first, then others that have an ok case of this kind."""
    ok_names = []
    for runtime in report["runtimes"]:
        name = runtime["name"]
        if any(case["runtime"] == name and case["kind"] == kind and case["status"] == STATUS_OK
               for case in report["cases"]):
            ok_names.append(name)
    ordered = []
    if ours in ok_names:
        ordered.append(ours)
    for name in ok_names:
        if name != ours:
            ordered.append(name)
    if ours not in ordered:
        # Still include ours so the legend matches the request, as n/a columns.
        ordered.insert(0, ours)
    return ordered


def _series_roles(names, ours):
    roles = []
    baseline_index = 0
    for name in names:
        if name == ours:
            roles.append((name, OURS, "solid"))
        else:
            style = "solid" if baseline_index == 0 else "outline"
            roles.append((name, BASE, style))
            baseline_index += 1
    return roles


def _legend(roles):
    items = []
    for name, role, style in roles:
        items.append((name, role) if style == "solid" else (name, role, style))
    return items


def _find_case(report, benchmark, runtime, kind):
    for case in report["cases"]:
        if case["benchmark"] == benchmark and case["runtime"] == runtime and case["kind"] == kind:
            return case
    return None


def _find_ok_case(report, benchmark, runtime, kind):
    """The case whose values are drawn; one that is not `ok` has no result and gives n/a."""
    for case in report["cases"]:
        if (case["benchmark"] == benchmark and case["runtime"] == runtime and case["kind"] == kind
                and case["status"] == STATUS_OK):
            return case
    return None


def _stat(summary, name):
    if not isinstance(summary, dict):
        return None
    value = summary.get(name)
    if value is None:
        return None
    return float(value)


def _metric(case, metric):
    metrics = case.get("metrics") if case else None
    if not isinstance(metrics, dict):
        return None
    return metrics.get(metric)


def _metric_value(case, metric):
    value = _metric(case, metric)
    return None if value is None else float(value)


def _metric_stat(case, metric, stat):
    return _stat(_metric(case, metric), stat)


def _cold_start_field(case, field="wall_ns"):
    record = case.get("cold_start") if case else None
    if not isinstance(record, dict):
        return None
    value = record.get(field)
    return None if value is None else float(value)


def _column_values(report, kind, benches, runtimes, get):
    rows = []
    for runtime in runtimes:
        rows.append([get(_find_ok_case(report, bench, runtime, kind)) for bench in benches])
    return rows


def _byte_unit(values):
    """Pick a shared binary unit so every series in a panel is on the same scale."""
    present = [v for v in values if v is not None]
    peak = max(present) if present else 0.0
    if peak >= BYTES_PER_GIB:
        return "GiB", BYTES_PER_GIB
    if peak >= BYTES_PER_MIB:
        return "MiB", BYTES_PER_MIB
    if peak >= BYTES_PER_KIB:
        return "KiB", BYTES_PER_KIB
    return "B", 1.0


def _scale_bytes(values, divisor=None):
    unit, div = _byte_unit(values) if divisor is None else (None, divisor)
    scaled = [None if v is None else v / div for v in values]
    if divisor is None:
        return unit, scaled
    return scaled


def _column_panel(title, note, categories, roles, raw_rows, scale, unit_suffix="", ordered=False):
    flat = [v for row in raw_rows for v in row]
    if scale == "time":
        values_ms = [None if v is None else v / NS_PER_MS for v in flat]
        unit, factor = time_unit(values_ms)
        scaled_rows = [[None if v is None else (v / NS_PER_MS) * factor for v in row]
                       for row in raw_rows]
        unit_label = unit + (f" \u00b7 {unit_suffix}" if unit_suffix else "")
    elif scale == "bytes":
        unit, divisor = _byte_unit(flat)
        scaled_rows = [_scale_bytes(row, divisor) for row in raw_rows]
        unit_label = unit + (f" \u00b7 {unit_suffix}" if unit_suffix else "")
    elif scale == "percent":
        scaled_rows = raw_rows
        unit_label = "%" + (f" \u00b7 {unit_suffix}" if unit_suffix else "")
    elif scale == "ratio":
        scaled_rows = raw_rows
        unit_label = unit_suffix or "ratio"
    else:
        scaled_rows = raw_rows
        unit_label = unit_suffix
    series = [Series(name, values, role=role, style=style)
              for (name, role, style), values in zip(roles, scaled_rows)]
    return ColumnPanel(title, note, categories, series, unit=unit_label, ordered=ordered)


def _footnote(report, kind, ours):
    host = report.get("host") or {}
    build = report.get("zbmk") or {}
    host_line = " \u00b7 ".join(part for part in (
        " ".join(part for part in (host.get("os"), host.get("os_version")) if part),
        host.get("arch"),
        host.get("cpu_brand"),
    ) if part)
    version = build.get("version") or ""
    fmt = report["format_version"]
    lines = []
    if host_line:
        lines.append(host_line)
    meta = []
    if version:
        meta.append(f"zbmk {version}")
    meta.append(f"format_version {fmt}")
    if ours:
        meta.append(f"ours: {ours}")
    lines.append(" \u00b7 ".join(meta))
    if fmt != REPORT_FORMAT_CURRENT:
        lines.append(f"Loaded a format_version {fmt} report; the current zbmk schema is "
                     f"{REPORT_FORMAT_CURRENT}.")
    omitted = _omitted_runtime_notes(report, kind)
    if omitted:
        lines.append(omitted)
    failed = [case for case in report["cases"]
              if case["kind"] == kind and case["status"] == STATUS_FAILED]
    if failed:
        names = ", ".join(f"{case['runtime']}/{case['benchmark']}" for case in failed)
        lines.append(f"Failed: {names}.")
    return lines


def _omitted_runtime_notes(report, kind):
    bits = []
    seen = set()
    for runtime in report["runtimes"]:
        name = runtime["name"]
        if name in seen:
            continue
        has_ok = any(case["runtime"] == name and case["kind"] == kind
                     and case["status"] == STATUS_OK for case in report["cases"])
        if has_ok:
            continue
        # Prefer a case note for this kind, then the runtime note, then the status.
        note = runtime.get("note")
        for case in report["cases"]:
            if case["runtime"] == name and case["kind"] == kind and case.get("note"):
                note = case["note"]
                break
        status = runtime["status"]
        if status == STATUS_OK:
            # Runtime is present but this kind has no ok case (pending/unavailable per case).
            case_status = next((case["status"] for case in report["cases"]
                                if case["runtime"] == name and case["kind"] == kind), None)
            status = case_status or status
        label = f"{name} ({status}" + (f": {note}" if note else "") + ")"
        bits.append(label)
        seen.add(name)
    if not bits:
        return None
    return "Not plotted: " + "; ".join(bits) + "."


def _subtitle(report, extra=""):
    suite = report["suite"]
    description = (suite.get("description") or "").strip()
    profile = (suite.get("profile") or "").strip()
    parts = []
    if description:
        parts.append(description if description.endswith(".") else description + ".")
        if profile and profile.lower() not in description.lower():
            parts.append(f"Profile: {profile}.")
    elif profile:
        parts.append(f"{profile[0].upper() + profile[1:]} profile.")
    else:
        parts.append("zbmk report.")
    if extra:
        parts.append(extra)
    return " ".join(parts)


def _base_chart(report, ours, kind, title_suffix, extra_subtitle=""):
    roles_runtimes = _ok_runtimes(report, kind, ours)
    roles = _series_roles(roles_runtimes, ours)
    suite = report["suite"]
    title = suite["name"] if not title_suffix else f"{suite['name']}: {title_suffix}"
    kicker = f"zbmk \u00b7 {suite['name']}"
    chart = Chart(title, _subtitle(report, extra_subtitle),
                  legend=_legend(roles), footnote=_footnote(report, kind, ours),
                  width=DEFAULT_CHART_WIDTH, columns=DEFAULT_CHART_COLUMNS, kicker=kicker)
    return chart, roles_runtimes, roles


def _invoke_chart(report, ours):
    profile = report["suite"].get("profile") or PROFILE_SERVER
    benches = _benchmarks([c for c in report["cases"] if c["kind"] == KIND_INVOKE])
    chart, runtimes, roles = _base_chart(report, ours, KIND_INVOKE, "", "")

    def values(get):
        return _column_values(report, KIND_INVOKE, benches, runtimes, get)

    if profile == PROFILE_MOBILE:
        chart.add(_column_panel(
            "Cold start", "Process start to exit, nothing warm \u00b7 lower is better",
            benches, roles, values(lambda c: _cold_start_field(c, "wall_ns")), "time"))
        chart.add(_column_panel(
            "Peak RSS", "OS peak, p50 of measured runs \u00b7 lower is better",
            benches, roles, values(lambda c: _metric_stat(c, "peak_rss_bytes", STAT_P50)), "bytes"))
        chart.add(_column_panel(
            "Time to run", "Median wall clock of measured runs \u00b7 lower is better",
            benches, roles, values(lambda c: _metric_stat(c, "wall_ns", STAT_P50)), "time"))
        if _any_metric(report, KIND_INVOKE, "ttfb_ns"):
            chart.add(_column_panel(
                "TTFB", "Median time to first stdout byte \u00b7 lower is better",
                benches, roles, values(lambda c: _metric_stat(c, "ttfb_ns", STAT_P50)), "time"))
        size_panel = _binary_size_panel(report, roles)
        if size_panel is not None:
            chart.add(size_panel)
    else:
        chart.add(_column_panel(
            "Throughput", "Operations per second \u00b7 higher is better",
            benches, roles, values(lambda c: _metric_value(c, "throughput_per_s")), "rate",
            unit_suffix="operations per second"))
        chart.add(_column_panel(
            "Median wall", "p50 of measured runs \u00b7 lower is better",
            benches, roles, values(lambda c: _metric_stat(c, "wall_ns", STAT_P50)), "time"))
        chart.add(_column_panel(
            "p95 wall", "Lower is better",
            benches, roles, values(lambda c: _metric_stat(c, "wall_ns", STAT_P95)), "time"))
        chart.add(_column_panel(
            "Peak RSS", "OS peak, p50 of measured runs \u00b7 lower is better",
            benches, roles, values(lambda c: _metric_stat(c, "peak_rss_bytes", STAT_P50)), "bytes"))
        chart.add(_column_panel(
            "Cold start", "Process start to exit, nothing warm \u00b7 lower is better",
            benches, roles, values(lambda c: _cold_start_field(c, "wall_ns")), "time"))
        chart.add(_column_panel(
            "CPU use", "Mean (user + sys) / wall \u00b7 percent",
            benches, roles, values(lambda c: _metric_stat(c, "cpu_percent", STAT_MEAN)), "percent"))
        if _any_metric(report, KIND_INVOKE, "ttfb_ns"):
            chart.add(_column_panel(
                "TTFB", "Median time to first stdout byte \u00b7 lower is better",
                benches, roles, values(lambda c: _metric_stat(c, "ttfb_ns", STAT_P50)), "time"))
    return chart


def _any_metric(report, kind, key):
    for case in report["cases"]:
        if case["kind"] == kind and case["status"] == STATUS_OK:
            metrics = case.get("metrics") or {}
            if isinstance(metrics, dict) and metrics.get(key) is not None:
                return True
    return False


def _binary_size_panel(report, roles):
    names = [name for name, _, _ in roles]
    sizes = []
    for name in names:
        runtime = next((r for r in report["runtimes"] if r["name"] == name), None)
        size = None if runtime is None else runtime.get("binary_size_bytes")
        sizes.append(None if size is None else float(size))
    if all(v is None for v in sizes):
        return None
    unit, scaled = _scale_bytes(sizes)
    bars = []
    for (name, role, style), value in zip(roles, scaled):
        bars.append(Bar(value, role, style=style, name=name))
    return Panel("Binary size", "Runtime executable \u00b7 lower is better",
                 [Group(None, bars)], unit=unit, bar_h=22)


def _http_load_chart(report, ours):
    cases = [c for c in report["cases"] if c["kind"] == KIND_HTTP_LOAD]
    benches = _benchmarks(cases)
    chart, runtimes, roles = _base_chart(
        report, ours, KIND_HTTP_LOAD, "HTTP load",
        "Each category is one concurrency level.")
    categories = _load_categories(report, benches, runtimes)

    def level_value(get):
        rows = []
        for runtime in runtimes:
            row = []
            for bench, concurrency in categories:
                case = _find_ok_case(report, bench, runtime, KIND_HTTP_LOAD)
                row.append(get(case, concurrency))
            rows.append(row)
        return rows

    labels = [_load_label(bench, concurrency, multi=len(benches) > 1)
              for bench, concurrency in categories]
    chart.add(_column_panel(
        "Throughput", "Successful requests per second \u00b7 higher is better",
        labels, roles, level_value(_load_rps), "rate",
        unit_suffix="requests per second", ordered=True))
    chart.add(_column_panel(
        "Request duration", "p50, write to last response byte \u00b7 lower is better",
        labels, roles, level_value(lambda c, n: _load_duration_stat(c, n, STAT_P50)), "time",
        ordered=True))
    chart.add(_column_panel(
        "TTFB", "p50 time to first response byte \u00b7 lower is better",
        labels, roles, level_value(lambda c, n: _load_ttfb_stat(c, n, STAT_P50)), "time",
        ordered=True))
    chart.add(_column_panel(
        "Peak RSS", "Server process at this level \u00b7 lower is better",
        labels, roles, level_value(_load_rss), "bytes", ordered=True))
    # Cold TTFB is per case, not per level. One panel with a category per benchmark.
    cold_categories = benches
    cold_rows = []
    for runtime in runtimes:
        cold_rows.append([
            _load_cold_ttfb(_find_ok_case(report, bench, runtime, KIND_HTTP_LOAD))
            for bench in benches
        ])
    if any(v is not None for row in cold_rows for v in row):
        chart.add(_column_panel(
            "Cold TTFB", "First request after the server was accepting connections \u00b7 lower is better",
            cold_categories, roles, cold_rows, "time"))
    return chart


def _load_categories(report, benches, runtimes):
    pairs = []
    for bench in benches:
        seen = []
        for runtime in runtimes:
            case = _find_case(report, bench, runtime, KIND_HTTP_LOAD)
            load = (case or {}).get("load") or {}
            for level in load.get("levels") or []:
                concurrency = level.get("concurrency")
                if concurrency is not None and concurrency not in seen:
                    seen.append(concurrency)
                    pairs.append((bench, concurrency))
        if not seen:
            pairs.append((bench, None))
    return pairs


def _load_label(bench, concurrency, multi):
    if concurrency is None:
        return bench
    label = f"c={concurrency}"
    return f"{bench} \u00b7 {label}" if multi else label


def _load_level(case, concurrency):
    if not case:
        return None
    load = case.get("load") or {}
    for level in load.get("levels") or []:
        if level.get("concurrency") == concurrency:
            return level
    return None


def _load_rps(case, concurrency):
    level = _load_level(case, concurrency)
    if not level or level.get("rps") is None:
        return None
    return float(level["rps"])


def _load_rss(case, concurrency):
    level = _load_level(case, concurrency)
    if not level or level.get("peak_rss_bytes") is None:
        return None
    return float(level["peak_rss_bytes"])


def _load_duration_stat(case, concurrency, stat):
    level = _load_level(case, concurrency)
    if not level:
        return None
    summary = level.get("request_duration_ns") or level.get("latency_ns")
    return _stat(summary, stat)


def _load_ttfb_stat(case, concurrency, stat):
    level = _load_level(case, concurrency)
    if not level:
        return None
    return _stat(level.get("ttfb_ns"), stat)


def _load_cold_ttfb(case):
    if not case:
        return None
    load = case.get("load") or {}
    value = load.get("cold_ttfb_ns")
    return None if value is None else float(value)


def _n2n_chart(report, ours):
    cases = [c for c in report["cases"] if c["kind"] == KIND_N2N]
    benches = _benchmarks(cases)
    chart, runtimes, roles = _base_chart(
        report, ours, KIND_N2N, "n2n",
        "Round-trip time from send to a complete matching reply.")

    def values(get):
        return _column_values(report, KIND_N2N, benches, runtimes, get)

    def exchange(case, stat):
        if not case:
            return None
        block = case.get("n2n") or {}
        return _stat(block.get("exchange_ns"), stat)

    def correctness(case):
        if not case:
            return None
        block = case.get("n2n") or {}
        value = block.get("correctness_ratio")
        return None if value is None else float(value) * 100.0

    chart.add(_column_panel(
        "Exchange p50", "Round-trip time \u00b7 lower is better",
        benches, roles, values(lambda c: exchange(c, STAT_P50)), "time"))
    chart.add(_column_panel(
        "Exchange p95", "Lower is better",
        benches, roles, values(lambda c: exchange(c, STAT_P95)), "time"))
    chart.add(_column_panel(
        "Exchange p99", "Lower is better",
        benches, roles, values(lambda c: exchange(c, STAT_P99)), "time"))
    chart.add(_column_panel(
        "Correctness", "Matching replies \u00b7 higher is better",
        benches, roles, values(correctness), "percent"))
    return chart
