import pytest

from documind.rag.page_geometry import Box, covered_share


@pytest.mark.parametrize(
    ("boxes", "expected"),
    [
        ([], 0),
        ([(0, 0, 10, 20)], 1),
        ([(0, 0, 10, 5), (0, 5, 10, 10), (0, 10, 10, 15)], 0.75),
        ([(0, 0, 10, 10), (0, 0, 10, 10), (0, 5, 5, 15)], 0.625),
        ([(-50, -50, 5, 100)], 0.5),
        ([(20, 0, 30, 20), (0, 30, 10, 40)], 0),
    ],
    ids=["none", "full", "strips add up", "overlap counts once", "clipped", "outside"],
)
def test_covered_share(boxes: list[tuple[float, float, float, float]], expected: float) -> None:
    assert covered_share(Box(0, 0, 10, 20), [Box(*box) for box in boxes]) == pytest.approx(expected)
