
import asyncio
from unittest.mock import AsyncMock

import httpx
import pytest

from models.analysis_models import (
    EvidenceSelection,
    MatchAnalysisRequest,
)

from services.analysis_llm_service import (
    AnalysisLLMService,
)

from services.analysis_service import (
    analysis_service,
)

from tests.evaluate_analysis import request


@pytest.fixture
def service():

    return AnalysisLLMService()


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


def mock_selection(
    service,
    monkeypatch,
    data
):

    selection = EvidenceSelection.model_validate(
        data
    )

    mock = AsyncMock(return_value=selection)

    monkeypatch.setattr(
        service,
        "_generate_evidence_selection",
        mock
    )

    return mock


def test_successful_analysis(
    service,
    monkeypatch,
    selection_data
):

    mock = mock_selection(
        service,
        monkeypatch,
        selection_data
    )

    response = asyncio.run(
        service.analyze_match(request)
    )

    assert response.analysis_source == "llm"

    assert response.result == "win"

    assert response.summary == (
        "You won the match. "
        "You completed 19 valid swaps "
        "out of 23 swap attempts."
    )

    assert response.strengths == [
        "You matched 84 tiles.",
        "You dealt 126 damage.",
        "You used 3 special attacks."
    ]

    assert response.areas_for_improvement == [
        "You made 4 invalid swaps.",
        "You experienced 2 turn timeouts."
    ]

    assert response.recommendation == (
        "Check whether a swap creates a valid "
        "horizontal or vertical match before "
        "performing it."
    )

    mock.assert_awaited_once()


@pytest.mark.parametrize(
    "error",
    [
        httpx.ConnectError("Connection failed"),
        httpx.ReadTimeout("Request timed out"),
        ValueError("Invalid JSON"),
        RuntimeError("Empty model response"),
        KeyError("message"),
        TypeError("Invalid response type"),
    ]
)
def test_model_failure_fallback(
    service,
    monkeypatch,
    error
):

    monkeypatch.setattr(
        service,
        "_generate_evidence_selection",
        AsyncMock(side_effect=error)
    )

    response = asyncio.run(
        service.analyze_match(request)
    )

    assert response.analysis_source == "fallback"

    assert response.result == request.result

    assert response.metrics.total_tiles_matched == 84

    assert response.summary.strip()

    assert response.recommendation.strip()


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
            "improvements": [
                "I_INVALID_SWAPS",
                "I_INVALID_SWAPS"
            ]
        },
        {
            "priority_recommendation": None
        },
        {
            "priority_recommendation": "I_TIMEOUTS"
        },
        {
            "improvements": []
        },
    ]
)
def test_contextual_rejection(
    service,
    monkeypatch,
    selection_data,
    changes
):

    selection_data.update(changes)

    mock_selection(
        service,
        monkeypatch,
        selection_data
    )

    response = asyncio.run(
        service.analyze_match(request)
    )

    assert response.analysis_source == "fallback"

    assert response.metrics.total_tiles_matched == 84


def test_unavailable_evidence_rejected(
    service,
    monkeypatch,
    selection_data
):

    data = request.model_dump()

    data["statistics"]["damage_dealt"] = 0

    modified_request = (
        MatchAnalysisRequest.model_validate(data)
    )

    mock_selection(
        service,
        monkeypatch,
        selection_data
    )

    response = asyncio.run(
        service.analyze_match(modified_request)
    )

    assert response.analysis_source == "fallback"

    assert "You dealt 126 damage." not in (
        response.strengths
    )


def test_metrics_preserved(
    service,
    monkeypatch,
    selection_data
):

    mock_selection(
        service,
        monkeypatch,
        selection_data
    )

    response = asyncio.run(
        service.analyze_match(request)
    )

    expected_metrics = (
        analysis_service.calculate_metrics(request)
    )

    assert response.metrics == expected_metrics


def test_fallback_metrics_preserved(
    service,
    monkeypatch
):

    monkeypatch.setattr(
        service,
        "_generate_evidence_selection",
        AsyncMock(
            side_effect=httpx.ConnectError(
                "Ollama unavailable"
            )
        )
    )

    response = asyncio.run(
        service.analyze_match(request)
    )

    expected_metrics = (
        analysis_service.calculate_metrics(request)
    )

    assert response.analysis_source == "fallback"

    assert response.metrics == expected_metrics


def test_invalid_statistics_not_hidden(
    service,
    monkeypatch
):

    data = request.model_dump()

    data["statistics"]["turns_played"] = 20

    invalid_request = (
        MatchAnalysisRequest.model_validate(data)
    )

    mock = AsyncMock()

    monkeypatch.setattr(
        service,
        "_generate_evidence_selection",
        mock
    )

    with pytest.raises(ValueError):

        asyncio.run(
            service.analyze_match(invalid_request)
        )

    mock.assert_not_awaited()


def test_zero_turns_skip_llm(
    service,
    monkeypatch
):

    data = request.model_dump()

    data["result"] = "draw"
    data["rounds_played"] = 0
    data["duration_seconds"] = 0

    for player_key in ["player", "opponent"]:

        data[player_key] = {
            "health": 100,
            "shield": 0,
            "mana": 0,
            "score": 0
        }

    for key in data["statistics"]:

        if key == "tiles_matched":

            data["statistics"][key] = {
                element: 0
                for element in data["statistics"][key]
            }

        else:

            data["statistics"][key] = 0

    empty_request = (
        MatchAnalysisRequest.model_validate(data)
    )

    mock = AsyncMock()

    monkeypatch.setattr(
        service,
        "_generate_evidence_selection",
        mock
    )

    response = asyncio.run(
        service.analyze_match(empty_request)
    )

    assert response.analysis_source == "fallback"

    assert response.metrics.total_tiles_matched == 0

    assert response.metrics.move_accuracy is None

    assert response.strengths == []

    assert response.areas_for_improvement == []

    assert "Insufficient gameplay" in response.summary

    mock.assert_not_awaited()


def test_priority_order_preserved(
    service,
    monkeypatch,
    selection_data
):

    selection_data["improvements"] = [
        "I_TIMEOUTS",
        "I_INVALID_SWAPS"
    ]

    selection_data["priority_recommendation"] = (
        "I_TIMEOUTS"
    )

    mock_selection(
        service,
        monkeypatch,
        selection_data
    )

    response = asyncio.run(
        service.analyze_match(request)
    )

    assert response.analysis_source == "llm"

    assert response.areas_for_improvement[0] == (
        "You experienced 2 turn timeouts."
    )

    assert response.recommendation == (
        "Monitor the turn timer and complete "
        "a valid action before time expires."
    )


@pytest.mark.parametrize(
    "raw_content",
    [
        "You dealt 150 damage.",
        "Your performance was excellent.",
        "Special attacks: 3 out of 4 attempts.",
        "   ",
        '{"summary_evidence": "E_UNKNOWN"}',
        '{"summary_evidence": null}',
    ]
)
def test_invalid_raw_model_output(
    service,
    monkeypatch,
    raw_content
):

    class MockClient:

        async def __aenter__(self):

            return self

        async def __aexit__(
            self,
            exc_type,
            exc_value,
            traceback
        ):

            return False

        async def post(self, url, json):

            return httpx.Response(
                status_code=200,
                json={
                    "message": {
                        "content": raw_content
                    }
                },
                request=httpx.Request(
                    "POST",
                    url
                )
            )

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: MockClient()
    )

    response = asyncio.run(
        service.analyze_match(request)
    )

    assert response.analysis_source == "fallback"

    assert response.metrics.total_tiles_matched == 84

    assert response.summary.strip()
