"""Areas on a page, independent of the library that found them."""

from itertools import pairwise

# x0, top, x1, bottom
type Box = tuple[float, float, float, float]


def covered_share(page: Box, boxes: list[Box]) -> float:
    """Return the share of the page, 0 to 1, covered by at least one box.

    Scans are often sliced into strips and layers. Overlaps count once, and strips add up.
    """
    clipped = [
        (max(x0, page[0]), max(top, page[1]), min(x1, page[2]), min(bottom, page[3]))
        for x0, top, x1, bottom in boxes
    ]
    edges = sorted({x for x0, _, x1, _ in clipped if x0 < x1 for x in (x0, x1)})
    covered = 0.0
    for left, right in pairwise(edges):
        reached = page[1]
        for x0, top, x1, bottom in sorted(clipped, key=lambda box: box[1]):
            if x0 <= left and x1 >= right and bottom > max(top, reached):
                covered += (right - left) * (bottom - max(top, reached))
                reached = bottom
    return covered / ((page[2] - page[0]) * (page[3] - page[1]))
