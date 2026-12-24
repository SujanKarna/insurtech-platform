
import pymupdf

from src.aub_rag.models.provenance import DocumentProvenance
from src.aub_rag.models.raw_block import RawBlock
from src.aub_rag.models.raw_document import RawDocument
from src.aub_rag.models.raw_line import RawLine
from src.aub_rag.models.raw_page import RawPage
from src.aub_rag.models.raw_span import RawSpan


def extract_document(
    provenance: DocumentProvenance,
) -> RawDocument:
    """
    Extract the raw structural content of a PDF document.

    Preserves the following hierarchy:

        Document
          └── Page
                └── Block
                      └── Line
                            └── Span

    The extractor preserves text, positional information,
    and basic font formatting.

    No text normalization, semantic classification,
    or chunking is performed.
    """

    pdf_path = provenance.file_path

    if not pdf_path.is_file():
        raise FileNotFoundError(
            f"Source PDF does not exist or is not a file: {pdf_path}"
        )

    document = RawDocument(
        provenance=provenance
    )

    with pymupdf.open(pdf_path) as pdf:

        if pdf.needs_pass:
            raise ValueError(
                f"PDF is password-protected: {pdf_path}"
            )

        if pdf.page_count == 0:
            raise ValueError(
                f"PDF contains no pages: {pdf_path}"
            )

        for page_index, pdf_page in enumerate(pdf):

            page = RawPage(
                page_number=page_index + 1,
                width=pdf_page.rect.width,
                height=pdf_page.rect.height,
            )

            # Extract the original PDF text structure.
            page_data = pdf_page.get_text("dict")

            for block_number, block_data in enumerate(
                page_data.get("blocks", [])
            ):

                # Ignore image and other non-text blocks.
                if block_data.get("type") != 0:
                    continue

                block_bbox = block_data["bbox"]

                raw_block = RawBlock(
                    block_number=block_number,
                    x0=block_bbox[0],
                    y0=block_bbox[1],
                    x1=block_bbox[2],
                    y1=block_bbox[3],
                )

                for line_number, line_data in enumerate(
                    block_data.get("lines", [])
                ):

                    line_bbox = line_data["bbox"]

                    raw_line = RawLine(
                        line_number=line_number,
                        x0=line_bbox[0],
                        y0=line_bbox[1],
                        x1=line_bbox[2],
                        y1=line_bbox[3],
                    )

                    for span_data in line_data.get("spans", []):

                        text = span_data.get("text", "")

                        # Ignore empty spans but preserve whitespace.
                        if not text:
                            continue

                        span_bbox = span_data["bbox"]
                        font_name = span_data.get("font", "")
                        font_size = span_data.get("size", 0.0)
                        flags = span_data.get("flags", 0)

                        raw_span = RawSpan(
                            text=text,
                            x0=span_bbox[0],
                            y0=span_bbox[1],
                            x1=span_bbox[2],
                            y1=span_bbox[3],
                            font_name=font_name,
                            font_size=font_size,
                            is_bold=_is_bold(flags, font_name),
                            is_italic=_is_italic(flags, font_name),
                        )

                        raw_line.spans.append(raw_span)

                    # Keep only lines containing text spans.
                    if raw_line.spans:
                        raw_block.lines.append(raw_line)

                # Keep only blocks containing text lines.
                if raw_block.lines:
                    page.blocks.append(raw_block)

            # Preserve every page, including pages without text.
            document.pages.append(page)

    return document


def _is_bold(
    flags: int,
    font_name: str,
) -> bool:
    """Determine whether a text span uses bold formatting."""

    return (
        bool(flags & pymupdf.TEXT_FONT_BOLD)
        or "bold" in font_name.lower()
    )


def _is_italic(
    flags: int,
    font_name: str,
) -> bool:
    """Determine whether a text span uses italic formatting."""

    return (
        bool(flags & pymupdf.TEXT_FONT_ITALIC)
        or "italic" in font_name.lower()
    )
