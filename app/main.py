"""create_app, as section 3 of docs/spec.md describes.

Run the backend and the page together with:

    uvicorn app.main:create_app --factory --port 8000
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse

from app.repository import Repository
from app.routes import error_response, make_router
from app.service import BookingService

# D7: the page files are found next to app/, not in the folder the server starts from.
FRONTEND = Path(__file__).resolve().parent.parent / "frontend"

# Where FastAPI says the bad value was, in words for the message.
PLACES = {
    "query": "query parameter",
    "path": "path parameter",
    "body": "field",
    "header": "header",
    "cookie": "cookie",
}


def validation_message(exc: RequestValidationError) -> str:
    """D6: one short sentence that names the field that failed."""
    errors = exc.errors()
    loc = tuple(errors[0].get("loc", ())) if errors else ()
    if not loc:
        return "The request is not valid."
    if errors[0].get("type") == "json_invalid":  # loc then holds a character position, not a field
        return "The request body is not valid JSON."
    field = ".".join(str(part) for part in loc[1:])
    if not field:
        return f"The request {loc[0]} is not valid."
    place = PLACES.get(str(loc[0]), str(loc[0]))
    return f"The {place} {field} is not valid."


def create_app(db_path: str = "roombook.db") -> FastAPI:
    repo = Repository(db_path)
    repo.init_db()  # creates the tables if missing and adds the four rooms if there are none
    service = BookingService(repo)

    # Section 4 lists every route; FastAPI's /docs, /redoc and /openapi.json are not among them.
    app = FastAPI(title="RoomBook", docs_url=None, redoc_url=None, openapi_url=None)

    # R9: FastAPI's own validation errors also use the error and message body.
    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        return error_response("invalid_request", validation_message(exc))

    app.include_router(make_router(service))

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(FRONTEND / "index.html")

    @app.get("/app.js", include_in_schema=False)
    def app_js():
        return FileResponse(FRONTEND / "app.js")

    @app.get("/styles.css", include_in_schema=False)
    def styles_css():
        return FileResponse(FRONTEND / "styles.css")

    return app
