from enum import Enum


class MaskingRule(str, Enum):
    CPF = "CPF"
    CNPJ = "CNPJ"
    EMAIL = "EMAIL"
    PHONE = "PHONE"
    CREDIT_CARD = "CREDIT_CARD"
    NAME = "NAME"
    HASH = "HASH"
