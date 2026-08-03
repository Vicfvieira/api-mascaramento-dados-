"""Edge-case coverage for the masking core: null, empty, whitespace-only and
non-scalar (list/dict) inputs must all fail predictably with MaskingValueError,
never crash with an unrelated exception (IndexError, TypeError, ...).
"""

from collections.abc import Callable
from typing import Any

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

ALL_STRATEGIES: list[Callable[[Any], str]] = [
    mask_cpf,
    mask_cnpj,
    mask_email,
    mask_phone,
    mask_credit_card,
    mask_name,
]


@pytest.mark.parametrize("strategy", ALL_STRATEGIES)
def test_none_input_raises_masking_value_error(strategy: Callable[[Any], str]) -> None:
    with pytest.raises(MaskingValueError):
        strategy(None)


@pytest.mark.parametrize("strategy", ALL_STRATEGIES)
def test_empty_string_raises_masking_value_error(strategy: Callable[[Any], str]) -> None:
    with pytest.raises(MaskingValueError):
        strategy("")


@pytest.mark.parametrize("strategy", ALL_STRATEGIES)
def test_whitespace_only_raises_masking_value_error(strategy: Callable[[Any], str]) -> None:
    with pytest.raises(MaskingValueError):
        strategy("   ")


@pytest.mark.parametrize("strategy", ALL_STRATEGIES)
def test_list_input_raises_masking_value_error(strategy: Callable[[Any], str]) -> None:
    with pytest.raises(MaskingValueError):
        strategy(["not", "a", "scalar"])


@pytest.mark.parametrize("strategy", ALL_STRATEGIES)
def test_dict_input_raises_masking_value_error(strategy: Callable[[Any], str]) -> None:
    with pytest.raises(MaskingValueError):
        strategy({"nested": "object"})


def test_mask_cpf_accepts_numeric_input() -> None:
    assert mask_cpf(12345678900) == "***.456.789-**"


def test_mask_phone_rejects_too_short_number() -> None:
    with pytest.raises(MaskingValueError):
        mask_phone("119999")


def test_mask_credit_card_rejects_too_long_number() -> None:
    with pytest.raises(MaskingValueError):
        mask_credit_card("1" * 20)


def test_mask_email_rejects_missing_domain() -> None:
    with pytest.raises(MaskingValueError):
        mask_email("user@")


def test_mask_email_rejects_missing_local_part() -> None:
    with pytest.raises(MaskingValueError):
        mask_email("@domain.com")


def test_mask_name_single_word() -> None:
    assert mask_name("Madonna") == "M******"


def test_mask_generic_hash_none_raises() -> None:
    with pytest.raises(MaskingValueError):
        mask_generic_hash(None, "salt")


def test_mask_generic_hash_accepts_numeric_id() -> None:
    assert mask_generic_hash(12345, "salt").startswith("hash:")
