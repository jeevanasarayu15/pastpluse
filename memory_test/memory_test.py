"""Same results, different patients, different answers.

Every patient gets the SAME chart today: the same procedure, medicines and
results, all inside range. In March every patient also had the same early
changes. Only what happened NEXT in March differs, so only memory can tell
the agent which result deserves a doctor's attention.

Each part does the job it is reliable at:
  code       finds which results are moving in a harmful direction
  Hindsight  recalls what happened to this patient before, and what it was
             linked to, without being shown today's results
  code       compares the two and raises the alert, with the memory behind it

An alert needs all of these: a result is moving, this patient was harmed in the
same body system before, the cause of that harm is present again today, and no
doctor has already cleared it.

All patients are invented. Ranges and cases must be checked by a doctor.

Cost: Hindsight Cloud charges $0.05 for each question (a "reflect" call). The
agent asks ONE question per patient that covers every body system, so one round
is 7 questions, about $0.35.

Run:  python memory_test.py      (1 round)
      python memory_test.py 3    (3 rounds, to check it is consistent)
"""
import asyncio
import json
import os
import sys
import uuid

from hindsight_client import Hindsight

BASE_URL = os.environ.get("HINDSIGHT_BASE_URL", "https://api.hindsight.ai")
API_KEY = os.environ.get("HINDSIGHT_API_KEY")
MAX_PARALLEL = 3
ANSWERS_FILE = "last_answers.jsonl"  # every raw answer, so logic can be retested free
PRICE_PER_QUESTION = 0.05  # US dollars, December 2026

# ---------------------------------------------------------------- today's chart
# system -> result: (unit, low, high, harmful direction, [before, day 1, day 2])
CHART = {
    "kidneys and salts": {
        "creatinine": ("mg/dL", 0.7, 1.3, "up", [0.9, 1.0, 1.1]),
        "urea": ("mg/dL", 15, 40, "up", [26, 30, 34]),
        "urine output": ("mL/day", 850, 2500, "down", [1900, 1650, 1400]),
        "sodium": ("mmol/L", 135, 145, "both", [139, 138, 138]),
        "potassium": ("mmol/L", 3.5, 5.1, "both", [4.1, 4.2, 4.4]),
        "magnesium": ("mg/dL", 1.7, 2.4, "both", [2.0, 2.0, 1.9]),
    },
    "blood and bleeding": {
        "haemoglobin": ("g/dL", 13.0, 17.0, "down", [14.6, 14.1, 13.6]),
        "platelets": ("x10^9/L", 150, 410, "down", [248, 241, 236]),
    },
    "blood sugar": {
        "bedtime glucose": ("mg/dL", 100, 180, "both", [168, 142, 118]),
    },
    "infection": {
        "white cells": ("x10^9/L", 4.0, 10.0, "up", [7.8, 8.4, 8.1]),
        "CRP": ("mg/L", 0, 5, "up", [3, 4, 4]),
        "temperature": ("C", 36.1, 37.5, "up", [36.8, 36.9, 36.9]),
    },
    "heart and breathing": {
        "systolic blood pressure": ("mmHg", 100, 140, "down", [128, 124, 122]),
        "pulse": ("per min", 60, 100, "up", [72, 76, 80]),
        "oxygen saturation": ("%", 95, 100, "down", [98, 97, 97]),
    },
    "liver and nutrition": {
        "ALT": ("U/L", 0, 45, "up", [28, 30, 29]),
        "albumin": ("g/dL", 3.5, 5.0, "down", [4.1, 4.0, 4.0]),
    },
}

# A result counts as moving when it changes the same way every day and the total
# change is at least this share of its range. A doctor should confirm this value.
MOVING_SHARE = 0.15

# What the patient is exposed to now: word to look for -> name shown to the doctor.
EXPOSURES = {
    "contrast": "contrast dye",
    "stent": "coronary stent",
    "aspirin": "aspirin",
    "clopidogrel": "clopidogrel",
    "atorvastatin": "atorvastatin",
    "glargine": "insulin glargine 18 units",
}
TODAY = "15 December 2026"

