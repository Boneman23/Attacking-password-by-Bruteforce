#!/usr/bin/env python3
"""
Export Markdown deliverables to native Microsoft Office OpenXML formats
(.docx Word documents with embedded PNG charts & formatted tables, and
16:9 .pptx PowerPoint presentation slides + standalone HTML deck)
using only Python's standard library (zipfile, struct, base64, xml).
Every XML part is validated with xml.etree.ElementTree before packaging.
"""

import base64
import os
import re
import struct
import xml.etree.ElementTree as ET
import zipfile
from xml.sax.saxutils import escape


def png_dimensions(path: str) -> tuple[int, int]:
    with open(path, "rb") as f:
        hdr = f.read(24)
    if hdr[:8] != b"\x89PNG\r\n\x1a\n":
        return (1600, 960)
    w, h = struct.unpack(">II", hdr[16:24])
    return int(w), int(h)


def validate_xml(xml_str: str, label: str) -> bytes:
    try:
        ET.fromstring(xml_str.encode("utf-8"))
    except ET.ParseError as exc:
        raise RuntimeError(f"Invalid XML generated in {label}: {exc}") from exc
    return xml_str.encode("utf-8")


# ============================================================================
# Markdown -> Word (.docx) Converter
# ============================================================================

DOCX_STYLES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Segoe UI" w:hAnsi="Segoe UI" w:cs="Segoe UI"/>
        <w:sz w:val="22"/>
        <w:szCs w:val="22"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr>
        <w:spacing w:after="120" w:line="276" w:lineRule="auto"/>
      </w:pPr>
    </w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:before="280" w:after="140"/></w:pPr>
    <w:rPr><w:b/><w:color w:val="0F172A"/><w:sz w:val="34"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:before="240" w:after="100"/></w:pPr>
    <w:rPr><w:b/><w:color w:val="1E3A8A"/><w:sz w:val="28"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading3">
    <w:name w:val="heading 3"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:before="180" w:after="80"/></w:pPr>
    <w:rPr><w:b/><w:color w:val="1E40AF"/><w:sz w:val="24"/></w:rPr>
  </w:style>
