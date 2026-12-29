"""Web API for the dashboard. Also serves the built React app.

Each request carries everything it needs, so the server stores no customer data.
"""

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

import reply
from extractor import MAX_QUANTITY, ExtractionError, check_evidence, extract, load_settings
from gcode_parser import DEFAULT_DIAMETER_MM, DENSITIES, GcodeInfo, metres_to_grams, parse_gcode
from pricing import Rates, calculate_quote, money

ROOT = Path(__file__).parent
SAMPLES_DIR = ROOT / "samples"
DIST = ROOT / "frontend" / "dist"
MAX_GCODE_MB = 100

app = FastAPI(title="Enquiry to Quote")


class Strict(BaseModel):
    """Rejects NaN and infinity, which would break the arithmetic."""

    model_config = ConfigDict(allow_inf_nan=False, str_strip_whitespace=True)


class MessageIn(BaseModel):
    message: str = Field(max_length=5000)


class ConversionIn(Strict):
    metres: float = Field(gt=0, le=1e6)
    diameter: float = Field(gt=0, le=10)
    density: float = Field(gt=0, le=25)


class FieldsIn(Strict):
    quantity: int | None = Field(None, ge=1, le=MAX_QUANTITY)
    material: str | None = Field(None, max_length=100)
    colour: str | None = Field(None, max_length=100)
    size: str | None = Field(None, max_length=100)
    deadline: str | None = Field(None, max_length=100)


class PlateIn(Strict):
    pieces: int | None = Field(None, ge=1, le=MAX_QUANTITY)
    hours: float | None = Field(None, ge=0, le=1e5)
    grams: float | None = Field(None, ge=0, le=1e6)


class RatesIn(Strict):
    filament_per_kg: float | None = Field(None, ge=0, le=1e7)
    machine_per_hour: float | None = Field(None, ge=0, le=1e7)
    setup_fee: float | None = Field(None, ge=0, le=1e7)
    finishing_per_piece: float | None = Field(None, ge=0, le=1e7)
    failure_percent: float | None = Field(None, ge=0, le=1e4)
    markup_percent: float | None = Field(None, ge=0, le=1e4)


class QuoteIn(BaseModel):
    fields: FieldsIn
    plate: PlateIn
    rates: RatesIn


@app.get("/api/config")
def config() -> dict:
    """Everything the page needs once, when it opens."""
    samples = json.loads((SAMPLES_DIR / "saved_samples.json").read_text(encoding="utf-8"))
    return {
        "ai_ready": all(load_settings()),
        "rates": vars(Rates()),
        "densities": DENSITIES,
        "diameter": DEFAULT_DIAMETER_MM,
        "samples": [
            {
                "name": sample["name"],
                "message": sample["message"],
                "fields": check_evidence(sample["fields"], sample["message"]).model_dump(),
                "gcode": vars(parse_gcode((SAMPLES_DIR / sample["gcode"]).read_bytes())),
                "pieces": sample["pieces_per_plate"],
            }
            for sample in samples
        ],
    }


@app.post("/api/extract")
def extract_fields(body: MessageIn) -> dict:
    try:
        return {"fields": extract(body.message, *load_settings()).model_dump(), "error": None}
    except ExtractionError as error:
        return {"fields": None, "error": str(error)}


@app.post("/api/gcode")
def read_gcode(file: UploadFile) -> GcodeInfo:
    if (file.size or 0) > MAX_GCODE_MB * 1024 * 1024:
        raise HTTPException(413, f"This file is over {MAX_GCODE_MB} MB. Enter the values by hand.")
    return parse_gcode(file.file.read())


@app.post("/api/convert")
def convert(body: ConversionIn) -> dict:
    return {"grams": round(metres_to_grams(body.metres, body.diameter, body.density), 2)}


@app.post("/api/quote")
def quote(body: QuoteIn) -> dict:
    """Return the quote and draft reply, or the names of the inputs still needed."""
    fields = {name: value or None for name, value in body.fields.model_dump().items()}
    plate, rates = body.plate.model_dump(), body.rates.model_dump()
    needed = [name for name in reply.REQUIRED_FOR_QUOTE if not fields[name]]
    needed += [name for name, value in plate.items() if not value]
    needed += [name for name, value in rates.items() if value is None]

    if needed:
        ask = any(fields.values()) and not reply.can_quote(fields)
        return {"needed": needed, "quote": None, "draft": reply.draft_questions(fields) if ask else None}

    result = calculate_quote(fields["quantity"], plate["pieces"], plate["grams"], plate["hours"], Rates(**rates))
    amounts = ("material", "machine", "labour", "failure_allowance", "cost", "markup", "total")
    return {
        "needed": [],
        "quote": {
            "plates": result.plates,
            "per_piece": money(result.per_piece),
            "amounts": {name: money(getattr(result, name)) for name in amounts},
            "shares": {name: float(getattr(result, name) / result.total) if result.total else 0 for name in amounts},
        },
        "draft": reply.draft_quote(fields, result),
    }


if DIST.is_dir():
    app.mount("/", StaticFiles(directory=DIST, html=True), name="dashboard")
