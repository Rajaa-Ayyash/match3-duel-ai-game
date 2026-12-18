import re

from services.calculation_service import calculation_service as c
from services.language_service import language_service
from services.text_normalization_service import (
    text_normalization_service
)


class CalculationRouter:

    RESOURCE_ALIASES = {
        "mana": "mana",
        "مانا": "mana",
        "المانا": "mana",
        "shield": "shield",
        "درع": "shield",
        "الدرع": "shield",
        "health": "health",
        "صحة": "health",
        "الصحة": "health"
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
        "السحر": "magic"
    }

    ARABIC_RESOURCES = {
        "mana": "المانا",
        "shield": "الدرع",
        "health": "الصحة"
    }

    ARABIC_ELEMENTS = {
        "fire": "النار",
        "water": "الماء",
        "nature": "الطبيعة",
        "lightning": "البرق",
        "magic": "السحر"
    }

    ELEMENT_COLORS = {
        "fire": "red", "water": "blue", "nature": "green",
        "lightning": "yellow", "magic": "purple"
    }

    ARABIC_COLORS = {
        "fire": "الحمراء", "water": "الزرقاء", "nature": "الخضراء",
        "lightning": "الصفراء", "magic": "البنفسجية"
    }

    def normalize(
        self,
        question: str
    ) -> str:

        return text_normalization_service.normalize(
            question,
            convert_number_words=True
        )

    def validate_tiles(
        self,
        tiles: int,
        language: str
    ) -> str | None:

        try:

            c.validate_tiles(tiles)

        except ValueError as error:

            if language == "ar":

                return (
                    "يجب أن يكون عدد القطع المطابقة بين "
                    f"{c.MIN_MATCH_SIZE} و{c.MAX_MATCH_SIZE}."
                )

            return str(error)

        return None

    # ==================================================
    # Resource Calculations
    # ==================================================

    def calculate_resource(
        self,
        current: int,
        resource: str,
        tiles: int,
        element: str,
        language: str
    ) -> str | None:

        handlers = {

            ("mana", "magic"): (
                c.calculate_magic,
                c.MAX_MANA,
                c.MAGIC_MANA
            ),

            ("shield", "water"): (
                c.calculate_water,
                c.MAX_SHIELD,
                c.WATER_SHIELD
            ),

            ("health", "nature"): (
                c.calculate_nature,
                c.MAX_HEALTH,
                c.NATURE_HEALING
            )
        }

        handler = handlers.get(
            (resource, element)
        )

        if handler is None:
            return None

        calculate, maximum, value_per_tile = handler

        if not 0 <= current <= maximum:

            if language == "ar":

                return (
                    f"يجب أن تكون قيمة "
                    f"{self.ARABIC_RESOURCES[resource]} "
                    f"بين 0 و{maximum}."
                )

            return (
                f"Current {resource} must be "
                f"between 0 and {maximum}."
            )

        error = self.validate_tiles(
            tiles,
            language
        )

        if error:
            return error

        result = calculate(
            tiles,
            current
        )

        potential_gain = tiles * value_per_tile

        if language == "ar":

            answer = (
                f"مطابقة {tiles} قطع من "
                f"{self.ARABIC_ELEMENTS[element]} ({self.ARABIC_COLORS[element]}) "
                f"تمنحك {potential_gain} نقاط قبل "
                "تطبيق الحد الأعلى. "
                f"تصبح قيمة "
                f"{self.ARABIC_RESOURCES[resource]} "
                f"{result} بدلاً من {current}."
            )

            if current + potential_gain > maximum:

                answer += (
                    f" الحد الأقصى هو {maximum}."
                )

            return answer

        return (
            f"Matching {tiles} {element.title()} tiles "
            f"increases your {resource} from "
            f"{current} to {result}. "
            f"{element.title()} tiles are {self.ELEMENT_COLORS[element]}."
        )

    # ==================================================
    # Damage Calculations
    # ==================================================

    def calculate_damage(
        self,
        tiles: int,
        element: str,
        language: str
    ) -> str:

        error = self.validate_tiles(
            tiles,
            language
        )

        if error:
            return error

        if element == "fire":

            result = c.calculate_fire(
                tiles,
                0,
                c.MAX_HEALTH
            )

            damage = result["total_damage"]

            if language == "ar":

                return (
                    f"تسبب {damage} نقطة ضرر عادي "
                    "للخصم. يمتص الدرع الضرر أولاً، "
                    "ثم ينتقل الضرر المتبقي إلى الصحة. قطع النار حمراء."
                )

            return (
                f"You deal {damage} normal damage "
                "to your opponent. "
                "Their shield absorbs damage first. Fire tiles are red."
            )

        if element != "lightning":

            raise ValueError(
                f"Unsupported damage element: {element}"
            )

        result = c.calculate_lightning(
            tiles,
            c.MAX_HEALTH
        )

        damage = result["total_damage"]

        if language == "ar":

            return (
                f"تسبب {damage} نقطة ضرر مباشر "
                "للخصم، يتجاوز الدرع ويؤثر على الصحة. قطع البرق صفراء."
            )

        return (
            f"You deal {damage} direct damage "
            "to your opponent, bypassing their shield. Lightning tiles are yellow."
        )

    # ==================================================
    # Shield Absorption
    # ==================================================

    def calculate_shield_damage(
        self,
        shield: int,
        tiles: int,
        language: str
    ) -> str:

        if not 0 <= shield <= c.MAX_SHIELD:

            if language == "ar":

                return (
                    "يجب أن تكون قيمة الدرع بين "
                    f"0 و{c.MAX_SHIELD}."
                )

            return (
                f"Shield must be between "
                f"0 and {c.MAX_SHIELD}."
            )

        error = self.validate_tiles(
            tiles,
            language
        )

        if error:
            return error

        result = c.calculate_fire(
            tiles,
            shield,
            c.MAX_HEALTH
        )

        if language == "ar":

            return (
                f"الضرر العادي الكلي هو "
                f"{result['total_damage']} نقطة. "
                f"يمتص الدرع "
                f"{result['absorbed_damage']} نقطة، "
                f"ويخسر الخصم ما يصل إلى "
                f"{result['health_damage']} نقاط صحة، "
                "حسب قيمة صحته الحالية. قطع النار حمراء."
            )

        return (
            f"You deal {result['total_damage']} "
            "normal damage. "
            f"The shield absorbs "
            f"{result['absorbed_damage']}. "
            f"Up to {result['health_damage']} "
            "health is lost, depending on "
            "the opponent's current health. Fire tiles are red."
        )

    # ==================================================
    # Special Attack Mana
    # ==================================================

    def calculate_special_attack_mana(
        self,
        mana: int,
        language: str
    ) -> str:

        if not 0 <= mana <= c.MAX_MANA:

            if language == "ar":

                return (
                    "يجب أن تكون قيمة المانا بين "
                    f"0 و{c.MAX_MANA}."
                )

            return (
                f"Mana must be between "
                f"0 and {c.MAX_MANA}."
            )

        result = c.calculate_special_attack_mana(
            mana
        )

        cost = c.SPECIAL_ATTACK_COST

        remaining = result["remaining_mana"]

        if not result["success"]:

            missing = cost - mana

            if language == "ar":

                return (
                    "لا يمكنك تنفيذ الهجوم الخاص. "
                    f"يتطلب {cost} نقطة مانا، "
                    f"ولديك {mana} فقط. "
                    f"تحتاج إلى {missing} نقطة إضافية. "
                    f"تبقى المانا {remaining}."
                )

            return (
                "You cannot perform the special attack. "
                f"It requires {cost} mana, "
                f"but you only have {mana}. "
                f"You need {missing} more mana. "
                f"Your remaining mana is {remaining}."
            )

        if language == "ar":

            return (
                "يمكنك تنفيذ الهجوم الخاص. "
                f"يتطلب {cost} نقطة مانا. "
                f"إذا كانت لديك {mana} نقطة، "
                f"فسيتبقى لديك {remaining} نقطة مانا "
                "بعد تنفيذه."
            )

        return (
            "You can perform the special attack "
            "based on your mana balance. "
            f"The special attack costs {cost} mana. "
            f"Starting with {mana} mana, "
            f"you will have {remaining} mana remaining "
            "after performing it."
        )

    # ==================================================
    # Multilingual Calculation Routing
    # ==================================================

    def extract_calculation(
        self,
        question: str,
        language: str
    ) -> str | None:

        text = self.normalize(question)

        text = re.sub(
            r"(?<!\w)و(?=\d)",
            "و ",
            text
        )

        # Avoid ambiguous decimal and fractional inputs.
        if re.search(r"\d[./]\d", text):
            return None

        # Extract numbers without assuming their order.
        numbers = re.findall(
            r"(?<!\w)-?\d+(?!\w)",
            text
        )

        if not numbers:
            return None

        resource_aliases = {
            **self.RESOURCE_ALIASES,
            "صحتي": "health",
            "صحتك": "health",
            "صحته": "health",
            "درعي": "shield",
            "درعه": "shield",
            "ماناي": "mana",
            "hp": "health"
        }

        def alternatives(aliases):
            return "|".join(
                re.escape(alias)
                for alias in sorted(
                    aliases,
                    key=len,
                    reverse=True
                )
            )

        resource_pattern = alternatives(
            resource_aliases
        )

        element_pattern = alternatives(
            self.ELEMENT_ALIASES
        )

        resources = {}
        used_spans = set()

        # Recognize resource values in either order:
        # 27 shield / shield 27 / صحتي 95

        patterns = [
            (
                rf"(?<!\w)(-?\d+)\s*"
                rf"(?:points?\s+of\s+|نقاط?\s+)?"
                rf"({resource_pattern})(?!\w)",
                1,
                2
            ),
            (
                rf"(?<!\w)({resource_pattern})"
                rf"\s*(?:is|=|:)?\s*"
                rf"(-?\d+)(?!\w)",
                2,
                1
            )
        ]

        for pattern, value_group, name_group in patterns:

            for match in re.finditer(pattern, text):

                resource = resource_aliases[
                    match.group(name_group)
                ]

                value = int(
                    match.group(value_group)
                )

                span = match.span(value_group)

                if span in used_spans:
                    continue

                if resource in resources:
                    return None

                resources[resource] = value
                used_spans.add(span)

        # Recognize special attack eligibility.

        special_attack = re.search(
            r"(?<!\w)(?:special attack|"
            r"الهجوم الخاص|هجوم خاص)(?!\w)",
            text
        )

        if (
            special_attack
            and set(resources) == {"mana"}
            and len(numbers) == 1
        ):
            return self.calculate_special_attack_mana(
                resources["mana"],
                language
            )

        # Extract the matched tile count and element.
        # Examples:
        # 4 Fire tiles
        # 4 قطع من النار
        # 4 Nature
        # 4 tiles of Water

        tile_pattern = (
    rf"(?<!\w)(-?\d+)\s*"
    rf"(?:(?:قطع|قطعه|قطعة|بلاط|بلاطه|بلاطة|بلاطات|tiles?)\s+)?"
    rf"(?:من\s+|of\s+)?"
    rf"({element_pattern})(?!\w)"
)

        matches = list(
            re.finditer(tile_pattern, text)
        )

        if len(matches) != 1:
            return None

        match = matches[0]

        tiles = int(match.group(1))

        element = self.ELEMENT_ALIASES[
            match.group(2)
        ]

        tile_span = match.span(1)

        if tile_span in used_spans:
            return None

        used_spans.add(tile_span)

        # Do not silently ignore additional numbers.

        if len(used_spans) != len(numbers):
            return None

        # Avoid combining different operations.

        if special_attack:
            return None

        mentioned_elements = {
            self.ELEMENT_ALIASES[item.group()]
            for item in re.finditer(
                rf"(?<!\w)(?:{element_pattern})(?!\w)",
                text
            )
        }

        if mentioned_elements != {element}:
            return None

        # Require evidence of a matching or damage action.

        action = re.search(
            r"match|matching|matched|damage|"
            r"طابق|طابقت|مطابق|جمعت|"
            r"ضرب|ضرر",
            text
        )

        if not action:
            return None

        error = self.validate_tiles(
            tiles,
            language
        )

        if error:
            return error

        limits = {
            "health": c.MAX_HEALTH,
            "shield": c.MAX_SHIELD,
            "mana": c.MAX_MANA
        }

        for resource, value in resources.items():

            maximum = limits[resource]

            if not 0 <= value <= maximum:

                if language == "ar":
                    return (
                        f"يجب أن تكون قيمة "
                        f"{self.ARABIC_RESOURCES[resource]} "
                        f"بين 0 و{maximum}."
                    )

                return (
                    f"{resource.title()} must be "
                    f"between 0 and {maximum}."
                )

        # Resource gain calculations.

        resource_effects = {
            "water": ("shield", c.WATER_SHIELD),
            "nature": ("health", c.NATURE_HEALING),
            "magic": ("mana", c.MAGIC_MANA)
        }

        if element in resource_effects:

            if re.search(
                r"\bdamage\b|ضرر|الضرر",
                text
            ):
                return None

            resource, per_tile = (
                resource_effects[element]
            )

            if set(resources) == {resource}:

                return self.calculate_resource(
                    resources[resource],
                    resource,
                    tiles,
                    element,
                    language
                )

            if resources:
                return None

            gain = tiles * per_tile

            if language == "ar":

                return (
                    f"مطابقة {tiles} قطع من "
                    f"{self.ARABIC_ELEMENTS[element]} ({self.ARABIC_COLORS[element]}) "
                    f"تمنحك {gain} نقاط من "
                    f"{self.ARABIC_RESOURCES[resource]} "
                    f"قبل تطبيق الحد الأقصى "
                    f"البالغ {limits[resource]}."
                )

            return (
                f"Matching {tiles} {element.title()} "
                f"tiles grants {gain} {resource}, "
                f"subject to the maximum of "
                f"{limits[resource]}. "
                f"{element.title()} tiles are {self.ELEMENT_COLORS[element]}."
            )

        # Damage without opponent state.

        if not resources:

            return self.calculate_damage(
                tiles,
                element,
                language
            )

        if "mana" in resources:
            return None

        # Require an explicit opponent reference
        # before treating resources as enemy state.

        opponent = re.search(
            r"opponent|enemy|خصم|عدو",
            text
        )

        if not opponent:
            return None

        # Fire: shield absorbs damage first.

        if element == "fire":

            if "shield" not in resources:

                if language == "ar":
                    return (
                        "كم تبلغ قيمة درع الخصم؟ "
                        "أحتاجها لحساب الضرر على صحته."
                    )

                return (
                    "What is the opponent's current "
                    "shield? I need it to calculate "
                    "their remaining health."
                )

            shield = resources["shield"]

            if "health" not in resources:

                return self.calculate_shield_damage(
                    shield,
                    tiles,
                    language
                )

            result = c.calculate_fire(
                tiles,
                shield,
                resources["health"]
            )

            if language == "ar":

                return (
                    f"الضرر الكلي "
                    f"{result['total_damage']} نقطة. "
                    f"يمتص الدرع "
                    f"{result['absorbed_damage']} نقطة. "
                    f"يصبح درع الخصم "
                    f"{result['remaining_shield']} "
                    f"وتصبح صحته "
                    f"{result['remaining_health']}. "
                    "قطع النار حمراء."
                )

            return (
                f"Total damage: "
                f"{result['total_damage']}. "
                f"Shield absorbs "
                f"{result['absorbed_damage']}. "
                f"Remaining shield: "
                f"{result['remaining_shield']}. "
                f"Remaining health: "
                f"{result['remaining_health']}. Fire tiles are red."
            )

        # Lightning: bypass shield.

        if element == "lightning":

            if "health" not in resources:

                return self.calculate_damage(
                    tiles,
                    element,
                    language
                )

            result = c.calculate_lightning(
                tiles,
                resources["health"]
            )

            if language == "ar":

                return (
                    f"الضرر المباشر "
                    f"{result['total_damage']} نقطة. "
                    f"تصبح صحة الخصم "
                    f"{result['remaining_health']}، "
                    "ويبقى درعه دون تغيير. قطع البرق صفراء."
                )

            return (
                f"Direct damage: "
                f"{result['total_damage']}. "
                f"Remaining health: "
                f"{result['remaining_health']}. "
                "The opponent's shield is unchanged. Lightning tiles are yellow."
            )

        return None

    def try_calculate(
        self,
        question: str
    ) -> str | None:

        language = language_service.detect_language(
            question
        )

        question = self.normalize(question)

        number = r"(-?[0-9]+)"

        resources = (
            r"(mana|shield|health|مانا|المانا|"
            r"درع|الدرع|صحة|الصحة)"
        )

        elements = (
            r"(magic|water|nature|سحر|السحر|"
            r"ماء|الماء|طبيعة|الطبيعة)"
        )

        damage_elements = (
            r"(fire|lightning|نار|النار|برق|البرق)"
        )

        # --------------------------------------------------
        # English resource calculations
        # --------------------------------------------------

        match = re.fullmatch(
            rf"(?:if )?i have {number} "
            rf"(mana|shield|health)"
            rf" and match {number} "
            rf"(magic|water|nature) tiles"
            r",? how much \2 will i have\??",
            question
        )

        if match:

            return self.calculate_resource(
                int(match.group(1)),
                match.group(2),
                int(match.group(3)),
                match.group(4),
                language
            )

        # --------------------------------------------------
        # Arabic and mixed resource calculations
        # --------------------------------------------------

        match = re.fullmatch(
            rf"(?:اذا |لو )?(?:عندي|لدي|معي) "
            rf"{number} {resources}"
            rf" و\s*(?:طابقت|جمعت) {number} "
            rf"(?:قطع (?:من )?{elements}|"
            rf"{elements} tiles)"
            r"\s*[,;]?\s*"
            r"(?:كم بصير عندي|كم رح يصير عندي|"
            r"كم يصبح لدي|كم بيصير عندي|"
            r"كم بصير معي|كم بيصير معي|"
            r"كم رح يصير معي|كم بكون معي|"
            r"كم بيكون معي)\??",
            question
        )

        if match:

            resource = self.RESOURCE_ALIASES[
                match.group(2)
            ]

            element = self.ELEMENT_ALIASES[
                match.group(4) or match.group(5)
            ]

            return self.calculate_resource(
                int(match.group(1)),
                resource,
                int(match.group(3)),
                element,
                language
            )

        # --------------------------------------------------
        # English damage calculations
        # --------------------------------------------------

        damage_patterns = [

            (
                r"(?:what happens when i match |"
                r"how much damage do )"
                rf"{number} (fire|lightning) tiles"
                r"(?: deal)?\??"
            ),

            (
                rf"(?:if|when) i match {number} "
                r"(fire|lightning) tiles,? "
                r"how much damage "
                r"(?:do they deal|will they deal|"
                r"do i deal|will i deal|"
                r"can i deal)\??"
            ),

            (
                r"how much damage "
                r"(?:do i deal|will i deal|"
                r"can i deal) "
                r"(?:by|from|when) matching "
                rf"{number} (fire|lightning) tiles\??"
            ),

            (
                r"(?:calculate|tell me) "
                r"(?:the )?damage "
                r"(?:from|of|for) "
                rf"{number} (fire|lightning) tiles\??"
            ),

            (
                r"how much damage "
                r"(?:does matching|will matching) "
                rf"{number} (fire|lightning) tiles "
                r"deal\??"
            )
        ]

        for pattern in damage_patterns:

            match = re.fullmatch(
                pattern,
                question
            )

            if match:

                return self.calculate_damage(
                    int(match.group(1)),
                    match.group(2),
                    language
                )

        # --------------------------------------------------
        # Arabic and mixed damage calculations
        # --------------------------------------------------

        match = re.fullmatch(
            rf"(?:اذا |لو )?(?:طابقت|جمعت) "
            rf"{number} "
            rf"(?:قطع (?:من )?{damage_elements}|"
            rf"{damage_elements} tiles)"
            r",? (?:كم ضرر بعمل|كم ضرر بقدر اعمل|"
            r"كم ضرر بسبب|كم ضرر بعمل للخصم|"
            r"كم ضرر اسبب|شو بصير|"
            r"كم الضرر|كم بكون الضرر|"
            r"كم رح يكون الضرر)\??",
            question
        )

        if match:

            return self.calculate_damage(
                int(match.group(1)),
                self.ELEMENT_ALIASES[
                    match.group(2) or match.group(3)
                ],
                language
            )

        # --------------------------------------------------
        # English fire damage against shield
        # --------------------------------------------------

        match = re.fullmatch(
            rf"if my opponent has {number} shield "
            rf"and i match {number} fire tiles,? "
            r"how much health do they lose\??",
            question
        )

        if match:

            return self.calculate_shield_damage(
                int(match.group(1)),
                int(match.group(2)),
                language
            )

        # --------------------------------------------------
        # Arabic and mixed fire damage against shield
        # --------------------------------------------------

        match = re.fullmatch(
            rf"(?:اذا )?(?:خصمي عنده|"
            rf"الخصم عنده|لدى خصمي) "
            rf"{number} (?:درع|الدرع|shield) "
            rf"و(?:طابقت|جمعت) {number} "
            r"(?:قطع (?:من )?(?:نار|النار|fire)|"
            r"fire tiles),? "
            r"(?:كم بخسر صحة|كم بيخسر صحة|"
            r"كم يخسر من صحته|كم بخسر من صحته)\??",
            question
        )

        if match:

            return self.calculate_shield_damage(
                int(match.group(1)),
                int(match.group(2)),
                language
            )



        special_attack_patterns = [



            (
                rf"(?:if )?i have {number} mana "
                r"and (?:use|perform|activate) "
                r"(?:a |the |my )?special attack,? "
                r"how much mana "
                r"(?:will i have left|"
                r"will i have remaining|"
                r"will remain|"
                r"do i have left|"
                r"is left|"
                r"will i have)\??"
            ),

            (
                r"how much mana "
                r"(?:will i have left|"
                r"will remain|is left) "
                r"after (?:using|performing) "
                r"(?:a |the |my )?special attack "
                rf"(?:with|starting with) {number} mana\??"
            ),


            (
                rf"with {number} mana,? "
                r"can i (?:use|perform|activate) "
                r"(?:a |the |my )?special attack\??"
            ),


            (
                r"(?:لو |اذا )?"
                r"(?:معي|عندي|لدي) "
                rf"{number} (?:مانا|المانا|mana) "
                r"و(?:استخدمت|عملت|نفذت|فعلت) "
                r"(?:الهجوم الخاص|هجوم خاص|"
                r"(?:ال ?)?special attack),? "
                r"(?:كم بضل معي|كم بيضل معي|"
                r"كم رح يضل معي|كم بضل عندي|"
                r"كم بتضل معي|كم بصير عندي|"
                r"كم يتبقى لدي|كم يتبقى من المانا|"
                r"كم مانا بتضل معي|"
                r"كم مانا بضل معي)\??"
            ),

            # Arabic and mixed mana eligibility

            (
                r"(?:لو |اذا )?"
                r"(?:معي|عندي|لدي) "
                rf"{number} (?:مانا|المانا|mana),? "
                r"(?:بقدر|بامكاني|هل يمكنني|هل استطيع) "
                r"(?:استخدم|اعمل|انفذ|استخدام|تنفيذ) "
                r"(?:الهجوم الخاص|هجوم خاص|"
                r"(?:ال ?)?special attack)\??"
            )
        ]

        for pattern in special_attack_patterns:

            match = re.fullmatch(
                pattern,
                question
            )

            if match:

                return self.calculate_special_attack_mana(
                    int(match.group(1)),
                    language
                )



        return self.extract_calculation(
            question,
            language
        )


calculation_router = CalculationRouter()
