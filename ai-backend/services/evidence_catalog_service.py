
from models.analysis_models import (
    MatchAnalysisRequest,
    PerformanceMetrics,
)


class EvidenceCatalogService:

    def build_catalog(
        self,
        request: MatchAnalysisRequest,
        metrics: PerformanceMetrics
    ) -> dict:

        stats = request.statistics

        catalog = {
            "result": request.result,
            "insufficient_evidence": stats.turns_played == 0,
            "observations": {},
            "improvement_opportunities": {}
        }

        if catalog["insufficient_evidence"]:
            return catalog

        observations = catalog["observations"]

        improvements = catalog[
            "improvement_opportunities"
        ]

        total_attempts = (
            stats.valid_moves + stats.invalid_moves
        )

        if stats.valid_moves > 0:

            observations["E_VALID_SWAPS"] = (
                f"You completed {stats.valid_moves} "
                f"valid swaps out of {total_attempts} "
                "swap attempts."
            )

        if metrics.move_accuracy is not None:

            observations["E_ACCURACY"] = (
                f"Your move accuracy was "
                f"{metrics.move_accuracy:.2f}%."
            )

        if metrics.total_tiles_matched > 0:

            observations["E_TILES"] = (
                f"You matched "
                f"{metrics.total_tiles_matched} tiles."
            )

        if stats.damage_dealt > 0:

            observations["E_DAMAGE"] = (
                f"You dealt {stats.damage_dealt} damage."
            )

        if stats.special_attacks_used > 0:

            observations["E_SPECIAL_ATTACKS"] = (
                f"You used "
                f"{stats.special_attacks_used} "
                "special attacks."
            )

        if stats.healing_received > 0:

            observations["E_HEALING"] = (
                f"You received "
                f"{stats.healing_received} healing."
            )

        if stats.shield_gained > 0:

            observations["E_SHIELD"] = (
                f"You gained {stats.shield_gained} shield."
            )

        if stats.tiles_matched.magic > 0:

            observations["E_MAGIC"] = (
                f"You matched "
                f"{stats.tiles_matched.magic} Magic tiles."
            )

        if stats.invalid_moves > 0:

            improvements["I_INVALID_SWAPS"] = {
                "evidence": (
                    f"You made "
                    f"{stats.invalid_moves} invalid swaps."
                ),
                "advice": (
                    "Check whether a swap creates a valid "
                    "horizontal or vertical match "
                    "before performing it."
                )
            }

        if stats.timeouts > 0:

            improvements["I_TIMEOUTS"] = {
                "evidence": (
                    f"You experienced "
                    f"{stats.timeouts} turn timeouts."
                ),
                "advice": (
                    "Monitor the turn timer and complete "
                    "a valid action before time expires."
                )
            }

        return catalog


evidence_catalog_service = EvidenceCatalogService()
