import asyncio
from collections.abc import Iterator

import pytest
from fastapi import Request
from fastapi.testclient import TestClient

from cv_match.api import _read_body
from cv_match.extract import MAX_FILE_BYTES, FileRefused
from tests.files import blank_pdf, pdf_of, word_of
from tests.samples import MEERA


@pytest.mark.parametrize(
    ("data", "content_type"),
    [
        (pdf_of(MEERA), "application/pdf"),
        (word_of(MEERA), "application/octet-stream"),
        (MEERA.encode(), "text/plain"),
    ],
    ids=["pdf", "word", "text"],
)
def test_a_cv_file_gives_the_same_answer_as_its_text(
    client: TestClient, data: bytes, content_type: str
) -> None:
    expected = client.post("/cv/parse", json={"text": MEERA}).json()

    response = client.post("/cv/parse-file", content=data, headers={"content-type": content_type})

    assert response.status_code == 200
    body = response.json()
    for field in ("name", "email", "phone", "links", "skills", "roles", "years_of_experience"):
        assert body[field] == expected[field], field
    assert body["warnings"] == []


def test_a_file_that_is_too_large_is_refused(client: TestClient) -> None:
    response = client.post("/cv/parse-file", content=b"a" * (MAX_FILE_BYTES + 1))

    assert response.status_code == 413
    assert response.json() == {"detail": "The file is larger than 2 MB."}


def test_a_large_file_sent_in_pieces_without_a_stated_size_is_refused(client: TestClient) -> None:
    def pieces() -> Iterator[bytes]:
        for _ in range(MAX_FILE_BYTES // 65536 + 2):
            yield b"a" * 65536

    response = client.post("/cv/parse-file", content=pieces())

    assert response.status_code == 413


def test_an_empty_upload_is_refused(client: TestClient) -> None:
    response = client.post("/cv/parse-file", content=b"")

    assert response.status_code == 422
    assert response.json() == {"detail": "The file is empty."}


def test_an_unsupported_file_is_refused(client: TestClient) -> None:
    response = client.post("/cv/parse-file", content=b"\x89PNG\r\n\x1a\n\x00\x00")

    assert response.status_code == 415


def test_a_scanned_pdf_is_refused_with_a_reason(client: TestClient) -> None:
    response = client.post("/cv/parse-file", content=blank_pdf())

    assert response.status_code == 422
    assert "scan" in response.json()["detail"]


def test_the_api_description_offers_a_file_upload(client: TestClient) -> None:
    body = client.get("/openapi.json").json()["paths"]["/cv/parse-file"]["post"]["requestBody"]

    assert body["content"]["application/pdf"]["schema"] == {"type": "string", "format": "binary"}


def test_reading_stops_as_soon_as_the_upload_is_too_large() -> None:
    sent = 0

    async def receive() -> dict[str, object]:
        nonlocal sent
        sent += 1
        return {"type": "http.request", "body": b"a" * (1024 * 1024), "more_body": sent < 6}

    request = Request({"type": "http", "method": "POST", "headers": []}, receive)

    with pytest.raises(FileRefused) as caught:
        asyncio.run(_read_body(request))

    assert caught.value.status == 413
    # A 2 MB limit is passed on the third piece of 1 MB; the rest is never read.
    assert sent == 3


def test_an_upload_that_states_a_size_over_the_limit_is_refused_unread() -> None:
    async def receive() -> dict[str, object]:
        raise AssertionError("the body must not be read")

    headers = [(b"content-length", str(MAX_FILE_BYTES + 1).encode())]
    request = Request({"type": "http", "method": "POST", "headers": headers}, receive)

    with pytest.raises(FileRefused):
        asyncio.run(_read_body(request))
