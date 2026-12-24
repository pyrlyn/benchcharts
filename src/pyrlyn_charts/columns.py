"""Column panel: grouped vertical bars over categories (scenarios, sizes, workloads).

Categories run along the horizontal axis and their labels never overlap: `pyrlyn_charts.axis.
layout_categories` keeps them on one line, wraps them, thins them (ordered axes) or angles them,
and the card grows to fit. Every bar carries its value; with `badges=True` each category gets one
ratio badge per series of ours, relative to the first baseline series in that category.
"""
from .axis import fit_ticks_vertical, layout_categories
from .fmt import finite, fmt_ratio, fmt_tick, fmt_value
from .svg import card, card_head, mono_w, txt
from .theme import BASE, COLORS, OURS, PAD, RULE, RX, TEXT


class Series:
    """One column series. values[i] belongs to category i (None draws 'n/a').

    role: OURS (accent) or BASE (gray). style: 'solid', or 'outline' for a second configuration of
    the same project (e.g. a debug or validating build) drawn as a pale outlined column."""

    def __init__(self, name, values, role=OURS, style="solid"):
        self.name, self.values = name, [finite(v) for v in values]
        self.role, self.style = role, style


class ColumnPanel:
    """Grouped vertical bars (a card) with a value axis on the left and categories below.

    categories: labels along the x axis. series: list of Series. unit: value axis title (drawn above
    the axis). ordered=True says the categories are an ordered scale (sizes, thread counts): labels
    that do not fit are thinned to every k-th instead of wrapped. plot_h: plot height in px.
    """

    HEAD_H = PAD + 46
    UNIT_H = 20
    VALUE_H = 18         # headroom above the tallest column for its value label
    LABEL_FS = 12
    BADGE_H = 26
    GROUP_FILL = 0.68    # share of a category slot taken by its columns

    def __init__(self, title, note, categories, series, unit="", fmt=fmt_value, badges=True,
                 title_mono=False, ordered=False, plot_h=200, max_bar_w=40):
        self.title, self.note, self.categories, self.series = title, note, list(categories), list(series)
        self.unit, self.fmt, self.badges, self.title_mono = unit, fmt, badges, title_mono
        self.ordered, self.plot_h, self.max_bar_w = ordered, plot_h, max_bar_w
        self._layout = None
        for s in self.series:
            if len(s.values) != len(self.categories):
                raise ValueError(f"series {s.name!r} has {len(s.values)} values for "
                                 f"{len(self.categories)} categories")

    # ------------------------------------------------------------------ geometry

    def _vmax(self):
        vals = [v for s in self.series for v in s.values if v is not None]
        return max(vals) if vals else 1

    def _ticks(self):
        return fit_ticks_vertical(self._vmax(), self.plot_h)

    def _gutter(self):
        ticks = self._ticks()
        return max(mono_w(fmt_tick(t, ticks[-1]), 10.5) for t in ticks) + 12

    def _has_badges(self):
        return self.badges and any(s.role == OURS for s in self.series) and any(s.role == BASE for s in self.series)

    def fit(self, w):
        """Lay the category labels out for a card `w` px wide (called by Chart before height())."""
        pw = w - 2 * PAD - self._gutter()
        self._layout = layout_categories(self.categories, pw / max(len(self.categories), 1), self.LABEL_FS,
                                         ordered=self.ordered)
        return self

    def height(self):
        lay_h = self._layout.height if self._layout else round(self.LABEL_FS * 1.3, 1)
        extra = 16 if self._layout and self._layout.mode == "rotate" else 0
        return (self.HEAD_H + self.UNIT_H + self.VALUE_H + self.plot_h + 10 + lay_h + extra
                + (self.BADGE_H if self._has_badges() else 0) + PAD - 4)

    # ------------------------------------------------------------------ drawing

    def _value_size(self, pitch):
        labels = [self.fmt(v) for s in self.series for v in s.values if v is not None]
        for size in (10.5, 9):
            if max((mono_w(t, size) for t in labels), default=0) <= pitch + 2:
                return size
        return None

    def _badges_for(self, ci):
        base = next((s.values[ci] for s in self.series if s.role == BASE and s.values[ci]), None)
        if not base:
            return []
        return [(fmt_ratio(s.values[ci] / base), s.style) for s in self.series
                if s.role == OURS and s.values[ci]]

    def draw(self, out, x, y, w, h=None):
        if self._layout is None:
            self.fit(w)
        lay = self._layout
        card(out, x, y, w, h or self.height())
        card_head(out, x, y, self.title, self.note, self.title_mono)
        ix, iw = x + PAD, w - 2 * PAD
        gutter = self._gutter()
        px0, pw = ix + gutter, iw - gutter
        ticks = self._ticks()
        tmax = ticks[-1]
        top = y + self.HEAD_H + self.UNIT_H + self.VALUE_H
        bottom = top + self.plot_h
        sy = lambda v: bottom - self.plot_h * v / tmax

        if self.unit:
            out.append(txt(ix, y + self.HEAD_H + 6, self.unit, 10.5, sans=True))
        for t in ticks:                                     # dashed hairlines, solid zero line
            gy = round(sy(t), 1)
            if t == 0:
                out.append(f'<line x1="{px0 - 4:.1f}" y1="{gy}" x2="{ix + iw:.1f}" y2="{gy}" '
                           f'stroke="{RULE}" stroke-opacity="0.5"/>')
            else:
                out.append(f'<line x1="{px0 - 4:.1f}" y1="{gy}" x2="{ix + iw:.1f}" y2="{gy}" '
                           f'stroke="{RULE}" stroke-opacity="0.28" stroke-dasharray="2 4"/>')
            out.append(txt(round(px0 - 10, 1), gy + 3.8, fmt_tick(t, tmax), 10.5, anchor="end"))

        n_cat, n_ser = len(self.categories), len(self.series)
        slot = pw / n_cat if n_cat else pw
        per = slot * self.GROUP_FILL / max(n_ser, 1)        # px per column, gap included
        gap = 4 if per >= 5 else per / 2                    # crowded axis: never a negative width
        bar_w = min(per - gap, self.max_bar_w)
        pitch = bar_w + gap
        group_w = pitch * n_ser - gap
        vfs = self._value_size(pitch)
        label_y = bottom + 18
        for ci, cat in enumerate(self.categories):
            cx = px0 + slot * (ci + 0.5)
            gx = cx - group_w / 2
            for si, s in enumerate(self.series):
                v = s.values[ci]
                bx = gx + si * pitch
                col = COLORS[s.role]
                mid = round(bx + bar_w / 2, 1)
                if v is None:
                    out.append(txt(mid, bottom - 6, "n/a", 9, anchor="middle"))
                    continue
                bh = max(self.plot_h * v / tmax, 2)
                rx = min(RX, bar_w / 2)
                if s.style == "outline":
                    out.append(f'<rect x="{bx + 0.75:.2f}" y="{bottom - bh + 0.75:.2f}" '
                               f'width="{max(bar_w - 1.5, 0.5):.1f}" '
                               f'height="{max(bh - 1.5, 0.5):.1f}" rx="{rx}" fill="{col}" fill-opacity="0.16" '
                               f'stroke="{col}" stroke-width="1.5"/>')
                else:
                    out.append(f'<rect x="{bx:.1f}" y="{bottom - bh:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" '
                               f'rx="{rx}" fill="{col}"/>')
                if vfs:
                    out.append(txt(mid, round(bottom - bh - 5, 1), self.fmt(v), vfs, anchor="middle",
                                   fill=col if s.role == OURS else TEXT,
                                   bold=s.role == OURS and s.style == "solid"))
            lines = lay.lines[ci]
            if lay.mode == "rotate":
                out.append(txt(round(cx + 4, 1), label_y, lines[0], self.LABEL_FS, anchor="end",
                               rotate=lay.angle))
            else:
                for li, line in enumerate(lines):
                    out.append(txt(round(cx, 1), label_y + li * round(self.LABEL_FS * 1.3, 1), line,
                                   self.LABEL_FS, anchor="middle"))
        if self._has_badges():
            extra = 16 if lay.mode == "rotate" else 0
            by = bottom + 10 + lay.height + extra
            for ci in range(n_cat):
                chips = self._badges_for(ci)
                widths = [mono_w(r, 10.5) + 12 for r, _ in chips]
                if sum(widths) + 4 * (len(widths) - 1) > slot - 4:      # keep the solid series only
                    chips = [c for c in chips if c[1] == "solid"]
                    widths = [mono_w(r, 10.5) + 12 for r, _ in chips]
                if not chips or sum(widths) + 4 * (len(widths) - 1) > slot - 4:
                    continue
                cxr = px0 + slot * (ci + 0.5) - (sum(widths) + 4 * (len(widths) - 1)) / 2
                for (r, style), cw in zip(chips, widths):
                    if style == "outline":
                        out.append(f'<rect x="{cxr + 0.5:.1f}" y="{by + 0.5:.1f}" width="{cw - 1:.1f}" height="15" '
                                   f'rx="7.5" fill="none" stroke="{COLORS[OURS]}" stroke-opacity="0.55"/>')
                    else:
                        out.append(f'<rect x="{cxr:.1f}" y="{by:.1f}" width="{cw:.1f}" height="16" rx="8" '
                                   f'fill="{COLORS[OURS]}" fill-opacity="0.14"/>')
                    out.append(txt(round(cxr + cw / 2, 1), by + 11.8, r, 10.5, fill=COLORS[OURS], anchor="middle",
                                   bold=style == "solid"))
                    cxr += cw + 4
