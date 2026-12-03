"""The bar code of the boleto, Interleaved 2 of 5 (spec 076, R7)."""

import re

import pytest

from ..infrastructure.rendering.interleaved_barcode import interleaved_2_of_5_svg


def bars(svg: str) -> list[tuple[int, int]]:
    return [(int(x), int(width)) for x, width in re.findall(r'<rect x="(\d+)" width="(\d+)"', svg)]


def test_the_first_digit_of_a_pair_is_in_the_bars_and_the_second_in_the_spaces() -> None:
    svg = interleaved_2_of_5_svg("12")

    start = [(0, 1), (2, 1)]
    pair = [(4, 3), (8, 1), (12, 1), (14, 1), (16, 3)]
    stop = [(22, 3), (26, 1)]
    assert bars(svg) == start + pair + stop
    assert 'viewBox="0 0 27 1"' in svg


def test_a_boleto_code_has_five_bars_per_pair_and_the_printed_size() -> None:
    svg = interleaved_2_of_5_svg("46196165100000120001110000000000001456876101")

    assert len(bars(svg)) == 2 + 22 * 5 + 2
    assert 'viewBox="0 0 405 1"' in svg
    assert 'width="103mm" height="13mm"' in svg


@pytest.mark.parametrize("digits", ["", "123", "12a4"])
def test_only_an_even_number_of_digits_can_be_drawn(digits: str) -> None:
    with pytest.raises(ValueError):
        _ = interleaved_2_of_5_svg(digits)
