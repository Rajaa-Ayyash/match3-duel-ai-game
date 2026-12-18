
import json

from copy import deepcopy
from unittest.mock import patch

import pytest

from services.knowledge_catalog_service import (
    knowledge_catalog_service as catalog
)

from services.knowledge_answer_service import (
    knowledge_answer_service as answers
)

from services.knowledge_service import knowledge_service
from services.language_service import language_service


EXPECTED_FACT_IDS = [
    "GAME_OVERVIEW",
    "BOARD_STRUCTURE",
    "MATCHING_RULES",
    "DIAGONAL_RULES",
    "BOARD_RESOLUTION",
    "TURN_RULES",
    "TIMEOUT_RULES",
    "INVALID_SWAP",
    "VICTORY_CONDITIONS",
    "SCORING_RULES",
    "HEALTH_RULES",
    "SHIELD_RULES",
    "MANA_RULES",
    "FIRE_EFFECT",
    "WATER_EFFECT",
    "NATURE_EFFECT",
    "LIGHTNING_EFFECT",
    "MAGIC_EFFECT",
    "SPECIAL_ATTACK",
    "DAMAGE_COMPARISON",
    "ALL_ELEMENTS"
]


EXPECTED_CATEGORIES = {
    "game",
    "matching",
    "turns",
    "victory",
    "resources",
    "elements",
    "combat",
    "general"
}


# 1. Catalog structure

def test_catalog_size():

    assert len(catalog.build_catalog()) == 21


def test_expected_fact_ids():

    assert catalog.get_fact_ids() == EXPECTED_FACT_IDS


def test_fact_ids_are_unique():

    ids = catalog.get_fact_ids()

    assert len(ids) == len(set(ids))


def test_catalog_categories():

    categories = {
        fact["category"]
        for fact in catalog.build_catalog().values()
    }

    assert categories == EXPECTED_CATEGORIES


@pytest.mark.parametrize(
    "fact_id",
    EXPECTED_FACT_IDS
)
def test_fact_structure(fact_id):

    fact = catalog.get_fact(fact_id)

    assert set(fact.keys()) == {
        "id",
        "category",
        "answers"
    }

    assert fact["id"] == fact_id

    assert fact["category"] in EXPECTED_CATEGORIES

    assert set(fact["answers"].keys()) == {
        "ar",
        "en"
    }


# 2. Multilingual knowledge validation

@pytest.mark.parametrize(
    "fact_id",
    EXPECTED_FACT_IDS
)
@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
def test_bilingual_fact_answers(
    fact_id,
    language
):

    answer = catalog.get_answer(
        fact_id,
        language
    )

    assert isinstance(answer, str)

    assert answer.strip()

    assert language_service.is_valid_response(
        answer,
        language
    )

    assert answer != answers.get_unknown_answer(
        language
    )


# 3. Knowledge Answer Service consistency

@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
def test_special_attack_consistency(language):

    assert catalog.get_answer(
        "SPECIAL_ATTACK",
        language
    ) == answers.get_special_attack(language)


@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
def test_victory_consistency(language):

    assert catalog.get_answer(
        "VICTORY_CONDITIONS",
        language
    ) == answers.get_victory_conditions(language)


@pytest.mark.parametrize(
    "fact_id, resource",
    [
        ("HEALTH_RULES", "health"),
        ("SHIELD_RULES", "shield"),
        ("MANA_RULES", "mana")
    ]
)
@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
def test_resource_consistency(
    fact_id,
    resource,
    language
):

    assert catalog.get_answer(
        fact_id,
        language
    ) == answers.get_resource(
        resource,
        language
    )


@pytest.mark.parametrize(
    "fact_id, element",
    [
        ("FIRE_EFFECT", "fire"),
        ("WATER_EFFECT", "water"),
        ("NATURE_EFFECT", "nature"),
        ("LIGHTNING_EFFECT", "lightning"),
        ("MAGIC_EFFECT", "magic")
    ]
)
@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
def test_element_consistency(
    fact_id,
    element,
    language
):

    assert catalog.get_answer(
        fact_id,
        language
    ) == answers.get_element_effect(
        element,
        language
    )


# 4. Selection catalog

def test_selection_catalog_size():

    assert len(
        catalog.get_selection_catalog()
    ) == 21



def test_selection_catalog_structure():

    for fact in catalog.get_selection_catalog():

        assert set(fact.keys()) == {
            "id",
            "category",
            "description",
            "semantic_description",
            "keywords"
        }

        assert fact["id"] in EXPECTED_FACT_IDS

        assert fact["category"] in EXPECTED_CATEGORIES

        assert isinstance(fact["description"], str)
        assert fact["description"].strip()

        assert isinstance(
            fact["semantic_description"], str
        )

        assert fact["semantic_description"].strip()

        assert isinstance(fact["keywords"], dict)

        assert set(fact["keywords"]) == {
            "en",
            "ar"
        }

        for language in ["en", "ar"]:

            keywords = fact["keywords"][language]

            assert isinstance(keywords, list)

            assert len(keywords) >= 2

            assert all(
                isinstance(keyword, str)
                and keyword.strip()
                for keyword in keywords
            )