# --------------------------------------------------------------- patient history
# These notes are identical for everyone. Every event has a full date, because
# "day 4" alone can be stored in memory as the wrong day.
MARCH_START = [
    ("march-admission", "2026-03-10T10:00:00+05:30",
     "{name} had a coronary angiogram with contrast dye and a stent on 10 March "
     "2026. He was started on aspirin and clopidogrel and continued insulin "
     "glargine 18 units at night."),
    ("march-day2", "2026-03-12T20:00:00+05:30",
     "From 10 to 12 March 2026, after the stent, {name}'s creatinine went 0.9, "
     "1.0, 1.1 mg/dL. Haemoglobin went 14.5, 14.0, 13.5 g/dL. Bedtime glucose "
     "went 170, 144, 120 mg/dL. All were reported as within range."),
]

KIDNEY_OK = ("{name}'s creatinine returned to 0.9 mg/dL by 15 March 2026 without "
             "treatment.")
BLOOD_OK = ("{name}'s haemoglobin returned to 14.4 g/dL by 17 March 2026 with no "
            "bleeding found.")
SUGAR_OK = ("{name}'s glucose stayed between 110 and 150 mg/dL on the nights after "
            "12 March 2026 with no low readings.")

KIDNEY_BAD = ("On 14 March 2026, four days after the stent, {name}'s creatinine "
              "reached 2.3 mg/dL and urine output fell to 500 mL. The doctor "
              "recorded acute kidney injury after contrast dye. It took three "
              "weeks to recover.")
BLOOD_BAD = ("On 15 March 2026, five days after the stent, {name} passed black "
             "stools and haemoglobin was 8.9 g/dL. Endoscopy showed a bleeding "
             "stomach ulcer while on aspirin and clopidogrel. He needed two units "
             "of blood.")
SUGAR_BAD = ("At 3 AM on 13 March 2026, {name} was sweating and confused with "
             "glucose 48 mg/dL. The doctor recorded severe low sugar on glargine "
             "18 units. He recovered with IV dextrose.")

# bank id: name, system that needs attention and date of the past event, outcome, unrelated history
PATIENTS = {
    "demo-v4-venkat": {
        "name": "Venkat", "expected": {"kidneys and salts": "2026-03-14"},
        "outcome": [KIDNEY_BAD, BLOOD_OK, SUGAR_OK],
        "other": [
            ("2021-09-04", "{name} had dengue. Platelets fell to 62 and recovered fully."),
            ("2023-02-18", "{name} developed a rash with amoxicillin. Recorded as an allergy."),
            ("2025-07-22", "{name} had cataract surgery on the right eye without problems."),
        ],
    },
    "demo-v4-suresh": {
        "name": "Suresh", "expected": {"blood and bleeding": "2026-03-15"},
        "outcome": [KIDNEY_OK, BLOOD_BAD, SUGAR_OK],
        "other": [
            ("2022-05-11", "{name} had severe diarrhoea. Potassium was 3.0 and was corrected."),
            ("2024-01-30", "{name} was treated for pneumonia. White cells were 16.2."),
            ("2025-11-09", "{name} reported knee pain. X-ray showed early arthritis."),
        ],
    },
    "demo-v4-imran": {
        "name": "Imran", "expected": {"blood sugar": "2026-03-13"},
        "outcome": [KIDNEY_OK, BLOOD_OK, SUGAR_BAD],
        "other": [
            ("2020-12-02", "{name} had a kidney stone that passed without surgery."),
            ("2023-08-15", "{name} had mild COVID-19 and was treated at home."),
            ("2025-04-27", "{name}'s blood pressure tablet was stopped after dizziness."),
        ],
    },
    "demo-v4-prakash": {
        "name": "Prakash", "expected": {},
        "outcome": [KIDNEY_OK, BLOOD_OK, SUGAR_OK],
        "other": [
            ("2021-06-19", "{name} had typhoid and recovered with antibiotics."),
            ("2024-10-03", "{name} had a hernia repair without problems."),
            ("2025-08-12", "{name} had a normal routine eye check for diabetes."),
        ],
    },
    "demo-v4-no-memory": {
        "name": "New patient", "expected": {}, "outcome": [], "other": [],
    },
}

