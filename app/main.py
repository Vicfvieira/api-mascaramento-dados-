from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import (
    http_exception_handler,
    rate_limit_exceeded_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from app.core.rate_limit import limiter

settings = get_settings()

OPENAPI_TAGS = [
    {"name": "Health", "description": "Verificação de disponibilidade do serviço."},
    {
        "name": "Masking",
        "description": "Mascaramento, pseudoanonimização e anonimização de dados sensíveis (PII).",
    },
]

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "API RESTful stateless para mascaramento, pseudoanonimização e anonimização de "
        "dados sensíveis (PII), em conformidade com a LGPD e o GDPR.\n\n"
        "Respostas de erro seguem o formato RFC 7807 (Problem Details for HTTP APIs), "
        "servidas com `Content-Type: application/problem+json`."
    ),
    openapi_tags=OPENAPI_TAGS,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.state.limiter = limiter
# Starlette's add_exception_handler stub is invariant on the handler's exception
# parameter, so passing handlers typed for a specific exception subclass (rather
# than the base Exception) trips mypy even though it is correct at runtime.
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)  # type: ignore[arg-type]
app.add_middleware(SlowAPIMiddleware)

app.add_exception_handler(StarletteHTTPException, http_exception_handler)  # type: ignore[arg-type]
app.add_exception_handler(RequestValidationError, validation_exception_handler)  # type: ignore[arg-type]
app.add_exception_handler(Exception, unhandled_exception_handler)

app.include_router(api_router)
