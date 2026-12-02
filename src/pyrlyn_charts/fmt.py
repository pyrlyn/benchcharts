"""Number formatting and tick generation."""
import math


def fmt_value(v, decimals=None):
    """Compact exact label: 204,791 / 126 / 87.1 / 5.65 / 0.013."""
    if v is None:
        return "n/a"
    if decimals is not None:
        return f"{v:,.{decimals}f}"
    a = abs(v)
    if a >= 1000:
        return f"{v:,.0f}"
    if a >= 100:
        return f"{v:.0f}"
    if a >= 10:
        return f"{v:.1f}"
    if a >= 0.1:
        return f"{v:.2f}"
    if a == 0:
        return "0"
    return f"{v:.3g}"


def fmt_ratio(r):
    """Ratio to the baseline for the accent badge: 0.31x / 1.27x / 12x."""
    if r >= 10:
        return f"{r:.0f}\u00d7"
    if r < 0.01:
        return "<0.01\u00d7"
    return f"{r:.2f}\u00d7"


def fmt_tick(v, tick_max):
    """Axis tick: 0, 50k, 1.5M; plain with separators while the axis is small."""
    if v == 0:
        return "0"
    if tick_max >= 1e6:
        return f"{v / 1e6:g}M"
    if tick_max >= 1e4:
        return f"{v / 1e3:g}k"
    if abs(v - round(v)) < 1e-9:
        return f"{v:,.0f}"
    return f"{v:g}"


def time_unit(values_ms):
    """Pick (unit, factor) for durations given in ms: \u00b5s below 1 ms, otherwise ms."""
    vals = [v for v in values_ms if v is not None]
    if vals and max(vals) < 1.0:
        return "\u00b5s", 1000.0
    return "ms", 1.0


def nice_ticks(vmax, target=4):
    """Round ticks 0..tick_max with step 1/2/2.5/5 x 10^k, about `target` intervals."""
    if not vmax or vmax <= 0:
        return [0, 1]
    raw = vmax / target
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    n = math.ceil(vmax / step - 1e-9)
    return [round(i * step, 10) for i in range(n + 1)]
