
import asyncio
from unittest.mock import patch

import pytest

from services.calculation_router import calculation_router as r
from services.ollama_service import ollama_service
from services.language_service import language_service


# Arabic damage calculations

@pytest.mark.parametrize(
    "question, expected",
    [
        (
            "إذا طابقت 5 قطع نار كم ضرر بعمل؟",
            "15 نقطة ضرر عادي"
        ),
        (
            "إذا طابقت ٣ قطع برق كم ضرر بعمل؟",
            "6 نقطة ضرر مباشر"
        ),
        (
            "طابقت خمس قطع نار كم ضرر بعمل؟",
            "15 نقطة ضرر عادي"
        ),
        (
            "جمعت 4 قطع من البرق كم ضرر بعمل؟",
            "8 نقطة ضرر مباشر"
        ),
        (
            "طابقت 10 قطع نار شو بصير؟",
            "30 نقطة ضرر عادي"
        )
    ]
)
def test_arabic_damage(question, expected):

    answer = r.try_calculate(question)

    assert answer is not None
    assert expected in answer
    assert language_service.is_valid_response(
        answer, "ar"
    )


# Arabic resource calculations

@pytest.mark.parametrize(
    "question, expected",
    [
        (
            "عندي 28 مانا وطابقت 3 قطع سحر، كم بصير عندي؟",
            "المانا 30 بدلاً من 28"
        ),
        (
            "عندي 29 درع وطابقت 3 قطع ماء، كم بصير عندي؟",
            "الدرع 30 بدلاً من 29"
        ),
        (
            "عندي 95 صحة وطابقت 5 قطع طبيعة، كم بصير عندي؟",
            "الصحة 100 بدلاً من 95"
        ),
        (
            "عندي 0 مانا وطابقت 3 قطع سحر، كم بصير عندي؟",
            "المانا 6 بدلاً من 0"
        ),
        (
            "عندي 10 درع وطابقت 4 قطع ماء، كم بصير عندي؟",
            "الدرع 18 بدلاً من 10"
        ),
        (
            "عندي 50 صحة وطابقت 5 قطع طبيعة، كم بصير عندي؟",
            "الصحة 60 بدلاً من 50"
        ),
        (
            "عندي 30 مانا وطابقت 3 قطع سحر، كم بصير عندي؟",
            "المانا 30 بدلاً من 30"
        ),
        (
            "عندي 30 درع وطابقت 3 قطع ماء، كم بصير عندي؟",
            "الدرع 30 بدلاً من 30"
        ),
        (
            "عندي 100 صحة وطابقت 3 قطع طبيعة، كم بصير عندي؟",
            "الصحة 100 بدلاً من 100"
        )
    ]
)
def test_arabic_resources(question, expected):

    answer = r.try_calculate(question)

    assert answer is not None
    assert expected in answer


# Shield absorption

@pytest.mark.parametrize(
    "question, absorbed, health_damage",
    [
        (
            "خصمي عنده 10 درع وطابقت 5 قطع نار، كم بخسر صحة؟",
            10,
            5
        ),
        (
            "خصمي عنده 30 درع وطابقت 3 قطع نار، كم بخسر صحة؟",
            9,
            0
        ),
        (
            "خصمي عنده 0 درع وطابقت 5 قطع نار، كم بخسر صحة؟",
            0,
            15
        ),
        (
            "خصمي عنده 9 درع وطابقت 3 قطع نار، كم بخسر صحة؟",
            9,
            0
        )
    ]
)
def test_arabic_shield_absorption(
    question,
    absorbed,
    health_damage
):

    answer = r.try_calculate(question)

    assert answer is not None
    assert f"يمتص الدرع {absorbed} نقطة" in answer
    assert f"ما يصل إلى {health_damage}" in answer


# Mixed language calculations

