
from models.analysis_models import (
    AIFeedback,
    MatchAnalysisRequest,
    PerformanceMetrics,
)


class AnalysisFallbackService:

    def generate_feedback(
        self,
        request: MatchAnalysisRequest,
        metrics: PerformanceMetrics
    ) -> AIFeedback:

        stats = request.statistics

        result_messages = {
            "win": "You won the match.",
            "loss": "You lost the match.",
            "draw": "The match ended in a draw."
        }

        summary = result_messages[request.result]

        strengths = []
        areas_for_improvement = []

        if stats.turns_played == 0:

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

        summary += (
            f" You completed {stats.valid_moves} valid "
            f"swaps and matched "
            f"{metrics.total_tiles_matched} tiles."
        )

        if stats.valid_moves > 0:

            strengths.append(
                f"You completed {stats.valid_moves} "
                "valid swaps."
            )

        if stats.damage_dealt > 0:

            strengths.append(
                f"You dealt {stats.damage_dealt} damage."
            )

        if stats.special_attacks_used > 0:

            strengths.append(
                f"You used {stats.special_attacks_used} "
                "special attacks."
            )

        if stats.invalid_moves > 0:

            areas_for_improvement.append(
                f"You made {stats.invalid_moves} "
                "invalid swaps. Check potential "
                "matches before swapping."
            )

        if stats.timeouts > 0:

            areas_for_improvement.append(
                f"You experienced {stats.timeouts} "
                "turn timeouts. Monitor the turn timer."
            )

        if stats.invalid_moves > 0 and stats.timeouts > 0:

            recommendation = (
                "Check potential matches before swapping "
                "and monitor the turn timer."
            )

        elif stats.invalid_moves > 0:

            recommendation = (
                "Check whether a swap creates a valid "
                "horizontal or vertical match."
            )

        elif stats.timeouts > 0:

            recommendation = (
                "Complete a valid action before "
                "the turn timer expires."
            )

        else:

            recommendation = (
                "Review your match statistics and "
                "practice balancing offensive and "
                "defensive actions."
            )

        return AIFeedback(
            summary=summary,
            strengths=strengths[:3],
            areas_for_improvement=(
                areas_for_improvement[:3]
            ),
            recommendation=recommendation
        )


analysis_fallback_service = AnalysisFallbackService()
