"""Interleaved 2 of 5, the symbology of the bar code of a Brazilian boleto, drawn as inline SVG (spec 076).

Each pair of digits is five bars and five spaces: the first digit sets the width of the bars and the second the width of
the spaces. A digit has two wide elements and three narrow ones.
"""

from django.utils.safestring import SafeString, mark_safe

NARROW = 1
WIDE = 3
# Per digit, which of its five elements are wide ("w") or narrow ("n").
DIGIT_PATTERNS = ("nnwwn", "wnnnw", "nwnnw", "wwnnn", "nnwnw", "wnwnn", "nwwnn", "nnnww", "wnnwn", "nwnwn")
# Element widths, alternating bar and space, starting with a bar.
START = (NARROW, NARROW, NARROW, NARROW)
STOP = (WIDE, NARROW, NARROW)
# The size printed on a boleto (FEBRABAN).
PRINTED_WIDTH = "103mm"
PRINTED_HEIGHT = "13mm"


def interleaved_2_of_5_svg(digits: str) -> SafeString:
    """The bar code of an even number of digits; the markup holds only numbers computed here."""
    if not digits or len(digits) % 2 or not digits.isdecimal():
        raise ValueError("Interleaved 2 of 5 draws an even number of digits.")
    rectangles: list[str] = []
    position = 0
    for index, width in enumerate(_element_widths(digits)):
        is_bar = index % 2 == 0
        if is_bar:
            rectangles.append(f'<rect x="{position}" width="{width}" height="1"/>')
        position += width
    return mark_safe(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{PRINTED_WIDTH}" height="{PRINTED_HEIGHT}" '
        f'viewBox="0 0 {position} 1" preserveAspectRatio="none">{"".join(rectangles)}</svg>'
    )


def _element_widths(digits: str) -> list[int]:
    widths = list(START)
    for first, second in zip(digits[::2], digits[1::2]):
        for bar, space in zip(DIGIT_PATTERNS[int(first)], DIGIT_PATTERNS[int(second)]):
            widths += [_width(bar), _width(space)]
    return widths + list(STOP)


def _width(element: str) -> int:
    return WIDE if element == "w" else NARROW
