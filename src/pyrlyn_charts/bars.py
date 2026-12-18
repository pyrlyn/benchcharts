"""Horizontal bar panels: grouped bars, paired (range) bars, min-max rails and ratio badges."""
from .axis import fit_ticks, wrap_label
from .fmt import finite, fmt_ratio, fmt_tick, fmt_value
from .svg import card, card_head, mono_w, txt
from .theme import BASE, COLORS, OURS, PAD, RULE, RX, TEXT


class Bar:
    """One bar. role: OURS/BASE. style: 'solid' or 'outline'. lo/hi: optional min-max range rail.

    paired=True draws a range pair in one row: `value` (the larger, e.g. peak RSS, max pause) as a pale
    outlined bar and `inner` (the smaller, e.g. average RSS, p99 pause) as a solid bar inside it. The
    label reads "value / inner"."""

    def __init__(self, value, role=OURS, style="solid", name=None, lo=None, hi=None, paired=False, inner=None):
        # NaN / infinite measurements are drawn as 'n/a' instead of breaking the axis.
        self.value, self.lo, self.hi = finite(value), finite(lo), finite(hi)
        self.inner = finite(inner)
        self.role, self.style, self.name, self.paired = role, style, name, paired

    def label(self, fmt, sep=" / "):
        if self.paired:
            if self.value is None and self.inner is None:
                return "n/a"
            return f"{fmt(self.value)}{sep}{fmt(self.inner)}"
        return fmt(self.value)


class Group:
    """Bars that belong together. `label` is drawn once, vertically centred on the group."""

    def __init__(self, label, bars, bold=False):
        self.label, self.bars, self.bold = label, bars, bold


class Header:
    """A small bold sub-heading between groups."""

    def __init__(self, text):
        self.text = text


