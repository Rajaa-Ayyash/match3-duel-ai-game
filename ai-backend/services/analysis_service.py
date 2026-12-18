
from models.analysis_models import (
    MatchAnalysisRequest,
    PerformanceMetrics,
)


class AnalysisService:

    @staticmethod
    def _safe_divide(
        numerator: int,
        denominator: int,
        multiplier: float = 1.0
    ) -> float | None:

        if denominator == 0:
            return None

        return round(
            (numerator / denominator) * multiplier,
            2
        )

    @staticmethod
    def _get_dominant_element(
        tiles: dict[str, int]
    ) -> str:

        maximum = max(tiles.values(), default=0)

        if maximum == 0:
            return "none"

        dominant_elements = [
            element
            for element, count in tiles.items()
            if count == maximum
        ]

        if len(dominant_elements) > 1:
            return "mixed"

        return dominant_elements[0]

    @staticmethod
    def _validate_statistics(
        request: MatchAnalysisRequest
    ) -> None:

        stats = request.statistics

        completed_actions = (
            stats.valid_moves
            + stats.special_attacks_used
            + stats.timeouts
        )

        if completed_actions != stats.turns_played:
            raise ValueError(
                "Completed actions must equal player turns."
            )

        if stats.turns_played > request.rounds_played:
            raise ValueError(
                "Player turns cannot exceed rounds played."
            )

    def calculate_metrics(
        self,
        request: MatchAnalysisRequest
    ) -> PerformanceMetrics:

        self._validate_statistics(request)

        stats = request.statistics

        tiles = stats.tiles_matched.model_dump()

        total_tiles = sum(tiles.values())

        total_attempts = (
            stats.valid_moves + stats.invalid_moves
        )

        return PerformanceMetrics(
            total_tiles_matched=total_tiles,

            move_accuracy=self._safe_divide(
                stats.valid_moves,
                total_attempts,
                100
            ),

            average_damage_per_round=self._safe_divide(
                stats.damage_dealt,
                request.rounds_played
            ),

            average_tiles_per_move=self._safe_divide(
                total_tiles,
                stats.valid_moves
            ),

            timeout_rate=self._safe_divide(
                stats.timeouts,
                stats.turns_played,
                100
            ),

            dominant_element=self._get_dominant_element(
                tiles
            )
        )


analysis_service = AnalysisService()
