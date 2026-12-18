"""Matrix panel: results that vary along two axes (e.g. collector algorithm x build mode)."""
from .fmt import finite, fmt_value
from .svg import card, card_head, mono_w, txt
from .theme import COLORS, OURS, PAD, RULE, TEXT


class MatrixPanel:
    """A compact card for results that vary along two axes (e.g. algorithm x build mode).

    rows / cols: labels. cells[row][col]: None (no such configuration), (value,) or (value, inner) for a
    pair drawn like Bar(paired=True). Every cell holds its value in text and a small data bar under it;
    all bars share one scale (the full cell width is the panel maximum). `best` marks the lowest
    value in accent bold ('min'), or nothing (None).
    """

    def __init__(self, title, note, rows, cols, cells, unit="", fmt=fmt_value, best="min", title_mono=True,
                 row_h=30):
        cells = [[None if c is None else tuple(finite(v) for v in c) for c in row] for row in cells]
        self.title, self.note, self.rows, self.cols, self.cells = title, note, rows, cols, cells
        self.unit, self.fmt, self.best, self.title_mono, self.row_h = unit, fmt, best, title_mono, row_h

    HEAD_H = PAD + 46
    COLS_H = 22

    def height(self):
        return self.HEAD_H + self.COLS_H + len(self.rows) * self.row_h + 36

    def draw(self, out, x, y, w, h=None):
        fs = 11
        card(out, x, y, w, h or self.height())
        card_head(out, x, y, self.title, self.note, self.title_mono)
        ix, iw = x + PAD, w - 2 * PAD
        gutter = max([mono_w(r, fs) for r in self.rows] or [0]) + 10
        cw = (iw - gutter) / max(len(self.cols), 1)
        paired = any(c is not None and len(c) > 1 for r in self.cells for c in r)
        sep = "/" if paired else ""
        vals = [v for r in self.cells for c in r if c for v in c if v is not None]
        vmax = max(vals) if vals else 1
        vmax = vmax or 1
        flat = [c[0] for r in self.cells for c in r if c and c[0] is not None]
        low = min(flat) if flat else None
        best = low if (self.best == "min" and low and flat.count(low) == 1) else None
        top = y + self.HEAD_H
        for ci, cl in enumerate(self.cols):
            out.append(txt(round(ix + gutter + ci * cw + 4, 1), top + 8, cl, 10.5, sans=True))
        out.append(f'<line x1="{ix}" y1="{top + 16}" x2="{ix + iw}" y2="{top + 16}" stroke="{RULE}" '
                   f'stroke-opacity="0.3"/>')
        for ri, rl in enumerate(self.rows):
            ry = top + self.COLS_H + ri * self.row_h
            out.append(txt(ix, ry + 13, rl, fs, bold=False))
            for ci in range(len(self.cols)):
                c = self.cells[ri][ci]
                cx = ix + gutter + ci * cw + 4
                if c is None:
                    out.append(txt(cx, ry + 13, "\u2013", fs, opacity=0.6))
                    continue
                if all(v is None for v in c):
                    out.append(txt(cx, ry + 13, "n/a", fs))
                    continue
                col = COLORS[OURS]
                label = (f"{self.fmt(c[0])}{sep}{self.fmt(c[1])}" if len(c) > 1 else self.fmt(c[0]))
                is_best = best is not None and c[0] == best
                out.append(txt(cx, ry + 13, label, 10.5 if paired else fs, fill=col if is_best else TEXT,
                               bold=is_best))
                bw = cw - 12
                if len(c) > 1:
                    w1 = max(bw * (c[0] or 0) / vmax, 2)
                    out.append(f'<rect x="{cx + 0.75:.2f}" y="{ry + 18.75:.2f}" width="{max(w1 - 1.5, 0.5):.1f}" '
                               f'height="7.5" rx="3.75" fill="{col}" fill-opacity="0.16" stroke="{col}" '
                               f'stroke-width="1.5"/>')
                    if c[1] is not None:
                        w2 = max(bw * c[1] / vmax, 2)
                        out.append(f'<rect x="{cx:.1f}" y="{ry + 20}" width="{w2:.1f}" height="4" rx="2" '
                                   f'fill="{col}"/>')
                elif c[0] is not None:
                    out.append(f'<rect x="{cx:.1f}" y="{ry + 19}" width="{max(bw * c[0] / vmax, 2):.1f}" height="6" '
                               f'rx="3" fill="{col}"/>')
        fy = top + self.COLS_H + len(self.rows) * self.row_h + 14
        out.append(txt(ix, fy, f"Full bar = {self.fmt(vmax)} {self.unit}", 10.5, sans=True))
