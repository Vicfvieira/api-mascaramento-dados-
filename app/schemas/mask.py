from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.core.masking.enums import MaskingRule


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
