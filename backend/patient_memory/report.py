"""Reads results from a lab report, as plain code with no AI and no cost.

Nothing is saved here. Every value goes back to a person to check first. When a
unit or a number is not completely clear, it is left for them to type.
"""
import io
import re
from datetime import date

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from .clinical import TESTS

MAX_BYTES = 5_000_000
MAX_PAGES = 10


class UnreadableReport(Exception):
    """Nothing useful could be taken from this file."""


# What laboratories call each test, after common extra words are removed.
NAMES = {
    "creatinine": "creatinine",
    "urea": "urea",
    "sodium": "sodium", "na+": "sodium",
    "potassium": "potassium", "k+": "potassium",
    "magnesium": "magnesium",
    "haemoglobin": "haemoglobin", "hemoglobin": "haemoglobin", "hb": "haemoglobin",
    "platelet": "platelets", "platelets": "platelets", "plt": "platelets",
    "white cells": "white cells", "white cell": "white cells", "wbc": "white cells",
    "white blood cell": "white cells", "white blood cells": "white cells",
    "leucocyte": "white cells", "leukocyte": "white cells", "tlc": "white cells",
    "crp": "CRP", "c reactive protein": "CRP",
    "alt": "ALT", "sgpt": "ALT", "alt sgpt": "ALT", "sgpt alt": "ALT",
    "alanine aminotransferase": "ALT", "alanine transaminase": "ALT",
    "albumin": "albumin",
    "bedtime glucose": "bedtime glucose",
    "temperature": "temperature", "body temperature": "temperature",
    "systolic blood pressure": "systolic blood pressure",
    "systolic bp": "systolic blood pressure",
    "pulse": "pulse", "pulse rate": "pulse", "heart rate": "pulse",
    "oxygen saturation": "oxygen saturation", "spo2": "oxygen saturation",
    "urine output": "urine output",
}
# These words do not change which test it is. "Urine", "ratio", "clearance" and
# "nitrogen" do, so a name that contains one of them is not recognised.
EXTRA_WORDS = {"serum", "plasma", "s", "level", "count", "total", "quantitative", "estimated",
               "h", "l", "high", "low"}

# How to turn each printed unit into the unit the app uses. A unit that is not
# listed for a test is never guessed.
COUNT_UNITS = {"x10^9/l": 1, "10^9/l": 1, "x10^3/ul": 1, "10^3/ul": 1, "k/ul": 1,
               "thousand/ul": 1, "/ul": 0.001, "cells/ul": 0.001, "/cumm": 0.001,
               "cells/cumm": 0.001, "/mm3": 0.001, "cells/mm3": 0.001}
LAKHS = {"lakh/ul": 100, "lakhs/ul": 100, "lakh/cumm": 100, "lakhs/cumm": 100,
         "lakh/mm3": 100, "lakhs/mm3": 100, "lac/cumm": 100, "lacs/cumm": 100}
SALT_UNITS = {"mmol/l": 1, "meq/l": 1}
UNITS = {
    "creatinine": {"mg/dl": 1, "umol/l": 1 / 88.4},
    "urea": {"mg/dl": 1, "mmol/l": 6.006},
    "sodium": SALT_UNITS,
    "potassium": SALT_UNITS,
    "magnesium": {"mg/dl": 1, "mmol/l": 2.431, "meq/l": 1.215},
    "haemoglobin": {"g/dl": 1, "gm/dl": 1, "gm%": 1, "g%": 1, "g/l": 0.1},
    "platelets": COUNT_UNITS | LAKHS,
    "white cells": COUNT_UNITS,
    "CRP": {"mg/l": 1, "mg/dl": 10},
    "ALT": {"u/l": 1, "iu/l": 1},
    "albumin": {"g/dl": 1, "gm/dl": 1, "g/l": 0.1},
    "bedtime glucose": {"mg/dl": 1, "mmol/l": 18.016},
    "temperature": {"c": 1},
    "systolic blood pressure": {"mmhg": 1},
    "pulse": {"/min": 1, "per min": 1, "bpm": 1, "beats/min": 1},
    "oxygen saturation": {"%": 1},
    "urine output": {"ml/day": 1, "ml/24h": 1, "ml/24hr": 1, "ml/24hrs": 1},
}
# Longest first, so "mg/dl" is not mistaken for "g/dl".
ALL_UNITS = sorted({unit for units in UNITS.values() for unit in units},
                   key=len, reverse=True)
