# ADR 0001: Make the overlap and daily-limit check and the insert one write transaction

Status: Accepted
Date: 2026-11-28

## Context

`POST /api/bookings` first reads the bookings for the room and date to check R7 (no
overlap) and R11 (daily limit), then inserts the new booking. Each request opens its own
SQLite connection. If two requests for the same room and time arrive at the same moment,
both can run the check before either inserts, both find no conflict, and both insert.
R7 and R11 are then broken, and no test shows it, because the tests send one request at
a time. Today this holds only because the POST route is `async def` and blocks the event
loop; changing it to a plain `def` or running several workers would open the race
(review finding 6).

## Options considered

1. **`BEGIN IMMEDIATE` around check and insert.** The repository starts the write
   transaction before it reads, so SQLite holds the write lock for the whole
   check-then-insert. A second request waits and then sees the first booking.
   Advantage: correct across threads and across processes sharing the file, with no new
   package. Cost: writes are serialized, and the check and insert must live in one
   repository call.
2. **A `threading.Lock` in the service layer.** Every create takes the lock before
   checking and releases it after inserting. Advantage: simple to read. Cost: it only
   protects one Python process; two uvicorn workers on the same file can still
   double-book.
3. **A database constraint.** Store each booking as 30-minute slot rows with
   `UNIQUE(room_id, date, slot)`. Advantage: the database enforces R7 itself. Cost: a
   large schema change, and it cannot express R11, which counts across rooms.

## Decision

Option 1. The overlap check, the daily-limit count and the insert run inside one
`BEGIN IMMEDIATE` transaction on one connection in `app/repository.py`; the service still
decides which error to report. It is the only option that stays correct with more than
one process, and it needs no new package.

## Consequences

Easier: R7 and R11 hold under concurrent requests. Harder: bookings are written one at a
time, and the create function must keep check and insert together; splitting them again
reopens the race. Watch the SQLite busy timeout: under heavy load a request could wait or
fail with "database is locked" instead of succeeding.
