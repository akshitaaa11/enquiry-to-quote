from decimal import Decimal

import pytest

from pricing import Rates, calculate_quote, money


def test_worked_example():
    quote = calculate_quote(50, 1, 25, 1.5, Rates())
    assert quote.material == Decimal("1250")
    assert quote.machine == Decimal("2250")
    assert quote.labour == Decimal("700")
    assert quote.failure_allowance == Decimal("175")
    assert quote.cost == Decimal("4375")
    assert quote.markup == Decimal("1312.50")
    assert quote.total == Decimal("5687.50")
    assert quote.per_piece == Decimal("113.75")


@pytest.mark.parametrize("quantity, per_plate, plates", [(1, 4, 1), (4, 4, 1), (5, 4, 2), (50, 1, 50)])
def test_plates_round_up(quantity, per_plate, plates):
    assert calculate_quote(quantity, per_plate, 10, 1, Rates()).plates == plates


@pytest.mark.parametrize(
    "inputs", [(0, 1, 25, 1.5), (2.5, 1, 25, 1.5), (5, 0, 25, 1.5), (5, 1, 0, 1.5), (5, 1, 25, 0), (5, 1, float("nan"), 1)]
)
def test_unusable_inputs_are_rejected(inputs):
    with pytest.raises(ValueError):
        calculate_quote(*inputs, Rates())


def test_negative_rate_is_rejected():
    with pytest.raises(ValueError):
        calculate_quote(5, 1, 25, 1.5, Rates(markup_percent=-1))


def test_money_rounds_half_up():
    assert money(Decimal("1234.565")) == "₹1,234.57"