class Panel:
    """Horizontal bar panel (a card) with a shared linear axis.

    items: list of Group / Header. unit: axis title. note: muted caps line under the title.
    fmt: value formatter (v) -> str. bar_h: bar thickness in px. badges: draw the ratio to the
    baseline (a BASE bar in the same group, or the only BASE bar of the panel) for every OURS bar.
    label_max: largest share of the card width the group labels may take; longer labels wrap onto
    two lines at natural break points (see `pyrlyn_charts.axis.wrap_label`).
    """

    def __init__(self, title, note, items, unit="", fmt=fmt_value, bar_h=14, bar_gap=3, group_gap=8,
                 badges=True, title_mono=False, label_max=0.4):
        self.title, self.note, self.items, self.unit = title, note, items, unit
        self.fmt, self.bar_h, self.bar_gap, self.group_gap = fmt, bar_h, bar_gap, group_gap
        self.badges, self.title_mono, self.label_max = badges, title_mono, label_max
        self._lines = {}

    HEAD_H = PAD + 46
    AXIS_H = 52
    KICKER_H = 26
    LABEL_FS = 12
    LINE_H = 15

    def _bars(self):
        return [b for g in self.items if isinstance(g, Group) for b in g.bars]

    def fit(self, w):
        """Decide label wrapping for a card `w` px wide. Called by Chart before height() and draw()."""
        iw = w - 2 * PAD
        self._lines = {}
        limit = iw * self.label_max - 14
        for g in self.items:
            if isinstance(g, Group) and g.label and mono_w(g.label, self.LABEL_FS) > limit:
                lines = wrap_label(g.label, limit, self.LABEL_FS, max_lines=3, hard=True)
                if lines and len(lines) > 1:
                    self._lines[id(g)] = lines
        return self

    def _label_lines(self, g):
        return self._lines.get(id(g)) or [g.label]

    def _group_h(self, g):
        rail = 8 if any(b.lo is not None for b in g.bars) else 0
        h = len(g.bars) * (self.bar_h + self.bar_gap) - self.bar_gap + rail * len(g.bars)
        n = len(self._lines.get(id(g), ()))
        if n > 1:
            h = max(h, n * self.LINE_H)
        return h + self.group_gap

    def body_h(self):
        return sum(self.KICKER_H if isinstance(it, Header) else self._group_h(it) for it in self.items)

    def height(self):
        return self.HEAD_H + self.body_h() - self.group_gap + self.AXIS_H

    def _base_of(self, g):
        for b in g.bars:
            if b.role == BASE and b.value:
                return b.value
        bases = [b for b in self._bars() if b.role == BASE and b.value]
        return bases[0].value if len(bases) == 1 else None

    def draw(self, out, x, y, w, h=None):
        fs = self.LABEL_FS
        bars = self._bars()
        card(out, x, y, w, h or self.height())
        card_head(out, x, y, self.title, self.note, self.title_mono)
        ix, iw = x + PAD, w - 2 * PAD
        labels = [s for g in self.items if isinstance(g, Group) and g.label for s in self._label_lines(g)] + \
                 [b.name for b in bars if b.name]
        gutter = max([mono_w(s, fs) for s in labels] or [0]) + (14 if labels else 0)
        top = [b.hi if b.hi is not None else b.value for b in bars if b.value is not None]
        top += [b.inner for b in bars if b.inner is not None]
        sep = "/" if any(b.paired for b in bars) and iw < 420 else " / "
        val_w = max([mono_w(b.label(self.fmt, sep), fs) for b in bars] or [0]) + 10
        chips = self.badges and any(b.role == OURS for b in bars) and any(b.role == BASE for b in bars)
        chip_w = 52 if chips else 0
        px0 = ix + gutter
        pw = max(iw - gutter - val_w - chip_w, 60)
        vmax = max(top) if top else 1
        ticks = fit_ticks(vmax, pw)                         # fewer ticks until the labels have room
        tmax = ticks[-1]
        sx = lambda v: px0 + pw * v / tmax

        body_y = y + self.HEAD_H
        body_h = self.body_h() - self.group_gap
        for t in ticks:                                     # dashed hairlines, solid zero line
            gx = sx(t)
            if t == 0:
                out.append(f'<line x1="{gx:.1f}" y1="{body_y - 4}" x2="{gx:.1f}" y2="{body_y + body_h + 4}" '
                           f'stroke="{RULE}" stroke-opacity="0.5"/>')
            else:
                out.append(f'<line x1="{gx:.1f}" y1="{body_y - 4}" x2="{gx:.1f}" y2="{body_y + body_h + 4}" '
                           f'stroke="{RULE}" stroke-opacity="0.28" stroke-dasharray="2 4"/>')
            out.append(txt(round(gx, 1), body_y + body_h + 20, fmt_tick(t, tmax), 10.5, anchor="middle"))
        if self.unit:
            out.append(txt(round(px0 + pw / 2, 1), body_y + body_h + 40, self.unit, 10.5, sans=True,
                           anchor="middle"))

        cy = body_y
        for it in self.items:
            if isinstance(it, Header):
                out.append(txt(ix, cy + 16, it.text, 11, bold=True, sans=True))
                cy += self.KICKER_H
                continue
            rail = 8 if any(b.lo is not None for b in it.bars) else 0
            gh = self._group_h(it) - self.group_gap
            base = self._base_of(it) if chips else None
            if it.label:
                lines = self._label_lines(it)
                first = cy + gh / 2 + 4 - (len(lines) - 1) * self.LINE_H / 2
                for li, line in enumerate(lines):
                    out.append(txt(px0 - 10, first + li * self.LINE_H, line, fs, anchor="end", bold=it.bold))
            by = cy
            for b in it.bars:
                col = COLORS[b.role]
                ty = by + self.bar_h / 2 + 4
                rx = min(RX, self.bar_h / 2)
                if b.name:
                    out.append(txt(px0 - 10, ty, b.name, fs, anchor="end", bold=True,
                                   fill=col if b.role == OURS else TEXT))
                if b.value is None and not (b.paired and b.inner is not None):
                    out.append(txt(px0 + 6, ty, "n/a", fs))
                else:
                    end = px0
                    if b.paired or b.style == "outline":
                        bw = max(pw * (b.value or 0) / tmax, 2)
                        out.append(f'<rect x="{px0 + 0.75:.2f}" y="{by + 0.75:.2f}" width="{max(bw - 1.5, 0.5):.1f}" '
                                   f'height="{self.bar_h - 1.5}" rx="{rx}" fill="{col}" fill-opacity="0.16" '
                                   f'stroke="{col}" stroke-width="1.5"/>')
                        end = px0 + bw
                        if b.paired and b.inner is not None:
                            iw2 = max(pw * b.inner / tmax, 2)
                            ih = max(self.bar_h - 6, 3)
                            out.append(f'<rect x="{px0:.1f}" y="{by + (self.bar_h - ih) / 2:.1f}" width="{iw2:.1f}" '
                                       f'height="{ih}" rx="{min(RX, ih / 2)}" fill="{col}"/>')
                            end = max(end, px0 + iw2)
                    else:
                        bw = max(pw * b.value / tmax, 2)
                        out.append(f'<rect x="{px0:.1f}" y="{by}" width="{bw:.1f}" height="{self.bar_h}" '
                                   f'rx="{rx}" fill="{col}"/>')
                        end = px0 + bw
                    if b.lo is not None and b.hi is not None:
                        ry = by + self.bar_h + 5
                        x0, x1 = sx(b.lo), sx(b.hi)
                        out.append(f'<path d="M{x0:.1f} {ry - 2.5}V{ry + 2.5}M{x0:.1f} {ry}H{x1:.1f}'
                                   f'M{x1:.1f} {ry - 2.5}V{ry + 2.5}" stroke="{col}" stroke-width="1.25" '
                                   f'stroke-linecap="round" fill="none"/>')
                        end = max(end, x1)
                    out.append(txt(round(end + 7, 1), ty, b.label(self.fmt, sep), fs,
                                   fill=col if b.role == OURS else TEXT, bold=not b.paired and b.style == "solid"))
                    if chips and b.role == OURS and base and b.value:
                        r = fmt_ratio(b.value / base)
                        cw = mono_w(r, 10.5) + 12
                        cxr = ix + iw
                        out.append(f'<rect x="{cxr - cw:.1f}" y="{by + self.bar_h / 2 - 8:.1f}" width="{cw:.1f}" '
                                   f'height="16" rx="8" fill="{COLORS[OURS]}" fill-opacity="0.14"/>')
                        out.append(txt(round(cxr - cw / 2, 1), by + self.bar_h / 2 + 3.8, r, 10.5,
                                       fill=COLORS[OURS], anchor="middle", bold=True))
                by += self.bar_h + self.bar_gap + (8 if rail else 0)
            cy += gh + self.group_gap
