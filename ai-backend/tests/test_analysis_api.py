
from unittest.mock import AsyncMock

import httpx
import pytest

from fastapi.testclient import TestClient

from main import app

from models.analysis_models import EvidenceSelection

from tests.evaluate_analysis import request

from services.analysis_llm_service import (
    analysis_llm_service,
)


client = TestClient(app)

ENDPOINT = "/api/v1/analysis"


@pytest.fixture
def match_data():

    return request.model_dump()


@pytest.fixture
def selection_data():

    return {
        "summary_evidence": "E_VALID_SWAPS",
        "strengths": [
            "E_TILES",
            "E_DAMAGE",
            "E_SPECIAL_ATTACKS"
        ],
        "improvements": [
            "I_INVALID_SWAPS",
            "I_TIMEOUTS"
        ],
        "priority_recommendation": "I_INVALID_SWAPS"
    }


@pytest.fixture
def mock_ai(monkeypatch, selection_data):

    selection = EvidenceSelection.model_validate(
        selection_data
    )

    mock = AsyncMock(return_value=selection)

    monkeypatch.setattr(
        analysis_llm_service,
        "_generate_evidence_selection",
        mock
    )

    return mock


def test_valid_analysis(match_data, mock_ai):

    response = client.post(
        ENDPOINT,
        json=match_data
    )

    assert response.status_code == 200

    data = response.json()

    assert data["result"] == "win"

    assert data["analysis_source"] == "llm"

    assert data["metrics"] == {
        "total_tiles_matched": 84,
        "move_accuracy": 82.61,
        "average_damage_per_round": 5.25,
        "average_tiles_per_move": 4.42,
        "timeout_rate": 8.33,
        "dominant_element": "magic"
    }

    assert data["summary"] == (
        "You won the match. "
        "You completed 19 valid swaps "
        "out of 23 swap attempts."
    )

    assert data["strengths"] == [
        "You matched 84 tiles.",
        "You dealt 126 damage.",
        "You used 3 special attacks."
    ]

    assert data["areas_for_improvement"] == [
        "You made 4 invalid swaps.",
        "You experienced 2 turn timeouts."
    ]

    assert data["recommendation"] == (
        "Check whether a swap creates a valid "
        "horizontal or vertical match before "
        "performing it."
    )

    mock_ai.assert_awaited_once()


def test_fallback_response(match_data, monkeypatch):

    mock = AsyncMock(
        side_effect=httpx.ConnectError(
            "Ollama unavailable"
        )
    )

    monkeypatch.setattr(
        analysis_llm_service,
        "_generate_evidence_selection",
        mock
    )

    response = client.post(
        ENDPOINT,
        json=match_data
    )

    assert response.status_code == 200

    data = response.json()

    assert data["analysis_source"] == "fallback"

    assert data["metrics"]["total_tiles_matched"] == 84

    assert data["summary"]

    assert data["recommendation"]

    mock.assert_awaited_once()


@pytest.mark.parametrize(
    "field,value",
    [
        ("health", 150),
        ("health", -1),
        ("shield", 31),
        ("mana", 31),
        ("score", -1),
        ("health", "42"),
        ("health", True)
    ]
)
def test_invalid_player_state(
    match_data,
    mock_ai,
    field,
    value
):

    match_data["player"][field] = value

    response = client.post(
        ENDPOINT,
        json=match_data
    )

    assert response.status_code == 422

    mock_ai.assert_not_awaited()


def test_invalid_match_result(match_data, mock_ai):

    match_data["result"] = "unknown"

    response = client.post(
        ENDPOINT,
        json=match_data
    )

    assert response.status_code == 422

    mock_ai.assert_not_awaited()


def test_inconsistent_statistics(match_data, mock_ai):

    match_data["statistics"]["turns_played"] = 20

    response = client.post(
        ENDPOINT,
        json=match_data
    )

    assert response.status_code == 422

    assert response.json()["detail"] == (
        "Completed actions must equal player turns."
    )

    mock_ai.assert_not_awaited()


def test_invalid_round_count(match_data, mock_ai):

    match_data["rounds_played"] = 31

    response = client.post(
        ENDPOINT,
        json=match_data
    )

    assert response.status_code == 422

    mock_ai.assert_not_awaited()


