#!/usr/bin/env python3
"""
Export Markdown submission documents to clean native Microsoft Word (.docx)
using only Python's standard library (zipfile, xml, re).

Outputs:
  - ai_usage/TV3_NguyenXuanBac/AI_USAGE_NXB.md -> AI_USAGE_NXB.docx
  - AI_USAGE.md                                -> AI_USAGE.docx
  - CONTRIBUTIONS.md                           -> CONTRIBUTIONS.docx

Handles:
  - Nested **bold (*italic*)** and inline `code` / [links](url)
  - HTML <br> / <br/> line breaks inside Markdown table cells (emits <w:br/>)
  - Blockquotes, fenced code blocks, proportional fixed-layout tables
  - Running header and 'Trang X / Y' footer
  - Strict XML validation and zero-raw-markup post-check
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from xml.sax.saxutils import escape


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTRAIT_PRINTABLE_W = 9638   # A4 (11906) - 2 x 1134 (~2cm margins)
LANDSCAPE_PRINTABLE_W = 15138  # A4 (16838) - 2 x 850 (~1.5cm margins)

INLINE_RE = re.compile(
    r"(\*\*(?:(?!\*\*).)+\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\)|(?<!\*)\*[^*\n]+\*(?!\*))"
)
BR_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)


def validate_xml(xml_str: str, label: str) -> bytes:
    try:
        ET.fromstring(xml_str.encode("utf-8"))
    except ET.ParseError as exc:
        raise RuntimeError(f"Invalid XML in {label}: {exc}") from exc
    return xml_str.encode("utf-8")


def make_run(
    text: str,
    *,
    bold: bool = False,
    italic: bool = False,
    code: bool = False,
    color: str | None = None,
    size_half_pt: int | None = None,
) -> str:
    if text == "":
        return ""
    rpr: list[str] = []
    if code:
        rpr.append('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>')
    if bold:
        rpr.append("<w:b/>")
    if italic:
        rpr.append("<w:i/>")
    if color:
        rpr.append(f'<w:color w:val="{color}"/>')
    elif code:
        rpr.append('<w:color w:val="0F172A"/>')
    if size_half_pt is not None:
        rpr.append(f'<w:sz w:val="{size_half_pt}"/><w:szCs w:val="{size_half_pt}"/>')
    elif code:
        rpr.append('<w:sz w:val="18"/><w:szCs w:val="18"/>')
    if code:
        rpr.append('<w:shd w:val="clear" w:color="auto" w:fill="F1F5F9"/>')
    rpr_xml = f"<w:rPr>{''.join(rpr)}</w:rPr>" if rpr else ""
    return f'<w:r>{rpr_xml}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def format_inline_runs(
    text: str,
    *,
    base_size: int | None = None,
    base_bold: bool = False,
    base_italic: bool = False,
    base_color: str | None = None,
) -> str:
    # Handle <br> tags by splitting into runs separated by <w:r><w:br/></w:r>
    if BR_RE.search(text):
        segments = BR_RE.split(text)
        rendered = [
            format_inline_runs(
                seg.strip(),
                base_size=base_size,
                base_bold=base_bold,
                base_italic=base_italic,
                base_color=base_color,
            )
            for seg in segments
        ]
        return "<w:r><w:br/></w:r>".join(rendered)

    parts = INLINE_RE.split(text)
    runs: list[str] = []
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            runs.append(
                format_inline_runs(
                    part[2:-2],
                    base_size=base_size,
                    base_bold=True,
                    base_italic=base_italic,
                    base_color=base_color,
                )
            )
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            code_sz = max(13, base_size - 2) if base_size else None
            runs.append(
                make_run(
                    part[1:-1],
                    bold=base_bold,
                    italic=base_italic,
                    code=True,
                    color=base_color,
                    size_half_pt=code_sz,
                )
            )
        elif part.startswith("[") and "](" in part and part.endswith(")"):
            m = re.match(r"^\[([^\]]+)\]\(([^)]+)\)$", part)
            if m:
                runs.append(
                    make_run(
                        m.group(1),
                        bold=base_bold,
                        italic=base_italic,
                        color="1D4ED8",
                        size_half_pt=base_size,
                    )
                )
            else:
                runs.append(
                    make_run(
                        part,
                        bold=base_bold,
                        italic=base_italic,
                        color=base_color,
                        size_half_pt=base_size,
                    )
                )
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            runs.append(
                format_inline_runs(
                    part[1:-1],
                    base_size=base_size,
                    base_bold=base_bold,
                    base_italic=True,
                    base_color=base_color,
                )
            )
        else:
            runs.append(
                make_run(
                    part,
                    bold=base_bold,
                    italic=base_italic,
                    color=base_color,
                    size_half_pt=base_size,
                )
            )
    return "".join(runs) if runs else '<w:r><w:t xml:space="preserve"></w:t></w:r>'


DOCX_STYLES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Segoe UI" w:hAnsi="Segoe UI" w:cs="Segoe UI"/>
        <w:color w:val="1E293B"/>
        <w:sz w:val="20"/>
        <w:szCs w:val="20"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr>
        <w:spacing w:after="90" w:line="258" w:lineRule="auto"/>
      </w:pPr>
    </w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr>
      <w:keepNext/>
      <w:pBdr><w:bottom w:val="single" w:sz="12" w:space="4" w:color="1E3A8A"/></w:pBdr>
      <w:spacing w:before="220" w:after="120"/>
    </w:pPr>
    <w:rPr><w:b/><w:color w:val="0F172A"/><w:sz w:val="29"/><w:szCs w:val="29"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr>
      <w:keepNext/>
      <w:spacing w:before="110" w:after="55"/>
    </w:pPr>
    <w:rPr><w:b/><w:color w:val="1E3A8A"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading3">
    <w:name w:val="heading 3"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr>
      <w:keepNext/>
      <w:spacing w:before="150" w:after="65"/>
    </w:pPr>
    <w:rPr><w:b/><w:color w:val="1D4ED8"/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading4">
    <w:name w:val="heading 4"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr>
      <w:keepNext/>
      <w:spacing w:before="120" w:after="50"/>
    </w:pPr>
    <w:rPr><w:b/><w:color w:val="0F172A"/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>
  </w:style>
</w:styles>
"""


