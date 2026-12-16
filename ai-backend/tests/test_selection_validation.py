
import pytest

from models.analysis_models import EvidenceSelection

from tests.evaluate_analysis import request

from services.analysis_service import analysis_service

from services.evidence_catalog_service import (
    evidence_catalog_service,
)

from services.selection_validation_service import (
    selection_validation_service,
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
            "E_VALID_SWAPS",
            "E_DAMAGE",
            "E_SPECIAL_ATTACKS"
        ],
        "improvements": [
            "I_INVALID_SWAPS",
            "I_TIMEOUTS"
        ],
        "priority_recommendation": "I_INVALID_SWAPS"
    }


def validate(data, catalog):

    selection = EvidenceSelection.model_validate(
        data
    )

    return selection_validation_service.validate_selection(
        selection,
        catalog
    )


def test_valid_selection(selection_data, catalog):

    assert validate(selection_data, catalog) == []


def test_unavailable_summary(selection_data, catalog):

    del catalog["observations"]["E_TILES"]

    assert "Summary evidence is unavailable." in (
        validate(selection_data, catalog)
    )


def test_missing_summary(selection_data, catalog):

    selection_data["summary_evidence"] = None

    assert "Summary evidence is required." in (
        validate(selection_data, catalog)
    )


def test_unavailable_strength(selection_data, catalog):

    del catalog["observations"]["E_SPECIAL_ATTACKS"]

    assert (
        "Unavailable or ineligible strength: "
        "E_SPECIAL_ATTACKS"
    ) in validate(selection_data, catalog)


def test_duplicate_strengths(selection_data, catalog):

    selection_data["strengths"] = [
        "E_DAMAGE",
        "E_DAMAGE"
    ]

    assert "Duplicate strength IDs." in (
        validate(selection_data, catalog)
    )


def test_duplicate_improvements(selection_data, catalog):

    selection_data["improvements"] = [
        "I_INVALID_SWAPS",
        "I_INVALID_SWAPS"
    ]

    assert "Duplicate improvement IDs." in (
        validate(selection_data, catalog)
    )


def test_unavailable_improvement(selection_data, catalog):

    del catalog["improvement_opportunities"]["I_TIMEOUTS"]

    assert "Unavailable improvement: I_TIMEOUTS" in (
        validate(selection_data, catalog)
    )


def test_missing_improvement(selection_data, catalog):

    selection_data["improvements"] = [
        "I_INVALID_SWAPS"
    ]

    assert (
        "Missing improvement opportunities: I_TIMEOUTS"
    ) in validate(selection_data, catalog)


def test_missing_priority(selection_data, catalog):

    selection_data["priority_recommendation"] = None

    assert "Priority recommendation is required." in (
        validate(selection_data, catalog)
    )


def test_unavailable_priority(selection_data, catalog):

    del catalog["improvement_opportunities"]["I_TIMEOUTS"]

    selection_data["improvements"] = [
        "I_INVALID_SWAPS"
    ]

    selection_data["priority_recommendation"] = (
        "I_TIMEOUTS"
    )

    assert "Priority recommendation is unavailable." in (
        validate(selection_data, catalog)
    )


def test_inconsistent_priority(selection_data, catalog):

    selection_data["priority_recommendation"] = (
        "I_TIMEOUTS"
    )

    assert (
        "Priority recommendation must match "
        "the first selected improvement."
    ) in validate(selection_data, catalog)


def test_priority_without_improvements(
    selection_data,
    catalog
):

    selection_data["improvements"] = []

    assert (
        "Priority requires a selected improvement."
    ) in validate(selection_data, catalog)


def test_no_improvements_valid(selection_data, catalog):

    catalog["improvement_opportunities"] = {}

    selection_data["improvements"] = []

    selection_data["priority_recommendation"] = None

    assert validate(selection_data, catalog) == []


def test_no_improvements_with_priority(
    selection_data,
    catalog
):

    catalog["improvement_opportunities"] = {}

    selection_data["improvements"] = []

    assert (
        "Recommendation must be null when "
        "no improvements are available."
    ) in validate(selection_data, catalog)


def test_insufficient_evidence_valid():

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

    assert validate(data, catalog) == []


def test_insufficient_evidence_invalid(selection_data):

    catalog = {
        "result": "draw",
        "insufficient_evidence": True,
        "observations": {},
        "improvement_opportunities": {}
    }

    assert (
        "Selection must be empty when "
        "evidence is insufficient."
    ) in validate(selection_data, catalog)


def test_no_observations_valid(selection_data, catalog):

    catalog["observations"] = {}

    selection_data["summary_evidence"] = None

    selection_data["strengths"] = []

    assert validate(selection_data, catalog) == []


def test_no_observations_invalid(selection_data, catalog):

    catalog["observations"] = {}

    selection_data["strengths"] = []

    assert "No summary evidence is available." in (
        validate(selection_data, catalog)
    )


def test_reordered_improvements(selection_data, catalog):

    selection_data["improvements"] = [
        "I_TIMEOUTS",
        "I_INVALID_SWAPS"
    ]

    selection_data["priority_recommendation"] = (
        "I_TIMEOUTS"
    )

    assert validate(selection_data, catalog) == []
