
from typing import get_args

from models.analysis_models import (
    EvidenceSelection,
    StrengthID,
)


class SelectionSchemaService:

    def build_schema(
        self,
        catalog: dict
    ) -> dict:

        schema = EvidenceSelection.model_json_schema()

        properties = schema["properties"]

        observation_ids = list(
            catalog["observations"]
        )

        improvement_ids = list(
            catalog["improvement_opportunities"]
        )

        eligible_strength_ids = [
            evidence_id
            for evidence_id in observation_ids
            if evidence_id in get_args(StrengthID)
        ]

        if catalog["insufficient_evidence"]:

            observation_ids = []
            improvement_ids = []
            eligible_strength_ids = []

        # Summary evidence

        properties["summary_evidence"] = (
            {
                "type": "string",
                "enum": observation_ids
            }
            if observation_ids
            else {
                "type": "null"
            }
        )

        # Strengths

        properties["strengths"] = {
            "type": "array",
            "items": (
                {
                    "type": "string",
                    "enum": eligible_strength_ids
                }
                if eligible_strength_ids
                else {
                    "type": "string"
                }
            ),
            "minItems": 0,
            "maxItems": min(
                3,
                len(eligible_strength_ids)
            ),
            "uniqueItems": True
        }

        # Improvement opportunities

        properties["improvements"] = {
            "type": "array",
            "items": (
                {
                    "type": "string",
                    "enum": improvement_ids
                }
                if improvement_ids
                else {
                    "type": "string"
                }
            ),
            "minItems": len(improvement_ids),
            "maxItems": len(improvement_ids),
            "uniqueItems": True
        }

        # Priority recommendation

        properties["priority_recommendation"] = (
            {
                "type": "string",
                "enum": improvement_ids
            }
            if improvement_ids
            else {
                "type": "null"
            }
        )

        return schema


selection_schema_service = SelectionSchemaService()
