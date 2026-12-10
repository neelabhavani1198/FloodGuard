"""SQLite database initialization and data access helpers for FloodGuard AI."""

from contextlib import contextmanager
from datetime import datetime, timedelta
import re
import sqlite3

from config import DB_PATH, REQUEST_STATUSES


@contextmanager
def get_connection():
    """Yield a SQLite connection with dictionary-style row access and close it cleanly."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def parse_numeric_quantity(quantity_text):
    """Extract leading integer quantity from free-text input such as '500 litres'."""
    if quantity_text is None:
        return 0
    match = re.search(r"\d+", str(quantity_text).replace(",", ""))
    return int(match.group(0)) if match else 0


def init_db():
    """Create database tables if missing and insert sample data on first run."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS emergency_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                requester_name TEXT NOT NULL DEFAULT 'Anonymous Citizen',
                location_id TEXT NOT NULL,
                location_name TEXT NOT NULL,
                people_affected INTEGER NOT NULL,
                need_category TEXT NOT NULL,
                quantity_required TEXT NOT NULL,
                quantity_numeric INTEGER NOT NULL DEFAULT 0,
                additional_info TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Pending',
                coordinator_notes TEXT DEFAULT '',
                is_sample INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS coordinator_adjustments (
                location_id TEXT PRIMARY KEY,
                adjusted_affected_people INTEGER,
                buffer_days INTEGER NOT NULL DEFAULT 2,
                water_per_person_day REAL NOT NULL DEFAULT 3.0,
                food_per_person_day REAL NOT NULL DEFAULT 2.0,
                blanket_ratio REAL NOT NULL DEFAULT 0.25,
                notes TEXT DEFAULT '',
                updated_at TEXT NOT NULL
            )
            """
        )

        existing_count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM emergency_requests"
        ).fetchone()["cnt"]

        if existing_count == 0:
            _seed_sample_requests(conn)
        conn.commit()


def _seed_sample_requests(conn):
    """Insert clearly labeled sample emergency requests for initial demonstration."""
    now = datetime.now()
    sample_rows = [
        (
            "Ramesh Kalita",
            "guwahati",
            "Guwahati (Kamrup Metro)",
            145,
            "Drinking water",
            "900 litres",
            "Low-lying ward handpumps submerged; clean drinking water urgently needed.",
            "Pending",
            "Sample baseline record",
            1,
            (now - timedelta(hours=3)).isoformat(timespec="seconds"),
        ),
        (
            "Meera Devi",
            "guwahati",
            "Guwahati (Kamrup Metro)",
            90,
            "Temporary shelter",
            "20 family tarpaulins",
            "Water entered ground-floor homes near riverside road.",
            "Under Review",
            "Checking nearby school shelter capacity",
            1,
            (now - timedelta(hours=5)).isoformat(timespec="seconds"),
        ),
        (
            "Joseph Mathew",
            "kochi",
            "Kochi (Ernakulam)",
            110,
            "Food",
            "250 dry food packets",
            "Tidal backwater surge cut off local road access.",
            "Approved",
            "Dispatch queued from district depot",
            1,
            (now - timedelta(hours=7)).isoformat(timespec="seconds"),
        ),
        (
            "Sunita Kumari",
            "patna",
            "Patna (Danapur)",
            180,
            "Medicines",
            "45 basic medical kits",
            "Elderly residents and children need fever and waterborne infection medicines.",
            "Pending",
            "Sample baseline record",
            1,
            (now - timedelta(hours=2)).isoformat(timespec="seconds"),
        ),
        (
            "Arjun Nair",
            "mumbai",
            "Mumbai (Kurla-Mithi)",
            120,
            "Drinking water",
            "600 litres",
            "Temporary power cut affected overhead water pumping.",
            "Under Review",
            "Verifying ward collection point",
            1,
            (now - timedelta(hours=9)).isoformat(timespec="seconds"),
        ),
        (
            "Prakash Mohanty",
            "bhubaneswar",
            "Bhubaneswar (Mahanadi Belt)",
            85,
            "Blankets and clothing",
            "100 blankets",
            "Night temperature dropped after persistent showers.",
            "Completed",
            "Delivered by volunteer unit B",
            1,
            (now - timedelta(days=1)).isoformat(timespec="seconds"),
        ),
        (
            "Kavita Rawat",
            "rishikesh",
            "Rishikesh (Tehri Foothills)",
            65,
            "Blankets and clothing",
            "80 warm blankets",
            "Hillside camp residents facing chilly night winds.",
            "Pending",
            "Sample baseline record",
            1,
            (now - timedelta(hours=4)).isoformat(timespec="seconds"),
        ),
        (
            "Lakshmi Narayanan",
            "chennai",
            "Chennai (Velachery)",
            95,
            "Other essential supplies",
            "40 hygiene & torch kits",
            "Waterlogged lane requires solar torches and sanitation supplies.",
            "Approved",
            "Included in south zone relief van",
            1,
            (now - timedelta(hours=11)).isoformat(timespec="seconds"),
        ),
    ]

    for (
        name,
        loc_id,
        loc_name,
        affected,
        category,
        qty_text,
        info,
        status,
        notes,
        is_sample,
        ts,
    ) in sample_rows:
        conn.execute(
            """
            INSERT INTO emergency_requests (
                requester_name, location_id, location_name, people_affected,
                need_category, quantity_required, quantity_numeric, additional_info,
                status, coordinator_notes, is_sample, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                name,
                loc_id,
                loc_name,
                affected,
                category,
                qty_text,
                parse_numeric_quantity(qty_text),
                info,
                status,
                notes,
                is_sample,
                ts,
                ts,
            ),
        )


