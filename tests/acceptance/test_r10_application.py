"""Acceptance tests for R10 (the application) and section 3, from docs/spec.md."""

from pathlib import Path

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
DATE = "2031-03-14"


def booking(**overrides):
    b = {"room_id": 1, "date": DATE, "start": "09:00", "end": "10:00", "booked_by": "Ana"}
    b.update(overrides)
    return b


def listed(c, date=DATE):
    r = c.get("/api/bookings", params={"date": date})
    assert r.status_code == 200
    return r.json()


def test_r10_get_root_returns_index_html(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.content == (FRONTEND / "index.html").read_bytes()


def test_r10_get_app_js_returns_frontend_file(client):
    r = client.get("/app.js")
    assert r.status_code == 200
    assert r.content == (FRONTEND / "app.js").read_bytes()


def test_r10_get_styles_css_returns_frontend_file(client):
    r = client.get("/styles.css")
    assert r.status_code == 200
    assert r.content == (FRONTEND / "styles.css").read_bytes()


def test_r10_fresh_database_has_the_four_rooms(new_client):
    c = new_client("fresh.db")
    rooms = c.get("/api/rooms").json()
    assert [r["id"] for r in rooms] == [1, 2, 3, 4]


def test_r10_fresh_database_has_no_bookings(new_client):
    c = new_client("fresh.db")
    assert listed(c) == []


def test_r10_two_files_do_not_share_bookings(new_client):
    a = new_client("a.db")
    b = new_client("b.db")
    r = a.post("/api/bookings", json=booking())
    assert r.status_code == 201, r.text
    assert len(listed(a)) == 1
    assert listed(b) == []


def test_r10_same_slot_can_be_booked_in_two_separate_files(new_client):
    a = new_client("a.db")
    b = new_client("b.db")
    assert a.post("/api/bookings", json=booking()).status_code == 201
    assert b.post("/api/bookings", json=booking()).status_code == 201


def test_r10_reopening_same_file_sees_saved_booking(new_client):
    first = new_client("same.db")
    created = first.post("/api/bookings", json=booking(booked_by="  Ana  ")).json()
    second = new_client("same.db")
    assert listed(second) == [created]


def test_r10_reopening_same_file_keeps_overlap_rule(new_client):
    first = new_client("same.db")
    assert first.post("/api/bookings", json=booking()).status_code == 201
    second = new_client("same.db")
    r = second.post("/api/bookings", json=booking(booked_by="Ben"))
    assert r.status_code == 409
    assert r.json()["error"] == "overlap"
    assert len(listed(second)) == 1


def test_r10_reopening_same_file_sees_cancellation(new_client):
    first = new_client("same.db")
    created = first.post("/api/bookings", json=booking()).json()
    assert first.delete(f"/api/bookings/{created['id']}").status_code == 204
    second = new_client("same.db")
    assert listed(second) == []


def test_r10_reopening_same_file_does_not_duplicate_rooms(new_client):
    new_client("same.db")
    second = new_client("same.db")
    assert second.get("/api/rooms").json() == [
        {"id": 1, "name": "Quiet Room A", "capacity": 2},
        {"id": 2, "name": "Quiet Room B", "capacity": 2},
        {"id": 3, "name": "Group Room C", "capacity": 6},
        {"id": 4, "name": "Group Room D", "capacity": 8},
    ]
