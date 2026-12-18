
import re
import unicodedata


class TextNormalizationService:

    CHARACTER_MAP = str.maketrans({
        "٠": "0",
        "١": "1",
        "٢": "2",
        "٣": "3",
        "٤": "4",
        "٥": "5",
        "٦": "6",
        "٧": "7",
        "٨": "8",
        "٩": "9",

        "۰": "0",
        "۱": "1",
        "۲": "2",
        "۳": "3",
        "۴": "4",
        "۵": "5",
        "۶": "6",
        "۷": "7",
        "۸": "8",
        "۹": "9",

        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ٱ": "ا",

        "؟": "?",
        "،": ",",
        "؛": ";",
        "ـ": ""
    })

    NUMBER_WORDS = {
        "zero": "0",
        "one": "1",
        "two": "2",
        "three": "3",
        "four": "4",
        "five": "5",
        "six": "6",
        "seven": "7",
        "eight": "8",
        "nine": "9",
        "ten": "10",

        "صفر": "0",
        "واحد": "1",
        "واحدة": "1",
        "اثنان": "2",
        "اثنين": "2",
        "ثلاث": "3",
        "ثلاثة": "3",
        "تلات": "3",
        "تلاتة": "3",
        "اربع": "4",
        "اربعة": "4",
        "خمس": "5",
        "خمسة": "5",
        "ست": "6",
        "ستة": "6",
        "سبع": "7",
        "سبعة": "7",
        "ثمان": "8",
        "ثمانية": "8",
        "تمان": "8",
        "تمانية": "8",
        "تسع": "9",
        "تسعة": "9",
        "عشر": "10",
        "عشرة": "10"
    }

    ARABIC_DIACRITICS = re.compile(
        r"[\u0610-\u061A"
        r"\u064B-\u065F"
        r"\u0670"
        r"\u06D6-\u06ED]"
    )

    def normalize(
        self,
        text: str,
        convert_number_words: bool = False
    ) -> str:

        text = unicodedata.normalize("NFKC", text)

        text = "".join(
            character
            for character in text
            if unicodedata.category(character) != "Cf"
        )

        text = text.casefold()

        text = text.translate(self.CHARACTER_MAP)

        text = self.ARABIC_DIACRITICS.sub("", text)

        if convert_number_words:

            for word, number in self.NUMBER_WORDS.items():

                text = re.sub(
                    rf"\b{re.escape(word)}\b",
                    number,
                    text
                )

        return " ".join(text.split())


text_normalization_service = TextNormalizationService()
