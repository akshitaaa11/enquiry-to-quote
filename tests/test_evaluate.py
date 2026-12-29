import json

import evaluate
from extractor import FIELDS, ExtractionError


def use_data(monkeypatch, tmp_path, approved):
    path = tmp_path / "enquiries.json"
    expected = {"quantity": 5, "material": "PLA", "colour": None, "size": ["5 cm", "5 cm tall"], "deadline": None}
    path.write_text(json.dumps({"approved": approved, "enquiries": [{"id": 1, "message": "m", "expected": expected}]}))
    monkeypatch.setattr(evaluate, "DATA", path)
    monkeypatch.setattr(evaluate, "load_settings", lambda: ("key", "model"))


def test_dataset_is_complete():
    enquiries = json.loads(evaluate.DATA.read_text(encoding="utf-8"))["enquiries"]
    assert [item["id"] for item in enquiries] == list(range(1, 21))
    assert len({item["message"] for item in enquiries}) == 20
    assert all(tuple(item["expected"]) == FIELDS for item in enquiries)


def test_unapproved_data_makes_no_calls(monkeypatch, tmp_path, capsys):
    use_data(monkeypatch, tmp_path, approved=False)
    monkeypatch.setattr(evaluate, "extract_with_retry", lambda *args: 1 / 0)
    assert evaluate.main() == 1
    assert "Not run" in capsys.readouterr().out


def test_scores_and_mistakes(monkeypatch, tmp_path, capsys):
    use_data(monkeypatch, tmp_path, approved=True)
    answer = {"quantity": 5, "material": "pla", "colour": "red", "size": "5cm tall", "deadline": None}
    monkeypatch.setattr(evaluate, "extract_with_retry", lambda *args: answer)
    assert evaluate.main() == 0
    out = capsys.readouterr().out
    assert "4 / 5" in out and "#1 colour: expected None, got 'red'" in out


def test_failed_calls_give_no_score(monkeypatch, tmp_path, capsys):
    use_data(monkeypatch, tmp_path, approved=True)
    monkeypatch.setattr(evaluate.time, "sleep", lambda seconds: None)

    def fail(*args):
        raise ExtractionError("Down.")

    monkeypatch.setattr(evaluate, "extract", fail)
    assert evaluate.main() == 1
    out = capsys.readouterr().out
    assert "no score" in out and "/ 5" not in out