@pytest.mark.parametrize(
    "question, expected",
    [
        (
            "عندي 28 Mana وطابقت 3 Magic tiles، كم بصير عندي؟",
            "المانا 30 بدلاً من 28"
        ),
        (
            "عندي 10 Shield وطابقت 3 Water tiles، كم بصير عندي؟",
            "الدرع 16 بدلاً من 10"
        ),
        (
            "عندي 90 Health وطابقت 3 Nature tiles، كم بصير عندي؟",
            "الصحة 96 بدلاً من 90"
        ),
        (
            "طابقت 5 Fire tiles كم ضرر بعمل؟",
            "15 نقطة ضرر عادي"
        ),
        (
            "طابقت 3 Lightning tiles كم ضرر بعمل؟",
            "6 نقطة ضرر مباشر"
        )
    ]
)
def test_mixed_language_calculations(
    question,
    expected
):

    answer = r.try_calculate(question)

    assert answer is not None
    assert expected in answer
    assert language_service.is_valid_response(
        answer, "ar"
    )


# English regression

@pytest.mark.parametrize(
    "question, expected",
    [
        (
            "How much damage do 3 Fire tiles deal?",
            "9 normal damage"
        ),
        (
            "What happens when I match five Fire tiles?",
            "15 normal damage"
        ),
        (
            "How much damage do 3 Lightning tiles deal?",
            "6 direct damage"
        ),
        (
            "I have 28 mana and match 3 magic tiles, how much mana will I have?",
            "28 to 30"
        ),
        (
            "I have 29 shield and match 3 water tiles, how much shield will I have?",
            "29 to 30"
        ),
        (
            "I have 95 health and match 5 nature tiles, how much health will I have?",
            "95 to 100"
        )
    ]
)
def test_english_regression(question, expected):

    answer = r.try_calculate(question)

    assert answer is not None
    assert expected in answer
    assert language_service.is_valid_response(
        answer, "en"
    )


# Invalid matched tile counts

@pytest.mark.parametrize(
    "tiles",
    [-1, 0, 1, 2, 65, 100]
)
def test_invalid_arabic_tile_count(tiles):

    question = (
        f"طابقت {tiles} قطع نار كم ضرر بعمل؟"
    )

    answer = r.try_calculate(question)

    assert answer is not None
    assert "يجب أن يكون عدد القطع" in answer


# Invalid resource values

@pytest.mark.parametrize(
    "question",
    [
        "عندي 31 مانا وطابقت 3 قطع سحر، كم بصير عندي؟",
        "عندي -1 مانا وطابقت 3 قطع سحر، كم بصير عندي؟",
        "عندي 31 درع وطابقت 3 قطع ماء، كم بصير عندي؟",
        "عندي 101 صحة وطابقت 3 قطع طبيعة، كم بصير عندي؟",
        "عندي -5 صحة وطابقت 3 قطع طبيعة، كم بصير عندي؟",
        "خصمي عنده 31 درع وطابقت 5 قطع نار، كم بخسر صحة؟"
    ]
)
def test_invalid_resource_values(question):

    answer = r.try_calculate(question)

    assert answer is not None
    assert "يجب أن تكون" in answer


# Unsupported questions must not be misrouted

@pytest.mark.parametrize(
    "question",
    [
        "شو اللعبة؟",
        "كيف بفوز باللعبة؟",
        "شو يعني Mana؟",
        "كيف بستخدم الهجوم الخاص؟",
        "What is Match-3 Duel?",
        "Can I match tiles diagonally?",
        "عندي 10 مانا وطابقت 3 قطع ماء، كم بصير عندي؟",
        "What does the Dragon tile do?"
    ]
)
def test_unsupported_questions(question):

    assert r.try_calculate(question) is None


# Verify calculations bypass Ollama completely

@pytest.mark.parametrize(
    "question",
    [
        "إذا طابقت 5 قطع نار كم ضرر بعمل؟",
        "عندي 28 مانا وطابقت 3 قطع سحر، كم بصير عندي؟",
        "عندي 29 درع وطابقت 3 قطع ماء، كم بصير عندي؟",
        "خصمي عنده 10 درع وطابقت 5 قطع نار، كم بخسر صحة؟",
        "How much damage do 3 Fire tiles deal?",
        "عندي 28 Mana وطابقت 3 Magic tiles، كم بصير عندي؟"
    ]
)
def test_calculations_bypass_ollama(question):

    expected = r.try_calculate(question)

    assert expected is not None

    with patch(
        "services.ollama_service.httpx.AsyncClient"
    ) as mock_client:

        answer = asyncio.run(
            ollama_service.generate_response(question)
        )

        assert answer == expected

        mock_client.assert_not_called()
