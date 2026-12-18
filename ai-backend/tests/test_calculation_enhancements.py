
import asyncio

from unittest.mock import patch

import pytest

from services.calculation_service import calculation_service as c
from services.calculation_router import calculation_router as r
from services.ollama_service import ollama_service
from services.language_service import language_service


# ==================================================
# 1. Special attack mana calculation
# ==================================================

@pytest.mark.parametrize(
    "mana, remaining",
    [
        (20, 0),
        (21, 1),
        (22, 2),
        (25, 5),
        (29, 9),
        (30, 10)
    ]
)
def test_special_attack_mana_success(
    mana,
    remaining
):

    result = c.calculate_special_attack_mana(
        mana
    )

    assert result["success"] is True

    assert result["remaining_mana"] == remaining


@pytest.mark.parametrize(
    "mana",
    [0, 1, 5, 10, 15, 19]
)
def test_special_attack_insufficient_mana(mana):

    result = c.calculate_special_attack_mana(
        mana
    )

    assert result["success"] is False

    assert result["remaining_mana"] == mana

    assert result["reason"] == "Insufficient mana."


@pytest.mark.parametrize(
    "mana",
    [-100, -1, 31, 100, 1000]
)
def test_special_attack_invalid_mana(mana):

    with pytest.raises(ValueError):

        c.calculate_special_attack_mana(
            mana
        )


@pytest.mark.parametrize(
    "mana",
    [True, False, 20.5, "25", None]
)
def test_special_attack_invalid_mana_type(mana):

    with pytest.raises(
        ValueError,
        match="Mana must be an integer"
    ):

        c.calculate_special_attack_mana(
            mana
        )


# ==================================================
# 2. Full special attack consistency
# ==================================================

@pytest.mark.parametrize(
    "mana, shield, health, remaining_mana, remaining_shield, remaining_health",
    [
        (20, 0, 100, 0, 0, 85),
        (25, 5, 100, 5, 0, 90),
        (30, 15, 100, 10, 0, 100),
        (25, 30, 100, 5, 15, 100),
        (20, 0, 5, 0, 0, 0)
    ]
)
def test_special_attack_full_calculation(
    mana,
    shield,
    health,
    remaining_mana,
    remaining_shield,
    remaining_health
):

    result = c.calculate_special_attack(
        mana,
        shield,
        health
    )

    assert result["success"] is True

    assert result["remaining_mana"] == remaining_mana

    assert result["remaining_shield"] == remaining_shield

    assert result["remaining_health"] == remaining_health


def test_special_attack_failure_consistency():

    mana_result = c.calculate_special_attack_mana(
        19
    )

    attack_result = c.calculate_special_attack(
        19,
        10,
        100
    )

    assert attack_result == mana_result


# ==================================================
# 3. Extended English damage questions
# ==================================================

@pytest.mark.parametrize(
    "question, expected",
    [
        (
            "If I match 6 Lightning tiles, how much damage do they deal?",
            "12 direct damage"
        ),
        (
            "When I match 4 Fire tiles, how much damage will I deal?",
            "12 normal damage"
        ),
        (
            "If I match five Lightning tiles, how much damage will they deal?",
            "10 direct damage"
        ),
        (
            "How much damage do I deal by matching 7 Fire tiles?",
            "21 normal damage"
        ),
        (
            "How much damage will I deal from matching 8 Lightning tiles?",
            "16 direct damage"
        ),
        (
            "Calculate the damage from 4 Fire tiles.",
            "12 normal damage"
        ),
        (
            "Tell me the damage of 6 Lightning tiles?",
            "12 direct damage"
        ),
        (
            "How much damage does matching 9 Fire tiles deal?",
            "27 normal damage"
        ),
        (
            "How much damage will matching 10 Lightning tiles deal?",
            "20 direct damage"
        )
    ]
)
def test_extended_english_damage(
    question,
    expected
):

    answer = r.try_calculate(
        question.rstrip(".")
    )

    assert answer is not None

    assert expected in answer

    assert language_service.is_valid_response(
        answer,
        "en"
    )


# ==================================================
# 4. Extended Arabic and mixed damage questions
# ==================================================