UNIT = re.compile(r"(?<![a-z^/])(?<!\^\d)(" + "|".join(map(re.escape, ALL_UNITS))
                  + r")(?![a-z0-9^/])")

NUMBER = re.compile(r"(?<![\w.])([<>]?)\s*(\d[\d,]*(?:\.\d+)?)(?![\d.,])")
WHOLE = re.compile(r"\d+|\d{1,3}(?:,\d{2,3})*,\d{3}")  # 236000, 236,000 or 2,36,000
RANGE_NEXT = re.compile(r"\s*(?:-|–|to)\s*\d")

MONTHS = {name: i for i, name in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
DATE = re.compile(
    r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b"
    r"|\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b"
    r"|\b(\d{1,2})(?:st|nd|rd|th)?[ -]([a-z]{3})[a-z]*[ ,-]+(\d{4})\b", re.I)


def pdf_text(content):
    """The text of a PDF, with each table row kept on one line."""
    if len(content) > MAX_BYTES:
        raise UnreadableReport("This file is larger than 5 MB. Use a smaller PDF.")
    if not content.lstrip()[:5] == b"%PDF-":
        raise UnreadableReport("This is not a PDF. Choose the PDF from the laboratory.")
    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            raise UnreadableReport("This PDF has a password. Save a copy without one.")
        if len(reader.pages) > MAX_PAGES:
            raise UnreadableReport(f"This PDF has more than {MAX_PAGES} pages. "
                                   "Use only the pages with results.")
        text = "\n".join(page.extract_text(extraction_mode="layout")
                         for page in reader.pages)
    except (PyPdfError, ValueError, KeyError, TypeError, AttributeError,
            IndexError, RecursionError) as error:
        raise UnreadableReport("This PDF is damaged and could not be opened.") from error
    if len(re.findall(r"\w", text)) < 20:
        raise UnreadableReport("This PDF is a photo or a scan, so there is no text to "
                               "read. Please type the results.")
    return text


def simple(line):
    """One spelling for the many ways a unit can be printed."""
    line = line.lower().replace("µ", "u").replace("μ", "u").replace("×", "x")
    line = line.replace("°", " ").replace("⁹", "^9").replace("³", "^3")
    line = re.sub(r"\bx?\s*10\s*(?:\^|\*|e)\s*([39])", r"x10^\1", line)
    line = re.sub(r"mm\^3", "mm3", line)
    line = re.sub(r"\bcu\.?\s?mm\b", "cumm", line)
    line = re.sub(r"\s*/\s*", "/", line)
    # "24 hr" before a result is part of the test's name, not a number to read.
    return re.sub(r"(?<![/\d.])24\s*-?\s*h(?:rs?|ours?)?\b", " ", line)


def which_test(label):
    """The test this label names, or None when it is not exactly one of ours."""
    label = label.lower()
    if re.search(r"urine|random|fasting|ratio", label) and "urine output" not in label:
        return None
    for text in (label, re.sub(r"\(.*?\)", " ", label)):
        words = re.sub(r"[^a-z0-9+ ]", " ", text).split()
        name = " ".join(w for w in words if w not in EXTRA_WORDS)
        for option in (name, name.removeprefix("blood ")):
            if option in NAMES:
                return NAMES[option]
    return None


def read_line(line):
    """Returns (test, value, why it needs a person), or None if it is another line."""
    plain = simple(line)
    numbers = [m for m in NUMBER.finditer(plain)]
    if not numbers:
        return None
    test = which_test(plain[:numbers[0].start()])
    if not test:
        return None
    sign, digits = numbers[0].groups()
    if sign:
        return test, None, f"The report gives a limit ({sign}{digits}), not a number"
    if RANGE_NEXT.match(plain, numbers[0].end()):
        return test, None, "The normal range is printed where the result should be"
    if not WHOLE.fullmatch(digits.split(".")[0]):
        return test, None, f"The number {digits} can be read in two ways"
    unit = UNIT.search(plain, numbers[0].end())
    if not unit:
        return test, None, "The unit is missing or not known"
    if unit[1] not in UNITS[test]:
        return test, None, f"The unit {unit[1]} is not expected for this test"
    value = float(digits.replace(",", "")) * UNITS[test][unit[1]]
    value = float(f"{value:.4g}")
    if not TESTS[test].min_possible <= value <= TESTS[test].max_possible:
        return test, None, "The number is not possible in this unit"
    return test, value, None


def to_date(match):
    year, month, day, d2, m2, y2, d3, m3, y3 = match.groups()
    try:
        if year:
            return date(int(year), int(month), int(day))
        if y2:  # Indian reports write the day first
            return date(int(y2), int(m2), int(d2))
        return date(int(y3), MONTHS[m3.lower()], int(d3))
    except (ValueError, KeyError):
        return None


def find_date(lines):
    """When the sample was taken, or else the date of the report. Never a birthday."""
    kinds = re.compile(r"(collect|drawn|taken)|(received|registered)|(report|date)|(birth|dob)")
    best = {}
    for line in lines:
        for match in DATE.finditer(line):
            # The nearest word before a date says what kind of date it is.
            words = list(kinds.finditer(line[:match.start()].lower()))
            found = to_date(match)
            if words and found:
                best.setdefault(words[-1].lastindex, found.isoformat())
    return best.get(1) or best.get(2) or best.get(3)


def find_name(lines):
    """The patient's name as printed, without a title."""
    for line in lines:
        match = re.search(r"\b(?:patient(?:'s)?(?: name)?|name)\s*[:\-]\s*(.+)", line, re.I)
        if match and not re.search(r"doctor|lab|hospital|test", line[:match.start(1)], re.I):
            name = re.split(r"\s{2,}|\t|\b(?:age|sex|gender|uhid|id)\b", match[1], flags=re.I)[0]
            name = re.sub(r"^(?:mr|mrs|ms|miss|shri|smt|dr)\b\.?\s*", "", name.strip(), flags=re.I)
            return name.strip(" .,:") or None
    return None


def same_person(printed, known):
    """True when every word of the shorter name is in the longer one."""
    a, b = (set(re.findall(r"\w+", name.lower())) for name in (printed, known))
    return bool(a and b) and (a <= b or b <= a)


def read_report(text, patient_name):
    """Everything in the report that this app understands, for a person to check."""
    lines = [line.strip()[:500] for line in text.splitlines()[:2000] if line.strip()]
    found, unclear, repeated = {}, [], set()
    for line in lines:
        result = read_line(line)
        if not result:
            continue
        test, value, why = result
        shown = re.sub(r"\s{2,}", "  ", line)[:200]
        if why:
            unclear.append({"test": test, "line": shown, "why": why})
        elif test in found and found[test]["value"] != value:
            repeated.add(test)
            unclear.append({"test": test, "line": shown,
                            "why": "The report gives two different numbers"})
        else:
            found.setdefault(test, {"test": test, "value": value, "line": shown})
    for test in repeated:
        first = found.pop(test)
        unclear.append({"test": test, "line": first["line"],
                        "why": "The report gives two different numbers"})
    if not found and not unclear:
        raise UnreadableReport("No results that this app knows were found in this PDF. "
                               "Please type them.")
    name = find_name(lines)
    return {"date": find_date(lines), "printed_name": name,
            "right_patient": same_person(name, patient_name) if name else None,
            "found": list(found.values()), "unclear": unclear}
