"""Build a standalone preview from the PruvaKalkan web directory."""

from base64 import b64encode
from pathlib import Path
import argparse
import re
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"

CSS = ("style.css", "compass.css")
JS = ("compass.js", "type.js", "report.js", "sonar.js", "voyage.js", "app.js")
SVG = ("map.svg", "ship.svg", "ship-night.svg", "coast.svg", "coast-night.svg")


def build(output: Path):
    required = ("index.html", *CSS, *JS, *SVG)
    missing = [name for name in required if not (WEB / name).is_file()
               or not (WEB / name).stat().st_size]
    if missing:
        raise SystemExit("Missing or empty assets: " + ", ".join(missing))
    html = (WEB / "index.html").read_text(encoding="utf-8-sig")
    for name in CSS:
        css = (WEB / name).read_text(encoding="utf-8-sig")
        pattern = rf"""<link\b[^>]*\bhref=["'](?:\./|/)?{re.escape(name)}(?:\?[^"']*)?["'][^>]*>"""
        html, count = re.subn(pattern, lambda m: f"<style>\n{css}\n</style>", html, flags=re.I)
        if count != 1 or "</style" in css.lower():
            raise SystemExit(f"Unexpected stylesheet markup: {name}")

    # Inline classic scripts ignore defer. Run them in source order after the DOM.
    scripts = []
    def inline_script(match):
        name = match.group(1)
        if name not in JS:
            raise SystemExit(f"Unexpected script: {name}")
        js = (WEB / name).read_text(encoding="utf-8-sig")
        js = re.sub(r"</script", lambda m: r"<\/script", js, flags=re.I)
        scripts.append((name, f"<script>\n{js}\n</script>"))
        return ""

    html = re.sub(r"""<script\b[^>]*\bsrc=["'](?:\./|/)?([^"'?]+)(?:\?[^"']*)?["'][^>]*>\s*</script>""",
                  inline_script, html, flags=re.I)
    if sorted(name for name, _ in scripts) != sorted(JS) or html.count("</body>") != 1:
        raise SystemExit("Unexpected script references or body markup")
    html = html.replace("</body>", "\n".join(content for _, content in scripts) + "\n</body>")
    for name in SVG:
        raw = (WEB / name).read_bytes()
        if ElementTree.fromstring(raw).tag.split("}")[-1] != "svg":
            raise SystemExit(f"Not an SVG: {name}")
        uri = "data:image/svg+xml;base64," + b64encode(raw).decode("ascii")
        pattern = rf"""(?<![\w./-])(?:\./|/)?{re.escape(name)}(?:\?[^"'\s)`]+)?(?=["'\s)`#])"""
        html, count = re.subn(pattern, lambda m: uri, html)
        if not count or name in html:
            raise SystemExit(f"Unresolved image reference: {name}")
    if re.search(r"""<(?:script|img|link)\b[^>]*\b(?:src|href)=["'](?!data:|#)""", html, re.I):
        raise SystemExit("External resource remains in HTML")
    # The standalone build never calls providers, even if served over HTTP.
    html = html.replace("<head>", '<head>\n<meta name="standalone" content="offline">', 1)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        stream.write(html)
    print(f"Created {output.name} ({output.stat().st_size:,} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
