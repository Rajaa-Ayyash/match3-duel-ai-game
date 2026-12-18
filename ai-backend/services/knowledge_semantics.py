
from copy import deepcopy


SEMANTIC_DEFINITIONS = {

    "GAME_OVERVIEW": (
        "General game introduction and objective.",
        ["game concept", "how to play", "gameplay"],
        ["شو اللعبة", "فكرة اللعبة", "كيف بنلعب"]
    ),

    "BOARD_STRUCTURE": (
        "Board dimensions, layout and tile variety.",
        ["grid", "board size", "rows", "columns"],
        ["حجم اللوحة", "عدد الصفوف", "شبكة اللعب"]
    ),

    "MATCHING_RULES": (
        "Valid matches and permitted tile swaps.",
        ["minimum match", "adjacent tiles", "valid swap"],
        ["مطابقة القطع", "تبديل القطع", "قطع متجاورة"]
    ),

    "DIAGONAL_RULES": (
        "Diagonal matching and diagonal swapping.",
        ["diagonal", "corner to corner", "diagonally"],
        ["قطري", "بالقطر", "بالمائل", "على الزاوية"]
    ),

    "BOARD_RESOLUTION": (
        "Board changes after matches and unavailable moves.",
        ["cascade", "gravity", "refill", "reshuffle"],
        ["نزول القطع", "مطابقات متتالية", "خلط اللوحة",
         "ما في حركات", "قطع جديدة"]
    ),

    "TURN_RULES": (
        "Turn duration and allowed actions per turn.",
        ["turn duration", "action limit", "countdown"],
        ["مدة الدور", "وقت الحركة", "كم حركة بالدور"]
    ),

    "TIMEOUT_RULES": (
        "Consequences of running out of turn time.",
        ["timeout", "time expires", "missed turn"],
        ["خلص الوقت", "انتهى العداد", "راح علي الدور"]
    ),

    "INVALID_SWAP": (
        "Unsuccessful swaps and their effect on the timer.",
        ["invalid swap", "failed match", "timer reset"],
        ["تبديل غلط", "ما زبطت المطابقة",
         "رجوع القطع", "إعادة العداد"]
    ),

    "VICTORY_CONDITIONS": (
        "Winning, losing, forfeiting and round-limit ties.",
        ["win condition", "defeat", "draw",
         "forfeit", "tiebreaker", "round limit"],
        ["الفوز", "الخسارة", "التعادل",
         "انسحاب الخصم", "نهاية الجولات"]
    ),

    "SCORING_RULES": (
        "Score accumulation and its relationship to victory.",
        ["score", "points", "higher score"],
        ["السكور", "النقاط", "مجموع النقاط"]
    ),

    "HEALTH_RULES": (
        "Health purpose, initial value and allowed limits.",
        ["health", "HP", "survival", "maximum health"],
        ["الصحة", "الحياة", "الدم", "الهيلث"]
    ),

    "SHIELD_RULES": (
        "Shield purpose, damage protection and limits.",
        ["shield", "armor", "protection", "shield cap"],
        ["الدرع", "الحماية", "الشيلد", "امتصاص الضرر"]
    ),

    "MANA_RULES": (
        "Mana purpose, acquisition and resource limits.",
        ["mana", "mana capacity", "mana resource"],
        ["المانا", "تجميع المانا", "حد المانا"]
    ),

    "FIRE_EFFECT": (
        "Effect of matching Fire tiles.",
        ["fire", "normal damage", "fire gems"],
        ["النار", "قطع النار", "الضرر العادي", "فاير"]
    ),

    "WATER_EFFECT": (
        "Effect of matching Water tiles.",
        ["water", "water gems", "shield gain"],
        ["الماء", "المي", "قطع الماء", "زيادة الدرع"]
    ),

    "NATURE_EFFECT": (
        "Effect of matching Nature tiles.",
        ["nature", "healing", "health restoration"],
        ["الطبيعة", "العلاج", "استرجاع الصحة", "هيل"]
    ),

    "LIGHTNING_EFFECT": (
        "Effect of matching Lightning tiles.",
        ["lightning", "direct damage", "shield bypass"],
        ["البرق", "الكهرباء", "الضرر المباشر",
         "تجاوز الدرع"]
    ),

    "MAGIC_EFFECT": (
        "Effect of matching Magic tiles.",
        ["magic", "magic gems", "mana gain"],
        ["السحر", "قطع السحر", "زيادة المانا", "ماجيك"]
    ),

    "SPECIAL_ATTACK": (
        "Special attack cost, damage and turn restrictions.",
        ["special attack", "special ability",
         "mana cost", "attack activation"],
        ["الهجوم الخاص", "الضربة الخاصة",
         "سبيشل أتاك", "استهلاك المانا"]
    ),

    "DAMAGE_COMPARISON": (
        "Comparison between Fire and Lightning damage.",
        ["damage comparison", "fire versus lightning",
         "normal versus direct damage"],
        ["الفرق بين النار والبرق",
         "الضرر العادي والمباشر"]
    ),

    "ALL_ELEMENTS": (
        "Overview of all elemental tile effects.",
        ["all elements", "tile effects", "element types"],
        ["أنواع القطع", "كل العناصر", "تأثيرات القطع"]
    )
}


def get_semantic_fact_ids() -> list[str]:

    return list(SEMANTIC_DEFINITIONS.keys())


def get_semantic_metadata(fact_id: str) -> dict:

    if fact_id not in SEMANTIC_DEFINITIONS:

        raise ValueError(
            f"Unknown semantic fact ID: {fact_id}"
        )

    description, english, arabic = (
        SEMANTIC_DEFINITIONS[fact_id]
    )

    return {
        "semantic_description": description,
        "keywords": {
            "en": deepcopy(english),
            "ar": deepcopy(arabic)
        }
    }
