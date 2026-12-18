
from copy import deepcopy
from unittest.mock import patch

import pytest

from services.knowledge_answer_service import (
    knowledge_answer_service as s
)

from services.knowledge_service import knowledge_service
from services.language_service import language_service


# General knowledge methods

@pytest.mark.parametrize("language", ["ar", "en"])
@pytest.mark.parametrize(
    "method",
    [
        "get_overview",
        "get_board_rules",
        "get_matching_rules",
        "get_diagonal_rules",
        "get_turn_rules",
        "get_timeout_rules",
        "get_invalid_swap_rules",
        "get_victory_conditions",
        "get_all_elements",
        "get_damage_comparison",
        "get_special_attack",
        "get_scoring_rules",
        "get_board_resolution",
        "get_unknown_answer"
    ]
)
def test_knowledge_methods(method, language):

    answer = getattr(s, method)(language)

    assert isinstance(answer, str)
    assert answer.strip()

    assert language_service.is_valid_response(
        answer, language
    )


# Elemental effects

@pytest.mark.parametrize(
    "element, expected_ar, expected_en",
    [
        (
            "fire",
            "3 من الضرر العادي",
            "3 normal damage"
        ),
        (
            "water",
            "تمنحك 2 نقاط درع",
            "2 shield"
        ),
        (
            "nature",
            "تستعيد 2 نقاط من صحتك",
            "2 health"
        ),
        (
            "lightning",
            "2 من الضرر المباشر",
            "2 direct damage"
        ),
        (
            "magic",
            "تمنحك 2 نقاط مانا",
            "2 mana"
        )
    ]
)
def test_element_effects(
    element,
    expected_ar,
    expected_en
):

    arabic = s.get_element_effect(element, "ar")
    english = s.get_element_effect(element, "en")

    assert expected_ar in arabic
    assert expected_en in english


# Resource limits

@pytest.mark.parametrize(
    "resource, initial, maximum",
    [
        ("health", 100, 100),
        ("shield", 0, 30),
        ("mana", 0, 30)
    ]
)
def test_resource_limits(resource, initial, maximum):

    arabic = s.get_resource(resource, "ar")
    english = s.get_resource(resource, "en")

    assert f"القيمة الابتدائية هي {initial}" in arabic
    assert f"من 0 إلى {maximum}" in arabic

    assert f"initial value is {initial}" in english
    assert f"0 to {maximum}" in english


# Special attack factual accuracy

def test_special_attack_arabic():

    answer = s.get_special_attack("ar")

    assert "20 من المانا" in answer
    assert "15 من الضرر العادي" in answer
    assert "يمتص الدرع الضرر أولاً" in answer
    assert "يستهلك دورك الحالي" in answer
    assert "يحل محل عملية تبديل القطع" in answer

    assert "يتجاوز درع الخصم" not in answer
    assert "الضرر المباشر" not in answer


def test_special_attack_english():

    answer = s.get_special_attack("en")

    assert "20 mana" in answer
    assert "15 normal damage" in answer
    assert "Shield absorbs the damage first" in answer
    assert "consumes your current turn" in answer
    assert "replaces the swap action" in answer

    assert "bypasses" not in answer
    assert "direct damage" not in answer


# Victory conditions

def test_victory_conditions_arabic():

    answer = s.get_victory_conditions("ar")

    assert "صحة الخصم إلى صفر" in answer
    assert "انسحب الخصم" in answer
    assert "30 جولة" in answer
    assert "الصحة ثم الدرع" in answer
    assert "بالتعادل" in answer


def test_victory_conditions_english():

    answer = s.get_victory_conditions("en")

    assert "health reaches zero" in answer
    assert "opponent forfeits" in answer
    assert "30 rounds" in answer
    assert "health, then shield" in answer
    assert "draw" in answer


# Shield interactions

def test_fire_damage_uses_shield():

    answer = s.get_element_effect("fire", "en")

    assert "normal damage" in answer
    assert "Shield absorbs" in answer
    assert "bypassing shield" not in answer


def test_lightning_bypasses_shield():

    answer = s.get_element_effect("lightning", "en")

    assert "direct damage" in answer
    assert "bypassing shield" in answer


# Timeout behavior

def test_timeout_arabic():

    answer = s.get_timeout_rules("ar")

    assert "ينتهي دورك" in answer
    assert "ينتقل اللعب إلى الخصم" in answer


def test_timeout_english():

    answer = s.get_timeout_rules("en")

    assert "passed to your opponent" in answer


# Unknown knowledge

@pytest.mark.parametrize("language", ["ar", "en"])
def test_unknown_element(language):

    assert (
        s.get_element_effect("dragon", language)
        == s.get_unknown_answer(language)
    )


@pytest.mark.parametrize("language", ["ar", "en"])
def test_unknown_resource(language):

    assert (
        s.get_resource("energy", language)
        == s.get_unknown_answer(language)
    )


# Verify dynamic grounding using modified knowledge

def test_special_attack_reads_knowledge():

    mechanics = deepcopy(
        knowledge_service.get_game_mechanics()
    )

    mechanics["special_attack"]["mana_cost"] = 25
    mechanics["special_attack"]["damage"] = 18

    with patch.object(
        knowledge_service,
        "get_game_mechanics",
        return_value=mechanics
    ):

        answer = s.get_special_attack("en")

        assert "25 mana" in answer
        assert "18 normal damage" in answer

        assert "20 mana" not in answer
        assert "15 normal damage" not in answer


def test_element_reads_knowledge():

    mechanics = deepcopy(
        knowledge_service.get_game_mechanics()
    )

    for tile in mechanics["tile_types"]:

        if tile["name"].lower() == "fire":

            tile["value_per_tile"] = 7

    with patch.object(
        knowledge_service,
        "get_game_mechanics",
        return_value=mechanics
    ):

        answer = s.get_element_effect("fire", "en")

        assert "7 normal damage" in answer
        assert "3 normal damage" not in answer


def test_resource_reads_knowledge():

    mechanics = deepcopy(
        knowledge_service.get_game_mechanics()
    )

    mechanics["resource_limits"]["mana"]["max"] = 50

    with patch.object(
        knowledge_service,
        "get_game_mechanics",
        return_value=mechanics
    ):

        answer = s.get_resource("mana", "en")

        assert "0 to 50" in answer
        assert "0 to 30" not in answer


def test_turn_duration_reads_knowledge():

    rules = deepcopy(
        knowledge_service.get_game_rules()
    )

    rules["turn_rules"]["duration_seconds"] = 45

    with patch.object(
        knowledge_service,
        "get_game_rules",
        return_value=rules
    ):

        answer = s.get_turn_rules("en")

        assert "45 seconds" in answer
        assert "30 seconds" not in answer


def test_board_size_reads_knowledge():

    rules = deepcopy(
        knowledge_service.get_game_rules()
    )

    rules["board"]["rows"] = 10
    rules["board"]["columns"] = 12

    with patch.object(
        knowledge_service,
        "get_game_rules",
        return_value=rules
    ):

        answer = s.get_board_rules("en")

        assert "10 rows" in answer
        assert "12 columns" in answer


def test_round_limit_reads_knowledge():

    rules = deepcopy(
        knowledge_service.get_game_rules()
    )

    rules["turn_rules"]["max_rounds"] = 40

    with patch.object(
        knowledge_service,
        "get_game_rules",
        return_value=rules
    ):

        answer = s.get_victory_conditions("en")

        assert "40 rounds" in answer
        assert "30 rounds" not in answer
