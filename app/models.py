"""Request shapes and the errors the service raises.

The service builds a BookingRequest only after the body has passed R3, so its fields
always have the right types. Each error carries a code from section 6 of docs/spec.md
and a short message (D6). Turning an error into an HTTP status is the routes' job.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BookingRequest:
    """The five fields of a POST /api/bookings body (section 4, R3)."""

    room_id: int
    date: str
    start: str
    end: str
    booked_by: str


class ServiceError(Exception):
    """A request broke a rule. `code` is one of the codes in section 6."""

    code: str = ""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidRequest(ServiceError):
    code = "invalid_request"  # R2, R3, R8


class InvalidName(ServiceError):
    code = "invalid_name"  # R4


class InvalidTime(ServiceError):
    code = "invalid_time"  # R5


class RoomNotFound(ServiceError):
    code = "room_not_found"  # R2, R6


class BookingNotFound(ServiceError):
    code = "booking_not_found"  # R8


class Overlap(ServiceError):
    code = "overlap"  # R7


class DailyLimit(ServiceError):
    code = "daily_limit"  # R11
