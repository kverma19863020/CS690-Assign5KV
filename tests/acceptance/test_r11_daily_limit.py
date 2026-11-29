"""Acceptance tests for R11 (daily limit). Expected values come from docs/spec.md, R11."""

DATE = "2031-03-14"


def book(client, room_id, start, end, name, date=DATE):
    return client.post("/api/bookings", json={
        "room_id": room_id, "date": date, "start": start, "end": end, "booked_by": name,
    })


def bookings_on(client, date=DATE):
    response = client.get("/api/bookings", params={"date": date})
    assert response.status_code == 200
    return response.json()


def test_r11_third_booking_same_date_rejected_and_not_saved(client):
    assert book(client, 1, "09:00", "10:00", "Ana").status_code == 201
    assert book(client, 2, "11:00", "12:00", "Ana").status_code == 201
    response = book(client, 3, "13:00", "14:00", "Ana")
    assert response.status_code == 409
    assert response.json()["error"] == "daily_limit"
    assert len(bookings_on(client)) == 2


def test_r11_two_bookings_same_date_allowed(client):
    assert book(client, 1, "09:00", "10:00", "Ana").status_code == 201
    assert book(client, 1, "10:00", "11:00", "Ana").status_code == 201
    assert len(bookings_on(client)) == 2


def test_r11_name_case_and_spaces_count_as_same_person(client):
    assert book(client, 1, "09:00", "10:00", "Ana Lopez").status_code == 201
    assert book(client, 2, "09:00", "10:00", "  ana lopez").status_code == 201
    response = book(client, 3, "09:00", "10:00", "ANA LOPEZ  ")
    assert response.status_code == 409
    assert response.json()["error"] == "daily_limit"
    assert len(bookings_on(client)) == 2


def test_r11_cancelling_one_booking_frees_a_place(client):
    first = book(client, 1, "09:00", "10:00", "Ana")
    assert first.status_code == 201
    assert book(client, 2, "11:00", "12:00", "Ana").status_code == 201
    assert book(client, 3, "13:00", "14:00", "Ana").status_code == 409
    assert client.delete(f"/api/bookings/{first.json()['id']}").status_code == 204
    response = book(client, 3, "13:00", "14:00", "Ana")
    assert response.status_code == 201
    assert len(bookings_on(client)) == 2


def test_r11_limit_is_per_date(client):
    assert book(client, 1, "09:00", "10:00", "Ana").status_code == 201
    assert book(client, 2, "11:00", "12:00", "Ana").status_code == 201
    response = book(client, 3, "13:00", "14:00", "Ana", date="2031-03-15")
    assert response.status_code == 201
    assert len(bookings_on(client, "2031-03-15")) == 1


def test_r11_limit_is_per_person(client):
    assert book(client, 1, "09:00", "10:00", "Ana").status_code == 201
    assert book(client, 2, "11:00", "12:00", "Ana").status_code == 201
    response = book(client, 3, "13:00", "14:00", "Bo")
    assert response.status_code == 201
    assert len(bookings_on(client)) == 3


def test_r11_overlap_reported_before_daily_limit(client):
    assert book(client, 1, "09:00", "10:00", "Ana").status_code == 201
    assert book(client, 2, "11:00", "12:00", "Ana").status_code == 201
    response = book(client, 1, "09:30", "10:30", "Ana")
    assert response.status_code == 409
    assert response.json()["error"] == "overlap"
    assert len(bookings_on(client)) == 2
