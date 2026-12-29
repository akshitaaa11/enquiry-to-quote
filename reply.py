"""Draft reply templates. Every word is fixed or comes from reviewed fields."""

from pricing import Quote, money, round_money

# Without these there is no reliable price, so the reply asks instead of quoting.
REQUIRED_FOR_QUOTE = ("quantity", "material")

QUESTIONS = {
    "quantity": "How many pieces do you need?",
    "material": "Which material would you like (for example PLA, PETG or ABS)?",
    "colour": "Which colour would you like?",
    "size": "What size should each piece be?",
    "deadline": "When do you need it?",
}


def missing_fields(fields: dict) -> list[str]:
    return [name for name in QUESTIONS if not fields.get(name)]


def can_quote(fields: dict) -> bool:
    return all(fields.get(name) for name in REQUIRED_FOR_QUOTE)


def draft_questions(fields: dict) -> str:
    """Ask for everything that is missing. Contains no price."""
    questions = _bullets(QUESTIONS[name] for name in missing_fields(fields))
    return (
        "Hi,\n\nThank you for your enquiry. To prepare your quote, please let us know:\n\n"
        f"{questions}\n\nThank you."
    )


def draft_quote(fields: dict, quote: Quote) -> str:
    """Quote the order, and ask about any optional detail still missing."""
    labels = {
        "quantity": "Quantity",
        "material": "Material",
        "colour": "Colour",
        "size": "Size",
        "deadline": "Requested deadline",
    }
    details = []
    for name, label in labels.items():
        if fields.get(name):
            suffix = " (to be confirmed)" if name == "deadline" else ""
            details.append(f"{label}: {fields[name]}{suffix}")

    per_piece = round_money(quote.per_piece)
    exact = per_piece * quote.quantity == round_money(quote.total)
    each = f"{'' if exact else 'about '}{money(per_piece)} per piece"

    text = (
        "Hi,\n\nThank you for your enquiry. Here is your quote:\n\n"
        f"{_bullets(details)}\n\n"
        f"Total: {money(quote.total)} ({each})\n"
        "GST and delivery are not included.\n\n"
    )
    missing = missing_fields(fields)
    if missing:
        text += f"Please also confirm:\n\n{_bullets(QUESTIONS[name] for name in missing)}\n\n"
        return text + "Once we have these details, we can confirm the order. Thank you."
    return text + "Please reply to confirm if you would like to go ahead. Thank you."


def _bullets(lines) -> str:
    return "\n".join(f"- {line}" for line in lines)