def test_missing_statistics(match_data, mock_ai):

    del match_data["statistics"]

    response = client.post(
        ENDPOINT,
        json=match_data
    )

    assert response.status_code == 422

    mock_ai.assert_not_awaited()


def test_empty_request(mock_ai):

    response = client.post(
        ENDPOINT,
        json={}
    )

    assert response.status_code == 422

    mock_ai.assert_not_awaited()


def test_unexpected_field(match_data, mock_ai):

    match_data["unexpected_field"] = "invalid"

    response = client.post(
        ENDPOINT,
        json=match_data
    )

    assert response.status_code == 422

    mock_ai.assert_not_awaited()


def test_service_unavailable(match_data, monkeypatch):

    monkeypatch.setattr(
        analysis_llm_service,
        "analyze_match",
        AsyncMock(
            side_effect=RuntimeError(
                "Unexpected service failure"
            )
        )
    )

    response = client.post(
        ENDPOINT,
        json=match_data
    )

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Match analysis is temporarily unavailable."
    )


# New architecture integration tests


@pytest.mark.parametrize(
    "changes",
    [
        {
            "summary_evidence": None
        },
        {
            "strengths": [
                "E_DAMAGE",
                "E_DAMAGE"
            ]
        },
        {
            "improvements": [
                "I_INVALID_SWAPS"
            ]
        },
        {
            "priority_recommendation": "I_TIMEOUTS"
        }
    ]
)
def test_invalid_selection_fallback(
    match_data,
    monkeypatch,
    selection_data,
    changes
):

    selection_data.update(changes)

    selection = EvidenceSelection.model_validate(
        selection_data
    )

    mock = AsyncMock(return_value=selection)

    monkeypatch.setattr(
        analysis_llm_service,
        "_generate_evidence_selection",
        mock
    )

    response = client.post(
        ENDPOINT,
        json=match_data
    )

    assert response.status_code == 200

    data = response.json()

    assert data["analysis_source"] == "fallback"

    assert data["metrics"]["total_tiles_matched"] == 84

    assert data["summary"]

    mock.assert_awaited_once()


def test_unavailable_evidence(
    match_data,
    mock_ai
):

    match_data["statistics"]["damage_dealt"] = 0

    response = client.post(
        ENDPOINT,
        json=match_data
    )

    assert response.status_code == 200

    data = response.json()

    assert data["analysis_source"] == "fallback"

    assert "You dealt 126 damage." not in (
        data["strengths"]
    )

    mock_ai.assert_awaited_once()


def test_zero_activity(match_data, mock_ai):

    match_data["result"] = "draw"

    match_data["rounds_played"] = 0

    match_data["duration_seconds"] = 0

    for player_key in ["player", "opponent"]:

        match_data[player_key] = {
            "health": 100,
            "shield": 0,
            "mana": 0,
            "score": 0
        }

    stats = match_data["statistics"]

    for key in stats:

        if key == "tiles_matched":

            stats[key] = {
                element: 0
                for element in stats[key]
            }

        else:

            stats[key] = 0

    response = client.post(
        ENDPOINT,
        json=match_data
    )

    assert response.status_code == 200

    data = response.json()

    assert data["analysis_source"] == "fallback"

    assert data["result"] == "draw"

    assert data["metrics"]["total_tiles_matched"] == 0

    assert data["metrics"]["move_accuracy"] is None

    assert data["strengths"] == []

    assert data["areas_for_improvement"] == []

    assert "Insufficient gameplay" in data["summary"]

    mock_ai.assert_not_awaited()


def test_response_contract(match_data, mock_ai):

    response = client.post(
        ENDPOINT,
        json=match_data
    )

    assert response.status_code == 200

    data = response.json()

    assert set(data.keys()) == {
        "result",
        "metrics",
        "analysis_source",
        "summary",
        "strengths",
        "areas_for_improvement",
        "recommendation"
    }

    assert set(data["metrics"].keys()) == {
        "total_tiles_matched",
        "move_accuracy",
        "average_damage_per_round",
        "average_tiles_per_move",
        "timeout_rate",
        "dominant_element"
    }

    mock_ai.assert_awaited_once()
