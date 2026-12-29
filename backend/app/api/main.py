"""Starts the web app: the API under /api and the built website everywhere else."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse

from app.agent import service
from app.agent.provider import live_mode
from app.agent.review import CannotApprove, ChoiceNotAllowed
from app.api import demo, public
from app.api.protect import protect
from app.bank.cases import CannotFile
from app.bank.seed import ensure_seeded
from app.clock import demo_today

WEBSITE = Path(__file__).parents[3] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Before the first request: create the data and tidy up after any crash."""
    ensure_seeded()
    service.recover_interrupted()
    yield


app = FastAPI(
    title="Fraud Claims Agent",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url="/api/openapi.json",
)
protect(app)
app.include_router(public.router)
app.include_router(demo.router)


def _problem(status: int, message: str) -> JSONResponse:
    return JSONResponse({"detail": message}, status_code=status)


@app.exception_handler(service.WrongStatus)
def wrong_status(_: Request, error: service.WrongStatus) -> JSONResponse:
    """Someone acted on a case that has already moved on."""
    return _problem(409, str(error))


@app.exception_handler(ValueError)
def cannot_do(_: Request, error: ValueError) -> JSONResponse:
    """Our own refusals carry a plain message. Anything else stays vague on purpose."""
    known = isinstance(error, CannotApprove | ChoiceNotAllowed | CannotFile) or type(error) is ValueError
    return _problem(422, str(error) if known else "Please check the form")


@app.exception_handler(RequestValidationError)
def bad_form(_: Request, error: RequestValidationError) -> JSONResponse:
    """Turn validation errors into one readable line, without repeating what was typed."""
    first = error.errors()[0]
    field = str(first["loc"][-1]).replace("_", " ") if len(first["loc"]) > 1 else ""
    message = first["msg"].removeprefix("Value error, ")
    return JSONResponse(
        jsonable_encoder({"detail": f"{field}: {message}".removeprefix(": ").capitalize()}), status_code=422
    )


@app.get("/api/health")
def health() -> dict:
    """For the hosting service."""
    return {"status": "ok"}


@app.get("/api/meta")
def meta() -> dict:
    """What the page header needs: is a model in use, and what day the demo pretends it is."""
    return {"live": live_mode(), "demo_date": demo_today().isoformat()}


@app.get("/api/{path:path}", include_in_schema=False)
def unknown_api(path: str) -> None:
    """Unknown API addresses give an error, not the website."""
    raise HTTPException(404, "Not found")


@app.get("/{path:path}", include_in_schema=False)
def website(path: str) -> FileResponse:
    """Serve a built file if it exists. Otherwise serve the app, which shows the right page."""
    file = (WEBSITE / path).resolve()
    if path and file.is_file() and file.is_relative_to(WEBSITE.resolve()):
        return FileResponse(file)
    index = WEBSITE / "index.html"
    if not index.is_file():
        raise HTTPException(404, "The website is not built yet. Run: make build")
    return FileResponse(index)
