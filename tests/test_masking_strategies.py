import pytest

from app.core.masking.strategies import (
    MaskingValueError,
    mask_cnpj,
    mask_cpf,
    mask_credit_card,
    mask_email,
    mask_generic_hash,
    mask_name,
    mask_phone,
)


def test_mask_cpf_formatted() -> None:
    assert mask_cpf("123.456.789-00") == "***.456.789-**"


def test_mask_cpf_digits_only() -> None:
    assert mask_cpf("12345678900") == "***.456.789-**"


def test_mask_cpf_invalid() -> None:
    with pytest.raises(MaskingValueError):
        mask_cpf("123")


def test_mask_cnpj() -> None:
    assert mask_cnpj("12.345.678/0001-99") == "**.345.678/0001-**"


def test_mask_cnpj_invalid() -> None:
    with pytest.raises(MaskingValueError):
        mask_cnpj("123")


def test_mask_email_long_local() -> None:
    assert mask_email("maria@teste.com") == "m***a@teste.com"


def test_mask_email_short_local() -> None:
    assert mask_email("joao@email.com") == "j***@email.com"


def test_mask_email_invalid() -> None:
    with pytest.raises(MaskingValueError):
        mask_email("not-an-email")


def test_mask_phone_formatted_mobile() -> None:
    assert mask_phone("+55 (11) 99999-8888") == "+55 (11) *****-8888"


def test_mask_phone_raw_digits() -> None:
    assert mask_phone("11988887777") == "+55 (11) *****-7777"


def test_mask_phone_invalid() -> None:
    with pytest.raises(MaskingValueError):
        mask_phone("123")


def test_mask_credit_card_spaced() -> None:
    assert mask_credit_card("4532 1178 9012 3456") == "4532 **** **** 3456"


def test_mask_credit_card_raw_digits() -> None:
    assert mask_credit_card("4111111111111111") == "4111 **** **** 1111"


def test_mask_credit_card_invalid() -> None:
    with pytest.raises(MaskingValueError):
        mask_credit_card("123")


def test_mask_name() -> None:
    assert mask_name("Carlos Eduardo de Souza") == "C***** E****** d* S****"


def test_mask_generic_hash_deterministic() -> None:
    first = mask_generic_hash("id-123", "salt")
    second = mask_generic_hash("id-123", "salt")
    assert first == second
    assert first.startswith("hash:")


def test_mask_generic_hash_different_salt_changes_output() -> None:
    assert mask_generic_hash("id-123", "salt-a") != mask_generic_hash("id-123", "salt-b")
