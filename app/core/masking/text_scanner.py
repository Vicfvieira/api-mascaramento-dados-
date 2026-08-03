"""Best-effort PII detection and masking in free text (log anonymizer).

Detection relies on regexes tuned for common Brazilian formats. Structured
patterns (CPF/CNPJ with punctuation, e-mails, grouped credit-card digits,
phone numbers) are reliable; person-name detection is a heuristic (two or
more consecutive Title-Case words) and may miss single-word names or names
written in ALL CAPS / all lowercase. For guaranteed accuracy on known
fields, prefer POST /api/v1/mask/json.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from re import Pattern

from app.core.masking.strategies import (
    mask_cnpj,
    mask_cpf,
    mask_credit_card,
    mask_email,
    mask_name,
    mask_phone,
)

_CNPJ_RE = re.compile(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}")
_CPF_RE = re.compile(r"\d{3}\.\d{3}\.\d{3}-\d{2}")
_EMAIL_RE = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9.-]+")
_CREDIT_CARD_RE = re.compile(r"\b(?:\d{4}[ ]){3}\d{4}\b|\b\d{16}\b")
_PHONE_RE = re.compile(r"(?:\+?55\s?)?\(?\d{2}\)?[\s.-]?\d{4,5}-?\d{4}\b")
_NAME_RE = re.compile(r"\b[A-ZÀ-Ý][a-zà-ÿ]+(?:\s+[A-ZÀ-Ý][a-zà-ÿ]+)+\b")

_PATTERNS: list[tuple[Pattern[str], Callable[[str], str]]] = [
    (_CNPJ_RE, mask_cnpj),
    (_CPF_RE, mask_cpf),
    (_EMAIL_RE, mask_email),
    (_CREDIT_CARD_RE, mask_credit_card),
    (_PHONE_RE, mask_phone),
    (_NAME_RE, mask_name),
]


@dataclass
class _Match:
    start: int
    end: int
    masker: Callable[[str], str]
    text: str


def mask_text(text: str) -> str:
    matches: list[_Match] = []
    for pattern, masker in _PATTERNS:
        for regex_match in pattern.finditer(text):
            matches.append(
                _Match(regex_match.start(), regex_match.end(), masker, regex_match.group())
            )

    matches.sort(key=lambda item: (item.start, -(item.end - item.start)))

    accepted: list[_Match] = []
    last_end = -1
    for m in matches:
        if m.start >= last_end:
            accepted.append(m)
            last_end = m.end

    pieces: list[str] = []
    cursor = 0
    for m in accepted:
        pieces.append(text[cursor : m.start])
        try:
            pieces.append(m.masker(m.text))
        except Exception:
            pieces.append(m.text)
        cursor = m.end
    pieces.append(text[cursor:])
    return "".join(pieces)
