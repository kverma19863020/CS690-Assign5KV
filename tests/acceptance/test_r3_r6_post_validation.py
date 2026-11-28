"""Acceptance tests for R3 (request shape), R4 (name), R5 (times) and R6 (room)."""

import pytest

DATE = "2031-03-14"


def body(**overrides):
    b = {"room_id": 1, "date": DATE, "start": "09:00", "end": "10:00", "booked_by": "Ana"}
    b.update(overrides)
    return b


def count(client, date=DATE):
    r = client.get("/api/bookings", params={"date": date})
    assert r.status_code == 200
    return len(r.json())


def assert_error(r, status, code):
    assert r.status_code == status
    data = r.json()
    assert set(data.keys()) == {"error", "message"}
    assert data["error"] == code


def assert_rejected(client, payload, status, code):
    """POST payload, expect the error, and check nothing was saved."""
    before = count(client)
    r = client.post("/api/bookings", json=payload)
    assert_error(r, status, code)
    assert count(client) == before


def assert_created(client, payload):
    r = client.post("/api/bookings", json=payload)
    assert r.status_code == 201, r.text
    created = r.json()
    assert set(created.keys()) == {"id", "room_id", "date", "start", "end", "booked_by"}
    assert isinstance(created["id"], int)
    return created


# ---------- R3 ----------

def test_r3_valid_booking_is_created_and_returned(client):
    created = assert_created(client, body(room_id=1, start="09:00", end="10:30", booked_by="Ana"))
    assert created["room_id"] == 1
    assert created["date"] == DATE
    assert created["start"] == "09:00"
    assert created["end"] == "10:30"
    assert created["booked_by"] == "Ana"
    listed = client.get("/api/bookings", params={"date": DATE}).json()
    assert listed == [created]


def test_r3_two_bookings_get_different_ids(client):
    a = assert_created(client, body(start="09:00", end="10:00"))
    b = assert_created(client, body(start="10:00", end="11:00"))
    assert a["id"] != b["id"]


def test_r3_unknown_extra_fields_are_ignored(client):
    created = assert_created(client, {**body(), "people": 3, "note": "hello"})
    assert set(created.keys()) == {"id", "room_id", "date", "start", "end", "booked_by"}


def test_r3_invalid_json_text_is_invalid_request(client):
    before = count(client)
    r = client.post(
        "/api/bookings",
        content=b'{"room_id": 1, "date": ',
        headers={"Content-Type": "application/json"},
    )
    assert_error(r, 422, "invalid_request")
    assert count(client) == before


def test_r3_json_array_body_is_invalid_request(client):
    assert_rejected(client, [body()], 422, "invalid_request")


def test_r3_json_string_body_is_invalid_request(client):
    assert_rejected(client, "hello", 422, "invalid_request")


@pytest.mark.parametrize("field", ["room_id", "date", "start", "end", "booked_by"])
def test_r3_missing_field_is_invalid_request(client, field):
    payload = body()
    del payload[field]
    assert_rejected(client, payload, 422, "invalid_request")


def test_r3_empty_object_is_invalid_request(client):
    assert_rejected(client, {}, 422, "invalid_request")


def test_r3_room_id_string_is_invalid_request(client):
    assert_rejected(client, body(room_id="abc"), 422, "invalid_request")


def test_r3_room_id_list_is_invalid_request(client):
    assert_rejected(client, body(room_id=[1]), 422, "invalid_request")


@pytest.mark.parametrize("field", ["date", "start", "end", "booked_by"])
def test_r3_string_field_given_as_number_is_invalid_request(client, field):
    assert_rejected(client, body(**{field: 5}), 422, "invalid_request")


@pytest.mark.parametrize("field", ["date", "start", "end", "booked_by"])
def test_r3_string_field_given_as_list_is_invalid_request(client, field):
    assert_rejected(client, body(**{field: ["x"]}), 422, "invalid_request")


@pytest.mark.parametrize(
    "bad_date",
    ["2031-3-14", "2031-03-1", "31-03-14", "20310314", "2031/03/14", "14-03-2031", "abc", ""],
)
def test_r3_badly_formatted_date_is_invalid_request(client, bad_date):
    assert_rejected(client, body(date=bad_date), 422, "invalid_request")


def test_r3_start_2400_is_invalid_request(client):
    assert_rejected(client, body(start="24:00", end="10:00"), 422, "invalid_request")


def test_r3_end_2400_is_invalid_request(client):
    assert_rejected(client, body(start="21:00", end="24:00"), 422, "invalid_request")


@pytest.mark.parametrize(
    "bad_time", ["9:00", "09:0", "0900", "09-00", "09:00:00", "9am", "", "24:00", "25:00", "09:60"]
)
def test_r3_badly_formatted_start_is_invalid_request(client, bad_time):
    assert_rejected(client, body(start=bad_time, end="10:00"), 422, "invalid_request")


@pytest.mark.parametrize(
    "bad_time", ["9:00", "10:0", "1000", "10-00", "10:00:00", "10am", "", "24:00", "25:00", "10:60"]
)
def test_r3_badly_formatted_end_is_invalid_request(client, bad_time):
    assert_rejected(client, body(start="09:00", end=bad_time), 422, "invalid_request")


