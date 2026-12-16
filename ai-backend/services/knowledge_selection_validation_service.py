
import json

from models.knowledge_selection_models import (
    KnowledgeSelection
)

from services.knowledge_catalog_service import (
    knowledge_catalog_service
)


class KnowledgeSelectionValidationService:

    OVERLAPPING_FACTS = {
        "ALL_ELEMENTS": frozenset({
            "FIRE_EFFECT",
            "WATER_EFFECT",
            "NATURE_EFFECT",
            "LIGHTNING_EFFECT",
            "MAGIC_EFFECT",
            "DAMAGE_COMPARISON"
        }),

        "DAMAGE_COMPARISON": frozenset({
            "FIRE_EFFECT",
            "LIGHTNING_EFFECT"
        }),

        "MATCHING_RULES": frozenset({
            "DIAGONAL_RULES"
        })
    }

    @staticmethod
    def reject_duplicate_keys(
        pairs: list[tuple]
    ) -> dict:

        result = {}

        for key, value in pairs:

            if key in result:

                raise ValueError(
                    f"Duplicate JSON key: {key}"
                )

            result[key] = value

        return result

    @staticmethod
    def reject_invalid_constant(
        value: str
    ) -> None:

        raise ValueError(
            f"Invalid JSON constant: {value}"
        )

    def validate(
        self,
        selection: KnowledgeSelection
    ) -> KnowledgeSelection:

        if not isinstance(
            selection,
            KnowledgeSelection
        ):

            raise TypeError(
                "Expected a KnowledgeSelection instance."
            )

        validated = KnowledgeSelection.model_validate(
            selection.model_dump()
        )

        if validated.status != "answered":

            return validated

        available_ids = set(
            knowledge_catalog_service.get_fact_ids()
        )

        if not available_ids:

            raise RuntimeError(
                "Knowledge catalog is empty."
            )

        selected_ids = set(
            validated.selected_facts
        )

        unknown_ids = selected_ids - available_ids

        if unknown_ids:

            raise ValueError(
                "Unknown fact IDs: "
                + ", ".join(sorted(unknown_ids))
            )

        self.validate_overlaps(selected_ids)

        return validated

    def validate_overlaps(
        self,
        selected_ids: set[str]
    ) -> None:

        for parent_id, covered_ids in (
            self.OVERLAPPING_FACTS.items()
        ):

            if parent_id not in selected_ids:

                continue

            overlapping = selected_ids & covered_ids

            if overlapping:

                raise ValueError(
                    f"Overlapping facts selected with "
                    f"{parent_id}: "
                    + ", ".join(sorted(overlapping))
                )

    def validate_json(
        self,
        raw_response: str
    ) -> KnowledgeSelection:

        if not isinstance(raw_response, str):

            raise TypeError(
                "Raw response must be a string."
            )

        if not raw_response.strip():

            raise ValueError(
                "Raw response must not be empty."
            )

        # Reject ambiguous or non-standard JSON
        # before applying Pydantic validation.

        json.loads(
            raw_response,
            object_pairs_hook=self.reject_duplicate_keys,
            parse_constant=self.reject_invalid_constant
        )

        selection = (
            KnowledgeSelection.model_validate_json(
                raw_response
            )
        )

        return self.validate(selection)


knowledge_selection_validation_service = (
    KnowledgeSelectionValidationService()
)