@pytest.mark.parametrize(
    "question, expected",
    [
        (
            "لو طابقت 7 قطع نار كم ضرر بعمل؟",
            "21 نقطة ضرر عادي"
        ),
        (
            "لو جمعت 4 قطع برق كم الضرر؟",
            "8 نقطة ضرر مباشر"
        ),
        (
            "طابقت 6 قطع من النار كم بكون الضرر؟",
            "18 نقطة ضرر عادي"
        ),
        (
            "إذا طابقت ٥ قطع برق كم رح يكون الضرر؟",
            "10 نقطة ضرر مباشر"
        ),
        (
            "لو طابقت 4 Lightning tiles كم الضرر؟",
            "8 نقطة ضرر مباشر"
        ),
        (
            "جمعت سبع Fire tiles كم ضرر بعمل؟",
            "21 نقطة ضرر عادي"
        )
    ]
)
def test_extended_arabic_damage(
    question,
    expected
):

    answer = r.try_calculate(question)

    assert answer is not None

    assert expected in answer

    assert language_service.is_valid_response(
        answer,
        "ar"
    )


# ==================================================
# 5. Arabic special attack questions
# ==================================================

@pytest.mark.parametrize(
    "question, expected",
    [
        (
            "لو معي 25 مانا واستخدمت الهجوم الخاص، كم بضل معي؟",
            "5 نقطة مانا بعد تنفيذه"
        ),
        (
            "إذا عندي 30 مانا وعملت الهجوم الخاص، كم بيضل معي؟",
            "10 نقطة مانا بعد تنفيذه"
        ),
        (
            "عندي 20 مانا ونفذت الهجوم الخاص كم بضل عندي؟",
            "0 نقطة مانا بعد تنفيذه"
        ),
        (
            "لدي 28 مانا واستخدمت الهجوم الخاص، كم يتبقى لدي؟",
            "8 نقطة مانا بعد تنفيذه"
        ),
        (
            "لو معي ٢٤ مانا وعملت هجوم خاص كم رح يضل معي؟",
            "4 نقطة مانا بعد تنفيذه"
        ),
        (
            "معي 15 مانا واستخدمت الهجوم الخاص كم بضل معي؟",
            "لا يمكنك تنفيذ الهجوم الخاص"
        ),
        (
            "لو معي 19 مانا بقدر استخدم الهجوم الخاص؟",
            "تحتاج إلى 1 نقطة إضافية"
        ),
        (
            "عندي 20 مانا بقدر اعمل الهجوم الخاص؟",
            "0 نقطة مانا بعد تنفيذه"
        ),
        (
            "معي 0 مانا بقدر انفذ الهجوم الخاص؟",
            "تحتاج إلى 20 نقطة إضافية"
        )
    ]
)
def test_arabic_special_attack(
    question,
    expected
):

    answer = r.try_calculate(question)

    assert answer is not None

    assert expected in answer

    assert language_service.is_valid_response(
        answer,
        "ar"
    )


# ==================================================
# 6. English special attack questions
# ==================================================

@pytest.mark.parametrize(
    "question, expected",
    [
        (
            "If I have 25 mana and use the special attack, how much mana will I have left?",
            "5 mana remaining"
        ),
        (
            "I have 30 mana and perform a special attack, how much mana will remain?",
            "10 mana remaining"
        ),
        (
            "I have 20 mana and activate my special attack, how much mana is left?",
            "0 mana remaining"
        ),
        (
            "How much mana will remain after using the special attack with 27 mana?",
            "7 mana remaining"
        ),
        (
            "How much mana is left after performing a special attack starting with 29 mana?",
            "9 mana remaining"
        ),
        (
            "With 15 mana, can I use the special attack?",
            "You cannot perform the special attack"
        ),
        (
            "With 19 mana, can I perform a special attack?",
            "You need 1 more mana"
        ),
        (
            "With 20 mana, can I activate the special attack?",
            "0 mana remaining"
        ),
        (
            "I have ten mana and use a special attack, how much mana will I have left?",
            "Your remaining mana is 10"
        )
    ]
)
def test_english_special_attack(
    question,
    expected
):

    answer = r.try_calculate(question)

    assert answer is not None

    assert expected in answer

    assert language_service.is_valid_response(
        answer,
        "en"
    )


# ==================================================
# 7. Mixed-language special attack questions
# ==================================================