</w:styles>
"""


def format_inline_runs(text: str) -> str:
    """Convert **bold** and `code` inline markdown spans into Word <w:r> elements."""
    pattern = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")
    parts = pattern.split(text)
    runs = []
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            clean = escape(part[2:-2])
            runs.append(f'<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">{clean}</w:t></w:r>')
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            clean = escape(part[1:-1])
            runs.append(
                '<w:r><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>'
                '<w:color w:val="0F172A"/><w:shd w:val="clear" w:color="auto" w:fill="F1F5F9"/>'
                f'<w:sz w:val="20"/></w:rPr><w:t xml:space="preserve">{clean}</w:t></w:r>'
            )
        else:
            clean = escape(part)
            runs.append(f'<w:r><w:t xml:space="preserve">{clean}</w:t></w:r>')
    return "".join(runs) if runs else '<w:r><w:t xml:space="preserve"></w:t></w:r>'


def make_docx_image_paragraph(rid: str, doc_pr_id: int, img_path: str, caption: str) -> str:
    w_px, h_px = png_dimensions(img_path)
    cx = 5750000  # ~15.97 cm width inside A4 margins
    cy = int(cx * (h_px / float(w_px)))
    cap_clean = escape(caption)
    return f"""
    <w:p>
      <w:pPr><w:jc w:val="center"/><w:spacing w:before="160" w:after="60"/></w:pPr>
      <w:r>
        <w:drawing>
          <wp:inline distT="0" distB="0" distL="0" distR="0">
            <wp:extent cx="{cx}" cy="{cy}"/>
            <wp:docPr id="{doc_pr_id}" name="Picture {doc_pr_id}"/>
            <a:graphic>
              <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
                <pic:pic>
                  <pic:nvPicPr>
                    <pic:cNvPr id="{doc_pr_id}" name="img_{doc_pr_id}.png"/>
                    <pic:cNvPicPr/>
                  </pic:nvPicPr>
                  <pic:blipFill>
                    <a:blip r:embed="{rid}"/>
                    <a:stretch><a:fillRect/></a:stretch>
                  </pic:blipFill>
                  <pic:spPr>
                    <a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
                    <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
                  </pic:spPr>
                </pic:pic>
              </a:graphicData>
            </a:graphic>
          </wp:inline>
        </w:drawing>
      </w:r>
    </w:p>
    <w:p>
      <w:pPr><w:jc w:val="center"/><w:spacing w:before="0" w:after="180"/></w:pPr>
      <w:r><w:rPr><w:i/><w:color w:val="475569"/><w:sz w:val="19"/></w:rPr><w:t xml:space="preserve">Hình: {cap_clean}</w:t></w:r>
    </w:p>
    """


def make_docx_table(table_rows: list[list[str]]) -> str:
    if not table_rows:
        return ""
    ncols = max(len(r) for r in table_rows)
    col_w = max(900, int(9020 / ncols))
    grid_cols = "".join(f'<w:gridCol w:w="{col_w}"/>' for _ in range(ncols))

    trs = []
    for r_idx, row in enumerate(table_rows):
        padded = row + [""] * (ncols - len(row))
        tcs = []
        for cell in padded:
            is_hdr = (r_idx == 0)
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="1E3A8A"/>' if is_hdr else (
                '<w:shd w:val="clear" w:color="auto" w:fill="F8FAFC"/>' if r_idx % 2 == 0 else ""
            )
            if is_hdr:
                txt = escape(cell.replace("**", "").replace("`", ""))
                run_xml = f'<w:r><w:rPr><w:b/><w:color w:val="FFFFFF"/><w:sz w:val="19"/></w:rPr><w:t xml:space="preserve">{txt}</w:t></w:r>'
            else:
                run_xml = format_inline_runs(cell)
            tcs.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{col_w}" w:type="dxa"/>{shd}'
                '<w:tcMar><w:top w:w="70" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/>'
                '<w:left w:w="90" w:type="dxa"/><w:right w:w="90" w:type="dxa"/></w:tcMar></w:tcPr>'
                f'<w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>{run_xml}</w:p></w:tc>'
            )
        trs.append("<w:tr>" + "".join(tcs) + "</w:tr>")

    return f"""
    <w:tbl>
      <w:tblPr>
        <w:tblW w:w="9020" w:type="dxa"/>
        <w:tblBorders>
          <w:top w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>
          <w:left w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>
          <w:bottom w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>
          <w:right w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>
          <w:insideH w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>
          <w:insideV w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>
        </w:tblBorders>
      </w:tblPr>
      <w:tblGrid>{grid_cols}</w:tblGrid>
      {"".join(trs)}
    </w:tbl>
    <w:p><w:pPr><w:spacing w:after="100"/></w:pPr></w:p>
    """


def export_markdown_to_docx(md_path: str, docx_path: str) -> None:
    base_dir = os.path.dirname(os.path.abspath(md_path))
    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()

    body_parts = []
    images: list[tuple[str, str, str]] = []  # (rid, media_name, abs_path)
    img_counter = 0

    in_code = False
    code_lines: list[str] = []
    table_buf: list[list[str]] = []

    def flush_table() -> None:
        nonlocal table_buf
        if table_buf:
            body_parts.append(make_docx_table(table_buf))
            table_buf = []

    img_re = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)")

    for raw in lines:
        s = raw.rstrip()

        if s.startswith("```"):
            flush_table()
            if not in_code:
                in_code = True
                code_lines = []
            else:
                in_code = False
                for cl in code_lines:
                    esc = escape(cl)
                    body_parts.append(
                        '<w:p><w:pPr><w:shd w:val="clear" w:color="auto" w:fill="F1F5F9"/>'
                        '<w:spacing w:after="20" w:line="240" w:lineRule="auto"/></w:pPr>'
                        '<w:r><w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>'
                        f'<w:sz w:val="19"/></w:rPr><w:t xml:space="preserve">{esc}</w:t></w:r></w:p>'
                    )
            continue

        if in_code:
            code_lines.append(s)
            continue

        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            # Skip markdown alignment separator row | :--- | :---: |
            if all(re.match(r"^:?-{2,}:?$", c) for c in cells if c):
                continue
            table_buf.append(cells)
            continue
        else:
            flush_table()

        if not s or s == "---":
            continue

        m_img = img_re.match(s)
        if m_img:
            cap, rel_p = m_img.group(1), m_img.group(2)
            abs_p = os.path.normpath(os.path.join(base_dir, rel_p))
            if os.path.exists(abs_p):
                img_counter += 1
                rid = f"rIdImg{img_counter}"
                media_name = f"media/image{img_counter}.png"
                images.append((rid, media_name, abs_p))
                body_parts.append(make_docx_image_paragraph(rid, img_counter, abs_p, cap))
            continue

        if s.startswith("# "):
            body_parts.append(f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>{format_inline_runs(s[2:].strip())}</w:p>')
        elif s.startswith("## "):
            body_parts.append(f'<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr>{format_inline_runs(s[3:].strip())}</w:p>')
        elif s.startswith("### "):
            body_parts.append(f'<w:p><w:pPr><w:pStyle w:val="Heading3"/></w:pPr>{format_inline_runs(s[4:].strip())}</w:p>')
        elif re.match(r"^\s*[-*]\s+", s):
            indent_level = (len(s) - len(s.lstrip())) // 2
            left_twips = 360 + indent_level * 360
            content = re.sub(r"^\s*[-*]\s+", "", s)
            bullet = "• " if indent_level == 0 else "◦ "
            body_parts.append(
                f'<w:p><w:pPr><w:ind w:left="{left_twips}" w:hanging="180"/><w:spacing w:after="70"/></w:pPr>'
                f'<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">{bullet}</w:t></w:r>'
                f'{format_inline_runs(content)}</w:p>'
            )
        elif re.match(r"^\s*\d+\.\s+", s):
            m_num = re.match(r"^(\s*\d+\.\s+)(.*)$", s)
            prefix, content = m_num.group(1).strip() + " ", m_num.group(2)
            body_parts.append(
                '<w:p><w:pPr><w:ind w:left="360" w:hanging="240"/><w:spacing w:after="80"/></w:pPr>'
                f'<w:r><w:rPr><w:b/></w:rPr><w:t xml:space="preserve">{escape(prefix)}</w:t></w:r>'
                f'{format_inline_runs(content)}</w:p>'
            )
        else:
            body_parts.append(f"<w:p>{format_inline_runs(s)}</w:p>")

    flush_table()

    document_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
            xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
            xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
  <w:body>
    {"".join(body_parts)}
    <w:sectPr>
      <w:pgSz w:w="11906" w:h="16838"/>
      <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/>
    </w:sectPr>
  </w:body>
</w:document>
"""

    img_rels = "".join(
        f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{mname}"/>'
        for rid, mname, _ in images
    )
    doc_rels_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  {img_rels}
