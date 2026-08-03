from typing import Any, Dict

from app.core.config import get_settings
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

_STRATEGIES = {
    MaskingRule.CPF: mask_cpf,
    MaskingRule.CNPJ: mask_cnpj,
    MaskingRule.EMAIL: mask_email,
    MaskingRule.PHONE: mask_phone,
    MaskingRule.CREDIT_CARD: mask_credit_card,
    MaskingRule.NAME: mask_name,
}


class MaskingValidationError(Exception):
    def __init__(self, errors: Dict[str, str]):
        self.errors = errors
        super().__init__("Falha ao aplicar regras de mascaramento.")


def apply_rule(rule: MaskingRule, value: Any) -> str:
    if rule == MaskingRule.HASH:
        settings = get_settings()
        return mask_generic_hash(str(value), settings.hash_salt)
    return _STRATEGIES[rule](str(value))


def mask_json(data: Dict[str, Any], rules: Dict[str, MaskingRule]) -> Dict[str, Any]:
    masked_data: Dict[str, Any] = dict(data)
    errors: Dict[str, str] = {}

    for field, rule in rules.items():
        if field not in data:
            errors[field] = f"Campo '{field}' não encontrado em 'data'."
            continue
        try:
            masked_data[field] = apply_rule(rule, data[field])
        except MaskingValueError as exc:
            errors[field] = str(exc)

    if errors:
        raise MaskingValidationError(errors)

    return masked_data
