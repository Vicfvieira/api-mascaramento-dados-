from fastapi import APIRouter, HTTPException, Request, status

from app.core.config import get_settings
from app.core.masking.engine import MaskingValidationError, mask_json
from app.core.masking.text_scanner import mask_text
from app.core.rate_limit import limiter
from app.schemas.mask import (
    MaskJsonRequest,
    MaskJsonResponse,
    MaskTextRequest,
    MaskTextResponse,
)

router = APIRouter()
settings = get_settings()


@router.post("/mask/json", response_model=MaskJsonResponse, tags=["Masking"])
@limiter.limit(settings.rate_limit)
async def mask_json_endpoint(request: Request, payload: MaskJsonRequest) -> MaskJsonResponse:
    try:
        masked_data = mask_json(payload.data, payload.rules)
    except MaskingValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": "Falha ao mascarar um ou mais campos.", "fields": exc.errors},
        ) from exc
    return MaskJsonResponse(status="success", masked_data=masked_data)


@router.post("/mask/text", response_model=MaskTextResponse, tags=["Masking"])
@limiter.limit(settings.rate_limit)
async def mask_text_endpoint(request: Request, payload: MaskTextRequest) -> MaskTextResponse:
    return MaskTextResponse(masked_text=mask_text(payload.text))
