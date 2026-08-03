import pytest

from app.core.masking.engine import MaskingValidationError, apply_rule, mask_json
from app.core.masking.enums import MaskingRule


def test_apply_rule_hash_uses_injected_salt_not_global_config() -> None:
    result = apply_rule(MaskingRule.HASH, "id-1", hash_salt="explicit-salt")
    assert result.startswith("hash:")


def test_apply_rule_hash_different_salt_changes_result() -> None:
    a = apply_rule(MaskingRule.HASH, "id-1", hash_salt="salt-a")
    b = apply_rule(MaskingRule.HASH, "id-1", hash_salt="salt-b")
    assert a != b


def test_mask_json_null_field_value_collected_as_error() -> None:
    with pytest.raises(MaskingValidationError) as exc_info:
        mask_json({"cpf": None}, {"cpf": MaskingRule.CPF}, hash_salt="salt")
    assert "cpf" in exc_info.value.errors


def test_mask_json_nested_object_field_collected_as_error() -> None:
    with pytest.raises(MaskingValidationError) as exc_info:
        mask_json({"cpf": {"nested": True}}, {"cpf": MaskingRule.CPF}, hash_salt="salt")
    assert "cpf" in exc_info.value.errors


def test_mask_json_collects_multiple_field_errors_independently() -> None:
    with pytest.raises(MaskingValidationError) as exc_info:
        mask_json(
            {"cpf": "123", "email": "not-an-email"},
            {"cpf": MaskingRule.CPF, "email": MaskingRule.EMAIL},
            hash_salt="salt",
        )
    assert set(exc_info.value.errors.keys()) == {"cpf", "email"}


def test_mask_json_passthrough_preserves_unruled_types() -> None:
    result = mask_json(
        {"cpf": "12345678900", "count": 3, "active": True, "tags": ["a", "b"]},
        {"cpf": MaskingRule.CPF},
        hash_salt="salt",
    )
    assert result["count"] == 3
    assert result["active"] is True
    assert result["tags"] == ["a", "b"]
