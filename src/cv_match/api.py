"""The web service: its addresses and what each one answers."""

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from cv_match import __version__
from cv_match.extract import MAX_FILE_BYTES, FileRefused, extract_text
from cv_match.match import match_cv_to_job
from cv_match.models import MatchRequest, MatchResult, ParsedCV, ParseRequest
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


_FILE = {"schema": {"type": "string", "format": "binary"}}
_FILE_BODY = {
    "requestBody": {
        "required": True,
        "description": "The CV file itself, sent as the body of the request.",
        "content": {
            "application/pdf": _FILE,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document": _FILE,
            "text/plain": _FILE,
        },
    }
}


async def _read_body(request: Request) -> bytes:
    """Read the uploaded file into memory, stopping as soon as it is too large."""
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > MAX_FILE_BYTES:
        raise FileRefused(413, "The file is larger than 2 MB.")
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > MAX_FILE_BYTES:
            raise FileRefused(413, "The file is larger than 2 MB.")
    return bytes(data)


def create_app() -> FastAPI:
    """Build the web service. Tests call this to get a fresh copy each time."""
    app = FastAPI(
        title="CV match service",
        summary="Reads a CV, returns structured data, and scores how well it fits a job.",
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

    @app.post("/cv/parse-file", openapi_extra=_FILE_BODY)
    async def parse_file(request: Request) -> ParsedCV:
        """Read a CV sent as a PDF, a Word document (.docx) or a plain text file.

        The file is read in memory and nothing is stored after the answer is sent.
        """
        try:
            data = await _read_body(request)
            text = await run_in_threadpool(extract_text, data)
        except FileRefused as refused:
            raise HTTPException(status_code=refused.status, detail=refused.reason) from None
        return parse_cv(text)

    @app.post("/match")
    def match(request: MatchRequest) -> MatchResult:
        """Score how well a CV fits a job description, both sent as text, and say why.

        Nothing is stored after the answer is sent.
        """
        if not request.cv_text.strip():
            raise HTTPException(status_code=422, detail="The CV text is empty.")
        if not request.job_text.strip():
            raise HTTPException(status_code=422, detail="The job description is empty.")
        return match_cv_to_job(request.cv_text, request.job_text)

    return app


app = create_app()
