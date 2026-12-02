"""Theme tokens: the Pyrlyn palette, type and spacing used by every chart.

Brand: the Pyrlyn palette (pyrlyn/brand: accent blue `#4C8DFF` on dark / `#2F6BDB` on light) and the
brand type: IBM Plex Mono for every number and identifier (falling back to JetBrains Mono and the
system monospace), a system sans (Inter, then the OS UI font) for titles and captions.

One transparent graphic reads on both GitHub themes: mid-tone colours only (the accent has 3.9:1
contrast on white and 4.9:1 on #0d1117, the baseline gray 3.1:1 and 6.2:1, the text gray 4.3:1 and
4.4:1) and hairline cards whose outline is a low-alpha gray.
"""

OURS = "ours"        # the project being measured: brand accent
BASE = "base"        # the baseline it is compared with: neutral gray
KEY = "key"          # legend keys that explain an encoding (not a series): text gray
COLORS = {
    OURS: "#3B7DF0",   # between brand --accent-light #2F6BDB and --accent #4C8DFF
    BASE: "#8B949E",   # GitHub-neutral gray, 3.1:1 on white, 6.2:1 on #0d1117
    KEY: "#727B87",
}
TEXT = "#727B87"       # 4.3:1 on #ffffff, 4.4:1 on #0d1117
RULE = "#8B949E"       # hairlines and card outlines, always drawn at low opacity
MONO = ("'IBM Plex Mono', 'JetBrains Mono', ui-monospace, 'SF Mono', SFMono-Regular, Menlo, "
        "Consolas, 'DejaVu Sans Mono', 'Liberation Mono', monospace")
SANS = ("Inter, ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', "
        "Arial, sans-serif")
CHAR = 0.6             # monospace advance, in em
SANS_CHAR = 0.58       # conservative average sans advance, in em (used only to size legend chips)

MARGIN = 32            # around the whole chart
PAD = 20               # inside a card
CARD_GAP = 20          # between cards
RX = 3.5               # bar end radius


def tokens():
    """All theme tokens as a plain dict (for docs, tests and non-SVG consumers)."""
    return {
        "colors": {"ours": COLORS[OURS], "base": COLORS[BASE], "key": COLORS[KEY], "text": TEXT,
                   "rule": RULE},
        "fonts": {"mono": MONO, "sans": SANS},
        "metrics": {"mono_advance_em": CHAR, "sans_advance_em": SANS_CHAR},
        "spacing": {"margin": MARGIN, "card_pad": PAD, "card_gap": CARD_GAP, "bar_radius": RX},
    }
