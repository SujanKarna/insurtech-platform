
from datetime import datetime, timezone
from pathlib import Path

import pymupdf
import pytest

from src.aub_rag.ingestion.extractor import extract_document
from src.aub_rag.models.provenance import DocumentProvenance


# --------------------------------------------------
# Test helpers
# --------------------------------------------------

def create_test_pdf(
    path: Path,
    include_text: bool = True,
) -> Path:
    """Create a small PDF for extraction tests."""

    pdf = pymupdf.open()

    page = pdf.new_page(width=595, height=842)

    if include_text:
        page.insert_text(
            (72, 72),
            "Hello world",
            fontname="helv",
            fontsize=12,
        )

        page.insert_text(
            (72, 110),
            "Bold heading",
            fontname="hebo",
            fontsize=14,
        )

        page.insert_text(
            (72, 150),
            "Italic text",
            fontname="heit",
            fontsize=12,
        )

    pdf.save(path)
    pdf.close()

    return path


def create_provenance(pdf_path: Path) -> DocumentProvenance:
    """Create provenance metadata for a test PDF."""

    return DocumentProvenance(
        source_url="https://example.com/test.pdf",
        file_path=pdf_path,
        file_name=pdf_path.name,
        file_size=pdf_path.stat().st_size,
        sha256="test-checksum",
        downloaded_at=datetime.now(timezone.utc),
    )


def get_all_spans(document):
    """Return all extracted spans across all pages."""

    return [
        span
        for page in document.pages
        for block in page.blocks
        for line in block.lines
        for span in line.spans
    ]


def get_all_text(document) -> str:
    """Combine extracted span text for convenient assertions."""

    return " ".join(
        span.text
        for span in get_all_spans(document)
    )


# --------------------------------------------------
# Successful extraction
# --------------------------------------------------

def test_extract_document_success(tmp_path):
    pdf_path = create_test_pdf(tmp_path / "test.pdf")
    provenance = create_provenance(pdf_path)

    document = extract_document(provenance)

    assert document.provenance == provenance
    assert len(document.pages) == 1

    extracted_text = get_all_text(document)

    assert "Hello world" in extracted_text
    assert "Bold heading" in extracted_text
    assert "Italic text" in extracted_text


# --------------------------------------------------
# Document and page structure
# --------------------------------------------------

def test_extract_document_preserves_page_numbers(tmp_path):
    pdf_path = tmp_path / "multipage.pdf"

    pdf = pymupdf.open()

    pdf.new_page()
    pdf.new_page()
    pdf.new_page()

    pdf.save(pdf_path)
    pdf.close()

    document = extract_document(
        create_provenance(pdf_path)
    )

    assert len(document.pages) == 3

    assert [
        page.page_number
        for page in document.pages
    ] == [1, 2, 3]


def test_extract_document_preserves_empty_pages(tmp_path):
    pdf_path = tmp_path / "empty_page.pdf"

    pdf = pymupdf.open()
    pdf.new_page()
    pdf.save(pdf_path)
    pdf.close()

    document = extract_document(
        create_provenance(pdf_path)
    )

    assert len(document.pages) == 1
    assert document.pages[0].page_number == 1
    assert document.pages[0].blocks == []


def test_extract_document_preserves_page_dimensions(tmp_path):
    pdf_path = tmp_path / "dimensions.pdf"

    pdf = pymupdf.open()
    pdf.new_page(width=595, height=842)
    pdf.save(pdf_path)
    pdf.close()

    document = extract_document(
        create_provenance(pdf_path)
    )

    page = document.pages[0]

    assert page.width == pytest.approx(595)
    assert page.height == pytest.approx(842)


# --------------------------------------------------
# Block, line, and span hierarchy
# --------------------------------------------------

def test_extract_document_preserves_text_hierarchy(tmp_path):
    pdf_path = create_test_pdf(tmp_path / "hierarchy.pdf")

    document = extract_document(
        create_provenance(pdf_path)
    )

    page = document.pages[0]

    assert len(page.blocks) > 0

    block = page.blocks[0]

    assert block.block_number == 0
    assert len(block.lines) > 0

    line = block.lines[0]

    assert line.line_number == 0
    assert len(line.spans) > 0

    span = line.spans[0]

    assert span.text
    assert span.font_name
    assert span.font_size > 0


# --------------------------------------------------
# Text and formatting metadata
# --------------------------------------------------

def test_extract_document_preserves_text(tmp_path):
    pdf_path = create_test_pdf(tmp_path / "text.pdf")

    document = extract_document(
        create_provenance(pdf_path)
    )

    extracted_text = get_all_text(document)

    assert "Hello world" in extracted_text


def test_extract_document_preserves_font_metadata(tmp_path):
    pdf_path = create_test_pdf(tmp_path / "fonts.pdf")

    document = extract_document(
        create_provenance(pdf_path)
    )

    spans = get_all_spans(document)

    normal_span = next(
        span for span in spans
        if "Hello world" in span.text
    )

    assert normal_span.font_name
    assert normal_span.font_size == pytest.approx(12)


def test_extract_document_detects_bold_text(tmp_path):
    pdf_path = create_test_pdf(tmp_path / "bold.pdf")

    document = extract_document(
        create_provenance(pdf_path)
    )

    bold_span = next(
        span for span in get_all_spans(document)
        if "Bold heading" in span.text
    )

    assert bold_span.is_bold is True


def test_extract_document_detects_italic_text(tmp_path):
    pdf_path = create_test_pdf(tmp_path / "italic.pdf")

    document = extract_document(
        create_provenance(pdf_path)
    )

    italic_span = next(
        span for span in get_all_spans(document)
        if "Italic text" in span.text
    )

    assert italic_span.is_italic is True


# --------------------------------------------------
# Bounding boxes
# --------------------------------------------------

def test_extract_document_preserves_bounding_boxes(tmp_path):
    pdf_path = create_test_pdf(tmp_path / "coordinates.pdf")

    document = extract_document(
        create_provenance(pdf_path)
    )

    page = document.pages[0]
    block = page.blocks[0]
    line = block.lines[0]
    span = line.spans[0]

    for element in (block, line, span):
        assert element.x0 < element.x1
        assert element.y0 < element.y1

    assert span.x0 > 0
    assert span.y0 > 0


# --------------------------------------------------
# Error handling
# --------------------------------------------------

def test_extract_document_raises_for_missing_file(tmp_path):
    missing_path = tmp_path / "missing.pdf"

    provenance = DocumentProvenance(
        source_url="https://example.com/missing.pdf",
        file_path=missing_path,
        file_name=missing_path.name,
        file_size=0,
        sha256="",
        downloaded_at=datetime.now(timezone.utc),
    )

    with pytest.raises(FileNotFoundError):
        extract_document(provenance)


def test_extract_document_rejects_invalid_pdf(tmp_path):
    pdf_path = tmp_path / "invalid.pdf"
    pdf_path.write_bytes(b"This is not a valid PDF")

    provenance = create_provenance(pdf_path)

    with pytest.raises(pymupdf.FileDataError):
        extract_document(provenance)


def test_extract_document_rejects_password_protected_pdf(tmp_path):
    pdf_path = tmp_path / "protected.pdf"

    pdf = pymupdf.open()
    pdf.new_page()

    pdf.save(
        pdf_path,
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner-secret",
        user_pw="user-secret",
    )

    pdf.close()

    provenance = create_provenance(pdf_path)

    with pytest.raises(
        ValueError,
        match="password-protected",
    ):
        extract_document(provenance)
