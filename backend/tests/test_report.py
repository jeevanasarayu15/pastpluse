"""Free tests for reading lab reports."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from patient_memory.api import create_app
from patient_memory.memory import PracticeMemory
from patient_memory.report import MAX_BYTES, find_date, find_name, read_line, read_report
from patient_memory.store import Store

SAMPLES = Path(__file__).resolve().parent.parent.parent / "sample_reports"


@pytest.fixture
def app(tmp_path):
    return TestClient(create_app(Store(tmp_path / "test.db"), PracticeMemory()))


def send(app, patient_id, content):
    return app.post(f"/api/patients/{patient_id}/report", content=content)


@pytest.mark.parametrize("line, test, value", [
    ("Creatinine, Serum   1.1   mg/dL   0.7 - 1.3", "creatinine", 1.1),
    ("S. Creatinine 97 µmol/L", "creatinine", 1.097),
    ("Creatinine (Jaffe, kinetic) 1.1mg/dL", "creatinine", 1.1),
    ("Potassium 4.4 H mmol/L", "potassium", 4.4),
    ("Platelet Count 2.36 lakh/cumm 1.5 - 4.1", "platelets", 236),
    ("Platelet Count 2,36,000 /cumm", "platelets", 236),
    ("PLT 236 x10³/µL 150-410", "platelets", 236),
    ("Total WBC Count 8100 cells/cu mm", "white cells", 8.1),
    ("WBC 8.1 10^3/uL", "white cells", 8.1),
    ("White cells 8.1 x 10^9 / L", "white cells", 8.1),
    ("Haemoglobin 136 g/L", "haemoglobin", 13.6),
    ("SGPT (ALT) 30 U/L", "ALT", 30),
    ("Urine output 24 hr 1400 mL/day", "urine output", 1400),
])
def test_usual_lines_are_read_in_our_units(line, test, value):
    assert read_line(line) == (test, value, None)


@pytest.mark.parametrize("line", [
    "Haemoglobin 13.6",                     # no unit
    "Platelet Count 2.36 10^5/uL",          # a unit we do not know
    "Creatinine 0.7 - 1.3 1.1 mg/dL",       # the range comes first
    "Creatinine 1,1 mg/dL",                 # 1.1 or 11?
    "CRP <0.5 mg/L",                        # a limit, not a number
    "Haemoglobin 136 g/dL",                 # impossible
    "Temperature 98.4 F",
])
def test_unclear_lines_are_never_guessed(line):
    test, value, why = read_line(line)
    assert test and value is None and why


@pytest.mark.parametrize("line", [
    "Urine Creatinine 80 mg/dL", "Creatinine Clearance 80 mL/min",
    "Blood urea nitrogen 15 mg/dL", "HbA1c 7.1 %", "Glycated haemoglobin 7.1 %",
    "Microalbumin 20 mg/L", "Albumin/Globulin Ratio 1.4", "Mean platelet volume 9 fL",
    "Fasting blood glucose 112 mg/dL", "Reported 16/12/2026",
])
def test_similar_names_are_not_mixed_up(line):
    assert read_line(line) is None


def test_two_different_numbers_are_left_to_a_person():
    found = read_report("Creatinine 1.1 mg/dL\nUrea 30 mg/dL\nCreatinine 1.9 mg/dL", "Venkat")
    assert [row["test"] for row in found["found"]] == ["urea"]
    assert [row["test"] for row in found["unclear"]] == ["creatinine", "creatinine"]


def test_sample_date_is_preferred_and_birthday_is_ignored():
    assert find_date(["DOB: 01/02/1965   Reported: 17/12/2026",
                      "Collected: 16-Dec-2026 06:40"]) == "2026-12-16"
    assert find_date(["DOB: 01/02/1965"]) is None
    assert find_date(["Report date 03/04/2026"]) == "2026-04-03"  # the day comes first


def test_name_is_found_without_the_title():
    assert find_name(["Patient Name: Mr. Venkat Rao   Age: 61"]) == "Venkat Rao"
    assert find_name(["Test Name   Result"]) is None


def test_sample_report_gives_a_warning_after_it_is_confirmed(app):
    app.post("/api/patients/venkat/check")
    reply = send(app, "venkat", (SAMPLES / "venkat_16_december.pdf").read_bytes())
    assert reply.status_code == 200, reply.text
    report = reply.json()
    assert report["date"] == "2026-12-16" and report["right_patient"] is True
    assert len(report["found"]) == 11 and not report["unclear"]
    before = app.get("/api/patients/venkat").json()
    assert before["results"][0]["readings"][-1]["date"] == "2026-12-15"  # nothing saved yet

    values = {row["test"]: row["value"] for row in report["found"]}
    view = app.post("/api/patients/venkat/results", json={
        "date": report["date"], "values": values, "entered_by": "Nurse Devi"}).json()
    assert view["without_memory"] == "All 17 results are in range."
    assert view["alerts"][0]["system"] == "kidneys and salts"
    assert view["alerts"][0]["results_date"] == "2026-12-16"


def test_report_of_another_patient_is_noticed(app):
    content = (SAMPLES / "venkat_16_december.pdf").read_bytes()
    assert send(app, "suresh", content).json()["right_patient"] is False


@pytest.mark.parametrize("content, message", [
    (b"", "not a PDF"), (b"hello", "not a PDF"), (b"%PDF-1.4 broken", "damaged"),
    (b"%PDF-" + b"x" * MAX_BYTES, "larger than 5 MB"),
])
def test_bad_files_get_a_clear_message(app, content, message):
    reply = send(app, "venkat", content)
    assert reply.status_code == 422 and message in reply.json()["detail"]
