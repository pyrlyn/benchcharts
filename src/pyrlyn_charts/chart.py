"""The chart: kicker, title, subtitle, legend chips, a grid of cards and footnotes."""
import math

from .svg import esc, sans_w, txt
from .theme import CARD_GAP, COLORS, KEY, MARGIN, MONO, OURS, RULE


def legend_chip(o, x, y, name, role, style="solid"):
    """One legend chip at (x, y) (its top-left corner); returns the chip width.

    style 'solid': a dot in the role colour (a series). style 'outline': a pale outlined swatch.
    role KEY: a short bar in the text gray (explains an encoding, not a series)."""
    col = COLORS[role]
    cw = 34 + sans_w(name, 12)
    o.append(f'<rect x="{x + 0.5}" y="{y + 0.5}" width="{cw:.1f}" height="26" rx="13" fill="none" '
             f'stroke="{RULE}" stroke-opacity="0.4"/>')
    if style == "outline":
        o.append(f'<rect x="{x + 12.75}" y="{y + 8.75}" width="10.5" height="8.5" rx="2.5" fill="{col}" '
                 f'fill-opacity="0.16" stroke="{col}" stroke-width="1.5"/>')
    elif role == KEY:
        o.append(f'<rect x="{x + 12}" y="{y + 11}" width="12" height="4" rx="2" fill="{col}"/>')
    else:
        o.append(f'<circle cx="{x + 18}" cy="{y + 13}" r="4.5" fill="{col}"/>')
    o.append(txt(x + 30, y + 17.2, name, 12, sans=True))
    return cw


class Chart:
    """Kicker, title, subtitle, one chip row, a grid of cards (`columns` per row), optional footnotes.
    Transparent background.

    legend: items (name, role) or (name, role, style); None leaves a small gap between chip groups.
    Panels are any objects with height() and draw(out, x, y, w, h); an optional fit(w) is called
    first with the card width (used for label wrapping)."""

    def __init__(self, title, subtitle, legend=(), footnote=None, width=960, columns=2, aria=None, kicker=None):
        self.title, self.subtitle, self.legend, self.footnote = title, subtitle, list(legend), footnote
        self.width, self.columns, self.aria, self.kicker = width, columns, aria or title, kicker
        self.panels = []

    def add(self, panel):
        self.panels.append(panel)
        return self

    def _legend(self, o, x, y):
        """One row of chips: [dot label] ... | [key glyph label]. y is the chip top."""
        for item in self.legend:
            if item is None:
                x += 6
                continue
            name, role = item[0], item[1]
            style = item[2] if len(item) > 2 else "solid"
            x += legend_chip(o, x, y, name, role, style) + 8
        return x

    def _subtitle_lines(self, inner):
        """The subtitle, wrapped at spaces only when it is wider than the chart."""
        s = self.subtitle or ""
        if sans_w(s, 13) <= inner:
            return [s]
        lines, cur = [], ""
        for word in s.split(" "):
            cand = f"{cur} {word}" if cur else word
            if cur and sans_w(cand, 13) > inner:
                lines.append(cur)
                cur = word
            else:
                cur = cand
        return lines + [cur]

    def svg(self):
        W = self.width
        inner = W - 2 * MARGIN
        cw = (inner - CARD_GAP * (self.columns - 1)) / self.columns
        o = []
        y = MARGIN
        if self.kicker:
            o.append(txt(MARGIN, y + 8, self.kicker, 10.5, fill=COLORS[OURS], sans=True, caps=True, bold=True))
        o.append(txt(MARGIN, y + 38, self.title, 24, sans=True, bold=True))
        sub = self._subtitle_lines(inner)
        for i, line in enumerate(sub):
            o.append(txt(MARGIN, y + 62 + 18 * i, line, 13, sans=True))
        y += 82 + 18 * (len(sub) - 1)
        if self.legend:
            self._legend(o, MARGIN, y)
            y += 26
        y += 26
        for p in self.panels:
            if hasattr(p, "fit"):
                p.fit(cw)
        rows = [self.panels[i:i + self.columns] for i in range(0, len(self.panels), self.columns)]
        for row in rows:
            h = max(p.height() for p in row)
            for ci, p in enumerate(row):
                p.draw(o, MARGIN + ci * (cw + CARD_GAP), y, cw, h)
            y += h + CARD_GAP
        if self.footnote:
            y += 2
            for line in ([self.footnote] if isinstance(self.footnote, str) else self.footnote):
                o.append(txt(MARGIN, y + 10, line, 12, sans=True))
                y += 19
        H = int(math.ceil(y - CARD_GAP + MARGIN if not self.footnote else y + MARGIN - 6))
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
                f'role="img" aria-label="{esc(self.aria)}" font-family="{MONO}">\n'
                f'<title>{esc(self.title)}</title>\n')
        return head + "\n".join(o) + "\n</svg>\n"

    def save(self, path):
        """Write the SVG (UTF-8, LF line endings). Deterministic: same data, same bytes."""
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(self.svg())
        return path
