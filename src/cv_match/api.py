"""The web service: its addresses and what each one answers."""

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from cv_match import __version__
from cv_match.models import ParsedCV, ParseRequest
from cv_match.parse import parse_cv


class Health(BaseModel):
    """What the health check answers."""

    status: str
    version: str


async def _refuse_without_echo(request: Request, error: Exception) -> JSONResponse:
    """Explain what was wrong with a request without sending its content back.

    The usual answer repeats what was sent. For a CV that is personal data, so
    only the place and the reason are returned.
    """
    assert isinstance(error, RequestValidationError)
    problems = [
        {"where": list(problem["loc"]), "problem": problem["msg"]} for problem in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": problems})


def create_app() -> FastAPI:
    """Build the web service. Tests call this to get a fresh copy each time."""
    app = FastAPI(
        title="CV match service",
        summary="Reads a CV and returns structured data.",
        version=__version__,
    )
    app.add_exception_handler(RequestValidationError, _refuse_without_echo)

    @app.get("/health")
    def health() -> Health:
        """Say that the service is up, and which version is running."""
        return Health(status="ok", version=__version__)

    @app.post("/cv/parse")
    def parse(request: ParseRequest) -> ParsedCV:
        """Read a CV sent as text. Nothing is stored after the answer is sent."""
        if not request.text.strip():
            raise HTTPException(status_code=422, detail="The CV text is empty.")
        return parse_cv(request.text)

    return app


app = create_app()
