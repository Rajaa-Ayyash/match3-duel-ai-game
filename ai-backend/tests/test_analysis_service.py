
import pytest

from pydantic import ValidationError

from models.analysis_models import (
    MatchAnalysisRequest,
    PlayerState,
)

from services.analysis_service import analysis_service
from tests.evaluate_analysis import request


@pytest.fixture
def match_data():
    return request.model_dump()


def calculate(data):
    validated_request = MatchAnalysisRequest.model_validate(
        data
    )

    return analysis_service.calculate_metrics(
        validated_request
    )


# Performance metric tests

def test_total_tiles_matched(match_data):
    assert calculate(match_data).total_tiles_matched == 84


def test_move_accuracy(match_data):
    assert calculate(match_data).move_accuracy == 82.61


def test_average_damage_per_round(match_data):
    assert calculate(
        match_data
    ).average_damage_per_round == 5.25


def test_average_tiles_per_move(match_data):
    assert calculate(
        match_data
    ).average_tiles_per_move == 4.42


def test_timeout_rate(match_data):
    assert calculate(match_data).timeout_rate == 8.33


def test_dominant_element(match_data):
    assert calculate(match_data).dominant_element == "magic"


# Edge cases

def test_mixed_dominant_element(match_data):
    match_data["statistics"]["tiles_matched"]["fire"] = 34

    assert calculate(
        match_data
    ).dominant_element == "mixed"


def test_zero_activity(match_data):
    match_data["rounds_played"] = 0

    stats = match_data["statistics"]

    for key in stats:
        if key != "tiles_matched":
            stats[key] = 0

    stats["tiles_matched"] = {
        element: 0
        for element in stats["tiles_matched"]
    }

    metrics = calculate(match_data)

    assert metrics.total_tiles_matched == 0
    assert metrics.move_accuracy is None
    assert metrics.average_damage_per_round is None
    assert metrics.average_tiles_per_move is None
    assert metrics.timeout_rate is None
    assert metrics.dominant_element == "none"


def test_perfect_move_accuracy(match_data):
    match_data["statistics"]["invalid_moves"] = 0

    assert calculate(match_data).move_accuracy == 100.0


def test_zero_timeout_rate(match_data):
    match_data["statistics"]["timeouts"] = 0
    match_data["statistics"]["valid_moves"] = 21

    assert calculate(match_data).timeout_rate == 0.0


def test_all_turns_timeout(match_data):
    stats = match_data["statistics"]

    for key in stats:
        if key != "tiles_matched":
            stats[key] = 0

    stats["turns_played"] = 24
    stats["timeouts"] = 24

    stats["tiles_matched"] = {
        element: 0
        for element in stats["tiles_matched"]
    }

    metrics = calculate(match_data)

    assert metrics.timeout_rate == 100.0
    assert metrics.average_tiles_per_move is None
    assert metrics.dominant_element == "none"


# Statistical consistency tests

def test_inconsistent_completed_actions(match_data):
    match_data["statistics"]["turns_played"] = 20

    with pytest.raises(
        ValueError,
        match="Completed actions must equal player turns"
    ):
        calculate(match_data)


def test_turns_exceed_rounds(match_data):
    match_data["rounds_played"] = 20

    with pytest.raises(
        ValueError,
        match="Player turns cannot exceed rounds played"
    ):
        calculate(match_data)


# Data validation tests

@pytest.mark.parametrize(
    "field,value",
    [
        ("health", 101),
        ("health", -1),
        ("shield", 31),
        ("shield", -1),
        ("mana", 31),
        ("mana", -1),
        ("score", -1),
        ("health", "42"),
        ("health", True),
    ]
)
def test_invalid_player_state(field, value):
    data = {
        "health": 42,
        "shield": 10,
        "mana": 20,
        "score": 84
    }

    data[field] = value

    with pytest.raises(ValidationError):
        PlayerState(**data)


def test_invalid_match_result(match_data):
    match_data["result"] = "unknown"

    with pytest.raises(ValidationError):
        MatchAnalysisRequest.model_validate(match_data)


def test_invalid_round_count(match_data):
    match_data["rounds_played"] = 31

    with pytest.raises(ValidationError):
        MatchAnalysisRequest.model_validate(match_data)


def test_negative_damage(match_data):
    match_data["statistics"]["damage_dealt"] = -10

    with pytest.raises(ValidationError):
        MatchAnalysisRequest.model_validate(match_data)


def test_negative_tile_count(match_data):
    match_data["statistics"]["tiles_matched"]["fire"] = -3

    with pytest.raises(ValidationError):
        MatchAnalysisRequest.model_validate(match_data)


def test_unexpected_field(match_data):
    match_data["unexpected_field"] = 123

    with pytest.raises(ValidationError):
        MatchAnalysisRequest.model_validate(match_data)
