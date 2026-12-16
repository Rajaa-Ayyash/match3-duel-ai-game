
import pytest

from services.text_normalization_service import (
    text_normalization_service as service
)


@pytest.mark.parametrize(
    "original, expected",
    [
        ("٣ قطع نار", "3 قطع نار"),
        ("۲۸ مانا", "28 مانا"),
        ("١٠٠ صحة", "100 صحة"),
        ("٣٠ Shield", "30 shield"),
        ("FIRE", "fire"),
        ("SPECIAL ATTACK", "special attack"),
        ("أريد", "اريد"),
        ("إشرحلي", "اشرحلي"),
        ("آلية اللعبة", "الية اللعبة"),
        ("الدِّرع", "الدرع"),
        ("المــــانا", "المانا"),
        ("شو اللعبة؟", "شو اللعبة?"),
        ("عندي ٢٨ مانا، كم بصير؟",
         "عندي 28 مانا, كم بصير?"),
        ("  Fire    tiles  ", "fire tiles"),
        ("Fire\u200b tiles", "fire tiles"),
        ("", ""),
        ("   ", "")
    ]
)
def test_basic_normalization(original, expected):

    assert service.normalize(original) == expected


@pytest.mark.parametrize(
    "original, expected",
    [
        ("three fire tiles", "3 fire tiles"),
        ("five Fire tiles", "5 fire tiles"),
        ("TEN mana", "10 mana"),
        ("ثلاث قطع نار", "3 قطع نار"),
        ("ثلاثة قطع نار", "3 قطع نار"),
        ("تلات قطع نار", "3 قطع نار"),
        ("أربع قطع ماء", "4 قطع ماء"),
        ("خمس قطع سحر", "5 قطع سحر"),
        ("ستة قطع برق", "6 قطع برق"),
        ("سبع قطع طبيعة", "7 قطع طبيعة"),
        ("ثمانية قطع نار", "8 قطع نار"),
        ("تسعة قطع ماء", "9 قطع ماء"),
        ("عشرة مانا", "10 مانا"),
        ("عندي five Mana", "عندي 5 mana"),
        ("طابقت three Fire tiles",
         "طابقت 3 fire tiles")
    ]
)
def test_number_word_conversion(original, expected):

    assert service.normalize(
        original,
        convert_number_words=True
    ) == expected


def test_number_words_preserved_by_default():

    assert service.normalize(
        "three Fire tiles"
    ) == "three fire tiles"


def test_arabic_number_words_preserved_by_default():

    assert service.normalize(
        "ثلاث قطع نار"
    ) == "ثلاث قطع نار"


def test_partial_word_not_converted():

    assert service.normalize(
        "someone",
        convert_number_words=True
    ) == "someone"


def test_normalization_is_idempotent():

    original = "  عندي ٣٠ Mana؟  "

    normalized = service.normalize(original)

    assert service.normalize(normalized) == normalized