def test_selection_catalog_order():

    ids = [
        fact["id"]
        for fact in catalog.get_selection_catalog()
    ]

    assert ids == EXPECTED_FACT_IDS


def test_selection_catalog_uses_english():

    for fact in catalog.get_selection_catalog():

        assert fact["description"] == (
            catalog.get_answer(
                fact["id"],
                "en"
            )
        )


def test_selection_catalog_is_json_serializable():

    original = catalog.get_selection_catalog()

    serialized = json.dumps(
        original,
        ensure_ascii=False
    )

    restored = json.loads(serialized)

    assert restored == original


# 5. Invalid input handling

@pytest.mark.parametrize(
    "fact_id",
    [
        "",
        "UNKNOWN_FACT",
        "DRAGON_EFFECT",
        "game_overview"
    ]
)
def test_invalid_fact_id(fact_id):

    with pytest.raises(
        ValueError,
        match="Unknown fact ID"
    ):

        catalog.get_fact(fact_id)


@pytest.mark.parametrize(
    "language",
    ["", "fr", "zh", "AR", "EN"]
)
def test_invalid_language(language):

    with pytest.raises(
        ValueError,
        match="Unsupported language"
    ):

        catalog.get_answer(
            "GAME_OVERVIEW",
            language
        )


def test_empty_fact_is_rejected():

    with patch.object(
        answers,
        "get_overview",
        return_value=""
    ):

        with pytest.raises(
            RuntimeError,
            match="Incomplete knowledge fact"
        ):

            catalog.get_fact("GAME_OVERVIEW")


def test_unavailable_fact_is_rejected():

    with patch.object(
        answers,
        "get_overview",
        side_effect=answers.get_unknown_answer
    ):

        with pytest.raises(
            RuntimeError,
            match="Unavailable knowledge fact"
        ):

            catalog.get_fact("GAME_OVERVIEW")


# 6. Dynamic grounding

@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
def test_dynamic_special_attack_values(language):

    mechanics = deepcopy(
        knowledge_service.get_game_mechanics()
    )

    mechanics["special_attack"]["mana_cost"] = 17
    mechanics["special_attack"]["damage"] = 23

    with patch.object(
        knowledge_service,
        "get_game_mechanics",
        return_value=mechanics
    ):

        answer = catalog.get_answer(
            "SPECIAL_ATTACK",
            language
        )

        assert "17" in answer
        assert "23" in answer
        assert "20" not in answer
        assert "15" not in answer


@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
def test_dynamic_fire_damage(language):

    mechanics = deepcopy(
        knowledge_service.get_game_mechanics()
    )

    fire = next(
        tile
        for tile in mechanics["tile_types"]
        if tile["name"].lower() == "fire"
    )

    fire["value_per_tile"] = 7

    with patch.object(
        knowledge_service,
        "get_game_mechanics",
        return_value=mechanics
    ):

        answer = catalog.get_answer(
            "FIRE_EFFECT",
            language
        )

        assert "7" in answer
        assert "3" not in answer


@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
def test_dynamic_turn_duration(language):

    rules = deepcopy(
        knowledge_service.get_game_rules()
    )

    rules["turn_rules"]["duration_seconds"] = 45

    with patch.object(
        knowledge_service,
        "get_game_rules",
        return_value=rules
    ):

        answer = catalog.get_answer(
            "TURN_RULES",
            language
        )

        assert "45" in answer
        assert "30" not in answer


@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
def test_dynamic_shield_limit(language):

    mechanics = deepcopy(
        knowledge_service.get_game_mechanics()
    )

    mechanics["resource_limits"]["shield"]["max"] = 50

    with patch.object(
        knowledge_service,
        "get_game_mechanics",
        return_value=mechanics
    ):

        answer = catalog.get_answer(
            "SHIELD_RULES",
            language
        )

        assert "50" in answer
        assert "30" not in answer


@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
def test_dynamic_round_limit(language):

    rules = deepcopy(
        knowledge_service.get_game_rules()
    )

    rules["turn_rules"]["max_rounds"] = 40

    with patch.object(
        knowledge_service,
        "get_game_rules",
        return_value=rules
    ):

        answer = catalog.get_answer(
            "VICTORY_CONDITIONS",
            language
        )

        assert "40" in answer
        assert "30" not in answer


# 7. Catalog isolation

def test_catalog_mutation_does_not_persist():

    first = catalog.build_catalog()

    first["SHIELD_RULES"]["answers"]["en"] = (
        "Incorrect shield information."
    )

    second = catalog.build_catalog()

    assert second["SHIELD_RULES"]["answers"]["en"] == (
        answers.get_resource("shield", "en")
    )


def test_fact_mutation_does_not_persist():

    first = catalog.get_fact("SPECIAL_ATTACK")

    first["answers"]["en"] = "Incorrect attack."

    second = catalog.get_fact("SPECIAL_ATTACK")

    assert second["answers"]["en"] == (
        answers.get_special_attack("en")
    )


def test_selection_catalog_mutation_does_not_persist():

    first = catalog.get_selection_catalog()

    first[0]["description"] = "Incorrect description."

    second = catalog.get_selection_catalog()

    assert second[0]["description"] == (
        answers.get_overview("en")
    )
