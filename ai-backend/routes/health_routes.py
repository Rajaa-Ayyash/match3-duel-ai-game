from fastapi import APIRouter

from models.chat_models import HealthResponse


router = APIRouter(
    prefix="/api/v1",
    tags=["System"]
)


@router.get(
    "/health",
    response_model=HealthResponse
)
async def health_check() -> HealthResponse:

    return HealthResponse(
        status="healthy",
        service="Match-3 Duel AI Backend",
        version="1.0.0"
    )
