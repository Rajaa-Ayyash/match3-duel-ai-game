import pytest

from services.language_service import language_service


@pytest.mark.parametrize(
    "question, expected",
    [
        ("How does the game work?", "en"),
        ("Can I match tiles diagonally?", "en"),
        ("شو اللعبة", "ar"),
        ("اشرحلي اللعبة", "ar"),
        ("كيف أستخدم الهجوم الخاص؟", "ar"),
        ("شو يعني Mana?", "ar"),
        ("كم Fire tiles لازم أطابق؟", "ar"),
        ("مرحبا", "ar"),
    ]
)
def test_detect_language(question, expected):
    assert (
        language_service.detect_language(question)
        == expected
    )


@pytest.mark.parametrize(
    "answer, language, expected",
    [
        ("You need 20 mana.", "en", True),
        ("Only horizontal matches are allowed.", "en", True),
        ("تحتاج إلى 20 نقطة مانا.", "ar", True),
        ("عنصر النار (Fire) يسبب الضرر.", "ar", True),
        ("Match-3 Duel هي لعبة تنافسية.", "ar", True),

        ("这是一个游戏。", "ar", False),
        ("这是一个游戏。", "en", False),
        ("これはゲームです。", "en", False),
        ("이것은 게임입니다.", "en", False),

        ("You need 20 mana.", "ar", False),
        ("تحتاج إلى 20 نقطة مانا.", "en", False),

        ("اللعبة 游戏", "ar", False),
        ("The game 游戏", "en", False),

        ("", "ar", False),
        ("", "en", False),
        ("   ", "ar", False),
        ("   ", "en", False),
    ]
)
def test_validate_response(answer, language, expected):
    assert (
        language_service.is_valid_response(
            answer,
            language
        )
        == expected
    )


@pytest.mark.parametrize(
    "language, keyword",
    [
        ("ar", "Arabic"),
        ("en", "English"),
    ]
)
def test_language_instruction(language, keyword):
    instruction = (
        language_service.get_language_instruction(language)
    )

    assert keyword in instruction
    assert instruction.strip()


@pytest.mark.parametrize(
    "language",
    ["ar", "en"]
)
def test_fallback_response(language):
    response = (
        language_service.get_fallback_response(language)
    )

    assert response.strip()

    assert language_service.is_valid_response(
        response,
        language
    )