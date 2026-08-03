"""The HASH rule's salt is wired through FastAPI's dependency injection
(Depends(get_settings)) rather than read from a hidden global, specifically so
it can be swapped per-test via app.dependency_overrides without touching
environment variables or process-wide caches."""

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import app


def _settings_with_salt(salt: str) -> Settings:
    return Settings(hash_salt=salt)


def test_hash_rule_reflects_overridden_settings() -> None:
    app.dependency_overrides[get_settings] = lambda: _settings_with_salt("override-salt-a")
    try:
        client = TestClient(app)
        response = client.post(
            "/api/v1/mask/json",
            json={"data": {"user_id": "abc-123"}, "rules": {"user_id": "HASH"}},
        )
        assert response.status_code == 200
        hash_a = response.json()["masked_data"]["user_id"]
    finally:
        app.dependency_overrides.pop(get_settings, None)

    app.dependency_overrides[get_settings] = lambda: _settings_with_salt("override-salt-b")
    try:
        client = TestClient(app)
        response = client.post(
            "/api/v1/mask/json",
            json={"data": {"user_id": "abc-123"}, "rules": {"user_id": "HASH"}},
        )
        assert response.status_code == 200
        hash_b = response.json()["masked_data"]["user_id"]
    finally:
        app.dependency_overrides.pop(get_settings, None)

    assert hash_a != hash_b
