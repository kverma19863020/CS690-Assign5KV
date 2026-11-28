# AGENTS.md

## Project

RoomBook, a study-room booking app. The page in `frontend/` is finished and belongs to
another team. The backend in `app/` is built to match `docs/spec.md`.

## General rules

- Read `docs/spec.md` before every change. The spec is the source of truth: when code
  and spec disagree, the spec wins. When the spec is unclear, stop and ask. Do not guess.
- Never edit anything in `frontend/`.
- Never change a test in `tests/acceptance/` to make code pass.
- Do only the task you were given. Do not add endpoints, fields, error codes, rules,
  packages or features that the spec does not ask for.
- Python 3.11 or later. Use only the packages in `requirements.txt`.
- Run the tests with `python -m pytest`.

## Backend rules

- `app/routes.py` only handles HTTP: it reads the request, calls the service, and turns
  the result or error into a response. No rules and no SQL here.
- `app/service.py` enforces every rule in section 5 of `docs/spec.md` (R1 to R10), in the
  order R9 gives. It raises errors; it does not build HTTP responses.
- `app/repository.py` is the only file that contains SQL.
- `app/models.py` holds the request shapes.
- `app/main.py` defines `create_app(db_path: str = "roombook.db")` exactly as section 3 of
  the spec says: it creates the tables, adds the four rooms if missing, and serves the page.
- Every error response uses the R9 body: `{"error": "<code>", "message": "<text>"}`,
  including FastAPI's own validation errors, with codes from section 6 only.
- Use `sqlite3` from the standard library. No ORM and no new packages.
- Open a new database connection for each repository call, never one shared connection:
  FastAPI runs requests on several threads.
- My rule: always pass values to SQL with `?` placeholders, never by building the SQL
  string with f-strings or `+`.
- After every task, run `python tools/check_layers.py` and `python -m pytest`, and report
  both results.