def list_requests(status_filter=None, location_id=None, category_filter=None):
    """Fetch emergency requests with optional filters, newest first."""
    query = "SELECT * FROM emergency_requests WHERE 1=1"
    params = []

    if status_filter and status_filter != "All":
        query += " AND status = ?"
        params.append(status_filter)
    if location_id and location_id != "All":
        query += " AND location_id = ?"
        params.append(location_id)
    if category_filter and category_filter != "All":
        query += " AND need_category = ?"
        params.append(category_filter)

    query += " ORDER BY datetime(created_at) DESC, id DESC"
    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def create_request(data):
    """Insert a new citizen emergency request and return the created row."""
    now = datetime.now().isoformat(timespec="seconds")
    requester_name = (data.get("requester_name") or "").strip() or "Anonymous Citizen"
    location_id = (data.get("location_id") or "custom").strip()
    location_name = (data.get("location_name") or "").strip()
    people_affected = max(1, int(data.get("people_affected") or 1))
    need_category = (data.get("need_category") or "").strip()
    quantity_required = (data.get("quantity_required") or "").strip()
    additional_info = (data.get("additional_info") or "").strip()
    quantity_numeric = parse_numeric_quantity(quantity_required)

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO emergency_requests (
                requester_name, location_id, location_name, people_affected,
                need_category, quantity_required, quantity_numeric, additional_info,
                status, coordinator_notes, is_sample, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Pending', '', 0, ?, ?)
            """,
            (
                requester_name,
                location_id,
                location_name,
                people_affected,
                need_category,
                quantity_required,
                quantity_numeric,
                additional_info,
                now,
                now,
            ),
        )
        new_id = cursor.lastrowid
        conn.commit()
        row = conn.execute(
            "SELECT * FROM emergency_requests WHERE id = ?", (new_id,)
        ).fetchone()
    return dict(row)


def update_request_status(request_id, status, coordinator_notes=None):
    """Update status and optional coordinator notes for a specific request."""
    if status not in REQUEST_STATUSES:
        raise ValueError(f"Invalid status: {status}")

    now = datetime.now().isoformat(timespec="seconds")
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT * FROM emergency_requests WHERE id = ?", (request_id,)
        ).fetchone()
        if not existing:
            return None

        notes = existing["coordinator_notes"] if coordinator_notes is None else coordinator_notes
        conn.execute(
            """
            UPDATE emergency_requests
            SET status = ?, coordinator_notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (status, notes, now, request_id),
        )
        conn.commit()
        updated = conn.execute(
            "SELECT * FROM emergency_requests WHERE id = ?", (request_id,)
        ).fetchone()
    return dict(updated)