</Relationships>
"""

    root_rels_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
"""

    content_types_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>
"""

    os.makedirs(os.path.dirname(os.path.abspath(docx_path)), exist_ok=True)
    with zipfile.ZipFile(docx_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", validate_xml(content_types_xml, "[Content_Types].xml"))
        zf.writestr("_rels/.rels", validate_xml(root_rels_xml, "_rels/.rels"))
        zf.writestr("word/styles.xml", validate_xml(DOCX_STYLES_XML, "word/styles.xml"))
        zf.writestr("word/_rels/document.xml.rels", validate_xml(doc_rels_xml, "word/_rels/document.xml.rels"))
        zf.writestr("word/document.xml", validate_xml(document_xml, "word/document.xml"))
        for _, mname, abs_p in images:
            with open(abs_p, "rb") as img_f:
                zf.writestr(f"word/{mname}", img_f.read())

    print(f"[OK] Exported Word document: {docx_path} ({len(images)} embedded PNGs)")


# ============================================================================
# PowerPoint (.pptx 16:9) & Self-Contained Interactive HTML Deck Exporter
# ============================================================================

PPTX_THEME_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Office Theme">
  <a:themeElements>
    <a:clrScheme name="Office">
      <a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>
      <a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>
      <a:dk2><a:srgbClr val="1E293B"/></a:dk2>
      <a:lt2><a:srgbClr val="F8FAFC"/></a:lt2>
      <a:accent1><a:srgbClr val="2563EB"/></a:accent1>
      <a:accent2><a:srgbClr val="16A34A"/></a:accent2>
      <a:accent3><a:srgbClr val="DC2626"/></a:accent3>
      <a:accent4><a:srgbClr val="D97706"/></a:accent4>
      <a:accent5><a:srgbClr val="9333EA"/></a:accent5>
      <a:accent6><a:srgbClr val="0891B2"/></a:accent6>
      <a:hlink><a:srgbClr val="2563EB"/></a:hlink>
      <a:folHlink><a:srgbClr val="7C3AED"/></a:folHlink>
    </a:clrScheme>
    <a:fontScheme name="Office">
      <a:majorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>
      <a:minorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>
    </a:fontScheme>
    <a:fmtScheme name="Office">
      <a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>
      <a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>
      <a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>
      <a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>
    </a:fmtScheme>
  </a:themeElements>
</a:theme>
"""

PPTX_MASTER_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:bg><p:bgPr><a:solidFill><a:srgbClr val="F8FAFC"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
    </p:spTree>
  </p:cSld>
  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
  <p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
</p:sldMaster>
"""

PPTX_LAYOUT_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">
  <p:cSld name="Blank">
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sldLayout>
"""


