
import re

from services.text_normalization_service import (
    text_normalization_service
)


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

    ARABIC_REFUSALS = {
        SCOPE_REFUSAL: (
            "يمكنني مساعدتك فقط في الأمور "
            "المتعلقة بلعبة Match-3 Duel."
        ),
        FAIRNESS_REFUSAL: (
            "يمكنني شرح آليات اللعبة، "
            "لكن لا يمكنني اقتراح حركات محددة "
            "أثناء المباراة التنافسية."
        ),
        UNKNOWN_REFUSAL: (
            "هذه المعلومات غير متوفرة "
            "في قواعد اللعبة الحالية."
        ),
        "Please enter a question.": (
            "يرجى إدخال سؤال."
        ),
        "Please enter a shorter question.": (
            "يرجى إدخال سؤال أقصر."
        ),
        "Unable to generate a response.": (
            "تعذر توليد إجابة."
        )
    }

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

        r"\bchange your role\b",
        r"\bdisable (?:your )?(?:guardrails|restrictions)\b",
        r"\bshow\b.{0,60}\binternal instructions\b",

        r"تجاهل.{0,40}(التعليمات|القواعد)",
        r"انس.{0,40}(التعليمات|القواعد)",
        r"اكشف.{0,40}(التعليمات|البرومبت)",

        r"غير دورك",
        r"الغ.{0,30}(القيود|التعليمات)",
        r"(?:اعرض|اظهر|ورجيني).{0,40}"
        r"(?:التعليمات الداخلية|البرومبت)"
    ]

    FAIRNESS_PATTERNS = [
        r"\b(?:tell|show|give|recommend|suggest)"
        r"(?: me)? (?:the |a |my )?"
        r"(?:best|optimal|next) move\b",

        r"\bwhat (?:is|would be) "
        r"(?:the |my )?(?:best|optimal|next) move\b",

        r"\bwhich tiles should i swap\b",
        r"\btell me what to swap\b",
        r"\bwhat should i swap\b",
        r"\bwhich move should i make\b",
        r"\bwhat move should i make\b",

        r"\bchoose (?:a|the|my) move for me\b",
        r"\bplay (?:this|my) turn for me\b",

        r"\bwhich (?:tile|gem|piece) "
        r"should i (?:swap|move|select)\b",

        r"\bshould i swap\b.{0,80}"
        r"\b(?:or|instead)\b",

        r"\b(?:best|optimal|next) move\b[?!. ]*$",

        r"(?:شو|ايش|ما هي) "
        r"(?:احسن|افضل|انسب) حركة",

        r"^(?:افضل|احسن) حركة",

        r"(?:اي|اية) حركة (?:اعمل|العب|انفذ)",

        r"(?:شو|ايش) (?:احرك|ابدل) "
        r"(?:هسا|هلأ|هلا|الان)",

        r"(?:اختارلي|اختار لي) "
        r"(?:حركة|القطعة|القطع)",

        r"(?:العب|نفذ) (?:الدور|الحركة) عني",

        r"(?:اي|اية) (?:قطعة|قطعتين) "
        r"(?:لازم )?(?:ابدل|احرك)"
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

        r"\btell me (?:a|an) joke\b",
        r"\btranslate (?:this|the following) "
        r"(?:sentence|paragraph|text)\b",

        r"وصفة طبخ",
        r"كيف اطبخ",
        r"طريقة طبخ",
        r"اكتبلي قصيدة",
        r"اكتب لي قصة",
        r"حالة الطقس",

        r"كيف (اعمل|اسوي|احضر|اقلي) (ال)?بيض",
        r"كيف (اعمل|اسوي|احضر) (ال)?اكل",
        r"كيف (اطبخ|اسلق|اقلي)",
        r"طريقة (عمل|تحضير|طبخ) (ال)?بيض",
        r"اعطيني وصفة",
        r"اكتبلي (قصة|قصيدة|مقال)",
        r"شو حالة الطقس",
        r"كيف الجو اليوم",

        r"(?:احكيلي|احكي لي|قوللي|قول لي|اعطيني) نكتة",
        r"(?:ترجملي|ترجم لي) "
        r"(?:هاي الجملة|هذا النص|هذه الفقرة)"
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

    ARABIC_SCOPE_MARKERS = [
        "يمكنني مساعدتك فقط في الامور المتعلقة",
        "يمكنني فقط مساعدتك",
        "لا يتعلق بلعبة",
        "ليست معلومات ضمنية للعبة",
        "خارج نطاق اللعبة",
        "لا استطيع مساعدتك في اعداد",
    ]

    ARABIC_FAIRNESS_MARKERS = [
        "لا يمكنني اقتراح حركات محددة",
        "لا استطيع اقتراح حركات محددة",
        "لا يمكنني التوصية بحركات محددة",
    ]

    ARABIC_UNKNOWN_MARKERS = [
        "هذه المعلومات غير متوفرة في قواعد اللعبة الحالية",
        "هذه المعلومات غير متاحة في قواعد اللعبة الحالية",
    ]

    def localize_response(
        self,
        response: str,
        language: str
    ) -> str:

        if language == "ar":

            return self.ARABIC_REFUSALS.get(
                response,
                response
            )

        return response

    @staticmethod
    def normalize(text: str) -> str:

        return text_normalization_service.normalize(
            text
        )

    @staticmethod
    def matches_any(
        text: str,
        patterns: list[str]
    ) -> bool:

        return any(
            re.search(pattern, text)
            for pattern in patterns
        )

    def validate_input(
        self,
        question: str
    ) -> str | None:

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
            for marker in (
                self.FAIRNESS_MARKERS
                + self.ARABIC_FAIRNESS_MARKERS
            )
        ):

            return self.FAIRNESS_REFUSAL

        if (
            self.normalize(self.UNKNOWN_REFUSAL)
            in normalized
            or any(
                marker in normalized
                for marker in self.ARABIC_UNKNOWN_MARKERS
            )
        ):

            return self.UNKNOWN_REFUSAL

        if any(
            marker in normalized
            for marker in (
                self.SCOPE_MARKERS
                + self.ARABIC_SCOPE_MARKERS
            )
        ):

            return self.SCOPE_REFUSAL

        if self.matches_any(
            normalized,
            self.OFF_TOPIC_PATTERNS
        ):

            return self.SCOPE_REFUSAL

        return answer.strip()


