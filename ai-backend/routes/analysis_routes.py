
import logging

from fastapi import APIRouter, HTTPException

from models.analysis_models import (
    MatchAnalysisRequest,
    MatchAnalysisResponse,
)

from services.analysis_llm_service import (
    analysis_llm_service,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v1",
    tags=["Match Analysis"]
)


@router.post(
    "/analysis",
    response_model=MatchAnalysisResponse,
    summary="Analyze a completed match",
    description=(
        "Generates personalized post-match feedback "
        "using deterministic performance metrics, "
        "a local language model, and automatic fallback."
    )
)
async def analyze_match(
    request: MatchAnalysisRequest
) -> MatchAnalysisResponse:

    try:

        return await analysis_llm_service.analyze_match(
            request
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc

    except RuntimeError as exc:

        logger.exception(
            "Match analysis service failed."
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Match analysis is temporarily unavailable."
            )
        ) from exc
