from fastapi.testclient import TestClient


def test_mask_json_success(client: TestClient) -> None:
    payload = {
        "data": {
            "nome": "Maria Oliveira",
            "cpf": "12345678900",
            "email": "maria@teste.com",
            "telefone": "11988887777",
            "cartao": "4111111111111111",
        },
        "rules": {
            "cpf": "CPF",
            "email": "EMAIL",
            "telefone": "PHONE",
            "cartao": "CREDIT_CARD",
            "nome": "NAME",
        },
    }
    response = client.post("/api/v1/mask/json", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["masked_data"] == {
        "nome": "M**** O*******",
        "cpf": "***.456.789-**",
        "email": "m***a@teste.com",
        "telefone": "+55 (11) *****-7777",
        "cartao": "4111 **** **** 1111",
    }


def test_mask_json_passthrough_for_unruled_fields(client: TestClient) -> None:
    payload = {
        "data": {"cpf": "12345678900", "internal_id": 42},
        "rules": {"cpf": "CPF"},
    }
    response = client.post("/api/v1/mask/json", json=payload)
    assert response.status_code == 200
    assert response.json()["masked_data"]["internal_id"] == 42


def test_mask_json_hash_rule(client: TestClient) -> None:
    payload = {"data": {"user_id": "abc-123"}, "rules": {"user_id": "HASH"}}
    response = client.post("/api/v1/mask/json", json=payload)
    assert response.status_code == 200
    assert response.json()["masked_data"]["user_id"].startswith("hash:")


def test_mask_json_missing_field_returns_422(client: TestClient) -> None:
    payload = {"data": {"email": "a@b.com"}, "rules": {"cpf": "CPF"}}
    response = client.post("/api/v1/mask/json", json=payload)
    assert response.status_code == 422


def test_mask_json_empty_data_rejected(client: TestClient) -> None:
    response = client.post("/api/v1/mask/json", json={"data": {}, "rules": {"a": "CPF"}})
    assert response.status_code == 422


def test_mask_json_invalid_rule_name_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/v1/mask/json",
        json={"data": {"cpf": "123"}, "rules": {"cpf": "NOT_A_RULE"}},
    )
    assert response.status_code == 422


def test_mask_json_invalid_value_for_rule(client: TestClient) -> None:
    response = client.post(
        "/api/v1/mask/json",
        json={"data": {"cpf": "123"}, "rules": {"cpf": "CPF"}},
    )
    assert response.status_code == 422
