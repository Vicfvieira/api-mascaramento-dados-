"""Global exception handlers producing RFC 7807 (Problem Details) responses."""

from __future__ import annotations

from typing import Any

from fastapi import Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.schemas.errors import build_problem

PROBLEM_JSON_MEDIA_TYPE = "application/problem+json"

_TITLES: dict[int, str] = {
    status.HTTP_400_BAD_REQUEST: "Requisição inválida",
    status.HTTP_404_NOT_FOUND: "Recurso não encontrado",
    status.HTTP_405_METHOD_NOT_ALLOWED: "Método não permitido",
    status.HTTP_422_UNPROCESSABLE_ENTITY: "Erro de validação",
    status.HTTP_429_TOO_MANY_REQUESTS: "Limite de requisições excedido",
    status.HTTP_500_INTERNAL_SERVER_ERROR: "Erro interno do servidor",
}


def _title_for(status_code: int) -> str:
    return _TITLES.get(status_code, "Erro")


def _problem_response(
    status_code: int,
    detail: str,
    instance: str,
    errors: list[dict[str, Any]] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=build_problem(status_code, _title_for(status_code), detail, instance, errors),
        media_type=PROBLEM_JSON_MEDIA_TYPE,
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    errors: list[dict[str, Any]] | None = None
    if isinstance(exc.detail, dict):
        detail = str(exc.detail.get("detail", "Erro ao processar a requisição."))
        raw_errors = exc.detail.get("errors")
        if raw_errors:
            errors = jsonable_encoder(raw_errors)
    else:
        detail = str(exc.detail)
    return _problem_response(exc.status_code, detail, str(request.url.path), errors)


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = [
        {"field": ".".join(str(loc) for loc in err["loc"]), "message": err["msg"]}
        for err in exc.errors()
    ]
    return _problem_response(
        status.HTTP_422_UNPROCESSABLE_ENTITY,
        "Um ou mais campos do payload são inválidos.",
        str(request.url.path),
        jsonable_encoder(errors),
    )


async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return _problem_response(
        status.HTTP_429_TOO_MANY_REQUESTS,
        f"Limite de requisições excedido: {exc.detail}.",
        str(request.url.path),
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return _problem_response(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "Erro interno inesperado no servidor.",
        str(request.url.path),
    )