def get_request_aggregates():
    """Return aggregate counts and per-location request statistics."""
    with get_connection() as conn:
        totals = conn.execute(
            """
            SELECT
                COUNT(*) AS total_requests,
                COALESCE(SUM(CASE WHEN status != 'Completed' THEN people_affected ELSE 0 END), 0) AS active_people_affected,
                COALESCE(SUM(people_affected), 0) AS total_people_reported,
                COALESCE(SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END), 0) AS pending_count,
                COALESCE(SUM(CASE WHEN status = 'Under Review' THEN 1 ELSE 0 END), 0) AS under_review_count,
                COALESCE(SUM(CASE WHEN status = 'Approved' THEN 1 ELSE 0 END), 0) AS approved_count,
                COALESCE(SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END), 0) AS completed_count
            FROM emergency_requests
            """
        ).fetchone()

        by_location = conn.execute(
            """
            SELECT
                location_id,
                location_name,
                COUNT(*) AS request_count,
                COALESCE(SUM(CASE WHEN status != 'Completed' THEN 1 ELSE 0 END), 0) AS active_request_count,
                COALESCE(SUM(CASE WHEN status != 'Completed' THEN people_affected ELSE 0 END), 0) AS active_people_affected,
                COALESCE(SUM(people_affected), 0) AS total_people_reported
            FROM emergency_requests
            GROUP BY location_id, location_name
            """
        ).fetchall()

        by_category = conn.execute(
            """
            SELECT
                need_category,
                COUNT(*) AS request_count,
                COALESCE(SUM(quantity_numeric), 0) AS total_quantity_numeric
            FROM emergency_requests
            WHERE status != 'Completed'
            GROUP BY need_category
            """
        ).fetchall()

        by_loc_cat = conn.execute(
            """
            SELECT
                location_id,
                need_category,
                COUNT(*) AS request_count,
                COALESCE(SUM(quantity_numeric), 0) AS total_quantity_numeric
            FROM emergency_requests
            WHERE status != 'Completed'
            GROUP BY location_id, need_category
            """
        ).fetchall()

    return {
        "totals": dict(totals),
        "by_location": {row["location_id"]: dict(row) for row in by_location},
        "by_category": [dict(row) for row in by_category],
        "by_location_category": [dict(row) for row in by_loc_cat],
    }


def get_coordinator_adjustment(location_id):
    """Fetch saved coordinator calculation overrides for a location, if any."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM coordinator_adjustments WHERE location_id = ?",
            (location_id,),
        ).fetchone()
    return dict(row) if row else None


def save_coordinator_adjustment(location_id, payload):
    """Save or update coordinator smart-needs adjustment parameters."""
    now = datetime.now().isoformat(timespec="seconds")
    adjusted_people = payload.get("adjusted_affected_people")
    if adjusted_people is not None and adjusted_people != "":
        adjusted_people = max(0, int(adjusted_people))
    else:
        adjusted_people = None

    buffer_days = max(1, min(14, int(payload.get("buffer_days", 2))))
    water_ppd = max(1.0, min(20.0, float(payload.get("water_per_person_day", 3.0))))
    food_ppd = max(1.0, min(10.0, float(payload.get("food_per_person_day", 2.0))))
    blanket_ratio = max(0.0, min(2.0, float(payload.get("blanket_ratio", 0.25))))
    notes = (payload.get("notes") or "").strip()

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO coordinator_adjustments (
                location_id, adjusted_affected_people, buffer_days,
                water_per_person_day, food_per_person_day, blanket_ratio,
                notes, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(location_id) DO UPDATE SET
                adjusted_affected_people = excluded.adjusted_affected_people,
                buffer_days = excluded.buffer_days,
                water_per_person_day = excluded.water_per_person_day,
                food_per_person_day = excluded.food_per_person_day,
                blanket_ratio = excluded.blanket_ratio,
                notes = excluded.notes,
                updated_at = excluded.updated_at
            """,
            (
                location_id,
                adjusted_people,
                buffer_days,
                water_ppd,
                food_ppd,
                blanket_ratio,
                notes,
                now,
            ),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM coordinator_adjustments WHERE location_id = ?",
            (location_id,),
        ).fetchone()
    return dict(row)


def reset_coordinator_adjustment(location_id):
    """Remove coordinator override so AI defaults are restored."""
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM coordinator_adjustments WHERE location_id = ?",
            (location_id,),
        )
        conn.commit()
