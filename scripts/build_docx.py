"""Render docs/PLAYBOOK.md into a formatted .docx file.

A small, purpose-built Markdown subset renderer (headings, paragraphs, bullet
and numbered lists, blockquotes, fenced code blocks, and pipe tables) — enough
to turn the playbook into a clean Word document without a heavyweight
dependency chain.

Usage:  python scripts/build_docx.py [--in docs/PLAYBOOK.md] [--out dist/IDOR_BAC_Master_Playbook.docx]
"""

from __future__ import annotations

import argparse
import os
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor


CODE_FONT = "Consolas"
CODE_SHADE = RGBColor(0x2B, 0x2B, 0x2B)


def _add_code_block(doc: Document, lines: list[str]) -> None:
    for line in lines:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Pt(12)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        run = p.add_run(line if line else " ")
        run.font.name = CODE_FONT
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)


_INLINE_RE = re.compile(r"(\*\*.+?\*\*|`.+?`)")


def _add_inline(paragraph, text: str) -> None:
    """Render a subset of inline markdown (**bold**, `code`) into runs."""
    for part in _INLINE_RE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            run.font.name = CODE_FONT
            run.font.size = Pt(9)
        else:
            paragraph.add_run(part)


def _parse_table(rows: list[str]) -> list[list[str]]:
    parsed = []
    for r in rows:
        cells = [c.strip() for c in r.strip().strip("|").split("|")]
        parsed.append(cells)
    return parsed


def _add_table(doc: Document, rows: list[str]) -> None:
    parsed = _parse_table(rows)
    if len(parsed) < 2:
        return
    header = parsed[0]
    body = parsed[2:]  # skip the |---|---| separator row
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Light Grid Accent 1"
    for i, cell_text in enumerate(header):
        cell = table.rows[0].cells[i]
        cell.text = ""
        _add_inline(cell.paragraphs[0], cell_text)
        for run in cell.paragraphs[0].runs:
            run.bold = True
    for row in body:
        cells = table.add_row().cells
        for i in range(len(header)):
            text = row[i] if i < len(row) else ""
            cells[i].text = ""
            _add_inline(cells[i].paragraphs[0], text)
    doc.add_paragraph()


def render(md_path: str, out_path: str) -> None:
    with open(md_path, "r", encoding="utf-8") as fh:
        lines = fh.read().split("\n")

    doc = Document()
    doc.core_properties.title = "IDOR / BAC Master Playbook"

    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]

        # Fenced code block
        if line.strip().startswith("```"):
            block: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1  # closing fence
            _add_code_block(doc, block)
            continue

        # Table (a line starting with | followed by a |---| separator)
        if line.strip().startswith("|") and i + 1 < n and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            table_rows = [line]
            i += 1
            while i < n and lines[i].strip().startswith("|"):
                table_rows.append(lines[i])
                i += 1
            _add_table(doc, table_rows)
            continue

        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Headings
        m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m:
            level = len(m.group(1))
            doc.add_heading(m.group(2), level=min(level, 4))
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            quote = stripped.lstrip(">").strip()
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Pt(18)
            run = p.add_run("")
            _add_inline(p, quote)
            for r in p.runs:
                r.italic = True
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^-{3,}$", stripped):
            i += 1
            continue

        # Numbered list
        m = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if m:
            p = doc.add_paragraph(style="List Number")
            _add_inline(p, m.group(2))
            i += 1
            continue

        # Bullet list (including checklist "- [ ]")
        m = re.match(r"^[-*]\s+(.*)$", stripped)
        if m:
            text = m.group(1)
            text = re.sub(r"^\[[ xX]\]\s*", "", text)
            p = doc.add_paragraph(style="List Bullet")
            _add_inline(p, text)
            i += 1
            continue

        # Plain paragraph
        p = doc.add_paragraph()
        _add_inline(p, stripped)
        i += 1

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    doc.save(out_path)
    print(f"Wrote {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render the playbook to .docx")
    parser.add_argument("--in", dest="src", default="docs/PLAYBOOK.md")
    parser.add_argument("--out", dest="out", default="dist/IDOR_BAC_Master_Playbook.docx")
    args = parser.parse_args()
    render(args.src, args.out)


if __name__ == "__main__":
    main()
