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
    # Relative test: an absolute one printed every tick of a tiny axis (2.5e-13, 5e-13, ...) as "0".
    if abs(v - round(v)) <= 1e-9 * abs(v):
        return f"{v:,.0f}"
    return f"{v:g}"


def time_unit(values_ms):
    """Pick (unit, factor) for durations given in ms: \u00b5s below 1 ms, otherwise ms."""
    vals = [v for v in values_ms if v is not None]
    if vals and max(vals) < 1.0:
        return "\u00b5s", 1000.0
    return "ms", 1.0


def finite(v):
    """`v` as a float, or None when it is missing, not a number, NaN or infinite.

    Panels draw None as 'n/a', so a NaN or infinite measurement never reaches the SVG
    geometry (where it would crash the axis or write invalid 'nan'/'inf' attributes)."""
    if v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError, OverflowError):
        return None
    return f if math.isfinite(f) else None


def nice_ticks(vmax, target=4):
    """Round ticks 0..tick_max with step 1/2/2.5/5 x 10^k, about `target` intervals."""
    if vmax is None or not math.isfinite(vmax) or vmax <= 0:
        return [0, 1]
    raw = vmax / target
    if raw <= 0:                                        # subnormal: vmax / target underflowed
        return [0, vmax]
    mag = 10 ** math.floor(math.log10(raw))
    step = next((m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw), 10 * mag)
    if step <= 0:
        return [0, vmax]
    n = math.ceil(vmax / step - 1e-9)
    # Keep enough decimals for tiny steps: rounding to 10 decimals turned them all into 0.
    digits = max(10, 2 - math.floor(math.log10(step)))
    ticks = [round(i * step, digits) for i in range(n + 1)]
    if ticks[-1] <= 0:
        ticks[-1] = vmax
    return ticks