def make_header_xml(header_text: str) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:hdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:p>
    <w:pPr>
      <w:pBdr><w:bottom w:val="single" w:sz="4" w:space="4" w:color="CBD5E1"/></w:pBdr>
      <w:spacing w:after="0"/>
      <w:jc w:val="right"/>
    </w:pPr>
    <w:r>
      <w:rPr><w:i/><w:color w:val="64748B"/><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr>
      <w:t xml:space="preserve">{escape(header_text)}</w:t>
    </w:r>
  </w:p>
</w:hdr>
"""


def make_footer_xml(footer_left: str, printable_w: int = PORTRAIT_PRINTABLE_W) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:p>
    <w:pPr>
      <w:pBdr><w:top w:val="single" w:sz="4" w:space="4" w:color="CBD5E1"/></w:pBdr>
      <w:tabs><w:tab w:val="right" w:pos="{printable_w}"/></w:tabs>
      <w:spacing w:after="0"/>
    </w:pPr>
    <w:r>
      <w:rPr><w:color w:val="64748B"/><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr>
      <w:t xml:space="preserve">{escape(footer_left)}</w:t>
    </w:r>
    <w:r><w:tab/></w:r>
    <w:r>
      <w:rPr><w:color w:val="64748B"/><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr>
      <w:t xml:space="preserve">Trang </w:t>
    </w:r>
    <w:fldSimple w:instr=" PAGE "><w:r><w:rPr><w:color w:val="64748B"/><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr><w:t>1</w:t></w:r></w:fldSimple>
    <w:r>
      <w:rPr><w:color w:val="64748B"/><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr>
      <w:t xml:space="preserve"> / </w:t>
    </w:r>
    <w:fldSimple w:instr=" NUMPAGES "><w:r><w:rPr><w:color w:val="64748B"/><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr><w:t>1</w:t></w:r></w:fldSimple>
  </w:p>
</w:ftr>
"""


