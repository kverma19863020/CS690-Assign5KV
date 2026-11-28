I found 2 blocking and 5 minor findings in app/. Both blocking findings are the same bug: a GET or DELETE id that is too long to convert to an integer crashes with a 500 error instead of giving the spec's 404 code.

I read all six files in app/ (`__init__.py` is empty), plus /Users/mayra/cs690/CS690-Assign5KV/docs/spec.md and /Users/mayra/cs690/CS690-Assign5KV/tools/check_layers.py. I did not run the tests or the layer checker because I have no shell. The 179/179 tests passing and check_layers.py passing are your figures, not something I checked.

## Blocking

1. **/Users/mayra/cs690/CS690-Assign5KV/app/service.py:95** (R2, R9), blocking.
   - `room = int(room_id)` comes right after a check that `room_id` is only digits, and that check has no length limit.
   - Python 3.11 and later raise `ValueError` when converting a string of more than 4300 digits to an integer. Nothing catches it.
   - So `GET /api/bookings?date=2031-03-14&room_id=<5000 digits>` returns a 500 with a non-JSON body. It should be `404 room_not_found` with the R9 body.
   - The request line is small enough for uvicorn to accept, so a client can trigger this.

2. **/Users/mayra/cs690/CS690-Assign5KV/app/service.py:167** (R8, R9), blocking.
   - `number = int(booking_id)` has the same problem.
   - `DELETE /api/bookings/<5000 digits>` passes the integer check, then raises an uncaught `ValueError` and returns a 500. It should be `404 booking_not_found` with the R9 body.
   - Possible fix for both: check the string's length, or catch `ValueError`, before `int()`. The existing `could_exist` limit then works as intended.

## Minor

3. **/Users/mayra/cs690/CS690-Assign5KV/app/service.py:119-121** (R3, R6), minor.
   - If `room_id` in the POST body is a JSON integer of more than 4300 digits, `json.loads` raises `ValueError`. That is caught and reported as "not valid JSON", giving `422 invalid_request`.
   - The body is valid JSON with an integer `room_id`, so by R9's order it should reach R6 and give `404 room_not_found`. It is an edge case, but it gives the wrong code.

4. **/Users/mayra/cs690/CS690-Assign5KV/app/main.py:29** (AGENTS "do not add endpoints"), minor.
   - `FastAPI(title="RoomBook")` keeps FastAPI's default `/docs`, `/redoc` and `/openapi.json` routes.
   - The spec does not ask for these. Passing `docs_url=None, redoc_url=None, openapi_url=None` would remove them.

5. **/Users/mayra/cs690/CS690-Assign5KV/app/main.py:31-34** (R9), minor.
   - Only `RequestValidationError` is turned into the R9 body. Other errors keep FastAPI's default bodies:
     - an unknown route under /api, such as `DELETE /api/bookings/`, gives 404 `{"detail": ...}`;
     - a wrong method, such as `GET /api/bookings/5`, gives 405 `{"detail": ...}`;
     - an unexpected exception, such as a locked database, gives a plain-text 500.
   - These are mostly outside the section 4 endpoints, so this is a risk rather than a clear breach. Note that 405 and 500 have no code in section 6 at all.

6. **/Users/mayra/cs690/CS690-Assign5KV/app/service.py:108-111**, with **/Users/mayra/cs690/CS690-Assign5KV/app/routes.py:46-50** (R7), minor.
   - The overlap check (`has_overlap`) and the insert (`insert_booking`) use separate connections, not one transaction.
   - R7 holds today only by accident: `create_booking` is an `async def` that calls blocking sqlite code directly. That serializes POSTs on the event loop, and also blocks it while the database work runs.
   - If the route becomes a plain `def` (run on a thread pool) or the app runs with several workers, two overlapping POSTs could both pass the check and both be inserted.

7. **/Users/mayra/cs690/CS690-Assign5KV/app/main.py:34** (D6), minor.
   - The fallback message "The request is not valid." does not name the field or rule that failed, as D6 asks.
   - The handler can hardly ever run, since every route parameter is a plain or optional string.

## Checked, no findings
- **R1:** rooms are listed by id, with exactly three fields.
- **R2:** date is checked before room_id, as D4 says. room_id must be only ASCII digits. Results are ordered by room_id, then start.
- **R3:** this covers D1 (`type(...) is int` rejects true, false and 1.0) and D5 (the raw body is parsed whatever the Content-Type). It also checks for a missing field, wrong types, the strict date and time formats, and ignores extra fields.
- **R4 and D2:** the name is trimmed with `str.strip()` and its length counted in characters.
- **R5:** all four time conditions are checked.
- **R6.**
- **R7:** the overlap condition (an existing booking starts before the new end, and the new start is before the existing end) lets touching bookings through, so P4 holds.
- **R8 and D3:** the bookings table uses AUTOINCREMENT, and the delete reports whether a row was removed.
- **R9:**
  - the checks run in the order R3, R4, R5, R6, R7;
  - the only write comes after every check;
  - the error body has exactly `error` and `message`;
  - only codes from section 6 are used, with the right statuses (routes.py:17-24).
- **R10 and D7:** the page files are found relative to app/main.py, and the database is the file at `db_path`.
- **P1 to P3:** no date is compared with today, capacity is not used in any check, and there is no login.
- **Layer rules:**
  - no rules or SQL in routes.py;
  - routes.py does not import the repository;
  - HTTP code only in routes.py and main.py;
  - SQL only in repository.py;
  - a new connection is opened for each repository call;
  - every value goes into SQL through a `?` placeholder.
- **SQL building:** the SQL strings are adjacent literals joined by Python, not built with `+` or f-strings. The f-strings in service.py only build error messages.

**Totals: 2 blocking, 5 minor.**
