
import pytest

from models.analysis_models import EvidenceSelection

from tests.evaluate_analysis import request

from services.analysis_service import analysis_service

from services.evidence_catalog_service import (
    evidence_catalog_service,
)

from services.feedback_builder_service import (
    feedback_builder_service,
)


@pytest.fixture
def catalog():

    metrics = analysis_service.calculate_metrics(
        request
    )

    return evidence_catalog_service.build_catalog(
        request,
        metrics
    )


@pytest.fixture
def selection_data():

    return {
        "summary_evidence": "E_TILES",
        "strengths": [
            "E_DAMAGE",
            "E_SPECIAL_ATTACKS",
            "E_VALID_SWAPS"
        ],
        "improvements": [
            "I_INVALID_SWAPS",
            "I_TIMEOUTS"
        ],
        "priority_recommendation": "I_INVALID_SWAPS"
    }


def build(data, catalog):

    selection = EvidenceSelection.model_validate(
        data
    )

    return feedback_builder_service.build_feedback(
        selection,
        catalog
    )


@pytest.mark.parametrize(
    "result, expected",
    [
        ("win", "You won the match."),
        ("loss", "You lost the match."),
        ("draw", "The match ended in a draw.")
    ]
)
def test_match_summary(
    selection_data,
    catalog,
    result,
    expected
):

    catalog["result"] = result

    feedback = build(selection_data, catalog)

    assert feedback.summary == (
        f"{expected} You matched 84 tiles."
    )


def test_strengths_order(selection_data, catalog):

    feedback = build(selection_data, catalog)

    assert feedback.strengths == [
        "You dealt 126 damage.",
        "You used 3 special attacks.",
        "You completed 19 valid swaps out of "
        "23 swap attempts."
    ]


def test_improvements(selection_data, catalog):

    feedback = build(selection_data, catalog)

    assert feedback.areas_for_improvement == [
        "You made 4 invalid swaps.",
        "You experienced 2 turn timeouts."
    ]


def test_priority_recommendation(
    selection_data,
    catalog
):

    feedback = build(selection_data, catalog)

    assert feedback.recommendation == (
        catalog["improvement_opportunities"]
        ["I_INVALID_SWAPS"]["advice"]
    )


def test_reordered_priority(selection_data, catalog):

    selection_data["improvements"] = [
        "I_TIMEOUTS",
        "I_INVALID_SWAPS"
    ]

    selection_data["priority_recommendation"] = (
        "I_TIMEOUTS"
    )

    feedback = build(selection_data, catalog)

    assert feedback.areas_for_improvement[0] == (
        "You experienced 2 turn timeouts."
    )

    assert feedback.recommendation == (
        catalog["improvement_opportunities"]
        ["I_TIMEOUTS"]["advice"]
    )


def test_no_improvements(selection_data, catalog):

    catalog["improvement_opportunities"] = {}

    selection_data["improvements"] = []

    selection_data["priority_recommendation"] = None

    feedback = build(selection_data, catalog)

    assert feedback.areas_for_improvement == []

    assert feedback.recommendation == (
        "Review your match statistics and "
        "continue practicing offensive "
        "and defensive actions."
    )


def test_no_observations(selection_data, catalog):

    catalog["observations"] = {}

    selection_data["summary_evidence"] = None

    selection_data["strengths"] = []

    feedback = build(selection_data, catalog)

    assert feedback.summary == "You won the match."

    assert feedback.strengths == []


def test_insufficient_evidence():

    catalog = {
        "result": "draw",
        "insufficient_evidence": True,
        "observations": {},
        "improvement_opportunities": {}
    }

    data = {
        "summary_evidence": None,
        "strengths": [],
        "improvements": [],
        "priority_recommendation": None
    }

    feedback = build(data, catalog)

    assert "Insufficient gameplay" in feedback.summary

    assert feedback.strengths == []

    assert feedback.areas_for_improvement == []

    assert feedback.recommendation == (
        "Complete a match to receive "
        "more detailed performance feedback."
    )


def test_invalid_selection_rejected(
    selection_data,
    catalog
):

    del catalog["observations"]["E_TILES"]

    with pytest.raises(
        ValueError,
        match="Invalid evidence selection"
    ):

        build(selection_data, catalog)


def test_duplicate_strengths_rejected(
    selection_data,
    catalog
):

    selection_data["strengths"] = [
        "E_DAMAGE",
        "E_DAMAGE"
    ]

    with pytest.raises(
        ValueError,
        match="Duplicate strength IDs"
    ):

        build(selection_data, catalog)


def test_deterministic_output(selection_data, catalog):

    first = build(selection_data, catalog)

    second = build(selection_data, catalog)

    assert first.model_dump() == second.model_dump()


def test_feedback_grounded_in_catalog(
    selection_data,
    catalog
):

    feedback = build(selection_data, catalog)

    assert all(
        strength in catalog["observations"].values()
        for strength in feedback.strengths
    )

    assert all(
        improvement in [
            item["evidence"]
            for item in catalog[
                "improvement_opportunities"
            ].values()
        ]
        for improvement in feedback.areas_for_improvement
    )

    assert feedback.recommendation in [
        item["advice"]
        for item in catalog[
            "improvement_opportunities"
        ].values()
    ]
