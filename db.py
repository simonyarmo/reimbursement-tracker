import sqlite3
import json
from pathlib import Path
import constants


def _resolve(db_path) -> Path:
    return Path(db_path) if db_path else constants.DB_PATH


def get_connection(db_path=None) -> sqlite3.Connection:
    path = _resolve(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path=None):
    with get_connection(db_path) as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS trips (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                start_date  TEXT NOT NULL,
                end_date    TEXT NOT NULL,
                created_at  TEXT NOT NULL DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS travel (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                trip_id     INTEGER NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
                mode        TEXT NOT NULL,
                legs        TEXT NOT NULL,
                roundtrip   INTEGER NOT NULL DEFAULT 0,
                total_miles REAL NOT NULL,
                rate        REAL NOT NULL,
                total_amt   REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS food_entries (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                trip_id     INTEGER NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
                entry_date  TEXT NOT NULL,
                breakfast   INTEGER NOT NULL DEFAULT 1,
                lunch       INTEGER NOT NULL DEFAULT 1,
                dinner      INTEGER NOT NULL DEFAULT 1,
                incidentals INTEGER NOT NULL DEFAULT 1,
                day_total   REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS hotel (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                trip_id      INTEGER NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
                hotel_name   TEXT,
                total_cost   REAL NOT NULL,
                receipt_file TEXT,
                no_receipt   INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value REAL NOT NULL
            );
        """)


def save_trip(start_date: str, end_date: str, db_path=None) -> int:
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO trips (start_date, end_date) VALUES (?, ?)",
            (start_date, end_date)
        )
        return cur.lastrowid


def save_travel(trip_id: int, mode: str, legs: list, roundtrip: bool,
                total_miles: float, rate: float, total_amt: float, db_path=None):
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO travel (trip_id, mode, legs, roundtrip, total_miles, rate, total_amt) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (trip_id, mode, json.dumps(legs), int(roundtrip), total_miles, rate, total_amt)
        )


def save_food_entry(trip_id: int, entry_date: str, breakfast: bool, lunch: bool,
                    dinner: bool, incidentals: bool, day_total: float, db_path=None):
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO food_entries (trip_id, entry_date, breakfast, lunch, dinner, incidentals, day_total) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (trip_id, entry_date, int(breakfast), int(lunch), int(dinner), int(incidentals), day_total)
        )


def save_hotel(trip_id: int, hotel_name, total_cost: float,
               receipt_file, no_receipt: bool, db_path=None):
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO hotel (trip_id, hotel_name, total_cost, receipt_file, no_receipt) "
            "VALUES (?, ?, ?, ?, ?)",
            (trip_id, hotel_name, total_cost, receipt_file, int(no_receipt))
        )


def get_all_trips(db_path=None) -> list[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute("""
            SELECT
                t.id,
                t.start_date,
                t.end_date,
                COALESCE(tr.total_amt, 0.0)        AS travel_total,
                COALESCE(SUM(f.day_total), 0.0)    AS food_total,
                COALESCE(h.total_cost, 0.0)        AS hotel_total,
                COALESCE(tr.total_amt, 0.0)
                    + COALESCE(SUM(f.day_total), 0.0)
                    + COALESCE(h.total_cost, 0.0)  AS grand_total
            FROM trips t
            LEFT JOIN travel      tr ON tr.trip_id = t.id
            LEFT JOIN food_entries f ON f.trip_id  = t.id
            LEFT JOIN hotel        h ON h.trip_id  = t.id
            GROUP BY t.id
            ORDER BY t.start_date ASC
        """).fetchall()
        return [dict(row) for row in rows]


def get_trip_detail(trip_id: int, db_path=None) -> dict:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT id, start_date, end_date FROM trips WHERE id = ?", (trip_id,)
        ).fetchone()
        if row is None:
            raise ValueError(f"No trip found with id={trip_id}")
        trip = dict(row)

        travel_row = conn.execute(
            "SELECT * FROM travel WHERE trip_id = ?", (trip_id,)
        ).fetchone()
        travel = None
        if travel_row:
            travel = dict(travel_row)
            travel["legs"] = json.loads(travel["legs"])
            travel["roundtrip"] = bool(travel["roundtrip"])

        food_rows = conn.execute(
            "SELECT * FROM food_entries WHERE trip_id = ? ORDER BY entry_date", (trip_id,)
        ).fetchall()
        food = []
        for row in food_rows:
            entry = dict(row)
            entry["breakfast"] = bool(entry["breakfast"])
            entry["lunch"] = bool(entry["lunch"])
            entry["dinner"] = bool(entry["dinner"])
            entry["incidentals"] = bool(entry["incidentals"])
            food.append(entry)

        hotel_row = conn.execute(
            "SELECT * FROM hotel WHERE trip_id = ?", (trip_id,)
        ).fetchone()
        hotel = None
        if hotel_row:
            hotel = dict(hotel_row)
            hotel["no_receipt"] = bool(hotel["no_receipt"])

        return {**trip, "travel": travel, "food": food, "hotel": hotel}


def delete_trip(trip_id: int, db_path=None):
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM trips WHERE id = ?", (trip_id,))


def get_trips_for_period(start: str, end: str, db_path=None) -> list[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT id FROM trips WHERE start_date >= ? AND start_date <= ? ORDER BY start_date ASC",
            (start, end)
        ).fetchall()
    return [get_trip_detail(row["id"], db_path) for row in rows]


def get_settings(db_path=None) -> dict[str, float]:
    defaults = {
        "mileage_rate": constants.MILEAGE_RATE,
        "breakfast":    constants.MEAL_RATES["breakfast"],
        "lunch":        constants.MEAL_RATES["lunch"],
        "dinner":       constants.MEAL_RATES["dinner"],
        "incidentals":  constants.MEAL_RATES["incidentals"],
    }
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
    stored = {row["key"]: row["value"] for row in rows}
    return {k: stored.get(k, defaults[k]) for k in defaults}


_SETTINGS_KEYS = frozenset({"mileage_rate", "breakfast", "lunch", "dinner", "incidentals"})


def save_settings(rates: dict[str, float], db_path=None) -> None:
    unknown = set(rates) - _SETTINGS_KEYS
    if unknown:
        raise ValueError(f"Unknown setting keys: {unknown}")
    with get_connection(db_path) as conn:
        for key, value in rates.items():
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )
