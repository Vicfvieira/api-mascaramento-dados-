"""Pure masking algorithms. Each function receives a raw value and returns its masked form.

Invalid or unsupported input (None, empty, wrong format, non-scalar types) raises
MaskingValueError so callers can turn it into a 422 response with a per-field message.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

_DIGITS_RE = re.compile(r"\D+")


class MaskingValueError(ValueError):
    pass


def _ensure_value(value: Any) -> str:
    if value is None:
        raise MaskingValueError("O valor não pode ser nulo.")
    if isinstance(value, list | dict):
        raise MaskingValueError("Tipo de valor não suportado (esperado texto ou número).")
    text = str(value).strip()
    if not text:
        raise MaskingValueError("O valor não pode ser vazio.")
    return text


def _only_digits(value: str) -> str:
    return _DIGITS_RE.sub("", value)


def mask_cpf(value: Any) -> str:
    digits = _only_digits(_ensure_value(value))
    if len(digits) != 11:
        raise MaskingValueError("CPF deve conter 11 dígitos numéricos.")
    return f"***.{digits[3:6]}.{digits[6:9]}-**"


def mask_cnpj(value: Any) -> str:
    digits = _only_digits(_ensure_value(value))
    if len(digits) != 14:
        raise MaskingValueError("CNPJ deve conter 14 dígitos numéricos.")
    return f"**.{digits[2:5]}.{digits[5:8]}/{digits[8:12]}-**"


def mask_email(value: Any) -> str:
    text = _ensure_value(value)
    local, sep, domain = text.partition("@")
    if not sep or not local or not domain:
        raise MaskingValueError("E-mail inválido.")
    if len(local) <= 4:
        masked_local = local[0] + "*" * (len(local) - 1)
    else:
        masked_local = local[0] + "*" * (len(local) - 2) + local[-1]
    return f"{masked_local}@{domain}"


def mask_phone(value: Any) -> str:
    digits = _only_digits(_ensure_value(value))
    if len(digits) > 11 and digits.startswith("55"):
        digits = digits[2:]
    if len(digits) not in (10, 11):
        raise MaskingValueError("Telefone deve conter DDD + número (10 ou 11 dígitos).")
    ddd, number = digits[:2], digits[2:]
    last4 = number[-4:]
    stars = "*" * (len(number) - 4)
    return f"+55 ({ddd}) {stars}-{last4}"


def mask_credit_card(value: Any) -> str:
    digits = _only_digits(_ensure_value(value))
    if not 13 <= len(digits) <= 19:
        raise MaskingValueError("Número de cartão inválido (esperado entre 13 e 19 dígitos).")
    first, last = digits[:4], digits[-4:]
    if len(digits) == 16:
        return f"{first} **** **** {last}"
    middle_len = len(digits) - 8
    return f"{first}{'*' * middle_len}{last}"


def mask_name(value: Any) -> str:
    text = _ensure_value(value)
    words = text.split(" ")
    masked_words = [w[0] + "*" * (len(w) - 1) if w else w for w in words]
    return " ".join(masked_words)


def mask_generic_hash(value: Any, salt: str) -> str:
    text = _ensure_value(value)
    digest = hashlib.sha256(f"{salt}:{text}".encode()).hexdigest()
    return f"hash:{digest[:16]}"
