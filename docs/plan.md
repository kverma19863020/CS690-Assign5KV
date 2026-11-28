# Backend plan: R1 to R10

Plan for building the backend in `app/` to match `docs/spec.md`, in three tasks. The
tests in `tests/acceptance/` must pass without being edited, and nothing in `frontend/`
changes.

Every acceptance test uses the `client` or `new_client` fixture in `tests/conftest.py`,
and both import `app.main`. Layer rule L4 in `tools/check_layers.py` also fails until all
five modules exist. So no acceptance test can pass before Task 3. For Tasks 1 and 2,
"done" means the module imports cleanly, a throwaway script in the scratchpad (not added
to the repo) passes, and the layer check reports nothing except missing modules.

After every task, run `python tools/check_layers.py` and `python -m pytest` and report
both results.

## Task 1

**Creates:** `app/repository.py`

**Contents:** a `Repository(db_path)` class. Every method opens its own `sqlite3`
connection, and every value goes into the SQL through `?` placeholders.

| Method | What it does |
|---|---|
| `init_db()` | Creates `rooms` and `bookings` if they do not exist. `bookings.id` is `INTEGER PRIMARY KEY AUTOINCREMENT`, so ids are never reused (D3). Adds the four rooms from section 2 only if `rooms` is empty. |
| `list_rooms()` | All rooms, `ORDER BY id` (R1). |
| `room_exists(room_id)` | True or false (R2, R6). |
| `list_bookings(date, room_id=None)` | `ORDER BY room_id, start` (R2). |
| `has_overlap(room_id, date, start, end)` | `start < :end AND :start < end` on the same room and date. Comparing `HH:MM` strings is safe because they are fixed width (R7). |
| `insert_booking(...)` | Inserts and returns the new row as a dict with the six fields. |
| `delete_booking(id)` | Returns whether a row was deleted (R8). |

It returns plain dicts and checks no rules.

**Done when:**

- A scratchpad script on a temporary database shows: four rooms in order; running
  `init_db` twice still gives four rooms; insert, list, overlap and delete give the
  expected results; a new insert after a delete gets a new id.
- `python tools/check_layers.py` reports only "L4: ... is missing" for the modules not
  written yet.
- Acceptance tests: none can run yet. All 179 still error with
  `No module named 'app.main'`.

## Task 2

**Creates:** `app/models.py`, `app/service.py`

**`models.py`:** a `BookingRequest` dataclass with the five fields, plus
`ServiceError(code, message)` and one subclass per code in section 6. Stdlib dataclasses,
not pydantic: pydantic is not listed in `requirements.txt`, and a check by hand makes D1
easy to get exactly right.

**`service.py`:** `BookingService(repo)` with four methods.

- **`create_booking(raw: bytes)`** checks in the order R9 gives. The body is read as JSON
  whatever the Content-Type says (D5).
  - **R3:** valid JSON; the body is an object; all five fields are present;
    `type(room_id) is int`, so `True` and `1.0` fail (D1); the other four are `str`; the
    date and both times are in the right format. Extra fields are ignored.
  - **R4:** strip the name with `str.strip()` (D2), then check it is 1 to 40 characters.
  - **R5:** minutes are `00` or `30`; start at or after 08:00; end at or before 22:00;
    start before end; 180 minutes or less.
  - **R6:** `repo.room_exists`.
  - **R7:** `repo.has_overlap`.
  - Then insert. Nothing is written before every check passes, so a failed request
    changes nothing (R9).
- **`list_bookings(date: str | None, room_id: str | None)`** checks the date first (D4,
  R2). A missing or bad date gives `invalid_request`. A `room_id` that is not digits only
  gives `invalid_request`. A room that does not exist gives `room_not_found`.
- **`cancel_booking(id: str)`**: an id that is not an integer gives `invalid_request`; an
  unknown id gives `booking_not_found` (R8).
- **`list_rooms()`** (R1).

**Two traps to avoid:**

- **Dates:** in Python 3.11, `date.fromisoformat` also accepts `20310314`, which the
  tests reject. Check the format with `re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")`, then
  build `date(y, m, d)` to reject impossible days such as `2031-02-30`.
- **Digits in general:** use `[0-9]`, not `\d` (which also matches Unicode digits), and
  use `fullmatch` (`$` also matches before a trailing newline). Times use the same
  pattern, with the hour 23 or less and the minutes 59 or less.

**Done when:**

- A scratchpad script with a real `Repository` shows the right error code for one
  example of each rule, plus the R9 order cases (for example, a bad name with a bad time
  gives `invalid_name`).
- The layer check still reports only the missing `routes.py` and `main.py`. In
  particular, `service.py` does not import fastapi, and there is no SQL outside
  `repository.py`.
- Acceptance tests: still none can run.

## Task 3

**Creates:** `app/routes.py`, `app/main.py`

**`routes.py`:** `make_router(service) -> APIRouter` with the five endpoints in section 4.

- Query and path values come in as plain `str | None`, so the service does the checking
  and FastAPI's own validation does not run first.
- POST passes `await request.body()` to the service.
- A table maps each error code to its status (422, 404 or 409), and errors become
  `{"error", "message"}`.
- DELETE returns `Response(status_code=204)` with an empty body.

**`main.py`:** `create_app(db_path="roombook.db")`.

- Builds `Repository`, calls `init_db()`, then builds `BookingService` and includes the
  router.
- Adds a `RequestValidationError` handler that returns `422 invalid_request` in the R9
  body.
- Serves `/`, `/app.js` and `/styles.css` with `FileResponse`, from
  `Path(__file__).parent.parent / "frontend"` (D7).

**Done when:**

- `python -m pytest`: all 179 pass, with no test files edited.

  | File | Tests |
  |---|---|
  | `test_r1_r2_listing.py` | 28 |
  | `test_r3_r6_post_validation.py` | 92 |
  | `test_r7_overlap.py` | 18 |
  | `test_r8_cancel.py` | 8 |
  | `test_r9_errors.py` | 22 |
  | `test_r10_application.py` | 11 |

- `python tools/check_layers.py` prints "Layer check passed: L1 to L5 hold."
- `git status` shows no changes under `frontend/` or `tests/`.
- `uvicorn app.main:create_app --factory --port 8000` serves the page and a booking can
  be made from it.

## Not in this change

- No `daily_limit` error and no R11: neither is in the spec yet. They stay under
  "Proposed, not built".
- No ORM. `sqlite3` from the standard library only.
- No new packages beyond `requirements.txt`.
- No login, user accounts or booking ownership (P3).
- No changes to `frontend/`.
- No new endpoints, fields or error codes beyond sections 4 and 6.
- No handling of unknown paths or server errors beyond what FastAPI does by default.
- No changes to `tests/acceptance/`, `tests/conftest.py` or `tools/`.
- No capacity checks (P2) and no comparing dates with today (P1).
- No new test files in the repo. The Task 1 and 2 checks are throwaway scratchpad
  scripts.

## Open questions

1. **Two bookings at the same moment.** Two requests for the same slot at the same
   moment could both pass the R7 check before either is saved. The spec and the tests do
   not cover this. The simple fix is to run the overlap check and the insert in one
   `BEGIN IMMEDIATE` transaction in the repository, which puts part of R7's work in that
   file. The alternative is check-then-insert in the service, as written above.
2. **Negative ids.** Should `DELETE /api/bookings/-1` count as an integer
   (`404 booking_not_found`) or not (`422 invalid_request`)? D4's "only digits" rule
   covers `room_id` only. Default in this plan: 404.
