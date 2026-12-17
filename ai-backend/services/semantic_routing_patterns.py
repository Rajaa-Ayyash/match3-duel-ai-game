
ADDITIONAL_INTENT_PATTERNS = {

    "timeout": (
        r"what happens (?:if|when) "
        r"(?:i|a player) (?:run|runs) out of time"
        r"(?: without (?:making a move|playing))?",

        r"what happens (?:if|when) "
        r"(?:the timer|my turn) expires"
        r"(?: before i (?:move|play))?",

        r"(?:do i|does a player) lose "
        r"(?:my|their|the) turn "
        r"(?:if|when) time runs out",

        r"(?:لو|اذا) (?:خلص|انتهى) "
        r"(?:الوقت|العداد|وقت الدور|وقت دوري)"
        r"(?: قبل ما (?:العب|اعمل حركة|ابدل))?"
        r"[, ]+"
        r"(?:شو|ايش|ماذا) "
        r"(?:بصير|بيصير|يحدث)"
        r"(?: بدوري| بالدور| معي)?",

        r"(?:يعني )?(?:لو|اذا) "
        r"(?:خلص|انتهى) دوري "
        r"(?:بدون ما|قبل ما) (?:العب|اعمل حركة)"
        r"[, ]+(?:مين|من) (?:بلعب|بيلعب|يلعب)"
        r"(?: بعدي)?",

        r"(?:شو|ايش) بصير "
        r"(?:لو|اذا) (?:راح علي الدور|خلص العداد)",

        r"(?:لو|اذا) ما لعبت "
        r"(?:قبل ما يخلص الوقت|خلال الوقت)"
        r"[, ]+(?:شو|ايش) بصير"
    ),

    "invalid_swap": (
        r"what happens (?:to the timer|to the countdown) "
        r"after (?:an? )?(?:invalid|unsuccessful|failed) swap",

        r"does (?:an? )?(?:invalid|unsuccessful|failed) "
        r"swap restart (?:the timer|the countdown)",

        r"(?:does|will) (?:the timer|the countdown) "
        r"(?:reset|restart) after "
        r"(?:an? )?(?:invalid|unsuccessful|failed) swap",

        r"(?:لو|اذا) بدلت قطعتين "
        r"وما (?:زبطت|نجحت|صارت) المطابقة"
        r"[, ]+(?:برجع|بيرجع|بنعاد|بينعاد) "
        r"(?:العداد|الوقت)(?: من اول)?",

        r"(?:شو|ايش) بصير "
        r"(?:لو|اذا|لما) ما (?:تزبط|تنجح) المطابقة",

        r"هل (?:التبديل الغلط|التبديل غير الصالح) "
        r"(?:برجع|بيرجع|بعيد|بيعيد|يعيد) "
        r"(?:الوقت|العداد)"
    ),

    "diagonal": (
        r"how (?:can|do) i "
        r"(?:match|swap)(?: tiles)? diagonally",

        r"why (?:can i not|can't i|cant i) "
        r"(?:match|swap)(?: tiles)? diagonally",

        r"كيف (?:بقدر|ممكن) "
        r"(?:اعمل|اسوي) مطابقة قطرية"
        r"(?: باللعبة)?",

        r"كيف (?:بطابق|اطابق|ابدل|ببدل) "
        r"(?:القطع )?(?:قطريا|بالمائل)"
    ),

    "turn": (
        r"can (?:i|a player) "
        r"(?:perform|make|take|do) "
        r"(?:two|multiple|more than one|2) "
        r"(?:actions|moves) "
        r"(?:in (?:a|one|the same) turn|"
        r"before (?:my|their|the) turn ends)",

        r"how many (?:actions|moves) "
        r"(?:can i|can a player) "
        r"(?:make|perform|take) "
        r"(?:in|during) (?:a|one|each) turn",

        r"(?:هل )?(?:بقدر|ممكن) "
        r"(?:اعمل|العب|انفذ) "
        r"(?:حركتين|اكثر من حركة|2 حركات) "
        r"(?:بنفس الدور|بالدور الواحد|في نفس الدور)",

        r"كم حركة (?:بقدر اعمل|مسموح اعمل|مسموحة) "
        r"(?:بالدور|بالدور الواحد|بنفس الدور)"
    ),

    "special_attack": (
        r"can (?:i|a player) "
        r"(?:use|perform|activate) "
        r"(?:a |the )?special attack "
        r"and (?:swap|match)(?: tiles)? "
        r"(?:in|during) (?:the same|one|a single) turn",

        r"can (?:i|a player) "
        r"(?:swap|match)(?: tiles)? "
        r"after (?:using|performing) "
        r"(?:a |the )?special attack "
        r"(?:in the same turn)?",

        r"(?:هل )?(?:بقدر|ممكن) "
        r"(?:استخدم|اعمل|انفذ) "
        r"(?:الهجوم الخاص|special attack) "
        r"و\s*(?:اعمل |انفذ )?"
        r"(?:swap|تبديل|ابدل القطع|اطابق القطع) "
        r"(?:بنفس الدور|في نفس الدور|بالدور نفسه)",

        r"(?:لو|اذا) (?:عملت|استخدمت|نفذت) "
        r"(?:الهجوم الخاص|special attack)"
        r"[, ]+(?:هل )?(?:بقدر|ممكن) "
        r"(?:اعمل |انفذ )?"
        r"(?:swap|تبديل|ابدل القطع|اطابق القطع) "
        r"(?:بنفس الدور|في نفس الدور|بالدور نفسه)",

        r"(?:is|are) (?:a |the )?special attack"
        r"(?:s)? free",

        r"does (?:a |the )?special attack "
        r"(?:require|consume|cost|use) mana",

        r"can i (?:use|perform) "
        r"(?:a |the )?special attack without mana",

        r"هل (?:الهجوم الخاص|special attack) "
        r"(?:مجاني|ببلاش)"
        r"(?: و\s*ما (?:بيحتاج|بحتاج|يحتاج) مانا)?",

        r"هل (?:الهجوم الخاص|special attack) "
        r"(?:بيحتاج|بحتاج|يحتاج|بيستهلك|بستهلك) "
        r"(?:مانا|mana)"
    ),

    "scoring": (
        r"does (?:the )?score "
        r"(?:matter|count) "
        r"(?:more than health|for winning)",

        r"is (?:the )?score more important "
        r"than health (?:for winning|to win)",

        r"(?:هل )?(?:ال\s*)?(?:score|النقاط) "
        r"(?:اهم|اعلى اهمية) من "
        r"(?:ال\s*)?(?:health|الصحة) "
        r"(?:لتحديد الفائز|للفوز)",

        r"هل (?:ال\s*)?(?:score|النقاط) "
        r"(?:بحدد|بيحدد|بتحدد|يحدد) الفائز "
        r"(?:حتى لو|لو) (?:كانت )?"
        r"(?:ال\s*)?(?:health|الصحة) اقل"
    ),

    "board_resolution": (
        r"can the board "
        r"(?:become|get) (?:permanently )?stuck "
        r"without (?:legal|valid|possible) "
        r"(?:swaps|moves)",

        r"what happens (?:if|when) "
        r"(?:the board has no|there are no) "
        r"(?:legal|possible|available) (?:moves|swaps)",

        r"(?:شو|ايش) بصير "
        r"(?:لو|اذا) ما (?:في|ضل) "
        r"(?:اي )?(?:حركات|تبديلات) "
        r"(?:صالحة|ممكنة|متاحة)",

        r"هل ممكن اللوحة "
        r"(?:تعلق|توقف) "
        r"(?:بدون حركات|وما يكون في حركات)"
    )
}