def build_slides_data(charts_dir: str) -> list[dict]:
    return [
        {
            "title": "THIẾT KẾ PCAM & SONG SONG HÓA TÍCH VÔ HƯỚNG 2 VECTOR",
            "subtitle": "Học phần: Lập trình Tính toán Song song | C++17 & OpenMP 5.2 (AVX2/FMA SIMD)",
            "bullets": [
                "Mục tiêu: Thiết kế theo quy trình 4 bước PCAM, cài đặt tuần tự và 7 biến thể song song OpenMP.",
                "Đo đạc độc lập từng phạm vi: Cấp phát (Alloc), Khởi tạo (Init), Đọc/Ghi tệp (File I/O), Tính toán (Compute) và Tổng (Total).",
                "Thực nghiệm thật 100%: 4 quy mô dữ liệu (10^5 đến 10^8 phần tử ~ 1.49 GiB), 8 mức luồng (1..22), 7 lần đo/cấu hình (2,009 bản ghi).",
                "Nền tảng đo: Intel Core Ultra 7 155H (16 nhân vật lý: 6P + 8E + 2LPE, 22 luồng logic, 24 MiB L3, 31.61 GiB LPDDR5x RAM).",
            ],
            "chart": None,
        },
        {
            "title": "1. Phát biểu Bài toán & Đặc trưng Hiệu năng Roofline",
            "subtitle": "s = a · b = Σ a[i] * b[i]  (i = 0 .. N-1, kiểu double IEEE-754 64-bit)",
            "bullets": [
                "Khối lượng tính toán: 2N FLOPs (N phép nhân + N phép cộng), độ phức tạp O(N).",
                "Lưu lượng bộ nhớ tối thiểu: Đọc 2N phần tử double = 16N Bytes.",
                "Cường độ số học: I = 2N / 16N = 0.125 FLOP/Byte -> Bài toán bị giới hạn bởi băng thông bộ nhớ (Memory-Bandwidth Bound).",
                "Vấn đề số học IEEE-754: Phép cộng dấu phẩy động không kết hợp -> dùng Kahan Compensated Summation làm chuẩn kiểm chứng sai số.",
            ],
            "chart": None,
        },
        {
            "title": "2. Thiết kế Song song theo Quy trình PCAM (Ian Foster)",
            "subtitle": "Bám sát 4 giai đoạn: Phân chia - Truyền thông - Tích tụ - Ánh xạ",
            "bullets": [
                "P - Phân chia (Partitioning): Phân rã miền dữ liệu (Domain Decomposition) thành N phép nhân độc lập p_i = a_i * b_i.",
                "C - Truyền thông (Communication): Bộ nhớ chia sẻ; mảng a, b chỉ-đọc; tổng hợp kết quả bằng Truyền thông tập thể (Reduction).",
                "A - Tích tụ (Agglomeration): Gom thành P khối liên tiếp để tối ưu Spatial Locality, giữ tổng riêng trên thanh ghi & vector hóa SIMD 64B.",
                "M - Ánh xạ (Mapping): Đối chứng Static, Dynamic (chunk 65536) và Guided (chunk 4096) trên kiến trúc nhân lai P-core / E-core.",
            ],
            "chart": None,
        },
        {
            "title": "3. Các Phương án Cài đặt & Kiểm thử Chất lượng Mã",
            "subtitle": "2 phiên bản tuần tự + 7 biến thể OpenMP + Bộ kiểm thử tự động",
            "bullets": [
                "Tuần tự: seq_baseline (mốc chuẩn tính Speedup/Efficiency) & seq_kahan (cộng bù sai số tham chiếu).",
                "Đối chứng đồng bộ & bộ nhớ đệm: omp_atomic (không tích tụ), omp_false_sharing (mảng chung cache line), omp_padded (alignas(64)).",
                "Phương án rút gọn tối ưu: omp_red_static, omp_red_dynamic, omp_red_guided và omp_simd_static (parallel for simd aligned 64B).",
                "An toàn tài nguyên: RAII AlignedVector chống rò rỉ bộ nhớ; hàm băm chỉ số SplitMix64 (CC0) sinh dữ liệu giống hệt nhau ở mọi số luồng.",
            ],
            "chart": None,
        },
        {
            "title": "4. Cấu hình Môi trường & Ma trận Thực nghiệm",
            "subtitle": "Trích xuất tự động trong results/environment.json",
            "bullets": [
                "CPU: Intel Core Ultra 7 155H (6 P-cores / 12 HT + 8 E-cores + 2 LP E-cores = 16 nhân / 22 luồng, L3 Cache 24 MiB).",
                "RAM & OS: 31.61 GiB LPDDR5x | Windows 11 64-bit (Build 26300).",
                "Compiler: MSYS2 MinGW-w64 UCRT64 g++ 16.2.0, chuẩn C++17, OpenMP 5.2 (-O3 -march=native -fopenmp -static; đối chứng -O0, -O2).",
                "Quy mô đo: N = 10^5 (1.53 MiB), 10^6 (15.3 MiB), 10^7 (152.6 MiB), 10^8 (1.49 GiB) x 8 mức luồng x (1 Warm-up + 7 lần đo).",
            ],
            "chart": None,
        },
        {
            "title": "5. Thời gian Thực thi theo Số luồng & Quy mô Dữ liệu",
            "subtitle": "Trung vị (Median) và khoảng phân tán Min-Max qua 7 lần đo",
            "bullets": [
                "N = 10^5 (1.53 MiB): SIMD 1 luồng đạt 0.0199 ms (2.30x); tăng lên 22 luồng chậm xuống 0.0831 ms do chi phí barrier (~60 µs).",
                "N = 10^6 (15.3 MiB, khớp L3): Giảm từ 0.6804 ms xuống 0.1343 ms tại P = 8.",
                "N = 10^8 (1.49 GiB, DRAM): Giảm từ 88.83 ms xuống 21.50 ms tại P = 22 với độ phân tán IQR rất thấp (1.29 ms).",
            ],
            "chart": os.path.join(charts_dir, "fig1_execution_time_scaling.png"),
        },
        {
            "title": "6. Phân tích Speedup (S_p) và Efficiency (E_p)",
            "subtitle": "Đối chiếu giữa miền L2/L3 Cache và miền bộ nhớ chính DRAM",
            "bullets": [
                "Đỉnh Speedup tại N = 10^6 (L3 Cache): Đạt 5.07x ở P = 8 (tại P = 4 đạt 4.97x, Efficiency 124.2% nhờ cộng hưởng đa nhân + SIMD).",
                "Trên DRAM lớn (N = 10^8): Speedup tăng từ 1.70x (P=2) -> 2.74x (P=4) -> 3.47x (P=6) -> hội tụ tại 4.13x (P=22).",
                "Ngưỡng hạt: Không nên bật đa luồng OpenMP cho tích vô hướng khi N <= 200,000 phần tử.",
            ],
            "chart": os.path.join(charts_dir, "fig2_speedup_and_efficiency.png"),
        },
        {
            "title": "7. Lý giải bằng Mô hình Roofline & Băng thông Bộ nhớ",
            "subtitle": "Tại sao Speedup trên DRAM hội tụ quanh ~4.13x trên CPU 22 luồng?",
            "bullets": [
                "Với I = 0.125 FLOP/Byte, tốc độ tối đa bị quyết định bởi băng thông cấp dữ liệu.",
                "Tại N = 10^6 (nằm trong 24 MiB L3): Băng thông tổng hợp L3 đạt tới 119.14 GB/s (P = 8).",
                "Tại N = 10^8 (1.49 GiB trên RAM): 1 nhân đọc 18.01 GB/s; từ 12..22 luồng đạt trần vật lý LPDDR5x ~74.42 GB/s (74.42 / 18.01 = 4.13x!).",
            ],
            "chart": os.path.join(charts_dir, "fig3_bandwidth_roofline.png"),
        },
        {
            "title": "8. Tranh chấp Đồng bộ hóa & Hiện tượng False Sharing",
            "subtitle": "Thực nghiệm tại N = 1,000,000 trong bộ nhớ đệm L3",
            "bullets": [
                "omp_atomic (không tích tụ): 83.16 ms ở P = 22 -> Chậm hơn tuần tự 122 lần do khóa bus bộ nhớ mỗi phần tử.",
                "False Sharing (partial[tid] liền kề): 8 biến double chung 1 cache line 64B gây bão vô hiệu hóa MESI (1.121 ms ở P = 8).",
                "Khắc phục bằng alignas(64) (omp_padded): Giảm ngay 35.7% xuống 0.721 ms; tích tụ thanh ghi + SIMD giảm tiếp còn 0.134 ms (5.4x).",
            ],
            "chart": os.path.join(charts_dir, "fig4_synchronization_false_sharing.png"),
        },
        {
            "title": "9. Chiến lược Ánh xạ trên CPU Lai (Static vs Dynamic vs Guided)",
            "subtitle": "Cân bằng tải giữa 6 P-cores, 8 E-cores và 2 LP E-cores tại N = 10^8",
            "bullets": [
                "Vùng thuần P-core (P <= 6): Static và Guided tối ưu nhất do tốc độ nhân đồng đều.",
                "Vùng chuyển tiếp lai (P = 8): Guided đạt 3.95x (22.49 ms), vượt Static (3.52x, 25.24 ms) 11% nhờ chia nhiều việc hơn cho P-core.",
                "Vùng bão hòa toàn chip (P = 22): Static đạt 4.13x (21.50 ms), vượt Dynamic (3.43x) nhờ không tốn chi phí tranh chấp hàng đợi chunk.",
            ],
            "chart": os.path.join(charts_dir, "fig5_hybrid_scheduling.png"),
        },
        {
            "title": "10. Tách pha Thời gian (Init / Disk I/O / Compute) & Định luật Amdahl",
            "subtitle": "Thực nghiệm toàn trình tại N = 10,000,000 (152.6 MiB)",
            "bullets": [
                "Đọc tệp nhị phân đĩa: I/O chiếm 90.4% (61.6 ms vs 4.5 ms Compute) -> Speedup toàn cục bị chặn ở 1.03x.",
                "Khởi tạo tuần tự: Init chiếm 87.1% (49.3 ms) -> Speedup toàn cục bị chặn ở 1.17x.",
                "Khởi tạo song song First-Touch: Giảm cả thời gian Init (45.3 -> 16.2 ms) lẫn Compute, nâng Speedup toàn cục lên 2.69x (19.48 ms).",
            ],
            "chart": os.path.join(charts_dir, "fig6_phase_breakdown_amdahl.png"),
        },
        {
            "title": "11. Cờ Tối ưu Trình biên dịch, Độ chính xác & Kết luận",
            "subtitle": "So sánh -O0 / -O2 / -O3 -march=native & Công khai AI có trách nhiệm",
            "bullets": [
                "Cờ tối ưu (N = 10^7): -O3 -march=native giúp omp_simd_static (P=22) đạt 2.49 ms, nhanh gấp 8.51x bản tuần tự -O0 (21.15 ms).",
                "Độ chính xác số học: Sai số tương đối mọi phương án OpenMP so với chuẩn Kahan < 5e-14 trên toàn bộ 2,009 lần đo.",
                "Phát triển minh bạch: Kho Git 8 commits có ý nghĩa, bộ test tự động pass 100%, công khai đầy đủ nhật ký AI_USAGE.md & AI_USAGE.docx.",
            ],
            "chart": os.path.join(charts_dir, "fig7_compiler_flags.png"),
        },
    ]


