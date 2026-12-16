
import json

from unittest.mock import patch

import pytest

from services.knowledge_selection_schema_service import (
    knowledge_selection_schema_service as schema_service
)

from services.knowledge_catalog_service import (
    knowledge_catalog_service as catalog
)


# 1. Schema structure

def test_schema_is_object():

    schema = schema_service.build_schema()

    assert schema["type"] == "object"


def test_additional_properties_forbidden():

    schema = schema_service.build_schema()

    assert schema["additionalProperties"] is False


def test_required_fields():

    schema = schema_service.build_schema()

    assert set(schema["required"]) == {
        "status",
        "selected_facts"
    }


def test_only_expected_properties():

    schema = schema_service.build_schema()

    assert set(schema["properties"]) == {
        "status",
        "selected_facts"
    }


# 2. Status constraints

def test_status_type():

    schema = schema_service.build_schema()

    status = schema["properties"]["status"]

    assert status["type"] == "string"


def test_allowed_statuses():

    schema = schema_service.build_schema()

    status = schema["properties"]["status"]

    assert set(status["enum"]) == {
        "answered",
        "unknown",
        "out_of_scope",
        "unfair"
    }


# 3. Selected facts constraints

def test_selected_facts_type():

    schema = schema_service.build_schema()

    facts = schema["properties"]["selected_facts"]

    assert facts["type"] == "array"


def test_fact_item_type():

    schema = schema_service.build_schema()

    facts = schema["properties"]["selected_facts"]

    assert facts["items"]["type"] == "string"


def test_maximum_three_facts():

    schema = schema_service.build_schema()

    facts = schema["properties"]["selected_facts"]

    assert facts["maxItems"] == 3


def test_empty_selection_allowed():

    schema = schema_service.build_schema()

    facts = schema["properties"]["selected_facts"]

    assert facts["minItems"] == 0


def test_unique_facts_required():

    schema = schema_service.build_schema()

    facts = schema["properties"]["selected_facts"]

    assert facts["uniqueItems"] is True


# 4. Catalog consistency

def test_schema_contains_all_fact_ids():

    schema = schema_service.build_schema()

    allowed_ids = (
        schema["properties"]
        ["selected_facts"]
        ["items"]
        ["enum"]
    )

    assert allowed_ids == catalog.get_fact_ids()


def test_schema_contains_21_facts():

    schema = schema_service.build_schema()

    allowed_ids = (
        schema["properties"]
        ["selected_facts"]
        ["items"]
        ["enum"]
    )

    assert len(allowed_ids) == 21


def test_unknown_fact_not_allowed():

    schema = schema_service.build_schema()

    allowed_ids = (
        schema["properties"]
        ["selected_facts"]
        ["items"]
        ["enum"]
    )

    assert "UNKNOWN_FACT" not in allowed_ids

    assert "DRAGON_EFFECT" not in allowed_ids


# 5. Dynamic schema generation

def test_schema_updates_with_catalog():

    mocked_ids = [
        "HEALTH_RULES",
        "SHIELD_RULES",
        "NEW_FACT"
    ]

    with patch.object(
        catalog,
        "get_fact_ids",
        return_value=mocked_ids
    ):

        schema = schema_service.build_schema()

        allowed_ids = (
            schema["properties"]
            ["selected_facts"]
            ["items"]
            ["enum"]
        )

        assert allowed_ids == mocked_ids

        assert "NEW_FACT" in allowed_ids


def test_removed_fact_is_not_available():

    with patch.object(
        catalog,
        "get_fact_ids",
        return_value=["HEALTH_RULES"]
    ):

        schema = schema_service.build_schema()

        allowed_ids = (
            schema["properties"]
            ["selected_facts"]
            ["items"]
            ["enum"]
        )

        assert allowed_ids == ["HEALTH_RULES"]

        assert "SHIELD_RULES" not in allowed_ids


# 6. Invalid catalog handling

def test_empty_catalog_rejected():

    with patch.object(
        catalog,
        "get_fact_ids",
        return_value=[]
    ):

        with pytest.raises(
            RuntimeError,
            match="Knowledge catalog is empty"
        ):

            schema_service.build_schema()


def test_duplicate_catalog_ids_rejected():

    with patch.object(
        catalog,
        "get_fact_ids",
        return_value=[
            "HEALTH_RULES",
            "HEALTH_RULES"
        ]
    ):

        with pytest.raises(
            RuntimeError,
            match="duplicate fact IDs"
        ):

            schema_service.build_schema()


@pytest.mark.parametrize(
    "invalid_id",
    [
        "",
        " ",
        " HEALTH_RULES",
        "HEALTH_RULES ",
        None,
        123
    ]
)
def test_invalid_catalog_ids_rejected(invalid_id):

    with patch.object(
        catalog,
        "get_fact_ids",
        return_value=[
            "HEALTH_RULES",
            invalid_id
        ]
    ):

        with pytest.raises(
            RuntimeError,
            match="invalid fact IDs"
        ):

            schema_service.build_schema()


# 7. Serialization and isolation

def test_schema_is_json_serializable():

    schema = schema_service.build_schema()

    restored = json.loads(
        json.dumps(schema)
    )

    assert restored == schema


def test_schema_mutation_does_not_persist():

    first = schema_service.build_schema()

    first["properties"]["selected_facts"][
        "items"
    ]["enum"].append("INVALID_FACT")

    second = schema_service.build_schema()

    allowed_ids = (
        second["properties"]
        ["selected_facts"]
        ["items"]
        ["enum"]
    )

    assert "INVALID_FACT" not in allowed_ids


def test_multiple_schema_builds_are_consistent():

    first = schema_service.build_schema()

    second = schema_service.build_schema()

    assert first == second