# Explicitly named tile questions.
# Capture the requested entity without guessing
# a similar supported element.

NAMED_TILE_PATTERNS = (
    r"what (?:does|do) (?:the )?"
    r"(?P<element>[a-z]+) tiles? do",

    r"what is (?:the )?effect of (?:the )?"
    r"(?P<element>[a-z]+) tiles?"
    r"(?: on (?:the |my )?opponent)?",

    r"what happens (?:if|when) "
    r"i match (?P<element>[a-z]+) tiles?",

    r"(?:شو|ايش|ما هو) "
    r"(?:تاثير|فايدة|فائدة) "
    r"(?:ال)?(?:قطع|قطعة|بلاطات|بلاطة) "
    r"(?:من )?(?P<element>[\w]+)"
    r"(?: (?:على الخصم|علي|على اللاعب|باللعبة|في اللعبة))?",

    r"(?:شو|ايش) "
    r"(?:بتعمل|بيعمل|بعمل) "
    r"(?:ال)?(?:قطع|قطعة|بلاطات|بلاطة) "
    r"(?:من )?(?P<element>[\w]+)"
    r"(?: (?:على الخصم|باللعبة|في اللعبة))?",

    r"(?:شو|ايش) بصير "
    r"(?:لو|اذا|لما) "
    r"(?:طابقت|بطابق) "
    r"(?:ال)?(?:قطع|قطعة|بلاطات|بلاطة) "
    r"(?:من )?(?P<element>[\w]+)"
)


# Common Arabic adjective forms for existing elements.
# No new game elements are introduced.