def make_pptx_slide_xml(slide: dict, has_image: bool, img_w: int, img_h: int, slide_num: int, total_slides: int) -> str:
    title = escape(slide["title"])
    subtitle = escape(slide["subtitle"])

    bullet_paras = []
    font_sz = "1750" if has_image else "2100"
    for b in slide["bullets"]:
        b_esc = escape(b)
        bullet_paras.append(f"""
        <a:p>
          <a:pPr marL="285750" indent="-285750" spcAft="140000">
            <a:buChar char="•"/>
          </a:pPr>
          <a:r><a:rPr lang="vi-VN" sz="{font_sz}" dirty="0"><a:solidFill><a:srgbClr val="1E293B"/></a:solidFill></a:rPr><a:t>{b_esc}</a:t></a:r>
        </a:p>
        """)

    text_cx = "4450000" if has_image else "11000000"
    pic_xml = ""
    if has_image:
        max_cx = 6850000
        max_cy = 4850000
        cx = max_cx
        cy = int(cx * (img_h / float(img_w)))
        if cy > max_cy:
            cy = max_cy
            cx = int(cy * (img_w / float(img_h)))
        pic_x = 4980000 + (max_cx - cx) // 2
        pic_y = 1480000 + (max_cy - cy) // 2
        pic_xml = f"""
        <p:pic>
          <p:nvPicPr>
            <p:cNvPr id="10" name="Chart"/>
            <p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>
            <p:nvPr/>
          </p:nvPicPr>
          <p:blipFill>
            <a:blip r:embed="rId2"/>
            <a:stretch><a:fillRect/></a:stretch>
          </p:blipFill>
          <p:spPr>
            <a:xfrm><a:off x="{pic_x}" y="{pic_y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>
            <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
            <a:ln w="12700"><a:solidFill><a:srgbClr val="CBD5E1"/></a:solidFill></a:ln>
          </p:spPr>
        </p:pic>
        """

    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
       xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
       xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:spTree>
      <p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
      <p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>

      <p:sp>
        <p:nvSpPr><p:cNvPr id="2" name="HeaderBar"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>
        <p:spPr>
          <a:xfrm><a:off x="0" y="0"/><a:ext cx="12192000" cy="1220000"/></a:xfrm>
          <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
          <a:solidFill><a:srgbClr val="0F172A"/></a:solidFill>
        </p:spPr>
        <p:txBody>
          <a:bodyPr anchor="ctr" lIns="450000" rIns="450000"/>
          <a:lstStyle/>
          <a:p><a:r><a:rPr lang="vi-VN" sz="2600" b="1"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill></a:rPr><a:t>{title}</a:t></a:r></a:p>
          <a:p><a:r><a:rPr lang="vi-VN" sz="1400"><a:solidFill><a:srgbClr val="93C5FD"/></a:solidFill></a:rPr><a:t>{subtitle}</a:t></a:r></a:p>
        </p:txBody>
      </p:sp>

      <p:sp>
        <p:nvSpPr><p:cNvPr id="3" name="ContentBox"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>
        <p:spPr>
          <a:xfrm><a:off x="420000" y="1480000"/><a:ext cx="{text_cx}" cy="4900000"/></a:xfrm>
          <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
          <a:noFill/>
        </p:spPr>
        <p:txBody>
          <a:bodyPr wrap="square"/>
          <a:lstStyle/>
          {"".join(bullet_paras)}
        </p:txBody>
      </p:sp>

      {pic_xml}

      <p:sp>
        <p:nvSpPr><p:cNvPr id="4" name="Footer"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>
        <p:spPr>
          <a:xfrm><a:off x="420000" y="6460000"/><a:ext cx="11350000" cy="300000"/></a:xfrm>
          <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
          <a:noFill/>
        </p:spPr>
        <p:txBody>
          <a:bodyPr/>
          <a:lstStyle/>
          <a:p>
            <a:pPr algn="r"/>
            <a:r><a:rPr lang="vi-VN" sz="1100"><a:solidFill><a:srgbClr val="64748B"/></a:solidFill></a:rPr><a:t>Lập trình Tính toán Song song (PCAM / OpenMP)  |  Trang {slide_num}/{total_slides}</a:t></a:r>
          </a:p>
        </p:txBody>
      </p:sp>
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sld>
"""


def export_pptx_and_html(slides: list[dict], pptx_path: str, html_path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(pptx_path)), exist_ok=True)
    n_slides = len(slides)

    ct_overrides = [
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
        '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>',
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>',
    ]
    pres_rels = [
        '<Relationship Id="rIdMaster1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>',
        '<Relationship Id="rIdTheme1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>',
    ]
    sld_id_items = []

    with zipfile.ZipFile(pptx_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        img_idx = 0
        for idx, sl in enumerate(slides, start=1):
            ct_overrides.append(
                f'<Override PartName="/ppt/slides/slide{idx}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
            )
            pres_rels.append(
                f'<Relationship Id="rIdSlide{idx}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{idx}.xml"/>'
            )
            sld_id_items.append(f'<p:sldId id="{255 + idx}" r:id="rIdSlide{idx}"/>')

            chart_p = sl.get("chart")
            has_img = bool(chart_p and os.path.exists(chart_p))
            w_px, h_px = png_dimensions(chart_p) if has_img else (1600, 900)

            slide_xml = make_pptx_slide_xml(sl, has_img, w_px, h_px, idx, n_slides)
            zf.writestr(f"ppt/slides/slide{idx}.xml", validate_xml(slide_xml, f"slide{idx}.xml"))

            if has_img:
                img_idx += 1
                media_file = f"image{img_idx}.png"
                with open(chart_p, "rb") as f_img:
                    zf.writestr(f"ppt/media/{media_file}", f_img.read())
                s_rels = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/{media_file}"/>
</Relationships>"""
            else:
                s_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
