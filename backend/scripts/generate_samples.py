"""Generate 3 synthetic sample invoices in samples/invoices/:
1. invoice_clean.pdf - Valid GSTIN, valid arithmetic & tax
2. invoice_wrong_total.pdf - Wrong grand total (subtotal + tax != total)
3. invoice_invalid_gstin.pdf - Invalid vendor GSTIN format/checksum
"""

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet

ROOT_DIR = Path(__file__).resolve().parents[2]
SAMPLES_DIR = ROOT_DIR / "samples" / "invoices"


def _build_invoice_pdf(
    output_path: Path,
    *,
    invoice_number: str,
    invoice_date: str,
    due_date: str,
    vendor_name: str,
    vendor_gstin: str,
    vendor_address: str,
    buyer_name: str,
    buyer_gstin: str,
    place_of_supply: str,
    line_items: list[tuple[str, str, str, str, str, str]],
    subtotal: str,
    cgst: str,
    sgst: str,
    total_tax: str,
    total: str,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=40,
        bottomMargin=40,
    )
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("<b>TAX INVOICE</b>", styles["Title"]))
    story.append(Spacer(1, 12))

    header_lines = [
        f"<b>Invoice Number:</b> {invoice_number}",
        f"<b>Invoice Date:</b> {invoice_date}",
        f"<b>Due Date:</b> {due_date}",
        f"<b>Place of Supply:</b> {place_of_supply}",
        f"<b>Currency:</b> INR",
        "",
        f"<b>Vendor Name:</b> {vendor_name}",
        f"<b>Vendor GSTIN:</b> {vendor_gstin}",
        f"<b>Vendor Address:</b> {vendor_address}",
        "",
        f"<b>Buyer Name:</b> {buyer_name}",
        f"<b>Buyer GSTIN:</b> {buyer_gstin}",
    ]
    for line in header_lines:
        if line == "":
            story.append(Spacer(1, 8))
        else:
            story.append(Paragraph(line, styles["Normal"]))
    story.append(Spacer(1, 16))

    table_data = [
        ["Description", "HSN/SAC", "Qty", "Unit Price", "Tax Rate (%)", "Amount (INR)"],
        *line_items,
    ]
    item_table = Table(table_data, colWidths=[175, 65, 45, 75, 70, 85])
    item_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.75, colors.HexColor("#9ca3af")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(item_table)
    story.append(Spacer(1, 16))

    totals_lines = [
        f"<b>Subtotal (Taxable Value):</b> Rs {subtotal}",
        f"<b>CGST (9%):</b> Rs {cgst}",
        f"<b>SGST (9%):</b> Rs {sgst}",
        f"<b>Total Tax:</b> Rs {total_tax}",
        f"<b>Grand Total:</b> Rs {total}",
    ]
    for line in totals_lines:
        story.append(Paragraph(line, styles["Normal"]))

    doc.build(story)


def generate_all() -> list[Path]:
    created: list[Path] = []

    # 1. Clean invoice
    p1 = SAMPLES_DIR / "invoice_clean.pdf"
    _build_invoice_pdf(
        p1,
        invoice_number="INV-2026-001",
        invoice_date="15/10/2026",
        due_date="15/11/2026",
        vendor_name="Acme Office Supplies Pvt Ltd",
        vendor_gstin="27AABCU9603R1ZM",
        vendor_address="42 MG Road, Mumbai, Maharashtra 400001",
        buyer_name="Sunrise Tech Solutions Pvt Ltd",
        buyer_gstin="27AADCS0472N1Z1",
        place_of_supply="27-Maharashtra",
        line_items=[
            ("Ergonomic Office Chair", "94013000", "2", "5000.00", "18", "10000.00"),
            ("Standing Desk Converter", "94032090", "1", "8000.00", "18", "8000.00"),
        ],
        subtotal="18000.00",
        cgst="1620.00",
        sgst="1620.00",
        total_tax="3240.00",
        total="21240.00",
    )
    created.append(p1)

    # 2. Invoice with wrong total (subtotal 10000 + tax 1800 = 11800, but total is 11080.00)
    p2 = SAMPLES_DIR / "invoice_wrong_total.pdf"
    _build_invoice_pdf(
        p2,
        invoice_number="INV-2026-002",
        invoice_date="18/10/2026",
        due_date="18/11/2026",
        vendor_name="Metro Cloud Hosting Services LLP",
        vendor_gstin="29ABCDE1234F1Z5",
        vendor_address="12 Residency Road, Bengaluru, Karnataka 560025",
        buyer_name="Sunrise Tech Solutions Pvt Ltd",
        buyer_gstin="29AADCS0472N1Z1",
        place_of_supply="29-Karnataka",
        line_items=[
            ("Dedicated Cloud Server Plan", "998315", "1", "10000.00", "18", "10000.00"),
        ],
        subtotal="10000.00",
        cgst="900.00",
        sgst="900.00",
        total_tax="1800.00",
        total="11080.00",
    )
    created.append(p2)

    # 3. Invoice with invalid GSTIN
    p3 = SAMPLES_DIR / "invoice_invalid_gstin.pdf"
    _build_invoice_pdf(
        p3,
        invoice_number="INV-2026-003",
        invoice_date="20/10/2026",
        due_date="20/11/2026",
        vendor_name="Apex Stationery Traders",
        vendor_gstin="99INVALIDGSTIN1",
        vendor_address="88 Connaught Place, New Delhi 110001",
        buyer_name="Sunrise Tech Solutions Pvt Ltd",
        buyer_gstin="07AADCS0472N1Z1",
        place_of_supply="07-Delhi",
        line_items=[
            ("A4 Printer Paper Box (5 Reams)", "48025690", "4", "1250.00", "18", "5000.00"),
        ],
        subtotal="5000.00",
        cgst="450.00",
        sgst="450.00",
        total_tax="900.00",
        total="5900.00",
    )
    created.append(p3)

    return created


if __name__ == "__main__":
    paths = generate_all()
    for path in paths:
        print(f"Generated: {path}")

