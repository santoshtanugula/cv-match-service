"""The web service: its addresses and what each one answers."""

from fastapi import FastAPI
from pydantic import BaseModel

from cv_match import __version__


class Health(BaseModel):
    """What the health check answers."""

    status: str
    version: str


def create_app() -> FastAPI:
    """Build the web service. Tests call this to get a fresh copy each time."""
    app = FastAPI(
        title="CV match service",
        summary="Reads a CV and returns structured data.",
        version=__version__,
    )

    @app.get("/health")
    def health() -> Health:
        """Say that the service is up, and which version is running."""
        return Health(status="ok", version=__version__)

    return app


app = create_app()
