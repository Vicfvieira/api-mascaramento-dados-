from fastapi.testclient import TestClient


def test_batch_all_items_valid(client: TestClient) -> None:
    payload = [
        {"data": {"cpf": "12345678900"}, "rules": {"cpf": "CPF"}},
        {"data": {"email": "maria@teste.com"}, "rules": {"email": "EMAIL"}},
    ]
    response = client.post("/api/v1/mask/json/batch", json=payload)
    assert response.status_code == 200
    results = response.json()["results"]
    assert [r["index"] for r in results] == [0, 1]
    assert [r["status"] for r in results] == ["success", "success"]
    assert results[0]["masked_data"] == {"cpf": "***.456.789-**"}
    assert results[1]["masked_data"] == {"email": "m***a@teste.com"}
    assert results[0]["errors"] is None
    assert results[1]["errors"] is None


def test_batch_invalid_item_in_the_middle_does_not_break_batch(client: TestClient) -> None:
    payload = [
        {"data": {"cpf": "12345678900"}, "rules": {"cpf": "CPF"}},
        {"data": {"cpf": "123"}, "rules": {"cpf": "CPF"}},
        {"data": {"email": "maria@teste.com"}, "rules": {"email": "EMAIL"}},
    ]
    response = client.post("/api/v1/mask/json/batch", json=payload)
    assert response.status_code == 200
    results = response.json()["results"]
    assert len(results) == 3

    assert results[0]["index"] == 0
    assert results[0]["status"] == "success"
    assert results[0]["masked_data"] == {"cpf": "***.456.789-**"}

    assert results[1]["index"] == 1
    assert results[1]["status"] == "error"
    assert results[1]["masked_data"] is None
    assert results[1]["errors"] == [
        {"field": "cpf", "message": "CPF deve conter 11 dígitos numéricos."}
    ]

    assert results[2]["index"] == 2
    assert results[2]["status"] == "success"
    assert results[2]["masked_data"] == {"email": "m***a@teste.com"}


def test_batch_item_with_malformed_schema_reports_per_item_error(client: TestClient) -> None:
    payload = [
        {"data": {"cpf": "12345678900"}, "rules": {"cpf": "CPF"}},
        {"data": {}},
    ]
    response = client.post("/api/v1/mask/json/batch", json=payload)
    assert response.status_code == 200
    results = response.json()["results"]
    assert results[0]["status"] == "success"
    assert results[1]["status"] == "error"
    assert results[1]["detail"] == "Payload do item inválido."
    assert results[1]["errors"] is not None
    assert len(results[1]["errors"]) >= 1


def test_batch_empty_list_returns_empty_results(client: TestClient) -> None:
    response = client.post("/api/v1/mask/json/batch", json=[])
    assert response.status_code == 200
    assert response.json() == {"results": []}


def test_batch_preserves_request_order(client: TestClient) -> None:
    payload = [{"data": {"cpf": "12345678900"}, "rules": {"cpf": "CPF"}} for _ in range(5)]
    response = client.post("/api/v1/mask/json/batch", json=payload)
    assert response.status_code == 200
    results = response.json()["results"]
    assert [r["index"] for r in results] == [0, 1, 2, 3, 4]
    assert all(r["status"] == "success" for r in results)
