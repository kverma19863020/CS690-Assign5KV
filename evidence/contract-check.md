I found no contract mismatch between the page and the backend. Every request frontend/app.js makes, every field it reads and every error code it handles lines up with docs/spec.md sections 4 to 6 and with the backend. The one difference is `daily_limit`. The page handles it, but the spec does not define it and the backend never sends it, which is what the spec means by listing it under "Proposed, not built". `app/routes.py` exists, so the backend column is filled in. I read the code only: I changed no files, did not run the tests (I had no shell), and stopped after one pass.

Files read: /Users/mayra/cs690/CS690-Assign5KV/frontend/app.js, /Users/mayra/cs690/CS690-Assign5KV/frontend/index.html, /Users/mayra/cs690/CS690-Assign5KV/docs/spec.md, /Users/mayra/cs690/CS690-Assign5KV/app/routes.py, /Users/mayra/cs690/CS690-Assign5KV/app/main.py, /Users/mayra/cs690/CS690-Assign5KV/app/service.py, /Users/mayra/cs690/CS690-Assign5KV/app/models.py, /Users/mayra/cs690/CS690-Assign5KV/app/repository.py

## Table

| item | what the page does | what the spec says | what the backend does | match or mismatch |
|---|---|---|---|---|
| GET /api/rooms | `api("GET","/api/rooms")` at app.js:161, no body | 200, a list of rooms (spec.md:74, R1 at :88) | routes.py:35-37, then service.py:80-81, then repository.py:54-57 (`ORDER BY id`) | match |
| Room fields read | `room.id`, `room.name`, `room.capacity` (app.js:111, 114, 119, 173-174) | exactly `id`, `name`, `capacity` (spec.md:69-70) | `SELECT id, name, capacity`, repository.py:56; data from repository.py:13-18 matches spec.md:20-25 | match |
| GET /api/bookings?date= | sends `"/api/bookings?date=" + encodeURIComponent(dayEl.value)` at app.js:148 | `date` is required and must be a real day written as YYYY-MM-DD, otherwise 422 invalid_request (spec.md:75, 93-94) | routes.py:39-44; service.py:85-92 checks for a missing date (:87-88) and the format and real-day test (:89-90, :45-54) | match |
| Query `room_id` | never sent | optional; not digits gives 422 invalid_request; not a room gives 404 room_not_found (spec.md:76, 95-97; D4 at :168) | service.py:93-98 | match (the backend supports it; the page does not use it) |
| Booking list order | shows each room's bookings in the order received (app.js:119, 126) | ordered by `room_id`, then `start` (spec.md:91-92) | `ORDER BY room_id, start`, repository.py:69, 75 | match |
| Booking fields read | `id`, `room_id`, `start`, `end`, `booked_by` (app.js:119, 129, 134, 135, 192); never reads `date` | exactly six fields: `id`, `room_id`, `date`, `start`, `end`, `booked_by` (spec.md:68-69, 27-36) | list selects those six (repository.py:68, 74); create returns those six (repository.py:102-109) | match |
| POST /api/bookings method and path | `api("POST","/api/bookings", body)` with `Content-Type: application/json` (app.js:191, 38-39) | 201, the new booking (spec.md:77) | `@router.post(..., status_code=201)`, routes.py:46-52; reads the raw body as JSON whatever the Content-Type (service.py:116-121, D5) | match |
| POST body fields | `room_id: Number(...)`, `date`, `start`, `end`, `booked_by` (app.js:183-189) | five fields with exactly these names and types (spec.md:80-84, R3 at :99-104) | `FIELDS`/`STRING_FIELDS` (service.py:32-33); presence and type checks at :124-132; `type(...) is not int` for D1 at :128 | match |
| POST `start`/`end` values | dropdowns of 08:00 to 21:30 and 08:30 to 22:00 in half-hour steps (app.js:158-159, 80-89) | HH:MM; minutes 00 or 30; 08:00 to 22:00; start before end; at most 180 minutes (R3, R5 at spec.md:101-114) | service.py:57-62, 150-160 | match (the page can still send end <= start or more than 3 hours; the backend answers 422 invalid_time, which the page handles) |
| POST `booked_by` | sends the input untrimmed (app.js:188) and displays the returned `booking.booked_by` (app.js:192) | trimmed, 1 to 40 characters, returns the trimmed name (R4 at spec.md:106-108) | service.py:142-147; the trimmed name is stored and returned (service.py:104, 111-113) | match |
| Rule order on POST | not applicable | R3, R4, R5, R6, R7 (spec.md:133-134) | service.py:103-109 runs them in that order | match |
| 201 response read | `booking.start`, `booking.end`, `booking.booked_by` (app.js:192) | the new booking with six fields | repository.py:102-109 | match |
| DELETE /api/bookings/{id} | `api("DELETE","/api/bookings/" + id)` with no body (app.js:203); a 204 returns null without parsing (app.js:42-44) | 204 with an empty body; unknown id gives 404 booking_not_found; non-integer id gives 422 invalid_request (spec.md:78, R8 at :123-125) | routes.py:54-60 returns `Response(status_code=204)`; service.py:164-169 | match |
| Error body | reads `data.error` and `data.message` only if they are strings (app.js:52-53) | exactly `{"error","message"}` (R9 at spec.md:128-131) | `error_response`, routes.py:27-29; validation errors go to `invalid_request` (main.py:32-34) | match |
| invalid_request | handled; the server's `message` is appended (app.js:16, 62-63) | 422 (spec.md:144) | `STATUS` routes.py:18; models.py:34-35 | match |
| invalid_name | handled (app.js:17) | 422 (spec.md:145) | routes.py:19; service.py:146 | match |
| invalid_time | handled (app.js:18) | 422 (spec.md:146) | routes.py:20; service.py:153-160 | match |
| room_not_found | handled (app.js:19) | 404 (spec.md:147) | routes.py:21; service.py:97, 107 | match |
| booking_not_found | handled (app.js:20) | 404 (spec.md:148) | routes.py:22; service.py:169 | match |
| overlap | handled (app.js:21) | 409 (spec.md:149) | routes.py:23; service.py:109; repository.py:80-90 | match |
| daily_limit | handled (app.js:22) | not in section 6; listed under "Proposed, not built" (spec.md:173-175) | never produced: not in `STATUS` (routes.py:17-24) and no `ServiceError` subclass (models.py) | mismatch (page vs spec and backend; the spec expects this) |
| Unknown or missing code | falls back to "The server answered <status>..." (app.js:68); a 404 on /api/rooms gets its own message (app.js:163-164) | not applicable | /api/rooms never returns 404 | match |
| GET / | index.html loads `styles.css` (index.html:8) and `app.js` (index.html:47) by relative path, so both resolve to the site root | `GET /` returns `frontend/index.html` (spec.md:52); D7 says the files are found relative to app/main.py (:171) | main.py:21 (`FRONTEND` next to app/), :38-40 | match |
| GET /app.js | requested from index.html:47 | returns `frontend/app.js` (spec.md:52-53) | main.py:42-44 | match |
| GET /styles.css | requested from index.html:8 | returns `frontend/styles.css` (spec.md:52-53) | main.py:46-48 | match |

