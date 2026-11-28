"""Acceptance tests for R7 (no overlap), from docs/spec.md."""

import pytest

DATE = "2031-03-14"


def body(**overrides):
    b = {"room_id": 1, "date": DATE, "start": "10:00", "end": "12:00", "booked_by": "Ana"}
    b.update(overrides)
    return b


def post(client, **overrides):
    return client.post("/api/bookings", json=body(**overrides))


def listed(client, date=DATE):
    r = client.get("/api/bookings", params={"date": date})
    assert r.status_code == 200
    return r.json()


def assert_error(r, status, code):
    assert r.status_code == status
    data = r.json()
    assert set(data.keys()) == {"error", "message"}
    assert data["error"] == code


@pytest.fixture
def existing(client):
    """One booking in room 1 on DATE from 10:00 to 12:00."""
    r = post(client)
    assert r.status_code == 201, r.text
    return r.json()


@pytest.mark.parametrize(
    "start,end",
    [
        ("10:00", "12:00"),  # identical
        ("09:00", "11:00"),  # overlaps the start
        ("11:00", "13:00"),  # overlaps the end
        ("10:30", "11:30"),  # inside
        ("09:30", "12:30"),  # covers it
        ("10:00", "10:30"),  # same start, inside
        ("11:30", "12:00"),  # same end, inside
        ("09:00", "10:30"),  # 30 minutes overlap at start
        ("11:30", "13:00"),  # 30 minutes overlap at end
    ],
)
def test_r7_overlapping_booking_same_room_same_date_is_overlap(client, existing, start, end):
    before = listed(client)
    r = post(client, start=start, end=end, booked_by="Ben")
    assert_error(r, 409, "overlap")
    assert listed(client) == before


def test_r7_touching_booking_ending_at_start_is_allowed(client, existing):
    r = post(client, start="08:00", end="10:00", booked_by="Ben")
    assert r.status_code == 201, r.text
    assert len(listed(client)) == 2


def test_r7_touching_booking_starting_at_end_is_allowed(client, existing):
    r = post(client, start="12:00", end="14:00", booked_by="Ben")
    assert r.status_code == 201, r.text
    assert len(listed(client)) == 2


def test_r7_booking_between_two_touching_bookings_is_allowed(client, existing):
    assert post(client, start="13:00", end="14:00").status_code == 201
    r = post(client, start="12:00", end="13:00", booked_by="Ben")
    assert r.status_code == 201, r.text
    assert len(listed(client)) == 3


def test_r7_same_person_back_to_back_is_allowed(client, existing):
    # P4: the same person may book back-to-back slots in the same room.
    r = post(client, start="12:00", end="13:00", booked_by="Ana")
    assert r.status_code == 201, r.text


@pytest.mark.parametrize("room_id", [2, 3, 4])
def test_r7_same_time_in_different_room_is_allowed(client, existing, room_id):
    r = post(client, room_id=room_id)
    assert r.status_code == 201, r.text
    assert len(listed(client)) == 2


def test_r7_same_time_on_different_date_is_allowed(client, existing):
    r = post(client, date="2031-03-15")
    assert r.status_code == 201, r.text
    assert len(listed(client, "2031-03-15")) == 1
    assert len(listed(client)) == 1


def test_r7_overlap_with_second_of_two_bookings_is_overlap(client, existing):
    assert post(client, start="14:00", end="16:00").status_code == 201
    before = listed(client)
    r = post(client, start="15:00", end="17:00", booked_by="Ben")
    assert_error(r, 409, "overlap")
    assert listed(client) == before
