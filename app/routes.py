"""The HTTP API in section 4 of docs/spec.md.

Each route reads the request, calls the service, and turns the result or the
ServiceError into a response. No rules and no SQL here: values come in as plain
strings and the service checks them.
"""

from __future__ import annotations

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse

from app.models import ServiceError
from app.service import BookingService

# Section 6: the HTTP status for each error code.
STATUS = {
    "invalid_request": 422,
    "invalid_name": 422,
    "invalid_time": 422,
    "room_not_found": 404,
    "booking_not_found": 404,
    "overlap": 409,
    "daily_limit": 409,
}


def error_response(code: str, message: str) -> JSONResponse:
    """The R9 error body: exactly error and message."""
    return JSONResponse(status_code=STATUS[code], content={"error": code, "message": message})


def make_router(service: BookingService) -> APIRouter:
    router = APIRouter()

    @router.get("/api/rooms")
    def list_rooms():
        return service.list_rooms()

    @router.get("/api/bookings")
    def list_bookings(date: str | None = None, room_id: str | None = None):
        try:
            return service.list_bookings(date, room_id)
        except ServiceError as err:
            return error_response(err.code, err.message)

    @router.post("/api/bookings", status_code=201)
    async def create_booking(request: Request):
        raw = await request.body()
        try:
            return service.create_booking(raw)
        except ServiceError as err:
            return error_response(err.code, err.message)

    @router.delete("/api/bookings/{booking_id}", status_code=204)
    def cancel_booking(booking_id: str):
        try:
            service.cancel_booking(booking_id)
        except ServiceError as err:
            return error_response(err.code, err.message)
        return Response(status_code=204)

    return router
