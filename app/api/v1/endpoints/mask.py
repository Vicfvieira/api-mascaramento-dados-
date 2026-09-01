from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import ValidationError as PydanticValidationError

from app.core.config import Settings, get_settings
from app.core.masking.engine import MaskingValidationError, mask_json
from app.core.masking.text_scanner import mask_text
from app.core.rate_limit import limiter
from app.schemas.errors import FieldError, ProblemDetail
from app.schemas.mask import (
    MaskJsonBatchItemResult,
    MaskJsonBatchResponse,
    MaskJsonRequest,
    MaskJsonResponse,
    MaskTextRequest,
    MaskTextResponse,
)

router = APIRouter()

_ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    status.HTTP_422_UNPROCESSABLE_ENTITY: {
        "model": ProblemDetail,
        "description": "Payload inválido ou falha ao aplicar uma ou mais regras de mascaramento.",
    },
    status.HTTP_429_TOO_MANY_REQUESTS: {
        "model": ProblemDetail,
        "description": "Limite de requisições por IP excedido.",
    },
    status.HTTP_500_INTERNAL_SERVER_ERROR: {
        "model": ProblemDetail,
        "description": "Erro interno inesperado.",
    },
}

_MASK_JSON_RESPONSES: dict[int | str, dict[str, Any]] = {
    status.HTTP_200_OK: {"description": "Dados mascarados com sucesso."},
    **_ERROR_RESPONSES,
}

_MASK_TEXT_RESPONSES: dict[int | str, dict[str, Any]] = {
    status.HTTP_200_OK: {"description": "Texto anonimizado com sucesso."},
    **_ERROR_RESPONSES,
}

_MASK_JSON_BATCH_RESPONSES: dict[int | str, dict[str, Any]] = {
    status.HTTP_200_OK: {
        "description": ("Lote processado; cada item traz seu próprio status de sucesso ou erro.")
    },
    **_ERROR_RESPONSES,
}


@router.post(
    "/mask/json",
    response_model=MaskJsonResponse,
    status_code=status.HTTP_200_OK,
    tags=["Masking"],
    summary="Mascara os campos de um objeto JSON",
    description=(
        "Aplica uma regra de mascaramento por campo a um objeto JSON dinâmico. "
        "Campos presentes em `data` sem regra correspondente em `rules` são "
        "retornados sem alteração (passthrough)."
    ),
    responses=_MASK_JSON_RESPONSES,
)
@limiter.limit(get_settings().rate_limit)
async def mask_json_endpoint(
    request: Request,
    payload: MaskJsonRequest,
    settings: Settings = Depends(get_settings),
) -> MaskJsonResponse:
    try:
        masked_data = mask_json(payload.data, payload.rules, settings.hash_salt)
    except MaskingValidationError as exc:
        field_errors = [
            {"field": field, "message": message} for field, message in exc.errors.items()
        ]
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"detail": "Falha ao mascarar um ou mais campos.", "errors": field_errors},
        ) from exc
    return MaskJsonResponse(status="success", masked_data=masked_data)


def _process_batch_item(index: int, raw_item: Any, hash_salt: str) -> MaskJsonBatchItemResult:
    try:
        parsed = MaskJsonRequest.model_validate(raw_item)
    except PydanticValidationError as exc:
        field_errors = [
            FieldError(field=".".join(str(loc) for loc in err["loc"]), message=err["msg"])
            for err in exc.errors()
        ]
        return MaskJsonBatchItemResult(
            index=index,
            status="error",
            detail="Payload do item inválido.",
            errors=field_errors,
        )

    try:
        masked_data = mask_json(parsed.data, parsed.rules, hash_salt)
    except MaskingValidationError as exc:
        field_errors = [
            FieldError(field=field, message=message) for field, message in exc.errors.items()
        ]
        return MaskJsonBatchItemResult(
            index=index,
            status="error",
            detail="Falha ao mascarar um ou mais campos.",
            errors=field_errors,
        )

    return MaskJsonBatchItemResult(index=index, status="success", masked_data=masked_data)


@router.post(
    "/mask/json/batch",
    response_model=MaskJsonBatchResponse,
    status_code=status.HTTP_200_OK,
    tags=["Masking"],
    summary="Mascara uma lista de objetos JSON em lote",
    description=(
        "Aplica a mesma regra de `/mask/json` a cada item de uma lista, na ordem "
        "recebida, reaproveitando a engine de mascaramento existente. Um item "
        "inválido (payload malformado ou valor que falha em uma regra) não "
        "interrompe o lote: seu erro é reportado individualmente no array de "
        'resultados, com `status: "error"`, enquanto os demais itens são '
        "processados normalmente."
    ),
    responses=_MASK_JSON_BATCH_RESPONSES,
)
@limiter.limit(get_settings().rate_limit)
async def mask_json_batch_endpoint(
    request: Request,
    payload: list[dict[str, Any]],
    settings: Settings = Depends(get_settings),
) -> MaskJsonBatchResponse:
    results = [
        _process_batch_item(index, item, settings.hash_salt) for index, item in enumerate(payload)
    ]
    return MaskJsonBatchResponse(results=results)


@router.post(
    "/mask/text",
    response_model=MaskTextResponse,
    status_code=status.HTTP_200_OK,
    tags=["Masking"],
    summary="Anonimiza dados sensíveis em texto livre",
    description=(
        "Detecta e mascara PII (CPF, CNPJ, e-mail, telefone, cartão e nomes próprios) "
        "dentro de um texto livre, preservando o restante do conteúdo. Útil para "
        "anonimizar linhas de log antes de persistência ou compartilhamento."
    ),
    responses=_MASK_TEXT_RESPONSES,
)
@limiter.limit(get_settings().rate_limit)
async def mask_text_endpoint(request: Request, payload: MaskTextRequest) -> MaskTextResponse:
    return MaskTextResponse(masked_text=mask_text(payload.text))