def compute_col_widths(table_rows: list[list[str]], total_w: int = PORTRAIT_PRINTABLE_W) -> list[int]:
    ncols = max(len(r) for r in table_rows)
    weights: list[float] = []
    for c in range(ncols):
        max_len = 0.0
        for r_idx, row in enumerate(table_rows):
            if c >= len(row):
                continue
            has_code = "`" in row[c]
            plain = BR_RE.sub("\n", row[c])
            plain = re.sub(r"\*\*|`", "", plain)
            plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", plain)
            if r_idx == 0:
                longest_word = max((len(w) for w in plain.split()), default=0)
                eff = max(longest_word + 1.5, min(len(plain), 16.0))
            else:
                eff = max((len(line) for line in plain.splitlines()), default=0)
                if has_code and eff <= 14:
                    eff *= 1.35
            max_len = max(max_len, eff)
        weights.append(max(6.0, min(34.0, max_len)))
    s = sum(weights)
    widths = [int(total_w * w / s) for w in weights]
    widths[-1] += total_w - sum(widths)
    return widths


def make_docx_table(table_rows: list[list[str]], alignments: list[str], printable_w: int = PORTRAIT_PRINTABLE_W) -> str:
    if not table_rows:
        return ""
    ncols = max(len(r) for r in table_rows)
    is_matrix = table_rows[0][0].strip() == "Hạng mục" and ncols == 5

    if is_matrix:
        w0 = int(printable_w * 0.13)
        w_each = int((printable_w - w0) / 4)
        col_widths = [w0, w_each, w_each, w_each, printable_w - w0 - 3 * w_each]
        font_sz, pad_lr, pad_tb = 15, 60, 38
        cell_line = "205"
        v_align = "top"
    else:
        col_widths = compute_col_widths(table_rows, printable_w)
        if ncols >= 9:
            font_sz, pad_lr, pad_tb = 14, 34, 42
        elif ncols >= 6:
            font_sz, pad_lr, pad_tb = 15, 38, 42
        else:
            font_sz, pad_lr, pad_tb = 17, 68, 48
        cell_line = "220"
        v_align = "center"
    grid_cols = "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths)

    trs: list[str] = []
    for r_idx, row in enumerate(table_rows):
        padded = row + [""] * (ncols - len(row))
        is_hdr = r_idx == 0
        trpr = "<w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if is_hdr else "") + "</w:trPr>"
        tcs: list[str] = []
        for c_idx, cell in enumerate(padded):
            cw = col_widths[c_idx]
            al = alignments[c_idx] if c_idx < len(alignments) else "left"
            jc_val = {"center": "center", "right": "right"}.get(al, "left")
            if is_hdr:
                shd = '<w:shd w:val="clear" w:color="auto" w:fill="1E3A8A"/>'
                hdr_txt = re.sub(r"\*\*|`", "", cell)
                run_xml = make_run(hdr_txt, bold=True, color="FFFFFF", size_half_pt=font_sz)
            elif is_matrix and c_idx == 0:
                shd = '<w:shd w:val="clear" w:color="auto" w:fill="EEF2FF"/>'
                run_xml = format_inline_runs(cell, base_size=font_sz, base_color="1E3A8A")
            else:
                shd = '<w:shd w:val="clear" w:color="auto" w:fill="F8FAFC"/>' if r_idx % 2 == 0 else ""
                run_xml = format_inline_runs(cell, base_size=font_sz)
            tcs.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{cw}" w:type="dxa"/>{shd}'
                f'<w:tcMar><w:top w:w="{pad_tb}" w:type="dxa"/><w:bottom w:w="{pad_tb}" w:type="dxa"/>'
                f'<w:left w:w="{pad_lr}" w:type="dxa"/><w:right w:w="{pad_lr}" w:type="dxa"/></w:tcMar>'
                f'<w:vAlign w:val="{v_align}"/></w:tcPr>'
                f'<w:p><w:pPr><w:spacing w:after="0" w:line="{cell_line}" w:lineRule="auto"/><w:jc w:val="{jc_val}"/></w:pPr>{run_xml}</w:p></w:tc>'
            )
        trs.append(f"<w:tr>{trpr}{''.join(tcs)}</w:tr>")

    return f"""
    <w:tbl>
      <w:tblPr>
        <w:tblW w:w="{printable_w}" w:type="dxa"/>
        <w:tblBorders>
          <w:top w:val="single" w:sz="6" w:space="0" w:color="94A3B8"/>
          <w:left w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>
          <w:bottom w:val="single" w:sz="6" w:space="0" w:color="94A3B8"/>
          <w:right w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>
          <w:insideH w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>
          <w:insideV w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>
        </w:tblBorders>
        <w:tblLayout w:type="fixed"/>
      </w:tblPr>
      <w:tblGrid>{grid_cols}</w:tblGrid>
      {"".join(trs)}
    </w:tbl>
    <w:p><w:pPr><w:spacing w:before="0" w:after="20" w:line="120" w:lineRule="exact"/></w:pPr></w:p>
    """


