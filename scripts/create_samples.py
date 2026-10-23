import os
from pathlib import Path
import docx
from pypdf import PdfWriter
import io

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_contracts"
SAMPLE_DIR.mkdir(parents=True, exist_ok=True)

LEASE_TEXT = """RESIDENTIAL LEASE AGREEMENT
(STANDARD CONSUMER FORM)

PREAMBLE AND PARTIES
This Residential Lease Agreement ("Lease") is entered into on this 1st day of October, 2026, by and between Apex Heights Residential Properties LLC ("Landlord"), having an address at 500 Market Square, Suite 400, Metropolis, and Jordan Miller ("Tenant"). In consideration of the mutual covenants herein contained, the parties agree as follows:

SECTION 1. DEMISED PREMISES AND TERM OF LEASE
Landlord hereby leases to Tenant, and Tenant hereby leases from Landlord, the residential apartment known as Unit 4B, located at 100 Elm Street, Metropolis ("Premises"). The term of this Lease shall commence on November 1, 2026 ("Commencement Date"), and shall terminate at 11:59 PM on October 31, 2027 ("Termination Date"), comprising an initial fixed term of twelve (12) months.

SECTION 2. MONTHLY RENT AND PAYMENT SCHEDULE
Tenant agrees to pay Landlord a base monthly rent in the amount of Two Thousand Two Hundred Dollars ($2,200.00) ("Monthly Rent"). Rent is due on the 1st calendar day of each and every month during the term hereof. Rent must be submitted via Landlord's designated electronic payment portal or by certified cashier's check delivered to Landlord's management office.

SECTION 3. LATE CHARGES AND RETURNED CHECK FEES
If Landlord does not receive the full Monthly Rent by 11:59 PM on the 3rd calendar day of the month (providing a 2-day grace period), Tenant shall pay an immediate flat late fee of $150.00 or 10% of the delinquent amount, whichever is greater. Furthermore, a compounding daily late charge of $10.00 per day shall accrue for each subsequent day the rent remains unpaid. Any check returned for insufficient funds (NSF) shall incur a $60.00 administrative charge in addition to accrued late fees.

SECTION 4. SECURITY DEPOSIT AND REFUND TERMS
Upon the execution of this Lease, Tenant shall deposit with Landlord the sum of Three Thousand Five Hundred Dollars ($3,500.00) as a Security Deposit. The deposit shall be held in a non-interest-bearing account. Within forty-five (45) days after Tenant vacates and surrenders the Premises, Landlord shall return the remaining deposit balance. Landlord reserves the right to deduct sums for unpaid rent, repairs, professional carpet steam cleaning, repainting, and normal wear and tear resulting from occupancy.

SECTION 5. AUTOMATIC RENEWAL AND NON-RENEWAL NOTICE
Upon the expiration of the initial 12-month term, this Lease shall automatically renew for an additional consecutive twelve (12) month term, unless Tenant provides written notice of non-renewal to Landlord at least sixty (60) calendar days prior to the expiration date. In the event Tenant holds over and remains in possession of the Premises without Landlord's written authorization after the expiration of the term, Tenant shall pay holdover rent at the rate of 200% of the standard Monthly Rent.

SECTION 6. EARLY TERMINATION BY TENANT
Tenant may terminate this Lease prior to the natural expiration of the term only upon satisfying all of the following conditions: (a) Tenant must provide Landlord with at least sixty (60) days' prior written notice to vacate; (b) Tenant must pay an early termination fee equal to three (3) months' rent ($6,600.00); and (c) Tenant acknowledges that the full Security Deposit shall be forfeited upon early termination.

SECTION 7. LANDLORD ACCESS AND RIGHT OF ENTRY
Landlord, its building superintendents, and designated maintenance contractors shall have the right to enter the Premises to conduct inspections, perform necessary repairs, or exhibit the Premises to prospective purchasers or future tenants upon giving Tenant at least twelve (12) hours' prior telephone or electronic notice. In the event of an emergency, plumbing leak, fire condition, or suspected abandonment, Landlord may enter at any time without advance notice.

SECTION 8. TENANT LIABILITY AND RENTER'S INSURANCE
Tenant agrees to defend, indemnify, and hold harmless Landlord and its managing agents from and against all liabilities, claims, damages, and expenses arising out of any occurrence, injury, or loss within the Premises. Landlord shall not be liable for damage or loss to Tenant's personal property resulting from fire, theft, water leaks, or appliance failure. Tenant is required to maintain active renter's insurance with a minimum of $300,000 personal liability coverage throughout the entire tenancy.

SECTION 9. UTILITIES AND PREMISES CARE
Tenant shall be responsible for and directly pay for all electricity, cooking gas, internet, and cable services. Landlord shall provide municipal water, sewer services, and standard weekly trash collection. Tenant agrees to keep the Premises in clean condition, operate appliances properly, and maintain battery replacements in all smoke and carbon monoxide detectors.

SECTION 10. GOVERNING LAW AND SEVERABILITY
This Lease Agreement shall be governed by, construed, and enforced in accordance with the laws of the jurisdiction in which the Premises are located. If any provision or portion of this Lease is determined by a court of competent jurisdiction to be invalid or unenforceable, such determination shall not affect the validity or enforceability of the remaining provisions.
"""


