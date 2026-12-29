import json
from pathlib import Path
from types import SimpleNamespace

import pytest

import extractor
from extractor import FIELDS, ExtractionError, check_evidence, extract

MESSAGE = "Need 50 pcs in black PLA, 5 cm, by Friday"
GOOD = {
    "quantity": {"value": 50, "evidence": "50 pcs"},
    "material": {"value": "PLA", "evidence": "PLA"},
    "colour": {"value": "black", "evidence": "black"},
    "size": {"value": "5 cm", "evidence": "5 cm"},
    "deadline": {"value": "Friday", "evidence": "by Friday"},
}


def fake_client(text=None, error=None):
    def create(**kwargs):
        if error:
            raise error
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])

    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def test_supported_fields_are_kept():
    result = extract(MESSAGE, None, "model", client=fake_client(json.dumps(GOOD)))
    assert [getattr(result, name).value for name in FIELDS] == [50, "PLA", "black", "5 cm", "Friday"]


@pytest.mark.parametrize("evidence", ["50 pieces", "50 PCS", "50  pcs", "", " ", None])
def test_inexact_evidence_marks_the_field_missing(evidence):
    result = check_evidence({**GOOD, "quantity": {"value": 50, "evidence": evidence}}, MESSAGE)
    assert result.quantity.value is None and result.quantity.evidence is None
    assert result.material.value == "PLA"


@pytest.mark.parametrize(
    "bad", [None, "50", {}, {"value": "lots", "evidence": "50 pcs"}, {"value": 0, "evidence": "50 pcs"}, {"value": 2.5, "evidence": "50 pcs"}]
)
def test_one_invalid_field_does_not_lose_the_others(bad):
    result = check_evidence({**GOOD, "quantity": bad}, MESSAGE)
    assert result.quantity.value is None and result.colour.value == "black"


@pytest.mark.parametrize("text", [None, "", "not json", "[]", "null"])
def test_unusable_answers_raise_a_clear_error(text):
    with pytest.raises(ExtractionError):
        extract(MESSAGE, None, "model", client=fake_client(text))


def test_api_errors_do_not_expose_details():
    with pytest.raises(ExtractionError) as caught:
        extract(MESSAGE, None, "model", client=fake_client(error=RuntimeError("secret-key-123")))
    assert "secret-key-123" not in str(caught.value)


@pytest.mark.parametrize("key, model", [(None, None), ("key", None), (None, "model")])
def test_missing_settings(key, model):
    with pytest.raises(ExtractionError):
        extract(MESSAGE, key, model)


def test_saved_samples_pass_the_evidence_check():
    path = Path(extractor.__file__).parent / "samples" / "saved_samples.json"
    samples = json.loads(path.read_text(encoding="utf-8"))
    assert len(samples) == 3
    for sample in samples:
        assert check_evidence(sample["fields"], sample["message"]).model_dump() == sample["fields"]


def test_settings_come_from_the_env_file(monkeypatch, tmp_path):
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.delenv("GROQ_API_KEY")
    monkeypatch.setenv("GROQ_MODEL", "")
    monkeypatch.delenv("GROQ_MODEL")
    monkeypatch.setattr(extractor, "ENV_FILE", tmp_path / ".env")
    assert extractor.load_settings() == (None, None)
    (tmp_path / ".env").write_text("GROQ_API_KEY=abc\nGROQ_MODEL=some/model\n")
    assert extractor.load_settings() == ("abc", "some/model")
