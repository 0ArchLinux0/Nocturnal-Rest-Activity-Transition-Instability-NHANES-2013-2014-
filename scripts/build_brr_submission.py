#!/usr/bin/env python3
"""Build the Biological Rhythm Research submission DOCX files and figure assets."""
from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path

from PIL import Image
import numpy as np

from build_kan175_manuscript import render_docx

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "manuscript" / "submission" / "biological-rhythm-research"
FIGURES = ROOT / "outputs" / "figures"
TABLES = ROOT / "outputs" / "tables"


def add_page_break_before(path: Path, visible_text: str) -> None:
    """Add a page break before the unique paragraph whose visible text matches."""
    temporary = path.with_suffix(".tmp.docx")
    needle = f'<w:t xml:space="preserve">{visible_text}</w:t>'
    with zipfile.ZipFile(path) as source, zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as target:
        for entry in source.infolist():
            payload = source.read(entry.filename)
            if entry.filename == "word/document.xml":
                document = payload.decode("utf-8")
                text_at = document.find(needle)
                if text_at == -1:
                    raise RuntimeError(f"Could not find paragraph text {visible_text!r}")
                if document.find(needle, text_at + 1) != -1:
                    raise RuntimeError(f"Paragraph text {visible_text!r} is not unique")
                begin = document.rfind("<w:p>", 0, text_at)
                end = document.find("</w:p>", text_at) + len("</w:p>")
                if begin == -1 or end == -1:
                    raise RuntimeError(f"Could not locate enclosing paragraph for {visible_text!r}")
                paragraph = document[begin:end]
                style_match = re.search(r'(<w:pPr><w:pStyle w:val="[^"]+"/>)', paragraph)
                if not style_match:
                    raise RuntimeError(f"Paragraph {visible_text!r} has no paragraph style")
                replacement = style_match.group(1) + "<w:pageBreakBefore/>"
                paragraph = paragraph.replace(style_match.group(1), replacement, 1)
                document = document[:begin] + paragraph + document[end:]
                payload = document.encode("utf-8")
            target.writestr(entry, payload)
    temporary.replace(path)


def polish_tables(path: Path) -> None:
    """Keep table captions with tables, repeat header rows, and prevent row splits."""
    temporary = path.with_suffix(".tmp.docx")
    with zipfile.ZipFile(path) as source, zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as target:
        for entry in source.infolist():
            payload = source.read(entry.filename)
            if entry.filename == "word/document.xml":
                document = payload.decode("utf-8")

                def format_table(match: re.Match[str]) -> str:
                    table = match.group(0)
                    row_count = len(re.findall(r"<w:tr>.*?</w:tr>", table, re.DOTALL))
                    row_number = 0

                    def format_row(row_match: re.Match[str]) -> str:
                        nonlocal row_number
                        row = row_match.group(0)
                        keep_next = "<w:keepNext/>" if row_number < row_count - 1 else ""
                        if keep_next:
                            row = row.replace("<w:p>", f"<w:p><w:pPr>{keep_next}</w:pPr>")
                        row_properties = "<w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>" if row_number == 0 else "<w:trPr><w:cantSplit/></w:trPr>"
                        row = row.replace("<w:tr>", f"<w:tr>{row_properties}", 1)
                        row_number += 1
                        return row

                    return re.sub(r"<w:tr>.*?</w:tr>", format_row, table, flags=re.DOTALL)

                document = re.sub(r"<w:tbl>.*?</w:tbl>", format_table, document, flags=re.DOTALL)

                def keep_table_caption(match: re.Match[str]) -> str:
                    paragraph = match.group(1)
                    if "<w:pPr>" in paragraph:
                        paragraph = paragraph.replace("<w:pPr>", "<w:pPr><w:keepLines/><w:keepNext/>", 1)
                    else:
                        paragraph = "<w:pPr><w:keepLines/><w:keepNext/></w:pPr>" + paragraph
                    return f"<w:p>{paragraph}</w:p>{match.group(2)}"

                document = re.sub(
                    r"<w:p>((?:(?!</w:p>).)*)</w:p>(\s*<w:tbl>)",
                    keep_table_caption,
                    document,
                    flags=re.DOTALL,
                )
                payload = document.encode("utf-8")
            target.writestr(entry, payload)
    temporary.replace(path)


def export_tiff(source: Path, destination: Path) -> None:
    """Export a 600-dpi TIFF from the frozen PNG without changing visible pixels."""
    with Image.open(source) as image:
        rgb = image.convert("RGB")
        rgb.save(destination, format="TIFF", compression="tiff_lzw", dpi=(600, 600))
    with Image.open(source) as original, Image.open(destination) as exported:
        a = np.asarray(original.convert("RGB"))
        b = np.asarray(exported.convert("RGB"))
        if a.shape != b.shape or not np.array_equal(a, b):
            raise RuntimeError(f"TIFF pixel data changed for {source}")


def copy_exact(source: Path, destination: Path) -> None:
    shutil.copy2(source, destination)
    if source.read_bytes() != destination.read_bytes():
        raise RuntimeError(f"Copy is not byte-identical: {source}")


def main() -> None:
    PACKAGE.mkdir(parents=True, exist_ok=True)

    copy_exact(FIGURES / "roc_corrected_oof.png", PACKAGE / "Figure_1_ROC.png")
    copy_exact(FIGURES / "resolution_sensitivity_effect.png", PACKAGE / "Figure_2_Resolution.png")
    export_tiff(FIGURES / "roc_corrected_oof.png", PACKAGE / "Figure_1_ROC.tiff")
    export_tiff(FIGURES / "resolution_sensitivity_effect.png", PACKAGE / "Figure_2_Resolution.tiff")

    sources = {
        "Manuscript_BRR_FINAL.md": "Manuscript_BRR_FINAL.docx",
        "Title_Page_BRR.md": "Title_Page_BRR.docx",
        "Cover_Letter_BRR_FINAL.md": "Cover_Letter_BRR_FINAL.docx",
        "Abstract_BRR.md": "Abstract_BRR.docx",
        "Declarations_BRR.md": "Declarations_BRR.docx",
        "Supplementary_Tables_BRR_FINAL.md": "Supplementary_Tables_BRR_FINAL.docx",
    }
    for source_name, output_name in sources.items():
        source = PACKAGE / source_name
        output = PACKAGE / output_name
        render_docx(source.read_text(encoding="utf-8"), output, PACKAGE)
        polish_tables(output)
        if output_name == "Manuscript_BRR_FINAL.docx":
            for text in ("1. Introduction", "Declarations", "References"):
                add_page_break_before(output, text)

    copy_exact(TABLES / "table1_corrected.csv", PACKAGE / "Table_1_BRR.csv")
    copy_exact(TABLES / "table2_primary_corrected.csv", PACKAGE / "Table_2_BRR.csv")
    copy_exact(TABLES / "tableS1_survey_weighted.csv", PACKAGE / "Table_S1_BRR.csv")
    copy_exact(TABLES / "tableS2_resolution_sensitivity.csv", PACKAGE / "Table_S2_BRR.csv")

    print("Created:", *(name for name in sources.values()))
    print("Created: Figure_1_ROC.tiff, Figure_2_Resolution.tiff")
    print("Created: Table_1_BRR.csv, Table_2_BRR.csv, Table_S1_BRR.csv, Table_S2_BRR.csv")


if __name__ == "__main__":
    main()