def create_txt_sample():
    txt_path = SAMPLE_DIR / "sample_residential_lease.txt"
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(LEASE_TEXT)
    print(f"Created: {txt_path}")


def create_docx_sample():
    docx_path = SAMPLE_DIR / "sample_residential_lease.docx"
    doc = docx.Document()
    doc.add_heading("RESIDENTIAL LEASE AGREEMENT", level=0)
    doc.add_paragraph("STANDARD CONSUMER FORM - METROPOLIS")

    sections = LEASE_TEXT.strip().split("\n\n")
    for s in sections[1:]:
        lines = s.strip().split("\n")
        first_line = lines[0].strip()
        body = " ".join(lines[1:]) if len(lines) > 1 else ""

        if first_line.startswith("SECTION") or first_line.startswith("PREAMBLE"):
            doc.add_heading(first_line, level=1)
            if body:
                doc.add_paragraph(body)
        else:
            doc.add_paragraph(s.strip())

    doc.save(str(docx_path))
    print(f"Created: {docx_path}")


def create_pdf_sample():
    pdf_path = SAMPLE_DIR / "sample_residential_lease.pdf"
    # Simple multi-page text PDF generator using pypdf if available or pure python PDF generation
    # Let's create a valid PDF using pure python or standard PDF structures
    # A standard text PDF can be constructed cleanly:
    
    sections = [s.strip() for s in LEASE_TEXT.strip().split("\n\n") if s.strip()]
    pages_text = [
        # Page 1
        "\n\n".join(sections[:4]),
        # Page 2
        "\n\n".join(sections[4:7]),
        # Page 3
        "\n\n".join(sections[7:]),
    ]

    # Generate minimal valid text-based PDF
    # We will write a lightweight PDF writer function
    objects = []
    
    def add_object(content: bytes) -> int:
        objects.append(content)
        return len(objects)

    # We can use pypdf or write PDF objects directly
    page_obj_ids = []
    content_obj_ids = []

    for p_text in pages_text:
        # Format text into PDF stream
        escaped_lines = []
        for line in p_text.split("\n"):
            clean = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            escaped_lines.append(f"({clean}) '")
        stream_data = (
            "BT\n"
            "/F1 10 Tf\n"
            "50 750 Td\n"
            "14 TL\n" +
            "\n".join(escaped_lines) +
            "\nET\n"
        ).encode("latin-1", errors="replace")

        content_id = len(objects) + 1
        content_stream = f"<< /Length {len(stream_data)} >>\nstream\n".encode("latin-1") + stream_data + b"endstream"
        objects.append(content_stream)
        content_obj_ids.append(content_id)

    # Pages object will be created
    font_id = len(objects) + 1
    font_obj = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    objects.append(font_obj)

    pages_id = len(objects) + 1
    # Temporary placeholder for pages object
    objects.append(b"")

    for i in range(len(pages_text)):
        page_id = len(objects) + 1
        page_obj = f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {content_obj_ids[i]} 0 R >>".encode("latin-1")
        objects.append(page_obj)
        page_obj_ids.append(page_id)

    kids_str = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    pages_obj = f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_ids)} >>".encode("latin-1")
    objects[pages_id - 1] = pages_obj

    catalog_id = len(objects) + 1
    catalog_obj = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("latin-1")
    objects.append(catalog_obj)

    # Write PDF file
    with open(pdf_path, "wb") as f:
        f.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for i, obj in enumerate(objects, start=1):
            offsets.append(f.tell())
            f.write(f"{i} 0 obj\n".encode("latin-1"))
            f.write(obj)
            f.write(b"\nendobj\n")

        xref_pos = f.tell()
        f.write(b"xref\n")
        f.write(f"0 {len(objects) + 1}\n".encode("latin-1"))
        f.write(b"0000000000 65535 f \n")
        for off in offsets:
            f.write(f"{off:010d} 00000 n \n".encode("latin-1"))
        f.write(b"trailer\n")
        f.write(f"<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n".encode("latin-1"))
        f.write(b"startxref\n")
        f.write(f"{xref_pos}\n".encode("latin-1"))
        f.write(b"%%EOF\n")

    print(f"Created: {pdf_path}")


if __name__ == "__main__":
    create_txt_sample()
    create_docx_sample()
    create_pdf_sample()
