def test_mask_text_matches_spec_example(client):
    payload = {
        "text": (
            "O cliente João Silva do CPF 123.456.789-00 e email "
            "joao@email.com solicitou suporte."
        )
    }
    response = client.post("/api/v1/mask/text", json=payload)
    assert response.status_code == 200
    assert response.json()["masked_text"] == (
        "O cliente J*** S**** do CPF ***.456.789-** e email "
        "j***@email.com solicitou suporte."
    )


def test_mask_text_empty_rejected(client):
    response = client.post("/api/v1/mask/text", json={"text": ""})
    assert response.status_code == 422
