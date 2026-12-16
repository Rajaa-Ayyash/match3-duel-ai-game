
import json

from unittest.mock import patch

import pytest

from pydantic import ValidationError

from models.knowledge_selection_models import (
    KnowledgeSelection
)

from services.knowledge_catalog_service import (
    knowledge_catalog_service as catalog
)

from services.knowledge_selection_validation_service import (
    knowledge_selection_validation_service as service
)


# 1. Valid individual facts

@pytest.mark.parametrize(
    "fact_id",
    catalog.get_fact_ids()
)
def test_valid_individual_fact(fact_id):

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=[fact_id]
    )

    result = service.validate(selection)

    assert result == selection


# 2. Valid multiple facts

@pytest.mark.parametrize(
    "facts",
    [
        ["HEALTH_RULES", "SHIELD_RULES"],
        ["FIRE_EFFECT", "LIGHTNING_EFFECT"],
        [
            "HEALTH_RULES",
            "SHIELD_RULES",
            "MANA_RULES"
        ],
        ["SHIELD_RULES", "LIGHTNING_EFFECT"],
        ["HEALTH_RULES", "VICTORY_CONDITIONS"],
        ["MANA_RULES", "SPECIAL_ATTACK"]
    ]
)
def test_valid_multiple_facts(facts):

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=facts
    )

    result = service.validate(selection)

    assert result.selected_facts == facts


# 3. Valid refusal statuses

@pytest.mark.parametrize(
    "status",
    [
        "unknown",
        "out_of_scope",
        "unfair"
    ]
)
def test_valid_refusal(status):

    selection = KnowledgeSelection(
        status=status,
        selected_facts=[]
    )

    assert service.validate(selection) == selection


# 4. Unknown fact IDs

@pytest.mark.parametrize(
    "facts",
    [
        ["UNKNOWN_FACT"],
        ["DRAGON_EFFECT"],
        ["health_rules"],
        ["HEALTH_RULES", "INVALID_FACT"],
        ["SHIELD_RULES", "NONEXISTENT_FACT"]
    ]
)
def test_unknown_fact_ids_rejected(facts):

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=facts
    )

    with pytest.raises(
        ValueError,
        match="Unknown fact IDs"
    ):

        service.validate(selection)


# 5. Overlapping facts

@pytest.mark.parametrize(
    "facts",
    [
        ["ALL_ELEMENTS", "FIRE_EFFECT"],
        ["ALL_ELEMENTS", "WATER_EFFECT"],
        ["ALL_ELEMENTS", "NATURE_EFFECT"],
        ["ALL_ELEMENTS", "LIGHTNING_EFFECT"],
        ["ALL_ELEMENTS", "MAGIC_EFFECT"],
        ["ALL_ELEMENTS", "DAMAGE_COMPARISON"],
        ["DAMAGE_COMPARISON", "FIRE_EFFECT"],
        ["DAMAGE_COMPARISON", "LIGHTNING_EFFECT"],
        ["MATCHING_RULES", "DIAGONAL_RULES"],
        ["FIRE_EFFECT", "ALL_ELEMENTS"],
        [
            "ALL_ELEMENTS",
            "FIRE_EFFECT",
            "WATER_EFFECT"
        ]
    ]
)
def test_overlapping_facts_rejected(facts):

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=facts
    )

    with pytest.raises(
        ValueError,
        match="Overlapping facts"
    ):

        service.validate(selection)


# 6. Dynamic catalog validation

def test_new_catalog_fact_accepted():

    with patch.object(
        catalog,
        "get_fact_ids",
        return_value=[
            "HEALTH_RULES",
            "NEW_FACT"
        ]
    ):

        selection = KnowledgeSelection(
            status="answered",
            selected_facts=["NEW_FACT"]
        )

        assert service.validate(selection) == selection


def test_removed_catalog_fact_rejected():

    with patch.object(
        catalog,
        "get_fact_ids",
        return_value=["HEALTH_RULES"]
    ):

        selection = KnowledgeSelection(
            status="answered",
            selected_facts=["SHIELD_RULES"]
        )

        with pytest.raises(
            ValueError,
            match="Unknown fact IDs"
        ):

            service.validate(selection)


