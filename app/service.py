"""The rules R1 to R11 of docs/spec.md, section 5.

The service checks every rule and raises a ServiceError from app.models when one is
broken. It knows nothing about HTTP and holds no SQL: it calls the repository for data.
"""

from __future__ import annotations

import json
import re
from datetime import date as Date
from typing import Any

from app.models import (
    BookingNotFound,
    BookingRequest,
    DailyLimit,
    InvalidName,
    InvalidRequest,
    InvalidTime,
    Overlap,
    RoomNotFound,
)
from app.repository import Repository

# [0-9], not \d (which also matches other scripts' digits), and always with fullmatch,
# since $ also matches before a trailing newline.
DATE_FORMAT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
TIME_FORMAT = re.compile(r"[0-9]{2}:[0-9]{2}")
INTEGER = re.compile(r"-?[0-9]+")

FIELDS = ("room_id", "date", "start", "end", "booked_by")
STRING_FIELDS = ("date", "start", "end", "booked_by")

NAME_MAX = 40
DAILY_LIMIT = 2  # bookings per person per date (R11)
OPENS = 8 * 60  # 08:00
CLOSES = 22 * 60  # 22:00
LONGEST = 180  # minutes

# Ids are stored as 64-bit integers, so no room or booking can have an id outside this
# range. Checking first turns a huge id into "not found" instead of a database error.
LARGEST_ID = 2**63 - 1


def is_real_date(text: str) -> bool:
    """True if text is exactly YYYY-MM-DD and a real calendar day (R2, R3)."""
    if not DATE_FORMAT.fullmatch(text):
        return False
    year, month, day = (int(part) for part in text.split("-"))
    try:
        Date(year, month, day)
    except ValueError:
        return False
    return True


def is_time(text: str) -> bool:
    """True if text is exactly HH:MM from 00:00 to 23:59 (R3)."""
    if not TIME_FORMAT.fullmatch(text):
        return False
    hours, minutes = (int(part) for part in text.split(":"))
    return hours <= 23 and minutes <= 59


def to_minutes(text: str) -> int:
    hours, minutes = (int(part) for part in text.split(":"))
    return hours * 60 + minutes


def could_exist(id_: int) -> bool:
    return -LARGEST_ID - 1 <= id_ <= LARGEST_ID