def export_markdown_to_docx(
    md_path: str,
    docx_path: str,
    *,
    header_text: str,
    footer_left: str,
    landscape: bool = False,
    include_header_footer: bool = True,
) -> None:
    printable_w = LANDSCAPE_PRINTABLE_W if landscape else PORTRAIT_PRINTABLE_W
    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()

    body_parts: list[str] = []
    in_code = False
    code_lines: list[str] = []
    table_buf: list[list[str]] = []
    table_align: list[str] = []

    def flush_table() -> None:
        nonlocal table_buf, table_align
        if table_buf:
            body_parts.append(make_docx_table(table_buf, table_align, printable_w))
            table_buf = []
            table_align = []

    for raw in lines:
        s = raw.rstrip()

        if s.strip() == "<!-- PAGEBREAK -->":
            flush_table()
            body_parts.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
            continue

        if s.strip().startswith("```"):
            flush_table()
            if not in_code:
                in_code = True
                code_lines = []
            else:
                in_code = False
                for i_cl, cl in enumerate(code_lines):
                    sp_before = ' w:before="50"' if i_cl == 0 else ""
                    sp_after = "70" if i_cl == len(code_lines) - 1 else "0"
                    body_parts.append(
                        f'<w:p><w:pPr><w:pBdr><w:left w:val="single" w:sz="12" w:space="6" w:color="94A3B8"/></w:pBdr>'
                        f'<w:shd w:val="clear" w:color="auto" w:fill="F1F5F9"/>'
                        f'<w:spacing{sp_before} w:after="{sp_after}" w:line="210" w:lineRule="auto"/>'
                        f'<w:ind w:left="140" w:right="80"/></w:pPr>'
                        f'<w:r><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>'
                        f'<w:color w:val="0F172A"/><w:sz w:val="15"/><w:szCs w:val="15"/></w:rPr>'
                        f'<w:t xml:space="preserve">{escape(cl)}</w:t></w:r></w:p>'
                    )
            continue

        if in_code:
            code_lines.append(s)
            continue

        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(re.match(r"^:?-{2,}:?$", c) for c in cells if c):
                table_align = []
                for c in cells:
                    if c.startswith(":") and c.endswith(":"):
                        table_align.append("center")
                    elif c.endswith(":"):
                        table_align.append("right")
                    else:
                        table_align.append("left")
                continue
            table_buf.append(cells)
            continue
        else:
            flush_table()

        if not s or s.strip() == "---":
            continue

        if s.startswith("> "):
            q_text = s[2:].strip()
            if q_text.startswith("```") or q_text.startswith("`git ") or q_text.startswith("`powershell"):
                body_parts.append(
                    '<w:p><w:pPr>'
                    '<w:pBdr><w:left w:val="single" w:sz="16" w:space="8" w:color="2563EB"/></w:pBdr>'
                    '<w:shd w:val="clear" w:color="auto" w:fill="EFF6FF"/>'
                    '<w:spacing w:before="30" w:after="40" w:line="230" w:lineRule="auto"/>'
                    '<w:ind w:left="180" w:right="100"/></w:pPr>'
                    f'{format_inline_runs(q_text, base_size=17, base_color="0F172A")}</w:p>'
                )
            else:
                body_parts.append(
                    '<w:p><w:pPr>'
                    '<w:pBdr><w:left w:val="single" w:sz="16" w:space="8" w:color="2563EB"/></w:pBdr>'
                    '<w:shd w:val="clear" w:color="auto" w:fill="EFF6FF"/>'
                    '<w:spacing w:before="40" w:after="60" w:line="240" w:lineRule="auto"/>'
                    '<w:ind w:left="180" w:right="100"/></w:pPr>'
                    f'{format_inline_runs(q_text, base_size=18, base_color="1E3A8A")}</w:p>'
                )
        elif s.startswith("# "):
            body_parts.append(
                f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
                f'{format_inline_runs(s[2:].strip(), base_bold=True, base_size=29, base_color="0F172A")}</w:p>'
            )
        elif s.startswith("## "):
            body_parts.append(
                f'<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr>'
                f'{format_inline_runs(s[3:].strip(), base_bold=True, base_size=24, base_color="1E3A8A")}</w:p>'
            )
        elif s.startswith("### "):
            body_parts.append(
                f'<w:p><w:pPr><w:pStyle w:val="Heading3"/></w:pPr>'
                f'{format_inline_runs(s[4:].strip(), base_bold=True, base_size=21, base_color="1D4ED8")}</w:p>'
            )
        elif s.startswith("#### "):
            body_parts.append(
                f'<w:p><w:pPr><w:pStyle w:val="Heading4"/></w:pPr>'
                f'{format_inline_runs(s[5:].strip(), base_bold=True, base_size=20, base_color="0F172A")}</w:p>'
            )
        elif re.match(r"^\s*[-*]\s+", s):
            indent_level = (len(s) - len(s.lstrip())) // 2
            left_twips = 320 + indent_level * 300
            content = re.sub(r"^\s*[-*]\s+", "", s)
            bullet = "• " if indent_level == 0 else "◦ "
            body_parts.append(
                f'<w:p><w:pPr><w:spacing w:after="50" w:line="246" w:lineRule="auto"/>'
                f'<w:ind w:left="{left_twips}" w:hanging="170"/></w:pPr>'
                f'<w:r><w:rPr><w:b/><w:color w:val="1E3A8A"/></w:rPr><w:t xml:space="preserve">{bullet}</w:t></w:r>'
                f'{format_inline_runs(content)}</w:p>'
            )
        elif re.match(r"^\s*\d+\.\s+", s):
            m_num = re.match(r"^(\s*\d+\.\s+)(.*)$", s)
            prefix, content = m_num.group(1).strip() + " ", m_num.group(2)
            body_parts.append(
                '<w:p><w:pPr><w:spacing w:after="58" w:line="246" w:lineRule="auto"/>'
                '<w:ind w:left="340" w:hanging="220"/></w:pPr>'
                f'<w:r><w:rPr><w:b/><w:color w:val="1E3A8A"/></w:rPr><w:t xml:space="preserve">{escape(prefix)}</w:t></w:r>'
                f'{format_inline_runs(content)}</w:p>'
            )
        else:
            body_parts.append(f"<w:p>{format_inline_runs(s)}</w:p>")

    flush_table()

    if landscape:
        sect_xml = (
            '<w:pgSz w:w="16838" w:h="11906" w:orient="landscape"/>'
            '<w:pgMar w:top="680" w:right="850" w:bottom="680" w:left="850" w:header="360" w:footer="360" w:gutter="0"/>'
        )
    else:
        sect_xml = (
            '<w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/>'
        )

    hf_refs = (
        '<w:headerReference w:type="default" r:id="rIdHeader"/>'
        '<w:footerReference w:type="default" r:id="rIdFooter"/>'
        if include_header_footer
        else ""
    )

    document_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <w:body>
    {"".join(body_parts)}
    <w:sectPr>
      {hf_refs}
      {sect_xml}
    </w:sectPr>
  </w:body>