</Relationships>"""
            zf.writestr(f"ppt/slides/_rels/slide{idx}.xml.rels", validate_xml(s_rels, f"slide{idx}.xml.rels"))

        pres_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
                xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
                xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rIdMaster1"/></p:sldMasterIdLst>
  <p:sldIdLst>{"".join(sld_id_items)}</p:sldIdLst>
  <p:sldSz cx="12192000" cy="6858000"/>
  <p:notesSz cx="6858000" cy="9144000"/>
</p:presentation>"""

        pres_rels_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  {"".join(pres_rels)}
</Relationships>"""

        master_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>
</Relationships>"""

        layout_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
</Relationships>"""

        root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>
</Relationships>"""

        ct_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  {"".join(ct_overrides)}
</Types>"""

        zf.writestr("[Content_Types].xml", validate_xml(ct_xml, "[Content_Types].xml"))
        zf.writestr("_rels/.rels", validate_xml(root_rels, "_rels/.rels"))
        zf.writestr("ppt/presentation.xml", validate_xml(pres_xml, "presentation.xml"))
        zf.writestr("ppt/_rels/presentation.xml.rels", validate_xml(pres_rels_xml, "presentation.xml.rels"))
        zf.writestr("ppt/slideMasters/slideMaster1.xml", validate_xml(PPTX_MASTER_XML, "slideMaster1.xml"))
        zf.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", validate_xml(master_rels, "slideMaster1.xml.rels"))
        zf.writestr("ppt/slideLayouts/slideLayout1.xml", validate_xml(PPTX_LAYOUT_XML, "slideLayout1.xml"))
        zf.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", validate_xml(layout_rels, "slideLayout1.xml.rels"))
        zf.writestr("ppt/theme/theme1.xml", validate_xml(PPTX_THEME_XML, "theme1.xml"))

    print(f"[OK] Exported PowerPoint presentation: {pptx_path} ({n_slides} slides)")

    # Also build standalone self-contained HTML slide deck (supports Print -> PDF)
    html_slides = []
    for idx, sl in enumerate(slides, start=1):
        lis = "".join(f"<li>{escape(b)}</li>" for b in sl["bullets"])
        chart_p = sl.get("chart")
        if chart_p and os.path.exists(chart_p):
            with open(chart_p, "rb") as f_img:
                b64 = base64.b64encode(f_img.read()).decode("ascii")
            body_html = f"""
            <div class="grid-2">
              <ul>{lis}</ul>
              <div class="chart-wrap"><img src="data:image/png;base64,{b64}" alt="chart"/></div>
            </div>"""
        else:
            body_html = f'<div class="grid-1"><ul>{lis}</ul></div>'

        html_slides.append(f"""
        <section class="slide" id="s{idx}">
          <header>
            <h1>{escape(sl["title"])}</h1>
            <p>{escape(sl["subtitle"])}</p>
          </header>
          <main>{body_html}</main>
          <footer><span>Lập trình Tính toán Song song — Thiết kế PCAM &amp; OpenMP</span><span>Trang {idx} / {n_slides}</span></footer>
        </section>""")

    html_doc = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8"/>
<title>Slide Trình Bày: Tích Vô Hướng 2 Vector Song Song (PCAM &amp; OpenMP)</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Segoe UI', system-ui, sans-serif; background: #0f172a; color: #1e293b; }}
  .controls {{ position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%); z-index: 50; background: rgba(15,23,42,0.9); color: #fff; padding: 8px 18px; border-radius: 999px; font-size: 14px; display: flex; gap: 14px; align-items: center; }}
  .controls button {{ background: #2563eb; color: #fff; border: none; padding: 5px 14px; border-radius: 999px; cursor: pointer; font-weight: 600; }}
  .slide {{ width: 1280px; height: 720px; margin: 24px auto; background: #f8fafc; border-radius: 10px; overflow: hidden; display: none; flex-direction: column; box-shadow: 0 20px 45px rgba(0,0,0,0.45); }}
  .slide.active {{ display: flex; }}
  header {{ background: #0f172a; color: #fff; padding: 24px 42px; }}
  header h1 {{ font-size: 26px; margin-bottom: 6px; }}
  header p {{ color: #93c5fd; font-size: 15px; }}
  main {{ flex: 1; padding: 30px 42px; display: flex; align-items: center; }}
  .grid-1 ul {{ font-size: 22px; line-height: 1.65; padding-left: 28px; display: flex; flex-direction: column; gap: 18px; }}
  .grid-2 {{ display: grid; grid-template-columns: 38% 60%; gap: 2%; width: 100%; align-items: center; }}
  .grid-2 ul {{ font-size: 17.5px; line-height: 1.55; padding-left: 22px; display: flex; flex-direction: column; gap: 14px; }}
  .chart-wrap img {{ width: 100%; max-height: 500px; object-fit: contain; border: 1px solid #cbd5e1; border-radius: 6px; background: #fff; }}
  footer {{ padding: 12px 42px; border-top: 1px solid #e2e8f0; display: flex; justify-content: space-between; font-size: 13px; color: #64748b; background: #fff; }}
  @media print {{
    @page {{ size: 1280px 720px; margin: 0; }}
    body {{ background: #fff; }}
    .controls {{ display: none; }}
    .slide {{ display: flex !important; margin: 0; border-radius: 0; box-shadow: none; page-break-after: always; }}
  }}
</style>
</head>
<body>
{"".join(html_slides)}
<div class="controls">
  <button onclick="go(-1)">&#8592; Trước</button>
  <span id="indicator">1 / {n_slides}</span>
  <button onclick="go(1)">Tiếp &#8594;</button>
</div>
<script>
  let cur = 0;
  const slides = document.querySelectorAll('.slide');
  function show(i) {{
    slides.forEach((s, idx) => s.classList.toggle('active', idx === i));
    document.getElementById('indicator').textContent = (i + 1) + ' / ' + slides.length;
  }}
  function go(d) {{ cur = (cur + d + slides.length) % slides.length; show(cur); }}
  document.addEventListener('keydown', e => {{
    if (e.key === 'ArrowRight' || e.key === 'PageDown' || e.key === ' ') go(1);
    if (e.key === 'ArrowLeft' || e.key === 'PageUp') go(-1);
  }});
  show(0);
</script>
</body>
</html>"""
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_doc)
    print(f"[OK] Exported interactive HTML presentation: {html_path}")


def main() -> None:
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    docs_dir = os.path.join(project_root, "docs")
    charts_dir = os.path.join(project_root, "results", "charts")

    export_markdown_to_docx(
        os.path.join(docs_dir, "REPORT.md"),
        os.path.join(docs_dir, "REPORT.docx"),
    )
    export_markdown_to_docx(
        os.path.join(project_root, "AI_USAGE.md"),
        os.path.join(project_root, "AI_USAGE.docx"),
    )
    slides = build_slides_data(charts_dir)
    export_pptx_and_html(
        slides,
        os.path.join(docs_dir, "SLIDES.pptx"),
        os.path.join(docs_dir, "SLIDES_PRESENTATION.html"),
    )


if __name__ == "__main__":
    main()
