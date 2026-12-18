"""SVG -> PNG export through whatever renderer is installed (no Python dependencies)."""
import os
import shutil
import subprocess
import sys
import tempfile

_CHROME_CANDIDATES = (
    os.environ.get("CHROME", ""),
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome",
)


def _find_chrome():
    for c in _CHROME_CANDIDATES:
        if c and (os.path.isfile(c) or shutil.which(c)):
            return c
    return None


def png_converter():
    """Name of the first available SVG -> PNG converter, or None."""
    if _find_chrome():
        return "chrome"
    for tool in ("rsvg-convert", "resvg"):
        if shutil.which(tool):
            return tool
    try:
        import cairosvg  # noqa: F401
        return "cairosvg"
    except ImportError:
        return None


def save_png(svg_path, png_path, scale=2):
    """Render an SVG to a transparent PNG at `scale`x. Returns the converter used, or None if there
    is none (the SVG is still the primary output; install Chrome/Chromium or librsvg for the PNG)."""
    import re
    src = open(svg_path, encoding="utf-8").read()
    m = re.search(r'width="(\d+)" height="(\d+)"', src)
    w, h = int(m.group(1)), int(m.group(2))
    conv = png_converter()
    if conv == "chrome":
        with tempfile.TemporaryDirectory() as td:
            html = os.path.join(td, "chart.html")
            with open(html, "w", encoding="utf-8") as f:
                f.write('<!doctype html><meta charset="utf-8"><style>html,body{margin:0;background:transparent}'
                        'svg{display:block}</style>' + src.split("?>")[-1])
            subprocess.run([_find_chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--no-sandbox", "--force-device-scale-factor=%d" % scale,
                            "--default-background-color=00000000", "--window-size=%d,%d" % (w, h),
                            "--screenshot=" + os.path.abspath(png_path), "file://" + html],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif conv == "rsvg-convert":
        subprocess.run(["rsvg-convert", "-z", str(scale), "-o", png_path, svg_path], check=True)
    elif conv == "resvg":
        subprocess.run(["resvg", "-z", str(scale), svg_path, png_path], check=True)
    elif conv == "cairosvg":
        import cairosvg
        cairosvg.svg2png(url=svg_path, write_to=png_path, scale=scale)
    else:
        print(f"warning: no SVG->PNG converter found (Chrome, Chromium, rsvg-convert, resvg, cairosvg); "
              f"skipped {png_path}", file=sys.stderr)
    if conv and not os.path.isfile(png_path):
        # e.g. Chrome exits 0 without writing when the output directory does not exist.
        print(f"error: {conv} did not write {png_path}", file=sys.stderr)
        return None
    return conv