@pytest.mark.parametrize(
    "question, expected",
    [
        (
            "لو معي 25 Mana وعملت Special Attack كم بضل معي؟",
            "5 نقطة مانا بعد تنفيذه"
        ),
        (
            "عندي 30 Mana واستخدمت ال Special Attack كم بصير عندي؟",
            "10 نقطة مانا بعد تنفيذه"
        ),
        (
            "معي 15 Mana بقدر اعمل Special Attack؟",
            "لا يمكنك تنفيذ الهجوم الخاص"
        ),
        (
            "لو معي 20 Mana ونفذت Special Attack كم مانا بضل معي؟",
            "0 نقطة مانا بعد تنفيذه"
        )
    ]
)
def test_mixed_special_attack(
    question,
    expected
):

    answer = r.try_calculate(question)

    assert answer is not None

    assert expected in answer

    assert language_service.is_valid_response(
        answer,
        "ar"
    )


# ==================================================
# 8. Invalid resource boundaries
# ==================================================

@pytest.mark.parametrize(
    "question, expected",
    [
        (
            "لو معي 31 مانا واستخدمت الهجوم الخاص كم بضل معي؟",
            "يجب أن تكون قيمة المانا"
        ),
        (
            "عندي -1 مانا وعملت الهجوم الخاص كم بضل معي؟",
            "يجب أن تكون قيمة المانا"
        ),
        (
            "With 31 mana, can I use the special attack?",
            "Mana must be between"
        ),
        (
            "With -5 mana, can I perform a special attack?",
            "Mana must be between"
        ),
        (
            "If I match 2 Lightning tiles, how much damage do they deal?",
            "Matched tile count must be between"
        ),
        (
            "If I match 65 Fire tiles, how much damage will I deal?",
            "Matched tile count must be between"
        )
    ]
)
def test_extended_invalid_boundaries(
    question,
    expected
):

    answer = r.try_calculate(question)

    assert answer is not None

    assert expected in answer


# ==================================================
# 9. Prevent incorrect calculation routing
# ==================================================

@pytest.mark.parametrize(
    "question",
    [
        "What is the special attack?",
        "How much mana does the special attack cost?",
        "How do I gain mana?",
        "شو يعني الهجوم الخاص؟",
        "كيف بقدر اجمع مانا؟",
        "هل الهجوم الخاص مجاني؟",
        "Can I swap tiles after using the special attack?",
        "If I have 25 mana, what is the best move?",
        "What does the Dragon tile do?",
        "If I match 5 Water tiles, how much damage do they deal?"
    ]
)
def test_no_incorrect_calculation_routing(question):

    assert r.try_calculate(question) is None


# ==================================================
# 10. New calculations must bypass Ollama
# ==================================================

@pytest.mark.parametrize(
    "question",
    [
        "If I match 6 Lightning tiles, how much damage do they deal?",
        "لو معي 25 مانا واستخدمت الهجوم الخاص، كم بضل معي؟",
        "With 19 mana, can I use the special attack?",
        "لو معي 25 Mana وعملت Special Attack كم بضل معي؟",
        "How much damage do I deal by matching 7 Fire tiles?",
        "لو طابقت 4 Lightning tiles كم الضرر؟"
    ]
)
def test_new_calculations_bypass_ollama(question):

    expected = r.try_calculate(question)

    assert expected is not None

    with patch(
        "services.ollama_service.httpx.AsyncClient"
    ) as mock_client:

        answer = asyncio.run(
            ollama_service.generate_response(
                question
            )
        )

        assert answer == expected

        mock_client.assert_not_called()


# ==================================================
# 11. Dynamic knowledge grounding
# ==================================================

def test_special_attack_cost_from_knowledge():

    with patch.object(
        c,
        "SPECIAL_ATTACK_COST",
        15
    ):

        result = c.calculate_special_attack_mana(
            25
        )

        assert result["success"] is True

        assert result["remaining_mana"] == 10


def test_special_attack_router_dynamic_cost():

    with patch.object(
        c,
        "SPECIAL_ATTACK_COST",
        15
    ):

        answer = r.try_calculate(
            "لو معي 25 مانا واستخدمت الهجوم الخاص كم بضل معي؟"
        )

        assert answer is not None

        assert "15 نقطة مانا" in answer

        assert "10 نقطة مانا بعد تنفيذه" in answer


def test_special_attack_dynamic_mana_limit():

    with patch.object(
        c,
        "MAX_MANA",
        40
    ):

        result = c.calculate_special_attack_mana(
            35
        )

        assert result["success"] is True

        assert result["remaining_mana"] == 15


def test_lightning_damage_from_knowledge():

    with patch.object(
        c,
        "LIGHTNING_DAMAGE",
        4
    ):

        answer = r.try_calculate(
            "If I match 6 Lightning tiles, how much damage do they deal?"
        )

        assert answer is not None

        assert "24 direct damage" in answer
