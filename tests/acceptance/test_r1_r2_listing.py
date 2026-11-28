"""Acceptance tests for R1 (list rooms) and R2 (list bookings), from docs/spec.md."""

import pytest

DATE = "2031-03-14"


def book(client, room_id=1, date=DATE, start="09:00", end="10:00", booked_by="Ana"):
    r = client.post(
        "/api/bookings",
        json={"room_id": room_id, "date": date, "start": start, "end": end, "booked_by": booked_by},
    )
    assert r.status_code == 201, r.text
    return r.json()


def bookings_on(client, date=DATE):
    r = client.get("/api/bookings", params={"date": date})
    assert r.status_code == 200
    return r.json()


def assert_error(r, status, code):
    assert r.status_code == status
    body = r.json()
    assert set(body.keys()) == {"error", "message"}
    assert body["error"] == code


# ---------- R1 ----------

def test_r1_list_rooms_returns_four_rooms_in_id_order(client):
    r = client.get("/api/rooms")
    assert r.status_code == 200
    assert r.json() == [
        {"id": 1, "name": "Quiet Room A", "capacity": 2},
        {"id": 2, "name": "Quiet Room B", "capacity": 2},
        {"id": 3, "name": "Group Room C", "capacity": 6},
        {"id": 4, "name": "Group Room D", "capacity": 8},
    ]


def test_r1_each_room_has_exactly_three_fields(client):
    for room in client.get("/api/rooms").json():
        assert set(room.keys()) == {"id", "name", "capacity"}


# ---------- R2 ----------

def test_r2_date_with_no_bookings_gives_empty_list(client):
    r = client.get("/api/bookings", params={"date": DATE})
    assert r.status_code == 200
    assert r.json() == []


def test_r2_returns_created_booking_with_six_fields(client):
    created = book(client, room_id=2, start="09:00", end="10:30", booked_by="Ana")
    listed = bookings_on(client)
    assert listed == [created]
    assert set(listed[0].keys()) == {"id", "room_id", "date", "start", "end", "booked_by"}
    assert listed[0]["room_id"] == 2
    assert listed[0]["date"] == DATE
    assert listed[0]["start"] == "09:00"
    assert listed[0]["end"] == "10:30"
    assert listed[0]["booked_by"] == "Ana"


def test_r2_only_bookings_on_given_date(client):
    book(client, date="2031-03-14")
    book(client, date="2031-03-15")
    listed = bookings_on(client, "2031-03-14")
    assert len(listed) == 1
    assert listed[0]["date"] == "2031-03-14"


def test_r2_ordered_by_room_id_then_start(client):
    book(client, room_id=3, start="09:00", end="10:00")
    book(client, room_id=1, start="14:00", end="15:00")
    book(client, room_id=2, start="08:00", end="09:00")
    book(client, room_id=1, start="10:00", end="11:00")
    book(client, room_id=3, start="08:00", end="09:00")
    listed = bookings_on(client)
    assert [(b["room_id"], b["start"]) for b in listed] == [
        (1, "10:00"),
        (1, "14:00"),
        (2, "08:00"),
        (3, "08:00"),
        (3, "09:00"),
    ]


def test_r2_room_id_filter_returns_only_that_room(client):
    book(client, room_id=1, start="09:00", end="10:00")
    book(client, room_id=2, start="09:00", end="10:00")
    book(client, room_id=2, start="11:00", end="12:00")
    r = client.get("/api/bookings", params={"date": DATE, "room_id": "2"})
    assert r.status_code == 200
    listed = r.json()
    assert [(b["room_id"], b["start"]) for b in listed] == [(2, "09:00"), (2, "11:00")]


def test_r2_room_id_filter_with_no_bookings_gives_empty_list(client):
    book(client, room_id=1)
    r = client.get("/api/bookings", params={"date": DATE, "room_id": "4"})
    assert r.status_code == 200
    assert r.json() == []


def test_r2_leap_day_is_a_real_date(client):
    r = client.get("/api/bookings", params={"date": "2032-02-29"})
    assert r.status_code == 200
    assert r.json() == []


def test_r2_missing_date_is_invalid_request(client):
    book(client)
    r = client.get("/api/bookings")
    assert_error(r, 422, "invalid_request")
    assert len(bookings_on(client)) == 1


def test_r2_missing_date_with_room_id_is_invalid_request(client):
    book(client)
    r = client.get("/api/bookings", params={"room_id": "1"})
    assert_error(r, 422, "invalid_request")
    assert len(bookings_on(client)) == 1


@pytest.mark.parametrize(
    "bad_date",
    [
        "2031-3-14",
        "2031-03-1",
        "31-03-14",
        "20310314",
        "2031/03/14",
        "14-03-2031",
        "2031-03-14T00:00",
        "abc",
    ],
)
def test_r2_badly_formatted_date_is_invalid_request(client, bad_date):
    book(client)
    r = client.get("/api/bookings", params={"date": bad_date})
    assert_error(r, 422, "invalid_request")
    assert len(bookings_on(client)) == 1


@pytest.mark.parametrize("bad_date", ["2031-02-30", "2031-13-01", "2031-00-10", "2031-04-31", "2031-03-00", "2030-02-29"])
def test_r2_impossible_calendar_date_is_invalid_request(client, bad_date):
    book(client)
    r = client.get("/api/bookings", params={"date": bad_date})
    assert_error(r, 422, "invalid_request")
    assert len(bookings_on(client)) == 1


def test_r2_non_integer_room_id_is_invalid_request(client):
    book(client)
    r = client.get("/api/bookings", params={"date": DATE, "room_id": "abc"})
    assert_error(r, 422, "invalid_request")
    assert len(bookings_on(client)) == 1


@pytest.mark.parametrize("room_id", ["5", "99"])
def test_r2_unknown_room_id_is_room_not_found(client, room_id):
    book(client)
    r = client.get("/api/bookings", params={"date": DATE, "room_id": room_id})
    assert_error(r, 404, "room_not_found")
    assert len(bookings_on(client)) == 1
