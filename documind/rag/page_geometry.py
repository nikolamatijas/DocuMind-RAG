"""Areas on a page, independent of the library that found them."""

import math
from dataclasses import dataclass
from itertools import pairwise


@dataclass(frozen=True)
class Box:
    """A rectangle in points, measured from the top left corner of the page."""

    left: float
    top: float
    right: float
    bottom: float

    @property
    def width(self) -> float:
        return self.right - self.left

    @property
    def height(self) -> float:
        return self.bottom - self.top


def covered_share(page: Box, boxes: list[Box]) -> float:
    """Return the share of the page, 0 to 1, covered by at least one box.

    Scans are often sliced into strips and layers. Overlaps count once, and strips add up.
    """
    clipped = [_clip(box, page) for box in boxes]
    visible = [box for box in clipped if box.width > 0 and box.height > 0]

    # Cut the page at every box edge, so each box spans a column fully or not at all.
    edges = sorted({edge for box in visible for edge in (box.left, box.right)})
    covered_area = 0.0
    for left, right in pairwise(edges):
        in_column = [box for box in visible if box.left <= left and box.right >= right]
        covered_area += (right - left) * _covered_height(in_column)
    return covered_area / (page.width * page.height)


def _clip(box: Box, page: Box) -> Box:
    """Cut off what is outside the page. A box fully outside gets no width or height."""
    return Box(
        left=max(box.left, page.left),
        top=max(box.top, page.top),
        right=min(box.right, page.right),
        bottom=min(box.bottom, page.bottom),
    )


def _covered_height(boxes: list[Box]) -> float:
    """Return the height covered by at least one box, going from top to bottom."""
    covered = 0.0
    reached = -math.inf
    for box in sorted(boxes, key=lambda box: box.top):
        if box.bottom > reached:
            covered += box.bottom - max(box.top, reached)
            reached = box.bottom
    return covered
