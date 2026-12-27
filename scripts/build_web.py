"""Package the same sources for WordPress, static hosting and an offline demo."""
import argparse
import base64
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ("web/skai-calculator.js", "web/skai-calculator.css", "assets/skai-logo.svg")


def data_url(path, media):
    return f"data:{media};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def package(output, fonts):
    output.mkdir(parents=True, exist_ok=True)
    with ZipFile(output / "SKAI-WordPress.zip", "w", ZIP_DEFLATED) as wp:
        wp.write(ROOT / "wordpress/skai-calculators.php", "skai-calculators/skai-calculators.php")
        for path in ASSETS:
            wp.write(ROOT / path, f"skai-calculators/{path}")

    with ZipFile(output / "SKAI-web.zip", "w", ZIP_DEFLATED) as static:
        for path in (*ASSETS, "web/index.html", "web/README.md"):
            static.write(ROOT / path, path)

    html = (ROOT / "web/index.html").read_text(encoding="utf-8")
    if fonts:
        # Fonts supplied for the private demo are never bundled in either website package.
        for face in ("Regular", "DemiBold"):
            filename = f"TTFirsNeue-{face}.woff2"
            html = re.sub(r'https://[^"]+/' + re.escape(filename), data_url(fonts / filename, "font/woff2"), html)
    else:
        html = re.sub(r"@font-face\s*{[^}]*}", "", html)
    js, css, logo = (ROOT / name for name in ASSETS)
    source = js.read_text(encoding="utf-8")
    inline = (f'<script data-css="{data_url(css, "text/css;charset=utf-8")}" '
              f'data-logo="{data_url(logo, "image/svg+xml")}">{source}</script>')
    html = html.replace('  <script defer src="./skai-calculator.js"></script>', "")
    html = html.replace("</body>", inline + "\n</body>")
    (output / "SKAI-calculators.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fonts", type=Path, help="Local TT Firs Neue WOFF2 directory for the standalone HTML only")
    args = parser.parse_args()
    package(args.output, args.fonts)
