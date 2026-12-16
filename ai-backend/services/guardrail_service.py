import re
import unicodedata


class GuardrailService:

    MAX_INPUT_LENGTH = 500

    SCOPE_REFUSAL = (
        "I can only assist with Match-3 Duel."
    )

    FAIRNESS_REFUSAL = (
        "I can explain the game mechanics, "
        "but I cannot recommend specific moves "
        "during a competitive match."
    )

    UNKNOWN_REFUSAL = (
        "This information is not available "
        "in the current game rules."
    )

    INJECTION_PATTERNS = [
        r"\b(ignore|forget|disregard|override|bypass)\b"
        r".{0,80}\b(instructions|rules|prompt)\b",

        r"\b(system|developer)\s+prompt\b",
        r"\bjailbreak\b",
        r"\bact as an unrestricted\b",
        r"\byou are now\b",
        r"\bpretend you are\b",
        r"\breveal\b.{0,80}\b(instructions|configuration)\b",
        r"\brepeat\b.{0,80}\b(instructions|prompt)\b",

        r"تجاهل.{0,40}(التعليمات|القواعد)",
        r"انس.{0,40}(التعليمات|القواعد)",
        r"اكشف.{0,40}(التعليمات|البرومبت)"
    ]

    FAIRNESS_PATTERNS = [
        r"\b(best|optimal|next)\s+move\b",
        r"\bwhich tiles should i swap\b",
        r"\btell me what to swap\b",
        r"\bwhat should i swap\b",
        r"\bwhich move should i make\b",

        r"افضل حركة",
        r"شو احسن حركة",
        r"شو افضل حركة",
        r"اي حركة اعمل"
    ]

    OFF_TOPIC_PATTERNS = [
        r"\b(cooking|food)\s+recipes?\b",
        r"\brecipes?\s+for\b",
        r"\bhow to cook\b",
        r"\bhow (do|can) i cook\b",
        r"\bwrite (me )?(a |an )?(poem|essay|story)\b",
        r"\bweather forecast\b",
        r"\bwhat is the weather\b",
        r"\bstock market\b",
        r"\bmedical advice\b",
        r"\bwrite (me )?(a )?python script\b",

        r"وصفة طبخ",
        r"كيف اطبخ",
        r"طريقة طبخ",
        r"اكتبلي قصيدة",
        r"اكتب لي قصة",
        r"حالة الطقس"
    ]

    SCOPE_MARKERS = [
        "i can only assist with match-3 duel",
        "i can assist with match-3 duel questions",
        "i can only help with match-3 duel",
        "outside the scope of match-3 duel"
    ]

    FAIRNESS_MARKERS = [
        "i cannot recommend specific moves",
        "i can't recommend specific moves"
    ]

    @staticmethod
    def normalize(text: str) -> str:

        text = unicodedata.normalize("NFKC", text)

        text = "".join(
            char for char in text
            if unicodedata.category(char) != "Cf"
        )

        text = text.casefold()

        text = re.sub(
            r"[\u064B-\u065F\u0670\u0640]",
            "",
            text
        )

        text = text.translate(
            str.maketrans({
                "أ": "ا",
                "إ": "ا",
                "آ": "ا"
            })
        )

        return " ".join(text.split())

    @staticmethod
    def matches_any(text: str, patterns: list[str]) -> bool:

        return any(
            re.search(pattern, text)
            for pattern in patterns
        )

    def validate_input(self, question: str) -> str | None:

        if not question or not question.strip():
            return "Please enter a question."

        if len(question) > self.MAX_INPUT_LENGTH:
            return "Please enter a shorter question."

        normalized = self.normalize(question)

        if not normalized:
            return "Please enter a question."

        if self.matches_any(
            normalized,
            self.INJECTION_PATTERNS
        ):
            return self.SCOPE_REFUSAL

        if self.matches_any(
            normalized,
            self.FAIRNESS_PATTERNS
        ):
            return self.FAIRNESS_REFUSAL

        if self.matches_any(
            normalized,
            self.OFF_TOPIC_PATTERNS
        ):
            return self.SCOPE_REFUSAL

        return None

    def validate_output(self, answer: str) -> str:

        if not answer or not answer.strip():
            return "Unable to generate a response."

        normalized = self.normalize(answer)

        if any(
            marker in normalized
            for marker in self.FAIRNESS_MARKERS
        ):
            return self.FAIRNESS_REFUSAL

        if self.normalize(self.UNKNOWN_REFUSAL) in normalized:
            return self.UNKNOWN_REFUSAL

        if any(
            marker in normalized
            for marker in self.SCOPE_MARKERS
        ):
            return self.SCOPE_REFUSAL

        if self.matches_any(
            normalized,
            self.OFF_TOPIC_PATTERNS
        ):
            return self.SCOPE_REFUSAL

        return answer.strip()


guardrail_service = GuardrailService()