"""SQLite storage for the numbers, the original records and the doctors' decisions."""
import json
import sqlite3
import uuid
from contextlib import closing, contextmanager
from datetime import date, datetime, timezone
from pathlib import Path

TABLES = """
CREATE TABLE IF NOT EXISTS patients (
    id TEXT PRIMARY KEY, bank_id TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
    age INTEGER NOT NULL, sex TEXT NOT NULL, summary TEXT NOT NULL,
    exposures TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1  -- goes up when the history must be re-read
);
CREATE TABLE IF NOT EXISTS results (
    patient_id TEXT NOT NULL REFERENCES patients(id), name TEXT NOT NULL,
    date TEXT NOT NULL, value REAL NOT NULL,
    PRIMARY KEY (patient_id, name, date)
);
CREATE TABLE IF NOT EXISTS records (
    id TEXT PRIMARY KEY, patient_id TEXT NOT NULL REFERENCES patients(id),
    date TEXT NOT NULL, kind TEXT NOT NULL, text TEXT NOT NULL,
    practice_events TEXT NOT NULL DEFAULT '[]', synced INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS histories (
    patient_id TEXT PRIMARY KEY REFERENCES patients(id),
    version INTEGER NOT NULL, answers TEXT NOT NULL, read_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS decisions (
    id TEXT PRIMARY KEY, patient_id TEXT NOT NULL REFERENCES patients(id),
    system TEXT NOT NULL, seen TEXT NOT NULL,  -- the exact alerts the doctor saw
    doctor TEXT NOT NULL, note TEXT NOT NULL,
    limit_test TEXT, limit_side TEXT, limit_value REAL,
    made_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS corrections (
    id TEXT PRIMARY KEY, patient_id TEXT NOT NULL REFERENCES patients(id),
    system TEXT NOT NULL, event_date TEXT NOT NULL, doctor TEXT NOT NULL,
    note TEXT NOT NULL, made_at TEXT NOT NULL,
    UNIQUE (patient_id, system, event_date)
);
CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY, patient_id TEXT NOT NULL REFERENCES patients(id),
    who TEXT NOT NULL, what TEXT NOT NULL, at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS usage (
    id INTEGER PRIMARY KEY, questions INTEGER NOT NULL, asked_at TEXT NOT NULL
);
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path):
        self.path = str(path)
        with self.connect() as db:
            db.executescript(TABLES)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            with db:  # commits, or rolls back if anything fails
                yield db
        finally:
            db.close()

    def _rows(self, sql, *values):
        with self.connect() as db:
            return [dict(row) for row in db.execute(sql, values)]

    def backup(self, keep=7):
        """Save a copy for today beside the database, and keep the last few."""
        source = Path(self.path)
        folder = source.parent / "backups"
        folder.mkdir(exist_ok=True)
        target = folder / f"{source.stem}-{date.today().isoformat()}.db"
        if not target.exists():
            unfinished = target.with_suffix(".part")
            with closing(sqlite3.connect(self.path)) as live, \
                    closing(sqlite3.connect(unfinished)) as copy:
                live.backup(copy)
            unfinished.replace(target)
        for old in sorted(folder.glob(f"{source.stem}-*.db"))[:-keep]:
            old.unlink()

    # who did what
    def log(self, patient_id, who, what):
        with self.connect() as db:
            db.execute("INSERT INTO activity (patient_id, who, what, at) "
                       "VALUES (?, ?, ?, ?)", (patient_id, who, what, now()))

    def activity(self, patient_id):
        return self._rows("SELECT who, what, at FROM activity WHERE patient_id = ? "
                          "ORDER BY id DESC", patient_id)

    # patients
    def add_patient(self, name, age, sex, summary, exposures, patient_id=None):
        patient_id = patient_id or uuid.uuid4().hex[:12]
        # The random part keeps this memory separate from any earlier database.
        bank_id = f"patient-{patient_id}-{uuid.uuid4().hex[:6]}"
        with self.connect() as db:
            db.execute("INSERT INTO patients (id, bank_id, name, age, sex, summary, "
                       "exposures) VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (patient_id, bank_id, name, age, sex, summary,
                        json.dumps(exposures)))
        return patient_id

    def patients(self):
        rows = self._rows("SELECT * FROM patients ORDER BY rowid")
        return [{**row, "exposures": json.loads(row["exposures"])} for row in rows]

    def patient(self, patient_id):
        return next((p for p in self.patients() if p["id"] == patient_id), None)

    def set_exposures(self, patient_id, exposures):
        with self.connect() as db:
            db.execute("UPDATE patients SET exposures = ?, version = version + 1 "
                       "WHERE id = ?", (json.dumps(exposures), patient_id))

    # results
    def add_results(self, patient_id, date, values):
        with self.connect() as db:
            db.executemany("INSERT OR REPLACE INTO results VALUES (?, ?, ?, ?)",
                           [(patient_id, name, date, value)
                            for name, value in values.items()])

    def results(self, patient_id):
        """Return {test name: [{"date", "value"}, ...]} from oldest to newest."""
        series = {}
        for row in self._rows("SELECT name, date, value FROM results WHERE "
                              "patient_id = ? ORDER BY date", patient_id):
            series.setdefault(row["name"], []).append(
                {"date": row["date"], "value": row["value"]})
        return series

    # records
    def add_record(self, patient_id, date, kind, text, practice_events=()):
        record_id = uuid.uuid4().hex
        with self.connect() as db:
            db.execute("INSERT INTO records (id, patient_id, date, kind, text, "
                       "practice_events) VALUES (?, ?, ?, ?, ?, ?)",
                       (record_id, patient_id, date, kind, text,
                        json.dumps(list(practice_events))))
            db.execute("UPDATE patients SET version = version + 1 WHERE id = ?",
                       (patient_id,))
        return record_id

    def records(self, patient_id):
        rows = self._rows("SELECT * FROM records WHERE patient_id = ? "
                          "ORDER BY date, rowid", patient_id)
        return [{**row, "practice_events": json.loads(row["practice_events"])}
                for row in rows]

    def mark_synced(self, record_ids):
        with self.connect() as db:
            db.executemany("UPDATE records SET synced = 1 WHERE id = ?",
                           [(record_id,) for record_id in record_ids])

    # what memory said
    def save_history(self, patient_id, version, answers):
        with self.connect() as db:
            db.execute("INSERT OR REPLACE INTO histories VALUES (?, ?, ?, ?)",
                       (patient_id, version, json.dumps(answers), now()))

    def history(self, patient_id):
        rows = self._rows("SELECT * FROM histories WHERE patient_id = ?", patient_id)
        return {**rows[0], "answers": json.loads(rows[0]["answers"])} if rows else None

    # doctors' decisions
    def add_decision(self, patient_id, system, seen, doctor, note, limit):
        decision_id = uuid.uuid4().hex
        limit = limit or {}
        with self.connect() as db:
            db.execute("INSERT INTO decisions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (decision_id, patient_id, system, json.dumps(seen), doctor, note,
                        limit.get("test"), limit.get("side"), limit.get("value"), now()))
        return decision_id

    def decisions(self, patient_id):
        rows = self._rows("SELECT * FROM decisions WHERE patient_id = ? "
                          "ORDER BY made_at DESC, rowid DESC", patient_id)
        return [{**row, "seen": json.loads(row["seen"])} for row in rows]

    # past events that a doctor says are wrong
    def add_correction(self, patient_id, system, event_date, doctor, note):
        with self.connect() as db:
            db.execute("INSERT INTO corrections VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (uuid.uuid4().hex, patient_id, system, event_date, doctor, note,
                        now()))

    def corrections(self, patient_id):
        return self._rows("SELECT * FROM corrections WHERE patient_id = ? "
                          "ORDER BY made_at DESC", patient_id)

    def remove_correction(self, patient_id, correction_id):
        with self.connect() as db:
            db.execute("DELETE FROM corrections WHERE patient_id = ? AND id = ?",
                       (patient_id, correction_id))

    # credits
    def reserve_questions(self, count, maximum):
        """Book questions before asking them. False if that would pass the maximum."""
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            used = db.execute("SELECT COALESCE(SUM(questions), 0) FROM usage").fetchone()[0]
            if used + count > maximum:
                return False
            if count:
                db.execute("INSERT INTO usage (questions, asked_at) VALUES (?, ?)",
                           (count, now()))
        return True

    def questions_used(self):
        return self._rows("SELECT COALESCE(SUM(questions), 0) AS n FROM usage")[0]["n"]
