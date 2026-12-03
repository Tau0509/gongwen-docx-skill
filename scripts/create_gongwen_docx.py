#!/usr/bin/env python3
"""Create a Chinese official-document DOCX with the supplied layout rules.

The script intentionally uses only Python's standard library. It accepts a
small JSON content model and writes a valid OOXML package directly.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from xml.etree import ElementTree as ET

if __package__:
    from . import gongwen_fonts
else:
    # File-based importers do not automatically add the script's directory.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import gongwen_fonts
    finally:
        sys.path.pop(0)


W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
DC = "http://purl.org/dc/elements/1.1/"
DCTERMS = "http://purl.org/dc/terms/"
CP = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
XSI = "http://www.w3.org/2001/XMLSchema-instance"
EP = "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"

ET.register_namespace("w", W)
ET.register_namespace("r", R)
ET.register_namespace("dc", DC)
ET.register_namespace("dcterms", DCTERMS)
ET.register_namespace("cp", CP)
ET.register_namespace("xsi", XSI)
ET.register_namespace("", EP)


def qn(name: str) -> str:
    prefix, local = name.split(":", 1)
    return "{" + {"w": W, "r": R, "dc": DC, "dcterms": DCTERMS,
                   "cp": CP, "xsi": XSI}[prefix] + "}" + local


def elem(name: str, **attrs: str) -> ET.Element:
    node = ET.Element(qn(name))
    for key, value in attrs.items():
        node.set(qn(key), str(value))
    return node


def sub(parent: ET.Element, name: str, **attrs: str) -> ET.Element:
    node = elem(name, **attrs)
    parent.append(node)
    return node


FONT_FANGSONG = gongwen_fonts.FONT_FANGSONG
FONT_HEITI = gongwen_fonts.FONT_HEITI
FONT_KAITI = gongwen_fonts.FONT_KAITI
FONT_TITLE = gongwen_fonts.FONT_TITLE
FONT_LATIN = gongwen_fonts.FONT_LATIN

SIZE_TITLE = "44"  # 二号，22 pt
SIZE_BODY = "32"   # 三号，16 pt
SIZE_FOUR = "28"   # 四号，14 pt
LINE_BODY = "560"  # 28 pt, in twips


def normalize_text(text: str) -> str:
    """Use full-width Chinese punctuation for common ASCII punctuation."""
    replacements = {
        ",": "，", ":": "：", ";": "；", "?": "？", "!": "！",
        "(": "（", ")": "）", "[": "【", "]": "】",
    }
    return "".join(replacements.get(ch, ch) for ch in str(text))


def font_for_char(ch: str, chinese_font: str) -> str:
    return FONT_LATIN if re.match(r"[A-Za-z0-9]", ch) else chinese_font


def append_run(paragraph: ET.Element, text: str, chinese_font: str,
               size: str = SIZE_BODY, bold: bool = False) -> None:
    """Append one or more runs, switching to Times New Roman for ASCII."""
    if not text:
        return
    text = normalize_text(text)
    current_font = None
    current = []
    for char in text:
        wanted = font_for_char(char, chinese_font)
        if current_font is not None and wanted != current_font:
            _append_simple_run(paragraph, "".join(current), current_font,
                               size, bold)
            current = []
        current_font = wanted
        current.append(char)
    if current:
        _append_simple_run(paragraph, "".join(current), current_font,
                           size, bold)


def _append_simple_run(paragraph: ET.Element, text: str, font: str,
                       size: str, bold: bool) -> None:
    run = sub(paragraph, "w:r")
    rpr = sub(run, "w:rPr")
    sub(rpr, "w:rFonts", **{"w:ascii": font, "w:hAnsi": font,
                             "w:eastAsia": font, "w:cs": font,
                             "w:hint": "eastAsia"})
    if bold:
        sub(rpr, "w:b")
    sub(rpr, "w:sz", **{"w:val": size})
    sub(rpr, "w:szCs", **{"w:val": size})
    text_node = sub(run, "w:t")
    if text[:1].isspace() or text[-1:].isspace():
        text_node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    text_node.text = text


def paragraph_properties(*, first_line: bool = True, alignment: str = "both",
                         after: str = "0", before: str = "0",
                         keep_next: bool = False) -> ET.Element:
    ppr = elem("w:pPr")
    sub(ppr, "w:spacing", **{"w:before": before, "w:after": after,
                              "w:line": LINE_BODY, "w:lineRule": "exact"})
    if first_line:
        sub(ppr, "w:ind", **{"w:firstLineChars": "200", "w:firstLine": "634"})
    if alignment:
        sub(ppr, "w:jc", **{"w:val": alignment})
    if keep_next:
        sub(ppr, "w:keepNext")
        sub(ppr, "w:keepLines")
    return ppr


def make_paragraph(text_or_obj, kind: str = "body", *, inline_after=None,
                   first_line: bool | None = None) -> ET.Element:
    """Build a paragraph and apply the font appropriate to its semantic kind."""
    settings = {
        "title": (FONT_TITLE, SIZE_TITLE, "center", False, "560"),
        "subtitle": (FONT_KAITI, SIZE_BODY, "center", False, "0"),
        "lead": (FONT_FANGSONG, SIZE_BODY, "both", True, "0"),
        "body": (FONT_FANGSONG, SIZE_BODY, "both", True, "0"),
        "level1": (FONT_HEITI, SIZE_BODY, "both", True, "0"),
        "level2": (FONT_KAITI, SIZE_BODY, "both", True, "0"),
        "level3": (FONT_FANGSONG, SIZE_BODY, "both", True, "0"),
        "level4": (FONT_FANGSONG, SIZE_BODY, "both", True, "0"),
        "level5": (FONT_FANGSONG, SIZE_BODY, "both", True, "0"),
        "attachment": (FONT_HEITI, SIZE_BODY, "both", False, "560"),
        "signature": (FONT_FANGSONG, SIZE_BODY, "right", False, "0"),
    }
    font, size, alignment, default_indent, after = settings[kind]
    if first_line is None:
        first_line = default_indent
    p = elem("w:p")
    p.append(paragraph_properties(first_line=first_line, alignment=alignment,
                                  after=after, keep_next=kind.startswith("level")))

    if isinstance(text_or_obj, dict) and "runs" in text_or_obj:
        runs = text_or_obj["runs"]
    else:
        runs = [{"text": str(text_or_obj or ""), "bold": False}]
    for run in runs:
        append_run(p, str(run.get("text", "")), font, size,
                   bool(run.get("bold", False)))
    if inline_after is not None:
        append_run(p, str(inline_after), font, size, False)
    return p


def add_content_paragraphs(body: ET.Element, values, kind: str = "body") -> None:
    if not values:
        return
    if isinstance(values, (str, dict)):
        values = [values]
    for value in values:
        if isinstance(value, str) and "\n" in value:
            for line in value.splitlines():
                body.append(make_paragraph(line, kind))
        else:
            body.append(make_paragraph(value, kind))


def add_section(body: ET.Element, section: dict) -> None:
    if section.get("title"):
        body.append(make_paragraph(section["title"], "level1"))
    add_content_paragraphs(body, section.get("paragraphs"))
    for subsection in section.get("subsections", []) or []:
        if subsection.get("title"):
            body.append(make_paragraph(subsection["title"], "level2"))
        add_content_paragraphs(body, subsection.get("paragraphs"))
        for item in subsection.get("items", []) or []:
            add_item(body, item)
    for item in section.get("items", []) or []:
        add_item(body, item)


def add_item(body: ET.Element, item) -> None:
    if isinstance(item, str):
        body.append(make_paragraph(item, "level3"))
        return
    level = int(item.get("level", 3))
    kind = f"level{min(5, max(3, level))}"
    title = str(item.get("title", ""))
    text = item.get("text")
    if item.get("inline") and text is not None:
        if title and title[-1] not in "。！？；：.!?;:":
            title += "。"
        body.append(make_paragraph({"runs": [{"text": title, "bold": False}]},
                                   kind, inline_after=str(text)))
    else:
        if title:
            body.append(make_paragraph(title, kind))
        add_content_paragraphs(body, item.get("paragraphs"))
        if text is not None:
            add_content_paragraphs(body, [text])


def footer_xml(alignment: str, font_names=None) -> bytes:
    root = elem("w:ftr")
    p = sub(root, "w:p")
    p.append(paragraph_properties(first_line=False, alignment=alignment,
                                  after="0", before="0"))
    append_run(p, "— ", FONT_LATIN, SIZE_FOUR)
    run = sub(p, "w:r")
    rpr = sub(run, "w:rPr")
    sub(rpr, "w:rFonts", **{"w:ascii": FONT_LATIN, "w:hAnsi": FONT_LATIN,
                             "w:eastAsia": FONT_LATIN})
    sub(rpr, "w:sz", **{"w:val": SIZE_FOUR})
    sub(run, "w:fldChar", **{"w:fldCharType": "begin"})
    run = sub(p, "w:r")
    sub(run, "w:instrText").text = " PAGE "
    run = sub(p, "w:r")
    sub(run, "w:fldChar", **{"w:fldCharType": "separate"})
    append_run(p, "1", FONT_LATIN, SIZE_FOUR)
    run = sub(p, "w:r")
    sub(run, "w:fldChar", **{"w:fldCharType": "end"})
    append_run(p, " —", FONT_LATIN, SIZE_FOUR)
    return xml_bytes(root, font_names)


def styles_xml(font_names=None) -> bytes:
    root = elem("w:styles")
    defaults = sub(root, "w:docDefaults")
    rpr_default = sub(defaults, "w:rPrDefault")
    rpr = sub(rpr_default, "w:rPr")
    sub(rpr, "w:rFonts", **{"w:ascii": FONT_LATIN, "w:hAnsi": FONT_LATIN,
                             "w:eastAsia": FONT_FANGSONG, "w:cs": FONT_LATIN})
    sub(rpr, "w:sz", **{"w:val": SIZE_BODY})
    sub(rpr, "w:szCs", **{"w:val": SIZE_BODY})
    ppr_default = sub(defaults, "w:pPrDefault")
    ppr = sub(ppr_default, "w:pPr")
    sub(ppr, "w:spacing", **{"w:line": LINE_BODY, "w:lineRule": "exact"})
    normal = sub(root, "w:style", **{"w:type": "paragraph", "w:default": "1",
                                    "w:styleId": "Normal"})
    sub(normal, "w:name", **{"w:val": "Normal"})
    sub(normal, "w:qFormat")
    return xml_bytes(root, font_names)


def settings_xml() -> bytes:
    root = elem("w:settings")
    sub(root, "w:zoom", **{"w:percent": "100"})
    sub(root, "w:defaultTabStop", **{"w:val": "420"})
    sub(root, "w:evenAndOddHeaders")
    sub(root, "w:themeFontLang", **{"w:val": "en-US", "w:eastAsia": "zh-CN"})
    return xml_bytes(root)


def document_xml(data: dict, font_names=None) -> bytes:
    root = elem("w:document")
    body = sub(root, "w:body")
    title = data.get("title")
    if not title:
        raise ValueError("JSON must contain a non-empty 'title'")
    body.append(make_paragraph(title, "title"))
    if data.get("subtitle"):
        body.append(make_paragraph(data["subtitle"], "subtitle"))
    if data.get("lead"):
        body.append(make_paragraph(data["lead"], "lead"))
    add_content_paragraphs(body, data.get("body"))
    for section in data.get("sections", []) or []:
        if not isinstance(section, dict):
            raise ValueError("Each sections entry must be an object")
        add_section(body, section)
    if data.get("attachments"):
        body.append(make_paragraph("附件：", "attachment"))
        for attachment in data["attachments"]:
            if isinstance(attachment, str):
                body.append(make_paragraph(attachment, "body"))
            else:
                body.append(make_paragraph(attachment.get("title", ""), "body"))
                add_content_paragraphs(body, attachment.get("paragraphs"))
    signature = data.get("signature") or {}
    if signature.get("organization"):
        body.append(make_paragraph(signature["organization"], "signature"))
    if signature.get("date"):
        body.append(make_paragraph(signature["date"], "signature"))

    sect = sub(body, "w:sectPr")
    sub(sect, "w:footerReference", **{"w:type": "even", "r:id": "rIdFooterEven"})
    sub(sect, "w:footerReference", **{"w:type": "default", "r:id": "rIdFooterDefault"})
    sub(sect, "w:pgSz", **{"w:w": "11906", "w:h": "16838"})
    sub(sect, "w:pgMar", **{"w:top": "2098", "w:right": "1474",
                             "w:bottom": "1984", "w:left": "1587",
                             "w:header": "851", "w:footer": "1417",
                             "w:gutter": "0"})
    sub(sect, "w:cols", **{"w:space": "0"})
    sub(sect, "w:docGrid", **{"w:type": "linesAndChars", "w:linePitch": LINE_BODY})
    return xml_bytes(root, font_names)


def document_rels_xml() -> bytes:
    # Writer's DOCX importer expects the package parts to use a default namespace.
    root = ET.Element("Relationships", xmlns=REL)
    relationships = [
        ("rIdStyles", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles", "styles.xml"),
        ("rIdSettings", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings", "settings.xml"),
        ("rIdFooterEven", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer", "footer1.xml"),
        ("rIdFooterDefault", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer", "footer2.xml"),
    ]
    for rid, typ, target in relationships:
        ET.SubElement(root, "Relationship", Id=rid, Type=typ, Target=target)
    return xml_bytes(root)


def package_rels_xml() -> bytes:
    root = ET.Element("Relationships", xmlns=REL)
    values = [
        ("rIdDocument", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument", "word/document.xml"),
        ("rIdCore", "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "docProps/core.xml"),
        ("rIdApp", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties", "docProps/app.xml"),
    ]
    for rid, typ, target in values:
        ET.SubElement(root, "Relationship", Id=rid, Type=typ, Target=target)
    return xml_bytes(root)


def content_types_xml() -> bytes:
    root = ET.Element("Types", xmlns=CT)
    ET.SubElement(root, "Default", Extension="rels", ContentType="application/vnd.openxmlformats-package.relationships+xml")
    ET.SubElement(root, "Default", Extension="xml", ContentType="application/xml")
    overrides = {
        "/word/document.xml": "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml",
        "/word/styles.xml": "application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml",
        "/word/settings.xml": "application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml",
        "/word/footer1.xml": "application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml",
        "/word/footer2.xml": "application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml",
        "/docProps/core.xml": "application/vnd.openxmlformats-package.core-properties+xml",
        "/docProps/app.xml": "application/vnd.openxmlformats-officedocument.extended-properties+xml",
    }
    for part, typ in overrides.items():
        ET.SubElement(root, "Override", PartName=part, ContentType=typ)
    return xml_bytes(root)


def core_xml(title: str) -> bytes:
    root = elem("cp:coreProperties")
    sub(root, "dc:title").text = title
    sub(root, "dc:creator").text = "gongwen-docx"
    sub(root, "dcterms:created", **{"xsi:type": "dcterms:W3CDTF"}).text = "2026-01-01T00:00:00Z"
    return xml_bytes(root)


def app_xml() -> bytes:
    root = ET.Element("{" + EP + "}Properties")
    ET.SubElement(root, "{" + EP + "}Application").text = "gongwen-docx"
    return xml_bytes(root)


def xml_bytes(root: ET.Element, font_names=None) -> bytes:
    if font_names:
        slots = [qn("w:" + name) for name in ("ascii", "hAnsi", "eastAsia", "cs")]
        for fonts in root.iter(qn("w:rFonts")):
            for slot in slots:
                original = fonts.get(slot)
                if original in font_names:
                    fonts.set(slot, font_names[original])
    return b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + ET.tostring(root, encoding="utf-8")


def create_docx(data: dict, output: Path, *, font_names=None) -> None:
    if font_names is None:
        choices = gongwen_fonts.check_fonts()["fonts"]
        font_names = {required: choice["name"] for required, choice in choices.items()}
    parts = {
        "[Content_Types].xml": content_types_xml(),
        "_rels/.rels": package_rels_xml(),
        "word/document.xml": document_xml(data, font_names),
        "word/_rels/document.xml.rels": document_rels_xml(),
        "word/styles.xml": styles_xml(font_names),
        "word/settings.xml": settings_xml(),
        "word/footer1.xml": footer_xml("left", font_names),
        "word/footer2.xml": footer_xml("right", font_names),
        "docProps/core.xml": core_xml(str(data.get("title", "公文"))),
        "docProps/app.xml": app_xml(),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        for name, payload in parts.items():
            archive.writestr(name, payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="UTF-8 JSON content file")
    parser.add_argument("--output", required=True, type=Path, help="output .docx path")
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("top-level JSON value must be an object")
        create_docx(data, args.output)
    except (OSError, json.JSONDecodeError, ValueError, KeyError) as exc:
        print(f"gongwen-docx: {exc}", file=sys.stderr)
        return 2
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
