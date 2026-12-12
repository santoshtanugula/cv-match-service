from fastapi.testclient import TestClient

from cv_match import __version__


def test_health_says_ok_and_reports_the_version(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__}


def test_unknown_address_is_not_found(client: TestClient) -> None:
    assert client.get("/nope").status_code == 404


def test_api_description_is_served(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()

    assert schema["info"]["title"] == "CV match service"
    assert "/health" in schema["paths"]
