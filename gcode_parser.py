"""Reads print time and filament use from comments the slicer wrote.

Anything that is absent, zero or ambiguous is returned as None with a note.
Nothing is estimated.
"""

import math
import re
from dataclasses import dataclass, field

# Typical densities in g/cm3, used only to convert Cura's metres to grams.
# The app shows the value it used and lets the user change it.
DENSITIES = {"PLA": 1.24, "PETG": 1.27, "ABS": 1.04, "TPU": 1.21}
DEFAULT_DIAMETER_MM = 1.75

_PRUSA_TIME = re.compile(rb"^; estimated printing time \(normal mode\) = ([^\r\n]+)", re.M)
_PRUSA_GRAMS = re.compile(rb"^; filament used \[g\] = ([^\r\n]+)", re.M)
_CURA_TIME = re.compile(rb"^;TIME:([^\r\n]+)", re.M)
_CURA_METRES = re.compile(rb"^;Filament used: ?([^\r\n]+)", re.M)
_DURATION = re.compile(r"(?:(\d+)d)?\s*(?:(\d+)h)?\s*(?:(\d+)m)?\s*(?:(\d+)s)?")

# CuraEngine writes TIME:6666 with 0m of filament when it has no real values.
_CURA_PLACEHOLDER_SECONDS = 6666


@dataclass
class GcodeInfo:
    slicer: str | None = None
    hours: float | None = None
    grams: float | None = None
    filament_metres: float | None = None  # Cura only, needs converting to grams
    notes: list[str] = field(default_factory=list)


def parse_gcode(data: bytes) -> GcodeInfo:
    if data[:4] == b"GCDE":
        return GcodeInfo(notes=["This is binary G-code. Export plain-text .gcode, or enter the values below."])

    prusa_time, prusa_grams = _find(_PRUSA_TIME, data), _find(_PRUSA_GRAMS, data)
    cura_time, cura_metres = _find(_CURA_TIME, data), _find(_CURA_METRES, data)

    if prusa_time or prusa_grams:
        info = GcodeInfo(slicer="PrusaSlicer", hours=_parse_duration(prusa_time))
        info.grams = _single_amount(prusa_grams, "", info.notes)
        has_filament = info.grams is not None
    elif cura_time or cura_metres:
        info = GcodeInfo(slicer="Cura", hours=_parse_seconds(cura_time))
        info.filament_metres = _single_amount(cura_metres, "m", info.notes)
        has_filament = info.filament_metres is not None
        if not has_filament and info.hours == _CURA_PLACEHOLDER_SECONDS / 3600:
            info.hours = None
    else:
        return GcodeInfo(notes=["No PrusaSlicer or Cura print details found. Enter the values below."])

    if not has_filament and not info.notes:
        info.notes.append("Filament use was not found. Enter it below.")
    if info.hours is None:
        info.notes.append("Print time was not found. Enter it below.")
    return info


def metres_to_grams(metres: float, diameter_mm: float, density: float) -> float:
    """Length x cross-section x density. Metres x mm2 gives cm3 directly."""
    return metres * math.pi * (diameter_mm / 2) ** 2 * density


def density_for(material: str | None) -> float | None:
    return DENSITIES.get((material or "").strip().upper())


def format_hours(hours: float) -> str:
    minutes = round(hours * 60)
    return f"{minutes // 60}h {minutes % 60}m"


def _find(pattern: re.Pattern, data: bytes) -> str | None:
    match = pattern.search(data)
    return match.group(1).decode("utf-8", "replace").strip() if match else None


def _parse_duration(text: str | None) -> float | None:
    match = _DURATION.fullmatch(text or "")
    if not match:
        return None
    days, hours, minutes, seconds = (int(part or 0) for part in match.groups())
    total = days * 86400 + hours * 3600 + minutes * 60 + seconds
    return total / 3600 if total else None


def _parse_seconds(text: str | None) -> float | None:
    if not re.fullmatch(r"\d+(\.\d+)?", text or ""):
        return None
    return float(text) / 3600 or None


def _single_amount(text: str | None, unit: str, notes: list[str]) -> float | None:
    """Read one positive amount. Multi-filament files are left to the user."""
    amounts = []
    for part in (text or "").split(","):
        match = re.fullmatch(rf"(\d+(?:\.\d+)?){unit}", part.strip())
        if not match:
            return None
        amounts.append(float(match.group(1)))
    used = [amount for amount in amounts if amount > 0]
    if len(used) > 1:
        notes.append("This file uses more than one filament. Enter the total filament weight below.")
    return used[0] if len(used) == 1 else None
