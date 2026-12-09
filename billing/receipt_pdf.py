"""US14 – PDF receipt with ReportLab."""
from io import BytesIO

from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A5
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def render_receipt(payment) -> bytes:
    r = payment.reservation
    buf = BytesIO()
    pdf = canvas.Canvas(buf, pagesize=A5)
    width, height = A5
    pdf.setTitle(f"Reçu {payment.receipt_number}")
    pdf.setFillColor(colors.HexColor("#24394d"))
    pdf.rect(0, height - 28 * mm, width, 28 * mm, fill=1, stroke=0)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(12 * mm, height - 15 * mm, "Calma WorkSpace")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(12 * mm, height - 22 * mm, "Reçu de paiement")
    pdf.drawRightString(width - 12 * mm, height - 15 * mm, payment.receipt_number)

    start, end = timezone.localtime(r.start), timezone.localtime(r.end)
    rows = [
        ("Client", str(r.client)),
        ("Salle", f"{r.room} ({r.room.get_room_type_display()})"),
        ("Nature", r.get_reservation_type_display()),
        ("Créneau", f"{start:%d/%m/%Y} {start:%H:%M} – {end:%H:%M}"),
        ("Personnes", str(r.persons)),
        ("Tarif", r.get_pricing_mode_display()),
        ("Mode de paiement", payment.get_method_display()),
        ("Payé le", f"{timezone.localtime(payment.paid_at):%d/%m/%Y %H:%M}"),
        ("Encaissé par", str(payment.cashier)),
    ]
    pdf.setFillColor(colors.black)
    y = height - 42 * mm
    for label, value in rows:
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(12 * mm, y, label)
        pdf.setFont("Helvetica", 10)
        pdf.drawString(50 * mm, y, value)
        y -= 7 * mm
    pdf.setStrokeColor(colors.HexColor("#2e7d5b"))
    pdf.line(12 * mm, y, width - 12 * mm, y)
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(12 * mm, y - 10 * mm, "Montant payé")
    pdf.drawRightString(width - 12 * mm, y - 10 * mm, f"{payment.amount:.2f} DT".replace(".", ","))
    pdf.setFont("Helvetica-Oblique", 8)
    pdf.drawCentredString(width / 2, 10 * mm, "Merci de votre visite. Ce reçu fait foi de paiement.")
    pdf.showPage()
    pdf.save()
    return buf.getvalue()