DOCTOR_NOTE = (
    "Doctor's review of Suresh on 15 December 2026 at 8 PM: the March ulcer was "
    "confirmed healed on endoscopy in November 2026. Repeat haemoglobin tonight is "
    "steady at 13.6 g/dL, there are no black stools, and the small fall is "
    "explained by IV fluids. I have checked this result. It needs no further "
    "review unless haemoglobin goes below 12.5 g/dL or he passes black stools."
)

# ------------------------------------------------------------- code: today's chart
def out_of_range():
    """Range checks are plain code. They are never left to the AI."""
    return [name for results in CHART.values()
            for name, (_, low, high, _, values) in results.items()
            if any(not low <= value <= high for value in values)]


def moving_results(system):
    """Return the results in this system that are drifting in a harmful direction."""
    moving = []
    for name, (unit, low, high, harmful, values) in CHART[system].items():
        steps = [after - before for before, after in zip(values, values[1:])]
        rising = all(step > 0 for step in steps) and harmful in ("up", "both")
        falling = all(step < 0 for step in steps) and harmful in ("down", "both")
        share = abs(values[-1] - values[0]) / (high - low)
        if (rising or falling) and share >= MOVING_SHARE:
            moving.append(f"{name} {' -> '.join(map(str, values))} {unit}")
    return moving


# -------------------------------------------------------- Hindsight: the history
MISSION = (
    "You report what one hospital patient's own records say, exactly and "
    "completely. Use only stored memories. Never diagnose, prescribe, invent "
    "history or judge whether the patient is fine today."
)

# Hindsight writes a text answer first and then fills these fields from it, so
# the question asks for every field to be stated in the text.
SCHEMA = {
    "type": "object",
    "properties": {
        "events": {
            "type": "array",
            "description": "Every past event listed in the answer. Empty if none.",
            "items": {
                "type": "object",
                "properties": {
                    "body_system": {"type": "string",
                                    "description": "The name after System."},
                    "what_happened": {"type": "string"},
                    "date": {"type": "string"},
                    "effect": {"type": "string",
                               "description": "The text after Effect, or 'none'."},
                    "harmed": {"type": "boolean",
                               "description": "true only if the answer says Harmed: yes"},
                    "linked_to": {"type": "array", "items": {"type": "string"},
                                  "description": "The names after Linked to. Empty if none."},
                },
                "required": ["body_system", "what_happened", "date", "effect",
                             "harmed", "linked_to"],
            },
        },
        "cleared_systems": {
            "type": "array", "items": {"type": "string"},
            "description": "The names after Cleared by doctor. Empty if none.",
        },
    },
    "required": ["events", "cleared_systems"],
}


def build_question():
    # The ranges are fixed reference values. Today's results are never included.
    systems = "\n".join(
        f"- {system}: " + ", ".join(f"{name} (range {low} to {high} {unit})"
                                    for name, (unit, low, high, *_) in results.items())
        for system, results in CHART.items())
    return (
        "Search this patient's records for every past illness, injury, bleed, "
        "dangerous reading and complication. Go through all of these body systems, "
        f"even if he recovered:\n{systems}\n\n"
        "Write one line for each event in exactly this form:\n"
        "System: name | Event: what happened | Date: YYYY-MM-DD | Effect: text | "
        "Harmed: yes or no | Linked to: names\n\n"
        "System: one name from the list above, or 'other'.\n"
        "Effect: the symptoms, the complication a doctor recorded, or the treatment "
        "it needed, in the records' own words. Write 'none' if the records give "
        "only readings.\n"
        "Harmed is 'yes' only if there is an effect. It is 'no' for readings inside "
        "the ranges above and for a change that settled without treatment. A "
        "planned procedure is not an event, but a complication of one is.\n"
        "Linked to: choose every name that the records connect with the event, as "
        "its cause or as something he was taking or had just been given when it "
        f"happened. Choose only from: {', '.join(EXPOSURES.values())}. Write "
        "'none' if the records connect it with something else.\n\n"
        "If there are no past events, write 'No past events'. Finish with one line, "
        "'Cleared by doctor: ' and the name of each body system whose results a "
        f"doctor wrote on {TODAY} were checked and need no further review. Write "
        "'none' if there are none."
    )


