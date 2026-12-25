"""Finds ruled tables in a page image with OpenCV. No other module imports the library."""

from dataclasses import dataclass

import cv2
import numpy as np
from numpy.typing import NDArray
from PIL import Image

# In millimetres, so that they do not depend on the resolution.
_MIN_LINE_LENGTH = 7.0
_LINE_THICKENING = 0.6
_MIN_CELL_SIZE = 2.1
_SAME_EDGE_TOLERANCE = 1.7
_INK_NEIGHBOURHOOD = 2.6
# How much darker than its neighbourhood a dot must be, on a scale of 255.
_INK_CONTRAST = 15

# Stamps have ruled lines too, but they are narrower.
_MIN_PAGE_WIDTH_SHARE = 1 / 3
_MIN_RECTANGLE_SHARE = 0.8
# Below this, some cells were not found, and the text in them would be lost.
_MIN_COVERED_SHARE = 0.85

_MILLIMETRES_PER_INCH = 25.4


@dataclass(frozen=True)
class Box:
    """A rectangle in pixels. Right and bottom are just outside of it."""

    left: int
    top: int
    right: int
    bottom: int

    @property
    def area(self) -> int:
        return (self.right - self.left) * (self.bottom - self.top)


@dataclass(frozen=True)
class FoundTable:
    """Cells by row. A merged cell stands in its first place, and None in the others."""

    box: Box
    rows: tuple[tuple[Box | None, ...], ...]


def find_tables(image: Image.Image, dpi: int) -> list[FoundTable]:
    """Return tables from top to bottom. The page has to be upright.

    A table whose cells cannot all be found is left out, so it can be read as plain text.
    """
    lines = _find_lines(np.asarray(image.convert("L")), dpi)
    tables = []
    for box, _ in _connected_shapes(lines):
        if box.right - box.left < image.width * _MIN_PAGE_WIDTH_SHARE:
            continue
        cells = _find_cells(lines, box, dpi)
        if len(cells) < 2 or sum(cell.area for cell in cells) < box.area * _MIN_COVERED_SHARE:
            continue
        tables.append(FoundTable(box, _arrange(cells, _pixels(_SAME_EDGE_TOLERANCE, dpi))))
    return sorted(tables, key=lambda table: table.box.top)


def _find_lines(page: NDArray[np.uint8], dpi: int) -> NDArray[np.uint8]:
    """Return an image with only the long straight lines, a little thicker to join them."""
    ink = cv2.adaptiveThreshold(
        255 - page,
        255,
        cv2.ADAPTIVE_THRESH_MEAN_C,
        cv2.THRESH_BINARY,
        # OpenCV takes only odd sizes, so that there is a middle.
        _pixels(_INK_NEIGHBOURHOOD, dpi) | 1,
        -_INK_CONTRAST,
    )
    length = _pixels(_MIN_LINE_LENGTH, dpi)
    horizontal = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((1, length), np.uint8))
    vertical = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((length, 1), np.uint8))
    thickening = _pixels(_LINE_THICKENING, dpi)
    return cv2.dilate(horizontal | vertical, np.ones((thickening, thickening), np.uint8))


def _find_cells(lines: NDArray[np.uint8], table: Box, dpi: int) -> list[Box]:
    """Return the rectangles that the lines of the table enclose."""
    inside = lines[table.top : table.bottom, table.left : table.right]
    min_size = _pixels(_MIN_CELL_SIZE, dpi)
    return [
        Box(
            table.left + box.left,
            table.top + box.top,
            table.left + box.right,
            table.top + box.bottom,
        )
        for box, filled in _connected_shapes((inside == 0).astype(np.uint8))
        if min(box.right - box.left, box.bottom - box.top) >= min_size
        and filled >= box.area * _MIN_RECTANGLE_SHARE
    ]


def _connected_shapes(image: NDArray[np.uint8]) -> list[tuple[Box, int]]:
    """Return the box of every connected shape, with the number of its pixels."""
    _, _, shapes, _ = cv2.connectedComponentsWithStats(image, connectivity=4)
    # The first one is the background.
    return [
        (Box(left, top, left + width, top + height), filled)
        for left, top, width, height, filled in shapes[1:].tolist()
    ]


def _arrange(cells: list[Box], tolerance: int) -> tuple[tuple[Box | None, ...], ...]:
    """Place cells into rows and columns by their top and left edges."""
    tops = _distinct_edges([cell.top for cell in cells], tolerance)
    lefts = _distinct_edges([cell.left for cell in cells], tolerance)
    rows: list[list[Box | None]] = [[None] * len(lefts) for _ in tops]
    for cell in cells:
        rows[_nearest(tops, cell.top)][_nearest(lefts, cell.left)] = cell
    return tuple(tuple(row) for row in rows)


def _distinct_edges(positions: list[int], tolerance: int) -> list[int]:
    """Return one position for each group of edges that are meant to be the same line."""
    edges: list[int] = []
    for position in sorted(positions):
        if not edges or position - edges[-1] > tolerance:
            edges.append(position)
    return edges


def _nearest(edges: list[int], position: int) -> int:
    return min(range(len(edges)), key=lambda index: abs(edges[index] - position))


def _pixels(millimetres: float, dpi: int) -> int:
    return round(millimetres * dpi / _MILLIMETRES_PER_INCH)
