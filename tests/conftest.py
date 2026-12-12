"""Shared test setup."""

import pytest
from fastapi.testclient import TestClient

from cv_match.api import create_app


@pytest.fixture
def client() -> TestClient:
    """A test client that talks to a fresh copy of the service."""
    return TestClient(create_app())
