from pathlib import Path

import pytest

from gcode_parser import density_for, metres_to_grams, parse_gcode

SAMPLES = Path(__file__).parent.parent / "samples"


def test_prusaslicer_sample():
    info = parse_gcode((SAMPLES / "prusaslicer_sample.gcode").read_bytes())
    assert (info.slicer, info.hours, info.grams, info.notes) == ("PrusaSlicer", 1.5, 25.0, [])


def test_cura_sample():
    info = parse_gcode((SAMPLES / "cura_sample.gcode").read_bytes())
    assert (info.slicer, info.hours, info.filament_metres, info.notes) == ("Cura", 1.5, 8.4, [])
    assert info.grams is None  # needs a diameter and density first


def test_cura_length_to_grams():
    assert metres_to_grams(8.4, 1.75, 1.24) == pytest.approx(25.05, abs=0.01)


@pytest.mark.parametrize("text, hours", [("1d 2h 3m 36s", 26.06), ("45m 0s", 0.75), ("36s", 0.01), ("soon", None), ("0s", None)])
def test_prusaslicer_durations(text, hours):
    data = f"; estimated printing time (normal mode) = {text}\r\n; filament used [g] = 5\r\n".encode()
    assert parse_gcode(data).hours == (pytest.approx(hours) if hours else None)


def test_missing_values_stay_missing():
    info = parse_gcode(b"; estimated printing time (normal mode) = 1h 0m 0s\n")
    assert info.hours == 1 and info.grams is None and "Filament" in info.notes[0]
    info = parse_gcode(b"; filament used [g] = 12.5\n")
    assert info.hours is None and info.grams == 12.5 and "Print time" in info.notes[0]


def test_zero_filament_is_missing():
    assert parse_gcode(b"; filament used [g] = 0.00\n").grams is None


def test_several_filaments_are_left_to_the_user():
    info = parse_gcode(b"; filament used [g] = 10.0, 5.0\n")
    assert info.grams is None and "more than one" in info.notes[0]
    assert parse_gcode(b"; filament used [g] = 10.0, 0.0\n").grams == 10


def test_cura_placeholder_header_is_missing():
    info = parse_gcode(b";TIME:6666\n;Filament used: 0m\n")
    assert info.hours is None and info.filament_metres is None


@pytest.mark.parametrize("data", [b"", b"G28\nG1 X1\n", b"GCDE\x01\x00", bytes(range(256))])
def test_unrecognised_files_do_not_crash(data):
    info = parse_gcode(data)
    assert info.hours is None and info.grams is None and info.notes


def test_density_is_known_only_for_listed_materials():
    assert density_for(" pla ") == 1.24
    assert density_for("PLA+") is None and density_for(None) is None
