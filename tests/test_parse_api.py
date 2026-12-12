from fastapi.testclient import TestClient

from cv_match.models import MAX_CV_CHARS
from tests.samples import MEERA


def test_parse_returns_the_structured_cv(client: TestClient) -> None:
    response = client.post("/cv/parse", json={"text": MEERA})

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Meera Kapoor"
    assert body["email"] == "meera.kapoor@example.com"
    assert "Python" in body["skills"]
    assert set(body) == {
        "name",
        "email",
        "phone",
        "links",
        "summary",
        "skills",
        "sections",
        "roles",
        "years_of_experience",
        "warnings",
    }


def test_blank_text_is_refused(client: TestClient) -> None:
    response = client.post("/cv/parse", json={"text": "   \n  "})

    assert response.status_code == 422
    assert response.json() == {"detail": "The CV text is empty."}


def test_missing_text_is_refused(client: TestClient) -> None:
    response = client.post("/cv/parse", json={})

    assert response.status_code == 422
    assert response.json() == {"detail": [{"where": ["body", "text"], "problem": "Field required"}]}


def test_text_that_is_too_long_is_refused_without_sending_it_back(client: TestClient) -> None:
    secret = "private-detail "
    response = client.post("/cv/parse", json={"text": secret * (MAX_CV_CHARS // len(secret) + 1)})

    assert response.status_code == 422
    assert "private-detail" not in response.text
    assert response.json()["detail"][0]["where"] == ["body", "text"]


def test_text_at_the_limit_is_accepted(client: TestClient) -> None:
    response = client.post("/cv/parse", json={"text": "a" * MAX_CV_CHARS})

    assert response.status_code == 200
