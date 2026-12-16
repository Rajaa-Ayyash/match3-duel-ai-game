
from models.analysis_models import (
    AIFeedback,
    EvidenceSelection,
)

from services.selection_validation_service import (
    selection_validation_service,
)


class FeedbackBuilderService:

    RESULT_MESSAGES = {
        "win": "You won the match.",
        "loss": "You lost the match.",
        "draw": "The match ended in a draw."
    }

    def build_feedback(
        self,
        selection: EvidenceSelection,
        catalog: dict
    ) -> AIFeedback:

        # Validate before generating player feedback

        errors = (
            selection_validation_service.validate_selection(
                selection,
                catalog
            )
        )

        if errors:

            raise ValueError(
                "Invalid evidence selection: "
                + "; ".join(errors)
            )

        summary = self.RESULT_MESSAGES[
            catalog["result"]
        ]

        observations = catalog["observations"]

        opportunities = catalog[
            "improvement_opportunities"
        ]

        # Handle insufficient gameplay evidence

        if catalog["insufficient_evidence"]:

            return AIFeedback(
                summary=(
                    f"{summary} Insufficient gameplay "
                    "activity was recorded for a "
                    "performance evaluation."
                ),
                strengths=[],
                areas_for_improvement=[],
                recommendation=(
                    "Complete a match to receive "
                    "more detailed performance feedback."
                )
            )

        # Build factual summary

        if selection.summary_evidence is not None:

            summary += (
                " "
                + observations[
                    selection.summary_evidence
                ]
            )

        # Preserve selected strength order

        strengths = [
            observations[evidence_id]
            for evidence_id in selection.strengths
        ]

        # Preserve improvement priority order

        areas_for_improvement = [
            opportunities[improvement_id]["evidence"]
            for improvement_id in selection.improvements
        ]

        # Build priority recommendation

        if selection.priority_recommendation is not None:

            recommendation = opportunities[
                selection.priority_recommendation
            ]["advice"]

        else:

            recommendation = (
                "Review your match statistics and "
                "continue practicing offensive "
                "and defensive actions."
            )

        return AIFeedback(
            summary=summary,
            strengths=strengths,
            areas_for_improvement=(
                areas_for_improvement
            ),
            recommendation=recommendation
        )


feedback_builder_service = FeedbackBuilderService()
