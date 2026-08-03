"""Pure masking algorithms. Each function receives a raw value and returns its masked form.

Invalid input formats raise MaskingValueError so callers can turn them into 422 responses.
"""
from __future__ import annotations

import hashlib
import re

_DIGITS_RE = re.compile(r"\D+")


class MaskingValueError(ValueError):
    pass


def _only_digits(value: str) -> str:
    return _DIGITS_RE.sub("", value)


def mask_cpf(value: str) -> str:
    digits = _only_digits(str(value))
    if len(digits) != 11:
        raise MaskingValueError("CPF deve conter 11 dígitos numéricos.")
    return f"***.{digits[3:6]}.{digits[6:9]}-**"


def mask_cnpj(value: str) -> str:
    digits = _only_digits(str(value))
    if len(digits) != 14:
        raise MaskingValueError("CNPJ deve conter 14 dígitos numéricos.")
    return f"**.{digits[2:5]}.{digits[5:8]}/{digits[8:12]}-**"


def mask_email(value: str) -> str:
    value = str(value).strip()
    local, sep, domain = value.partition("@")
    if not sep or not local or not domain:
        raise MaskingValueError("E-mail inválido.")
    if len(local) <= 4:
        masked_local = local[0] + "*" * (len(local) - 1)
    else:
        masked_local = local[0] + "*" * (len(local) - 2) + local[-1]
    return f"{masked_local}@{domain}"


def mask_phone(value: str) -> str:
    digits = _only_digits(str(value))
    if len(digits) > 11 and digits.startswith("55"):
        digits = digits[2:]
    if len(digits) not in (10, 11):
        raise MaskingValueError("Telefone deve conter DDD + número (10 ou 11 dígitos).")
    ddd, number = digits[:2], digits[2:]
    last4 = number[-4:]
    stars = "*" * (len(number) - 4)
    return f"+55 ({ddd}) {stars}-{last4}"


def mask_credit_card(value: str) -> str:
    digits = _only_digits(str(value))
    if not 13 <= len(digits) <= 19:
        raise MaskingValueError("Número de cartão inválido.")
    first, last = digits[:4], digits[-4:]
    if len(digits) == 16:
        return f"{first} **** **** {last}"
    middle_len = len(digits) - 8
    return f"{first}{'*' * middle_len}{last}"


def mask_name(value: str) -> str:
    words = str(value).split(" ")
    masked_words = [w[0] + "*" * (len(w) - 1) if w else w for w in words]
    return " ".join(masked_words)


def mask_generic_hash(value: str, salt: str) -> str:
    digest = hashlib.sha256(f"{salt}:{value}".encode("utf-8")).hexdigest()
    return f"hash:{digest[:16]}"
