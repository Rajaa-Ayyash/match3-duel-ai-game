
import re
from typing import Literal


SupportedLanguage = Literal["ar", "en"]


class LanguageService:

    ARABIC_PATTERN = re.compile(
        r"[\u0620-\u063F\u0641-\u064A"
        r"\u066E-\u066F\u0671-\u06D3]"
    )

    LATIN_PATTERN = re.compile(
        r"[a-zA-Z]"
    )

    CJK_PATTERN = re.compile(
        r"[\u3400-\u4DBF\u4E00-\u9FFF"
        r"\u3040-\u30FF\uAC00-\uD7AF"
        r"\U00020000-\U0002FA1F]"
    )

    def detect_language(
        self,
        text: str
    ) -> SupportedLanguage:

        if self.ARABIC_PATTERN.search(text):
            return "ar"

        return "en"

    def is_valid_response(
        self,
        answer: str,
        expected_language: SupportedLanguage
    ) -> bool:

        if not answer or not answer.strip():
            return False

        if self.CJK_PATTERN.search(answer):
            return False

        if expected_language == "ar":
            return bool(
                self.ARABIC_PATTERN.search(answer)
            )

        return (
            bool(self.LATIN_PATTERN.search(answer))
            and not self.ARABIC_PATTERN.search(answer)
        )

    def get_language_instruction(
        self,
        language: SupportedLanguage
    ) -> str:

        if language == "ar":
            return (
                "The player's question is in Arabic. "
                "Answer in clear Arabic, even if the "
                "question uses a colloquial dialect. "
                "English game terminology may appear "
                "in parentheses when necessary. "
                "Never respond in Chinese or another "
                "unrequested language."
            )

        return (
            "The player's question is in English. "
            "Answer in clear English only. "
            "Never switch to another language."
        )

    def get_fallback_response(
        self,
        language: SupportedLanguage
    ) -> str:

        if language == "ar":
            return (
                "تعذر توليد إجابة مناسبة. "
                "يرجى إعادة صياغة سؤالك عن اللعبة."
            )

        return (
            "Unable to generate a suitable response. "
            "Please rephrase your question about the game."
        )


language_service = LanguageService()