def test_empty_catalog_rejected():

    with patch.object(
        catalog,
        "get_fact_ids",
        return_value=[]
    ):

        selection = KnowledgeSelection(
            status="answered",
            selected_facts=["HEALTH_RULES"]
        )

        with pytest.raises(
            RuntimeError,
            match="Knowledge catalog is empty"
        ):

            service.validate(selection)


# 7. Independent structural revalidation

def test_mutated_selection_rejected():

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=["HEALTH_RULES"]
    )

    selection.selected_facts.clear()

    with pytest.raises(ValidationError):

        service.validate(selection)


def test_mutated_duplicate_facts_rejected():

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=["HEALTH_RULES"]
    )

    selection.selected_facts.append(
        "HEALTH_RULES"
    )

    with pytest.raises(ValidationError):

        service.validate(selection)


def test_mutated_refusal_rejected():

    selection = KnowledgeSelection(
        status="unknown",
        selected_facts=[]
    )

    selection.selected_facts.append(
        "HEALTH_RULES"
    )

    with pytest.raises(ValidationError):

        service.validate(selection)


def test_validation_returns_independent_instance():

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=["HEALTH_RULES"]
    )

    result = service.validate(selection)

    assert result == selection

    assert result is not selection

    result.selected_facts.append(
        "SHIELD_RULES"
    )

    assert selection.selected_facts == [
        "HEALTH_RULES"
    ]


# 8. Invalid input types

@pytest.mark.parametrize(
    "selection",
    [
        None,
        {},
        [],
        "invalid",
        123
    ]
)
def test_invalid_selection_type(selection):

    with pytest.raises(
        TypeError,
        match="Expected a KnowledgeSelection"
    ):

        service.validate(selection)


# 9. Valid JSON selections

@pytest.mark.parametrize(
    "payload",
    [
        {
            "status": "answered",
            "selected_facts": ["HEALTH_RULES"]
        },
        {
            "status": "answered",
            "selected_facts": [
                "SHIELD_RULES",
                "LIGHTNING_EFFECT"
            ]
        },
        {
            "status": "unknown",
            "selected_facts": []
        },
        {
            "status": "out_of_scope",
            "selected_facts": []
        },
        {
            "status": "unfair",
            "selected_facts": []
        }
    ]
)
def test_valid_json_selection(payload):

    result = service.validate_json(
        json.dumps(payload)
    )

    assert result.model_dump() == payload


# 10. Invalid JSON selections

@pytest.mark.parametrize(
    "raw_response, expected_error, expected_message",
    [
        (
            "",
            ValueError,
            "Raw response must not be empty"
        ),
        (
            "not JSON",
            json.JSONDecodeError,
            "Expecting value"
        ),
        (
            "{}",
            ValidationError,
            None
        ),
        (
            '{"status": "answered", "selected_facts": []}',
            ValidationError,
            None
        ),
        (
            '{"status": "unknown", "selected_facts": ["HEALTH_RULES"]}',
            ValidationError,
            None
        ),
        (
            '{"status": "answered", "selected_facts": ["HEALTH_RULES"], "answer": "Injected text"}',
            ValidationError,
            None
        )
    ]
)
def test_invalid_json_selection(
    raw_response,
    expected_error,
    expected_message
):

    with pytest.raises(
        expected_error,
        match=expected_message
    ):

        service.validate_json(raw_response)


# 11. Unknown JSON fact IDs

def test_json_unknown_fact_rejected():

    raw_response = json.dumps({
        "status": "answered",
        "selected_facts": ["DRAGON_EFFECT"]
    })

    with pytest.raises(
        ValueError,
        match="Unknown fact IDs"
    ):

        service.validate_json(raw_response)


# 12. Overlapping JSON facts

def test_json_overlapping_facts_rejected():

    raw_response = json.dumps({
        "status": "answered",
        "selected_facts": [
            "ALL_ELEMENTS",
            "FIRE_EFFECT"
        ]
    })

    with pytest.raises(
        ValueError,
        match="Overlapping facts"
    ):

        service.validate_json(raw_response)
