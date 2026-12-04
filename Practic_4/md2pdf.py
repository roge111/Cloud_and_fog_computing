#!/usr/bin/env python3
"""Конвертация README.md в PDF с помощью markdown + weasyprint."""

import sys
from pathlib import Path

import markdown
from weasyprint import HTML

CSS = """
@page {
    size: A4;
    margin: 2cm 1.8cm 2.2cm 1.8cm;
    @bottom-center {
        content: "Стр. " counter(page) " из " counter(pages);
        font-family: 'DejaVu Sans', sans-serif;
        font-size: 9pt;
        color: #888;
    }
}

body {
    font-family: 'DejaVu Sans', sans-serif;
    font-size: 10.5pt;
    line-height: 1.5;
    color: #1f2328;
}

h1 {
    font-size: 20pt;
    color: #0b3d6e;
    border-bottom: 3px solid #0b3d6e;
    padding-bottom: 6px;
    margin: 0 0 4px 0;
}

h2 {
    font-size: 15pt;
    color: #0b3d6e;
    border-bottom: 1.5px solid #c8d3e0;
    padding-bottom: 4px;
    margin-top: 26px;
}

h3 {
    font-size: 12.5pt;
    color: #14507f;
    margin-top: 20px;
}

p {
    margin: 8px 0;
    text-align: justify;
}

strong {
    color: #0b3d6e;
}

code {
    font-family: 'DejaVu Sans Mono', monospace;
    font-size: 9pt;
    background: #f2f4f7;
    border: 1px solid #d8dee6;
    border-radius: 3px;
    padding: 0 3px;
}

pre {
    font-family: 'DejaVu Sans Mono', monospace;
    font-size: 8.5pt;
    line-height: 1.35;
    background: #f6f8fa;
    border: 1px solid #d8dee6;
    border-left: 4px solid #0b6acb;
    border-radius: 4px;
    padding: 10px 12px;
    white-space: pre-wrap;
    word-wrap: break-word;
    page-break-inside: avoid;
}

pre code {
    background: none;
    border: none;
    padding: 0;
}

blockquote {
    margin: 10px 0;
    padding: 8px 14px;
    border-left: 4px solid #e2a400;
    background: #fff8e6;
    border-radius: 0 4px 4px 0;
}

blockquote p {
    margin: 0;
    font-style: italic;
    color: #5c4d00;
}

ul {
    margin: 8px 0;
    padding-left: 22px;
}

li {
    margin: 5px 0;
}

li p {
    margin: 3px 0;
}

hr {
    border: none;
    border-top: 1px solid #d0d7de;
    margin: 18px 0;
}
"""


def main() -> None:
    src = Path("README.md")
    dst = Path("README.pdf")

    text = src.read_text(encoding="utf-8")

    html_body = markdown.markdown(
        text,
        extensions=["fenced_code", "tables", "sane_lists", "nl2br"],
    )

    html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>{src.stem}</title>
<style>{CSS}</style>
</head>
<body>
{html_body}
</body>
</html>"""

    HTML(string=html, base_url=".").write_pdf(dst)

    print(f"OK: {src} -> {dst} ({dst.stat().st_size} байт)")


if __name__ == "__main__":
    sys.exit(main())