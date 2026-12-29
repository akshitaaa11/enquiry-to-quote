from pricing import Rates, calculate_quote
from reply import can_quote, draft_questions, draft_quote

FIELDS = {"quantity": 50, "material": "PLA", "colour": "black", "size": "5 cm", "deadline": "Friday"}


def test_complete_quote():
    text = draft_quote(FIELDS, calculate_quote(50, 1, 25, 1.5, Rates()))
    assert "Total: ₹5,687.50 (₹113.75 per piece)" in text
    assert "Requested deadline: Friday (to be confirmed)" in text
    assert "GST and delivery are not included." in text
    assert "?" not in text


def test_quote_asks_about_missing_optional_details():
    text = draft_quote({**FIELDS, "colour": None}, calculate_quote(50, 1, 25, 1.5, Rates()))
    assert "Which colour" in text and "Colour:" not in text


def test_rounded_piece_price_is_marked_as_approximate():
    text = draft_quote({**FIELDS, "quantity": 3}, calculate_quote(3, 1, 25, 1.5, Rates()))
    assert "(about ₹" in text


def test_questions_contain_no_price():
    fields = {**FIELDS, "quantity": None, "deadline": None}
    text = draft_questions(fields)
    assert not can_quote(fields)
    assert "How many pieces" in text and "When do you need it" in text
    assert "₹" not in text and "Which material" not in text