ADDITIONAL_ELEMENT_ALIASES = {
    "نارية": "fire",
    "النارية": "fire",
    "ناري": "fire",
    "الناري": "fire",

    "مائية": "water",
    "المائية": "water",
    "مائي": "water",
    "المائي": "water",

    "سحرية": "magic",
    "السحرية": "magic",
    "سحري": "magic",
    "السحري": "magic"
}


# Generic references are not explicit element names.
# Leave these questions to semantic selection.

GENERIC_TILE_REFERENCES = frozenset({
    # English references
    "all",
    "these",
    "those",
    "same",
    "matched",
    "unmatched",
    "special",
    "new",
    "different",
    "other",
    "normal",
    "regular",
    "random",
    "adjacent",
    "selected",
    "remaining",

    # Arabic references
    "كل",
    "هاي",
    "هذه",
    "هذي",
    "تلك",
    "نفس",

    # Arabic descriptive adjectives
    "متطابقة",
    "المتطابقة",

    "خاصة",
    "الخاصة",

    "جديدة",
    "الجديدة",

    "مختلفة",
    "المختلفة",

    "عادية",
    "العادية",

    "عشوائية",
    "العشوائية",

    "متجاورة",
    "المتجاورة",

    "محددة",
    "المحددة",

    "مختارة",
    "المختارة",

    "متبقية",
    "المتبقية",

    "مشابهة",
    "المشابهة",

    "اخرى",
    "الاخرى"
})

# Extended entity recognition for resource-targeted questions.

_RESOURCE_TARGETS = (
    r"(?:mana|health|shield|hp|score|"
    r"المانا|مانا|الصحة|صحة|الدرع|درع|النقاط)"
)

NAMED_TILE_PATTERNS += (
    rf"what is (?:the )?effect of (?:the )?"
    rf"(?P<element>[a-z]+) tiles?"
    rf" on (?:my |the |your )?{_RESOURCE_TARGETS}",

    rf"how (?:do|does) (?:the )?"
    rf"(?P<element>[a-z]+) tiles?"
    rf" affect (?:my |the |your )?{_RESOURCE_TARGETS}",

    rf"(?:شو|ايش|ما هو) "
    rf"(?:تاثير|فايدة|فائدة) "
    rf"(?:ال)?(?:قطع|قطعة|بلاطات|بلاطة) "
    rf"(?:من )?(?P<element>[\w]+)"
    rf" على {_RESOURCE_TARGETS}",

    rf"كيف (?:بتاثر|بياثر|تؤثر|يؤثر) "
    rf"(?:ال)?(?:قطع|قطعة|بلاطات|بلاطة) "
    rf"(?:من )?(?P<element>[\w]+)"
    rf" على {_RESOURCE_TARGETS}",
)
# Live gameplay intent coverage.

ADDITIONAL_INTENT_PATTERNS["all_elements"] = (
    ADDITIONAL_INTENT_PATTERNS.get("all_elements", ())
    + (
        r"what are (?:the )?(?:five|5) (?:tile types|elements)",
        r"(?:list|name) (?:the )?(?:(?:five|5) )?(?:tile types|elements)",
        r"what (?:types|kinds) of tiles are there",
        r"(?:شو|ايش|ما هي) انواع القطع (?:الخمسة|5)",
        r"(?:شو|ايش|ما هي) اسماء القطع",
    )
)

ADDITIONAL_INTENT_PATTERNS["timeout"] += (
    r"(?:شو|ايش|ماذا) (?:بصير|بيصير|يحدث) "
    r"(?:لو|اذا|عندما) (?:خلص|انتهى) "
    r"(?:الوقت|العداد|وقت الدور|وقت دوري) "
    r"(?:وما لعبت|وما عملت حركة|وما بدلت|بدون ما العب)",

    r"what happens (?:if|when) "
    r"(?:time|the timer) runs out "
    r"(?:before i move|before i play|without making a move)",
)

ADDITIONAL_INTENT_PATTERNS["victory"] = (
    ADDITIONAL_INTENT_PATTERNS.get("victory", ())
    + (
        r"(?:شو|ايش|ماذا) (?:بصير|بيصير|يحدث) "
        r"(?:لو|اذا) (?:تعادلنا|تساوينا) "
        r"(?:بالصحة|في الصحة) "
        r"(?:والدرع|وبالدرع|وفي الدرع)",

        r"what happens (?:if|when) "
        r"(?:both players|we) "
        r"(?:have equal|have the same|tie in) "
        r"health and shield",

        r"which defensive resource is compared "
        r"when both players finish with equal health",

        r"what is the tie[ -]?breaker",
    )
)