
import json

import pytest

from pydantic import ValidationError

from models.knowledge_selection_models import (
    KnowledgeSelection
)


# 1. Valid answered selections

@pytest.mark.parametrize(
    "facts",
    [
        ["HEALTH_RULES"],
        ["FIRE_EFFECT", "LIGHTNING_EFFECT"],
        [
            "HEALTH_RULES",
            "SHIELD_RULES",
            "MANA_RULES"
        ]
    ]
)
def test_valid_answered_selection(facts):

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=facts
    )

    assert selection.status == "answered"
    assert selection.selected_facts == facts


# 2. Valid refusal selections

@pytest.mark.parametrize(
    "status",
    [
        "unknown",
        "out_of_scope",
        "unfair"
    ]
)
def test_valid_refusal_selection(status):

    selection = KnowledgeSelection(
        status=status,
        selected_facts=[]
    )

    assert selection.status == status
    assert selection.selected_facts == []


# 3. Invalid status values

@pytest.mark.parametrize(
    "status",
    [
        "",
        "success",
        "error",
        "ANSWERED",
        "refused",
        None,
        1
    ]
)
def test_invalid_status(status):

    with pytest.raises(ValidationError):

        KnowledgeSelection(
            status=status,
            selected_facts=[]
        )


# 4. Invalid fact counts

def test_answered_requires_facts():

    with pytest.raises(ValidationError):

        KnowledgeSelection(
            status="answered",
            selected_facts=[]
        )


def test_maximum_three_facts():

    with pytest.raises(ValidationError):

        KnowledgeSelection(
            status="answered",
            selected_facts=[
                "HEALTH_RULES",
                "SHIELD_RULES",
                "MANA_RULES",
                "SPECIAL_ATTACK"
            ]
        )


@pytest.mark.parametrize(
    "status",
    [
        "unknown",
        "out_of_scope",
        "unfair"
    ]
)
def test_refusal_cannot_contain_facts(status):

    with pytest.raises(ValidationError):

        KnowledgeSelection(
            status=status,
            selected_facts=["HEALTH_RULES"]
        )


# 5. Duplicate facts

@pytest.mark.parametrize(
    "facts",
    [
        [
            "HEALTH_RULES",
            "HEALTH_RULES"
        ],
        [
            "FIRE_EFFECT",
            "LIGHTNING_EFFECT",
            "FIRE_EFFECT"
        ]
    ]
)
def test_duplicate_facts_rejected(facts):

    with pytest.raises(ValidationError):

        KnowledgeSelection(
            status="answered",
            selected_facts=facts
        )


# 6. Invalid fact IDs

@pytest.mark.parametrize(
    "fact_id",
    [
        "",
        " ",
        "   ",
        " HEALTH_RULES",
        "HEALTH_RULES ",
        "\n"
    ]
)
def test_empty_or_untrimmed_fact_ids(fact_id):

    with pytest.raises(ValidationError):

        KnowledgeSelection(
            status="answered",
            selected_facts=[fact_id]
        )


# 7. Strict field validation

@pytest.mark.parametrize(
    "facts",
    [
        "HEALTH_RULES",
        None,
        123,
        {"id": "HEALTH_RULES"},
        [123],
        [None],
        [{"id": "HEALTH_RULES"}],
        ("HEALTH_RULES",)
    ]
)
def test_invalid_fact_types(facts):

    with pytest.raises(ValidationError):

        KnowledgeSelection(
            status="answered",
            selected_facts=facts
        )


# 8. Unexpected fields

@pytest.mark.parametrize(
    "extra_field",
    [
        "answer",
        "explanation",
        "reasoning",
        "confidence",
        "custom_fact"
    ]
)
def test_extra_fields_rejected(extra_field):

    payload = {
        "status": "answered",
        "selected_facts": ["HEALTH_RULES"],
        extra_field: "Unexpected model content"
    }

    with pytest.raises(ValidationError):

        KnowledgeSelection.model_validate(payload)


# 9. Missing required fields

@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"status": "answered"},
        {"selected_facts": ["HEALTH_RULES"]}
    ]
)
def test_missing_required_fields(payload):

    with pytest.raises(ValidationError):

        KnowledgeSelection.model_validate(payload)


# 10. JSON validation

def test_valid_json_response():

    payload = json.dumps({
        "status": "answered",
        "selected_facts": [
            "SHIELD_RULES",
            "LIGHTNING_EFFECT"
        ]
    })

    selection = (
        KnowledgeSelection.model_validate_json(
            payload
        )
    )

    assert selection.status == "answered"

    assert selection.selected_facts == [
        "SHIELD_RULES",
        "LIGHTNING_EFFECT"
    ]


@pytest.mark.parametrize(
    "payload",
    [
        "",
        "not JSON",
        "{",
        "[]",
        "null",
        '{"status": "answered"}'
    ]
)
def test_invalid_json_response(payload):

    with pytest.raises(ValidationError):

        KnowledgeSelection.model_validate_json(
            payload
        )


def test_json_round_trip():

    original = KnowledgeSelection(
        status="answered",
        selected_facts=[
            "HEALTH_RULES",
            "SHIELD_RULES"
        ]
    )

    restored = (
        KnowledgeSelection.model_validate_json(
            original.model_dump_json()
        )
    )

    assert restored == original


# 11. Separation of concerns

def test_catalog_membership_is_validated_separately():

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=["UNKNOWN_FACT"]
    )

    assert selection.selected_facts == [
        "UNKNOWN_FACT"
    ]
