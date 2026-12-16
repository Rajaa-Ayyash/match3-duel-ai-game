
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AnalysisBaseModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )


class PlayerState(AnalysisBaseModel):
    health: int = Field(ge=0, le=100)
    shield: int = Field(ge=0, le=30)
    mana: int = Field(ge=0, le=30)
    score: int = Field(ge=0)


class TileStatistics(AnalysisBaseModel):
    fire: int = Field(ge=0)
    water: int = Field(ge=0)
    nature: int = Field(ge=0)
    lightning: int = Field(ge=0)
    magic: int = Field(ge=0)


class PlayerStatistics(AnalysisBaseModel):
    turns_played: int = Field(ge=0, le=30)
    valid_moves: int = Field(ge=0)
    invalid_moves: int = Field(ge=0)

    damage_dealt: int = Field(ge=0)
    damage_received: int = Field(ge=0)

    healing_received: int = Field(ge=0)
    shield_gained: int = Field(ge=0)
    mana_gained: int = Field(ge=0)

    special_attacks_used: int = Field(ge=0)
    timeouts: int = Field(ge=0)

    tiles_matched: TileStatistics


class MatchAnalysisRequest(AnalysisBaseModel):
    result: Literal["win", "loss", "draw"]

    rounds_played: int = Field(ge=0, le=30)
    duration_seconds: int = Field(ge=0)

    player: PlayerState
    opponent: PlayerState

    statistics: PlayerStatistics


class PerformanceMetrics(AnalysisBaseModel):
    total_tiles_matched: int = Field(ge=0)

    move_accuracy: float | None = Field(
        default=None, ge=0, le=100
    )

    average_damage_per_round: float | None = Field(
        default=None, ge=0
    )

    average_tiles_per_move: float | None = Field(
        default=None, ge=0
    )

    timeout_rate: float | None = Field(
        default=None, ge=0, le=100
    )

    dominant_element: Literal[
        "fire",
        "water",
        "nature",
        "lightning",
        "magic",
        "mixed",
        "none"
    ]


class MatchAnalysisResponse(AnalysisBaseModel):
    result: Literal["win", "loss", "draw"]

    metrics: PerformanceMetrics
    analysis_source: Literal["llm", "fallback"]
    summary: str = Field(min_length=1)

    strengths: list[str] = Field(max_length=3)

    areas_for_improvement: list[str] = Field(
        max_length=3
    )

    recommendation: str = Field(min_length=1)

class AIFeedback(AnalysisBaseModel):

    summary: str = Field(
        min_length=1,
        max_length=600
    )

    strengths: list[str] = Field(
        max_length=3
    )

    areas_for_improvement: list[str] = Field(
        max_length=3
    )

    recommendation: str = Field(
        min_length=1,
        max_length=400
    )




ObservationID = Literal[
    "E_VALID_SWAPS",
    "E_ACCURACY",
    "E_TILES",
    "E_DAMAGE",
    "E_SPECIAL_ATTACKS",
    "E_HEALING",
    "E_SHIELD",
    "E_MAGIC"
]


ImprovementID = Literal[
    "I_INVALID_SWAPS",
    "I_TIMEOUTS"
]


StrengthID = Literal[
    "E_VALID_SWAPS",
    "E_TILES",
    "E_DAMAGE",
    "E_SPECIAL_ATTACKS",
    "E_HEALING",
    "E_SHIELD"
]


class EvidenceSelection(AnalysisBaseModel):

    summary_evidence: ObservationID | None

    strengths: list[StrengthID] = Field(
        max_length=3
    )

    improvements: list[ImprovementID] = Field(
        max_length=2
    )

    priority_recommendation: ImprovementID | None
