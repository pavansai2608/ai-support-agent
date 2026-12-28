"""Reads the text of a PDF page by page."""

import io

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from backend.rag.documents import Page
from backend.rag.errors import IngestError


def read_pdf(data: bytes, max_pages: int) -> list[Page]:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise IngestError("The PDF is password protected.")
        if len(reader.pages) > max_pages:
            raise IngestError(f"The PDF has more than {max_pages} pages.")
        pages = [
            Page(text=text.strip(), number=number)
            for number, page in enumerate(reader.pages, start=1)
            if (text := page.extract_text() or "").strip()
        ]
    except (PyPdfError, ValueError, KeyError) as error:
        raise IngestError("The file could not be read as a PDF.") from error
    if not pages:
        raise IngestError("The PDF has no text. Scanned images are not supported.")
    return pages
