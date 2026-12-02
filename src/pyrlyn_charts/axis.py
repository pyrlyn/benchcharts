"""Axis handling: value ticks that never collide and category labels that never overlap.

Value axes drop to fewer, rounder ticks until every tick label has room (`fit_ticks`,
`fit_ticks_vertical`). Category labels on a horizontal axis are laid out by `layout_categories`:
they stay on one line when they fit their slot, wrap onto two lines at natural break points
(space, `_`, `-`, `/`, `.`), are thinned to every k-th label on an ordered axis, and only as a last
resort are drawn at an angle. Long row labels of horizontal bar panels wrap the same way
(`wrap_label`).
"""
import math

from .fmt import fmt_tick, nice_ticks
from .svg import mono_w

BREAKS = " _-/."


def fit_ticks(vmax, length, size=10.5, pad=14, targets=(4, 3, 2), fmt=fmt_tick):
    """Ticks 0..tmax along a horizontal axis `length` px long: the first of `targets` (intervals)
    whose labels (mono, `size`) fit their spacing with `pad` px to spare."""
    ticks = nice_ticks(vmax, targets[-1])
    for target in targets:
        ticks = nice_ticks(vmax, target)
        tmax = ticks[-1]
        need = max(mono_w(fmt(t, tmax), size) for t in ticks) + pad
        if length / tmax * (ticks[1] - ticks[0]) >= need:
            break
    return ticks


def fit_ticks_vertical(vmax, length, min_gap=24, targets=(5, 4, 3, 2)):
    """Ticks along a vertical axis `length` px tall, at least `min_gap` px apart."""
    ticks = nice_ticks(vmax, targets[-1])
    for target in targets:
        ticks = nice_ticks(vmax, target)
        if length / (len(ticks) - 1) >= min_gap:
            break
    return ticks


def _pieces(label):
    """Split after break characters, keeping them: 'huge_live_churn' -> ['huge_', 'live_', 'churn']."""
    out, cur = [], ""
    for ch in str(label):
        cur += ch
        if ch in BREAKS:
            out.append(cur)
            cur = ""
    if cur:
        out.append(cur)
    return out


def wrap_label(label, max_w, size, max_lines=2, hard=False):
    """Greedy wrap of `label` into at most `max_lines` lines of mono text no wider than `max_w` px,
    breaking after space, `_`, `-`, `/` or `.`. Returns the list of lines, or None when it cannot be
    done. hard=True never fails: over-long pieces are split anywhere and the last line ends in an
    ellipsis when the label still does not fit."""
    if mono_w(label, size) <= max_w:
        return [str(label)]
    per = max(int(max_w // (size * 0.6)), 1)            # characters per line
    pieces = []
    for p in _pieces(label):
        while hard and len(p.rstrip()) > per:
            pieces.append(p[:per])
            p = p[per:]
        pieces.append(p)
    lines, cur = [], ""
    for p in pieces:
        if cur and mono_w((cur + p).rstrip(), size) > max_w:
            lines.append(cur.rstrip())
            cur = p
        else:
            cur += p
    if cur:
        lines.append(cur.rstrip())
    if len(lines) > max_lines or any(mono_w(s, size) > max_w for s in lines):
        if not hard:
            return None
        lines = lines[:max_lines]
        lines[-1] = lines[-1][:per - 1].rstrip() + "\u2026"
    return lines


def thin_step(labels, slot_w, size, gap=8):
    """Smallest k such that drawing every k-th label leaves `gap` px between neighbours."""
    widest = max((mono_w(s, size) for s in labels), default=0) + gap
    return max(1, math.ceil(widest / slot_w)) if slot_w > 0 else 1


class CategoryLayout:
    """Result of `layout_categories`: mode is 'flat', 'wrap', 'thin' or 'rotate'.

    lines[i]: the lines drawn for label i (empty when thinned out). height: px needed under the axis.
    angle: rotation in degrees for mode 'rotate'."""

    def __init__(self, mode, lines, height, angle=None, step=1):
        self.mode, self.lines, self.height, self.angle, self.step = mode, lines, height, angle, step

    def __repr__(self):
        return f"CategoryLayout({self.mode!r}, height={self.height:g})"


def layout_categories(labels, slot_w, size=12, gap=8, max_lines=2, ordered=False, angle=-35,
                      line_h=None):
    """Lay out category labels under a horizontal axis with `slot_w` px per category.

    Unordered (categorical) axes: one line if every label fits, else wrap to `max_lines`, else rotate
    by `angle`. Ordered axes (sizes, thread counts, dates): one line, else every k-th label."""
    labels = [str(s) for s in labels]
    lh = line_h or round(size * 1.3, 1)
    room = slot_w - gap
    if all(mono_w(s, size) <= room for s in labels):
        return CategoryLayout("flat", [[s] for s in labels], lh)
    if ordered:
        k = thin_step(labels, slot_w, size, gap)
        return CategoryLayout("thin", [[s] if i % k == 0 else [] for i, s in enumerate(labels)], lh, step=k)
    wrapped = [wrap_label(s, room, size, max_lines) for s in labels]
    if all(w is not None for w in wrapped):
        return CategoryLayout("wrap", wrapped, lh * max(len(w) for w in wrapped))
    widest = max(mono_w(s, size) for s in labels)
    a = math.radians(abs(angle))
    return CategoryLayout("rotate", [[s] for s in labels], widest * math.sin(a) + size * math.cos(a) + 4,
                          angle=angle)
