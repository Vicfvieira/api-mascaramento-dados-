"""Every error response must be RFC 7807 Problem Details, served as
application/problem+json, regardless of which layer raised it."""

from fastapi.testclient import TestClient
from httpx import Response

from app.core.rate_limit import limiter

PROBLEM_JSON = "application/problem+json"
REQUIRED_FIELDS = {"type", "title", "status", "detail", "instance"}


def test_pydantic_validation_error_is_problem_json(client: TestClient) -> None:
    response = client.post("/api/v1/mask/json", json={"data": {}, "rules": {}})
    assert response.status_code == 422
    assert response.headers["content-type"] == PROBLEM_JSON
    body = response.json()
    assert body.keys() >= REQUIRED_FIELDS
    assert body["status"] == 422
    assert body["instance"] == "/api/v1/mask/json"
    assert isinstance(body["errors"], list)
    assert all({"field", "message"} <= err.keys() for err in body["errors"])


def test_domain_validation_error_is_problem_json(client: TestClient) -> None:
    response = client.post(
        "/api/v1/mask/json",
        json={"data": {"cpf": "123"}, "rules": {"cpf": "CPF"}},
    )
    assert response.status_code == 422
    assert response.headers["content-type"] == PROBLEM_JSON
    body = response.json()
    assert body.keys() >= REQUIRED_FIELDS
    assert body["errors"] == [{"field": "cpf", "message": "CPF deve conter 11 dígitos numéricos."}]


def test_not_found_is_problem_json(client: TestClient) -> None:
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert response.headers["content-type"] == PROBLEM_JSON
    body = response.json()
    assert body.keys() >= REQUIRED_FIELDS
    assert body["status"] == 404


def test_rate_limit_exceeded_is_problem_json(client: TestClient) -> None:
    limiter.reset()
    try:
        responses: list[Response] = []
        for _ in range(105):
            response = client.post("/api/v1/mask/text", json={"text": "sem PII aqui"})
            responses.append(response)
            if response.status_code == 429:
                break

        last_response = responses[-1]
        assert last_response.status_code == 429
        assert last_response.headers["content-type"] == PROBLEM_JSON
        body = last_response.json()
        assert body.keys() >= REQUIRED_FIELDS
        assert body["status"] == 429
    finally:
        limiter.reset()
