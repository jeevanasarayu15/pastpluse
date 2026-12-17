"""Checks what the AI remembered against the original hospital records.

An AI can get a date slightly wrong or describe something that is not in the file.
Every remembered event is traced to the record it came from. A wrong date is fixed
when the record is clear, and anything that cannot be traced is marked.
"""
import re
from collections import Counter
from datetime import date, datetime

MONTHS = ("January|February|March|April|May|June|July|August|September|October|"
          "November|December")
WRITTEN_DATE = re.compile(rf"(?:(\d{{1,2}}) to )?(\d{{1,2}}) ({MONTHS}) (\d{{4}})")
ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
COMMON_WORDS = {"with", "from", "that", "this", "after", "units", "mg/dl", "blood",
                "without", "recorded", "treated", "treatment", "reported", "level"}


def key_words(texts):
    """Words long enough to mean something, such as "glargine" or "ulcer"."""
    return {word.strip(".") for text in texts
            for word in re.findall(r"[a-z0-9./]+", text.lower())
            if len(word.strip(".")) > 3} - COMMON_WORDS


def dates_in(record):
    """Every date a record speaks about, including the day it was written."""
    found = {record["date"], *ISO_DATE.findall(record["text"])}
    for first, last, month, year in WRITTEN_DATE.findall(record["text"]):
        for day in filter(None, (first, last)):
            try:
                found.add(datetime.strptime(f"{day} {month} {year}", "%d %B %Y")
                          .date().isoformat())
            except ValueError:
                pass  # for example "31 June"
    return found


def is_date(text):
    try:
        date.fromisoformat(text)
        return True
    except ValueError:
        return False


def when(event):
    """For sorting events by date. A vague date, such as "March 2024", counts as the oldest."""
    return event["date"] if is_date(event["date"]) else ""


def ground(event, records):
    """Add record_id to an event, and repair its date if the record settles it."""
    about = key_words([event["what_happened"], event["effect"]])
    matches = []
    for record in records:
        if record["kind"] != "hospital record":
            continue  # decisions and corrections only talk about an event
        shared = len(about & key_words([record["text"]]))
        if shared:
            matches.append((event["date"] in dates_in(record), shared, record))
    if not matches:
        return {**event, "record_id": None, "date_confirmed": False}

    confirmed, _, record = max(matches, key=lambda match: match[:2])
    if confirmed:
        return {**event, "record_id": record["id"], "date_confirmed": True}
    # No matching record has this date. If the best one has a single date, that is
    # the right one. With several, choosing would be a guess, so only mark it.
    dates = dates_in(record)
    if len(dates) == 1:
        return {**event, "record_id": record["id"], "date": dates.pop(),
                "date_confirmed": True}
    return {**event, "record_id": record["id"], "date_confirmed": False}


# A name such as "haemoglobin level 8.9 g/dL" is a reading, not what went wrong.
READING = re.compile(r"\b(?:haemoglobin|creatinine|urea|platelets?|white (?:blood )?cells?|"
                     r"glucose|potassium|sodium|magnesium|albumin|temperature|level|count)\b"
                     r"|\d\s*(?:mg|g|mmol|ml|×|x10|%)", re.I)


def settle(answers):
    """Make the answers agree on one body system and one name for each event.

    Two answers, or two entries in one answer, often describe the same event: one as
    "bleeding stomach ulcer" and one as "haemoglobin level 8.9 g/dL". No event is
    dropped, and the original wording stays in "reported_as" for matching.
    """
    events = [event for answer in answers for event in answer["events"]]
    systems = {}
    for event in events:
        system = event["body_system"].strip().lower()
        if event["record_id"] and system != "other":
            systems.setdefault((event["record_id"], event["date"]), set()).add(system)

    def same_event(event):
        system = event["body_system"].strip().lower()
        if system == "other":
            same_day = systems.get((event["record_id"], event["date"]), set())
            if len(same_day) == 1:  # with two, choosing one would be a guess
                system = next(iter(same_day))
        return system, event["date"], event["harmed"]

    names = {}
    for event in events:
        names.setdefault(same_event(event), []).append(event["what_happened"])

    def best(options):
        count = Counter(name.lower() for name in options)
        return min(options, key=lambda name: (bool(READING.search(name)),
                                              -count[name.lower()]))

    return [{**answer, "events": [
        {**event, "body_system": same_event(event)[0],
         "reported_as": event["what_happened"],
         "what_happened": best(names[same_event(event)])} for event in answer["events"]]}
        for answer in answers]