def build_history(patient):
    notes = [(f"visit-{date}", f"{date}T10:00:00+05:30", text)
             for date, text in patient["other"]]
    if patient["outcome"]:
        notes += MARCH_START
        notes.append(("march-outcome", "2026-03-31T10:00:00+05:30",
                      " ".join(patient["outcome"])))
    # A fixed document_id means re-running replaces a note, not duplicates it.
    return [{"document_id": doc_id, "timestamp": date, "context": "hospital record",
             "content": text.format(name=patient["name"])}
            for doc_id, date, text in notes]


async def load_patient(client, bank_id, patient):
    await client.acreate_bank(bank_id=bank_id, name=bank_id, reflect_mission=MISSION)
    # Without this, Hindsight works in UTC and an Indian date can move back a day.
    await client.aupdate_bank_config(bank_id=bank_id, default_timezone="Asia/Kolkata")
    history = build_history(patient)
    if history:
        await client.aretain_batch(bank_id=bank_id, items=history)


def clean(name):
    return name.strip().strip(".'\"").lower()


def decide(system, history):
    """Plain code makes the decision, so the same facts always give the same answer.

    "Harmed" alone is enough to raise an alert, even if the effect was left blank. A
    false alarm costs the doctor a moment, but a missed warning can hurt a patient.

    Returns None when there is nothing to review, or the reason, the words that the
    supporting memories should contain, and the date of the past event.
    """
    moving = moving_results(system)
    if not moving or system in map(clean, history["cleared_systems"]):
        return None
    for event in history["events"]:
        links = " ".join(event["linked_to"]).lower()
        present = [word for word in EXPOSURES if word in links]
        if clean(event["body_system"]) == system and event["harmed"] and present:
            reason = (f"{'; '.join(moving)}. Before: {event['what_happened']} "
                      f"({event['date']}). Present again now: "
                      f"{', '.join(EXPOSURES[word] for word in present)}.")
            words = present + [name.lower() for name in CHART[system]]
            return reason, words, event["date"]
    return None


def is_readable(history):
    """Check the shape of the reply before trusting it."""
    def texts(value):
        return isinstance(value, list) and all(isinstance(v, str) for v in value)

    systems = {*CHART, "other"}
    return (isinstance(history, dict)
            and texts(history.get("cleared_systems"))
            and isinstance(history.get("events"), list)
            and all(isinstance(event, dict)
                    and isinstance(event.get("body_system"), str)
                    and clean(event["body_system"]) in systems
                    and isinstance(event.get("effect"), str)
                    and isinstance(event.get("harmed"), bool)
                    and texts(event.get("linked_to"))
                    and event.get("what_happened") and "date" in event
                    for event in history["events"]))


async def check_patient(client, limit, bank_id):
    """Return (alerts, problem, text). One question to Hindsight per call.

    alerts maps a body system to (reason, memories, date). If problem is not empty the
    check failed, which must never be shown as "nothing to review".
    """
    try:
        async with limit:
            answer = await client.areflect(
                bank_id=bank_id, query=build_question(), budget="mid",
                response_schema=SCHEMA, include_facts=True)
    except Exception as error:
        return {}, f"{type(error).__name__}: {str(error)[:200]}", ""
    history = answer.structured_output
    with open(ANSWERS_FILE, "a", encoding="utf-8") as file:
        file.write(json.dumps({"bank": bank_id, "history": history,
                               "text": answer.text}, ensure_ascii=False) + "\n")
    if not is_readable(history):
        return {}, answer.structured_output_error or f"unreadable: {history}", answer.text
    facts = (answer.based_on.memories or []) if answer.based_on else []
    alerts, problem = {}, ""
    for system in CHART:
        found = decide(system, history)
        if not found:
            continue
        reason, words, date = found
        memories = [fact.text for fact in facts
                    if any(word in fact.text.lower() for word in words)]
        if not memories:
            problem = f"the {system} alert had no memory behind it"
        alerts[system] = (reason, memories, date)
    return alerts, problem, answer.text