</w:document>
"""

    hf_rels = (
        '<Relationship Id="rIdHeader" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/header" Target="header1.xml"/>'
        '<Relationship Id="rIdFooter" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
        if include_header_footer
        else ""
    )
    doc_rels_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  {hf_rels}
</Relationships>
"""

    root_rels_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
"""

    hf_ct = (
        '<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>'
        '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
        if include_header_footer
        else ""
    )
    content_types_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  {hf_ct}
</Types>
"""

    os.makedirs(os.path.dirname(os.path.abspath(docx_path)), exist_ok=True)
    with zipfile.ZipFile(docx_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", validate_xml(content_types_xml, "[Content_Types].xml"))
        zf.writestr("_rels/.rels", validate_xml(root_rels_xml, "_rels/.rels"))
        zf.writestr("word/styles.xml", validate_xml(DOCX_STYLES_XML, "word/styles.xml"))
        if include_header_footer:
            zf.writestr("word/header1.xml", validate_xml(make_header_xml(header_text), "word/header1.xml"))
            zf.writestr("word/footer1.xml", validate_xml(make_footer_xml(footer_left, printable_w), "word/footer1.xml"))
        zf.writestr("word/_rels/document.xml.rels", validate_xml(doc_rels_xml, "word/_rels/document.xml.rels"))
        zf.writestr("word/document.xml", validate_xml(document_xml, "word/document.xml"))

    # Strict post-check: no stray markdown or HTML markup in visible Word text
    root_el = ET.fromstring(document_xml.encode("utf-8"))
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    all_text = "".join(t.text or "" for t in root_el.findall(".//w:t", ns))
    bad = [tok for tok in ["**", "##", "<br", "<BR", "$"] if tok in all_text]
    if bad:
        raise RuntimeError(f"Stray markup tokens found in {docx_path}: {bad}")

    print(f"[OK] Exported {docx_path} (XML valid, 0 stray markup tokens)")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=["all", "nxb", "ai_usage", "contributions"], default="all")
    args = parser.parse_args()

    jobs = [
        (
            "nxb",
            os.path.join(ROOT_DIR, "ai_usage", "TV3_NguyenXuanBac", "AI_USAGE_NXB.md"),
            os.path.join(ROOT_DIR, "ai_usage", "TV3_NguyenXuanBac", "AI_USAGE_NXB.docx"),
            "Công khai Sử dụng AI & Minh chứng — TV3 (Nguyễn Xuân Bắc, 202418845)",
            "MI4364 • Lớp 174399 • HUST",
            True,
            False,
        ),
        (
            "ai_usage",
            os.path.join(ROOT_DIR, "AI_USAGE.md"),
            os.path.join(ROOT_DIR, "AI_USAGE.docx"),
            "Công khai Sử dụng Trí tuệ Nhân tạo (AI_USAGE — Toàn nhóm)",
            "MI4364 • Lớp 174399 • HUST",
            False,
            True,
        ),
        (
            "contributions",
            os.path.join(ROOT_DIR, "CONTRIBUTIONS.md"),
            os.path.join(ROOT_DIR, "CONTRIBUTIONS.docx"),
            "Đóng góp của các Thành viên (CONTRIBUTIONS)",
            "MI4364 • Lớp 174399 • HUST",
            False,
            True,
        ),
    ]
    for key, md_p, docx_p, hdr, ftr, is_land, show_hf in jobs:
        if args.only in ("all", key):
            export_markdown_to_docx(
                md_p,
                docx_p,
                header_text=hdr,
                footer_left=ftr,
                landscape=is_land,
                include_header_footer=show_hf,
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
