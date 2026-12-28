"""Writes the synthetic business documents used for tests and evaluation.

    uv run python evals/make_synthetic_docs.py

Both businesses are invented. Nothing here describes a real company.
"""

from datetime import UTC, datetime
from pathlib import Path

from fpdf import FPDF

OUTPUT = Path(__file__).parent / "documents"

CLINIC = [
    (
        "Sunrise Family Clinic (synthetic): timings and location",
        "Sunrise Family Clinic is on Road Number 3, Kukatpally, Hyderabad, next to the metro "
        "station. The clinic is open Monday to Saturday from 9:00 AM to 8:00 PM. On Sunday it "
        "is open from 10:00 AM to 1:00 PM for emergencies only. The clinic is closed on public "
        "holidays. Two-wheeler parking is free for patients.",
    ),
    (
        "Consultation fees and doctors",
        "A general physician consultation costs Rs. 400. A paediatrician consultation costs "
        "Rs. 500. A dentist consultation costs Rs. 300. A follow-up visit within 7 days of the "
        "first visit is free. Dr. Anitha Rao is the paediatrician and sees children on Monday, "
        "Wednesday and Friday. Dr. Imran Shaik is the dentist and is available on Tuesday and "
        "Thursday evenings.",
    ),
    (
        "Appointments, cancellation and lab reports",
        "Appointments can be booked by phone, WhatsApp or the website. Please arrive 10 minutes "
        "early. You can cancel or move an appointment free of charge up to 2 hours before the "
        "time. A missed appointment without notice is charged Rs. 100 at the next visit. Blood "
        "test reports are ready within 24 hours and are sent on WhatsApp. The clinic accepts "
        "cash, UPI and debit cards. Health insurance claims are not processed at the clinic.",
    ),
]

SHOP = [
    (
        "Lakshmi Silks (synthetic): store and timings",
        "Lakshmi Silks is a saree and ethnic wear shop on Main Road, Vijayawada. The store is "
        "open every day from 10:00 AM to 9:30 PM. During the festival season it closes at "
        "10:30 PM. Blouse stitching is available and takes 4 working days.",
    ),
    (
        "Delivery and payment",
        "Home delivery within Vijayawada takes 1 to 2 days and is free for orders above "
        "Rs. 2000. Delivery to other cities in India takes 4 to 7 days and costs Rs. 120. We "
        "do not ship outside India. Payment can be made by UPI, card or cash on delivery. Cash "
        "on delivery is available only for orders below Rs. 10000.",
    ),
    (
        "Returns and exchange",
        "Unused items with the price tag can be exchanged within 7 days of purchase with the "
        "bill. Sarees that have been stitched with a fall or blouse cannot be returned. Sale "
        "items can be exchanged but not refunded. Refunds for online orders reach the original "
        "payment method within 5 to 7 working days.",
    ),
]


def write_pdf(path: Path, pages: list[tuple[str, str]]) -> None:
    pdf = FPDF()
    # A fixed date keeps the file identical between runs.
    pdf.creation_date = datetime(2026, 1, 1, tzinfo=UTC)
    for heading, body in pages:
        pdf.add_page()
        pdf.set_font("helvetica", style="B", size=15)
        pdf.multi_cell(0, 9, heading, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("helvetica", size=12)
        pdf.multi_cell(0, 7, body, new_x="LMARGIN", new_y="NEXT")
    pdf.output(str(path))


def main() -> None:
    OUTPUT.mkdir(exist_ok=True)
    write_pdf(OUTPUT / "synthetic_clinic.pdf", CLINIC)
    write_pdf(OUTPUT / "synthetic_clothing_shop.pdf", SHOP)


if __name__ == "__main__":
    main()
