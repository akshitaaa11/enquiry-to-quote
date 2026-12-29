"""Scores the extractor on data/enquiries.json using real Gemini calls.

Refuses to run until the enquiries are approved, and prints no score unless
every enquiry was answered.
"""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from extractor import FIELDS, ExtractionError, extract, load_settings

DATA = Path(__file__).parent / "data" / "enquiries.json"
WORKERS = 4
ATTEMPTS = 3
RETRY_SECONDS = 30  # long enough for a per-minute usage limit to ease


def normalise(value) -> str | None:
    """Ignore case, spacing and a final full stop."""
    return None if value is None else "".join(str(value).lower().split()).rstrip(".")


def is_correct(actual, expected) -> bool:
    accepted = expected if isinstance(expected, list) else [expected]
    return normalise(actual) in [normalise(item) for item in accepted]


def extract_with_retry(message: str, key: str, model: str) -> dict:
    for attempt in range(1, ATTEMPTS + 1):
        try:
            result = extract(message, key, model)
            return {name: getattr(result, name).value for name in FIELDS}
        except ExtractionError:
            if attempt == ATTEMPTS:
                raise
            time.sleep(RETRY_SECONDS)


def main() -> int:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    if data["approved"] is not True:
        print('Not run: review data/enquiries.json, then set "approved" to true.')
        return 1
    key, model = load_settings()
    if not (key and model):
        print("Not run: add GEMINI_API_KEY and GEMINI_MODEL to .streamlit/secrets.toml.")
        return 1

    enquiries = data["enquiries"]
    try:
        with ThreadPoolExecutor(WORKERS) as pool:
            answers = list(pool.map(lambda item: extract_with_retry(item["message"], key, model), enquiries))
    except ExtractionError as error:
        print(f"Incomplete, so there is no score. {error}")
        return 1

    scores = dict.fromkeys(FIELDS, 0)
    mistakes = []
    for item, answer in zip(enquiries, answers):
        for name in FIELDS:
            if is_correct(answer[name], item["expected"][name]):
                scores[name] += 1
            else:
                mistakes.append(f"#{item['id']} {name}: expected {item['expected'][name]!r}, got {answer[name]!r}")

    print(f"Model: {model}\n")
    for name, score in scores.items():
        print(f"{name.capitalize():<10}{score:>3} / {len(enquiries)}")
    print(f"{'Total':<10}{sum(scores.values()):>3} / {len(enquiries) * len(FIELDS)}")
    print("\nMistakes:\n" + ("\n".join(mistakes) or "None"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
