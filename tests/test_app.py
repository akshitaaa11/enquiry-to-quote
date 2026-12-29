"""Drives the real app through Streamlit's test runner."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import extractor

ROOT = Path(__file__).parent.parent


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setattr(extractor, "load_settings", lambda: (None, None))
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception
    return app


def click(app, label):
    next(button for button in app.button if button.label == label).click()
    app.run()
    assert not app.exception


def set_value(app, kind, key, value):
    getattr(app, kind)(key=key).set_value(value).run()
    assert not app.exception


def total(app):
    return next((metric.value for metric in app.metric if metric.label == "Total"), None)


def draft(app):
    return app.text_area(key="reply_text").value


def test_complete_sample_gives_the_worked_example(app):
    click(app, "Saved sample: Complete")
    assert total(app) == "₹5,687.50"
    assert "₹5,687.50 (₹113.75 per piece)" in draft(app)
    assert [badge for badge in app.markdown if "Saved sample" in badge.value]


def test_missing_sample_asks_and_then_quotes_once_filled(app):
    click(app, "Saved sample: Missing details")
    assert total(app) is None
    assert "How many pieces" in draft(app) and "₹" not in draft(app)
    set_value(app, "number_input", "field_quantity", 50)
    set_value(app, "text_input", "field_material", "PLA")
    assert total(app) == "₹5,687.50"
    assert "When do you need it?" in draft(app)


def test_hinglish_sample_converts_cura_length(app):
    click(app, "Saved sample: Hinglish")
    assert app.number_input(key="plate_grams").value == pytest.approx(25.66)
    # 5 plates: material 128.30, machine 225, labour 400, failure 17.665, markup 30%
    assert total(app) == "₹1,002.25"
    set_value(app, "text_input", "field_material", "PLA")
    assert app.number_input(key="plate_grams").value == pytest.approx(25.05)
    set_value(app, "text_input", "field_material", "mystery")
    assert app.number_input(key="plate_grams").value is None
    assert total(app) is None


def test_quote_updates_with_rates_and_clearing_one_blocks_it(app):
    click(app, "Saved sample: Complete")
    set_value(app, "number_input", "rate_markup_percent", 0.0)
    assert total(app) == "₹4,375.00"
    assert "₹4,375.00" in draft(app)
    set_value(app, "number_input", "rate_markup_percent", None)
    assert total(app) is None


def test_manual_entry_without_a_key(app):
    app.text_area(key="message").set_value("50 please").run()
    click(app, "Extract details")
    assert any("by hand" in warning.value for warning in app.warning)
    set_value(app, "number_input", "field_quantity", 50)
    set_value(app, "text_input", "field_material", "PLA")
    set_value(app, "number_input", "pieces_per_plate", 1)
    set_value(app, "number_input", "plate_hours", 1.5)
    set_value(app, "number_input", "plate_grams", 25.0)
    assert total(app) == "₹5,687.50"


def test_sample_values_do_not_leak_into_a_new_message(app):
    click(app, "Saved sample: Complete")
    app.text_area(key="message").set_value("A different customer").run()
    click(app, "Extract details")
    assert app.number_input(key="field_quantity").value is None
    assert app.number_input(key="plate_grams").value is None
    assert total(app) is None


def test_failed_extraction_keeps_details_typed_for_the_same_message(app):
    app.text_area(key="message").set_value("Hello").run()
    set_value(app, "number_input", "field_quantity", 7)
    click(app, "Extract details")
    assert app.number_input(key="field_quantity").value == 7


def test_changing_the_order_withdraws_approval(app):
    click(app, "Saved sample: Complete")
    click(app, "Approve reply")
    assert app.code[0].value == draft(app)
    set_value(app, "number_input", "field_quantity", 60)
    assert not app.code
    assert "₹5,687.50" not in draft(app)


def test_start_over_clears_everything(app):
    click(app, "Saved sample: Hinglish")
    click(app, "Start over")
    assert app.text_area(key="message").value == ""
    assert app.number_input(key="field_quantity").value is None
    assert total(app) is None


def test_customer_html_is_escaped(app):
    from app import highlight

    html = highlight('<script>alert("x")</script> 50 pcs', {"quantity": "50 pcs"})
    assert "<script>" not in html and "<mark" in html
