"""Builds small PDFs with invented text, so tests need no files."""

from io import BytesIO

import pypdfium2


def build_pdf(pages: list[list[str]]) -> bytes:
    """Return a PDF with one page per item; each item lists the lines of that page."""
    kids = " ".join(f"{4 + 2 * index} 0 R" for index in range(len(pages)))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    for index, lines in enumerate(pages):
        shown = " ".join(f"<{line.encode('ascii').hex()}> Tj T*" for line in lines)
        stream = f"BT /F1 12 Tf 14 TL 72 770 Td {shown} ET".encode()
        objects.append(
            (
                "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * index} 0 R >>"
            ).encode()
        )
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream")

    body = b"%PDF-1.4\n"
    offsets = []
    for number, item in enumerate(objects, start=1):
        offsets.append(len(body))
        body += f"{number} 0 obj\n".encode() + item + b"\nendobj\n"
    table = "".join(f"{offset:010d} 00000 n \n" for offset in offsets)
    size = len(objects) + 1
    return (
        body
        + (
            f"xref\n0 {size}\n0000000000 65535 f \n{table}"
            f"trailer << /Size {size} /Root 1 0 R >>\nstartxref\n{len(body)}\n%%EOF\n"
        ).encode()
    )


def make_scan(lines: list[str], turned_by: int = 0) -> bytes:
    """Return a PDF with one page that is only an image, turned counterclockwise."""
    page = pypdfium2.PdfDocument(build_pdf([lines]))[0]
    image = page.render(scale=300 / 72, grayscale=True).to_pil().rotate(turned_by, expand=True)
    output = BytesIO()
    image.save(output, format="PDF", resolution=300)
    return output.getvalue()