class BookingService:
    def __init__(self, repo: Repository) -> None:
        self.repo = repo

    # ---------- R1 ----------

    def list_rooms(self) -> list[dict]:
        return self.repo.list_rooms()

    # ---------- R2 ----------

    def list_bookings(self, date: str | None, room_id: str | None = None) -> list[dict]:
        # D4: date is checked before room_id.
        if date is None:
            raise InvalidRequest("The date query parameter is required.")
        if not is_real_date(date):
            raise InvalidRequest("The date must be a real day written as YYYY-MM-DD.")
        if room_id is None:
            return self.repo.list_bookings(date)
        # D4: an integer is an optional minus sign followed by digits.
        if not INTEGER.fullmatch(room_id):
            raise InvalidRequest("The room_id query parameter must be an integer.")
        # int() refuses strings of more than 4300 digits, so count the digits first.
        # The sign and leading zeros do not count: 0001 is room 1, -0001 is -1.
        significant = room_id.lstrip("-").lstrip("0") or "0"
        if len(significant) > len(str(LARGEST_ID)):
            raise RoomNotFound("There is no room with that room_id.")
        room = -int(significant) if room_id.startswith("-") else int(significant)
        if not could_exist(room) or not self.repo.room_exists(room):
            raise RoomNotFound(f"There is no room with id {room}.")
        return self.repo.list_bookings(date, room)

    # ---------- R3 to R7 in the order R9 gives, then R11 ----------
    # R9 lists R3 to R7 only. R11 comes after R7: the acceptance test
    # test_r11_overlap_reported_before_daily_limit expects overlap when both are broken.

    def create_booking(self, raw: bytes) -> dict:
        request = self._parse_request(raw)  # R3
        name = self._check_name(request.booked_by)  # R4
        self._check_times(request.start, request.end)  # R5
        if not could_exist(request.room_id) or not self.repo.room_exists(request.room_id):
            raise RoomNotFound(f"There is no room with id {request.room_id}.")  # R6

        def check_conflicts(overlaps: bool, names_on_date: list[str]) -> None:
            """R7, then R11. The repository calls this inside the write transaction that
            also does the insert (ADR 0001), so no other booking can slip in between."""
            if overlaps:
                raise Overlap("The room is already booked for part of that time.")  # R7
            if self._bookings_held(name, names_on_date) >= DAILY_LIMIT:
                raise DailyLimit(
                    f"One person may hold at most {DAILY_LIMIT} bookings on the same date."
                )  # R11

        # The only write, and only if check_conflicts passes (R9: a failed request changes nothing).
        return self.repo.insert_booking_checked(
            request.room_id, request.date, request.start, request.end, name, check_conflicts
        )

    @staticmethod
    def _bookings_held(name: str, names_on_date: list[str]) -> int:
        """R11: how many of the bookings on the date, in any room, belong to the person
        called `name`. Same person: equal after str.strip() and ignoring case (str.casefold())."""
        person = name.strip().casefold()
        return sum(1 for booked_by in names_on_date if booked_by.strip().casefold() == person)

    @staticmethod
    def _parse_request(raw: bytes) -> BookingRequest:
        """R3. D5: the body is read as JSON whatever the Content-Type header says."""
        try:
            body: Any = json.loads(raw)
        except ValueError:  # also covers bytes that are not valid UTF-8
            raise InvalidRequest("The request body is not valid JSON.") from None
        if not isinstance(body, dict):
            raise InvalidRequest("The request body must be a JSON object.")
        for field in FIELDS:
            if field not in body:
                raise InvalidRequest(f"The field {field} is missing.")
        # D1: a JSON integer only. bool is a subclass of int, so isinstance is not enough.
        if type(body["room_id"]) is not int:
            raise InvalidRequest("The field room_id must be an integer.")
        for field in STRING_FIELDS:
            if not isinstance(body[field], str):
                raise InvalidRequest(f"The field {field} must be a string.")
        if not is_real_date(body["date"]):
            raise InvalidRequest("The field date must be a real day written as YYYY-MM-DD.")
        for field in ("start", "end"):
            if not is_time(body[field]):
                raise InvalidRequest(f"The field {field} must be a time from 00:00 to 23:59 written as HH:MM.")
        # Fields not listed in R3 are ignored.
        return BookingRequest(*(body[field] for field in FIELDS))

    @staticmethod
    def _check_name(booked_by: str) -> str:
        """R4. D2: trimmed with str.strip(), length counted in characters."""
        name = booked_by.strip()
        if not 1 <= len(name) <= NAME_MAX:
            raise InvalidName(f"The name must be 1 to {NAME_MAX} characters long.")
        return name

    @staticmethod
    def _check_times(start: str, end: str) -> None:
        """R5."""
        if start[3:] not in ("00", "30") or end[3:] not in ("00", "30"):
            raise InvalidTime("Start and end must be on the hour or half hour.")
        first, last = to_minutes(start), to_minutes(end)
        if first < OPENS or last > CLOSES:
            raise InvalidTime("Bookings must be between 08:00 and 22:00.")
        if first >= last:
            raise InvalidTime("The start time must be before the end time.")
        if last - first > LONGEST:
            raise InvalidTime("A booking can last at most 3 hours.")

    # ---------- R8 ----------

    def cancel_booking(self, booking_id: str) -> None:
        if not INTEGER.fullmatch(booking_id):
            raise InvalidRequest("The booking id must be an integer.")
        # int() refuses strings of more than 4300 digits, so count the digits first.
        # The sign and leading zeros do not count: -0005 is -5.
        significant = booking_id.lstrip("-").lstrip("0") or "0"
        if len(significant) > len(str(LARGEST_ID)):
            raise BookingNotFound("There is no booking with that id.")
        number = -int(significant) if booking_id.startswith("-") else int(significant)
        if not could_exist(number) or not self.repo.delete_booking(number):
            raise BookingNotFound(f"There is no booking with id {number}.")
