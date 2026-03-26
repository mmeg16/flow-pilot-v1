from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from app.utils import current_year


STATUS_SEQUENCE = ("Received", "Under Review", "Confirmed", "In Progress", "Completed")
OPERATION_COLUMNS = (
    "created_at",
    "type",
    "reference_id",
    "customer_name",
    "phone_contact",
    "category_service",
    "urgency",
    "location",
    "notes",
    "status",
)


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS bookings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference_id TEXT UNIQUE NOT NULL,
                    chat_id INTEGER NOT NULL,
                    user_id INTEGER,
                    full_name TEXT NOT NULL,
                    phone_number TEXT NOT NULL,
                    service_type TEXT NOT NULL,
                    preferred_date TEXT NOT NULL,
                    preferred_time TEXT NOT NULL,
                    notes TEXT,
                    status TEXT NOT NULL DEFAULT 'Received',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS service_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference_id TEXT UNIQUE NOT NULL,
                    chat_id INTEGER NOT NULL,
                    user_id INTEGER,
                    customer_name TEXT NOT NULL DEFAULT '',
                    category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    urgency TEXT NOT NULL,
                    location TEXT NOT NULL,
                    contact_details TEXT NOT NULL,
                    notes TEXT,
                    status TEXT NOT NULL DEFAULT 'Received',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS handoff_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reference_id TEXT UNIQUE NOT NULL,
                    chat_id INTEGER NOT NULL,
                    user_id INTEGER,
                    full_name TEXT NOT NULL,
                    contact_details TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Open',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            self._ensure_column(conn, "service_requests", "customer_name", "TEXT NOT NULL DEFAULT ''")

    def next_reference(self, prefix: str, table: str) -> str:
        year = current_year()
        with self._connect() as conn:
            row = conn.execute(
                f"SELECT COUNT(*) AS total FROM {table} WHERE reference_id LIKE ?",
                (f"{prefix}-{year}-%",),
            ).fetchone()
        sequence = int(row["total"]) + 1
        return f"{prefix}-{year}-{sequence:04d}"

    def create_booking(self, payload: dict[str, Any]) -> str:
        reference_id = self.next_reference("BKG", "bookings")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO bookings (
                    reference_id, chat_id, user_id, full_name, phone_number,
                    service_type, preferred_date, preferred_time, notes, status
                )
                VALUES (:reference_id, :chat_id, :user_id, :full_name, :phone_number,
                        :service_type, :preferred_date, :preferred_time, :notes, :status)
                """,
                {**payload, "reference_id": reference_id, "status": "Received"},
            )
        return reference_id

    def create_service_request(self, payload: dict[str, Any]) -> str:
        reference_id = self.next_reference("SRV", "service_requests")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO service_requests (
                    reference_id, chat_id, user_id, customer_name, category, description,
                    urgency, location, contact_details, notes, status
                )
                VALUES (:reference_id, :chat_id, :user_id, :customer_name, :category, :description,
                        :urgency, :location, :contact_details, :notes, :status)
                """,
                {**payload, "reference_id": reference_id, "status": "Received"},
            )
        return reference_id

    def create_handoff(self, payload: dict[str, Any]) -> str:
        reference_id = self.next_reference("HOF", "handoff_requests")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO handoff_requests (
                    reference_id, chat_id, user_id, full_name,
                    contact_details, reason, status
                )
                VALUES (:reference_id, :chat_id, :user_id, :full_name,
                        :contact_details, :reason, :status)
                """,
                {**payload, "reference_id": reference_id, "status": "Open"},
            )
        return reference_id

    def find_status(self, reference_id: str) -> sqlite3.Row | None:
        queries = (
            "SELECT reference_id, status, created_at, 'Booking' AS kind FROM bookings WHERE reference_id = ?",
            "SELECT reference_id, status, created_at, 'Service Request' AS kind FROM service_requests WHERE reference_id = ?",
            "SELECT reference_id, status, created_at, 'Human Handoff' AS kind FROM handoff_requests WHERE reference_id = ?",
        )
        with self._connect() as conn:
            for query in queries:
                row = conn.execute(query, (reference_id,)).fetchone()
                if row:
                    return row
        return None

    def recent_submissions(self, limit: int = 10) -> list[sqlite3.Row]:
        query = """
            SELECT reference_id, status, created_at, 'Booking' AS type FROM bookings
            UNION ALL
            SELECT reference_id, status, created_at, 'Service Request' AS type FROM service_requests
            UNION ALL
            SELECT reference_id, status, created_at, 'Human Handoff' AS type FROM handoff_requests
            ORDER BY created_at DESC
            LIMIT ?
        """
        with self._connect() as conn:
            return conn.execute(query, (limit,)).fetchall()

    def counts(self) -> dict[str, int]:
        with self._connect() as conn:
            bookings = conn.execute("SELECT COUNT(*) AS total FROM bookings").fetchone()["total"]
            requests = conn.execute("SELECT COUNT(*) AS total FROM service_requests").fetchone()["total"]
            open_handoffs = conn.execute(
                "SELECT COUNT(*) AS total FROM handoff_requests WHERE status != 'Closed'"
            ).fetchone()["total"]
            completed = conn.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM bookings WHERE status = 'Completed') +
                    (SELECT COUNT(*) FROM service_requests WHERE status = 'Completed') +
                    (SELECT COUNT(*) FROM handoff_requests WHERE status = 'Closed') AS total
                """
            ).fetchone()["total"]
        handoffs = self._count_table("handoff_requests")
        total_records = int(bookings + requests + handoffs)
        return {
            "bookings": int(bookings),
            "requests": int(requests),
            "handoffs": handoffs,
            "open_handoffs": int(open_handoffs),
            "open_items": int(total_records - completed),
            "completed_items": int(completed),
            "total_records": total_records,
        }

    def update_status(self, reference_id: str, status: str) -> bool:
        tables = ("bookings", "service_requests", "handoff_requests")
        with self._connect() as conn:
            for table in tables:
                cursor = conn.execute(
                    f"UPDATE {table} SET status = ? WHERE reference_id = ?",
                    (status, reference_id),
                )
                if cursor.rowcount:
                    return True
        return False

    def get_operational_record(self, reference_id: str) -> sqlite3.Row | None:
        query = """
            SELECT created_at, 'Booking' AS type, reference_id,
                   full_name AS customer_name,
                   phone_number AS phone_contact,
                   service_type AS category_service,
                   '' AS urgency,
                   '' AS location,
                   COALESCE(notes, '') AS notes,
                   status
            FROM bookings
            WHERE reference_id = ?
            UNION ALL
            SELECT created_at, 'Service Request' AS type, reference_id,
                   customer_name,
                   contact_details AS phone_contact,
                   category AS category_service,
                   urgency,
                   location,
                   TRIM(description || CASE WHEN notes IS NOT NULL AND notes != '' THEN ' | Notes: ' || notes ELSE '' END) AS notes,
                   status
            FROM service_requests
            WHERE reference_id = ?
            UNION ALL
            SELECT created_at, 'Human Handoff' AS type, reference_id,
                   full_name AS customer_name,
                   contact_details AS phone_contact,
                   'Human Follow-Up' AS category_service,
                   '' AS urgency,
                   '' AS location,
                   reason AS notes,
                   status
            FROM handoff_requests
            WHERE reference_id = ?
            LIMIT 1
        """
        with self._connect() as conn:
            return conn.execute(query, (reference_id, reference_id, reference_id)).fetchone()

    def recent_operational_records(self, limit: int = 10) -> list[sqlite3.Row]:
        query = """
            SELECT created_at, 'Booking' AS type, reference_id,
                   full_name AS customer_name,
                   phone_number AS phone_contact,
                   service_type AS category_service,
                   '' AS urgency,
                   '' AS location,
                   COALESCE(notes, '') AS notes,
                   status
            FROM bookings
            UNION ALL
            SELECT created_at, 'Service Request' AS type, reference_id,
                   customer_name,
                   contact_details AS phone_contact,
                   category AS category_service,
                   urgency,
                   location,
                   TRIM(description || CASE WHEN notes IS NOT NULL AND notes != '' THEN ' | Notes: ' || notes ELSE '' END) AS notes,
                   status
            FROM service_requests
            UNION ALL
            SELECT created_at, 'Human Handoff' AS type, reference_id,
                   full_name AS customer_name,
                   contact_details AS phone_contact,
                   'Human Follow-Up' AS category_service,
                   '' AS urgency,
                   '' AS location,
                   reason AS notes,
                   status
            FROM handoff_requests
            ORDER BY created_at DESC
            LIMIT ?
        """
        with self._connect() as conn:
            return conn.execute(query, (limit,)).fetchall()

    def category_distribution(self) -> list[sqlite3.Row]:
        query = """
            SELECT category_service AS label, COUNT(*) AS total
            FROM (
                SELECT service_type AS category_service FROM bookings
                UNION ALL
                SELECT category AS category_service FROM service_requests
                UNION ALL
                SELECT 'Human Follow-Up' AS category_service FROM handoff_requests
            )
            GROUP BY category_service
            ORDER BY total DESC, label ASC
        """
        with self._connect() as conn:
            return conn.execute(query).fetchall()

    def urgency_distribution(self) -> list[sqlite3.Row]:
        with self._connect() as conn:
            return conn.execute(
                """
                SELECT urgency AS label, COUNT(*) AS total
                FROM service_requests
                GROUP BY urgency
                ORDER BY total DESC, label ASC
                """
            ).fetchall()

    def status_distribution(self) -> list[sqlite3.Row]:
        query = """
            SELECT status AS label, COUNT(*) AS total
            FROM (
                SELECT status FROM bookings
                UNION ALL
                SELECT status FROM service_requests
                UNION ALL
                SELECT status FROM handoff_requests
            )
            GROUP BY status
            ORDER BY total DESC, label ASC
        """
        with self._connect() as conn:
            return conn.execute(query).fetchall()

    def daily_submissions(self, days: int = 7) -> list[sqlite3.Row]:
        query = """
            SELECT submission_date AS label, COUNT(*) AS total
            FROM (
                SELECT DATE(created_at) AS submission_date FROM bookings
                UNION ALL
                SELECT DATE(created_at) AS submission_date FROM service_requests
                UNION ALL
                SELECT DATE(created_at) AS submission_date FROM handoff_requests
            )
            GROUP BY submission_date
            ORDER BY submission_date DESC
            LIMIT ?
        """
        with self._connect() as conn:
            rows = conn.execute(query, (days,)).fetchall()
        return list(reversed(rows))

    def _count_table(self, table: str) -> int:
        with self._connect() as conn:
            return int(conn.execute(f"SELECT COUNT(*) AS total FROM {table}").fetchone()["total"])

    @staticmethod
    def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
        columns = [row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
        if column not in columns:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")

    def seed_demo_data(self) -> None:
        with self._connect() as conn:
            existing = conn.execute("SELECT COUNT(*) AS total FROM bookings").fetchone()["total"]
            if existing:
                return
            year = current_year()
            current_timestamp = datetime(year, 3, 18, 9, 30, 0).strftime("%Y-%m-%d %H:%M:%S")
            conn.executemany(
                """
                INSERT INTO bookings (
                    reference_id, chat_id, user_id, full_name, phone_number,
                    service_type, preferred_date, preferred_time, notes, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (f"BKG-{year}-0005", 111, 111, "Maya Hassan", "+201000000001", "Consultation Session", f"22 Mar {year}", "11:00 AM", "Needs a scope review before confirming.", "Confirmed", f"{year}-03-16 09:20:00"),
                    (f"BKG-{year}-0006", 112, 112, "Omar Saleh", "+201000000002", "On-Site Visit", f"23 Mar {year}", "02:30 PM", "Office access is available after 2 PM.", "Received", f"{year}-03-17 11:05:00"),
                ],
            )
            conn.executemany(
                """
                INSERT INTO service_requests (
                    reference_id, chat_id, user_id, customer_name, category, description,
                    urgency, location, contact_details, notes, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (f"SRV-{year}-0010", 113, 113, "Northstar Operations", "Technical Issue", "The office network cabinet is showing repeated faults and needs a technician visit.", "High", "Nasr City, Cairo", "operations@northstar.example | +201000000003", "Issue started this morning and affects multiple staff members.", "Under Review", f"{year}-03-17 10:15:00"),
                    (f"SRV-{year}-0011", 114, 114, "Sara Mahmoud", "New Service Request", "Need a monthly support arrangement for a growing service desk team.", "Medium", "6th of October", "sara@orbit.example | +201000000004", "Looking for a proposal and onboarding timeline.", "Received", f"{year}-03-17 12:40:00"),
                ],
            )
            conn.executemany(
                """
                INSERT INTO handoff_requests (
                    reference_id, chat_id, user_id, full_name, contact_details, reason, status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (f"HOF-{year}-0002", 115, 115, "Hany Adel", "+201000000005", "Needs pricing clarification before approving an installation visit.", "Open", current_timestamp),
                ],
            )
