
from tests.evaluate_analysis import request

from services.analysis_service import analysis_service

from services.evidence_catalog_service import (
    evidence_catalog_service,
)

from services.selection_schema_service import (
    selection_schema_service,
)


def get_catalog():

    metrics = analysis_service.calculate_metrics(
        request
    )

    return evidence_catalog_service.build_catalog(
        request,
        metrics
    )


def test_summary_required():

    catalog = get_catalog()

    properties = (
        selection_schema_service
        .build_schema(catalog)["properties"]
    )

    summary = properties["summary_evidence"]

    assert summary["type"] == "string"

    assert set(summary["enum"]) == set(
        catalog["observations"]
    )


def test_strengths_restricted():

    catalog = get_catalog()

    del catalog["observations"]["E_DAMAGE"]

    properties = (
        selection_schema_service
        .build_schema(catalog)["properties"]
    )

    allowed = properties["strengths"]["items"]["enum"]

    assert "E_DAMAGE" not in allowed
    assert "E_ACCURACY" not in allowed
    assert "E_MAGIC" not in allowed
    assert "E_VALID_SWAPS" in allowed


def test_improvement_count():

    properties = (
        selection_schema_service
        .build_schema(get_catalog())["properties"]
    )

    improvements = properties["improvements"]

    assert improvements["minItems"] == 2
    assert improvements["maxItems"] == 2
    assert improvements["uniqueItems"] is True


def test_priority_restricted():

    properties = (
        selection_schema_service
        .build_schema(get_catalog())["properties"]
    )

    assert set(
        properties["priority_recommendation"]["enum"]
    ) == {
        "I_INVALID_SWAPS",
        "I_TIMEOUTS"
    }


def test_no_improvements():

    catalog = get_catalog()

    catalog["improvement_opportunities"] = {}

    properties = (
        selection_schema_service
        .build_schema(catalog)["properties"]
    )

    assert properties["improvements"]["maxItems"] == 0

    assert (
        properties["priority_recommendation"]["type"]
        == "null"
    )


def test_insufficient_evidence():

    catalog = {
        "result": "draw",
        "insufficient_evidence": True,
        "observations": {},
        "improvement_opportunities": {}
    }

    properties = (
        selection_schema_service
        .build_schema(catalog)["properties"]
    )

    assert properties["summary_evidence"]["type"] == "null"

    assert properties["strengths"]["maxItems"] == 0

    assert properties["improvements"]["maxItems"] == 0

    assert (
        properties["priority_recommendation"]["type"]
        == "null"
    )


def test_schema_independence():

    catalog = get_catalog()

    first = selection_schema_service.build_schema(
        catalog
    )

    catalog["observations"] = {}

    second = selection_schema_service.build_schema(
        catalog
    )

    assert (
        first["properties"]["summary_evidence"]["type"]
        == "string"
    )

    assert (
        second["properties"]["summary_evidence"]["type"]
        == "null"
    )
