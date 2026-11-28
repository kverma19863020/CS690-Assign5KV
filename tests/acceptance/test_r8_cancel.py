"""Acceptance tests for R8 (cancel), from docs/spec.md."""

DATE = "2031-03-14"


def book(client, room_id=1, start="09:00", end="10:00", date=DATE):
    r = client.post(
        "/api/bookings",
        json={"room_id": room_id, "date": date, "start": start, "end": end, "booked_by": "Ana"},
    )
    assert r.status_code == 201, r.text
    return r.json()


def listed(client, date=DATE):
    r = client.get("/api/bookings", params={"date": date})
    assert r.status_code == 200
    return r.json()


def assert_error(r, status, code):
    assert r.status_code == status
    data = r.json()
    assert set(data.keys()) == {"error", "message"}
    assert data["error"] == code


def test_r8_delete_returns_204_with_empty_body(client):
    b = book(client)
    r = client.delete(f"/api/bookings/{b['id']}")
    assert r.status_code == 204
    assert r.content == b""


def test_r8_deleted_booking_is_no_longer_listed(client):
    b = book(client)
    assert client.delete(f"/api/bookings/{b['id']}").status_code == 204
    assert listed(client) == []


def test_r8_delete_removes_only_that_booking(client):
    a = book(client, start="09:00", end="10:00")
    b = book(client, start="10:00", end="11:00")
    c = book(client, room_id=2, start="09:00", end="10:00")
    assert client.delete(f"/api/bookings/{b['id']}").status_code == 204
    assert listed(client) == [a, c]


def test_r8_cancelled_time_is_free_to_book_again(client):
    b = book(client, start="09:00", end="11:00")
    assert client.delete(f"/api/bookings/{b['id']}").status_code == 204
    again = book(client, start="09:00", end="11:00")
    assert listed(client) == [again]


def test_r8_unknown_id_is_booking_not_found(client):
    b = book(client)
    r = client.delete(f"/api/bookings/{b['id'] + 1000}")
    assert_error(r, 404, "booking_not_found")
    assert listed(client) == [b]


def test_r8_delete_on_empty_database_is_booking_not_found(client):
    r = client.delete("/api/bookings/1")
    assert_error(r, 404, "booking_not_found")
    assert listed(client) == []


def test_r8_deleting_twice_gives_booking_not_found(client):
    a = book(client, start="09:00", end="10:00")
    b = book(client, start="10:00", end="11:00")
    assert client.delete(f"/api/bookings/{a['id']}").status_code == 204
    r = client.delete(f"/api/bookings/{a['id']}")
    assert_error(r, 404, "booking_not_found")
    assert listed(client) == [b]


def test_r8_non_integer_id_is_invalid_request(client):
    b = book(client)
    r = client.delete("/api/bookings/abc")
    assert_error(r, 422, "invalid_request")
    assert listed(client) == [b]
