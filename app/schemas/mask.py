from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.core.masking.enums import MaskingRule
from app.schemas.errors import FieldError


class MaskJsonRequest(BaseModel):
    data: dict[str, Any] = Field(..., description="Objeto contendo os dados a serem mascarados.")
    rules: dict[str, MaskingRule] = Field(
        ...,
        description=(
            "Mapeamento campo -> regra de mascaramento "
            "(CPF, CNPJ, EMAIL, PHONE, CREDIT_CARD, NAME, HASH)."
        ),
    )

    @field_validator("data")
    @classmethod
    def data_not_empty(cls, v: dict[str, Any]) -> dict[str, Any]:
        if not v:
            raise ValueError("O campo 'data' não pode estar vazio.")
        return v

    @field_validator("rules")
    @classmethod
    def rules_not_empty(cls, v: dict[str, MaskingRule]) -> dict[str, MaskingRule]:
        if not v:
            raise ValueError("O campo 'rules' não pode estar vazio.")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "data": {
                    "nome": "Maria Oliveira",
                    "cpf": "12345678900",
                    "email": "maria@teste.com",
                    "telefone": "11988887777",
                    "cartao": "4111111111111111",
                },
                "rules": {
                    "cpf": "CPF",
                    "email": "EMAIL",
                    "telefone": "PHONE",
                    "cartao": "CREDIT_CARD",
                    "nome": "NAME",
                },
            }
        }
    }


class MaskJsonResponse(BaseModel):
    status: str = "success"
    masked_data: dict[str, Any]


class MaskTextRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Texto livre a ser anonimizado.")


class MaskTextResponse(BaseModel):
    masked_text: str


class MaskJsonBatchItemResult(BaseModel):
    """Resultado de um único item de um lote enviado a /mask/json/batch.

    Um item inválido não derruba o lote inteiro: seu erro é reportado aqui,
    no mesmo formato campo/mensagem usado nas respostas RFC 7807, enquanto os
    demais itens do lote são processados normalmente.
    """

    index: int = Field(..., description="Posição do item no lote (baseada em zero).")
    status: Literal["success", "error"] = Field(
        ..., description="Resultado do processamento deste item específico."
    )
    masked_data: dict[str, Any] | None = Field(
        default=None, description="Dados mascarados; presente quando status é 'success'."
    )
    detail: str | None = Field(
        default=None, description="Explicação legível do erro; presente quando status é 'error'."
    )
    errors: list[FieldError] | None = Field(
        default=None, description="Erros por campo; presente quando status é 'error'."
    )


class MaskJsonBatchResponse(BaseModel):
    results: list[MaskJsonBatchItemResult] = Field(
        ..., description="Resultado de cada item do lote, na mesma ordem da requisição."
    )
