from django.template.loader import render_to_string


def render_invoice_pdf(html: str) -> bytes:
    from weasyprint import HTML

    return HTML(string=html).write_pdf()


def create_invoice_pdf(booking) -> bytes:
    html = render_to_string("bookings/invoice.html", {"booking": booking})
    return render_invoice_pdf(html)
