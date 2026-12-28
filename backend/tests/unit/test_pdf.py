import pytest
from fpdf import FPDF
from pypdf import PdfReader, PdfWriter

from backend.rag.errors import IngestError
from backend.rag.pdf import read_pdf


def make_pdf(*pages: str) -> bytes:
    pdf = FPDF()
    for text in pages:
        pdf.add_page()
        pdf.set_font("helvetica", size=12)
        pdf.multi_cell(0, 8, text)
    return bytes(pdf.output())


def test_reads_pages_with_their_numbers_and_skips_empty_ones():
    pages = read_pdf(make_pdf("first page", "", "third page"), max_pages=10)
    assert [(p.number, p.text) for p in pages] == [(1, "first page"), (3, "third page")]


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"%PDF-1.4 not really", "could not be read"),
        (make_pdf(""), "no text"),
        (make_pdf("a", "b", "c"), "more than 2 pages"),
    ],
)
def test_unusable_files_are_rejected_with_a_reason(data, message):
    with pytest.raises(IngestError, match=message):
        read_pdf(data, max_pages=2)


def test_password_protected_pdf_is_rejected(tmp_path):
    source = tmp_path / "plain.pdf"
    source.write_bytes(make_pdf("secret"))
    writer = PdfWriter()
    writer.append(PdfReader(source))
    writer.encrypt("pw")
    locked = tmp_path / "locked.pdf"
    writer.write(locked)
    with pytest.raises(IngestError, match="password"):
        read_pdf(locked.read_bytes(), max_pages=10)
