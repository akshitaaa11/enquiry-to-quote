"""Quote calculation. Plain arithmetic, no AI and no Streamlit."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True)
class Rates:
    """The shop's own rates. The defaults are sample values, not real prices."""

    filament_per_kg: float = 1000.0
    machine_per_hour: float = 30.0
    setup_fee: float = 200.0
    finishing_per_piece: float = 10.0
    failure_percent: float = 5.0
    markup_percent: float = 30.0


@dataclass(frozen=True)
class Quote:
    """Unrounded amounts. Round only for display, with `money`."""

    quantity: int
    plates: int
    material: Decimal
    machine: Decimal
    labour: Decimal
    failure_allowance: Decimal
    cost: Decimal
    markup: Decimal
    total: Decimal

    @property
    def per_piece(self) -> Decimal:
        return self.total / self.quantity


def _decimal(value) -> Decimal:
    return Decimal(str(value))


def calculate_quote(
    quantity: int,
    pieces_per_plate: int,
    grams_per_plate: float,
    hours_per_plate: float,
    rates: Rates,
) -> Quote:
    """Apply the formula in the README. Raises ValueError on unusable input."""
    for name, value in (("Quantity", quantity), ("Pieces per plate", pieces_per_plate)):
        if value < 1 or value != int(value):
            raise ValueError(f"{name} must be a whole number of at least 1.")
    if not grams_per_plate > 0:
        raise ValueError("Filament per plate must be more than 0.")
    if not hours_per_plate > 0:
        raise ValueError("Print time per plate must be more than 0.")
    if any(not value >= 0 for value in vars(rates).values()):
        raise ValueError("Rates cannot be negative.")

    quantity, pieces_per_plate = int(quantity), int(pieces_per_plate)
    plates = -(-quantity // pieces_per_plate)  # integer ceiling

    material = plates * _decimal(grams_per_plate) / 1000 * _decimal(rates.filament_per_kg)
    machine = plates * _decimal(hours_per_plate) * _decimal(rates.machine_per_hour)
    labour = _decimal(rates.setup_fee) + quantity * _decimal(rates.finishing_per_piece)
    failure = (material + machine) * _decimal(rates.failure_percent) / 100
    cost = material + machine + labour + failure
    markup = cost * _decimal(rates.markup_percent) / 100
    return Quote(quantity, plates, material, machine, labour, failure, cost, markup, cost + markup)


def round_money(amount: Decimal) -> Decimal:
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def money(amount: Decimal) -> str:
    return f"₹{round_money(amount):,}"
