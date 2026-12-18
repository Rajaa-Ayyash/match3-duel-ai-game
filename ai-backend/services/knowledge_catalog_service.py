
from collections.abc import Callable

from services.knowledge_answer_service import (
    knowledge_answer_service as answers
)

from services.knowledge_semantics import (
    get_semantic_metadata,
    get_semantic_fact_ids
)


class KnowledgeCatalogService:

    SUPPORTED_LANGUAGES = ("ar", "en")

    def _get_definitions(self) -> dict:

        return {
            "GAME_OVERVIEW": (
                "game",
                answers.get_overview
            ),

            "BOARD_STRUCTURE": (
                "game",
                answers.get_board_rules
            ),

            "MATCHING_RULES": (
                "matching",
                answers.get_matching_rules
            ),

            "DIAGONAL_RULES": (
                "matching",
                answers.get_diagonal_rules
            ),

            "BOARD_RESOLUTION": (
                "matching",
                answers.get_board_resolution
            ),

            "TURN_RULES": (
                "turns",
                answers.get_turn_rules
            ),

            "TIMEOUT_RULES": (
                "turns",
                answers.get_timeout_rules
            ),

            "INVALID_SWAP": (
                "turns",
                answers.get_invalid_swap_rules
            ),

            "VICTORY_CONDITIONS": (
                "victory",
                answers.get_victory_conditions
            ),

            "SCORING_RULES": (
                "victory",
                answers.get_scoring_rules
            ),

            "HEALTH_RULES": (
                "resources",
                lambda language: answers.get_resource(
                    "health", language
                )
            ),

            "SHIELD_RULES": (
                "resources",
                lambda language: answers.get_resource(
                    "shield", language
                )
            ),

            "MANA_RULES": (
                "resources",
                lambda language: answers.get_resource(
                    "mana", language
                )
            ),

            "FIRE_EFFECT": (
                "elements",
                lambda language: answers.get_element_effect(
                    "fire", language
                )
            ),

            "WATER_EFFECT": (
                "elements",
                lambda language: answers.get_element_effect(
                    "water", language
                )
            ),

            "NATURE_EFFECT": (
                "elements",
                lambda language: answers.get_element_effect(
                    "nature", language
                )
            ),

            "LIGHTNING_EFFECT": (
                "elements",
                lambda language: answers.get_element_effect(
                    "lightning", language
                )
            ),

            "MAGIC_EFFECT": (
                "elements",
                lambda language: answers.get_element_effect(
                    "magic", language
                )
            ),

            "SPECIAL_ATTACK": (
                "combat",
                answers.get_special_attack
            ),

            "DAMAGE_COMPARISON": (
                "combat",
                answers.get_damage_comparison
            ),

            "ALL_ELEMENTS": (
                "general",
                answers.get_all_elements
            )
        }

    def _validate_language(
        self,
        language: str
    ) -> None:

        if language not in self.SUPPORTED_LANGUAGES:

            raise ValueError(
                f"Unsupported language: {language}"
            )

    def _build_fact(
        self,
        fact_id: str,
        category: str,
        builder: Callable[[str], str]
    ) -> dict:

        english = builder("en").strip()
        arabic = builder("ar").strip()

        if not english or not arabic:

            raise RuntimeError(
                f"Incomplete knowledge fact: {fact_id}"
            )

        if (
            english == answers.get_unknown_answer("en")
            or arabic == answers.get_unknown_answer("ar")
        ):

            raise RuntimeError(
                f"Unavailable knowledge fact: {fact_id}"
            )

        return {
            "id": fact_id,
            "category": category,
            "answers": {
                "en": english,
                "ar": arabic
            }
        }

    def build_catalog(self) -> dict:

        catalog = {}

        for fact_id, definition in (
            self._get_definitions().items()
        ):

            category, builder = definition

            catalog[fact_id] = self._build_fact(
                fact_id,
                category,
                builder
            )

        return catalog

    def get_fact_ids(self) -> list[str]:

        return list(
            self._get_definitions().keys()
        )

    def get_fact(self, fact_id: str) -> dict:

        definitions = self._get_definitions()

        if fact_id not in definitions:

            raise ValueError(
                f"Unknown fact ID: {fact_id}"
            )

        category, builder = definitions[fact_id]

        return self._build_fact(
            fact_id,
            category,
            builder
        )

    def get_answer(
        self,
        fact_id: str,
        language: str
    ) -> str:

        self._validate_language(language)

        fact = self.get_fact(fact_id)

        return fact["answers"][language]

    def validate_semantic_coverage(self) -> None:

        knowledge_ids = set(self.get_fact_ids())
        semantic_ids = set(get_semantic_fact_ids())

        missing = knowledge_ids - semantic_ids
        unexpected = semantic_ids - knowledge_ids

        if missing or unexpected:

            raise RuntimeError(
                "Semantic catalog mismatch. "
                f"Missing: {sorted(missing)}. "
                f"Unexpected: {sorted(unexpected)}."
            )

    def get_selection_catalog(self) -> list[dict]:

        self.validate_semantic_coverage()

        catalog = self.build_catalog()

        return [
            {
                "id": fact["id"],
                "category": fact["category"],
                "description": fact["answers"]["en"],
                **get_semantic_metadata(fact["id"])
            }
            for fact in catalog.values()
        ]


knowledge_catalog_service = KnowledgeCatalogService()
