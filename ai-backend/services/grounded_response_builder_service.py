
from models.knowledge_selection_models import (
    KnowledgeSelection
)

from services.knowledge_catalog_service import (
    knowledge_catalog_service
)

from services.knowledge_selection_validation_service import (
    knowledge_selection_validation_service
)

from services.guardrail_service import (
    guardrail_service
)

from services.language_service import (
    language_service
)


class GroundedResponseBuilderService:

    SUPPORTED_LANGUAGES = frozenset({
        "ar",
        "en"
    })

    def build_response(
        self,
        selection: KnowledgeSelection,
        language: str
    ) -> str:

        if language not in self.SUPPORTED_LANGUAGES:

            raise ValueError(
                "Unsupported response language."
            )

        validated = (
            knowledge_selection_validation_service
            .validate(selection)
        )

        if validated.status != "answered":

            return self.build_refusal(
                validated.status,
                language
            )

        answers = []

        for fact_id in validated.selected_facts:

            answer = knowledge_catalog_service.get_answer(
                fact_id,
                language
            )

            if not isinstance(answer, str):

                raise RuntimeError(
                    f"Invalid answer for fact: {fact_id}"
                )

            answer = answer.strip()

            if not answer:

                raise RuntimeError(
                    f"Empty answer for fact: {fact_id}"
                )

            if not language_service.is_valid_response(
                answer,
                language
            ):

                raise RuntimeError(
                    f"Invalid answer language for fact: {fact_id}"
                )

            answers.append(answer)

        response = "\n\n".join(answers)

        if not language_service.is_valid_response(
            response,
            language
        ):

            raise RuntimeError(
                "Invalid grounded response language."
            )

        return response

    def build_refusal(
        self,
        status: str,
        language: str
    ) -> str:

        refusals = {
            "unknown": guardrail_service.UNKNOWN_REFUSAL,
            "out_of_scope": guardrail_service.SCOPE_REFUSAL,
            "unfair": guardrail_service.FAIRNESS_REFUSAL
        }

        if status not in refusals:

            raise ValueError(
                "Invalid refusal status."
            )

        if language not in self.SUPPORTED_LANGUAGES:

            raise ValueError(
                "Unsupported response language."
            )

        return guardrail_service.localize_response(
            refusals[status],
            language
        )


grounded_response_builder_service = (
    GroundedResponseBuilderService()
)
