from collections.abc import Callable
from typing import Any

from app.core.masking.enums import MaskingRule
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

_STRATEGIES: dict[MaskingRule, Callable[[Any], str]] = {
    MaskingRule.CPF: mask_cpf,
    MaskingRule.CNPJ: mask_cnpj,
    MaskingRule.EMAIL: mask_email,
    MaskingRule.PHONE: mask_phone,
    MaskingRule.CREDIT_CARD: mask_credit_card,
    MaskingRule.NAME: mask_name,
}


class MaskingValidationError(Exception):
    def __init__(self, errors: dict[str, str]):
        self.errors = errors
        super().__init__("Falha ao aplicar regras de mascaramento.")


def apply_rule(rule: MaskingRule, value: Any, hash_salt: str) -> str:
    if rule == MaskingRule.HASH:
        return mask_generic_hash(value, hash_salt)
    return _STRATEGIES[rule](value)


def mask_json(
    data: dict[str, Any], rules: dict[str, MaskingRule], hash_salt: str
) -> dict[str, Any]:
    """Apply masking rules to a dict, field by field.

    Fields present in `data` but absent from `rules` are returned unchanged
    (passthrough). Raises MaskingValidationError, collecting every failing
    field, if a rule references a missing field or an unmaskable value.
    """
    masked_data: dict[str, Any] = dict(data)
    errors: dict[str, str] = {}

    for field, rule in rules.items():
        if field not in data:
            errors[field] = f"Campo '{field}' não encontrado em 'data'."
            continue
        try:
            masked_data[field] = apply_rule(rule, data[field], hash_salt)
        except MaskingValueError as exc:
            errors[field] = str(exc)

    if errors:
        raise MaskingValidationError(errors)

    return masked_data
