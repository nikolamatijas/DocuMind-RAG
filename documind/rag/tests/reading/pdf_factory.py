"""Builds small PDFs with invented text, so tests need no files."""

from io import BytesIO

import pypdfium2

# Letters outside ASCII get their own codes, named the way PDF fonts name them.
_GLYPHS = {
    "Č": "Ccaron",
    "č": "ccaron",
    "ć": "cacute",
    "Š": "Scaron",
    "š": "scaron",
    "ž": "zcaron",
    "đ": "dcroat",
}
_CODES = {letter: 128 + index for index, letter in enumerate(_GLYPHS)}


def build_pdf(pages: list[list[str]]) -> bytes:
    """Return a PDF with one page per item; each item lists the lines of that page."""
    names = " ".join(f"/{name}" for name in _GLYPHS.values())
    kids = " ".join(f"{4 + 2 * index} 0 R" for index in range(len(pages)))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode(),
        (
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
            f"/Encoding << /Type /Encoding /Differences [128 {names}] >> >>"
        ).encode(),
    ]
    for index, lines in enumerate(pages):
        shown = b" ".join(b"<" + _encode(line).hex().encode() + b"> Tj T*" for line in lines)
        stream = b"BT /F1 12 Tf 14 TL 72 770 Td " + shown + b" ET"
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


def _encode(line: str) -> bytes:
    return bytes(_CODES.get(character) or ord(character) for character in line)
