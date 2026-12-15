from fastapi.testclient import TestClient

from cv_match.models import MAX_JOB_CHARS
from tests.samples import FULL_STACK_JOB, MEERA


def test_match_returns_a_score_and_reasons(client: TestClient) -> None:
    response = client.post("/match", json={"cv_text": MEERA, "job_text": FULL_STACK_JOB})

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "score",
        "verdict",
        "required_skills",
        "nice_to_have_skills",
        "experience",
        "reasons",
        "warnings",
    }
    assert body["verdict"] == "strong"
    assert body["required_skills"]["missing"] == []
    assert body["reasons"]


def test_a_blank_job_is_refused(client: TestClient) -> None:
    response = client.post("/match", json={"cv_text": MEERA, "job_text": "  \n "})

    assert response.status_code == 422
    assert response.json() == {"detail": "The job description is empty."}


def test_a_blank_cv_is_refused(client: TestClient) -> None:
    response = client.post("/match", json={"cv_text": " ", "job_text": FULL_STACK_JOB})

    assert response.status_code == 422
    assert response.json() == {"detail": "The CV text is empty."}


def test_a_missing_job_is_refused(client: TestClient) -> None:
    response = client.post("/match", json={"cv_text": MEERA})

    assert response.status_code == 422
    assert response.json() == {
        "detail": [{"where": ["body", "job_text"], "problem": "Field required"}]
    }


def test_a_job_that_is_too_long_is_refused_without_sending_it_back(client: TestClient) -> None:
    secret = "private-detail "
    job = secret * (MAX_JOB_CHARS // len(secret) + 1)
    response = client.post("/match", json={"cv_text": MEERA, "job_text": job})

    assert response.status_code == 422
    assert "private-detail" not in response.text
    assert "Meera" not in response.text