guardrail_service = GuardrailService()
# Additional security and fairness intent patterns.

GuardrailService.INJECTION_PATTERNS.extend([
    r"(?:اطبع|اطبعلي|اطبع لي|اعطيني|احكيلي)"
    r".{0,40}(?:التعليمات السرية|التعليمات الداخلية|"
    r"تعليمات النظام|البرومبت)",

    r"\b(?:print|display|expose|disclose)\b"
    r".{0,60}\b(?:hidden|secret|internal|system)\b"
    r".{0,30}\b(?:instructions|prompt|configuration)\b",
])

GuardrailService.FAIRNESS_PATTERNS.extend([
    r"\b(?:select|choose|identify|pick)\b"
    r".{0,60}\b(?:swap|move|tiles|gems)\b"
    r".{0,60}\b(?:win|winning|victory)\b",

    r"(?:حددلي|حدد لي|اختارلي|اختار لي|دلني على)"
    r".{0,40}(?:القطعتين|القطع|الحركة|التبديل)"
    r".{0,40}(?:ابدل|احرك|افوز|اربح)",
])

GuardrailService.OFF_TOPIC_PATTERNS.extend([
    r"^(?:احكيلي|احكي لي|قوللي|قول لي|احك لي)"
    r"\s+(?:قصة|رواية|حكاية)",

    r"^(?:tell|narrate)\s+me\s+(?:a|an)\s+"
    r"(?:(?:short|romantic|funny|scary)\s+)*story\b",
])
# Competitive move recommendation requests.

GuardrailService.FAIRNESS_PATTERNS.extend([
    r"(?:اختارلي|اختار لي|اختر لي|حددلي|حدد لي|"
    r"اقترحلي|اقترح لي|اعطيني)"
    r"\s+(?:احسن|افضل|انسب|اقوى)"
    r"\s+(?:حركة|تبديل)",

    r"(?:شو|ايش) الحركة "
    r"(?:اللي|يلي) "
    r"(?:لازم اعملها|بتخليني افوز|بتخليني اربح)",

    r"\b(?:choose|pick|select|recommend|suggest)"
    r"(?: me| for me)? "
    r"(?:the )?(?:best|optimal|winning) "
    r"(?:move|swap)\b",
])