
from models.analysis_models import MatchAnalysisRequest
from services.analysis_service import analysis_service


request = MatchAnalysisRequest(
    result="win",
    rounds_played=24,
    duration_seconds=900,

    player={
        "health": 42,
        "shield": 10,
        "mana": 8,
        "score": 84
    },

    opponent={
        "health": 0,
        "shield": 0,
        "mana": 12,
        "score": 67
    },

    statistics={
        "turns_played": 24,
        "valid_moves": 19,
        "invalid_moves": 4,

        "damage_dealt": 126,
        "damage_received": 82,

        "healing_received": 24,
        "shield_gained": 18,
        "mana_gained": 68,

        "special_attacks_used": 3,
        "timeouts": 2,

        "tiles_matched": {
            "fire": 23,
            "water": 9,
            "nature": 12,
            "lightning": 6,
            "magic": 34
        }
    }
)


if __name__ == "__main__":

    metrics = analysis_service.calculate_metrics(
        request
    )

    print("\n=== PERFORMANCE METRICS ===\n")

    print(metrics.model_dump_json(indent=4))
