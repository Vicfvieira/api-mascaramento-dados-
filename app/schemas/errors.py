from typing import Any

from pydantic import BaseModel, Field


class FieldError(BaseModel):
    field: str = Field(..., description="Nome do campo que falhou na validação.")
    message: str = Field(..., description="Descrição legível do motivo da falha.")


class ProblemDetail(BaseModel):
    """RFC 7807 (Problem Details for HTTP APIs) error payload.

    Served with media type application/problem+json on every error response.
    """

    type: str = Field(
        default="about:blank",
        description="URI do tipo do problema (about:blank quando não há página dedicada).",
    )
    title: str = Field(..., description="Resumo curto e legível do tipo de erro.")
    status: int = Field(..., description="Código de status HTTP repetido no corpo da resposta.")
    detail: str = Field(..., description="Explicação legível específica desta ocorrência do erro.")
    instance: str = Field(..., description="Caminho da requisição que originou o erro.")
    errors: list[FieldError] | None = Field(
        default=None,
        description="Lista de erros por campo, presente em falhas de validação (422).",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "type": "about:blank",
                "title": "Erro de validação",
                "status": 422,
                "detail": "Um ou mais campos são inválidos.",
                "instance": "/api/v1/mask/json",
                "errors": [{"field": "cpf", "message": "CPF deve conter 11 dígitos numéricos."}],
            }
        }
    }


def build_problem(
    status_code: int,
    title: str,
    detail: str,
    instance: str,
    errors: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "type": "about:blank",
        "title": title,
        "status": status_code,
        "detail": detail,
        "instance": instance,
    }
    if errors is not None:
        body["errors"] = errors
    return body
