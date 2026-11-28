"""SQLite storage for rooms and bookings. The only module in app/ that holds SQL.

Every method opens its own connection, because FastAPI runs requests on several threads.
Values always go into SQL through ? placeholders. This module checks no rules; the
service does that.
"""

from __future__ import annotations

import sqlite3
from contextlib import closing

ROOMS = [
    (1, "Quiet Room A", 2),
    (2, "Quiet Room B", 2),
    (3, "Group Room C", 6),
    (4, "Group Room D", 8),
]

class Repository:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        """Create the tables if missing, and add the four rooms if there are none (section 3)."""
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS rooms ("
                " id INTEGER PRIMARY KEY,"
                " name TEXT NOT NULL,"
                " capacity INTEGER NOT NULL)"
            )
            # AUTOINCREMENT: a cancelled booking's id is never given out again (D3).
            conn.execute(
                "CREATE TABLE IF NOT EXISTS bookings ("
                " id INTEGER PRIMARY KEY AUTOINCREMENT,"
                " room_id INTEGER NOT NULL REFERENCES rooms(id),"
                " date TEXT NOT NULL,"
                " start TEXT NOT NULL,"
                " end TEXT NOT NULL,"
                " booked_by TEXT NOT NULL)"
            )
            (count,) = conn.execute("SELECT COUNT(*) FROM rooms").fetchone()
            if count == 0:
                conn.executemany(
                    "INSERT INTO rooms (id, name, capacity) VALUES (?, ?, ?)", ROOMS
                )

    def list_rooms(self) -> list[dict]:
        with closing(self._connect()) as conn:
            rows = conn.execute("SELECT id, name, capacity FROM rooms ORDER BY id").fetchall()
        return [dict(row) for row in rows]

    def room_exists(self, room_id: int) -> bool:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT 1 FROM rooms WHERE id = ?", (room_id,)).fetchone()
        return row is not None

    def list_bookings(self, date: str, room_id: int | None = None) -> list[dict]:
        with closing(self._connect()) as conn:
            if room_id is None:
                rows = conn.execute(
                    "SELECT id, room_id, date, start, end, booked_by FROM bookings"
                    " WHERE date = ? ORDER BY room_id, start",
                    (date,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT id, room_id, date, start, end, booked_by FROM bookings"
                    " WHERE date = ? AND room_id = ? ORDER BY room_id, start",
                    (date, room_id),
                ).fetchall()
        return [dict(row) for row in rows]

    def has_overlap(self, room_id: int, date: str, start: str, end: str) -> bool:
        """True if a booking in this room on this date starts before `end` and ends after
        `start`. HH:MM strings are fixed width, so comparing them as text is correct."""
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT 1 FROM bookings"
                " WHERE room_id = ? AND date = ? AND start < ? AND ? < end"
                " LIMIT 1",
                (room_id, date, end, start),
            ).fetchone()
        return row is not None

    def insert_booking(
        self, room_id: int, date: str, start: str, end: str, booked_by: str
    ) -> dict:
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute(
                "INSERT INTO bookings (room_id, date, start, end, booked_by)"
                " VALUES (?, ?, ?, ?, ?)",
                (room_id, date, start, end, booked_by),
            )
            new_id = cursor.lastrowid
        return {
            "id": new_id,
            "room_id": room_id,
            "date": date,
            "start": start,
            "end": end,
            "booked_by": booked_by,
        }

    def delete_booking(self, booking_id: int) -> bool:
        """Remove the booking. True if one was removed, False if no booking had that id."""
        with closing(self._connect()) as conn, conn:
            cursor = conn.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
        return cursor.rowcount > 0
