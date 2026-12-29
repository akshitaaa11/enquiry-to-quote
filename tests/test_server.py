from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import server
from extractor import ExtractionError, check_evidence

SAMPLES = Path(__file__).parent.parent / "samples"
client = TestClient(server.app)


@pytest.fixture(autouse=True)
def no_key(monkeypatch):
    monkeypatch.setattr(server, "load_settings", lambda: (None, None))


def order(**changes):
    """The README's worked example, with optional changes per section."""
    body = {
        "fields": {"quantity": 50, "material": "PLA", "colour": "black", "size": "5 cm", "deadline": "Friday"},
        "plate": {"pieces": 1, "hours": 1.5, "grams": 25},
        "rates": client.get("/api/config").json()["rates"],
    }
    for section, values in changes.items():
        body[section] = {**body[section], **values}
    return body


def quote(**changes):
    response = client.post("/api/quote", json=order(**changes))
    assert response.status_code == 200
    return response.json()


def test_worked_example():
    result = quote()
    assert result["quote"]["amounts"]["total"] == "₹5,687.50"
    assert result["quote"]["per_piece"] == "₹113.75"
    assert "₹5,687.50 (₹113.75 per piece)" in result["draft"]


def test_shares_add_up_to_the_total():
    shares = quote()["quote"]["shares"]
    parts = ("material", "machine", "labour", "failure_allowance", "markup")
    assert sum(shares[name] for name in parts) == pytest.approx(1)


def test_missing_order_details_give_questions_and_no_price():
    result = quote(fields={"quantity": None, "material": "  "})
    assert result["needed"] == ["quantity", "material"] and result["quote"] is None
    assert "How many pieces" in result["draft"] and "₹" not in result["draft"]


def test_missing_shop_values_are_named():
    result = quote(plate={"grams": None, "hours": 0}, rates={"setup_fee": None})
    assert result["needed"] == ["hours", "grams", "setup_fee"]
    assert result["draft"] is None


def test_zero_rates_are_allowed():
    rates = dict.fromkeys(order()["rates"], 0)
    assert quote(rates=rates)["quote"]["amounts"]["total"] == "₹0.00"


@pytest.mark.parametrize("changes", [{"rates": {"setup_fee": -1}}, {"fields": {"quantity": 0}}, {"plate": {"hours": "x"}}])
def test_invalid_values_are_refused(changes):
    assert client.post("/api/quote", json=order(**changes)).status_code == 422


def test_samples_need_no_key():
    config = client.get("/api/config").json()
    assert config["ai_ready"] is False
    assert [sample["name"] for sample in config["samples"]] == ["Complete", "Missing details", "Hinglish"]
    assert config["samples"][0]["gcode"]["grams"] == 25


def test_extract_without_a_key_explains_itself():
    result = client.post("/api/extract", json={"message": "50 pcs"}).json()
    assert result["fields"] is None and "No Groq key" in result["error"]


def test_extract_failure_and_success(monkeypatch):
    def fail(*args):
        raise ExtractionError("The Groq usage limit was reached.")

    monkeypatch.setattr(server, "extract", fail)
    assert client.post("/api/extract", json={"message": "x"}).json()["error"] == "The Groq usage limit was reached."
    raw = {"quantity": {"value": 50, "evidence": "50 pcs"}, "colour": {"value": "red", "evidence": "red"}}
    monkeypatch.setattr(server, "extract", lambda message, *settings: check_evidence(raw, message))
    fields = client.post("/api/extract", json={"message": "need 50 pcs"}).json()["fields"]
    assert fields["quantity"]["value"] == 50 and fields["colour"]["value"] is None


@pytest.mark.parametrize("name, slicer", [("prusaslicer_sample.gcode", "PrusaSlicer"), ("cura_sample.gcode", "Cura")])
def test_gcode_upload(name, slicer):
    result = client.post("/api/gcode", files={"file": (name, (SAMPLES / name).read_bytes())}).json()
    assert result["slicer"] == slicer and result["hours"] == 1.5


def test_oversized_gcode_is_refused(monkeypatch):
    monkeypatch.setattr(server, "MAX_GCODE_MB", 0)
    response = client.post("/api/gcode", files={"file": ("a.gcode", b"G28")})
    assert response.status_code == 413


def test_cura_conversion():
    body = {"metres": 8.4, "diameter": 1.75, "density": 1.24}
    assert client.post("/api/convert", json=body).json() == {"grams": 25.05}
