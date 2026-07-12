"""Bronze extraction: parse PDF pages and preserve raw output.

PyMuPDF supplies page text and hyperlinks; pdfplumber supplies table
text where it can parse one. Raw output is never discarded — it is
written to data/bronze/{upload_id}/ and persisted as document_pages.
"""
import json

import fitz  # PyMuPDF
import pdfplumber

from app.config import settings


def extract_pages(pdf_path: str, upload_id: int) -> list[dict]:
    pages: list[dict] = []

    doc = fitz.open(pdf_path)
    try:
        for i, page in enumerate(doc):
            warnings: list[str] = []
            text = page.get_text("text") or ""
            if not text.strip():
                warnings.append("empty page text")
            links = [l.get("uri") for l in page.get_links() if l.get("uri")]
            pages.append(
                {
                    "page_number": i + 1,
                    "raw_text": text,
                    "table_text": None,
                    "hyperlinks": links,
                    "warnings": warnings,
                }
            )
    finally:
        doc.close()

    try:
        with pdfplumber.open(pdf_path) as pdf:
            for i, page in enumerate(pdf.pages):
                if i >= len(pages):
                    break
                tables = page.extract_tables() or []
                rendered: list[str] = []
                for table in tables:
                    rows = [
                        " | ".join((cell or "").strip() for cell in row)
                        for row in table
                        if row
                    ]
                    if rows:
                        rendered.append("\n".join(rows))
                if rendered:
                    pages[i]["table_text"] = "\n\n".join(rendered)
    except Exception as exc:  # table extraction is best-effort
        for page in pages:
            page["warnings"].append(f"pdfplumber tables unavailable: {exc}")

    _write_bronze(upload_id, pages)
    return pages


def _write_bronze(upload_id: int, pages: list[dict]) -> None:
    bronze = settings.bronze_dir / str(upload_id)
    bronze.mkdir(parents=True, exist_ok=True)
    for page in pages:
        (bronze / f"page_{page['page_number']:04d}.txt").write_text(
            page["raw_text"], encoding="utf-8"
        )
    (bronze / "pages.json").write_text(
        json.dumps(pages, ensure_ascii=False, indent=2), encoding="utf-8"
    )
