#!/usr/bin/env python3
"""Fail-closed validation for the Biological Rhythm Research submission package."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "manuscript" / "submission" / "biological-rhythm-research"
FIGURES = ROOT / "outputs" / "figures"
TABLES = ROOT / "outputs" / "tables"
FREEZE = ROOT / "outputs" / "validation" / "reproducibility_freeze.json"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

REQUIRED = [
    "Manuscript_BRR_FINAL.md",
    "Manuscript_BRR_FINAL.docx",
    "Title_Page_BRR.docx",
    "Title_Page_BRR.md",
    "Cover_Letter_BRR_FINAL.docx",
    "Abstract_BRR.md",
    "Abstract_BRR.docx",
    "Declarations_BRR.md",
    "Declarations_BRR.docx",
    "Supplementary_Tables_BRR_FINAL.md",
    "Supplementary_Tables_BRR_FINAL.docx",
    "Figure_1_ROC.tiff",
    "Figure_2_Resolution.tiff",
    "Figure_1_ROC.png",
    "Figure_2_Resolution.png",
    "Table_1_BRR.csv",
    "Table_2_BRR.csv",
    "Table_S1_BRR.csv",
    "Table_S2_BRR.csv",
    "Journal_Requirements_BRR.md",
    "REFERENCE_VALIDATION_BRR.md",
    "reference_validation.json",
    "SUBMISSION_CHECKLIST.md",
    "PORTAL_COPYPASTE.md",
    "submission_manifest.json",
]

TITLE = "Nocturnal Rest-to-Activity Transition Dynamics and Depressive Symptoms in NHANES 2013-2014"
OLD_TITLE = "Nocturnal Rest-to-Activity Transition Dynamics and Depressive Symptoms: An Actigraphy Study of NHANES 2013–2014"
OLD_TITLE_PATTERNS = [OLD_TITLE, "An Actigraphy Study of NHANES"]
AFFILIATION = "School of Medicine, Sapporo Medical University, Sapporo, Japan"
AI_STATEMENT = (
    "OpenAI ChatGPT was used for language refinement and structural editing of author-prepared text. "
    "The version used for the final editing pass was GPT-5.6 Sol (accessed 5 November 2026). "
    "The author confirmed the originality and accuracy of the manuscript, verified the references, "
    "reviewed and edited all AI-assisted output, and checked the applicable terms of use and suitability "
    "of the tool for publication. The author takes full responsibility for the integrity and accuracy "
    "of the entire content."
)
OLD_AI_STATEMENT = (
    "During the preparation of this work, the author used OpenAI ChatGPT for language and structural editing. "
    "The author reviewed and edited the output and takes full responsibility for the content of the publication."
)
AI_POLICY_FIELDS = [
    "OpenAI ChatGPT was used for language refinement and structural editing of author-prepared text.",
    "GPT-5.6 Sol (accessed 5 November 2026)",
    "confirmed the originality and accuracy of the manuscript",
    "verified the references",
    "reviewed and edited all AI-assisted output",
    "checked the applicable terms of use and suitability of the tool for publication",
    "takes full responsibility for the integrity and accuracy of the entire content",
]
DATASET_URL = "https://wwwn.cdc.gov/nchs/nhanes/continuousnhanes/default.aspx?BeginYear=2013"
DATASET_NAME = "National Health and Nutrition Examination Survey (NHANES) 2013-2014"
DATASET_PROVIDER = "CDC / National Center for Health Statistics"
OLD_CORRESPONDING_EMAIL = "a25m080@sapmed.ac.jp"
CORRESPONDING_EMAIL = "bluebluerize900@gmail.com"
AYAKO_SUMI = "Ayako Sumi"
BASELINE_MAIN_SHA256 = "2c14a7e940f8e66e47dd0a0438e8f884eb04a36f2c5e5a7b451c287bd3e152d0"
BASELINE_ABSTRACT_SHA256 = "5dbb7eb93a56c4a1fd2f45b3be2b003564ac265c804fd0781cde2c230eee35a6"
FORBIDDEN = [
    r"Psychiatry Research",
    r"Department of Medicine",
    r"prespecified",
    r"pre-specified",
    r"desk reject",
    r"desk-reject",
    r"\bPSY-D\b",
    r"KAN-",
    r"clinical utility",
    r"screening tool",
    r"risk stratification",
    r"validated biomarker",
    r"native 1-minute",
    r"total sleep time",
    r"\bTST\b",
    r"Sleep_Medication",
    r"potential landscape",
    r"thermodynamic",
]
OBSOLETE = ["4422", "10.707", "9.105", "0.624", "0.643", "0.470"]
FROZEN_STRINGS = [
    "4,882",
    "N=4,508",
    "N=4,048",
    "β=10.1266279289",
    "β=5.7227824413",
    "β=5.8668977012",
    "0.0182405306",
    "0.613",
    "0.591",
    "0.632",
    "95% CI 7.35564–12.89762",
    "95% CI 2.47934–8.96622",
]
PAGE_COUNTS = {
    "Manuscript_BRR_FINAL.pdf": 13,
    "Title_Page_BRR.pdf": 1,
    "Cover_Letter_BRR_FINAL.pdf": 1,
    "Abstract_BRR.pdf": 1,
    "Declarations_BRR.pdf": 1,
    "Supplementary_Tables_BRR_FINAL.pdf": 1,
}


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def docx_text(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        root = ElementTree.fromstring(archive.read("word/document.xml"))
    paragraphs = []
    for paragraph in root.iter(f"{W}p"):
        text = "".join(node.text or "" for node in paragraph.iter(f"{W}t"))
        if text:
            paragraphs.append(text)
    return "\n".join(paragraphs)


def markdown_abstract() -> str:
    text = (PKG / "Manuscript_BRR_FINAL.md").read_text(encoding="utf-8")
    return normalize(re.search(r"## Abstract\n\n(.*?)\n\n", text, re.DOTALL).group(1))


def main_text() -> str:
    text = (PKG / "Manuscript_BRR_FINAL.md").read_text(encoding="utf-8")
    body = text.split("## 1. Introduction", 1)[1].split("## Declarations", 1)[0]
    lines = []
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith(("#", "|", "![")):
            continue
        if stripped.startswith("**Table") or stripped.startswith("**Figure"):
            continue
        lines.append(stripped)
    return normalize(re.sub(r"[*`]", "", " ".join(lines)))


def references() -> list[str]:
    text = (PKG / "Manuscript_BRR_FINAL.md").read_text(encoding="utf-8")
    section = text.split("## References", 1)[1].split("## Supplementary material", 1)[0]
    return [entry.strip() for entry in section.strip().split("\n\n") if entry.strip()]


def check_pdf(render_dir: Path) -> list[str]:
    errors = []
    for docx in sorted(PKG.glob("*.docx")):
        result = subprocess.run(
            ["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", str(render_dir), str(docx)],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            errors.append(f"LibreOffice conversion failed for {docx.name}: {result.stderr.strip()}")
    for pdf_name, expected in PAGE_COUNTS.items():
        pdf = render_dir / pdf_name
        if not pdf.is_file():
            errors.append(f"Missing rendered PDF: {pdf_name}")
            continue
        info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True)
        page_match = re.search(r"^Pages:\s+(\d+)$", info.stdout, re.MULTILINE)
        if not page_match or int(page_match.group(1)) != expected:
            errors.append(f"Unexpected page count for {pdf_name}: {page_match.group(1) if page_match else 'unknown'}")
    manuscript = render_dir / "Manuscript_BRR_FINAL.pdf"
    if manuscript.is_file():
        pages = []
        for page in range(1, 14):
            pages.append(subprocess.run(["pdftotext", "-f", str(page), "-l", str(page), "-layout", str(manuscript), "-"], capture_output=True, text=True).stdout)
        if "Abstract" not in pages[0] or "Nocturnal Rest-to-Activity" not in pages[0]:
            errors.append("Manuscript page 1 does not contain the title and abstract")
        if "1. Introduction" not in pages[1]:
            errors.append("Manuscript page 2 does not begin the Introduction")
        if "Table 1." not in pages[4]:
            errors.append("Table 1 caption is not intact on manuscript page 5")
        if "Table 2." not in pages[4] or "Model 2" not in pages[4]:
            errors.append("Table 2 is not intact on manuscript page 5")
        pdf_text = normalize(" ".join(pages))
        for pattern in FORBIDDEN:
            if re.search(pattern, pdf_text, re.I):
                errors.append(f"Rendered manuscript contains forbidden text: {pattern}")
    return errors


def main() -> int:
    errors: list[str] = []
    for name in REQUIRED:
        if not (PKG / name).is_file():
            errors.append(f"Missing required package file: {name}")

    manuscript = docx_text(PKG / "Manuscript_BRR_FINAL.docx")
    title_page = docx_text(PKG / "Title_Page_BRR.docx")
    cover = docx_text(PKG / "Cover_Letter_BRR_FINAL.docx")
    abstract_doc = docx_text(PKG / "Abstract_BRR.docx")
    declarations = docx_text(PKG / "Declarations_BRR.docx")
    supplement = docx_text(PKG / "Supplementary_Tables_BRR_FINAL.docx")
    portal = (PKG / "PORTAL_COPYPASTE.md").read_text(encoding="utf-8")

    # Frozen numerical values, at the precision used in the manuscript.
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    model1 = freeze["model_reproduction"]["model1"]
    model2 = freeze["model_reproduction"]["model2"]
    survey = freeze["model_reproduction"]["survey_model2"]
    roc = freeze["model_reproduction"]["oof_roc"]
    expected = {
        "cohort": freeze["p01_cache_provenance"]["cohort_N"],
        "model1_N": model1["N"],
        "model2_N": model2["N"],
        "model1_beta": f'{model1["beta_P01"]:.10f}',
        "model2_beta": f'{model2["beta_P01"]:.10f}',
        "survey_beta": f'{survey["beta_P01"]:.10f}',
        "delta": f'{roc["delta_AUC"]:.10f}',
    }
    if expected["cohort"] != 4882 or expected["model1_N"] != 4508 or expected["model2_N"] != 4048:
        errors.append(f"Unexpected frozen sample sizes: {expected}")
    if expected["model1_beta"] != "10.1266279289":
        errors.append(f"Unexpected Model 1 beta: {expected['model1_beta']}")
    if expected["model2_beta"] != "5.7227824413":
        errors.append(f"Unexpected Model 2 beta: {expected['model2_beta']}")
    if expected["survey_beta"] != "5.8668977012":
        errors.append(f"Unexpected survey beta: {expected['survey_beta']}")
    if expected["delta"] != "0.0182405306":
        errors.append(f"Unexpected AUC delta: {expected['delta']}")

    for value in FROZEN_STRINGS:
        if value not in manuscript:
            errors.append(f"Manuscript is missing frozen value: {value}")

    if normalize(markdown_abstract()) != normalize(abstract_doc.split("Abstract", 1)[1].split("Keywords:", 1)[0]):
        errors.append("Standalone abstract does not match the Markdown abstract")
    if normalize(markdown_abstract()) not in normalize(manuscript):
        errors.append("Manuscript abstract does not match the Markdown abstract")
    abstract_words = len(markdown_abstract().split())
    main_words = len(main_text().split())
    if abstract_words != 177:
        errors.append(f"Abstract word count is {abstract_words}, expected 177")
    if main_words != 3045:
        errors.append(f"Main-text word count is {main_words}, expected 3,045")
    if "177 words" not in title_page or "3,045 words" not in title_page:
        errors.append("Title page word counts are missing or inconsistent")

    main_sha256 = hashlib.sha256(main_text().encode()).hexdigest()
    abstract_sha256 = hashlib.sha256(markdown_abstract().encode()).hexdigest()
    if main_sha256 != BASELINE_MAIN_SHA256:
        errors.append(f"Main scientific text changed: {main_sha256}")
    if abstract_sha256 != BASELINE_ABSTRACT_SHA256:
        errors.append(f"Abstract body changed: {abstract_sha256}")

    if TITLE not in manuscript or TITLE not in title_page or TITLE not in cover or TITLE not in abstract_doc or TITLE not in portal:
        errors.append("Title is missing from one or more required documents")
    if AFFILIATION not in manuscript or AFFILIATION not in title_page or AFFILIATION not in cover:
        errors.append("Affiliation is missing from one or more required documents")
    if "0009-0002-5305-3491" not in manuscript or "0009-0002-5305-3491" not in title_page:
        errors.append("Expected corresponding-author ORCID is missing")
    email_sources = {
        "manuscript": manuscript,
        "title page": title_page,
        "cover letter": cover,
        "portal copy-paste sheet": portal,
        "title-page source": (PKG / "Title_Page_BRR.md").read_text(encoding="utf-8"),
        "submission checklist": (PKG / "SUBMISSION_CHECKLIST.md").read_text(encoding="utf-8"),
    }
    for name, text in email_sources.items():
        if CORRESPONDING_EMAIL not in text:
            errors.append(f"Expected corresponding-author email is missing from {name}")

    for name, text in {
        "manuscript": manuscript,
        "title page": title_page,
        "declarations": declarations,
        "portal copy-paste sheet": portal,
    }.items():
        if normalize(AI_STATEMENT) not in normalize(text):
            errors.append(f"Exact AI statement is missing from {name}")
        for field in AI_POLICY_FIELDS:
            if field not in normalize(text):
                errors.append(f"AI policy field missing from {name}: {field}")
    for name, text in {
        "manuscript": manuscript,
        "title page": title_page,
        "declarations": declarations,
        "portal copy-paste sheet": portal,
    }.items():
        if DATASET_URL not in text:
            errors.append(f"Official dataset URL is missing from {name}")
    for field in (DATASET_NAME, DATASET_PROVIDER, "None / not applicable"):
        if field not in portal:
            errors.append(f"Dataset metadata field missing from portal sheet: {field}")

    if "not a circadian phase, period, or amplitude measure" not in normalize(manuscript):
        errors.append("Manuscript lacks the explicit non-circadian P01 statement")

    refs = references()
    if len(refs) != 21:
        errors.append(f"Reference count is {len(refs)}, expected 21")
    for entry in refs:
        first = entry.split(" ")[0]
        if first.startswith("[CDC/NCHS]"):
            if "CDC/NCHS" not in manuscript:
                errors.append(f"Reference not cited: {entry[:60]}")
        elif first not in manuscript:
            errors.append(f"Reference first author not cited: {first} ({entry[:60]})")
    if re.search(r"\[\d+\]", manuscript):
        errors.append("Numbered in-text citation detected")

    old_title_hits = 0
    new_title_hits = 0
    ayako_sumi_hits = 0
    dataset_url_hits = 0
    old_corresponding_email_hits = 0
    new_corresponding_email_hits = 0
    for path in [PKG / name for name in REQUIRED if name.endswith((".md", ".docx"))]:
        text = docx_text(path) if path.suffix == ".docx" else path.read_text(encoding="utf-8")
        for pattern in FORBIDDEN:
            if re.search(pattern, text, re.I):
                errors.append(f"{path.name}: forbidden text {pattern}")
        for value in OBSOLETE:
            if re.search(rf"(?<![\d.]){re.escape(value)}(?![\d.])", text):
                errors.append(f"{path.name}: obsolete number {value}")
        for pattern in OLD_TITLE_PATTERNS:
            old_title_hits += len(re.findall(re.escape(pattern), text, re.I))
        new_title_hits += len(re.findall(re.escape(TITLE), text, re.I))
        ayako_sumi_hits += len(re.findall(re.escape(AYAKO_SUMI), text, re.I))
        dataset_url_hits += text.count(DATASET_URL)
        old_corresponding_email_hits += text.count(OLD_CORRESPONDING_EMAIL)
        new_corresponding_email_hits += text.count(CORRESPONDING_EMAIL)
        if normalize(OLD_AI_STATEMENT) in normalize(text):
            errors.append(f"{path.name}: obsolete AI statement is still present")
    if old_title_hits:
        errors.append(f"Old title is still present ({old_title_hits} hits)")
    if ayako_sumi_hits:
        errors.append(f"Unconfirmed named individual is still present ({ayako_sumi_hits} hits)")
    if dataset_url_hits == 0:
        errors.append("Official dataset URL is absent from the public package")
    portal_fields = [
        "TAYLOR_AND_FRANCIS_ACCOUNT_EMAIL=bluebluerize900@gmail.com",
        "CORRESPONDING_AUTHOR_EMAIL=bluebluerize900@gmail.com",
        "EMAIL_MATCH=PASS",
        "PORTAL_DRAFT=262645027",
        "PORTAL_ARTICLE_TYPE=Original Report",
        "SUBSCRIPTION_ROUTE=YES",
        "PAID_OA_SELECTED=NO",
        "APC_AUTHORIZED=NO",
    ]
    for field in portal_fields:
        if field not in portal:
            errors.append(f"Portal email/route metadata missing: {field}")

    # DOCX archive integrity, XML parsing, and embedded-image relationships.
    for docx in sorted(PKG.glob("*.docx")):
        try:
            with zipfile.ZipFile(docx) as archive:
                if archive.testzip() is not None:
                    errors.append(f"{docx.name}: ZIP CRC failure")
                for required in ("[Content_Types].xml", "_rels/.rels", "word/document.xml", "word/styles.xml", "word/_rels/document.xml.rels"):
                    if required not in archive.namelist():
                        errors.append(f"{docx.name}: missing part {required}")
                for entry in archive.namelist():
                    if entry.endswith((".xml", ".rels")):
                        ElementTree.fromstring(archive.read(entry))
        except (zipfile.BadZipFile, ElementTree.ParseError) as exc:
            errors.append(f"{docx.name}: DOCX integrity failure ({exc})")
    with zipfile.ZipFile(PKG / "Manuscript_BRR_FINAL.docx") as archive:
        root = ElementTree.fromstring(archive.read("word/document.xml"))
        drawing_count = len(root.findall(f".//{W}drawing"))
        if drawing_count != 2:
            errors.append(f"Manuscript embeds {drawing_count} figures, expected 2")

    # Figures: frozen PNG byte identity, TIFF 600 dpi and pixel equality.
    for png_name, source_name in [
        ("Figure_1_ROC.png", "roc_corrected_oof.png"),
        ("Figure_2_Resolution.png", "resolution_sensitivity_effect.png"),
    ]:
        if sha256(PKG / png_name) != sha256(FIGURES / source_name):
            errors.append(f"{png_name}: not byte-identical to the frozen figure")
    for tiff_name, png_name in [
        ("Figure_1_ROC.tiff", "Figure_1_ROC.png"),
        ("Figure_2_Resolution.tiff", "Figure_2_Resolution.png"),
    ]:
        with Image.open(PKG / tiff_name) as tiff, Image.open(PKG / png_name) as png:
            dpi = tiff.info.get("dpi", (0, 0))
            if not all(abs(float(value) - 600.0) < 0.01 for value in dpi):
                errors.append(f"{tiff_name}: DPI is {dpi}, expected 600")
            if not np.array_equal(np.asarray(tiff.convert("RGB")), np.asarray(png.convert("RGB"))):
                errors.append(f"{tiff_name}: pixel data do not match {png_name}")

    # Tables: frozen CSV byte identity.
    for package_name, source_name in [
        ("Table_1_BRR.csv", "table1_corrected.csv"),
        ("Table_2_BRR.csv", "table2_primary_corrected.csv"),
        ("Table_S1_BRR.csv", "tableS1_survey_weighted.csv"),
        ("Table_S2_BRR.csv", "tableS2_resolution_sensitivity.csv"),
    ]:
        if sha256(PKG / package_name) != sha256(TABLES / source_name):
            errors.append(f"{package_name}: not byte-identical to {source_name}")

    # Reference validation JSON.
    ref_json = json.loads((PKG / "reference_validation.json").read_text(encoding="utf-8"))
    if ref_json.get("reference_count") != 21 or len(ref_json.get("entries", [])) != 21:
        errors.append("reference_validation.json does not contain 21 entries")
    if ref_json.get("status") != "PASS":
        errors.append("reference_validation.json status is not PASS")

    # Manifest hashes must match every packaged file except the manifest itself.
    manifest = json.loads((PKG / "submission_manifest.json").read_text(encoding="utf-8"))
    manifest_text = (PKG / "submission_manifest.json").read_text(encoding="utf-8")
    old_corresponding_email_hits += manifest_text.count(OLD_CORRESPONDING_EMAIL)
    new_corresponding_email_hits += manifest_text.count(CORRESPONDING_EMAIL)
    if old_corresponding_email_hits:
        errors.append(f"Old corresponding-author email remains in package/manifest ({old_corresponding_email_hits} hits)")
    if new_corresponding_email_hits == 0:
        errors.append("New corresponding-author email is absent from the BRR package/manifest")
    if manifest.get("corresponding_email") != CORRESPONDING_EMAIL:
        errors.append("Manifest corresponding_email does not match the T&F account email")
    if manifest.get("portal", {}).get("account_email") != CORRESPONDING_EMAIL:
        errors.append("Manifest portal account email does not match the corresponding-author email")
    if manifest.get("portal", {}).get("email_match") is not True:
        errors.append("Manifest email_match is not true")
    manifest_files = {item["path"]: item for item in manifest.get("files", [])}
    package_files = {path.name for path in PKG.iterdir() if path.is_file() and path.name != "submission_manifest.json"}
    if set(manifest_files) != package_files:
        errors.append(f"Manifest file list mismatch: missing={sorted(package_files - set(manifest_files))}, extra={sorted(set(manifest_files) - package_files)}")
    for name, item in manifest_files.items():
        path = PKG / name
        if not path.is_file():
            continue
        if path.stat().st_size != item.get("bytes"):
            errors.append(f"Manifest byte size mismatch: {name}")
        if sha256(path) != item.get("sha256"):
            errors.append(f"Manifest SHA-256 mismatch: {name}")

    # Render DOCX files and inspect PDF text/page counts.
    with tempfile.TemporaryDirectory(prefix="brr-validate-", dir="/var/tmp/physics-lab/opencode") as temporary:
        errors.extend(check_pdf(Path(temporary)))

    if errors:
        print("BRR_VALIDATION=FAIL")
        for error in errors:
            print(f"ERROR: {error}")
        return 1

    print("BRR_VALIDATION=PASS")
    print(f"FROZEN_VALUES=PASS (N={expected['cohort']}; Model 1 N={expected['model1_N']}; Model 2 N={expected['model2_N']})")
    print(f"ABSTRACT_WORDS={abstract_words}")
    print(f"MAIN_TEXT_WORDS={main_words}")
    print(f"REFERENCES={len(refs)}")
    print(f"OLD_TITLE_HITS={old_title_hits}")
    print(f"NEW_TITLE_HITS={new_title_hits}")
    print(f"AYAKO_SUMI_PUBLIC_HITS={ayako_sumi_hits}")
    print(f"DATASET_URL_HITS={dataset_url_hits}")
    print(f"OLD_CORRESPONDING_EMAIL_HITS={old_corresponding_email_hits}")
    print(f"NEW_CORRESPONDING_EMAIL_HITS={new_corresponding_email_hits}")
    print("EMAIL_MATCH=PASS")
    print("AI_DECLARATION_POLICY_FIELDS=PASS")
    print("MAIN_SCIENTIFIC_TEXT_MATCH=EXACT")
    print("DOCX_INTEGRITY=PASS")
    print("PDF_RENDER=PASS")
    print("FIGURES=PASS (600 dpi TIFF; frozen PNG pixel match)")
    print("TABLES=PASS (byte-identical CSV)")
    print("FORBIDDEN_TEXT=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
