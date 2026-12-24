"""Low-level SVG helpers: escaping, text measurement, text elements and cards.

Plain SVG presentation attributes only (no `<style>`, no web fonts, no scripts), so every renderer
(browsers, GitHub, rsvg, resvg) draws the same picture.
"""
import re

from .theme import CHAR, PAD, RULE, SANS, SANS_CHAR, TEXT


_INVALID_XML = re.compile(
    "[^\u0009\u000A\u000D\u0020-\uD7FF\uE000-\uFFFD\U00010000-\U0010FFFF]")


def esc(s):
    """Escape text for XML, dropping characters that XML 1.0 cannot contain (control
    characters other than tab, LF and CR, and lone surrogates)."""
    s = _INVALID_XML.sub("", str(s))
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def mono_w(s, size):
    """Width of `s` in px in the monospace root font at `size`."""
    return len(str(s)) * CHAR * size


def sans_w(s, size, bold=False):
    """Conservative width of `s` in px in the sans font at `size`."""
    return len(str(s)) * (SANS_CHAR + (0.03 if bold else 0)) * size


def txt(x, y, s, size, fill=TEXT, anchor="start", bold=False, sans=False, caps=False, opacity=None,
        rotate=None):
    """One text element. Mono (root font) by default; sans=True for titles and captions;
    caps=True draws muted small uppercase labels with tracking; rotate=deg turns it around (x, y)."""
    a = [f'x="{x:.1f}"' if isinstance(x, float) else f'x="{x}"', f'y="{y:.1f}"', f'font-size="{size}"']
    if sans:
        a.append(f'font-family="{SANS}"')
    if bold:
        a.append('font-weight="700"')
    if caps:
        a.append('letter-spacing="0.8"')
        s = str(s).upper()
    if anchor != "start":
        a.append(f'text-anchor="{anchor}"')
    a.append(f'fill="{fill}"')
    if opacity is not None:
        a.append(f'fill-opacity="{opacity}"')
    if rotate is not None:
        a.append(f'transform="rotate({rotate:g} {x:.1f} {y:.1f})"')
    return f'<text {" ".join(a)}>{esc(s)}</text>'


def card(out, x, y, w, h):
    """Hairline card outline (transparent fill)."""
    out.append(f'<rect x="{x + 0.5}" y="{y + 0.5}" width="{w - 1}" height="{h - 1}" rx="12" fill="none" '
               f'stroke="{RULE}" stroke-opacity="0.32"/>')


def card_head(out, x, y, title, note, mono_title):
    """Card title (sans, or mono for identifiers) and the muted caps note under it."""
    if mono_title:
        out.append(txt(x + PAD, y + PAD + 11, title, 13, bold=True))
    else:
        out.append(txt(x + PAD, y + PAD + 11, title, 14, bold=True, sans=True))
    if note:
        out.append(txt(x + PAD, y + PAD + 30, note, 10.5, sans=True, caps=True))
