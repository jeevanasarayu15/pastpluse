"""Six invented patients. Each has a different illness, treatment, chart and past.

One thing is the same on purpose: Venkat and Prakash both had contrast dye on 13
December, and their creatinine then rose in the same way. Only Venkat's past makes
that a warning.

Every case is invented and must be checked by a doctor.
"""
from .clinical import BLOOD, HEART, INFECTION, KIDNEYS, SUGAR, TESTS

DAYS = ["2026-12-13", "2026-12-14", "2026-12-15"]


def event(system, what, date, effect, linked_to=(), harmed=True):
    return {"body_system": system, "what_happened": what, "date": date,
            "effect": effect, "harmed": harmed, "linked_to": list(linked_to)}


# records: (date, what the hospital wrote, the events in it for practice mode)
# earlier: numbers from those records, so the app can draw what happened last time
# today:   three days of results, in the order of DAYS
PATIENTS = [
    {
        "id": "venkat", "name": "Venkat", "age": 61, "sex": "male",
        "summary": "Type 2 diabetes. Chest pain came back. Coronary angiogram with "
                   "contrast dye and a second stent on 13 December 2026.",
        "exposures": ["contrast dye", "coronary stent", "aspirin", "clopidogrel",
                      "atorvastatin", "insulin glargine 12 units"],
        "records": [
            ("2021-09-04", "Venkat had dengue. Platelets fell to 62 and recovered fully.",
             [event(BLOOD, "dengue with platelets of 62", "2021-09-04", "dengue")]),
            ("2023-02-18", "Venkat developed a rash with amoxicillin. Recorded as an "
                           "allergy.",
             [event("other", "rash with amoxicillin", "2023-02-18", "allergy")]),
            ("2025-07-22", "Venkat had cataract surgery on the right eye without "
                           "problems.", []),
            ("2026-03-10", "Venkat had a coronary angiogram with contrast dye and his "
                           "first stent on 10 March 2026. He was started on aspirin and "
                           "clopidogrel.", []),
            ("2026-03-12", "From 10 to 12 March 2026, after the angiogram, Venkat's "
                           "creatinine went 0.8, 1.0, 1.2 mg/dL. It was reported as "
                           "within range.", []),
            ("2026-03-31", "On 14 March 2026, four days after the angiogram, Venkat's "
                           "creatinine reached 2.3 mg/dL and urine output fell to 500 "
                           "mL. The doctor recorded acute kidney injury after contrast "
                           "dye. It took two weeks to recover.",
             [event(KIDNEYS, "acute kidney injury", "2026-03-14",
                    "creatinine 2.3 mg/dL, two weeks to recover", ["contrast dye"])]),
        ],
        "earlier": {"creatinine": {"2026-03-10": 0.8, "2026-03-11": 1.0,
                                   "2026-03-12": 1.2, "2026-03-14": 2.3},
                    "urine output": {"2026-03-14": 500}},
        "today": {
            "creatinine": [0.9, 1.0, 1.1], "urea": [26, 30, 34],
            "urine output": [1900, 1650, 1400], "sodium": [139, 138, 138],
            "potassium": [4.1, 4.2, 4.4], "magnesium": [2.0, 2.0, 1.9],
            "haemoglobin": [15.1, 15.0, 14.9], "platelets": [248, 251, 246],
            "bedtime glucose": [158, 149, 152], "white cells": [7.8, 8.0, 7.6],
            "CRP": [3, 4, 4], "temperature": [36.8, 36.9, 36.7],
            "systolic blood pressure": [134, 130, 132], "pulse": [72, 74, 73],
            "oxygen saturation": [98, 97, 98], "ALT": [28, 30, 29],
            "albumin": [4.1, 4.0, 4.1]},
    },
    {
        "id": "prakash", "name": "Prakash", "age": 67, "sex": "male",
        "summary": "High blood pressure and angina. Coronary angiogram with contrast "
                   "dye on 13 December 2026. No stent was needed.",
        "exposures": ["contrast dye", "aspirin", "amlodipine", "metoprolol",
                      "atorvastatin"],
        "records": [
            ("2019-08-14", "Prakash had typhoid and recovered with antibiotics.",
             [event(INFECTION, "typhoid", "2019-08-14", "antibiotics")]),
            ("2023-04-06", "Prakash had a CT scan with contrast dye. His creatinine "
                           "stayed at 0.9 mg/dL.", []),
            ("2025-03-20", "Prakash had a coronary angiogram with contrast dye on 17 "
                           "March 2025. From 17 to 19 March 2025 his creatinine went "
                           "0.9, 1.1, 1.2 mg/dL.", []),
            ("2025-03-24", "Prakash's creatinine returned to 0.9 mg/dL by 22 March 2025 "
                           "without treatment. He had no kidney problem after the "
                           "contrast dye.", []),
            ("2025-11-03", "Prakash had a hernia repair without problems.", []),
        ],
        "earlier": {"creatinine": {"2025-03-17": 0.9, "2025-03-18": 1.1,
                                   "2025-03-19": 1.2, "2025-03-22": 0.9}},
        "today": {
            "creatinine": [0.9, 1.0, 1.1], "urea": [24, 27, 31],
            "urine output": [2100, 1900, 1750], "sodium": [141, 140, 141],
            "potassium": [4.3, 4.4, 4.3], "magnesium": [2.1, 2.1, 2.0],
            "haemoglobin": [14.3, 14.2, 14.3], "platelets": [231, 229, 233],
            "bedtime glucose": [131, 128, 134], "white cells": [5.9, 6.2, 6.0],
            "CRP": [2, 2, 3], "temperature": [36.5, 36.6, 36.6],
            "systolic blood pressure": [138, 136, 134], "pulse": [61, 63, 62],
            "oxygen saturation": [97, 97, 98], "ALT": [19, 21, 20],
            "albumin": [3.9, 3.9, 4.0]},
    },
    {
        "id": "suresh", "name": "Suresh", "age": 58, "sex": "male",
        "summary": "Slipped disc with severe back pain. Started on diclofenac on 12 "
                   "December 2026.",
        "exposures": ["diclofenac", "aspirin", "pregabalin", "amlodipine"],
        "records": [
            ("2022-05-11", "Suresh had severe diarrhoea. Potassium was 3.0 and was "
                           "corrected.",
             [event(KIDNEYS, "low potassium with diarrhoea", "2022-05-11",
                    "corrected")]),
            ("2024-01-30", "Suresh was treated for pneumonia. White cells were 16.2.",
             [event(INFECTION, "pneumonia", "2024-01-30", "treated")]),
            ("2025-08-13", "Suresh was admitted with severe knee pain. He was started on "
                           "diclofenac and continued his daily aspirin.", []),
            ("2025-08-16", "From 14 to 16 August 2025, Suresh's haemoglobin went 14.4, "
                           "13.8, 13.1 g/dL. It was reported as within range.", []),
            ("2025-08-30", "On 18 August 2025, five days after starting diclofenac, "
                           "Suresh passed black stools and haemoglobin was 8.9 g/dL. "
                           "Endoscopy showed a bleeding stomach ulcer while on "
                           "diclofenac and aspirin. He needed two units of blood.",
             [event(BLOOD, "bleeding stomach ulcer", "2025-08-18",
                    "haemoglobin 8.9 g/dL, two units of blood",
                    ["diclofenac", "aspirin"])]),
        ],
        "earlier": {"haemoglobin": {"2025-08-14": 14.4, "2025-08-15": 13.8,
                                    "2025-08-16": 13.1, "2025-08-18": 8.9}},
        "today": {
            "creatinine": [1.0, 1.0, 0.9], "urea": [27, 30, 33],
            "urine output": [1700, 1600, 1650], "sodium": [137, 138, 138],
            "potassium": [4.0, 4.1, 4.1], "magnesium": [2.2, 2.1, 2.1],
            "haemoglobin": [14.6, 14.1, 13.6], "platelets": [312, 305, 309],
            "bedtime glucose": [126, 133, 129], "white cells": [6.8, 7.1, 6.9],
            "CRP": [2, 3, 2], "temperature": [36.9, 36.8, 36.9],
            "systolic blood pressure": [126, 121, 117], "pulse": [78, 84, 89],
            "oxygen saturation": [98, 98, 97], "ALT": [24, 23, 25],
            "albumin": [4.4, 4.3, 4.4]},
    },
    {
        "id": "anitha", "name": "Anitha", "age": 45, "sex": "female",
        "summary": "Blood clot in the left leg. On heparin since 9 December 2026.",
        "exposures": ["heparin", "levothyroxine", "paracetamol"],
        "records": [
            ("2016-03-11", "Anitha had a caesarean birth without problems.", []),
            ("2021-10-05", "Anitha was found to have an underactive thyroid and was "
                           "started on levothyroxine.",
             [event("other", "underactive thyroid", "2021-10-05",
                    "started on levothyroxine", harmed=True)]),
            ("2024-05-10", "Anitha had surgery for a broken ankle. Heparin injections "
                           "were started on 10 May 2024.", []),
            ("2024-05-16", "From 14 to 16 May 2024, Anitha's platelets went 271, 224, "
                           "178. They were reported as within range.", []),
            ("2024-06-03", "On 18 May 2024, eight days after starting heparin, Anitha's "
                           "platelets fell to 48 and she had a new clot in the right "
                           "leg. The doctor recorded a heparin reaction "
                           "(heparin-induced thrombocytopenia). Heparin was stopped and "
                           "her platelets recovered in two weeks.",
             [event(BLOOD, "heparin reaction", "2024-05-18",
                    "platelets fell to 48, new clot in the right leg", ["heparin"])]),
        ],
        "earlier": {"platelets": {"2024-05-14": 271, "2024-05-15": 224,
                                  "2024-05-16": 178, "2024-05-18": 48}},
        "today": {
            "creatinine": [0.7, 0.7, 0.8], "urea": [19, 21, 20],
            "urine output": [1800, 1750, 1850], "sodium": [140, 139, 140],
            "potassium": [4.2, 4.1, 4.2], "magnesium": [1.9, 2.0, 2.0],
            "haemoglobin": [13.1, 12.9, 13.0], "platelets": [268, 232, 196],
            "bedtime glucose": [124, 128, 126], "white cells": [6.4, 6.1, 6.3],
            "CRP": [4, 4, 3], "temperature": [36.7, 36.6, 36.7],
            "systolic blood pressure": [118, 116, 119], "pulse": [76, 74, 75],
            "oxygen saturation": [99, 98, 99], "ALT": [17, 18, 17],
            "albumin": [4.2, 4.2, 4.1]},
    },
    {
        "id": "imran", "name": "Imran", "age": 64, "sex": "male",
        "summary": "Vertigo and vomiting since 12 December 2026. Eating very little. "
                   "Type 2 diabetes.",
        "exposures": ["insulin glargine 18 units", "ondansetron", "betahistine",
                      "rosuvastatin"],
        "records": [
            ("2020-12-02", "Imran had a kidney stone that passed without surgery.",
             [event(KIDNEYS, "kidney stone", "2020-12-02", "passed without surgery")]),
            ("2023-08-15", "Imran had mild COVID-19 and was treated at home.",
             [event(INFECTION, "mild COVID-19", "2023-08-15", "treated at home")]),
            ("2025-04-27", "Imran's blood pressure tablet was stopped after dizziness.",
             [event(HEART, "dizziness on a blood pressure tablet", "2025-04-27",
                    "tablet stopped")]),
            ("2026-06-06", "Imran was admitted with food poisoning on 4 June 2026 and ate "
                           "very little. Insulin glargine 18 units was continued at "
                           "night. On 4, 5 and 6 June 2026 his bedtime glucose was 174, "
                           "141 and 109 mg/dL. It was reported as within range.", []),
            ("2026-06-12", "At 3 AM on 7 June 2026, Imran was sweating and confused with "
                           "glucose 48 mg/dL. The doctor recorded severe low sugar on "
                           "glargine 18 units while eating little. He recovered with IV "
                           "dextrose.",
             [event(SUGAR, "severe low blood sugar", "2026-06-07",
                    "glucose 48 mg/dL, confusion, IV dextrose",
                    ["insulin glargine 18 units"])]),
        ],
        "earlier": {"bedtime glucose": {"2026-06-04": 174, "2026-06-05": 141,
                                        "2026-06-06": 109, "2026-06-07": 48}},
        "today": {
            "creatinine": [1.1, 1.0, 1.0], "urea": [33, 31, 29],
            "urine output": [1300, 1400, 1500], "sodium": [137, 138, 138],
            "potassium": [3.7, 3.8, 3.9], "magnesium": [1.9, 1.9, 2.0],
            "haemoglobin": [15.6, 15.4, 15.5], "platelets": [221, 226, 224],
            "bedtime glucose": [168, 142, 118], "white cells": [7.2, 6.9, 7.0],
            "CRP": [1, 2, 1], "temperature": [36.6, 36.7, 36.6],
            "systolic blood pressure": [112, 116, 120], "pulse": [88, 84, 80],
            "oxygen saturation": [97, 98, 97], "ALT": [39, 37, 35],
            "albumin": [4.0, 4.0, 3.9]},
    },
    {
        "id": "lakshmi", "name": "Lakshmi", "age": 72, "sex": "female",
        "summary": "Pneumonia, improving on antibiotics. First visit to this hospital.",
        "exposures": ["amoxicillin with clavulanate", "azithromycin", "oxygen"],
        "records": [], "earlier": {},
        "today": {
            "creatinine": [0.9, 0.8, 0.8], "urea": [33, 30, 28],
            "urine output": [1150, 1300, 1400], "sodium": [136, 136, 137],
            "potassium": [4.0, 4.1, 4.2], "magnesium": [1.9, 2.0, 2.0],
            "haemoglobin": [12.4, 12.3, 12.5], "platelets": [356, 372, 381],
            "bedtime glucose": [142, 136, 133], "white cells": [15.8, 13.9, 12.1],
            "CRP": [142, 96, 61], "temperature": [38.9, 38.1, 37.6],
            "systolic blood pressure": [114, 118, 122], "pulse": [108, 98, 92],
            "oxygen saturation": [91, 93, 94], "ALT": [22, 24, 23],
            "albumin": [3.5, 3.5, 3.6]},
    },
]


def load_sample_patients(store):
    """Add the sample patients if the database is empty."""
    if store.patients():
        return
    for patient in PATIENTS:
        patient_id = patient["id"]
        store.add_patient(patient["name"], patient["age"], patient["sex"],
                          patient["summary"], patient["exposures"], patient_id)
        for date, text, found in patient["records"]:
            store.add_record(patient_id, date, "hospital record", text, found)
        for test, readings in patient["earlier"].items():
            for date, value in readings.items():
                store.add_results(patient_id, date, {test: value})
        for day, date in enumerate(DAYS):
            store.add_results(patient_id, date,
                              {test: patient["today"][test][day] for test in TESTS})
