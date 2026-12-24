"""Builds small PDFs with invented text, so tests need no files."""

# Letters outside ASCII get their own codes, named the way PDF fonts name them.
_GLYPHS = {"Č": "Ccaron", "č": "ccaron", "ć": "cacute", "š": "scaron", "ž": "zcaron", "đ": "dcroat"}
# A glyph name that says nothing about the letter, as in PDFs with a broken font.
UNMAPPED = "\ue000"
_GLYPHS[UNMAPPED] = "g1"
_CODES = {letter: 128 + index for index, letter in enumerate(_GLYPHS)}


# x, y, width and height in points, from the bottom left corner of a 595 x 842 page.
type ImageBox = tuple[int, int, int, int]


def build_pdf(
    pages: list[list[str]],
    images: dict[int, list[ImageBox]] | None = None,
    drawings: dict[int, bytes] | None = None,
) -> bytes:
    """Return a PDF with one page per item; each item lists the lines of that page.

    Images and drawings are given by page number, counted from 1.
    """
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
        for x, y, width, height in (images or {}).get(index + 1, []):
            stream += f" q {width} 0 0 {height} {x} {y} cm ".encode()
            stream += b"BI /W 1 /H 1 /CS /G /BPC 8 ID \x80 EI Q"
        stream += b" " + (drawings or {}).get(index + 1, b"")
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


def draw_table(rows: list[list[str]], top: int, shaded: bool = False) -> bytes:
    """Return a table with ruled lines, for the drawings of build_pdf.

    Shading puts a grey band behind the text, from one side of the cell to the other.
    """
    width, height = 150, 40
    shapes, texts = b"", b""
    for row_index, row in enumerate(rows):
        for column_index, cell in enumerate(row):
            x, y = 72 + column_index * width, top - (row_index + 1) * height
            if shaded:
                shapes += f"0.9 g {x} {y + 8} {width} 28 re f 0 g ".encode()
            shapes += f"{x} {y} {width} {height} re S ".encode()
            texts += f"BT /F1 12 Tf 14 TL {x + 5} {y + 25} Td ".encode()
            for line in cell.split("\n"):
                texts += b"<" + _encode(line).hex().encode() + b"> Tj T* "
            texts += b"ET "
    return shapes + texts


def _encode(line: str) -> bytes:
    return bytes(_CODES.get(character) or ord(character) for character in line)