## Mismatches

1. **`daily_limit`**
   - The page maps it to a message at app.js:22 ("You already have 2 bookings on that day...").
   - Section 6 of the spec has no such code and no rule in R1 to R10 defines it. spec.md:175 records it as proposed, not built.
   - The backend never sends it: routes.py:17-24 and models.py have no entry for it.
   - So that page branch is never reached. This is the documented, intended gap, not a backend fault. Building it would need a spec change first, as AGENTS.md requires.

No other mismatches.

## Observations (not mismatches)

- **Unused query field:** the backend supports `room_id` on GET /api/bookings (service.py:93-98), but the page never sends it. The spec allows this.
- **Unused response field:** the page never reads `booking.date`. The backend still returns it, as the spec requires.
- **Error bodies outside section 4:** a request to an undefined route or method gets FastAPI's default `{"detail": ...}` body, not the R9 body. Examples are a PUT to /api/bookings, or `/api/bookings/` with an empty id. Only `RequestValidationError` is remapped (main.py:32-34). R9 covers only the section 4 endpoints and the page never makes such calls, so this is outside the contract. The page would show its generic "The server answered ..." text.
- **Validation handler rarely fires:** all route inputs are declared as plain `str` or `str | None` (routes.py:40, 47, 55), so the handler at main.py:32-34 will almost never run. All validation happens in the service with section 6 codes. That matches the rule that routes contain no rules.
- **Negative ids on DELETE:** `INTEGER` (service.py:30) accepts ids like `-5`, which gives 404 booking_not_found rather than 422. The spec treats -5 as an integer, so this is consistent. The page only sends real ids.
- **POST failures don't touch the database:** the only database write on POST is at service.py:111, after every check passes, as R9 requires.

`python tools/check_layers.py` and `python -m pytest` were not run, so I have no results to report for either.
