#!/usr/bin/env python3
"""Turn the guide's figure fences and <details> drill-downs into HTML the study site can show.

study renders Markdown with HTML escaped, so a lesson cannot carry a diagram or a collapsible
block by itself. The notes stay the source: a ```figure fence names a file in notes/figures/,
and a <details> block is a command drill-down. This rewrites those two patterns in the built
pages and adds the stylesheet they need. Standard library only.
"""

from __future__ import annotations

import html
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIGURES = ROOT / "notes" / "figures"
CSS_NAME = "lpic-1-guide.css"

DETAILS_OPEN = re.compile(
    r"<p>&lt;details&gt;\s*&lt;summary&gt;(.*?)&lt;/summary&gt;</p>",
    re.S,
)
DETAILS_CLOSE = re.compile(r"<p>&lt;/details&gt;</p>")
FIGURE = re.compile(
    r'<pre tabindex="0" data-language="figure"><code>(.*?)</code></pre>',
    re.S,
)
STYLESHEET = re.compile(r'(<link rel="stylesheet" href="([^"]*?)assets/study\.css[^"]*"/>)')


def figure_html(block: str) -> str:
    text = html.unescape(block).strip()
    name, _, caption = text.partition("\n")
    name = name.strip()
    path = FIGURES / f"{name}.html"
    if not path.is_file():
        raise SystemExit(f"enhance: no figure notes/figures/{name}.html")
    body = path.read_text().strip()
    caption = caption.strip()
    if caption and "<figcaption>" not in body:
        body = body.replace("</figure>", f"<figcaption>{html.escape(caption)}</figcaption>\n</figure>")
    return body


def enhance_page(text: str, page: pathlib.Path, site: pathlib.Path) -> str:
    text = DETAILS_OPEN.sub(r'<details class="help"><summary>\1</summary>', text)
    text = DETAILS_CLOSE.sub("</details>", text)
    text = FIGURE.sub(lambda match: figure_html(match.group(1)), text)
    if CSS_NAME not in text and (FIGURES / "guide.css").is_file():
        href = pathlib.Path(page).relative_to(site).parent
        prefix = "" if href == pathlib.Path(".") else "../" * len(href.parts)
        text = STYLESHEET.sub(
            rf'\1<link rel="stylesheet" href="{prefix}assets/{CSS_NAME}"/>',
            text,
            count=1,
        )
    return text


def enhance(site: pathlib.Path) -> None:
    css = FIGURES / "guide.css"
    if css.is_file():
        assets = site / "assets"
        assets.mkdir(exist_ok=True)
        shutil.copyfile(css, assets / CSS_NAME)
    for page in site.rglob("*.html"):
        original = page.read_text()
        updated = enhance_page(original, page, site)
        if updated != original:
            page.write_text(updated)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: tools/enhance.py <site directory>")
    enhance(pathlib.Path(sys.argv[1]).resolve())
