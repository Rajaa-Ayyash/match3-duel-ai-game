
import logging

import httpx

from pydantic import ValidationError

from models.analysis_models import (
    AIFeedback,
    EvidenceSelection,
    MatchAnalysisRequest,
    MatchAnalysisResponse,
    PerformanceMetrics,
)

from services.analysis_service import (
    analysis_service,
)

from services.evidence_catalog_service import (
    evidence_catalog_service,
)

from services.selection_prompt_service import (
    selection_prompt_service,
)

from services.feedback_builder_service import (
    feedback_builder_service,
)

from services.analysis_fallback_service import (
    analysis_fallback_service,
)

from services.ollama_service import (
    ollama_service,
)

from services.selection_schema_service import (
    selection_schema_service,
)


logger = logging.getLogger(__name__)


class AnalysisLLMService:

    def __init__(self):

        self.base_url = ollama_service.base_url

        self.model = ollama_service.model

        self.timeout = 30.0

    async def _generate_evidence_selection(
        self,
        catalog: dict
    ) -> EvidenceSelection:

        messages = (
            selection_prompt_service.build_messages(
                catalog
            )
        )

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,

            "format": (
                selection_schema_service.build_schema(
                    catalog
                )
            ),

            "options": {
                "temperature": 0.1,
                "top_p": 0.9,
                "num_predict": 192,
                "num_ctx": 4096
            }
        }

        async with httpx.AsyncClient(
            timeout=self.timeout
        ) as client:

            response = await client.post(
                f"{self.base_url.rstrip('/')}/api/chat",
                json=payload
            )

            response.raise_for_status()

        data = response.json()

        content = data["message"]["content"]


        if not isinstance(content, str):

            raise RuntimeError(
                "Invalid evidence selection response."
            )

        if not content.strip():

            raise RuntimeError(
                "Evidence selection response is empty."
            )

        return EvidenceSelection.model_validate_json(
            content
        )

    async def _generate_ai_feedback(
        self,
        request: MatchAnalysisRequest,
        metrics: PerformanceMetrics
    ) -> AIFeedback:

        catalog = (
            evidence_catalog_service.build_catalog(
                request,
                metrics
            )
        )

        selection = (
            await self._generate_evidence_selection(
                catalog
            )
        )

        logger.debug(
            "LLM evidence selection: %s",
            selection.model_dump_json()
        )

        return feedback_builder_service.build_feedback(
            selection,
            catalog
        )

    async def analyze_match(
        self,
        request: MatchAnalysisRequest
    ) -> MatchAnalysisResponse:

        metrics = analysis_service.calculate_metrics(
            request
        )

        try:

            if request.statistics.turns_played == 0:

                feedback = (
                    analysis_fallback_service
                    .generate_feedback(
                        request,
                        metrics
                    )
                )

                analysis_source = "fallback"

            else:

                feedback = (
                    await self._generate_ai_feedback(
                        request,
                        metrics
                    )
                )

                analysis_source = "llm"

        except (
            httpx.HTTPError,
            ValidationError,
            RuntimeError,
            KeyError,
            TypeError,
            ValueError
        ) as exc:

            logger.warning(
                "AI analysis failed. Using fallback. "
                "Error type: %s. Details: %s",
                type(exc).__name__,
                str(exc)
            )

            feedback = (
                analysis_fallback_service
                .generate_feedback(
                    request,
                    metrics
                )
            )

            analysis_source = "fallback"

        return MatchAnalysisResponse(
            result=request.result,
            metrics=metrics,
            analysis_source=analysis_source,
            summary=feedback.summary,
            strengths=feedback.strengths,
            areas_for_improvement=(
                feedback.areas_for_improvement
            ),
            recommendation=feedback.recommendation
        )


analysis_llm_service = AnalysisLLMService()
