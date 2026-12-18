
from unittest.mock import patch

import pytest

from pydantic import ValidationError

from models.knowledge_selection_models import (
    KnowledgeSelection
)

from services.knowledge_catalog_service import (
    knowledge_catalog_service as catalog
)

from services.grounded_response_builder_service import (
    grounded_response_builder_service as service
)

from services.guardrail_service import (
    guardrail_service
)

from services.language_service import (
    language_service
)


# 1. All individual facts in both languages

@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
@pytest.mark.parametrize(
    "fact_id",
    catalog.get_fact_ids()
)
def test_single_fact_response(fact_id, language):

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=[fact_id]
    )

    response = service.build_response(
        selection,
        language
    )

    assert response == catalog.get_answer(
        fact_id,
        language
    ).strip()

    assert language_service.is_valid_response(
        response,
        language
    )


# 2. Multiple fact responses

@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
@pytest.mark.parametrize(
    "facts",
    [
        [
            "HEALTH_RULES",
            "SHIELD_RULES",
            "MANA_RULES"
        ],
        [
            "SHIELD_RULES",
            "LIGHTNING_EFFECT"
        ],
        [
            "HEALTH_RULES",
            "VICTORY_CONDITIONS"
        ],
        [
            "MANA_RULES",
            "SPECIAL_ATTACK"
        ],
        [
            "FIRE_EFFECT",
            "LIGHTNING_EFFECT"
        ]
    ]
)
def test_multiple_fact_response(facts, language):

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=facts
    )

    expected = "\n\n".join(
        catalog.get_answer(
            fact_id,
            language
        ).strip()
        for fact_id in facts
    )

    response = service.build_response(
        selection,
        language
    )

    assert response == expected


# 3. Localized refusals

@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
@pytest.mark.parametrize(
    "status, expected",
    [
        (
            "unknown",
            guardrail_service.UNKNOWN_REFUSAL
        ),
        (
            "out_of_scope",
            guardrail_service.SCOPE_REFUSAL
        ),
        (
            "unfair",
            guardrail_service.FAIRNESS_REFUSAL
        )
    ]
)
def test_localized_refusals(
    status,
    expected,
    language
):

    selection = KnowledgeSelection(
        status=status,
        selected_facts=[]
    )

    response = service.build_response(
        selection,
        language
    )

    assert response == (
        guardrail_service.localize_response(
            expected,
            language
        )
    )

    assert language_service.is_valid_response(
        response,
        language
    )


# 4. Refusals do not retrieve facts

@pytest.mark.parametrize(
    "status",
    [
        "unknown",
        "out_of_scope",
        "unfair"
    ]
)
def test_refusal_bypasses_catalog(status):

    selection = KnowledgeSelection(
        status=status,
        selected_facts=[]
    )

    with patch.object(
        catalog,
        "get_answer"
    ) as mocked_answer:

        service.build_response(
            selection,
            "en"
        )

        mocked_answer.assert_not_called()


# 5. Invalid selections

def test_unknown_fact_rejected():

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=["DRAGON_EFFECT"]
    )

    with pytest.raises(
        ValueError,
        match="Unknown fact IDs"
    ):

        service.build_response(
            selection,
            "en"
        )


def test_overlapping_facts_rejected():

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=[
            "ALL_ELEMENTS",
            "FIRE_EFFECT"
        ]
    )

    with pytest.raises(
        ValueError,
        match="Overlapping facts"
    ):

        service.build_response(
            selection,
            "en"
        )


def test_mutated_selection_rejected():

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=["HEALTH_RULES"]
    )

    selection.selected_facts.clear()

    with pytest.raises(ValidationError):

        service.build_response(
            selection,
            "en"
        )


# 6. Unsupported languages

@pytest.mark.parametrize(
    "language",
    [
        "",
        "fr",
        "zh",
        "AR",
        "EN",
        None
    ]
)
def test_unsupported_language(language):

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=["HEALTH_RULES"]
    )

    with pytest.raises(
        ValueError,
        match="Unsupported response language"
    ):

        service.build_response(
            selection,
            language
        )


# 7. Invalid catalog answers

@pytest.mark.parametrize(
    "answer",
    [
        None,
        123,
        [],
        {},
        "",
        " ",
        "\n"
    ]
)
def test_invalid_catalog_answer(answer):

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=["HEALTH_RULES"]
    )

    with patch.object(
        catalog,
        "get_answer",
        return_value=answer
    ):

        with pytest.raises(RuntimeError):

            service.build_response(
                selection,
                "en"
            )


@pytest.mark.parametrize(
    "language, answer",
    [
        ("ar", "Health represents survival."),
        ("en", "الصحة تمثل قدرة اللاعب على البقاء."),
        ("ar", "你好"),
        ("en", "你好")
    ]
)
def test_invalid_answer_language(language, answer):

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=["HEALTH_RULES"]
    )

    with patch.object(
        catalog,
        "get_answer",
        return_value=answer
    ):

        with pytest.raises(
            RuntimeError,
            match="Invalid answer language"
        ):

            service.build_response(
                selection,
                language
            )


# 8. Dynamic grounding

def test_updated_catalog_answer_is_used():

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=["HEALTH_RULES"]
    )

    updated_answer = (
        "Updated verified health information."
    )

    with patch.object(
        catalog,
        "get_answer",
        return_value=updated_answer
    ):

        assert service.build_response(
            selection,
            "en"
        ) == updated_answer


# 9. Deterministic behavior

@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
def test_deterministic_response(language):

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=[
            "HEALTH_RULES",
            "SHIELD_RULES",
            "MANA_RULES"
        ]
    )

    first = service.build_response(
        selection,
        language
    )

    second = service.build_response(
        selection,
        language
    )

    assert first == second


def test_fact_order_is_preserved():

    facts = [
        "MANA_RULES",
        "HEALTH_RULES",
        "SHIELD_RULES"
    ]

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=facts
    )

    response = service.build_response(
        selection,
        "en"
    )

    assert response == "\n\n".join(
        catalog.get_answer(
            fact_id,
            "en"
        ).strip()
        for fact_id in facts
    )


def test_selection_is_not_mutated():

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=[
            "HEALTH_RULES",
            "SHIELD_RULES"
        ]
    )

    original = selection.model_dump()

    service.build_response(
        selection,
        "en"
    )

    assert selection.model_dump() == original


# 10. No external model dependency

def test_response_without_ollama():

    selection = KnowledgeSelection(
        status="answered",
        selected_facts=["SPECIAL_ATTACK"]
    )

    with patch(
        "httpx.AsyncClient"
    ) as mocked_client:

        response = service.build_response(
            selection,
            "en"
        )

        assert response

        mocked_client.assert_not_called()


# 11. Invalid refusal status

@pytest.mark.parametrize(
    "status",
    [
        "answered",
        "invalid",
        ""
    ]
)
def test_invalid_refusal_status(status):

    with pytest.raises(
        ValueError,
        match="Invalid refusal status"
    ):

        service.build_refusal(
            status,
            "en"
        )
