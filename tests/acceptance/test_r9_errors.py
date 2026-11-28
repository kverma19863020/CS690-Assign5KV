"""Acceptance tests for R9 (errors: body shape, no change on failure, rule order)."""

import pytest

DATE = "2031-03-14"


def body(**overrides):
    b = {"room_id": 1, "date": DATE, "start": "09:00", "end": "10:00", "booked_by": "Ana"}
    b.update(overrides)
    return b


def listed(client, date=DATE):
    r = client.get("/api/bookings", params={"date": date})
    assert r.status_code == 200
    return r.json()


def assert_error_body(r, status, code):
    assert r.status_code == status
    data = r.json()
    assert isinstance(data, dict)
    assert set(data.keys()) == {"error", "message"}
    assert data["error"] == code


def assert_post_rejected(client, payload, status, code):
    before = listed(client)
    r = client.post("/api/bookings", json=payload)
    assert_error_body(r, status, code)
    assert listed(client) == before


# ---------- error body has exactly error and message ----------

def test_r9_invalid_json_error_body_has_exactly_error_and_message(client):
    r = client.post("/api/bookings", content=b"not json", headers={"Content-Type": "application/json"})
    assert_error_body(r, 422, "invalid_request")
    assert listed(client) == []


def test_r9_missing_field_error_body_has_exactly_error_and_message(client):
    payload = body()
    del payload["start"]
    assert_post_rejected(client, payload, 422, "invalid_request")


def test_r9_wrong_type_error_body_has_exactly_error_and_message(client):
    assert_post_rejected(client, body(room_id="abc"), 422, "invalid_request")


def test_r9_invalid_name_error_body_shape(client):
    assert_post_rejected(client, body(booked_by=""), 422, "invalid_name")


def test_r9_invalid_time_error_body_shape(client):
    assert_post_rejected(client, body(start="09:15"), 422, "invalid_time")


def test_r9_room_not_found_error_body_shape(client):
    assert_post_rejected(client, body(room_id=5), 404, "room_not_found")


def test_r9_overlap_error_body_shape(client):
    assert client.post("/api/bookings", json=body()).status_code == 201
    assert_post_rejected(client, body(booked_by="Ben"), 409, "overlap")


def test_r9_get_bookings_error_body_shape(client):
    r = client.get("/api/bookings", params={"date": "2031-02-30"})
    assert_error_body(r, 422, "invalid_request")


def test_r9_get_bookings_room_not_found_body_shape(client):
    r = client.get("/api/bookings", params={"date": DATE, "room_id": "7"})
    assert_error_body(r, 404, "room_not_found")


def test_r9_delete_errors_body_shape(client):
    assert_error_body(client.delete("/api/bookings/12345"), 404, "booking_not_found")
    assert_error_body(client.delete("/api/bookings/abc"), 422, "invalid_request")


# ---------- a failed request changes nothing ----------

def test_r9_failed_post_does_not_change_existing_bookings(client):
    first = client.post("/api/bookings", json=body()).json()
    client.post("/api/bookings", json=body(start="09:30", end="10:30", booked_by="Ben"))  # overlap
    client.post("/api/bookings", json=body(room_id=9, start="12:00", end="13:00"))  # room
    client.post("/api/bookings", json=body(start="12:00", end="16:00"))  # time
    client.post("/api/bookings", json=body(start="12:00", end="13:00", booked_by="   "))  # name
    assert listed(client) == [first]


def test_r9_failed_delete_does_not_remove_anything(client):
    a = client.post("/api/bookings", json=body()).json()
    client.delete(f"/api/bookings/{a['id'] + 500}")
    client.delete("/api/bookings/abc")
    assert listed(client) == [a]


# ---------- order: R3, R4, R5, R6, R7 ----------

def test_r9_r3_before_r4_missing_field_and_bad_name(client):
    payload = body(booked_by="")
    del payload["date"]
    assert_post_rejected(client, payload, 422, "invalid_request")


def test_r9_r3_before_r5_bad_time_format_and_too_long(client):
    assert_post_rejected(client, body(start="8:00", end="21:00"), 422, "invalid_request")


def test_r9_r3_before_r6_wrong_type_and_unknown_room(client):
    assert_post_rejected(client, body(room_id=9, date=20310314), 422, "invalid_request")


def test_r9_r4_before_r5_bad_name_and_bad_time(client):
    assert_post_rejected(client, body(booked_by="a" * 41, start="07:00", end="12:00"), 422, "invalid_name")


def test_r9_r4_before_r6_bad_name_and_unknown_room(client):
    assert_post_rejected(client, body(booked_by="   ", room_id=9), 422, "invalid_name")


def test_r9_r5_before_r6_bad_time_and_unknown_room(client):
    assert_post_rejected(client, body(start="09:15", room_id=9), 422, "invalid_time")


def test_r9_r4_before_r7_bad_name_and_overlap(client):
    assert client.post("/api/bookings", json=body()).status_code == 201
    assert_post_rejected(client, body(booked_by=""), 422, "invalid_name")


def test_r9_r5_before_r7_bad_time_and_overlap(client):
    assert client.post("/api/bookings", json=body(start="09:00", end="12:00")).status_code == 201
    assert_post_rejected(client, body(start="10:00", end="14:00", booked_by="Ben"), 422, "invalid_time")


@pytest.mark.parametrize("room_id", [5, 99])
def test_r9_r3_before_r4_r5_r6_all_broken(client, room_id):
    payload = body(room_id=room_id, start="07:15", end="23:00", booked_by="")
    del payload["end"]
    assert_post_rejected(client, payload, 422, "invalid_request")
