import re

from services.calculation_service import calculation_service


class CalculationRouter:

    NUMBER_WORDS = {
        "three": "3",
        "four": "4",
        "five": "5",
        "six": "6",
        "seven": "7",
        "eight": "8",
        "nine": "9",
        "ten": "10"
    }

    def normalize(self, question: str) -> str:

        question = question.lower().strip()

        for word, number in self.NUMBER_WORDS.items():
            question = re.sub(
                rf"\b{word}\b",
                number,
                question
            )

        return " ".join(question.split())

    def try_calculate(self, question: str) -> str | None:

        question = self.normalize(question)

        # Mana, shield and healing calculations

        resource_match = re.fullmatch(
            r"(?:if )?i have (\d+) (mana|shield|health)"
            r" and match (\d+) (magic|water|nature) tiles"
            r",? how much \2 will i have\??",
            question
        )

        if resource_match:
            current = int(resource_match.group(1))
            resource = resource_match.group(2)
            tiles = int(resource_match.group(3))
            element = resource_match.group(4)

            handlers = {
                ("mana", "magic"): (
                    calculation_service.calculate_magic,
                    30
                ),
                ("shield", "water"): (
                    calculation_service.calculate_water,
                    30
                ),
                ("health", "nature"): (
                    calculation_service.calculate_nature,
                    100
                )
            }

            handler = handlers.get((resource, element))

            if handler is None:
                return None

            calculate, maximum = handler

            if not 0 <= current <= maximum:
                return (
                    f"Current {resource} must be "
                    f"between 0 and {maximum}."
                )

            try:
                result = calculate(tiles, current)
            except ValueError as error:
                return str(error)

            return (
                f"Matching {tiles} {element.title()} tiles "
                f"increases your {resource} from "
                f"{current} to {result}."
            )

        # Fire and Lightning damage calculations

        damage_match = re.fullmatch(
            r"what happens when i match "
            r"(\d+) (fire|lightning) tiles\??",
            question
        )

        if damage_match:
            tiles = int(damage_match.group(1))
            element = damage_match.group(2)

            try:
                if element == "fire":
                    result = calculation_service.calculate_fire(
                        tiles, 0, 100
                    )

                    return (
                        f"You deal {result['total_damage']} "
                        "normal damage to your opponent. "
                        "Their shield absorbs damage first."
                    )

                result = calculation_service.calculate_lightning(
                    tiles, 100
                )

                return (
                    f"You deal {result['total_damage']} "
                    "direct damage to your opponent, "
                    "bypassing their shield."
                )

            except ValueError as error:
                return str(error)

        # Fire damage with opponent shield

        shield_match = re.fullmatch(
            r"if my opponent has (\d+) shield "
            r"and i match (\d+) fire tiles,? "
            r"how much health do they lose\??",
            question
        )

        if shield_match:
            shield = int(shield_match.group(1))
            tiles = int(shield_match.group(2))

            if not 0 <= shield <= 30:
                return "Shield must be between 0 and 30."

            try:
                result = calculation_service.calculate_fire(
                    tiles, shield, 100
                )
            except ValueError as error:
                return str(error)

            return (
                f"You deal {result['total_damage']} normal damage. "
                f"The shield absorbs {result['absorbed_damage']}. "
                f"Up to {result['health_damage']} health is lost, "
                "depending on the opponent's current health."
            )

        # Unsupported question: use the LLM

        return None


calculation_router = CalculationRouter()