# ---------- R4 ----------

def test_r4_name_is_trimmed_when_stored_and_returned(client):
    created = assert_created(client, body(booked_by="   Ana Lopez  "))
    assert created["booked_by"] == "Ana Lopez"
    listed = client.get("/api/bookings", params={"date": DATE}).json()
    assert listed[0]["booked_by"] == "Ana Lopez"


def test_r4_name_of_one_character_is_accepted(client):
    created = assert_created(client, body(booked_by="A"))
    assert created["booked_by"] == "A"


def test_r4_name_of_40_characters_is_accepted(client):
    name = "a" * 40
    created = assert_created(client, body(booked_by=name))
    assert created["booked_by"] == name


def test_r4_name_of_40_characters_after_trimming_is_accepted(client):
    name = "b" * 40
    created = assert_created(client, body(booked_by="   " + name + "  "))
    assert created["booked_by"] == name


def test_r4_name_with_inner_spaces_is_kept(client):
    created = assert_created(client, body(booked_by="Ana  Maria"))
    assert created["booked_by"] == "Ana  Maria"


def test_r4_name_of_41_characters_is_invalid_name(client):
    assert_rejected(client, body(booked_by="a" * 41), 422, "invalid_name")


def test_r4_name_of_41_characters_after_trimming_is_invalid_name(client):
    assert_rejected(client, body(booked_by="  " + "a" * 41 + "  "), 422, "invalid_name")


def test_r4_empty_name_is_invalid_name(client):
    assert_rejected(client, body(booked_by=""), 422, "invalid_name")


def test_r4_spaces_only_name_is_invalid_name(client):
    assert_rejected(client, body(booked_by="     "), 422, "invalid_name")


# ---------- R5 ----------

def test_r5_start_at_0800_is_accepted(client):
    created = assert_created(client, body(start="08:00", end="09:00"))
    assert created["start"] == "08:00"


def test_r5_end_at_2200_is_accepted(client):
    created = assert_created(client, body(start="21:00", end="22:00"))
    assert created["end"] == "22:00"


def test_r5_exactly_3_hours_is_accepted(client):
    created = assert_created(client, body(start="09:00", end="12:00"))
    assert (created["start"], created["end"]) == ("09:00", "12:00")


def test_r5_exactly_3_hours_on_half_hours_is_accepted(client):
    assert_created(client, body(start="09:30", end="12:30"))


def test_r5_thirty_minutes_is_accepted(client):
    assert_created(client, body(start="09:30", end="10:00"))


def test_r5_three_hours_at_end_of_day_is_accepted(client):
    assert_created(client, body(start="19:00", end="22:00"))


def test_r5_more_than_3_hours_is_invalid_time(client):
    assert_rejected(client, body(start="09:00", end="12:30"), 422, "invalid_time")


def test_r5_four_hours_is_invalid_time(client):
    assert_rejected(client, body(start="08:00", end="12:00"), 422, "invalid_time")


@pytest.mark.parametrize("start", ["09:15", "09:01", "09:45", "09:59"])
def test_r5_start_minutes_not_00_or_30_is_invalid_time(client, start):
    assert_rejected(client, body(start=start, end="10:00"), 422, "invalid_time")


@pytest.mark.parametrize("end", ["10:15", "10:01", "10:45", "10:59"])
def test_r5_end_minutes_not_00_or_30_is_invalid_time(client, end):
    assert_rejected(client, body(start="09:00", end=end), 422, "invalid_time")


@pytest.mark.parametrize("start,end", [("07:30", "08:30"), ("07:00", "09:00"), ("00:00", "01:00")])
def test_r5_start_before_0800_is_invalid_time(client, start, end):
    assert_rejected(client, body(start=start, end=end), 422, "invalid_time")


@pytest.mark.parametrize("start,end", [("21:30", "22:30"), ("21:00", "23:00"), ("22:00", "23:00")])
def test_r5_end_after_2200_is_invalid_time(client, start, end):
    assert_rejected(client, body(start=start, end=end), 422, "invalid_time")


def test_r5_start_equal_to_end_is_invalid_time(client):
    assert_rejected(client, body(start="10:00", end="10:00"), 422, "invalid_time")


def test_r5_start_after_end_is_invalid_time(client):
    assert_rejected(client, body(start="11:00", end="10:00"), 422, "invalid_time")


# ---------- R6 ----------

@pytest.mark.parametrize("room_id", [1, 2, 3, 4])
def test_r6_each_of_the_four_rooms_can_be_booked(client, room_id):
    created = assert_created(client, body(room_id=room_id))
    assert created["room_id"] == room_id


@pytest.mark.parametrize("room_id", [5, 99])
def test_r6_unknown_room_is_room_not_found(client, room_id):
    assert_rejected(client, body(room_id=room_id), 404, "room_not_found")


def test_r6_past_date_is_allowed(client):
    # P1: dates in the past are allowed.
    created = assert_created(client, body(date="2001-01-15"))
    assert created["date"] == "2001-01-15"
