
import re

from services.knowledge_answer_service import (
    knowledge_answer_service as answers
)

from services.language_service import language_service

from services.text_normalization_service import (
    text_normalization_service
)

from services.semantic_routing_patterns import (
    ADDITIONAL_INTENT_PATTERNS,
    ADDITIONAL_ELEMENT_ALIASES,
    NAMED_TILE_PATTERNS,
    GENERIC_TILE_REFERENCES
)


class KnowledgeRouter:

    INTENT_PATTERNS = {

        "overview": (
            r"what is (?:match-?3 duel|this game|the game)",
            r"explain (?:the game|match-?3 duel)",
            r"how (?:do i|to) play(?: the game)?",
            r"(?:شو|ايش|ما هي) (?:هاي )?اللعبة",
            r"(?:اشرحلي|اشرح لي|اشرح) اللعبة",
            r"كيف (?:بلعب|العب)(?: اللعبة)?"
        ),

        "board": (
            r"what is the board size",
            r"how (?:big|large) is the board",
            r"how many (?:rows|columns|tile types) "
            r"(?:are there|does the board have)",
            r"(?:شو|كم|ما هو) حجم (?:لوحة اللعب|اللوحة)",
            r"كم عدد (?:الصفوف|الاعمدة|انواع القطع)"
        ),

        "matching": (
            r"how (?:does matching work|do i match tiles)",
            r"what are the matching rules",
            r"how many tiles (?:do i need|must i match)"
            r"(?: to match)?",
            r"كيف (?:بطابق|اطابق) القطع",
            r"(?:شو|ايش|ما هي) قواعد المطابقة",
            r"كم قطعة لازم (?:اطابق|اجمع)"
        ),

        "diagonal": (
            r"can i (?:match|swap) tiles diagonally",
            r"is diagonal (?:matching|swapping) allowed",
            r"can i (?:match|swap) diagonally",
            r"(?:هل |بقدر |ممكن )?"
            r"(?:اطابق|بطابق|ابدل|ببدل)"
            r"(?: القطع)? (?:قطريا|بشكل قطري|بالمائل)",
            r"هل (?:المطابقة|التبديل) القطري"
            r"(?:ة)? مسموح(?:ة)?"
        ),

        "turn": (
            r"how long (?:is|does) (?:a|each|my) turn"
            r"(?: last)?",
            r"how many seconds (?:do i have|per turn)",
            r"what are the turn rules",
            r"كم (?:مدة|وقت) الدور",
            r"كم ثانية (?:عندي|بالدور|لكل دور)",
            r"كم (?:بستمر|بيستمر) الدور"
        ),

        "timeout": (
            r"what happens (?:if|when) "
            r"(?:i run out of time|"
            r"my turn expires|"
            r"the timer runs out|"
            r"time runs out)",
            r"what happens (?:on|during) a timeout",
            r"(?:شو|ايش|ماذا) (?:بصير|بيصير|يحدث) "
            r"(?:اذا|لو|عندما) "
            r"(?:خلص|انتهى) (?:الوقت|وقت دوري|وقت الدور)"
        ),

        "invalid_swap": (
            r"what happens (?:if i make|after) "
            r"an invalid swap",
            r"does an invalid swap reset the timer",
            r"(?:شو|ايش|ماذا) (?:بصير|يحدث) "
            r"(?:اذا|لو) (?:عملت|نفذت) "
            r"تبديل (?:غلط|غير صالح)"
        ),

        "victory": (
            r"how (?:do i|can i|to) win"
            r"(?: the game| the match)?",
            r"what are the victory conditions",
            r"how is the winner determined",
            r"how does a match end",
            r"كيف (?:بفوز|افوز)(?: باللعبة| بالمباراة)?",
            r"(?:شو|ايش|ما هي) شروط الفوز",
            r"كيف (?:بنحدد|يتم تحديد) الفائز",
            r"متى (?:بتنتهي|تنتهي) المباراة"
        ),

        "special_attack": (
            r"what is (?:a|the) special attack",
            r"how (?:do i use|does) "
            r"(?:the )?special attack(?: work)?",
            r"how much mana does "
            r"(?:the )?special attack cost",
            r"how much damage does "
            r"(?:the )?special attack deal",
            r"does (?:the )?special attack bypass shield",
            r"(?:شو|ايش|ما هو|شو يعني) الهجوم الخاص",
            r"كيف (?:بستخدم|استخدم|بعمل|اعمل) "
            r"(?:ال)?هجوم الخاص",
            r"كيف (?:بشتغل|يعمل) الهجوم الخاص",
            r"كم (?:مانا|mana) "
            r"(?:بحتاج|بيحتاج|يحتاج) الهجوم الخاص",
            r"كم ضرر (?:بعمل|بيعمل|يسبب) الهجوم الخاص",
            r"هل الهجوم الخاص يتجاوز الدرع"
        ),

        "all_elements": (
            r"what are (?:the )?(?:tile types|elements)",
            r"explain (?:all )?(?:tiles|elements)",
            r"what do (?:all )?(?:the )?tiles do",
            r"(?:شو|ايش|ما هي) انواع القطع",
            r"(?:شو|ايش|ما هي) العناصر",
            r"(?:اشرحلي|اشرح لي|اشرح) "
            r"(?:العناصر|انواع القطع|كل القطع)"
        ),

        "damage_comparison": (
            r"what is the difference between "
            r"(?:fire and lightning|"
            r"lightning and fire|"
            r"normal and direct damage|"
            r"direct and normal damage)",
            r"(?:شو|ايش|ما هو) الفرق بين "
            r"(?:النار والبرق|البرق والنار|"
            r"الضرر العادي والمباشر|"
            r"الضرر العادي والضرر المباشر|"
            r"fire and lightning|fire و\s*lightning)"
        ),

        "scoring": (
            r"how (?:does scoring work|do i earn points)",
            r"does (?:the )?score determine the winner",
            r"how are points calculated",
            r"كيف (?:بتنحسب|تنحسب|تحسب) النقاط",
            r"هل النقاط (?:بتحدد|تحدد) الفائز",
            r"(?:شو|ايش) فايدة النقاط"
        ),

        "board_resolution": (
            r"what happens after (?:a match|matching tiles)",
            r"how do cascades work",
            r"what happens (?:if|when) "
            r"there are no valid moves",
            r"what is a cascade",
            r"(?:شو|ايش|ماذا) (?:بصير|يحدث) "
            r"بعد المطابقة",
            r"كيف (?:بتشتغل|تعمل) المطابقات المتتالية",
            r"(?:شو|ايش|ما هي) المطابقات المتتالية",
            r"شو بصير اذا ما في حركات صالحة"
        )
    }

    RESOURCE_ALIASES = {
        "health": "health",
        "صحة": "health",
        "الصحة": "health",

        "shield": "shield",
        "درع": "shield",
        "الدرع": "shield",

        "mana": "mana",
        "مانا": "mana",
        "المانا": "mana"
    }

    ELEMENT_ALIASES = {
        "fire": "fire",
        "نار": "fire",
        "النار": "fire",

        "water": "water",
        "ماء": "water",
        "الماء": "water",

        "nature": "nature",
        "طبيعة": "nature",
        "الطبيعة": "nature",

        "lightning": "lightning",
        "برق": "lightning",
        "البرق": "lightning",

        "magic": "magic",
        "سحر": "magic",
        "السحر": "magic",

        **ADDITIONAL_ELEMENT_ALIASES
    }

    def normalize(self, question: str) -> str:

        normalized = text_normalization_service.normalize(
            question
        )

        return normalized.rstrip("?!., ").strip()

    def detect_intent(
        self,
        question: str
    ) -> tuple[str, str | None] | None:

        question = self.normalize(question)

        if not question:
            return None

        # 1. Existing and expanded general intents.

        for intent, patterns in self.INTENT_PATTERNS.items():

            expanded_patterns = (
                patterns
                + ADDITIONAL_INTENT_PATTERNS.get(
                    intent,
                    ()
                )
            )

            for pattern in expanded_patterns:

                if re.fullmatch(pattern, question):
                    return intent, None

        # 2. Resource-specific questions.

        resource_names = "|".join(
            re.escape(name)
            for name in self.RESOURCE_ALIASES
        )

        resource_pattern = rf"({resource_names})"

        resource_patterns = (
            rf"what is {resource_pattern}",
            rf"what does {resource_pattern} do",
            rf"what is the maximum {resource_pattern}",
            rf"what is the initial {resource_pattern}",

            rf"how (?:do i|can i) (?:gain|get|restore) "
            rf"{resource_pattern}",

            rf"(?:شو يعني|ايش يعني|ما هي|ما هو|شو|ايش) "
            rf"{resource_pattern}",

            rf"(?:شو|ايش|ما هي) "
            rf"(?:فايدة|فائدة) {resource_pattern}",

            rf"كم (?:الحد الاقصى|الماكس) "
            rf"(?:من |ل)?{resource_pattern}",

            rf"كيف (?:بزيد|ازيد|بجمع|اجمع) "
            rf"{resource_pattern}"
        )

        for pattern in resource_patterns:

            match = re.fullmatch(pattern, question)

            if match:

                resource = self.RESOURCE_ALIASES[
                    match.group(1)
                ]

                return "resource", resource

        # 3. Supported element-specific questions.

        element_names = "|".join(
            re.escape(name)
            for name in self.ELEMENT_ALIASES
        )

        element_pattern = rf"({element_names})"

        element_patterns = (
            rf"what (?:does|do) (?:the )?"
            rf"{element_pattern} tiles? do",

            rf"what is (?:the effect of )?"
            rf"(?:the )?{element_pattern} tile",

            rf"how does {element_pattern} work",

            rf"(?:شو|ايش) "
            rf"(?:بتعمل|بيعمل|بعمل) "
            rf"(?:قطع|قطعة) (?:من )?{element_pattern}",

            rf"(?:شو|ايش|ما هو) "
            rf"تاثير (?:قطع|قطعة) {element_pattern}",

            rf"(?:شو|ايش) فايدة "
            rf"(?:قطع|قطعة) {element_pattern}",

            rf"(?:شو|ايش) (?:بتعمل|بيعمل) "
            rf"{element_pattern}"
        )

        for pattern in element_patterns:

            match = re.fullmatch(pattern, question)

            if match:

                element = self.ELEMENT_ALIASES[
                    match.group(1)
                ]

                return "element", element

        # 4. Explicitly named supported or unknown tiles.

        for pattern in NAMED_TILE_PATTERNS:

            match = re.fullmatch(pattern, question)

            if not match:
                continue

            entity = match.group("element")

            if entity in GENERIC_TILE_REFERENCES:
                return None

            element = self.ELEMENT_ALIASES.get(
                entity,
                entity
            )

            return "element", element

        # 5. Unresolved questions proceed to semantic selection.

        return None

    def try_answer(self, question: str) -> str | None:

        language = language_service.detect_language(
            question
        )

        detected = self.detect_intent(question)

        if detected is None:
            return None

        intent, entity = detected

        handlers = {
            "overview": answers.get_overview,
            "board": answers.get_board_rules,
            "matching": answers.get_matching_rules,
            "diagonal": answers.get_diagonal_rules,
            "turn": answers.get_turn_rules,
            "timeout": answers.get_timeout_rules,
            "invalid_swap": answers.get_invalid_swap_rules,
            "victory": answers.get_victory_conditions,
            "special_attack": answers.get_special_attack,
            "all_elements": answers.get_all_elements,
            "damage_comparison": answers.get_damage_comparison,
            "scoring": answers.get_scoring_rules,
            "board_resolution": answers.get_board_resolution
        }

        if intent == "resource" and entity is not None:

            return answers.get_resource(
                entity,
                language
            )

        if intent == "element" and entity is not None:

            if entity not in self.ELEMENT_ALIASES.values():

                return answers.get_unknown_answer(
                    language
                )

            return answers.get_element_effect(
                entity,
                language
            )

        handler = handlers.get(intent)

        if handler is None:
            return None

        return handler(language)


knowledge_router = KnowledgeRouter()