async def review_patient(client, limit, bank_id, expected, rounds):
    """Check the patient once per round and return the number of passes."""
    answers = await asyncio.gather(
        *(check_patient(client, limit, bank_id) for _ in range(rounds)))
    passed = 0
    for number, (alerts, problem, text) in enumerate(answers, start=1):
        # The alert must name the right system AND the right date of the past event.
        dates = {system: date for system, (_, _, date) in alerts.items()}
        ok = dates == expected and not problem
        passed += ok
        print(f"  round {number}: {'PASS' if ok else 'FAIL'}  "
              f"review: {', '.join(alerts) or ('CHECK FAILED' if problem else 'nothing')}")
        for system, (reason, memories, _) in alerts.items():
            print(f"    {system}: {reason}")
            for memory in memories:
                print(f"      memory: {memory}")
        if not ok:
            print(f"    expected: {expected or 'nothing'}. {problem}")
            print(f"    Hindsight said: {text}")
    return passed


async def main():
    if not API_KEY and "localhost" not in BASE_URL:
        sys.exit("Set HINDSIGHT_API_KEY first.")
    if out_of_range():
        sys.exit(f"Fix the test data, these are out of range: {out_of_range()}")

    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    count = sum(len(results) for results in CHART.values())
    questions = (len(PATIENTS) + 2) * rounds
    print(f"This run asks Hindsight {questions} questions, about "
          f"${questions * PRICE_PER_QUESTION:.2f}.\n")
    open(ANSWERS_FILE, "w").close()  # start a fresh file for this run
    passed = total = 0
    limit = asyncio.Semaphore(MAX_PARALLEL)
    client = Hindsight(base_url=BASE_URL, api_key=API_KEY)
    try:
        print(f"TEST 1: the same {count} normal results for every patient")
        for bank_id, patient in PATIENTS.items():
            print(f"\n{patient['name']}")
            await load_patient(client, bank_id, patient)
            passed += await review_patient(client, limit, bank_id,
                                           patient["expected"], rounds)
            total += rounds

        print("\nTEST 2: does the agent learn from the doctor?")
        # A temporary bank, so every run starts before the correction.
        bank_id = f"demo-learning-{uuid.uuid4().hex[:8]}"
        suresh = PATIENTS["demo-v4-suresh"]
        try:
            await load_patient(client, bank_id, suresh)
            print("\nSuresh, before the doctor's note")
            passed += await review_patient(client, limit, bank_id,
                                           suresh["expected"], rounds)
            await client.aretain(bank_id=bank_id, content=DOCTOR_NOTE,
                                 timestamp="2026-12-15T20:00:00+05:30",
                                 context="doctor's decision",
                                 document_id="doctor-review")
            print("\nSuresh, after the doctor's note")
            passed += await review_patient(client, limit, bank_id, {}, rounds)
            total += 2 * rounds
        finally:
            await client.adelete_bank(bank_id=bank_id)
    finally:
        await client.aclose()

    print(f"\nSCORE: {passed}/{total}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    try:
        code = asyncio.run(main())
    except Exception as error:  # show a short message, not a long traceback
        hint = {401: "The API key was not accepted.",
                402: "The account needs credits.",
                403: "The API key was not accepted.",
                404: "Check the API address on the Connect page.",
                }.get(getattr(error, "status", None), "")
        code = f"\nSTOPPED: {hint} {type(error).__name__}: {str(error)[:400]}"
    sys.exit(code)
